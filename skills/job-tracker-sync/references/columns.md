# Column maps

## Job Tracker (INTL) — 25 cols, header row 3, data row 4+

| Col | Field |
|---|---|
| A | Job ID (`JOB-nnn`) |
| B | Company / Employer |
| C | Job Title |
| D | Country |
| E | Application Status |
| F | NOTE (e.g. `Submitted`, match score) |
| G | Date Applied |
| H | Follow-Up Date (+10 days default) |
| I | Direct Apply URL (often `=HYPERLINK`) |
| J | — |
| K | Auto Gemini Prompt |
| L | Role Cluster / Track |
| M | City / Region |
| N | Match Score |
| O | HR / Recruitment Email |
| P | Source Portal |
| Q | Industry / Sector |
| R | Visa Sponsorship Pathway |
| S | Immigration Eligibility Verified |
| T | Posted / Checked Date |
| U | Apply Deadline / Validity |
| V | Action Notes & Key Requirements (append-only) |
| W | Apply Channel |
| X | Work Type |
| Y | Salary / Rate |

## Job Tracker (LOCAL) — 22 cols, header row 4, data row 5+

Same fields through V, offsets shift: F = `CV / Cover Letter Ready?`, L = Role Cluster, M = City, N = Match Score, O = HR email, P = Source, Q = Industry, R = Work Arrangement, S = Salary (local currency), T = Posted/Checked, U = Deadline, V = Action Notes.

LOCAL tabs share the workbook with `Embassy Career Database`, the local civil-service / state-owned sector tab, `Dashboard`, `Embassy Jobs`, `Visa & Strategy Guide` — leave those untouched.

Col E takes the same vocabulary in both tabs, including `NOT PROVIDE WORKING VISA` and `Pending`. LOCAL has **no col W** — anything you would put in INTL's W (Apply Channel) must fold into V, or it is written outside the tab's table and silently dropped by the Dashboard formulas.

## Canonical values

Free-text columns drift (`UK` / `U.K.` / `GB`, `Full time` / `Full-Time`, `Company ATS` /
`Native ATS`). All alias maps live in `scripts/canonical_values.py` — call
`canon(field, value)` before writing a cell whose field is `country`, `work_type`, `source`,
`channel`, `role_cluster` or `visa`; `emp_to_work_type(employmentType)` converts a schema.org
employment type to the Work Type cell. Add a new alias there rather than normalising inline, and
run `python scripts/canonical_values.py` afterwards (it asserts every mapping).
