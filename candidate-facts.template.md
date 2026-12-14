# Candidate Facts (fillable template — everything here is YOUR data)

This file is the single source of truth for the job-hunter skills. Nothing about a candidate
is hardcoded in the `SKILL.md` files; every fact is read from here.

**Before the first run:** fill every section. Delete the `TODO` markers. Until this file is
filled, the skills must refuse to search and ask for the missing facts.

Keep this file out of version control. It contains personal data — commit only
`candidate-facts.template.md` and edit your own copy locally.

---

## 1. Identity & contact

- Full name: TODO
- Location (city, country): TODO
- Application email (the one recruiters should reply to): TODO
- Phone: TODO
- LinkedIn: TODO
- Portfolio / website: TODO
- Work authorisation: TODO
  - e.g. `Citizen of Indonesia — requires employer work permit / visa sponsorship for overseas roles`
  - e.g. `EU citizen — full work rights in EU/EEA`
  - e.g. `Permanent resident of Canada — no sponsorship needed`
- Languages: TODO (language — level — evidence, e.g. `English — C1 — EF SET 62/100, 2024`)

## 2. Titles & tenure

- Current CV title: TODO
- Role range held: TODO (`Junior X → Y → Senior Y`)
- Start date of professional career: TODO (`YYYY-MM`) — compute total tenure from this, never round up
- Specialist tenure (domain of the searches): TODO (`N years in <domain> since YYYY-MM`)

| Claim | Value | Basis |
|---|---|---|
| Total professional experience | TODO | TODO |
| Experience in the target domain | TODO | TODO |

Rule: never mix the two numbers in one sentence unless both are stated.

## 2b. Target role tracks (the search vocabulary)

Keep the CV's own job titles and the titles an employer would post for the same work — that gap is
where good roles hide. Write 3–6 tracks; each line = `Track name: title A, title B, title C`.

TODO: replace the examples below with your own tracks. Delete what does not apply.

- Track 1 (core): TODO
- Track 2 (adjacent): TODO
- Track 3 (systems / specialisation): TODO
- Track 4 (seniority-shifted): TODO

Examples, one per profession — note how each track is a *family* of titles, not one keyword:

- **Accounting / finance:** `Project & cost accounting: Project Accountant, Cost Accountant,
  Cost Control Officer, Project Cost Controller` / `Payroll & HRIS: Payroll Officer, Payroll
  Specialist, HRIS Analyst` / `Finance systems & BI: Finance Systems Analyst, Reporting & BI
  Specialist, Finance Operations Analyst` / `Treasury & control: Treasury Analyst, AP/AR
  Specialist, Bank Reconciliation Officer`.
- **Software engineering:** `Backend: Backend Engineer, API Engineer, Platform Engineer` /
  `Data: Data Engineer, Analytics Engineer, ETL Developer` / `Infrastructure: DevOps Engineer,
  SRE, Cloud Engineer` / `Product-facing: Full-Stack Engineer, Integration Engineer`.
- **Nursing / healthcare:** `Ward: Registered Nurse, Staff Nurse, Ward Nurse` / `Specialist:
  ICU Nurse, Theatre Nurse, Emergency Nurse` / `Community: Community Nurse, District Nurse,
  Home-care Nurse` / `Coordination: Clinical Nurse Coordinator, Nurse Supervisor, Care Manager`.
- **Marketing:** `Growth: Growth Marketer, Performance Marketing Specialist, Paid Media Manager` /
  `Content: Content Strategist, Copywriter, Brand Content Manager` / `Lifecycle: CRM Manager,
  Email Marketing Specialist, Retention Manager` / `Analytics: Marketing Analyst, Marketing Ops,
  Attribution Analyst`.
- **HR / people:** `Operations: HR Operations Specialist, People Ops Coordinator, HR
  Administrator` / `Talent: Talent Acquisition Partner, Recruiter, Sourcing Specialist` /
  `Reward: Compensation & Benefits Analyst, Payroll & Reward Specialist` / `Systems: HRIS
  Analyst, People Data Analyst`.
- **Logistics / supply chain:** `Planning: Demand Planner, Supply Planner, S&OP Analyst` /
  `Operations: Warehouse Supervisor, Logistics Coordinator, Transport Manager` / `Procurement:
  Buyer, Category Manager, Sourcing Specialist` / `Analytics: Supply Chain Analyst, Inventory
  Analyst`.
- **Teaching / education:** `Classroom: Subject Teacher, Class Teacher, Homeroom Teacher` /
  `Support: Learning Support Teacher, SEN Teacher, EAL Teacher` / `Leadership: Head of
  Department, Curriculum Coordinator, Academic Coordinator` / `Programmes: Programme
  Coordinator, Education Officer, Training Specialist`.

Why this matters: a search for one title returns a fraction of the market. Searching the whole
family, across the seniority spread, is what makes a batch worth ranking.

## 3. Work history (grounding facts)

Repeat one block per employer, newest first. Only facts verifiable from the CV belong here.

### Employer 1 — TODO (company, country)
- Title: TODO — `YYYY-MM` to `YYYY-MM` (or `present`)
- Scope: TODO (headcount, number of projects/sites/entities, reporting line, budget size)
- Responsibilities: TODO
- Tools actually used: TODO
- Quantified results: TODO (before → after, only if the CV states it)

### Employer 2 — TODO
- Title / dates / scope / responsibilities / tools / results: TODO

## 4. Skills (from the CV)

- Core domain: TODO
- Secondary domain: TODO
- Tools used in production: TODO — split into `used daily` and `certified / trained only`
- Automation / BI / systems built: TODO
- Local compliance knowledge: TODO (name the jurisdiction — tax, statutory, payroll rules)

## 5. Credentials (status verified)

| Item | Date | Evidence |
|---|---|---|
| TODO degree | TODO | CV |
| TODO certification | TODO | certificate file |
| TODO training | TODO | CV |

Mark clearly: `practical training` ≠ `vendor certification`. Never upgrade the wording.

## 6. Forbidden claims

The single most important section. Write down everything the CV does **not** support, in the
negative, so the agent cannot inflate it later. Derive each line from your actual CV — do not copy
the list below blindly.

TODO: fill with your own. Categories to think through, with one example each:

- **Tools you trained on but never used in production.** e.g. `Holds <vendor> certification but
  has never run it on an employer's books — never present it as a work platform.`
- **Vendors/platforms absent from the CV.** e.g. `No SAP / Oracle / NetSuite / Dynamics
  experience.` (swap for your field's equivalents: Adobe Suite, Salesforce, Epic/Cerner, CAD
  packages, Kubernetes at scale, ...)
- **Licences and protected titles not held.** e.g. never `CPA`, `Registered Nurse`, `Chartered
  Engineer`, `Attorney` unless the CV proves it.
- **Scope inflation.** e.g. `Never claim group/consolidated responsibility — say multi-entity or
  multi-project reporting instead.`
- **Title inflation.** e.g. never call yourself `Software Engineer` when the work is tooling built
  inside another role; never `Manager` when no direct reports.
- **Stale credentials.** e.g. certificates older than ~5 years are not presented as current.
- **Internal identifiers.** No internal project codes, phase names, client codenames or lot
  numbers for external audiences.
- **Numbers you cannot defend.** No percentages, headcounts or savings the CV does not state.

Rule of thumb: if you cannot point to the line in the CV that proves it, it goes in this list.

## 7. Job-search preferences

- Employment type: TODO (`full-time / permanent only` is the default assumption)
- Remote/hybrid acceptable: TODO
- Geographic targets: TODO (list markets, for the global skill and for the local skill separately)
- Compensation floor: TODO (amount, currency, gross/net, period) — or `none`
- Relocation willingness: TODO (own family, site allowance, roster, etc.)
- Deal-breakers: TODO (mandatory language, mandatory licence, unpaid trial, recruitment fee, ...)
- Apply method: TODO (`native ATS / portal flow only` is the default; note any exceptions)

## 8. Tracker targets

- Master tracker location: TODO (Google Sheets ID, or `local .xlsx` if offline)
- Tabs used: TODO (`Job Tracker (INTL)`, `Job Tracker (LOCAL)`, `Embassy Jobs`, ...)
- ID sequence: TODO (`INTL-001`, `LOC-01`, ...)
