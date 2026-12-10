# Apply via Hermes Preview Pane (Manual Login Handoff)

Use when the apply link is a portal that requires login (Indeed, Seek, JobStreet, LinkedIn Easy Apply, NHS Jobs, ACCA Careers, Job Bank, Greenhouse/Lever ATS with account, etc.) or when the portal has an anti-bot wall (Cloudflare, reCAPTCHA, "blocked").

## Workflow (the agent NEVER types credentials)

1. Open the posting in the preview pane: `desktop_preview(action='open', url=<posting URL>, label='<ID> <company>').`
2. Inventory interactables: `drive_preview(action='elements', max=60)` to capture refs for Sign In / Apply / email / password fields.
3. Report the refs and labels to the user in their own language; tell them to log in manually in the preview pane. Do NOT type a password, card, CVC or 2FA code — even if shown.
4. Wait for the user's confirmation ("logged in" / "submitted").
5. After the user submits, read the preview pane (`desktop_preview(action='read')`) to capture the confirmation / application ID, then update the tracker row status (Applied) via the Sheets API.
6. If the portal shows "Apply with Indeed" / "Easy Apply" pre-filled review, the user clicks Submit; the agent only verifies the review page and records the result.
7. **Screener surveys** (Indeed SmartApply "Answer screener questions" / Easy Apply forms): inventory fields with `drive_preview(action='elements')`. Employer questions such as current salary, expected salary, notice period and visa status are personal facts — ask the user via the `clarify` tool (offer option choices) rather than inventing values. Type confirmed answers with `drive_preview(action='type')`, then Continue through the review page to the Submit button for the user to click.

## Rules

- Never auto-click Submit / Apply / Sign in on the user's behalf.
- Never store credentials in vault or memory; the browser session lives in the preview pane only.
- If the page is blocked (403/Cloudflare), report the blocker and hand the URL to the user for manual application in their own browser; do not retry in a loop.
- One posting per preview tab; close the tab after the result is recorded to keep the pane usable.
- After a successful apply, patch the tracker row (status + date applied + direct apply URL if it changed) and confirm the new state back to the user.
