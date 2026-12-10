# Layer-2 Sponsor Register Verification (hard gate)

Use when the user says: only add postings that are actually applicable — i.e. reject anything that demands citizenship/PR or does not sponsor. Silence in the JD is not proof of sponsorship; absence from a register is not proof of refusal. Both must be checked, in this order.

## Gate order

1. **Hard blockers first** (regex over `title + full JD`): `citizenship required`, `security clearance`/`NV1`/`NV2`/`baseline clearance`, `no sponsorship`, `unable to sponsor`, `full work rights`, `unrestricted work rights`, `PR only`, `permanent resident`, `local candidates only`, `onshore only`, `currently residing in`. Reject whole row.
2. **Nationality-only schemes**: `^VIE\b` (French VIE — French nationals only), `EURES`-only schemes, apprenticeships restricted to residents. Reject.
3. **Positive sponsorship signal** — either (a) explicit green-flag keyword in the JD, or (b) employer name matched against the country's official sponsor register. Pass if either holds.
4. **Neither** → reject. Record the rejection reason in the run log (`no sponsor evidence on register or ad`), never write the row.

## Official registers and how to read them

| Market | Source | Notes |
|---|---|---|
| UK | `assets.publishing.service.gov.uk/.../SP_-_Worker_and_Temporary_Worker_Web_Register_-_<date>.csv` | CSV, ~126k rows after parse; the only fully authoritative list. Cheaper shortcut for an individual advert: the `sponsorjobs.co` detail page prints `Skilled Worker visa sponsor`, `Sponsored N workers in <year> (Home Office data)` and `Licensed sponsor since <year>` — quote those three as the Layer-2 evidence |
| NZ | MBIE accredited employers XLSX (Zenodo/mbie mirror) | header on row 6, col 4 = Accreditation Status (`Active`/`Interim`), col 0 = Organisation, col 1 = Trading |
| AU | Approved/accredited sponsor FOI PDF (`workvisalawyers.com.au/uploads/news/Approved-Sponsor-List-*.pdf`) | `pdftotext -layout`; OCR noise, names partially mangled. Full SBS list is NOT published — righttoknow returns Cloudflare 403, do not burn time on it |
| NL | `ind.nl/en/public-register-recognised-sponsors/public-register-work` | HTML, names live in `<th scope="row">` |
| IE | `enterprise.gov.ie/.../employment-permits-issued-to-companies-<year>.xlsx` | col `Employer Name`; proves permits issued, not that this posting sponsors |
| CA | open.canada.ca dataset `90fed587-1364-4f33-a9ee-208181dc0b97`, quarterly `tfwp_<year>q<n>_pos_en.xlsx` | LMIA positives only; filter by NOC. Very narrow coverage — an employer absent here is weakly informative. A Job Bank posting carrying `LMIA Status: Pending` is **not** an approved positive — keep the row only if the JD accepts `other candidates, with or without a valid Canadian work permit`, and write `Pending LMIA — NOT yet approved` in the verification column |

Markets with **no** public register (UAE, SG, SA, QA, DE, most of EU): write zero rows for them and say so explicitly. Do not substitute "likely sponsors" reasoning.

## Name matching (false positives are the main failure)

- `norm(name)`: lowercase, strip punctuation, collapse spaces, then drop trailing legal suffixes (`pty ltd`, `ltd`, `limited`, `bv`, `b.v.`, `gmbh`, `inc`, `plc`, `sa`, `nv`, `uc`). Cast to `str` first — numeric cells crash `.lower()`.
- Accept: exact match after `norm`, OR containment only when **both** names ≥12 chars, both ≥2 tokens, `abs(len(a)-len(b)) <= 12`, and the shorter matches on a word boundary.
- A UK/IE/AU branch of a global firm is **not** evidence for a different country's register. Match per market only.
- Agencies (Hays, Robert Walters, Michael Page, Perigon, Archway, Hunter Campbell, Randstad, Adecco, Manpower, Talent, Staffing): the register entry proves the *agency* is licensed, not the end employer. Keep the row but mark it clearly in the eligibility column as an indirect/agency advert with the employer named only at application stage. Never present it as verified.
- Containment matching silently swallows multinational lookalikes (`Michael Page` inside `michael page international limited`). Audit rejected multi-national cases by hand before trusting the count.

## Output honesty

- Register presence = the employer *can* sponsor, not that it *will* for this role. Say that in the summary.
- Quote the year of the evidence (`sponsored 36 visas in 2025`), never a bare `Yes`. A stale count still proves licensing, and the year makes the claim auditable.
- Never write `Immigration Eligibility Verified: Yes` for an agency advert.
- Never invent an HR email. Leave the column empty and note "apply via ATS".
- Registers are snapshots — record the register date in the run summary.
