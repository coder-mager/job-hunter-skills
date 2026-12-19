# Sponsorship-claim audit — verifying `Not Applied` rows against advert text

Trigger: "periksa kembali baris Not Applied, apakah perusahaan benar-benar buka lowongan dengan visa sponsorship" / any request to re-check whether the tracker's visa columns are true.

## The distinction the whole audit exists for

`Visa Sponsorship Pathway` (col R) and `Immigration Eligibility Verified` (col S) as harvested from sponsor boards record an **employer-level licence** — "this company is on the Home Office / provincial register". That is NOT a role-level promise. SponsorHire states it verbatim on every page: *"A sponsor licence means the employer is on the Home Office register. It does not mean this role is sponsored."* NHS trusts, county councils and retailers routinely hire sponsor-licensed for clinical/nurse roles only and refuse all back-office posts. Audit verdicts therefore come from the **employer's own advert text**, never from cols R/S.

## Procedure

1. **Dump the audit set.** Read `A:Y` from the header row down, filter `col E == "Not Applied"`, save `na_rows.json` with `id, company, title, country, city, score, source, url, visa, elig, status`.
2. **Fetch pass 1** — every `Direct Apply URL`, threaded (`ThreadPoolExecutor(4)`), browser UA + `Accept-Language: en-GB`, retry 3x with backoff on 429/5xx. Record `fetch_status`; `-1` = gave up.
3. **Extract the outbound employer link from aggregator pages.** SponsorHire and friends reprint a teaser plus a link to the real advert. Find `href` candidates after the `From the advert` marker and keep the first that is not blacklisted. Blacklist: the aggregator itself, `gov.uk`, `fazier.com`, `twelve.tools`, `newtoolsweekly`, `adzuna`, `facebook`, `twitter`, `linkedin.com/share`, `/pricing`, `/about`, `/route`, `instagram`, `youtube`. Without this you fetch ~100 tool-catalogue pages and every one returns 502.
4. **Fetch pass 2** on the outbound URLs; store `outbound_status`, `final_url`, `outbound_text[:12000]`.
5. **Classify per sentence, after stripping boilerplate** (below). One pass per advert, sentence-level regex, first match wins with the precedence `CLINICAL_ONLY > DENIED > YES > RTW > AMBIG > SILENT`.
6. **Tier by text provenance** before writing anything — see "Tiers".
7. **Cross-check Gmail** for the employer's own policy statement (step under Pitfalls).
8. **Write back** cols Z:AC + flip statuses (see Writeback). Re-read `A:AC` and print the label distribution as the verification.

## Boilerplate must be removed BEFORE the negation regex

A sponsor board's chrome contains `we don't recruit, employ or sponsor anyone`, `we're a job board`, `this is not immigration advice`, `does not mean this role is sponsored`. A naive `no (visa )?sponsorship` / `don't … sponsor` regex scores those as refusals and produced **119 false negatives out of 360 rows** in one run. Drop the sentence if it matches:

```
we don['’]t recruit, employ or sponsor anyone | we['’]re a job board | we don['’]t take cvs
| does not mean this (particular )?role is sponsored | a sponsor licence means
| being on the register does not | register of licensed sponsors | sponsor checker
| this is not immigration advice | we don['’]t provide immigration advice
| project sponsor | programme sponsor | sponsorship and fundraising
| entry requirement visas and vaccinations | search by role | alert me to jobs | our client
```

Also drop any sentence carrying a URL, `cookie`, or `privacy`.

## Regex families

- **DENIED** (employer refuses this req): `(cannot|unable to|no longer able to|not able to|not in a position to) (offer|provide|support|consider|accept|obtain|apply for|secure)[^.]{0,70}sponsor`; `(do|does) not (offer|provide|hold|fulfil|meet)[^.]{0,70}sponsor`; `does not fulfil the requirements for visa sponsorship`; `sponsorship is not (available|offered|possible)`; `not open for sponsor`.
- **RTW demand** (candidate ruled out, weaker proof than DENIED): `right to work in the (uk|australia|…)`; `must already (have|hold) … (right to work|valid visa)`; `eligible for employment in … without sponsorship`; `proof of right to work`.
- **YES**: `sponsorship (is )?(available|offered|provided|possible|considered)`; `(we|can|may|happy to|able to|willing to) (sponsor|offer sponsorship)`; `accredited employer work visa`; `relocation support … visa sponsorship`; `we (do )?sponsor visas`.
- **CONDITIONAL** (NHS standard wording — weaker than YES): `require (current )?(skilled worker )?sponsorship[^.]{0,60}(welcome|considered)`. `Applications from job seekers who require current Skilled worker sponsorship … are welcome and will be considered alongside all other applications` is boilerplate that trusts print on every req; do not score it as a guarantee.
- **AMBIG**: only a screening question (`Would you need us to sponsor a work visa?`, `will you now or in the future require sponsorship`) or a bare `Right to Work` field. No commitment either way.
- **SILENT**: advert text read, zero sponsorship sentence. This is the majority and the audit's headline: absence of wording, not a refusal.

Explicit advert text that names sponsorship or right-to-work from the employer/ATS satisfies the `NOT PROVIDE WORKING VISA` evidence rule in SKILL.md — an advert is an employer statement, so it is valid there even without an email.

## Tiers (what counts as proof)

| Tier | Condition | Verdict ceiling |
|---|---|---|
| employer advert | outbound fetch 200 with >500 chars, or a non-aggregator URL that rendered | YES / DENIED / SILENT usable |
| employer careers page, board not disclosed | non-aggregator page | same, but note the source |
| job board only | 482jobs / visasponsor / employersponsoredjobs / sponsorjobs style URL and no outbound text | **CLAIMED ONLY** or **NOT VERIFIED** — never YES |
| blocked/dead | 401/403/410/429/blank | **NOT VERIFIED**, never a negative |

`name withheld — <sector> client`, `employer hidden`, and every 482jobs row fall in the third tier: the board's own headline (`… – Visa Sponsorship Available - 482 Jobs Australia`) is marketing copy, and some of those listings are already expired. Report them as unverified claims, not as sponsors.

## Gmail cross-check — the policy is often only in the reply

Advert text is not the only employer statement. When an advert is silent but a trust/council has answered the user, that reply is the strongest evidence available and usually states a policy the advert never prints: *"we are currently unable to offer Skilled Worker visa sponsorship for non-clinical positions … sponsorship may be considered for certain eligible clinical positions."*

```python
g.users().messages().list(userId="me", q='sponsorship "non-clinical"', maxResults=25)
```
Also try `"unable to sponsor"`, `"not eligible for sponsorship"`, `"visa sponsorship" (nurse OR nursing OR clinical)`. Read `format="full"`, walk `payload.parts` collecting `body.data`, base64url-decode, strip tags. Quote it against the swamping row (the SCAS reply matched the `Charity Finance Manager` row) and write it into col AA.

Implication to state in the report: a clinical-vs-back-office restriction is **internal policy, not advert text** — grep the whole corpus for `non-clinical` / `clinical roles only` to prove it (0–1 hits is normal), so screening on adverts alone cannot detect it. The only reliable check is asking the employer.

## Writeback

Layout — append four columns to the right of the existing 25 (INTL):

| Col | Header | Content |
|---|---|---|
| Z | Visa Sponsorship Evidence | the verdict label |
| AA | Evidence Quote (verbatim) | the matched sentence, `re.sub(r"\s+"," ",s)[:300]` |
| AB | Evidence Source & URL | `Employer advert via <host> \| <final_url>` (job board → `Job board listing (<host>) - employer not disclosed`) |
| AC | Evidence Checked | ISO date |

```python
meta = svc.spreadsheets().get(spreadsheetId=SS, fields="sheets.properties").execute()
gid, cc = [(s["properties"]["sheetId"], s["properties"]["gridProperties"]["columnCount"])
           for s in meta["sheets"] if s["properties"]["title"] == SH][0]
if cc < 29:
    svc.spreadsheets().batchUpdate(spreadsheetId=SS, body={"requests": [{"appendDimension": {
        "sheetId": gid, "dimension": "COLUMNS", "length": 29 - cc}}]}).execute()
```

Guard the widen — the grid is often **already 29 columns** while the data stops at Y, so an unconditional `appendDimension(length=4)` runs a second time on a re-run and pushes the header off. Then write the block in one shot with the header padded by one blank row: `grid = [hdr] + [row per data row]`, range `'<tab>'!Z3:AC{header+len(data)}`, `valueInputOption="RAW"`.

Build the row map from a fresh `A:` read inside the writing script and use `labels.get(jid)` with `if not L: continue` — the tab is ~900 rows while the audit set is ~360, and `labels[jid]` raises `KeyError` on the first non-audited row. Rows outside the audit set stay blank, never zero-filled.

**Status flip — only explicit advert-level denial.**

```python
flips = [k for k, v in labels.items() if v["label"].startswith("NOT SPONSORED - advert explicitly")
         or v["label"].startswith("NOT SPONSORED - existing right to work")]
```
Batch `values().batchUpdate` those rows to `E=NOT PROVIDE WORKING VISA`. Everything else stays `Not Applied` **with the label recorded in Z** — SILENT, UNVERIFIED, CLAIMED ONLY, AMBIGUOUS and CONDITIONAL are uncertainty, not refusal, and flipping them writes a lie into the status column that the Dashboard then counts. Report the flip list by ID so the user can veto any row.

Verify: re-read `A3:AC<last>`, assert every audited row has a non-empty col Z and a non-empty quote, print `Counter(col Z)` **and** the tab-wide `Counter(col E)`; the two must reconcile (`Not Applied` before − flips + pre-existing visa rows = after).

## Pitfalls that cost a rerun

- **`adverts.jsonl` written by a threaded loop is not valid line-JSON** — partial writes and interleaved buffers produce `Extra data: line 1 column 693` / `Expecting value`. Recover with `json.JSONDecoder().raw_decode` in a loop over the buffer; do not throw the file away.
- **`410 Gone` on a sponsor board is a dead listing, not a block** — assert "unreachable", never "not sponsored". Same for 401/403/429.
- **A single fetch pass is not enough.** Live listings hide behind the aggregator; ~1/3 of the audit set only became readable after the outbound pass. Count readability before classifying and report `advert text retrieved: N/360`.
- **Expression-of-interest != audit complete.** The deliverable the user wants is a full tab-wide label + flip, not a prose summary; "buat secara komprehensif" means every audited row gets a Z/AA/AB/AC cell.
- **One employer, several rows** (three rows under one retail chain, four under one health service) — classify each independently; a shared employer does not imply a shared sponsorship answer, and two rows pointing at the same outbound URL must be flagged so the count of confirmed sponsors is not inflated.
