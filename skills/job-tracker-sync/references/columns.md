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

Same fields through V, offsets shift: F = `CV / Cover Letter Ready?`, L = Role Cluster, M = City, N = Match Score, O = HR email, P = Source, Q = Industry, R = Work Arrangement, S = Salary (IDR), T = Posted/Checked, U = Deadline, V = Action Notes.

LOCAL tabs share the workbook with `Embassy Career Database`, `CPNS & BUMN Indonesia`, `Dashboard`, `Embassy Jobs (Indonesia)`, `Visa & Strategy Guide` — leave those untouched.

Col E takes the same vocabulary in both tabs, including `NOT PROVIDE WORKING VISA` and `Pending`. LOCAL has **no col W** — anything you would put in INTL's W (Apply Channel) must fold into V, or it is written outside the tab's table and silently dropped by the Dashboard formulas.
