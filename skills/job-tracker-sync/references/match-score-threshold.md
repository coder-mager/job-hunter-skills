# Match Score (col N) — the hard entry filter

**User rule, non-negotiable (2026-12-14): only postings scoring ≥ 4/5 (≥ 80%) are written to the tracker.** A sweep that appends an unscored row is a failed sweep. This rule exists because the 2026-12-14 sponsor sweep wrote 231 rows, of which **204 carried no score at all** and only 5 cleared 80%.

## Accepted formats in col N

The column has drifted across three conventions; all must round-trip to the same percent.

| Written as | Means | Normalised |
|---|---|---|
| `5`, `4`, `3`, `-2` | 5-point scale | `n * 20` → 100/80/60/-40 |
| `84`, `68`, `72` | already a percent | as-is (a bare `-3…5` is the 5-point scale, `>5` is a percent) |
| `High (88% - 4.4/5.0)` | label + percent + fraction | 88 |
| `Medium-High (80% - 4.0/5.0)` | 80 | 80 |
| `Very High (95% - 4.8/5.0)` | 95 | 95 |

`scripts/harvest_gate.py` ships `score_pct()` implementing exactly this. Never eyeball the column — `4` is 80% and `4.0/5.0` is 80%, but `84` is 84%, not 16.8.

Write the score in the modern form `Medium-High (80% - 4.0/5.0)` so the percent is unambiguous to every consumer.

## Cutoff

- **≥ 80% → append.**
- **< 80% → discard.** Do not append, do not park it in the sheet as a pending row.
- **no score → do not append.** Blank is not a pass. Compute the score first, or leave the candidate out and say how many were dropped for being unscored.
- Exactly 80% passes (the user said "80% ke atas", and `4/5` = 80%). Use `>=`, never `>`.

## How to score (compute, don't guess)

**Use `scripts/score_match.py`.** It implements the five-axis rubric below deterministically against `PROFILE` (built from `your CV`) and applies the caps. `python score_match.py` runs its 8-case self-check. Do not hand-assign a percentage.

**This is the only fit score in the repo.** The 1.0–5.0 rubric in the hunters is the same five
axes stated in human terms; the deterministic file is what produces the number, so the sheet and
the chat report can never disagree. `resume-ats-optimizer` scores a *different* thing — keyword
coverage of one resume against one JD — and never writes col N.

| Axis | 5/5 looks like | 1/5 looks like |
|---|---|---|
| Role family | Project accountant / cost controller / finance analyst / payroll / general ledger | Playout/Traffic/Data controller, sales, admin |
| Seniority & years | 2–7 yrs, mid-level, no licence gate | Director/VP, or >10 yrs required, or new-grad only |
| Tools & systems | Excel advanced, SAP/Oracle/ERP, SQL, Power BI | niche tools the CV lacks |
| Qualification | Degree + ACCA/CIMA-part progress accepted | *mandatory* CPA/CA/ACCA fully qualified, CAANZ membership |
| Language + eligibility | English, open to overseas applicants, no residence gate | French/German, mandatory PR/citizenship, licence-only |

Hard floor: any **language** or **right-to-work/permanent-residency** blocker caps the row well below 80 regardless of the other axes. Score it, then the gate's BLOCKER verdict drops it anyway.

A JD with a licence demand the user cannot meet (*must be ACA/ACCA qualified*) tops out around 60 — do not inflate it to 80 to keep the row.

## Reporting

Every sweep must print the score funnel, not just the appends:

```
fetched N → scored N → >=80% N → gate PASS N → NEW rows appended N
```

And state the drop count explicitly (`dropped: 204 unscored, 22 below 80%`). A silent drop looks like the search found nothing.