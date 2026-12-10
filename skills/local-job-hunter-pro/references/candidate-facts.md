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

List anything the CV does NOT support, so the agent never overstates. Seed list — edit to match:

- No production experience with platforms the candidate has only trained on (name them).
- No claims of commercial ERP vendors not present in the CV (e.g. SAP, Oracle, NetSuite, Dynamics).
- No professional licence claimed unless held (CPA/CA/ACCA/etc.).
- No parent-subsidiary group consolidation — use multi-project / multi-entity reporting instead.
- No job title inflation (e.g. never "Software Engineer" when the work is finance tooling).
- No outdated certificates presented as current.
- No project codes, phases or internal lot numbers for external audiences.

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
