# Employer ATS query recipes — keyless, plain HTTP, whole board + JD in one call

Priority 1 in both hunters is *the employer's own ATS*. These are the endpoint shapes that actually
return JSON over plain HTTP, with no key, no browser and no login. Verified 2026-12 against real
tenants; the shapes are stable even when a tenant's open postings are not.

Use them in this order — each is cheaper than scraping the careers page HTML.

## 1. Workday CxS (the most common large-employer ATS)

```
POST https://{host}/wday/cxs/{tenant}/{site}/jobs
Content-Type: application/json

{"appliedFacets":{},"limit":20,"offset":0,"searchText":"<city or country>"}
```

- `tenant` = the first label of the host (`acme.wd3.myworkdayjobs.com` → `acme`); `site` = the path
  segment of the careers URL (`/en-US/AcmeCareers` → `AcmeCareers`). **Never guess either** — pull
  both out of the employer's own careers page HTML with
  `([\w.-]+\.myworkdayjobs\.com)/(?:[a-z]{2}-[A-Z]{2}/)?([\w%\-]+)`.
- Response: `{total, jobPostings:[{title, locationsText, externalPath, postedOn, bulletFields}]}`.
- Posting URL = `https://{host}/en-US/{site}` + `externalPath`.
- **Do not trust `total`.** Several tenants return `total: 0` while `jobPostings` is populated, and a
  few return `locationsText: null` for every row. When that happens, page with `searchText: ""` and
  filter `locationsText` yourself against your target locations.
- Paginate by `offset` (20–25 per page). Hammering one tenant gets you HTTP 429 — throttle to ~0.5 s
  between calls and treat 429 as "slow down", not as a dead endpoint.

## 2. Oracle Recruiting Cloud (Fusion / Taleo successor)

```
GET https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true
    &finder=findReqs;siteNumber={site},limit=25,keyword=<term>,sortBy=POSTING_DATES_DESC
```

- `items[0].TotalJobsCount` and `items[0].requisitionList[].{Title, PrimaryLocation}`.
- `siteNumber` is `CX_1`, `CX_1001`, `CX_2`, … per tenant — again, read it from the careers page.

## 3. Eightfold (used by many multinationals)

```
GET https://{host}/api/apply/v2/jobs?domain={company_domain}&start=0&num=20&query=<term>
```

- `count` and `positions[].{name, locations}`.
- `domain` is the employer's web domain (`vale.com`, `bcg.com`), **not** the eightfold host.
- The eightfold host must be alive: a live employer can still 404 on
  `/api/apply/v2/jobs` for every domain you try — treat that as a dead path and skip the employer.

## 4. SuccessFactors Career Site Builder

```
GET {base}/search/?q=<term>&searchResultView=LIST
```

- Regex `href="(/job/[^"]+)"` for slugs; the slug usually encodes location + title + requisition id,
  e.g. `/job/Papua-Technical-Expert%2C-Geologist-99967/1446886000/`.
- Read the result count from the page text (`"N results"`); a slug with no target-market city in it
  is a global hit, not a local posting.

## 5. Greenhouse / Lever / Ashby / BambooHR (keyless, whole board)

```
GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
GET https://api.lever.co/v0/postings/{company}?mode=json
GET https://api.ashbyhq.com/posting-api/job-board/{org}
GET https://{sub}.bamboohr.com/careers/list          # + /careers/{id}/detail
```

`content=true` returns the full JD inline — that is the cheapest corpus for keyword screening.

## What this ladder is worth (measured, be honest about it)

A full sweep of a 27-employer registry (Greenhouse/Lever/Ashby/Workday) returned **2,717 postings →
64 finance-fit after a title prescore → 0 postings that passed a keyword visa gate**. Corporate ATS
JDs essentially never mention work authorisation. So:

- Run the ATS ladder **first** for its cheap JD corpus and its *visa-unstated* list, not for tracker
  rows.
- Then spend the real effort on boards whose **employer population is pre-filtered** to sponsors
  (`sponsorhire`, `lmia.ca`, `482jobs`, Job Bank) — see `discovery-sources.md` in the tracker skill.
- Report the ATS yield as "0 gate passes, N candidates for the sponsor-register check", not as a
  failure. The rows come from the second half of the ladder.

## Hosts that refuse scripted access (skip, don't retry)

Repeatedly measured from a normal office host:

- **403 / conn-reset**: several large corporate careers pages, and every Phenom-based careers site
  (no verified JSON API) — treat "Phenom" as skip.
- **404 / DNS fail**: `careers.pageuppeople.com`, assorted `jobs.<company>.com` hosts that no longer
  resolve, regional consultancy subdomains.
- **422 Unprocessable (Workday)**: means *the tenant or site name is wrong*, not that the employer
  has no jobs. Re-derive the pair from the careers page HTML before trying again; three 422s on
  guessed names is wasted effort.

Record the skip in the row's evidence column with the reason — `No scripted access (403)` — the same
way a dead posting is recorded. Never pad the tab with a guess from a blocked host.
