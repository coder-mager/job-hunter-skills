"""harvest_gate.py — mandatory pre-row gate for discovery sweeps.

Usage:
  python harvest_gate.py rows.jsonl --out gated.jsonl
  # rows.jsonl: one JSON object per line; needs at least {"url": ..., "source": ...}
  # optional: company, title, id

Prints one verdict per row and writes gated.jsonl with the evidence needed to fill
cols R/S/U/V honestly. NO row may be appended to the tracker without a PASS or a
CAUTION from this script — see references/discovery-gate.md.
"""
import json, os, re, sys, urllib.request, datetime, concurrent.futures as cf

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
# A posted deadline is only a deadline when it is written as one. Never regex a
# "posted on" date into a deadline.
MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}

REGIONS = ("British Columbia|Ontario|Alberta|Quebec|Québec|Manitoba|Saskatchewan|"
           "Nova Scotia|New Brunswick|Newfoundland|Prince Edward Island|"
           "Yukon|Nunavut|Northwest Territories")

# Requirement words that make a language name a real demand, and softeners that
# cancel it. sponsorhire prints a "For applicants from: Germany · France" nav bar
# on every page — a bare language name is site chrome, not a requirement.
REQ_WORDS = r"(required|require|must|fluent|fluency|native|proficient|proficiency|business[- ]level|spoken|written|speak)"
SOFT_WORDS = r"(nice to have|advantage|advantageous|desirable|preferred|a plus|bonus|optional)"
LANGS = r"(french|german|dutch|spanish|mandarin|cantonese|portuguese|italian|polish|romanian|arabic|welsh|korean|japanese)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")


def to_text(html):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    t = t.replace("&amp;", "&").replace("&#039;", "'").replace("&quot;", '"')
    return re.sub(r"\n\s*\n+", "\n", t)


def parse_deadline(txt):
    for pat in (r"Applications?\s+ends?\s*([0-9]{1,2} [A-Za-z]{3} [0-9]{4})",
                r"Closing date[:\s]*([0-9]{1,2} [A-Za-z]{3} [0-9]{4})",
                r"Close[sd]? on[:\s]*([0-9]{1,2} [A-Za-z]{3} [0-9]{4})",
                r"Apply by[:\s]*([0-9]{1,2} [A-Za-z]{3} [0-9]{4})"):
        m = re.search(pat, txt, re.I)
        if m:
            try:
                return datetime.datetime.strptime(m.group(1), "%d %b %Y").date().isoformat()
            except ValueError:
                pass
    return None


def language_gate(txt, source):
    """Returns (blocker_lang or None, evidence_text)."""
    if source in ("lmia.ca", "jobbank.gc.ca"):
        # These boards print a structured Languages block: it IS the requirement.
        m = re.search(r"Languages?\s*\n+\s*([A-Za-z ,/&or]+)", txt)
        langs = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        if langs:
            named = [l for l in LANGS_RE.findall(langs.lower())]
            if named and "english" not in langs.lower():
                return langs, f"Languages block: {langs}"
            return None, f"Languages block: {langs}"
        return None, "no Languages block found"
    # Free-text boards: require a requirement word within a window, and no softener.
    for m in LANGS_RE.finditer(txt.lower()):
        w = txt.lower()[max(0, m.start() - 220): m.end() + 220]
        if re.search(REQ_WORDS, w) and not re.search(SOFT_WORDS, w):
            return txt[m.start(): m.start() + 120].strip().replace("\n", " "), \
                   f"language requirement in body: {txt[m.start()-60:m.start()+120].strip()}"
    return None, "no language requirement stated"


LANGS_RE = re.compile(LANGS)


def score_pct(v):
    """Col N has three coexisting formats. Normalise to 0-100 or None.

    '5' / '-2'          -> 5-point scale  -> n*20
    '84' / '68'         -> already percent
    'High (88% - 4.4/5.0)' -> 88
    """
    s = str(v).strip()
    if not s:
        return None
    # Percent FIRST: 'Very High (95% - 4.8/5.0)' must read 95, not 4.8*20 = 96.
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*5", s)
    if m:
        return float(m.group(1)) * 20
    if re.fullmatch(r"-?\d+(?:\.\d+)?", s):
        n = float(s)
        return n * 20 if -3 <= n <= 5 else n
    return None


MIN_SCORE_PCT = float(os.environ.get("TRACKER_MIN_SCORE", "80"))


def passes_score(raw):
    """Entry filter: only >= MIN_SCORE_PCT goes into the tracker (default 80). No score is not a pass."""
    p = score_pct(raw)
    return p is not None and p >= MIN_SCORE_PCT


HIDDEN_EMPLOYER = re.compile(
    r"withheld|employer hidden|\bhidden\b|not disclosed|undisclosed|\bconfidential\b"
    r"|not shown|private advertiser|employer via|unknown employer", re.I)
# A named agency is a real, contactable employer — only its client is undisclosed.
NAMED_AGENCY = re.compile(
    r"^(michael page|pavago|hays|randstad|robert walters|adecco|hunter campbell"
    r"|manpower|recruitment|talent|matchatalent|adecco)", re.I)


def has_named_employer(company):
    """A row whose employer cell names no real company is never written.

    `(name withheld — client)`, `Board (employer hidden - contractor)`,
    `Private Advertiser`, `Confidential (employer not disclosed)` all fail.
    An agency that names itself passes — the agency is a real, contactable
    employer; only its client is undisclosed.
    """
    c = (company or "").strip()
    if not c:
        return False
    if NAMED_AGENCY.match(c):
        return True
    return not HIDDEN_EMPLOYER.search(c)


# --- Visa / right-to-work keyword screen (Layer 1) ---------------------------
# One regex layer is all there is: no model judges the ad, so a vocabulary gap
# fails silently — a barred job lands in the tracker as a live candidate. Every
# phrasing below is one an employer actually posted and one a narrow regex missed.
RTW_GREEN = re.compile(
    r"visa sponsorship|sponsorship (?:available|provided|offered)|will sponsor"
    r"|work permit (?:provided|supported)|visa support|relocation package"
    r"|global mobility|expat package"
    r"|open to (?:international|overseas) (?:applicants|candidates)"
    r"|overseas applicants welcome|offshore candidates considered|international candidates encouraged"
    # country-specific routes
    r"|\b482\b|skills in demand visa|\b186\b|\bDAMA\b"
    r"|\bAEWV\b|accredited employer work visa"
    r"|\bLMIA\b|labour market impact assessment"
    r"|30% ruling|kennismigrant|recognised sponsor"
    r"|EU blue card|red[- ]white[- ]red card"
    r"|certificate of sponsorship|\bCoS\b|skilled worker visa"
    r"|\bCSEP\b|critical skills employment permit"
    r"|pay limit scheme|positive list"
    r"|\bH-1B\b|\bAEP\b|\bPEZA\b", re.I)

RTW_RED = re.compile(
    r"must have the right to work|right to work in (?:the )?(?:UK|Australia|New Zealand|Canada|Ireland|US)"
    r"|(?:full|valid|unrestricted|australian|permanent|legal) (?:working|work) rights"
    r"|working rights in"
    r"|eligib(?:le|ility) (?:to work|for employment)"
    r"|not authori[sz]ed to work|do not apply if you are not"
    r"|no visa sponsorship|no sponsorship|unable to sponsor|will not sponsor"
    r"|sponsorship (?:is )?not (?:available|offered)"
    r"|does not qualify for (?:a )?certificate of sponsorship"
    r"|citizens? only|citizenship (?:is )?required|must be a citizen"
    r"|\bPR only\b|permanent residents? only|must hold permanent residency"
    r"|permanent residency(?: (?:within|in) [A-Za-z ]+)? (?:is )?required"
    r"|(?:must|need to) (?:hold|have) (?:a )?(?:permanent )?residency"
    r"|residency (?:within|in) [A-Za-z ]+ is required"
    r"|security clearance|must be security cleared"
    r"|onshore (?:applicants )?only|local candidates only|currently residing in", re.I)

# Board chrome, not the advert: sponsor boards print their own policy ("we don't
# take CVs or sponsor visas", "a licence does not mean this role is sponsored",
# "not immigration advice"). Reading those as the employer's refusal rejects most
# real pages, so they are stripped before the keyword screen runs.
BOARD_POLICY = re.compile(
    r"we (?:do not|don't) (?:take|accept) (?:cvs?|resumes?|visas?)"
    r"|no sponsorship restrictions|not immigration advice"
    r"|does not mean (?:this role|the role|a role) is sponsored", re.I)


def strip_board_policy(txt):
    return "\n".join(l for l in txt.splitlines() if not BOARD_POLICY.search(l))


# An offer written as a condition ("right to work, OR be eligible for sponsorship
# under the Skilled Worker route") is an offer, not a bar. Without this, the single
# most common UK sponsor wording was read as `barred` and the posting was dropped.
CONDITIONAL_OFFER = re.compile(
    r"\bor\s+(?:be\s+)?eligible(?:\s+for)?\s+(?:a\s+)?(?:visa\s+|skilled\s+worker\s+)?sponsorship"
    r"[^.;\n]*|\bor\s+(?:be\s+)?(?:willing\s+to\s+sponsor|sponsor\s+the\s+right\s+candidate)"
    r"[^.;\n]*", re.I)
EXPLICIT_REFUSAL = re.compile(
    r"no\s+(?:visa\s+)?sponsorship|unable\s+to\s+sponsor|will\s+not\s+sponsor"
    r"|sponsorship\s+(?:is\s+)?not|does\s+not\s+qualify|not\s+eligible", re.I)


def _sentence_at(txt, i):
    """The sentence containing offset `i` — used to scope an offer to its own clause."""
    a = max(txt.rfind(".", 0, i), txt.rfind(";", 0, i), txt.rfind("\n", 0, i)) + 1
    ends = [p for p in (txt.find(".", i), txt.find(";", i), txt.find("\n", i)) if p != -1]
    return txt[a:min(ends) if ends else len(txt)]


def visa_gate(txt):
    """Keyword-only visa screen: `open` / `barred` / `silent`.

    A refusal outranks an offer in the same ad ("we will sponsor" plus "does not
    qualify for a CoS" is a bar), so red is tested first — but a red hit whose own
    sentence carries a conditional offer ("right to work, or be eligible for
    sponsorship") is that offer, not a bar. `silent` is NOT a pass: it routes to the
    sponsor-register check (Layer 2) and is recorded as
    `Not stated in advert — check register`, never as sponsorship confirmed.
    """
    body = strip_board_policy(txt)
    red, conditional = [], []
    for m in RTW_RED.finditer(body):
        sent = _sentence_at(body, m.start())
        offer = CONDITIONAL_OFFER.search(sent)
        if offer and not EXPLICIT_REFUSAL.search(sent):
            conditional.append(offer.group(0).strip())
        else:
            red.append(m.group(0))
    if red:
        return {"visa": "barred", "red": red[:5], "green": []}
    green = [m.group(0) for m in RTW_GREEN.finditer(body)] + conditional
    if green:
        return {"visa": "open", "red": [], "green": green[:5]}
    return {"visa": "silent", "red": [], "green": []}


def lmia_status(txt):
    low = txt.lower()
    if "has applied for a labour market impact assessment" in low or "pending lmia" in low:
        return "Pending LMIA — NOT yet approved"
    if "positive labour market impact assessment" in low or "approved lmia" in low:
        return "LMIA approved (per page) — verify on Job Bank"
    if "no lmia" in low:
        return "No LMIA mentioned — employer would need an approved LMIA"
    return None


def who_can_apply(txt):
    m = re.search(r"Who can apply for this job\?(.{0,400})", txt, re.S)
    if not m:
        return None, ""
    body = re.sub(r"\s+", " ", m.group(1))
    if "without a valid Canadian work permit" in body:
        return "open", body[:220]
    if "do not apply if you are not authorized" in body.lower():
        return "blocked", body[:220]
    return "unknown", body[:220]


def gate(row):
    src = row.get("source", "")
    url = row.get("url", "")
    rec = dict(row)
    rec["checked"] = datetime.date.today().isoformat()
    try:
        txt = to_text(fetch(url))
    except Exception as e:
        s = str(e)
        if "410" in s:
            rec["verdict"] = "DEAD"
            rec["reason"] = "HTTP 410 Gone — posting withdrawn; search for a repost before marking Expired"
        elif "404" in s:
            rec["verdict"] = "DEAD"
            rec["reason"] = "HTTP 404 — no live copy"
        else:
            rec["verdict"] = "UNVERIFIED"
            rec["reason"] = s[:120]
        return rec

    rec["lang_blocker"], rec["lang_evidence"] = language_gate(txt, src)
    rec["deadline"] = parse_deadline(txt)
    low = txt.lower()
    rec["onsite"] = "on site" in low or "on-site" in low or "onsite" in low
    rec["remote"] = "remote" in low and not rec["onsite"]
    rec["visa_field"] = lmia_status(txt)
    rec["visa"] = visa_gate(txt)
    rec["named_employer"] = has_named_employer(row.get("company"))
    can, rec["who_text"] = who_can_apply(txt)

    city = re.search(r"Location\s*\n?\s*([A-Za-zÀ-ÿ' .\-]+),\s*([A-Za-zÀ-ÿ ]+)", txt)
    rec["city"] = re.sub(r"\s+", " ", city.group(1)).strip() if city else ""
    rec["region"] = re.sub(r"\s+", " ", city.group(2)).strip() if city else ""

    reasons = []
    if rec["lang_blocker"]:
        reasons.append(f"required language not spoken: {rec['lang_blocker']}")
    if rec["deadline"] and rec["deadline"] < rec["checked"]:
        reasons.append(f"deadline {rec['deadline']} already passed")
    if can == "blocked":
        reasons.append("ad bars candidates without work authorisation")
    if rec["visa"]["visa"] == "barred":
        reasons.append("RTW bar in ad: " + "; ".join(rec["visa"]["red"]))
    if not rec["named_employer"]:
        reasons.append("employer not named in ad")

    if reasons:
        rec["verdict"] = "BLOCKER"
        rec["reason"] = "; ".join(reasons)
    else:
        warn = []
        if rec["deadline"]:
            d = (datetime.date.fromisoformat(rec["deadline"]) -
                 datetime.date.fromisoformat(rec["checked"])).days
            if d <= 3:
                warn.append(f"closes in {d}d")
        if rec["onsite"]:
            warn.append("on-site in-country")
        # Only the structured CA boards print a "Location City, Region" line.
        # UK/AU boards do not, so a missing city there is normal, not a warning.
        if not rec["city"] and src in ("lmia.ca", "jobbank.gc.ca"):
            warn.append("city not parsed")
        rec["verdict"] = "CAUTION" if warn else "PASS"
        rec["reason"] = "; ".join(warn)
    return rec


def main():
    src, out = sys.argv[1], sys.argv[sys.argv.index("--out") + 1]
    rows = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(gate, rows))
    with open(out, "w", encoding="utf-8") as f:
        for r in res:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(Counter(r["verdict"] for r in res))
    for r in res:
        if r["verdict"] != "PASS":
            print(f'  {r["verdict"]:10} {r.get("id","")} {r.get("company","")[:34]:36} {r["reason"]}')


if __name__ == "__main__":
    main()
