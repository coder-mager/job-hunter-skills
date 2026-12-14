# HR / Recruiter Email Discovery

Goal: fill the tracker's `HR Email` column with a real, employer-owned address — or record an honest non-email status. Never invent an address, never paste an aggregator's contact as if it were the employer's.

## Tier 0 — free local sweep first (no paid API)

Before chasing human contacts page by page, script the sweep yourself: resolve candidate domains,
score them, dry-run, then write `HR Email` / `Apply Channel` keyed by the posting URL.

Evidence tiers, highest first: **published** (email in the posting text, or a `mailto:`/`@`
hit on the employer's homepage, `/about`, `/careers`, `/contact`) → **pattern** (role address
`careers@ / recruitment@ / hr@ / jobs@ / talent@ / apply@` on a *confirmed* employer domain) →
**status string**.

Hard rules learned the hard way:

- **Port 25 is usually blocked on a normal office/ISP host.** SMTP handshake verification is
  impossible on-box, so a pattern address is NEVER "verified" — it is an unverified guess that
  may bounce. Write it as `pattern (MX ok, unverified)` and never promise a reply rate. Do not
  build a paid Monid / contactout / email-finder dependency for this: free-only is the default.
- **MX existence is the only local signal.** DNS-over-HTTPS (`https://dns.google/resolve?name=X&type=MX`)
  works with stdlib and no `dnspython`; a domain with no MX cannot receive mail, so drop it.
- **Clearbit autocomplete (`autocomplete.clearbit.com/v1/companies/suggest`, keyless) is a homonym machine.**
  `V&D Engineering` → `vdownloader.com`, `Leonardo UK` → `leonardo.ru`, `ACCA` → `acca.it`, `ACCA`
  exact-name → `accaglobal.com`. Accept a hit ONLY when its company name exactly equals the cleaned
  employer name, and then require the domain's own homepage to mention that name. A plausible-but-wrong
  address is worse than a blank cell.
- **Strip the legal suffix before matching** (`Pty Ltd`, `Ltd`, `LLC`, `GmbH`, `Group`, `Services`,
  `Holdings`, …) and trim trailing ` &-.` — `Harmonic (UK) Ltd.` must not become `Harmonic .`.
- **A posting host is not an employer domain.** Empty a job board's host (`jobs.accaglobal.com`)
  from the domain resolution; only a non-board host counts, and even then it must pass the
  homepage name check.
- Status strings, not blanks: `Not published — domain unconfirmed`, `Not published — none`, plus
  the existing `Not published — apply via LinkedIn/ATS` family.

## Decision order

1. **Employer's own ATS / official job board page** — scrape the posting HTML and the `Apply` / `How to apply` panel.
2. **Aggregators that hide the contact behind a JS toggle** (Government of Canada Job Bank) — replay the panel's backend call (recipe below). This is the only reliably productive layer.
3. **LinkedIn / SEEK / Indeed / JobStreet commercial boards** — do NOT chase the email. Verified repeatedly: these pages never expose an employer address; the only contact channel is the platform's own apply flow. Skip to step 4 immediately.
4. **Record a status string** so the cell is never silently blank:
   - `Not published — apply via LinkedIn/ATS`
   - `<board> ATS (no public email)`
   - `Direct Apply only — no public email`
   - `Posting removed (410)`
   - `Not published — aggregator only (<site>)`

## Government of Canada Job Bank — hidden "Additional ways to apply" email

The email is not in the raw HTML. It only materialises after the JSF ajax action that the "Show how to apply" button fires. Replay it over plain HTTP — no browser, no login, no per-row clicking:

```python
import urllib.request, urllib.parse, re, http.cookiejar
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
url = f"https://www.jobbank.gc.ca/jobsearch/jobposting/{jid}"
op  = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
html = op.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=45).read().decode("utf-8", "replace")

# 1. gate: does the posting accept candidates without a Canadian work permit?
intl = "other candidates, with or without a valid Canadian work permit" in html

# 2. carry every hidden field of the seekeractivity form
form = re.search(r'<form id="seekeractivity"(.*?)</form>', html, re.S).group(1)
hidden = dict(re.findall(r'name="([^"]+)"[^>]*value="([^"]*)"', form))
data = {**hidden,
    "jakarta.faces.partial.ajax": "true",
    "jakarta.faces.source": "applynowbutton",
    "jakarta.faces.partial.execute": "seekeractivity",
    "jakarta.faces.partial.render": "applynow markappliedgroup",
    "jakarta.faces.behavior.event": "action",
    "action": "applynowbutton",
    "jsJobId": str(jid)}
req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode(), headers={
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "User-Agent": UA, "Faces-Request": "partial/ajax",
    "X-Requested-With": "XMLHttpRequest", "Referer": url,
    "Origin": "https://www.jobbank.gc.ca"})
resp = op.open(req, timeout=45).read().decode("utf-8", "replace")  # CDATA <div id="howtoapply">
```

Non-obvious requirements, each of which silently yields an empty/short response if wrong:

- **POST to the posting URL itself**, not to `/jobsearch/pers/jobposting.xhtml` (that returns **HTTP 410**).
- **`partial.execute=seekeractivity`** — with `execute=jobid` the reply is ~950 B and contains no contact block.
- **`behavior.event=action` + `action=applynowbutton` + `jsJobId`** all present together.
- **Same cookie jar** for GET and POST; the JSF view state is session-bound.
- **`Faces-Request: partial/ajax`** header, else the server returns a full page without the fragment.

Outcomes to branch on: emails found → write the first; fragment present but no email → `Direct Apply only — no public email`; HTTP 410 → `Posting removed (410)`; posting missing the "without a valid Canadian work permit" sentence → the role is closed to overseas applicants, flag it rather than writing an email.

Sleep ~2–3 s between postings and retry 3× with backoff — the board rate-limits bursts.

## Extraction hygiene

- **Strip trailing punctuation from a captured address** (`hr@company.ca.` → `hr@company.ca`). Cheap, and a trailing dot silently breaks a later mail-merge. Audit existing rows for it, not just new ones.
- **Reject CDN/asset false positives.** A naive address regex matches asset paths such as `media.licdn.com/.../company-logo_100_100`. Require a plausible TLD and drop any hit whose string contains `licdn.com`, `cdn`, `assets`, `logo`, or `utm_`.
- **Never write the aggregator's own inbox.** A generic site address (e.g. a job board's `general@` mailbox) is not the employer's HR contact; it either goes unanswered or routes to the wrong party. Record the row as `Not published — aggregator only (<site>)` instead.
- **One address per cell.** Multiple hits → prefer the one on the employer's own domain; note the rest in the row's Notes column rather than cramming them into `HR Email`.

## Batching

Write all results with one `values().batchUpdate` keyed by row number — a per-row `update()` call turns a 17-row refresh into 17 API round-trips and 17 chances to leave the column half-filled. Afterwards re-read the range and assert **zero blank `HR Email` cells among `Not Applied` rows**; a status string counts as filled, a blank cell does not.
