# Discovery gate: what a posting must be checked for before it becomes a row

A harvest that writes rows straight from a board listing produces rows the user has to delete by hand. Every row must pass `scripts/harvest_gate.py` first. It fetches each posting, parses the fields the tracker needs, and returns `PASS / CAUTION / BLOCKER / DEAD / UNVERIFIED` with the evidence text.

```bash
PY="<PYTHON_WITH_GOOGLE_CLIENT>"
"$PY" "$SKILLS/job-tracker-sync/scripts/harvest_gate.py" rows.jsonl --out gated.jsonl
```

`rows.jsonl` = one object per line: `{"id","company","title","url","source"}`. Output carries `lang_blocker`, `deadline`, `city`, `region`, `onsite`, `visa_field`, `who_text` for filling cols M/R/S/U/V honestly.

## 1. Required language — the check that let a French-only job through

`lmia.ca/jobs/accounting-technician-<jobid>` (a Québec agency posting) prints `Languages: French` in its structured block. The row was written with `S=Yes`, Country=Canada, no language note, and the user found it on his own. Québec employers posting `Français` means French is the working language — a hard blocker for a candidate who does not speak French.

Rules:
- **Structured boards (lmia.ca, Job Bank) print a `Languages` block: it IS the requirement.** Read it verbatim into the gate and into col V. If the block names a language the user does not speak and does not say `or English`, the row is a BLOCKER. `English or French` is fine; `French` alone is not.
- **Free-text boards (sponsorhire, 482jobs, jobarvis, jobthing)** need a requirement word inside a ±220 char window (`required|must|fluent|native|proficient|business level|spoken|written`) with NO softener (`nice to have|advantage|desirable|preferred|plus`). A bare language name in nav chrome is not a requirement.
- **Québec/Bilingual note:** a Québec city with an English-only Languages block still usually needs French in practice. Say so in col V as a caution, do not silently pass it.
- A language blocker is written as the *exact* block text (`Languages: French`), never a paraphrase.

## 2. Deadline — read only the ad's own closing field

Parse `Applications ends <date>`, `Closing date`, `Apply by`, `Close on`. **Never** regex a `Published on <date>` into the deadline: an ad published 16 Jun 2026 and ending 09 Oct 2026 would be logged as live for months.

Already-passed deadline = BLOCKER (`E=Expired`, evidence note). Closing within 3 days = CAUTION `closes in Nd`.

## 3. LMIA status — the field that must never be `Yes`

lmia.ca's own wording is *"has applied for a Labour Market Impact Assessment and will be ready to extend an offer once the application is approved."* That is a **filed, unapproved** application. Write col S as `Pending LMIA — NOT yet approved` and col R as `LMIA (employer filed — approval pending)`. A bare `Yes` in col S reads as "verified, sponsor available" and is wrong on 10 rows of the 2026-12-14 sweep.

`No LMIA mentioned` = `No LMIA mentioned — employer would need an approved LMIA`, never blank.

## 4. `Who can apply` block

`other candidates, with or without a valid Canadian work permit` = open to overseas applicants (good). `Do not apply if you are not authorized to work in Canada` = BLOCKER. No block at all = `acceptance of overseas applicants unstated`, which is neither.

## 4a. Right-to-work / visa bar — `visa_gate()` is the only judge

There is no model reading the advert for sponsorship. `visa_gate(txt)` returns `open` / `barred` / `silent` from regex vocabulary alone, so **a vocabulary gap fails silently**: a barred job is written as a live candidate and the user finds it by hand. Every phrasing below is one an employer actually posted and one a narrow regex missed:

| Phrase | Naive regex | Correct reading |
|---|---|---|
| `eligibility to work in Australia` | bare `right to work` misses the noun form | barred |
| `full working rights` / `Australian working rights` | `work rights` misses the plural | barred |
| `unrestricted eligibility for employment in Australia` | — | barred |
| `Do not apply if you are not authorized to work in Canada` | — | barred |
| `permanent residency within New Zealand is required` | `PR only` misses it | barred |
| `does not qualify for certificate of sponsorship` | reads as an offer if only `sponsorship` is matched | barred |
| `CSEP` / `substantive (ongoing) APS6 status` / `section 26 transfer` | public-service bar, not a visa clause, but removes the row | barred |

Rules:
- **Red wins over green in the same ad.** An ad that offers sponsorship *and* says the role does not qualify for a CoS is a bar. `visa_gate()` tests red first.
- **`silent` is not a pass.** It routes to the Layer-2 sponsor-register check and is written as `Not stated in advert — check register`, never as sponsorship confirmed.
- **Board policy is not the employer's refusal.** Sponsor boards print their own chrome — *we don't take CVs or sponsor visas*, *a sponsor licence does not mean this role is sponsored*, *not immigration advice*. `strip_board_policy()` removes those lines before screening; keep the pattern current when a board rephrases it.
- **Add a self-check case per new phrasing** in `harvest_gate_selftest.py`. A vocabulary edit without a case is an edit that silently regresses.

## 4b. Employer must be named

`has_named_employer(company)` is a BLOCKER when the employer cell names no real company: `(name withheld — client)`, `Board (employer hidden - contractor)`, `Private Advertiser`, `Confidential (employer not disclosed)`. A named agency passes (`Michael Page (Client Undisclosed)`, `Pavago`) — the agency is a real, contactable employer and only its client is undisclosed. An anonymised row cannot be applied to, deduped, or matched against an inbox reply, so it is not a row.

## 5. Title hygiene

Board detail pages carry `<h1>Title at Company</h1>`, and 139 of 231 rows in one sweep were written as `Financial Accountant at <Employer Name>` — the employer spliced into col C. Strip a trailing ` at <col B value>` (normalised) from the title before writing, and drop `(Verified job)`, `[...]` req tags and `| <board>` suffixes.

## 6. City/Region

Only structured CA boards print a parseable `Location City, Region` line. **A blank city on a UK/AU board is normal, not a defect** — do not fill it with a guess and do not warn on it. When a city cannot be parsed on a CA board, leave it blank and say `city not parsed` in V.

## 7. Dead links

`410 Gone` on sponsorhire = posting withdrawn, and it is **not yet** `Expired`: run the two-step verdict from `preapply-screening.md` (search for the employer's live repost, rewrite col I) before setting `E=Expired`. A 410 is HTTP, not a WAF page, so it is trustworthy — the blocked-source rule (`?`/manual check) does not apply to it.

## 8. Verdict routing

| Verdict | Action |
|---|---|
| `PASS` | append the row, cols filled from gate output |
| `CAUTION` | append, put the caution in col V |
| `BLOCKER` | do **not** append a discovery row. If the row already exists, mark it `Expired` (deadline) / note the language blocker and let the user decide on delete |
| `DEAD` | two-step verdict, then `Expired` or repair URL |
| `UNVERIFIED` | append nothing; report as manual-check |

A sweep that reports 231 rows appended and 26 of them are dead, blocked or expired is a failed sweep, not a successful one. Report the funnel: `fetched → PASS → CAUTION → BLOCKER → DEAD`.
