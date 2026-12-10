# Gmail → Sheet Status Sync (rejections, ACKs, outcomes)

Goal: turn the mailbox into truthful `Rejected` / interview / offer statuses without inventing anything and without double-marking the wrong row.

## 1. Search wide, classify narrow

Run 4–5 overlapping Gmail queries, union the message IDs, then classify by body — never by subject alone.

```
subject:(unfortunately OR unsuccessful OR "not successful" OR "not progressed" OR "regrets to inform" OR "other candidates" OR "not shortlisted")
subject:("application update" OR "application status" OR "your application" OR "regarding your application")
"we regret to inform" OR "not to progress" OR "after careful consideration" OR "move forward with other" OR "keep your CV on file" OR "talent pool"
("position has been filled" OR "vacancy has been closed" OR "role is now closed" OR "hiring freeze" OR "role on hold")
"not been selected" OR "unsuccessful on this occasion" OR "not advancing"
```

SEEK-specific rejection wording to match: `unlikely to progress further` (employer marked the application unsuitable on SEEK). SEEK also emits ACK mail with `successfully submitted` — never treat that as an outcome.

## 2. Extract bodies — multipart and HTML traps

- `payload.body.data` is empty for most ATS mail (Workday, Lever, Greenhouse, JobAdder). Walk `payload.parts` recursively and decode every part with `base64.urlsafe_b64decode(part['body']['data'])`.
- Strip `<style>…</style>` and `<script>…</script>` BEFORE regex matching. Workday/JobAdder/SuccessFactors templates embed CSS with words like `not`, `no longer`, `display:none`; leaving the stylesheet in produces rejection hits on pure acknowledgement mail.
- After stripping, collapse whitespace and match the rejection regex list on the plain text. A hit in CSS-only text is a false positive.

```python
def clean(t):
    t = re.sub(r'(?is)<style.*?</style>', ' ', t)
    t = re.sub(r'(?is)<script.*?</script>', ' ', t)
    t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', t.replace('&nbsp;', ' ')).strip()
```

Known false-positive phrases to require explicit context for: `future opportunit`, `keep your CV on file`, `we have received your application`. They appear in warm ACK templates too. Confirm with a hard phrase in the same body (`regret to inform`, `not been shortlisted`, `has not been successful`, `unlikely to progress`, `decided to move forward with other candidates`).

## 3. Map email → row by ROLE, not company

One employer often owns several tracked rows (e.g. a bank with 5 openings, a consultancy with 4, a government body with 2). Before writing, list EVERY row matching the employer name, print `(row, job_id, title, status, date_applied)`, and pick the row whose title matches the role named in the email subject/body.

- Rejecting a company with N tracked roles marks exactly one row. Marking the rest is a data-loss error the user cannot see.
- The user's own reply to a rejection email (`From: <their address>`, `Re: …`) appears in search results. Skip messages whose `From:` is their own mailbox and use the original recruiter message.
- If a rejection names an employer/role with NO row in the sheet, do not invent a row silently: report the list and ask before appending.

## 4. Status vocabulary already in the sheet

`Applied`, `Not Applied`, `Withdrawn`, `Rejected`, `Blocked (CF)`, `Blocked (Indeed)`. Column F sometimes already says `Unlikely to progress (…)` / `Match Score …` — F is a free-text note field, E is the status. Older rows may carry `Generated` or other legacy labels; normalize only the ones you are asked to fix.

## 5. Write with an identity guard, append the evidence

```python
cur = sh.spreadsheets().values().batchGet(spreadsheetId=SID,
      ranges=[f"{TAB}!A{r}:V{r}" for r in UPD]).execute()["valueRanges"]
for r, vr in zip(UPD, cur):
    row = vr.get("values", [[""]])[0] + [""] * 25
    assert row[0] == expected_job_id[r]      # row shifted? abort, do not write blind
    new_v = (row[21] + "\n" + note).strip()  # append, never overwrite JD text
```

- Set `E` = `Rejected`, append to `V` a dated evidence line: `[Rejected YYYY-MM-DD] <Employer> email: "have not been shortlisted on this occasion".` Keep one short verbatim fragment of the rejection wording — it is what makes the status auditable later.
- One `values.batchUpdate` with all ranges; `valueInputOption="USER_ENTERED"`.
- Do NOT clear `G` (Date Applied) or `H` (Follow-Up) — the application happened, the follow-up is simply moot.

## 6. Verify by re-read

Re-read `A4:E400`, print a `collections.Counter` of column E, and diff the counts against the pre-write snapshot. Report: rows changed (with the quoted evidence), rows already correct, and rejections with no tracked row.

## Windows / API notes

Run snippets under the Hermes venv interpreter or the `execute_code` kernel — the system `python3` lacks `googleapiclient`. Load `<HERMES_HOME>/profiles/personal/google_token.json` with `Credentials.from_authorized_user_file(path, scopes=[...])`; `gmail.modify` + `spreadsheets` cover this whole workflow. Do not print raw email bodies wholesale — print a truncated snippet per candidate and keep the full dump in a scratch JSON file.
