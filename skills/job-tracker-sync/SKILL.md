---
name: job-tracker-sync
description: Use when appending, updating or reconciling rows in the INTL/LOCAL job tracker sheet. Owns tab layout, column letters, ID prefixes, fit score and visa gate.
version: "3.1.0"
author: "Wira (generalized for public reuse)"
license: "MIT"
metadata:
  hermes:
    tags: [job-tracker, google-sheets, career, gmail-sync]
    related_skills: [global-job-hunter-pro, local-job-hunter-pro, ats-application-coach-pro]
---

# Job Tracker Sync (INTL / LOCAL)

## When to Use

Load this before any read or write against the tracker sheet `<SPREADSHEET_ID>` — new-job discovery/harvest, status flips, dedupe, deadline sweeps, Gmail inbox sync, LinkedIn or Indeed applied-jobs backfill, pre-apply screening, dead-link repair, or bulk row correction. Also load it when a tracker write has gone wrong and rows need recovering.

Sheet `<SPREADSHEET_ID>` holds two trackers. Every status change, row add, or inbox scan lands here.

## Routing rule (user-stated, non-negotiable)

| Role location | Tab | ID prefix |
|---|---|---|
| Local market (e.g. `PT ..., City, local currency salary`) | `Job Tracker (LOCAL)` | `LOC-nnn` |
| Everything else (AU/NZ/CA/GB/US/EU) | `Job Tracker (INTL)` | `JOB-nnn` |

**Route on where the job sits, not where the company is headquartered.** A multinational employer advertising a post in your LOCAL market is `LOCAL`; the same employer's home-country req is `INTL`. Read the posting's location line before picking a tab — HQ country is the wrong signal and produces rows the user has to move by hand.

If an employer could plausibly sit in either, ask. Otherwise apply the rule without asking — the user explicitly authorized adding missing rows to the correct tab (2026-12-09).

When an inbox rejection has no row in either tab, create the row in the tab the rule dictates: `JOB-nnn` for international, `LOC-nnn` for the local market. Do not ask which tab.

An acknowledgement ("we have received your application") for a role still live is also a row — append it as `Applied` with the email date. An inbox-sync request authorizes that append; gating it behind a clarify prompt strands the sync half-finished when the answer does not arrive. Ask only when the employer or the exact title cannot be read off the email.

LOCAL is **not** a mirror of INTL. It has its own `LOC-nnn` ID space and its own rows; the same 600-row shape does not mean the same content. Never propagate an INTL status flip into LOCAL — read LOCAL separately and match on employer + title.

## Layout

- INTL: header row 3, data from row 4, 25 cols A–Y. See `references/columns.md`.
- LOCAL: header row 4, data from row 5, 22 cols A–V.
- Next free ID = last data row's ID + 1. Read before writing.

**Header row drifts — find it, don't hardcode it.** The title/spacer block above the header has been extended by sheet edits (INTL has read as header row **4** with three title rows above it), so a constant silently points at a title row and every column map is off by one. Resolve it at read time: `HEADER_ROW = next((i+1 for i, r in enumerate(v) if r and str(r[0]).strip() == "Job ID"), None)`, then `assert HEADER_ROW`. Everything derived from `HEADER_ROW` (data slice, `row_of`, append target) must come from that one value, never from a second hardcoded number.

**Never take `values[0]` as the header — the tab has blank/title rows above it.** Rows 1–2 of INTL (and 1–3 of LOCAL) are spacer/title rows, and `values().get(range="A:Y")` returns a *short* first row (5 cells) that silently becomes your header map. Consequence: every `idx["Company / Employer"]` lookup misses, and the script prints 408 rows of empty strings with no error. Build the header from `v[HEADER_ROW - 1]` and slice data from `v[HEADER_ROW:]`, and assert the header actually contains `Job ID` and `Application Status` before trusting the map. Use `valueRenderOption="UNFORMATTED_VALUE"` so dates/scores come back as values, not display strings.

**Every range string needs the full sheet name.** `'Job Tracker (INTL)'!A:A`, never a short key like `'INTL'!A:A` — Sheets rejects it as `HttpError 400: Unable to parse range` and the append never happens. Keep a `NAME = {"INTL": "Job Tracker (INTL)", "LOCAL": "Job Tracker (LOCAL)"}` map and build every range through it.

### Known metadata (verified 2026-12; probe only when `spreadsheets().get()` disagrees)

| Tab | sheetId | Header row | Cols |
|---|---|---|---|
| `Job Tracker (INTL)` | 0 | 3 | A–Y data (25) + Z–AC audit block (29 total) |
| `Job Tracker (LOCAL)` | <LOCAL_GID> | 4 | A–V (22) |
| `Embassy Jobs` | 3 | — | 16 |
| `Embassy Career Database` | 4 | — | 27 |
| `Public Sector & State-Owned` | <PUBLIC_SECTOR_GID> | — | 9 |
| `Dashboard` | 1 | — | 11 |
| `Visa & Strategy Guide` | 2 | — | 9 |

Dashboard formulas read `'Job Tracker (INTL)'!$C$4:$1096` — never delete/hide the INTL tab.
Re-probing tab metadata every run wastes a round-trip; on a normal append, read **only** the ID column (A4:A) and the last row.

## Status vocabulary

`Applied`, `Not Applied`, `Withdrawn`, `Rejected`, `Expired`, `Blocked (CF)`, `Blocked (Indeed)`, `Pending`, `NOT PROVIDE WORKING VISA`. LOCAL also uses `Viewed`.

**`NOT PROVIDE WORKING VISA` (user's literal string, keep the exact casing/spelling) = the employer itself stated it will not sponsor.** It replaces `Rejected` when the refusal reason is the visa, and `Applied` when the reply is a visa refusal instead of a progress update. Two hard conditions:

1. The evidence must come from the employer/ATS and name sponsorship or right-to-work — e.g. "this position is not open for sponsorship opportunities", "we are not considering sponsorship for this role", "unable to offer Skilled Worker visa sponsorship for non-clinical positions", "unable to offer visa sponsorship for all our roles". **The employer's own job advert counts** (NHS Jobs page, employer careers site, employer Greenhouse/Lever/Workday req) — you do not need an email when the advert itself says it. A right-to-work demand inside the advert (`must already have and maintain the right to work in the UK without sponsorship`, `applicants must already have … valid work permit`) is the same class.
2. A board-side preference mismatch (`SEEK` "did not match preferences: … right to work in Australia?", Jobstreet "right to work in Australia") is **not** an employer statement — those rows stay `Rejected` and the mismatch is reported as a candidate, never written as the visa status. Same for a SEEK Pass right-to-work verification request: that is a request, not a refusal.

A generic rejection with no visa wording stays `Rejected` — do not infer sponsorship policy from the employer's industry, register status, or the country.

An NHS/UK employer answering a **cold outreach** with a no-sponsorship policy statement is still written as `NOT PROVIDE WORKING VISA` (it was never a formal application, but it is the strongest evidence available for that row), and the V note must say `Email reply to cold outreach; not a formal application rejection` so the row is not later misread as a sent application.

**`Pending` = employer replied and told the user to finish/complete the application elsewhere** (submit on the employer careers portal, answer Employment Hero screening questions, upload extra info to a UN/ATS portal, record a Pavago video). The email route did not complete the application, so the row is neither `Applied` nor `Rejected` — flip `E=Pending`, append the reply evidence to F, put the concrete next action in V. New rows of this class are appended with the same shape (E=`Pending`, no G, H=today+10).

Inbox scan for this class: query `in:inbox` for `complete your application`, `continue your application`, `additional information required`, `only accept applications via`, `careers portal`, `screening questions`, `incomplete job application`, plus acknowledgement subjects. Classify on the cleaned body, and ignore the two false-positive families that show up every run: the user's own cold-outreach threads answered by a generic auto-reply (Thales/Genesis/Rolls-Royce acknowledge the email but the "apply on our portal" line is the standard footer — still valid to flag, it means the email did not count as an application) and job-board marketing mail (foundit/Toptal/RemoteJobs "action required" = profile spam, never a job row). Do not invent new strings (e.g. `Unlikely to progress`).

`Expired` is the user's word for a posting that no longer exists anywhere and could not be re-found — it is a terminal status, distinct from `Withdrawn` (user declined) and `Rejected` (employer declined).

**`Apply Channel` (col W) vocabulary:** `Direct email (published)`, `Direct email (pattern (MX ok, unverified))`, `Official ATS`, board name. A published employer/HR address is a legitimate channel alongside the ATS, so a posting that redirects to a careers page is not an automatic skip — but a `pattern` address is a guess (no SMTP handshake is possible locally) and must never be promised as deliverable. The agent drafts application emails; the user sends them.

**Dashboard does not count `Screening / HR Call` as an interview.** `H5` sums `Technical Interview` + `Final Interview` + `Offer Received` only; `Screening / HR Call` is folded into `F5` (Applied). So a newly logged interview row leaves `H5` at 0 — say that explicitly in the report instead of implying the tracker now shows an interview, and propose either relabelling the status or patching `H5` (a Dashboard change needs GO).

## Sponsorship columns R/S are licence, not a promise

`Visa Sponsorship Pathway` (R) and `Immigration Eligibility Verified` (S) as harvested from sponsor boards record **employer-level register presence** — "this company holds a sponsor licence". They never prove the requisition is sponsored, and a tab full of `Home Office licensed sponsor` cells is not a tab full of sponsorable roles: NHS trusts, councils and retailers are licensed and still refuse every back-office post. When the user asks whether the rows are genuinely sponsorable, that is a **text audit against each employer's advert**, not a re-read of R/S — full procedure, regex families, boilerplate filter, tiering and the Z:AC writeback in `references/sponsorship-evidence-audit.md`. Summary line for any report: *only rows whose own advert states sponsorship (or an employer email does) are confirmed; the rest are unverified, and "advert silent" is the largest bucket.*

## Scoring col N: use `scripts/score_match.py`, never eyeball

`score_match.py` scores a JD against the CV on five axes (role / seniority / tools / qualification / language), each 0–100, mean = percent, then applies caps so a blocker can't be averaged away. Run it as a script for its self-check; import `score()`/`fmt()` when filling rows. **`score()` returns a dict — `fmt()` takes a number.** `fmt(score(jd))` raises `TypeError: '>=' not supported between instances of 'dict' and 'int'`; the axes and `pct` live in the dict, so call `fmt(r["pct"])` and read `r["axes"]` / `r["caveats"]` for the col V provenance string. Tenure is yours to configure, not the script's to assume: `candidate_years()` reads `EXPERIENCE_YEARS`, then `total_work_experience` from `experience_years.json`; with neither set the seniority axis is judged against the JD alone and says so.

Hard caps (applied after the mean): off-field title → 45; mandatory non-English language → 45; director/VP/CFO title → 72 (or `GATE - 1` if you lowered the gate); right-to-work/citizenship/no-sponsorship gate → 35–40; mandated physical location → 55.

**A cap that fires on a negation trap is the scorer's bug, not a verdict — read `caveats` before writing col N.** Sponsor-aggregator pages say `no sponsorship restrictions` / `sponsorship available`, and a naive `no (visa )?sponsorship` regex reads that as a refusal and buries a sponsorable role at 35%. The script now guards the phrase with a negative lookahead, but any `rtw_blockers` hit still deserves a one-line check: `re.search(pat, jd)` on the exact matched substring and read its surroundings. If the cap came from a false hit, store the **raw mean** in col N, and put the override in col V verbatim (`Score 93% (...) - score_match.py raw capped 35% on the phrase 'no sponsorship' which here is the aggregator's line 'no sponsorship restrictions', not a refusal; override is mine and logged`). Never silently overwrite a cap and never write the capped number as if it were the truth. Language is its own axis at 15/100 when a non-English language is required (a `Languages:` label alone is enough — one Québec row read `Languages: French`), 90 when "English or French", 100 when English only.

Score provenance goes into col V: `| Score 88% (role 100, seniority 90, tools 100, qual 90, lang 100) — JD read from <url>`. Never write an N without it, or the score is unauditable.

**Never score from the listing card.** The 2026-12-14 sweep scored 231 rows from cards; only 5 cleared 80%. Fetch the advert body and check the title actually appears in the fetched text before trusting it (2 of 222 failed that check and were still scored only because the body carried the role).

### Ads you cannot fetch (do not fake a score)

| Site | Behaviour | Action |
|---|---|---|
| seek.com.au, id.jobstreet.com | Cloudflare 403/429 in requests *and* browser; `web_extract` 404s | leave N blank, note `Advert unreachable (Cloudflare)` |
| sponsorhire.co.uk expired posts | 410 Gone | status `Expired (dead link)`, do not score |
| sponsorhire.co.uk live posts | 200, 2.3–4.8 KB, advert sits between `From the advert` and the board chrome | safe to score |
| michaelpage.com.au | 410 when withdrawn | `Expired` |

A title-only estimate (no JD body) is capped at 72% by the exhaustiveness penalty, so it can never sneak past the 80% gate.

## Match Score ≥ 80% is the entry filter (user rule, non-negotiable)

**Only postings scoring ≥ 4/5 (≥ 80%) get a row.** Below 80% → discard. No score → discard. Exactly 80% passes. Detail + scoring rubric: `references/match-score-threshold.md`.

Col N has three coexisting formats and all must be normalised before comparison: bare `5` (5-point scale → 100%), bare `84` (percent), and `High (88% - 4.4/5.0)` (percent inside text). A bare `-3…5` is the 5-point scale; a bare value above 5 is already a percent. Never eyeball it — `4` = 80% but `84` = 84%, not 16.8. Use `score_pct()` from `scripts/harvest_gate.py`.

Report the funnel every sweep: `fetched → scored → ≥80% → gate PASS → NEW appended`, plus the explicit drop counts. A silent drop reads as "search found nothing".

## Multi-board sweeps: one entry point, one ledger

Replace a chain of `sweepN_discover / fetch / gate` scripts with a single sweeper that keeps its own ledger. Shape worth copying:

```
$PY sweep.py                  # daily: every listing page in the registry + cached ATS
$PY sweep.py --full           # weekly: whole occupation catalogue
$PY sweep.py --ats | --no-ats | --only <board>,<board> | --limit-fetch N
$PY sweep.py --selfcheck      # offline asserts, no network, no sheet
$PY append.py out/sweep_new.json   # stage 4: write + read back
```

- **Ledger before fetch.** A SQLite file `out/sweep.db` with `seen(url PK, source, first_seen, verdict, score)`. A URL is fetched once ever; a second run the same day prints `0 unseen` and finishes in seconds. This is the single biggest lever — measured 1,582 fetches / 30 min for 14 rows before, ~343 fetches / 36 s after.
- **Title prefilter on the slug, before the fetch.** Extract the title from the URL slug, prescore it, keep `pass` and `seniority` (body needed), and keep opaque numeric slugs. Measured on one board: 548 kept / 850 dropped of 1,398 links.
- **Per-host throttle plus a small worker pool.** A single global worker count is what produces 429 storms: two boards at 12 workers got 99 × 429 from one host, while `GAP = {board_a: .25, board_b: .5, board_c: 1.5, board_d: 1.0}` + 10 workers ran clean.
- **ATS JSON with a ~20 h cache.** The full ATS pass measured 86 s for ~2,700 postings / ~280 finance-titled. Cached rows must still pass the ledger, or they come back as `new` every run.
- **`DEFAULT_OFF` for boards measured at zero yield.** Keep them reachable via `--only`; do not pay for them daily.

**Report the funnel per source, not just the total.** `fetched → prescore pass → gate pass → ≥80% → NEW appended`, plus drop reasons per board. A board that yields 0 is a finding, not a bug: state it (`320 links → 0 gate passes: local-language ads, no sponsorship wording`) so a future sweep does not spend calls hoping for rows.

**Per-board extraction quirks live in `references/discovery-sources.md`** — read it before writing a parser for any board. The recurring trap is trusting a generic regex: company/city/licence fields sit in board chrome (breadcrumbs, `<h1>` templates, plain-text label blocks), and a naive `Salary:`/`<h2>` regex returns the pay string as the company name or a subscription price as the salary. When a board supplies `Licensed sponsor:` / `Licensed since`, parse the extracted *text*, not the HTML.

**No per-sweep markdown log.** Sweep results belong in the sheet and in the session report; a dated `sweep-<date>.md` is a duplicate that goes stale. Durable learnings go into this skill or `references/`.

## Mandatory gate: NO discovery row without `scripts/harvest_gate.py`

Every harvested URL gets fetched and screened **before** it becomes a row. The script returns `PASS / CAUTION / BLOCKER / DEAD / UNVERIFIED` per posting plus `lang_blocker`, `deadline`, `city`, `region`, `onsite`, `visa_field`, `visa`, `named_employer`, `who_text` for cols M/R/S/U/V.

```bash
PY="<PYTHON_WITH_GOOGLE_CLIENT>"
"$PY" "<SKILL_DIR>/scripts/harvest_gate.py" rows.jsonl --out gated.jsonl
```

`rows.jsonl` = one line per candidate `{"id","company","title","url","source"}`. Report the funnel `fetched → PASS → CAUTION → BLOCKER → DEAD`; a sweep that appends blocked/dead rows is a failed sweep. Full rules: `references/discovery-gate.md`.

Non-negotiables from that gate — these are the mistakes that put a French-only job in the tracker (a Québec posting by a French-language agency, `Languages: French`):

1. **Read the ad's language requirement.** Structured boards (lmia.ca, Job Bank) print a `Languages` block — that block IS the requirement. A language the user does not speak, with no `or English`, is a **BLOCKER**: do not append the row. `English or French` passes; `French` alone does not.
2. **`Pending LMIA` is never col S `Yes`.** lmia.ca's own text is *"has applied for a Labour Market Impact Assessment … once the application is approved"* = filed, unapproved. Write `Pending LMIA — NOT yet approved` in S and put the caveat in V.
3. **Deadline comes only from the ad's closing field** (`Applications ends`, `Closing date`, `Apply by`). Never regex `Published on` — that logged an ad ending 09 Oct 2026 as live.
4. **Strip ` at <Company>` from the title.** Detail pages carry `<h1>Title at Employer</h1>`; 139 of 231 rows in one sweep got the employer spliced into col C.
5. **Blank city on a UK/AU board is normal.** Only structured CA boards print a parseable `Location City, Region`. Never guess a city to fill the cell.
6. **`410 Gone` is a real withdrawal, not a WAF block** — but still run the repost-search step before `E=Expired`.
7. **A repost candidate only counts when the fetched page itself carries both the employer and every title token AND is not an aggregator/mirror.** A web search for `"<title>" "<employer>" jobs` returns mirrors (`restless.co.uk`, `jobs24.co.uk`, `glassdoor` search pages, `jooble`, `jobstore`, `thesun`), board search-result URLs (`/search`, `/job_list`, `/employer/`), and same-named roles in the wrong country (a big-four `Senior Accounts Payable` query returned the same firm's **Malaysia** entity). Reject all of those and only then set `E=Expired` — a mirror row silently becomes `Not Applied` against a page that cannot be applied to.
8. **A right-to-work bar is a BLOCKER, and keyword vocabulary is the only thing that catches it.** `visa_gate(txt)` returns `open` / `barred` / `silent` — no model judges the ad, so a gap in the vocabulary writes a barred job into the tracker as a live candidate. Red wins over green in the same ad. `silent` is not a pass: it routes to the sponsor-register check and is written `Not stated in advert — check register`. Every new phrasing needs a case in `harvest_gate_selftest.py`. Phrases that already slipped a narrow regex: `eligibility to work in <country>`, `full working rights`, `unrestricted eligibility for employment`, `do not apply if you are not authorized to work`, `permanent residency within <country> is required`, `does not qualify for certificate of sponsorship`.
9. **An employer that is not named is not a row.** `has_named_employer()` blocks `(name withheld — client)`, `Board (employer hidden)`, `Private Advertiser`, `Confidential (employer not disclosed)`. A named agency passes (`Michael Page (Client Undisclosed)`) — it is a real, contactable employer. An anonymised row cannot be applied to or matched against an inbox reply.

After the append, verify the *written* rows too: fetch back A:Y and re-run the language/deadline assertions against what actually landed in the sheet.

## Deadline sweep (auto-withdraw expired `Not Applied`)

Col U does **not** hold a parseable deadline for most rows. Distribution seen on INTL (335 `Not Applied`): 298 blank, 11 `Not stated`, 8 `Rolling`, 5 `Rolling (posted YYYY-MM-DD)` / `Open (Updated YYYY-MM-DD)`, 1 `Open until filled`, plus ~24 bare **Google date serials** (e.g. `46371` = 2026-12-15, epoch `1899-12-30`).

Rules:
1. **Only integers read as deadlines.** A `UNFORMATTED_VALUE` read returns the serial as a number; treat any cell matching `^\d+(\.\d+)?$` as a real date. A date regex over `Rolling (posted 2026-12-10)` matches the *posting* date and would wrongly withdraw a live role — that false positive is the trap.
2. Everything else (blank, `Rolling`, `Not stated`, `Open until filled`) is unverifiable → skip and report the count, never withdraw.
3. Write `E=Withdrawn` + append to V `[Auto-withdraw YYYY-MM-DD] Deadline <ISO> passed before application.` Verify by re-reading A and E per row.

## Writing rules

1. Read target range first; assert `col A == expected Job ID` before any write. Abort on mismatch. **A list index is not a sheet row number.** Build `row_of = {str(r[0]).strip(): i+1 for i, r in enumerate(v) if i >= HEADER_ROW and r and str(r[0]).startswith("JOB-")}` from a full-column read inside the writing script, and address rows by that map. Deriving the row from a JSON dump's offset, or from `enumerate` on a range that starts below row 1, silently targets the wrong row — the `assert col A == expected Job ID` catches it, so keep the assert inside the loop rather than on one representative row.
2. Col V (notes) holds pre-existing JD text. APPEND with `\n`, never overwrite.
3. Evidence note format: `[Rejected YYYY-MM-DD] <source>: "<exact quote>"`.
4. `USER_ENTERED` batchUpdate; verify by re-reading A:E of touched rows and printing status counts. `batchUpdate` returns `totalUpdatedCells` but **no `updatedRanges`** — do not gate on it. Verify with `values().batchGet(ranges=<the exact range list you wrote>, valueRenderOption="UNFORMATTED_VALUE")` and diff cell-by-cell against the intended values, then read the Dashboard stats cells (`B5`, `F5`, `H5`, `J5`) so the report quotes live numbers.
**`values().append` with `insertDataOption="INSERT_ROWS"` can land the row at the TOP of the sheet, not the bottom — read the returned `updatedRange` before believing it.** On the INTL tab it has written to `A1:Y1`, above the title rows and above the header at row 4: the row survives, but every header-relative read and the frozen-header layout break, and the ID column silently gains a row that lives outside the data block. So: after any append, parse `updatedRange`, and if its start row is `<= HEADER_ROW`, delete that row with `deleteDimension` and write the row explicitly with `values().update` at `range='<tab>'!A{last_data_row+1}:Y{...}`. Verify by reading `A1:Y5` back and asserting `v[0]` is the title row and `v[3]` is the header. Prefer `update` at a computed row over `append` whenever the sheet has merged title rows above the header — `append`'s table detection is what guesses wrong.

5. New rows come in two shapes. **Applied row:** A ID, B Employer, C Title, D Country, E `Applied`, F `Submitted`, G Date Applied, H = G+10, I URL, O HR email, P Source, Q Industry, V note. **Discovery row (`Not Applied`, e.g. sponsor-board harvest):** A ID, B Employer, C Title, D Country, E `Not Applied`, G/F blank, H = today+10, then ALSO populate the sponsor columns the row exists for — R Visa Sponsorship Pathway, S Immigration Eligibility Verified, T Posted/Checked, U Deadline, W Apply Channel, X Work Type, Y Salary — plus K (tailored-CV prompt), L Role Cluster, M City, N Match Score. A discovery row with R/S blank is the bug that made the harvest pointless. **Row width stops at Y even though the grid now runs to AC:** Z–AC is the sponsorship-evidence audit block (see the R/S rule above). Write `A{r}:Y{r}`, never `A:AC`, or a new append blanks the audit cells of that row.
6. `S` (Immigration Eligibility Verified) must state the evidence, not a bare `Yes`: `Yes — employer on official sponsor register (36 visas 2025)` for a register hit, and `Pending LMIA — NOT yet approved` for a Job Bank row where the employer has only *filed*. Register presence is not a promise to sponsor this particular requisition — say so in V, never upgrade it to a guarantee. Absence of evidence is written as absence: `Accredited employer (INZ snapshot) — ad carries NO visa wording` or `No LMIA mentioned — verify work authorisation`. Employer-side accreditation is licence, not offer. Board-specific proof per source: `references/discovery-sources.md`.
7. Write follow-up dates as literal ISO strings (`2026-12-20`), not formulas like `=G{r}+10`; the column is read by other tools and a formula string renders as text in some consumers. **Compute H per row from that row's own G — never set one batch-wide follow-up value.** A batch of two applied rows with different G dates silently gets the wrong H on the older row, and a follow-up date is a scheduled action, not a cosmetic cell: after the append, diff `H - G` per touched row and patch any row that is not +10.
8. **Grep the tab for the employer BEFORE appending.** Normalize (lowercase, drop parenthesised segments, drop `pt/pty/tbk/ltd/inc/group/plc/llc/limited/uk/australia/new zealand/nz/recruitment`, strip non-alnum) and then require that the two normalised names be *equal*, or that one be a prefix of the other — never a bidirectional substring test. `if probe in existing or existing in probe` silently merges unrelated employers (`Wood` inside `Huntingwood`, `Mit` inside `Summit`); a missed duplicate costs one wasted row, a false duplicate costs a row that never gets written. A discovery run routinely re-finds a role already tracked as `Not Applied` (same employer, same req). When found, append the fresh evidence to that row's V (`[2026-12-10 SponsorJobs re-check] ... visa count/status, role OPEN`) instead of adding a second row — the tracker's value is one row per requisition, and duplicate rows split the status history.
9. **Skip anything already applied to (user rule, non-negotiable).** If the employer+role family already sits in either tab with `Applied`, `Rejected`, or `Withdrawn`, do not write a new row even when the requisition differs — report it as "skipped, already applied". Only `Not Applied` rows get evidence appended.
10. **The ID column moves under you — never number from a stale probe.** Another process (parallel harvest, inbox sync) can append rows between your probe and your write. Compute IDs inside the same script that appends: re-read `A4:A` fresh, take `max+1`, assert no collision with that set, `append` — one assertion failure is cheaper than 12 rows landing on someone else's IDs. If it fires, re-number from the fresh max and retry once; ditto before renumbering a delete (`Counter` uniqueness check after).
11. **A withheld employer name is written as withheld.** Boards that front for an agency (482jobs, some Job Bank third-party posts) expose no company. Col B becomes `(name withheld — <sector> client)` and col S carries the validation caveat. Never guess or infer a company name from the ad body.
12. **A shortlist reported in chat is not the deliverable — append it in the same turn.** Every "update" request ("update terbaru", "cari lowongan baru", refresh, sweep) authorizes the append immediately: harvest → dedupe → append → read back → report. This is standing user policy: *"tiap saya minta update kamu wajib selalu append"*. Do NOT stop at a dry-run table and wait for GO on a discovery/append run — that reads as unfinished work and triggers "kok belum masuk sheet?". A dry run is a self-check inside the script (counts + next IDs printed), not a checkpoint handed to the user. Read-only discovery forbids *submitting applications*, not writing tracker rows.
13. **Bulk multi-row repair (dozens of cells across dozens of rows) needs a different guard than an append — verify by ID, not by offset, and tag your writes.** An append is one `updatedRange` you can read back; a 100-cell `batchUpdate` built from a row map can silently land every cell one row off if anything shifted between the read and the write (the user's own dedupe/delete and Gmail sync run on the same tab while you work). So: (a) build `row_of` from a fresh full-column read *inside the same script that writes* (rule 1's map, not a cached `rows.json`); (b) before writing, assert `row_of[id]`'s col A equals `id` for every row in the batch — an offset error shows up here as a mismatch list, not as corrupted data; (c) put a unique marker in every note you append (`[Dead-link recovery YYYY-MM-DD]`, `[Status check YYYY-MM-DD]`) so collateral writes are greppable afterwards; (d) after writing, re-read A:Y and check each touched row's col A still equals the intended ID, and diff against a saved baseline. When the offset has already happened, do not try to hand-undo cell by cell from memory — recover the baseline and rebuild the patch: `references/sheet-drift-recovery.md`.
14. **Never use your own previous dump as the "before" state for a damage check.** The tab also carries the user's own edits (dedupe merges, Gmail-sync status flips, manual deadline changes). Diffing live against a stale dump reports all of those as your damage and buries the real ones. Diff against a timestamped baseline (Drive revision) and attribute each difference before "fixing" it — reverting the user's own `Applied`/`Not Qualified` edits is worse than the original bug.
15. **"Cari lowongan baru di luar yang sudah ada di tracker" is a DELTA request, not a search request.** Deliverable = rows that are (a) live, (b) gate-passing, and (c) absent from the tab. Pull the full tab first (`out_INTL.json` / `out_LOCAL.json` dumps so the dedupe survives across runs), then sweep, then print `TOTAL postings → prescore kept → gate passed → NEW vs tracker` as the headline numbers. A sweep that ends at "0 new" is a valid answer only with those counts attached; without the funnel numbers it reads as a broken search.
16. **A junk/title filter must survive a rebuild of the candidate set, and must not eat finance roles.** Rebuilding the merged candidate JSON from the raw harvest (rather than from the enriched file) drops the `OFFTrack` step, so previously-pruned junk returns — re-apply every filter stage in the rebuild script, or rebuild from the enriched output. `Controller` qualifiers are the tricky half: `Playout`, `Security`, `Material`, `Import Export`, `Hire`, `Workshop`, `Document`, `Data`, `Traffic` = not the user's field, but **`Project Controller`, `Cost Controller`, `BOM Cost Controller`, and `Accounting Technician` ARE finance roles** — pruning them removes real candidates and needs a restore pass with fresh IDs. When a prune run's drop list contains any project/cost controller, stop and check that list before executing the delete.

17. **A batch that appends N rows must increment its own ID counter — a fresh read cannot see your pending writes.** Building `batchUpdate` data and re-reading `A:` per row inside the same loop hands every row the same `max+1` (two rows landed on the same `JOB-nnn`), and the collision only surfaces later as a duplicate ID or a row you must renumber by hand. Either `update` each row and stop the loop between them, or compute `base = max(...)` once and use `JOB-{base+1+i}` per row with an assertion that none of the planned IDs is already in the tab. Filter the ID column with `startswith("JOB-")` / `startswith("LOC-")` before `int(re.sub(r"\D","",x))` — the column carries blank and note rows, and a bare non-empty filter raises `ValueError: invalid literal for int() with base 10: ''` halfway through the batch.
18. **LOCAL is 22 columns A–V: the note column is V, not W.** Copying the INTL 25-column row layout into LOCAL puts the note in W (past the end of the tab) and pads cells that belong to nothing. Build each tab's row from its own width (`25 if INTL else 22`).
19. **A status-only read-back cannot detect a wrong-row write — verify the row's identity too.** An off-by-N row lookup writes a perfectly valid `Not Applied` / note into the neighbour row above and the status check passes, so the bug ships silently and only surfaces when the user notices an `Applied` row that lost its history. Every post-write verification must read back `B:E` (company, title, status) and assert `norm(B)`+`norm(C)` equal the job you meant to write *before* comparing the status; abort with the row number in the message. Never derive the sheet row from a helper that is not explicitly told the tab's header row (`HEADER_ROW = {"INTL": 3, "LOCAL": 4}`): a reader that starts AT the header makes `index + 1` target the header or the row above for every tab whose header is not row 1.
20. **A tab sitting at its grid capacity refuses the next row — grow the grid first, then write.** A `values().update` at `last_data_row + 1` dies with `HttpError 400 ... Range (...) exceeds grid limits. Max rows: N, max columns: M` once the sheet's `rowCount` equals the last populated row. Read `spreadsheets().get()` grid properties for the tab and, when `last_data_row + 1 > rowCount`, send `batchUpdate` with `appendDimension {dimension: ROWS, length: 1}` (frozen rows/columns survive) before the `values().update`. **Then number the ID yourself in a hand-rolled writer:** a `plan()`-style helper fills a blank col A with `max+1`, but a custom `values().update` writes the blank straight through and the row lands with no ID. A verify that prints only B–V reports success on a row with no ID, so assert `A == <next ID>` and `E == status` on the read-back; when A came out blank, patch it with a one-cell `values().update` and re-read A:V before reporting the row as written.
21. **A block that has already landed above the header is repaired by deleting its rows, not by editing them.** Read the block back and assert its col A is exactly the IDs you meant to append (a wrong-range delete is unrecoverable), `deleteDimension` that range with the sheetId, re-read to confirm the header is back at its row, then re-append anchored at the header. The row-count/status distribution is only trustworthy after the header assert passes — a scan that builds `row_of` from a fixed `HEADER_ROW` fails as `header moved`, which is the intended tripwire, not a bug to work around.
22. **Verify dates with `FORMATTED_VALUE`, not `UNFORMATTED_VALUE`.** G written as a Google serial (a bare `USER_ENTERED` int, or an ISO string) reads back as a float under `UNFORMATTED_VALUE`, so diffing that number against an intended ISO string reports a false `VERIFY FAILED` on a correct write. Read the touched ranges back with `valueRenderOption="FORMATTED_VALUE"` for the date columns, or convert serial → ISO against base `1899-12-30`, and keep `UNFORMATTED_VALUE` only for the numeric columns (N score, U deadline serials).
23. **Set F once per row, or the evidence note is lost.** F carries the canonical word (`Submitted`) *and* the `[Gmail Sync …]` evidence. Writing them as two separate ranges in the same `batchUpdate` makes the second overwrite the first — the row ends up with the note only, or with `Submitted` only. Build the single combined value (`Submitted\n[Gmail Sync …] …`) in Python and write it once; after a note was already appended in an earlier run, read F first and concatenate with `\n` rather than re-sending the word.
24. **Company names in the sheet drift, so exact-match dedupe misses.** `norm()` gives the same string for `"<City> Health Trust (CHT)"` and `"<City> Health Trust Cht"` only when the parenthesised suffix is handled on both sides — a title-cased older pass drops it on one side only. Use `same_co(a, b)`: equal after `norm()`, or one a prefix of the other once both exceed 8 chars. Apply it on both sides of the key comparison, not only when grepping the tab by employer.
25. **An application confirmation matching a row still `Not Applied`** → flip `E=Applied`, `G` = confirmation date, `H` = max(G+10, today), and say in the note that the row was `Not Applied` before. This is the normal shape when the user applies off-tracker: the confirmation is the only proof the application exists, so `Not Applied` is stale data, not a contradiction. Still requires the same employer+title tier match — a confirmation for a sibling req stays `Not Applied` and goes to the residue list.
26. **Greenhouse/Ashby mails: the ack and the reject are two different bodies, so read both.** The acknowledgement carries the employer but often not the title (`Thank you for applying to <X>`); the rejection body carries the title but not always the employer. Pair `Thank you for applying to <X>` (ack) with the title inside the reject body to build the `(company, title)` key before matching — reading either mail alone yields a key that matches nothing and the row silently stays unflipped.

Ready-made: `scripts/safe_append.py` implements this whole list — header-anchored `values().update` (never `append`), ID numbering that keeps the tab's own zero-padding, width check per tab (25 INTL / 22 LOCAL), collision + in-batch duplicate asserts, `appendDimension` when the tab is at its grid limit, and a read-back that compares the ID **and** the title cell. `--selfcheck` runs offline. Set `TRACKER_SHEET_ID` and `TRACKER_TOKEN` in the environment, then `safe_append.py rows.json --tab "Job Tracker (INTL)"` to plan and `--commit` to write.

## Match tiers: score the pair before writing, stop at the first hit

Score every candidate row as `1 = normalised employer equal AND normalised title equal`, `2 = employer equal AND one title contains the other`, `3 = anything looser → reject, do not write`. A confirmation mail's employer+title should be added to a row only at tier 1 or 2. Loose token-overlap across the whole tab is not a matcher: on a ~1,000-row tab it flagged 427 rows with 310 multi-hits, which is noise, not signal. Tier-3 near-misses go in the residue list for the user, never into `E`.

## Dedupe sweep (user-requested "hapus duplikat")

Match on `(norm(company), norm(title))`, where title normalization strips `[...]` req tags and `(...)` qualifiers. Within a group, decide in this order:

1. **Same URL → duplicate.** Keep the row with a status + date applied (`Applied`/`Rejected`/`Withdrawn` beats blank).
2. **Board-index URL vs real posting URL → duplicate.** Weak sources are `sponsorhire.co.uk`, `visasponsor.jobs`, `*/my-activity/applied-jobs`; keep the employer/NHS/Job Bank/SEEK posting URL.
3. **JobStreet/SEEK applied-list rows (`/my-activity/applied-jobs`) are never a posting.** They bookmark the same application already written from the real posting — always merge.
4. **Different req IDs / different cities / different countries → NOT a duplicate.** Agency `JN-0001123` vs `JN-0001188` pairs, hotel-group reqs `25100400` vs `25139694`, project-services reqs `5182` vs `5404`, the same employer's AU and NZ reqs, `Payroll Officer` vs `Payroll Officer (Temporary)` all stay.
5. **When merging, do not lose state.** Append `[Dedupe YYYY-MM-DD] Merged duplicate row <dropped ID> — status X, date applied Y` to the kept row's note, and upgrade status *only* upward (`Applied` beats `Viewed`/`Not Applied`/`Withdrawn`). Never downgrade.

Back up both tabs to CSV in `cache/scratch/` first, then `deleteDimension` in descending row order from a fresh `A:` read. **Never renumber surviving IDs** — gaps are correct. Verify after: no duplicate IDs, no residual `(company,title)` group, status counts printed.

Ready-made: `scripts/dedupe_tab.py` — set `TAB`/`FIRST`/`LAST`, run with a python that has `googleapiclient`; it prints the keep/drop decision per group before deleting and sorts the delete list descending.

**`deleteDimension` deletes by index, and indices shift on every delete — sort the row list DESCENDING before sending the batch.** An ascending `[row 703, 715, 740, …]` batch removes the first row correctly, then deletes rows 714/739/… — one row off for every subsequent entry. The symptom is not an error: `batchUpdate` succeeds, the row count looks close, and the damage only shows up as *missing good rows plus surviving bad ones*. After every delete, re-read and assert the surviving set is exactly `before - intended_drop`; never trust the count. Keep one `delete_rows(tab, lines)` helper that sorts internally and route every deletion through it.

**`valueRenderOption="UNFORMATTED_VALUE"` returns a `=HYPERLINK(...)` cell's DISPLAY LABEL, not its URL.** So a dedupe keyed on the URL column matches nothing and silently re-appends every candidate — the tab grows while the script reports success (`candidates missing: 0` because the key set was empty). Never dedupe an append on the URL column alone: key on `(norm(company), norm(title))` against a fresh full read, and treat the URL only as a secondary check. If a reconcile run reports `missing from sheet: 0` but the row count jumped by the full candidate count, the URL read is the bug.

**Reconcile = delete extras, repair fields, re-append missing, in that order, each step re-reading first.** After a bad dedupe fills the tab with duplicates, `delete` only rows whose `(company,title)` repeats (keep the earliest, which carries the original ID), then re-append candidates genuinely absent, then `batchUpdate` the field repairs (city/work type/pay). Doing repair before the delete writes to rows that are about to vanish.

## Job Bank Canada: "Show how to apply" → HR email harvest

`curl`/`requests` **cannot** read this section: `#applynowbutton` is a JSF ajax submit (`jsf.ajax.request`, `execute:'jobid'`, `render:'showScoreGroup'`), and replaying the POST with `jakarta.faces.ViewState=stateless` returns 410/empty. Job Bank also 200s the *expired* stub to plain curl, so a size check lies. Use a real browser:

1. `uv venv _jb/venv && uv pip install --python _jb/venv/Scripts/python.exe playwright` — agent install venvs often ship without `pip`, and system python has no playwright. Launch with `channel="msedge"` so no browser download is needed.
2. goto the posting, click `#applynowbutton`, wait ~3.5s, then click `#htaAdditionalWays` (text fallback `text=Additional ways to apply`). That toggle is what reveals email / mail address / phone / online portal.
3. Read `inner_text('body')`, slice from `body.find("How to apply")` for ~2000 chars. Sections appear as `By email` / `By mail` / `By phone` / `In person` / `Online` followed by the value, then `What you must include in your application:` and `Advertised until`.
4. Harvest all of it into col O (`<channel> — <value>`), and put the required-documents list in col V, not O.

Also expect `410` rows: Job Bank ads expire and employers **repost the same role under a new jobid**. Search `https://www.jobbank.gc.ca/jobsearch/jobsearch?searchstring=<employer>` in the same browser session and pick the ad whose title matches; then rewrite col I to the new jobid and record the original id as dead in V. Search returns 0 for many employers — say "repost not found", don't claim the role is gone forever.

**Every Job Bank ad carries verbatim:** `Do not apply if you are not authorized to work in Canada` — record it in V so the row isn't mistaken for a sponsorship route.

## Inbox rejection scan

Gmail query set (run all, dedupe by message id):

```
subject:(unfortunately OR unsuccessful OR "not progressed" OR "not moving forward" OR "other candidates" OR "not shortlisted")
subject:("application update" OR "application status" OR "your application")
"we regret to inform" OR "after careful consideration" OR "keep your CV on file" OR "talent pool"
(`"position has been filled" OR "role is now closed" OR "hiring freeze"`)
"not been selected" OR "unsuccessful on this occasion" OR "not selected for interview"
("unlikely to progress" OR "did not match your preferences" OR "tidak akan mengalami kemajuan" OR "belum dapat dilanjutkan")
```

**SEEK / Jobstreet relays are the highest-yield family and need a separate pass.** They arrive as one email per application with subject `Application update for <title> at <employer>` (or `Pembaruan lamaran untuk … di …`) and the decision buried in a boilerplate body. Harvest them by parsing the *subject*, not the body: `re.match(r"Application update for (.+?) at (.+)$", subject)`, then read the body only to classify closure vs ack (`unlikely to progress` / `tidak akan mengalami kemajuan` / `belum dapat dilanjutkan` = closure). These carry no posting URL but do carry the exact employer+title pair, so they match tracker rows cleanly and also expose rows the tracker never had.
```

Match on a normalised `(company, title)` for the rejection class too — normalise by lowercasing, stripping `[...]`/`(...)` segments and the noise words `pt pty tbk ltd inc llc plc group limited corp co the of and recruitment australia new zealand nz uk ireland`, then collapsing non-alnum. This is what makes `<Firm> in <Country>` meet `<Firm> <Country>` and `Private Advertiser` meet its SEEK `advertised by Private Advertiser` line; a raw `in` test misses both.

Classify on the **cleaned body**, not the subject and not the regex hit alone. Strip `<style>`/`<script>` blocks and CSS before matching.

### False-positive traps (real cases)

| Pattern | Looks like rejection | Actually |
|---|---|---|
| "unfortunately we are unable to contact each applicant individually" | reject | acknowledgement |
| "keep your details on file" + "future opportunities" | reject | polish on a real ack |
| an ATS ack saying "the hiring team will now review" | — | live |
| a recruiter ack saying "we will assess your suitability shortly" | — | live |
| "we are unable to contact each applicant individually" | reject | volume disclaimer inside an ack |
| a board auto-mail saying "unlikely to progress further" | — | a real closure, so this one IS a reject |

Rule: a rejection must explicitly close this application ("not successful", "not shortlisted", "decided not to proceed", "not been selected"). Mere regret-language about uncontactable applicants is not a rejection.

### One employer, several rows

A single employer can hold several live requisitions at once — same title, different city, project or licence scope. Match the email's **job title** to the row title before marking; an email for "Project Accountant — Telco NZ" must not reject "Project Accountant — Telco AU". When no row title matches the email title, say so and leave `Applied` alone — do not force the closest row.

### What an inbox sync writes (three classes, one pass)

1. **Rejections** → `E=Rejected`, append `[Gmail Sync YYYY-MM-DD] Rejected <date> — <source>: "<exact quote>"` to F, clear H. When the rejection text carries an employer-side sponsorship refusal, write `E=NOT PROVIDE WORKING VISA` instead (see Status vocabulary) and say in the note that the status moved `Rejected → NOT PROVIDE WORKING VISA` because the reason is the visa.
2. **Backfill dates** on rows already `Applied` with blank G: `G` = email date, `H` = G+10. An ack email is the only reliable apply date for `Applied`-with-no-date rows; this is a large share of them.
3. **New `Applied` rows** for acknowledgements with no existing row (email date → G, H=G+10, F=`Submitted`).
   - ATS acks routinely carry **no posting URL** (SEEK relay, Employment Hero notify, PageUp tokenized link). Leave col I blank and state in the note `Posting URL not in ack email` — never synthesise a URL or reuse a tracking link that expires.
   - A relevant red flag in the ack/JD (e.g. "no visa sponsorship available for this position") does **not** block the row: the application was already sent, so write `Applied` and record the flag in the F note.
   - Write the note once, in F. Do not paste the same paragraph into W (Action Notes); W is for a distinct next action, and duplicating F there just doubles the scroll.
4. **Interview invitations** → new row (if none) with status `Screening / HR Call`, G = invite email date, follow-up date = the booked interview date (ISO), and the Calendly/booking link in col I when the ack carried no posting URL. Note quotes the recruiter name + email and the slot in both timezones. Read the user's own reply in the thread for the booked time — the invitation alone only gives the scheduling link, and the interview date must come from the confirmation, not from the invitation's `Date` header.

Match emails to rows by employer token AND title, not by employer alone: a `search_files`-style substring probe over the whole row returns sibling reqs and produces confident wrong pairs. Report counts per class plus the post-write status distribution read back from `A4:E`.

**Close the report with the residue as a numbered decision list, not as prose.** Inbox sync always leaves three groups the agent should not decide alone: (a) rows flipped to a stronger status on weak-but-plausible evidence (cold-outreach policy replies), (b) emails that state a closure but only via board preference mismatch (kept `Rejected`), (c) rejection emails with no tracker row at all (offer to create them per the routing rule). Give the concrete ID/employer/basis for each so the user can answer "keep" or "revert" in one line — and once they answer, apply it in the same turn instead of re-explaining.

### Matching an inbox email to a row — employer FIRST, title second

Title-only matching produces confident wrong pairs; it must never be the primary key. Order:

1. **Employer from the subject**, one regex per platform family (the `Application update for <title> at <employer>` shapes above).
2. **Employer from the body** — `position at <X>`, `position of <title> with <X>`, `role at <X>`.
3. **Employer from the sender domain root** — last resort, and it is a *platform*, not an employer, whenever the domain is `seek / jobstreet / myworkday / greenhouse / workablemail / lever / people-first / smartrecruiters / candidate(s) / notifications / oracle / talentlink / talentacquisition`.
4. **Then** title match inside that employer's rows only, and only against rows whose status is live (`Applied`, `Not Applied`, `Pending`, `Screening / HR Call`).

Hard rules learned the expensive way:

- **A job-board relay's sender domain is not the employer.** A `@myworkday.com` mail delivering `<Agency> - Project Accountant` can belong to a completely different local employer named in the body (`apply to our Project Accountant position at <Company>`). Read the body's `position at …` line before trusting any domain; a domain-only resolve wrote two INTL rows for what were LOCAL reqs.
- **One employer, several live reqs → title match is mandatory; no match means NO flip.** `Application Outcome: Project Accountant` cannot decide between `Project Accountant (Telco AU & New Energy)` and `… (Infrastructure / Water NZ)`, nor between `… - WA` and `… - SA`. Leave both `Applied` and report the ambiguity instead of picking the first.
- **Employer matches but title does not → that is a DIFFERENT req, not a rejection of the tracked one.** An email advertising `Opportunities for experienced Payroll Officers` does not close a tracked `Accountant (Project & Commercial)` row. Writing `Rejected` there would be false.
- **Requisition numbers beat everything.** A `Requisition Number: <n>` in the mail that matches no existing row means **new row**, not a flip of a sibling req under the same employer.
- **SEEK / Jobstreet "has viewed your application" and "job has expired" are not rejections.** Only `unlikely to progress further` / `tidak akan mengalami kemajuan lebih jauh` / `belum dapat dilanjutkan` close an application. An `AppAdExpire` mail argues `Expired`, not `Rejected`.
- **LOCAL has no `NOTE` column — the note column is V (index 21)**, and its F is `CV / Cover Letter Ready?`, not `Submitted`. A flip batch written with the INTL column indexes lands the note in a column that does not exist on that tab.

**Split the write into labour that can be verified:** flips (`E` → `Rejected` + evidence in the note col + clear `H`) and new rows (`E=Rejected`, no `G`, evidence in note col, employer + title + country + source) are two different shapes — build both in one `batchUpdate`, then read back every range and diff each cell against the intended value. Confirm the batch by the read-back, not by `totalUpdatedCells`.

### Local Gmail cache — read this BEFORE any inbox/sent scan

A local mirror of the mailbox turns inbox/sent scanning into SQL instead of live API bursts. Check whether the user already keeps one (any `mailcache.py` / `gmail_cache.db` on the machine) and use it; if not, build it once per `scripts/` conventions:

```bash
PY="<the Python that has googleapiclient>"
"$PY" mailcache.py sync                      # incremental, idempotent, resumes after 403
"$PY" mailcache.py search "unfortunately" --folder inbox --limit 40
"$PY" mailcache.py search "interview" --folder sent --since YYYY-MM-DD
"$PY" mailcache.py get <message_id> --chars 6000
"$PY" mailcache.py stats
```

SQLite table holds id, threadId, folder, date_utc/ts, from/to/cc, subject, snippet, full plain-text body (HTML stripped), labelIds, attachment names/sizes/attachmentIds. Attachments are not downloaded — fetch on demand via `users().messages().attachments().get`.

- **Standing user rule (make it explicit with the user): every "update" request includes reading mail that is not yet cached** — read AND unread, inbox AND manually-archived. Manual archiving (`in:inbox` removal) hides mail from a naive `in:inbox` query, so hold three folder tuples: `in:inbox` → `inbox`, `in:sent` → `sent`, and `-in:chats -in:spam -in:trash -in:inbox -in:sent` → `archive`. Read vs unread needs no API call: `label_ids` stores `UNREAD`.
- A rejection pass = `mailcache.py sync` (cheap, catches mail since last run), then the classifier script in dry-run, then `--commit`. Rules that matter: a **requisition number beats every title match**; a **stronger title match wins even when another row of the same employer is live**; a **row whose `Date Applied` is later than the email is `stale`, not a rejection**; and a **vendor/auto-reply/closed-job mail is not a rejection** (`has expired`, `unable to accept CVs via email`). Re-running is idempotent because flipped rows leave the live set.
- Report the residue (`no_row`, `already`, `ambiguous`, `stale`) and end with a read-back `VERIFY OK`.
- Live API is still required for: sending, drafting, label changes, attachment download. The cache is a snapshot — if "did anything arrive today" matters, `sync` first.

### Gmail rate limit

The per-user query/get quota (403 `quotaExceeded`) fires after a burst of `messages.get`. Page the message list first (`messages.list`, 500/page), then `sleep(0.6)` between `get` calls, and stream results to JSONL so a 403 resumes instead of restarting. A 403 is throttling, never an auth failure — do not re-auth over it.

## Sent-mail scan (Sent → `Applied`)

"Semua yang sudah saya kirim anggap applied" = scan the Sent folder, flip matching rows to `Applied` with the **email date** as G. Same IN-request gate as inbox sync: write, read back, report the change table. Gmail query: `in:sent -in:chats newer_than:60d`, then split by recipient domain — a message whose `From` is the user's own address and whose `To` is not `gmail.com`/`outlook.com` is an application; the user's own `*@gmail.com` recipients are usually app mail, not a submitted application.

Matching priority (title-only matching produces confident wrong pairs — `Accountant` at Ramsay matched a Portland District Health row):

1. **Job Bank `#<digits>` in the body** → exact row whose title carries the same `[Job Bank #…]`. This is the *only* reliable matcher for Canadian rows, where every employer's title is a bare `Bookkeeper` / `Financial Analyst`.
2. **Company/title token overlap**, requiring employer AND title agreement.
3. **Recipient domain ↔ row `HR / Recruitment Email` domain**.

Multi-application emails: one email per employer can cover several requisitions (`covers 2 posting(s)` — two different titles under one careers inbox). Expand to **every** matching `Not Applied` row of that employer, not one row; the note records how many postings the email covered. Do not expand past the employer's own rows — token over-match pulled 7 non-candidates at one firm.

Report the residue as two honest groups, never invented rows: *sent emails with no tracker row* (personal-domain outreach: recruiting firms, universities, Outlook/Gmail-direct employers) and *rows matched by an application whose email was ambiguous* (multi-req employers). Offer new rows as a separate GO-gated batch.

## Pre-apply screening (`Not Applied` rows)

Before the user applies one by one: read the tab, filter `col E == "Not Applied"`, fetch each URL live, and classify hard blockers. Deliver the verdict per row, not a prose summary. Full blocker taxonomy + checks: `references/preapply-screening.md`.

Core rules:

1. The tracker's Country column is a **claim**, not a fact — verify against the job body. RemoteOK pages in particular render a nav sidebar listing ~20 countries (🇵🇹 Germany 🇺🇦 Ukraine …); that is site navigation, never the posting's location. Read the main description container only (`.description` on RemoteOK, `.jobs-description__content` / `#jobDescriptionText` on LinkedIn/Indeed, else `document.body.innerText` sliced).
2. Treat as **hard blockers** (recommend delete): a required language the user does not speak; a mandated work location outside the candidate's home country ("must be performed from within <country>", onsite/hybrid in-country); an existing right-to-work/permanent-residency demand; a dead or wrong-target URL. Treat onsite/hybrid, sub-market salary, and night-shift timezone overlap as **caution**, not auto-delete.
3. "Right to work in NZ/AU" ≠ visa sponsorship. A posting that demands residency/valid visa already rules the user out; flag it rather than assume the employer will sponsor.
4. Dead links are evidence too: `jobviewtrack.com/v2/...` 404s, LinkedIn cross-region redirects that land on an unrelated posting (always compare the page title to the row title), and a blank URL cell all disqualify a row.
5. Blocked sources (Careerjet CAPTCHA, Indeed "Request Blocked", SEEK "Just a moment") are **unverified**, not failed — mark `?`/manual-check and never write a blocker note based on them.
6. Write flags as `[BLOCKER] <reason>` in col V (append, never overwrite) and only after GO — a flag list is still >5 rows.
7. **A dead link is a two-step verdict, not an instant delete.** Boards drop listings while employers repost the same req on their own careers site. So before touching the row: (a) search Google for `<exact title> <employer> <city>` and for the employer's careers domain, and look for the posting on a direct portal — if found, rewrite col I to the live URL, keep the row, and note the original link dead in V; (b) only when no live copy turns up anywhere, set `E=Expired` and append `[Dead link YYYY-MM-DD] Original URL 404/410 — no live copy found via search.` to V. Never mark `Expired` off a single 404 or off a blocked-source response (rule 5) — a WAF page is not a dead req. Report the two groups separately (`URL recovered: N`, `marked Expired: M`).

## LinkedIn applied-jobs backfill

User asks "buka LinkedIn, liat job applied, update spreadsheet". Surface: `https://www.linkedin.com/jobs-tracker/?stage=applied`.

1. Drive the **desktop_preview pane** (`desktop_preview(action='open', url=...)` → `drive_preview(action='elements')`), which carries the user's real session. An automated browser session on this route hits the login wall or "Page not found"; don't burn time there.
2. Stage tabs are `Saved / In Progress / Applied / Interview / Archived` and carry counts (`Applied · 57`). Click the Applied label; the URL flips to `?stage=applied`.
3. Cards are **10 per page**. Pagination refs are renamed with suffixes after every click (`btn-page-2` → `btn-page-2-1` → `btn-page-2-2`); re-run `drive_preview(action='elements', full=true)` on each page instead of reusing refs. Read card text with `desktop_preview(action='read')`.
4. Card text shape: `<title> (Verified job)\n<title> [metadata]\n<employer> · <location> (<arrangement>)\nApplied <rel>\n(<posted>)`. Strip the `(Verified job)` suffix. A card with no employer line (city and country only, e.g. `<City>, <Country> • (On-site)` — write `(employer not shown on LinkedIn)` in col B; never invent the company.
5. **Cards expose no job URL.** There is no usable `href` on the jobs-tracker page, so col I stays blank and col V records `URL not captured from jobs-tracker page`. Do not synthesise a `/jobs/view/{slug}` link.
6. Applied date is relative only (`1d`, `2d`, `1w`, `2mo`, `10mo`). Convert to ISO as `today - N`, `-7N`, `-30N`; F/col-E = `Applied`, F `Submitted`, H (follow-up) = +10 days. State in the report that these are estimates derived from relative time, not LinkedIn timestamps.
7. Routing: cities in the candidate's local market → LOCAL; everything else INTL. `APAC`/`Remote` on a foreign employer → INTL with country cell `APAC (Remote)`.
8. **Dedupe before writing, and distrust a 0-match result.** Normalize company by lowercasing, dropping parenthesised segments and `pt/pty/tbk/ltd/inc/group/recruitment`, then require company AND title agreement. If the entire list comes back unmatched, grep both tabs for a common employer (a big-board name you know is tracked) — a broken regex or a mis-quoted range returns the same silent 0 as a genuinely clean list.
9. Write as applied rows, one `append` per tab, IDs from a fresh `A4:A`/`A5:A` read inside the same script (rule 10), then read back and print per-tab row counts plus total `Applied` count.

## Indeed applied-jobs backfill

User asks "login Indeed, cek mana yang sudah applied tapi belum masuk spreadsheet". Same shape as LinkedIn backfill: read the surface, dedupe against both tabs, append the missing rows, report a per-row table (`Employer | Title | Applied | row ID or NEW`).

1. **Correct URL only:** `https://myjobs.indeed.com/applied?co=ID&hl=en`. `id.indeed.com/myjobs/applied` and `profile.indeed.com/applied` both render "We can't find this page" — then auto-redirect to `profile.indeed.com`. Do not conclude the session is unauthenticated from that 404.
2. **Drive the desktop_preview pane** (user's real Indeed session, already logged in). `https://profile.indeed.com/` showing Resume + contact + `My jobs` nav = logged in; click `My jobs` (`lnk-my-jobs`) and read the pane text — the applied list is plain text, no per-card click needed.
3. **Card text shape, in order:** `Applied\n<Title>\njob description opens in a new window\n<Employer>\n<Location>\nApplied today on Indeed | Applied on Indeed on <weekday> | Applied on Indeed on Dec 5`. Trailing badges carry status signal: `Application viewed`, `Job closed or expired on Indeed`, `This employer typically responds within 1 day`.
4. **Dates:** `today` / weekday = relative (resolve against `date`); `Dec 5`-style = absolute but no year — assume the current year unless the month is in the future. State which are estimates.
5. **Employer `Confidential`** → write `Confidential (employer not disclosed on Indeed)` in col B. `pan gulf building contracting llc` may come back lowercase — write the row's own casing, do not "fix" it.
6. **No job URL on this surface** (links are job-description popups, no usable `href` to the posting). Col I blank, note `Posting URL not captured from Indeed applied list`. The `Job closed or expired` badge is not a reason to skip the row — the application was already sent.
7. **Dedupe:** normalise company (drop `pt/pty/tbk/ltd/inc/llc/group/corp/limited/company/the/of/and/co`, `(...)`/`[...]`, non-alnum) and require company match PLUS 2+ title-token overlap; a single-token title (`Accountant`) needs the company to be an exact/prefix normalised match. Known trap: `Logan Drilling Group | Accountant` matched both a real INTL row and an unrelated LOCAL `Staff Accountant` row — take the row whose status vocabulary already fits `Applied`/`Rejected`, not the first hit.
8. **An existing row already at `Rejected` is not a conflict.** Already-applied + now rejected is the correct state; report it as ✅ present with its status, never downgrade or re-add.
9. Note format: `[Indeed applied-list sync YYYY-MM-DD] Found in Indeed My jobs > Applied, applied <ISO>. Posting URL not captured from Indeed applied list.`

## AIP (Atlantic Immigration Program) harvest — designated employer × live posting

AIP needs no LMIA: the employer must appear on the **provincial** designated list (NS/NB/PE/NL), and the pathway only exists as a job offer from such an employer. So the deliverable is always an **intersection**, never a bare posting list.

1. **Designated-employer lists (per province, own format):**
   - NS: `liveinnovascotia.com/sites/default/files/2024-07/Designated_AIP_employers.pdf` — plain `urllib` works. Parse with `pdftotext -layout` (fitz absent in Hermes venvs; `/ucrt64/bin/pdftotext` exists). Bullet lines start with `\ufffd`, `•` or `·`; ~1,580 entries after dedupe.
   - NB: `gnb.ca/content/dam/GNB3/.../designated-employers-employeurs-designes.pdf` — Cloudflare 403s both `urllib` and the cloud browser. Use `curl -sL https://r.jina.ai/<pdf-url>`; the marker text survives in the ~55 KB output (~1,260 employers).
   - PEI / NL: provincial pages expose no flat list; skip and say "list not machine-readable" rather than guessing.
2. **Job Bank harvest:** `jobbank.gc.ca/jobsearch/jobsearch?searchstring=<term>&fprov=NS&sort=D&rows=50`. Parse `<article id="article-(\d+)">` blocks (`li.business`, `li.location`, `li.salary`, `li.date`). Finance terms that actually return rows: `accountant, bookkeeper, payroll, financial analyst, finance, controller, accounting clerk, accounts payable, finance officer, auditor`. `project accountant` / `cost accountant` return 0.
3. **Fuzzy match employer names, never raw substring.** Normalize both sides (ASCII-fold, drop `(…)`, drop `o/a|dba|inc|ltd|corp|company|group|the`), require equality or prefix. A token-containment fallback (`all(t in e.split() for t in jn.split()[:2])`) catches `Cooke Aquaculture Inc.` → `cooke aquaculture true north salmon partnership`; mark those hits with `?` until the ``Who can apply``/ad body confirms.
4. **Read the posting body for the gate.** `Who can apply` is the real signal: `other candidates, with or without a valid Canadian work permit` = open to overseas; `Do not apply if you are not authorized to work in Canada` = hard blocker (skip). Many partner-sourced (CareerBeacon) posts omit the block entirely — record `acceptance of overseas applicants unstated`, which is neither a pass nor a blocker.
5. **Never infer designation, and never upgrade it into a sponsorship promise.** Ads almost never mention AIP; col S states the registry evidence (`Yes — employer verified on official NS AIP designated-employer list (current as of YYYY-MM-DD)`) plus the caveat `designation is licence, not an offer to sponsor this req`. A `?` match is written as `Partial — name matches loosely, verify on registry`.
6. **Province-level 2026 caveats belong in col R/V:** NB paused *new* designations for the remainder of 2026 (existing ones stay valid); NS runs an EOI pool and EOIs expire after 12 months; NS has NOC 62020 (food service supervisors) excluded.
7. Append as discovery rows (`Not Applied`), same 25-column shape as any sponsor-board harvest, source `Canada Job Bank (AIP designated employer)`.

## Google API recipe

Resolve the interpreter at run time — the install path carries hashes and changes:

```bash
which -a python python3 2>/dev/null; ls <AGENT_HOME>/*/venv/Scripts/python.exe 2>/dev/null
```

Probe each candidate with `-c "import google.oauth2.credentials, googleapiclient.discovery; print('ok')"` and use the first that prints `ok`. The interpreter that actually holds the `google` packages is usually the agent's own venv, not the system `python`/`python3` — a bare `python3` raises `ModuleNotFoundError: No module named 'google'`. Do not hardcode a hashed install path; an unverified path fails as `No such file or directory` (exit 127).

**Quoting the interpreter path:** on Git Bash the shell eats backslashes, so an unquoted `C:\...\python.exe` collapses to `C:Users...` ("command not found"). Write it with forward slashes inside double quotes — `"C:/path/to/venv/Scripts/python.exe" script.py` — and give the script path forward slashes too. Write the script with `write_file`, then run it; never heredoc Python into the shell.

Token:

```python
Credentials.from_authorized_user_file(
    r"<YOUR_TOKEN_DIR>/google_token.json",
    scopes=["https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/gmail.modify"])
```

**Unattended (cron) runs:** a `terminal` call that downloads a file and pipes a heredoc into `python` in the same command trips the dangerous-command guard ("execute a just-downloaded file") with no user to approve. Split it: `write_file` the script in one call, run `"$PY" script.py` in the next.

**A token file that exists is not proof the write will work.** Probe one read (`spreadsheets().get()` metadata) before the batch. Two failure modes, two different fixes — never conflate them: `ModuleNotFoundError: No module named 'google'` = wrong interpreter (find the one with `googleapiclient`); `NOT_AUTHENTICATED` / `invalid_grant` / `RefreshError` = the token itself needs re-consent. Only fall back to a local `.xlsx` export when the token genuinely fails, and name which failure it was. Never report "no credentials available" off a missing-path guess — the token usually sits at the agent profile root as `google_token.json`, and a wrong path is your bug, not a missing credential.

## Gate before writing

Two different gates — do not mix them up:

- **Discovery / harvest / refresh → NO gate.** Append immediately, then report the change table with read-back verification. A request to "update", "cari lowongan baru", or "taruh di spreadsheet" is itself the GO.
- **Destructive or out-of-request writes → gate.** Deleting/renumbering rows, merging tabs, or a cleanup pass the user never asked for still require the change table and an explicit GO. User was burned by an unrequested status write; that is what the gate exists for.
- **Inbox sync is IN-request.** "Cek inbox/sent Gmail, update sheet kalau ada yang sudah applied atau rejected" is itself the GO for exactly those writes: status flips with evidence notes, Date Applied/Follow-Up backfill, and new `Applied` rows for acknowledgements. Write them, read back, then report the change table. Do not hold the flips while asking about the ack rows — a clarify that times out leaves the sync looking unfinished.
- **"Login ke <board> saya, cek mana yang sudah applied tapi belum masuk sheet" is IN-request too.** Reading the board's applied list IS the discovery half; the missing rows are the deliverable. Append them and report the per-row table in the same turn. Never answer with a comparison table and a question ("mau saya ambil URL-nya?") — the user's standing rule is that a request to check implies the append.

Keep the pre-write assertions in the script regardless: recompute next ID from a fresh `A4:A` read inside the writing script (rule 10), dedupe on `(company,title)` + URL, return the appended `updatedRange` and re-read it back, `assert len(back) == len(body)`. Certificate of correctness is the read-back, not the user's approval.
