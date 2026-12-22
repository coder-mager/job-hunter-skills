"""score_match.py — deterministic CV-vs-JD match scorer for the job tracker.

Produces the 0-100 percent that col N stores, and the axis breakdown that goes
into col V so a score is always auditable.

Five axes, each 0-100, mean = final percent. Caps are applied AFTER the mean so a
language or residency blocker can never be averaged away.

Usage:
    from score_match import score, fmt
    r = score(title, jd_text, has_jd=True)
    r["pct"]  # 0-100, or None when there is nothing to score
"""
import json
import os
import re

# ---------------------------------------------------------------------------
# Candidate profile — process only, no candidate facts
# ---------------------------------------------------------------------------


def candidate_years():
    """Tenure for the seniority band, read from config, never hardcoded.

    Order: `EXPERIENCE_YEARS` env, then `total_work_experience` in
    `<JOBHUNT_DIR|CWD>/experience_years.json`. Returns None when the candidate
    has not filled the tenure bank — the seniority axis then reports the JD's
    own band instead of inventing a comparison against a number that is not ours.
    """
    raw = os.environ.get("EXPERIENCE_YEARS", "").strip()
    if raw:
        try:
            return float(raw)
        except ValueError:
            raise SystemExit(f"EXPERIENCE_YEARS={raw!r} is not a number")
    for root in (os.environ.get("JOBHUNT_DIR"), os.getcwd()):
        if not root:
            continue
        path = os.path.join(root, "experience_years.json")
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf8") as f:
                    return float(json.load(f).get("total_work_experience") or 0) or None
            except (OSError, ValueError):
                return None
    return None


YEARS = candidate_years()

# The one gate this scorer’s caps are measured against. `harvest_gate.MIN_SCORE_PCT`
# reads the same variable; a cap that sits above it never blocks anything.
GATE = float(os.environ.get("TRACKER_MIN_SCORE", "80"))

PROFILE = {
    "role_family": [
        "project accountant", "project accounting", "cost control", "cost accountant",
        "cost controller", "finance operations", "financial analyst", "accountant",
        "accounting", "general ledger", "gl accountant", "accounts payable",
        "accounts receivable", "ap ", "ar ", "payroll", "bookkeeper", "management accountant",
        "financial accountant", "finance business partner", "treasury", "cash management",
        "audit", "tax", "billing", "revenue", "financial reporting", "finance manager",
        "asset accountant", "fixed asset", "intercompany", "reconciliation", "clerk",
        "technician", "assistant accountant", "finance officer", "finance assistant",
    ],
    # not the user's field even when they contain "accountant"
    "off_family": [
        "playout", "traffic controller", "material controller", "import export",
        "hire controller", "workshop controller", "document controller", "data controller",
        "security controller", "sales", "business development", "recruiter",
        "software engineer", "developer", "nurse", "chef", "driver", "warehouse",
        "call centre", "customer service",
    ],
    "sys_strong": [
        "excel", "advanced excel", "google sheets", "power bi", "looker", "apps script",
        "xero", "appsheet", "erp", "sap", "oracle", "netsuite", "quickbooks", "sql",
    ],
    "sys_unknown_hard": [
        "sap s/4hana", "dynamics 365", "workday financials", "hyperion", "anaplan",
        "sage 300", "jd edwards", "peoplesoft", "coupa", "concur",
    ],
    "lang_ok": ["english"],
    "lang_bad": ["french", "german", "dutch", "spanish", "mandarin", "cantonese",
                 "portuguese", "italian", "polish", "romanian", "arabic", "welsh",
                 "korean", "japanese", "danish", "swedish", "norwegian", "finnish"],
    "mandatory_quals": [
        ("fully qualified", 55), ("aca qualified", 50), ("acca qualified", 50),
        ("cima qualified", 50), ("cpa qualified", 45), ("chartered accountant", 50),
        ("caanz", 50), ("ca qualification", 50), ("qualified accountant", 50),
        ("must be acca", 40), ("must be cpa", 40), ("registered accountant", 45),
    ],
    "rtw_blockers": [
        (r"right to work in (the )?(uk|nz|new zealand|australia|canada|ireland)", 40),
        (r"(must|need to) (be|have) (a )?(citizen|permanent resident)", 35),
        # Aggregator pages write "no sponsorship restrictions" / "no sponsorship bar"
        # which is the OPPOSITE of a refusal; a bare substring match caps a
        # sponsorable role at 35% and silently drops it below the 80% gate.
        (r"no (visa )?sponsorship(?!\s*(restriction|limit|bar|obstacle))", 35),
        (r"not able to sponsor", 30),
        (r"permanent resident|pr required|valid work visa required", 30),
        (r"do not apply if you are not authorized", 40),
    ],
}

REQ = r"(required|require|must|fluent|fluency|native|proficient|proficiency|business[- ]level|spoken|written|speak)"
SOFT = r"(nice to have|advantage|advantageous|desirable|preferred|a plus|bonus|optional)"


def _has(txt, terms):
    return [t for t in terms if t in txt]


def axis_role(title, jd):
    t = title.lower()
    # an off-family qualifier beats a generic "accountant" hit
    off = _has(t, PROFILE["off_family"])
    if off and not re.search(r"(project|cost|management|financial|general ledger|payroll)\s+(accountant|controller)", t):
        return 15, f"off-field title ({off[0]})"
    fam = _has(t, PROFILE["role_family"])
    if fam:
        # title-level exactness is stronger than a JD mention
        strong = _has(t, ["project accountant", "project accounting", "cost control",
                          "cost accountant", "cost controller", "payroll", "general ledger",
                          "accounts payable", "accounts receivable", "management accountant",
                          "financial accountant", "accountant", "accounting"])
        return (100 if strong else 85), f"title in field ({', '.join(fam[:3])})"
    jd_fam = _has(jd, PROFILE["role_family"])
    if jd_fam:
        return 60, f"JD body mentions {jd_fam[0]}"
    return 25, "role family not found"


def axis_seniority(title, jd):
    t = (title + " " + jd).lower()
    if re.search(r"\b(director|vp|vice president|head of|cfo|chief)\b", title.lower()):
        return 30, "director/VP level"
    m = re.search(r"(\d+)\s*(?:\+|to\s*\d+\s*)?years?", t)
    yrs = int(m.group(1)) if m else None
    if yrs is not None:
        if yrs <= 2:
            return 70, f"needs {yrs}+ yrs (over-qualified)"
        if YEARS is None:
            # No filled tenure bank: the band is judged against the JD alone.
            # Never against a number this repo does not own.
            return 90, f"needs {yrs}+ yrs (candidate tenure not configured)"
        if yrs <= YEARS:
            return 100, f"needs {yrs}+ yrs (fits {YEARS:g})"
        if yrs <= YEARS + 2:
            return 90, f"needs {yrs}+ yrs (fits {YEARS:g})"
        return 55, f"needs {yrs}+ yrs (above {YEARS:g})"
    if re.search(r"(entry.level|graduate|intern|trainee|apprentice)", t):
        return 60, "entry/graduate role"
    return 75, "seniority not stated"


def axis_tools(title, jd):
    t = jd.lower()
    hard = _has(t, PROFILE["sys_unknown_hard"])
    strong = _has(t, PROFILE["sys_strong"])
    if strong:
        return 100, f"systems match ({', '.join(strong[:3])})"
    if hard:
        return 45, f"unfamiliar system named ({hard[0]})"
    return 70, "no system requirement stated"


def axis_qualification(title, jd):
    t = jd.lower()
    hit = [(q, cap) for q, cap in PROFILE["mandatory_quals"] if q in t]
    if not hit:
        return 90, "no mandatory licence/qualification"
    if re.search(r"(part qualified|part-qualified|studying|in progress|or equivalent)", t):
        return 70, f"qualification mentioned but part-qual accepted ({hit[0][0]})"
    return 40, f"mandatory {hit[0][0]}"


def axis_language(title, jd):
    t = jd.lower()
    bad = [l for l in PROFILE["lang_bad"] if l in t]
    if not bad:
        return 100, "English only"
    for l in bad:
        for m in re.finditer(l, t):
            w = t[max(0, m.start() - 220): m.end() + 220]
            # 'English or French' is fine even if announced as a requirement
            if re.search(r"english\s*(or|and|/)\s*" + l, w):
                return 90, f"English or {l} accepted"
            # A 'Languages:' / 'Language requirements:' label IS the requirement,
            # no need for the word 'fluent' next to it.
            if re.search(r"languages?\s*(required|requirement)?\s*[:\-–]", w):
                return 15, f"requires {l} (listed under Languages)"
            if re.search(REQ, w) and not re.search(SOFT, w):
                return 15, f"requires {l}"
    return 80, f"{bad[0]} appears only in soft/chrome context"


def apply_caps(pct, title, jd, axes=None):
    """A blocker must not be averaged away. Returns (pct, cap_reason)."""
    t = jd.lower()
    tl = (title or "").lower()
    # A mandatory foreign language is a blocker, not one weak axis out of five:
    # 100/75/70/90/15 averages to exactly 70 and clears any gate at or below 70.
    if axes and axes.get("language", (100,))[0] <= 15:
        return min(pct, 45), f"mandatory non-English language ({axes['language'][1]})"
    if _has(tl, PROFILE["off_family"]) and not re.search(
            r"(project|cost|management|financial|general ledger|payroll)\s+(accountant|controller)", tl):
        return min(pct, 45), f"off-field title ({_has(tl, PROFILE['off_family'])[0]})"
    # Director/VP/CFO is a stretch from mid-level project accounting — good
    # language and tools scores must not average a 30/100 seniority up to the gate.
    # 72 at the default 80 gate; pinned under whatever gate is configured.
    if re.search(r"\b(director|vice president|vp|head of|cfo|chief)\b", tl):
        cap = min(72.0, GATE - 1)
        return min(pct, cap), f"seniority below target (director/VP/CFO, capped {cap:g})"
    for pat, cap in PROFILE["rtw_blockers"]:
        if re.search(pat, t):
            return min(pct, cap), f"right-to-work gate ({re.search(pat, t).group(0)})"
    if re.search(r"\b(on[- ]site|onsite|in office|in-person)\b", t) and re.search(
            r"must (be|live|reside|work) (in|from)", t):
        return min(pct, 55), "mandated physical location"
    return pct, None


def band(p):
    if p >= 90: return "Very High"
    if p >= 80: return "High"
    if p >= 70: return "Medium-High"
    if p >= 60: return "Medium"
    return "Low-Medium"


def fmt(p):
    return f"{band(p)} ({p:.0f}% - {p/20:.1f}/5.0)"


def score(title, jd, has_jd=True):
    title = title or ""
    jd = jd or ""
    axes = {
        "role": axis_role(title, jd),
        "seniority": axis_seniority(title, jd),
        "tools": axis_tools(title, jd),
        "qualification": axis_qualification(title, jd),
        "language": axis_language(title, jd),
    }
    if not has_jd:
        # title-only estimate: exhaustiveness penalty, never a silent 80
        vals = [axes["role"][0], axes["seniority"][0]]
        pct = (sum(vals) / len(vals)) * 0.9
        why = ["no JD body — title-only estimate"]
    else:
        pct = sum(v[0] for v in axes.values()) / len(axes)
        why = []
    pct, cap = apply_caps(pct, title, jd, axes)
    if cap:
        why.append(cap)
    return {
        "pct": round(pct, 1),
        "label": fmt(pct),
        "axes": {k: v[0] for k, v in axes.items()},
        "evidence": {k: v[1] for k, v in axes.items()},
        "caveats": why,
        "scoreable": has_jd or bool(axes["role"][0] >= 60),
    }


if __name__ == "__main__":
    # runnable check: (title, jd, must_pass) — must_pass = expect >= the gate below
    GATE = float(os.environ.get("TRACKER_MIN_SCORE", "80"))
    cases = [
        ("Project Accountant",
         "5+ years project accounting, advanced Excel, cost control. English.", True),
        ("Accounting Technician",
         "Languages: French. On site Quebec. Bookkeeping entries.", False),
        ("Financial Accountant",
         "ACA qualified required. You must have the right to work in the UK.", False),
        ("Accountant",
         "Bachelor degree, 3 years experience, SAP, English.", True),
        ("Sales Executive",
         "Business development, CRM, targets. English.", False),
        ("Project Accountant",
         "Requires fluent French and English.", False),
        ("Cost Controller",
         "English or French accepted. 4 years cost control, Excel.", True),
        # sponsor-positive wording must not trip the right-to-work cap
        ("Payroll Manager",
         "Payroll and benefits. Employer holds a sponsor licence. "
         "Advert reads: no sponsorship restrictions. 5 years payroll, Excel.", True),
        # a director/VP title is a stretch — the cap must sit under the gate
        ("Finance Director",
         "Finance director. 5 years accounting, Excel, English.", False),
    ]
    bad = 0
    for title, jd, want_pass in cases:
        r = score(title, jd)
        got_pass = r["pct"] >= GATE
        print(f"{title[:24]:26} {r['pct']:5.1f}% {r['label'][:32]:34} "
              f"{'OK' if got_pass == want_pass else 'FAIL'} {r['caveats'][:1]}")
        if got_pass != want_pass:
            bad += 1

    # The language cap must hold at ANY gate, not only at 80. Congress case: five axes
    # 100/75/70/90/15 mean to exactly 70 — a mandatory-French posting that clears a 70 gate.
    fr = score("Accounting Technician", "Languages: French. Bookkeeping, Excel.")
    if fr["pct"] >= 70:
        print(f"FAIL mandatory language averaged to {fr['pct']}% — clears a 70 gate")
        bad += 1

    # Tenure is config, never a literal in this file. The needle is assembled so this
    # check does not match its own source line.
    needle = "fits " + "11|above " + "11"
    if re.search(needle, open(__file__, encoding="utf8").read()):
        print("FAIL a candidate tenure literal is still hardcoded in this file")
        bad += 1

    assert bad == 0, f"{bad} scorer case(s) failed"
    print(f"scorer self-check OK — {len(cases) + 2} cases, {bad} failures (gate {GATE:g})")
