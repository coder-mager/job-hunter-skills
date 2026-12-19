# Discovery boards: what each yields, and how to read it

Use for a "cari lowongan terbaru, taruh di tracker" harvest. Each board answers a different question — label the row's source (col P) with the board, and the visa claim (col R/S) with what that board can actually prove.

| Board | Country | Proves | Cannot prove |
|---|---|---|---|
| `sponsorhire.co.uk` | UK | Employer sits on the Home Office register of licensed sponsors (register date printed per page) | That this requisition will be sponsored |
| `sponsorjobs.co` | UK | Employer holds a Skilled Worker licence; CoS counts per year (Home Office FOI) | That this requisition will be sponsored |
| `jobarvis.co.nz` | NZ | Employer on the INZ accredited-employer snapshot (date stamped on every page) | That the ad offers sponsorship — most carry no visa wording at all |
| `lmia.ca` | CA | Employer **filed** an LMIA (page wording: "has applied … once the application is approved") — never a granted LMIA | Approval. Write col S `Pending LMIA — NOT yet approved`. Page also carries a `Languages` block that is the actual requirement (French-only = blocker) and an `Applications ends` date |
| `482jobs.com` | AU | The ad says sponsorship is available (often only *after probation*) | Employer identity — listings are anonymised ("Accounting firm, Sydney NSW") |
| `jobbank.gc.ca` | CA | The posting is live and names the employer | Any LMIA: "LMIA requested" means filed, not approved |
| `lmia.a3eecosystem.com` | CA | Positive LMIAs already granted for a NOC, with province + quarter | Any individual open requisition |
| `arbeidsplassen.nav.no` | NO | Live NAV (state) postings; `/stillinger?searchString=<term>` and `occupationLevel1=Finans` both filter; RSS available | No visa data at all — NO has no sponsor register |
| `als.fo` (+ `euraxess.fo`, employer sites) | FO | Live Faroese postings under `/en/finding-work` | No visa data; the market is tiny — expect single digits |
| `jobthing.nl` | NL | Employer’s own site is the apply target; IND-sponsor badge on the listing | That the badge means this req is sponsored |
| `nodutchneeded.com` | NL | Same IND register match, twice-daily refresh, English-only filter | Employer names hidden behind membership |
| `iamexpat.nl` | NL | Live expat-facing postings, category + city | No visa data at all |
| `togetherabroad.nl` | NL/EU | Live vacancies incl. DE-based roles | No visa data; much of it outplacement/coaching |
| `applywave.app` | global | LMIA count per posting, country pages | Aggregator — resolve to employer before writing |
| `jaabz.com` | global | Explicit visa-sponsorship / relocation / remote filter | Tech-only corpus; near-zero finance yield |
| `inburgering.org` | NL | IND public register (13,192 orgs), KvK search | No jobs — the job list is currently offline |

## Netherlands boards (verified 2026-12)

NL is the one market where the register check is free and reliable, so build the row from **register membership + the employer’s own listing**, exactly like sponsorhire in the UK.

- **`inburgering.org/indsponsor/jobs` does not exist** (404, and `/nl/…` too). The real paths are `/indsponsors` (overview), `/indsponsors/companies` (searchable IND register — 13,192 recognised organisations, search by name or KvK) and `/indsponsors/jobs`, which currently renders *"The job list is not available right now"*. Treat it as a **Layer-2 register checker**, never as a discovery board, and never write a row from it.
- **`jobthing.nl`** is the NL equivalent of sponsorhire: English-speaking jobs, sponsors marked per listing, and `?q=` genuinely filters (`/jobs?q=accountant&visa_sponsor=1` → "54 open"). Detail pages are `/jobs/<id>-<slug>`; the site states *"You always apply on the employer's own website"*, so resolve col I to the employer ATS where available. Col S: `IND recognised sponsor (jobthing badge) — register match, role not confirmed`.
- **`nodutchneeded.com`** carries the better filters (`/visa-sponsor-jobs` = 620 live roles at 79 register sponsors; `/browse/finance-and-legal` = 71 live) but **company names are members-only (€9/month)** and the free view shows title, city, category, date only. Use it to *count* the market and confirm the employer exists; do not write a row from a free listing unless the employer name is visible.
- **`iamexpat.nl/career/jobs-netherlands`** — ~201 live expat postings, detail = `/career/jobs-netherlands/<category>/<slug>/<token>`. No visa signal whatsoever, so it is a discovery-only board: gate the fetched body via `gate.screen()` and expect most rows to fail Layer-1.
- **`workinsoutholland.nl` is a typo — the live domain is `workinsouthholland.nl` (double H).** It is a career-guide/municipal-programme site (CV, cover letter, job-board guides, Delft Career Days), not a listing board. Recorded here only so a future sweep does not burn a call on the NXDOMAIN.
- **`togetherabroad.nl/vacancies`** — real listings at `/jobs/job-<slug>-<id>-<lang>.html`, paginated `?JobsListPage=N`, but the corpus skews German/multilingual-sales roles and the site’s main business is paid career coaching. Low finance yield; check the posting’s location line before routing to INTL vs LOCAL.
- **`applywave.app/visa-sponsorship-jobs/`** is global, not NL: `/visa-sponsorship-jobs/<cc>` per country, `/visa-sponsorship-jobs/<slug>` per role, and detail pages print an LMIA count ("1 LMIA position (2026)") — usable as col S evidence for CA rows. **The page is client-rendered: `curl` returns an 85 KB shell and `web_extract` gets "Loading…"** — open it in the browser tool and wait, or the row body is empty and prescore drops it as `title_offtrack`.
- **`jaabz.com`** is tech-only (programming, data, ML, cyber, devops, product, blockchain). The working filter paths are `/jobs/visasponsorship`, `/jobs/relocation`, `/jobs/remote`; role-scoped paths such as `/jobs/finance/visasponsorship` **404**. Sweep it only for the Finance Automation/BI track and expect the finance subset to be near zero.


## sponsorhire.co.uk: enumerate the occupation page, not the sitemap and not the search query

sponsorhire is the highest-yield UK source because it is the *only* one that pre-filters to register-licensed employers, so a plain finance sweep returns hundreds of usable rows instead of the usual 0. Reach it correctly:

- **The sitemap is not a listing.** `sitemap.xml` → `sitemap-jobs-1/2/3.xml` yields 14k URLs whose finance-slug subset is mostly occupation landing pages and guides, not postings. Harvesting them returns 0 gate passes.
- **`?q=` is ignored.** `/jobs?q=accountant` returns byte-identical HTML for every query, and `/roles/*` 404s. Do not build a search loop on it.
- **What works:** the occupation listing pages — `/occupation/finance-accounting` plus the matching `/guides/*-roles-at-licensed-sponsors` page — then follow their `/job/<slug>` links and paginate them. Each detail page yields, in plain text: `Licensed sponsor: <name>`, `Employer on register <date>`, `Pay:`, `Occupation group:`, and an outbound `adzuna.co.uk/jobs/details/...` apply link.

The page states its own ceiling — *"A sponsor licence means the employer is on the Home Office register. It does not mean this role is sponsored."* Copy that into col S as `Home Office licensed sponsor` + `Licence only - role not confirmed`. Never let a register hit become `Yes (sponsor)`.

Also: the JD body on this board is an Adzuna **extract**, so `gate.screen()` on it will legitimately find no sponsorship wording. Screen by register membership here, not by JD keyword — and say so in the row note.

## Two false-positive traps that will silently zero a whole board

- **Site navigation looks like a requirement.** sponsorhire lists "For applicants from: Germany · France · …" in every page's nav. A language gate that fires on the bare language name dropped 272 of 739 real finance postings. Require a requirement word (`required|must speak|fluent|native|proficient|business level`) within ~±220 chars of the language name AND no softener (`nice to have|advantage|desirable|preferred|plus`) in that window before rejecting.
- **Site boilerplate looks like a visa signal.** The same board prints "We're a job board. We don't take CVs or sponsor visas." on every page. Left in the body it made 243 of 243 postings read as a sponsorship *refusal*. Strip the site's own banner/chrome (`We're a job board.*sponsor visas`, `Daily alerts:...`) before any regex screen, and when 100% of a board hits the same verdict, suspect the scraper before believing the data.

## Fetching quirks

- **sponsorjobs.co directory/search pages return 403** (`/jobs?q=...`, `/jobs/accountant`, `/jobs/payroll`). Use `web_search` snippets for discovery, then `web_extract` a single `/jobs/<slug>` URL — detail pages extract fine.
- **Job detail URLs are slug-guessable and that is a trap.** A wrong slug does not 404; the site serves a valid page for a *different* employer with HTTP 200. Before writing a row, confirm the extracted page's employer name and title equal the ones you searched for; discard the hit silently if they differ.
- **jobarvis.co.nz** pages render a "Visa support stated in the ad" block. Read it literally: `No clear visa wording found` + `employer is accredited` means the employer *may* sponsor, not that it does. Copy that sentence pattern into col S; do not upgrade to "Yes — sponsor".
- **482jobs.com** hides the client behind an agency. Write col B as `(name withheld — <sector> client)` and put the validation caveat in col S. Never invent a company name.
- **Job Bank Canada** postings quote NOC and hourly/annual wage — copy those into col Y. "LMIA requested" / "LMIA application under review" is col S `Pending LMIA — NOT yet approved`; a posting with no LMIA line at all is `No LMIA mentioned — verify work authorisation`, not a sponsor.

## Ad-slug / posting-date hygiene

Capture both the posting date and the ad's own risk flags in the note: closing date, licence/degree requirements the user lacks (CAANZ membership, full clean driving licence, ACCA qualified), and "sponsorship after probation" clauses. These are what make a row `Not Applied` worthy or a `Medium` match.
