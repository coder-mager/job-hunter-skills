# Pre-apply screening of `Not Applied` rows

Goal: for every `Not Applied` row, a one-line verdict — `fit` / `caution` / `blocker` / `unverified` — with the exact quote that justifies it, so the user can delete the junk rows and apply the rest confidently.

## Procedure

1. Read the tab (`A3:Y400` INTL, `A4:V400` LOCAL) and filter `col E == "Not Applied"`. Dump rows to a scratch JSON in the workspace with `{row, id, emp, title, country, url, notes}` so progress survives timeouts.
2. Bulk-fetch with `web_extract` in batches of 5; append each batch's results to the same scratch file. Anything the extractor returns an error for is a candidate for the browser pass.
3. Browser pass (`browser_exec`, live pane) for JS-walled hosts: LinkedIn, Indeed, SEEK, Greenhouse, RemoteOK, Careerjet. Per URL: `new_tab(u); wait_for_load()`, then grab `document.title` plus the description container's `innerText`.

   ```python
   b = js("(()=>{const e=document.querySelector('.description, .job-description, .jobs-description__content, #jobDescriptionText'); return (e?e.innerText:document.body.innerText).slice(0,2500)})()")
   ```

4. Scan bodies for the blocker keywords: `sponsor`, `visa`, `right to work`, `residency`, `citizen`, `must be performed from`, `relocat`, `on-site`/`hybrid`/`days per week`, `fluent`, `native`, plus any language name; and the dealfit keywords `salary`, `£`, `per annum`, `years`, `qualified`, `CA/CPA`, `ACCA`, `CIMA`.
5. Compare fetched `document.title` against the tracker row title. A mismatch means the URL is a redirect or a stale slug — that row is a dead link.
6. Report as a table: `🔴 hard blockers`, `🟠 caution`, `❌ unverified/blocked`, and a one-line "remaining N rows pass the coarse screen". Write nothing until GO.

## Blocker taxonomy

| Class | Trigger | Verdict |
|---|---|---|
| Language | Required language the user doesn't speak (e.g. "Fluent Ukrainian", "Upper-Intermediate English **and** X") | 🔴 delete |
| Geofenced remote | "must be performed from within <country>", "remote–<country>" | 🔴 delete |
| Right to work | "must have residency / valid work visa / citizen / PR" | 🔴 delete (not a sponsorship sign) |
| Dead link | jobviewtrack 404, LinkedIn slug → unrelated posting, empty URL cell | 🔴 delete |
| Onsite/hybrid | Onsite or N-days-in-office at an overseas site, agency posting on behalf of client | 🟠 caution |
| Pay | USD/month well under market for the seniority | 🟠 caution |
| Timezone | Overlap hours that mean a night shift (e.g. 8–17 EST for a resident in a much later time zone) | 🟠 caution |

## Source-specific notes

- **RemoteOK**: body section is `.description`; the page's country sidebar is boilerplate. RemoteOK also republishes the same description across many rows — read the role paragraph, not the nav.
- **jobviewtrack.com/v2/<opaque>**: aggregates expire; expect 404 and treat as dead. Do not salvage by guessing the employer's own careers page silently — either verify a real replacement URL in the browser or mark the row unverified.
- **LinkedIn cross-region**: `uk.linkedin.com/jobs/view/<slug>-<id>` sometimes lands on an unrelated posting (a Greek hotel manager, a Swedish retail role, a US custodian). Title mismatch is the signal; slug alone is not proof the job exists.
- **Careerjet / Indeed / SEEK**: Cloudflare CAPTCHA or "Request Blocked" from a datacenter IP; unverified. The user can open them in the personal browser pane and log in.
- **Greenhouse** (`job-boards.greenhouse.io`): renders server-side and extracts cleanly; also confirms the posting is still live.