# Recovering the tracker after a wrong-row write

Use when a bulk write has already landed on the wrong rows (URLs/statuses appearing under neighbours' IDs) and hand-fixing from memory is losing ground.

## 1. Get a real "before" state, not your own dump

Your last `rows.json` is not a baseline — it is a snapshot of a tab that the user is also editing. Drive revisions give you what was actually there.

```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
creds = Credentials.from_authorized_user_file(TOKEN, scopes=["https://www.googleapis.com/auth/drive"])
d = build("drive", "v2", credentials=creds)
revs = d.revisions().list(fileId=SHEET, maxResults=200).execute()["items"]
```

- Drive **v2** `revisions()`, not v3 — v3 exposes no export of an old body.
- Paginate with `nextPageToken`; the default page is 50 and the revision you want is often on a later page.
- Pick the newest revision whose `modifiedDate` is **before** the damaging write.
- Export it: `revisions().get(fileId, revisionId=...)` then fetch `exportLinks["text/tab-separated-values"]` with a session already authorised by the same credentials object (e.g. `requests.Session()` primed by `google.auth.transport.requests.AuthorizedSession(creds)`). A full 650-row tracker exports in seconds, ~400 KB.
- TSV line *i* corresponds to sheet row *i+1* (1-indexed): a parsed row index maps to a sheet row with `+1`. Confirm by asserting `JOB-001` lands on row 4.

## 2. Attribute every difference before touching anything

The diff against the revision is contaminated by the user's own concurrent edits, all of which must be **left alone**:

| Diff shape | Owner | Action |
|---|---|---|
| ISO date ↔ 5-digit integer (`2026-12-13` ↔ `46369`) | nobody — read-format artifact | ignore; re-read with `FORMATTED_VALUE` to compare text |
| `[Dedupe …]` in F, and rows present in the baseline but gone live | user's dedupe | ignore; gaps are correct |
| New IDs at the bottom (`JOB-000652`+ under baseline `JOB-000651`) | user / other process | ignore; they shift every row below them |
| `Applied`, `Not Qualified`, `Withdrawn`, `Rejected` where baseline had `Not Applied` | user's Gmail sync / manual pass | ignore; never revert |
| A note carrying **your** marker (`[Dead-link recovery …]`, `[Status check …]`) on a row that is not in your target list | you | revert to baseline |
| A URL belonging to a target ID parked on a different ID | you | revert to baseline, then re-apply at the right row |
| Baseline had a value, live is blank | often a write whose range truncated the row | inspect individually; restoring the baseline value is usually right |

Rule of thumb: **only revert cells whose live value you can prove you wrote** — your marker in the note, or an exact match to a URL/status string from your own plan file. Everything else gets reported, not fixed. Reverting the user's own status flips is worse than the original bug.

## 3. Rebuild one patch, then apply once

1. Re-derive `row_of` from a **fresh** `A4:Y` read (`FORMATTED_VALUE`) in the same script that writes — never reuse the row map from the read that was already wrong.
2. Build `patch = {"E412": val, "I412": val, "V412": val, ...}` keyed by *current* row, holding both the reverts and the intended target writes.
3. Assert row identity before sending: for every key, the current row's col A must equal the ID the patch intends.
4. One `values().batchUpdate(..., valueInputOption="USER_ENTERED")`. A one-shot batch means drift can only happen once, and the read-back catches it.
5. Read back `A4:Y` and re-assert: every target row shows the intended URL/status, no non-target row carries your marker, no non-target row's URL equals a URL from your plan. Both counts must be 0 before reporting done.

## 4. Prefer the batch over per-row writes

A 100-cell batch costs one write call and one read-back to verify — cheaper and safer than 40 single-cell writes with 40 verifications. Prefer the batch, and keep the ID assert in the loop that builds it.
