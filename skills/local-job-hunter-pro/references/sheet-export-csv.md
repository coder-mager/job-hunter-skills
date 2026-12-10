# Google Sheets Export via CSV (Read-Only Fallback)

When Google Sheets is uneditable due to **Drive storage quota exceeded** (`Penyimpanan penuh`), use the public export endpoint to read the data without write access.

## Endpoint
```
https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/export?format=csv&gid=<GID>
```
- `SPREADSHEET_ID`: from the sheet URL (the long hash in `/d/<ID>/edit`)
- `GID`: the sheet/tab ID from URL parameter `gid=` or `#gid=`

## Usage
```bash
curl -s -L "https://docs.google.com/spreadsheets/d/<SPREADSHEET_ID>/export?format=csv&gid=<GID>" -o job_tracker_local.csv
```

## Finding a Tab's GID (before you can export it)
You usually need a tab's `gid` to export it, but only the URL's current tab gid is visible. To get the gid of any other tab:

1. Open the sheet in a browser (cloud or local).
2. Click the tab whose gid you need (locate it by text: find the SPAN with exact text, get its center x/y via `getBoundingClientRect()`, then `click_at_xy(x,y)`).
3. Read `location.href` after the click — the new `gid=<N>` in the URL is that tab's gid.
4. Export with that gid.

Pitfall: guessing gids (0,1,2,...) does NOT reliably map to tabs — a sheet's numeric gids are arbitrary (e.g. `1074535110`), and small integers may point at other tabs or return an HTML login/`<!DOCTYPE html>` page (a failed export looks like an HTML page, not an empty CSV). Always click-to-reveal instead of guessing.

## Caveats
- Only works if the sheet is **anyone with link can view** (not restricted)
- Returns CSV of the **entire tab** (no cell-range filtering)
- Read-only — cannot write back
- If sheet is private, returns HTML login page instead of CSV

## When to Use
- Drive storage full → write blocked
- No Google OAuth token available
- Quick read for analysis without full API setup

## Verification
After download, verify:
```bash
wc -l job_tracker_local.csv  # row count
head -5 job_tracker_local.csv  # header check
```