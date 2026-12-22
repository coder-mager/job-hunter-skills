# Extracting from sponsor-specialist boards (lmia.ca, 482jobs.com, sponsorjobs.co)

These boards are React/JS heavy and hide detail; a direct `web_extract` of list pages only returns a rendered snapshot, and detail links often 403 to naive fetch tools. Working path:

## 1. Discover the listing IDs from the list page

The HTML is a normal server-rendered page for the list. Save it and regex the posting slugs:

```bash
curl -sL -A "Mozilla/5.0" "https://lmia.ca/jobs?search=accountant" -o lmia_list.html
# slugs look like: jobs/accountant-50611421  (title-slug-7digitId)
grep -oE 'jobs/[a-z0-9-]+-[0-9]{6,}' lmia_list.html | sort -u
```

## 1b. 482jobs.com — use the WordPress REST API, not HTML scraping

`482jobs.com` runs WordPress; the job listings are a custom post type exposed at `/wp-json/wp/v2/job-listings`. This is by far the cheapest bulk harvest — one JSON call per keyword, no HTML parsing, no pagination loops:

```bash
curl -s -A "Mozilla/5.0" \
  "https://482jobs.com/wp-json/wp/v2/job-listings?search=accountant&per_page=50&_fields=id,date,link,title" \
  -o 482_accountant.json
```

- **A UA header is mandatory.** Without `-A "Mozilla/5.0"` the endpoint returns an empty body / non-JSON and `json.load` dies on `char 1`.
- `_fields=id,date,link,title` keeps responses tiny; add `content` only for the entries you actually shortlist (`?slug=<slug>&_fields=content`), because full bodies blow the response up.
- Run the same query once per track keyword (one short keyword per role track from §2b of the facts file), merge by `id` — an id appearing in two result sets is one posting.
- `date` is a good freshness signal (ISO, `T00:55:33` style): anything older than ~30 days is usually stale farm/vineyard filler.
- Detail content carries the pay band (`starting from $79,500 per annum plus superannuation`), the visa line (`Employer-sponsored visa opportunities are available…`), and the requirement block — read `content` before scoring.

## 2. Fetch each detail page to a file (works for lmia.ca / 482jobs.com)

```bash
for s in accountant-50611421 accountant-50542267; do
  curl -sL -A "Mozilla/5.0" "https://lmia.ca/jobs/$s" -o "j_$s.html"
done
```

Detail pages on lmia.ca DO fetch fine with a normal UA (`web_extract` also worked). `sponsorjobs.co` also serves detail pages to `web_extract` and to `curl -A "Mozilla/5.0"` — the 403 only appears on some paths; try the normal UA before declaring it index-only.

### sponsorjobs.co specifics

- List search is `https://sponsorjobs.co/jobs?q=<term>` — **`?search=` and `?sector=` are ignored and silently return the unfiltered feed** (identical byte size for every query is the tell). Only `?company=<slug>` is a real filter.
- Harvest slugs the same way: `grep -oE '/jobs/[a-z0-9-]+-[0-9]{6,}' page.html | sort -u`.
- A closed posting replaces the advert with `Closed` + `This role is no longer accepting applications.` — check that string before trusting any scraped title; a closed page still renders, so "page fetches" is not "role open".
- Each open detail page states licensing evidence directly: `Skilled Worker visa sponsor`, `Sponsored N workers in <year> (Home Office data)`, `Licensed sponsor since <year>`. That block is the Layer-2 proof to quote; `Sponsorship offered` / `Sponsorable from abroad` / `Borderline for a visa` are the three sponsorship tiers on the card.
- Search results mix unrelated sectors when the query is loose; filter harvested slugs by a regex built from your own track keywords (§2b of the facts file) rather than trusting the query.

## 3. Parse the saved HTML by text-token sequence, not regex on the whole doc

Strip `<script>`/`<style>` blocks, collapse tags to newlines, then walk the token list. Field values are the tokens adjacent to known labels:

- `hiring` token: token before = company, token after = title (minus " with LMIA").
- `$.../hour` or `$.../year` token: pay.
- `Location` → next 2 tokens = city, province.
- `Applications ends` → next 2-3 tokens = closing date. A `Closed` page carries `Applications closed` instead of `N days left` — treat those as expired, not as a zero-day-live posting.
- `LMIA Status:` → next token = `Approved` or `Pending`. `Pending` means the employer has filed an application, not that sponsorship exists — never write `Verified: Yes` for a pending LMIA row; state `Pending LMIA — NOT yet approved` in the verification column.
- The eligibility block (`The employer accepts applications from: ...`) is the Layer-1 gate. The phrase `other candidates, with or without a valid Canadian work permit` means overseas applicants are accepted; a block listing only `a Canadian citizen / a permanent resident / a temporary resident with a valid work permit` means CA-only — reject despite the LMIA.
- A `Hybrid` / `Remote` / `On site` token in the same block = work mode.
- `Education` / `Experience` → next 1 token.

A full working parser that dumps all job records as JSON lives at `scripts/parse_lmia.py` (run after `curl` writes the `j_*.html` files into one dir; output: `lmia_final.json`).

## Pitfalls

- **482jobs withholds the employer and gates apply behind paid membership.** The detail page is public and states pay/visa/requirements, but the company name is masked and "Apply" requires a membership. Record the row with an explicit placeholder employer (`Australian Hotel Group (employer undisclosed)`, `NDIS Services Provider (employer undisclosed)`) and a NOTE saying membership is required — never invent a company name, and never drop a role that passes Layer-1 just because the employer is hidden.
- **Path mismatch when scraping from bash and parsing with the Hermes venv python.** `$TMPDIR` resolves to `/tmp` in the shell, but the native interpreter cannot open MSYS paths — `FileNotFoundError: '/tmp/lmia/...'`. Save the HTML under a native path (`$LOCALAPPDATA/Temp/lmia`) and pass that same native path (`<DRIVE>/.../AppData/Local/Temp/lmia`) to the parser.
- Company and title: the `<title>… at COMPANY (LMIA Job) | LMIA.ca` tag is the reliable source. The `hiring` sentence matches only in the hero copy, so token-adjacency parsing returns `null` for company/title on many pages — fall back to the title tag rather than shipping a record with empty employer.
- Publish/closing dates appear as `DD Mon YYYY` tokens, possibly followed by a human "X days left" token — keep only the ISO-ish date tokens. A `Closed` page carries `Applications closed` instead of `N days left` — treat those as expired, not as a zero-day-live posting.
- HTML entities (`&#39;`, `&amp;`) must be unescaped before matching.
- The same job appears once per search page; dedupe by the numeric slug id.
- Verify the `jobbank.gc.ca` source link (official Job Bank mirror) is recorded when present — it is the authoritative/stable apply link, not the LMIA page.
