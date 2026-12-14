"""Collapse duplicate (company,title) groups in one tracker tab. Descending deletes.

Usage: edit TAB/LABEL at the top, then run with a python that has googleapiclient.
Keeps the earliest row of each group; if a group has a row with a real status
(anything but blank/Not Applied), that row is kept instead so history survives.
Reports per-group before/after so the drop list is reviewable.
"""
import re, html, unicodedata, collections
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

SID = "<SPREADSHEET_ID>"
TOK = r"<YOUR_TOKEN_DIR>/google_token.json"
TAB = "Job Tracker (INTL)"          # or "Job Tracker (LOCAL)"
FIRST = 4                          # first data row; LOCAL = 5
LAST = "Y"                         # INTL = Y (25 cols); LOCAL = V (22 cols)

svc = build("sheets", "v4", credentials=Credentials.from_authorized_user_file(
    TOK, scopes=["https://www.googleapis.com/auth/spreadsheets"]))


def norm(s):
    s = html.unescape(str(s)).lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def cell(r, i):
    return str(r[i]) if len(r) > i else ""


def read():
    return svc.spreadsheets().values().get(spreadsheetId=SID,
        range=f"'{TAB}'!A{FIRST}:{LAST}",
        valueRenderOption="UNFORMATTED_VALUE").execute().get("values", [])


def delete_rows(lines):
    """Descending order — ascending shifts every later index and deletes the wrong row."""
    if not lines:
        return 0
    meta = svc.spreadsheets().get(spreadsheetId=SID).execute()
    gid = next(s["properties"]["sheetId"] for s in meta["sheets"]
               if s["properties"]["title"] == TAB)
    svc.spreadsheets().batchUpdate(spreadsheetId=SID, body={"requests": [
        {"deleteDimension": {"range": {"sheetId": gid, "dimension": "ROWS",
                                      "startIndex": ln - 1, "endIndex": ln}}}
        for ln in sorted(lines, reverse=True)]}).execute()
    return len(lines)


rows = read()
groups = collections.defaultdict(list)
for i, r in enumerate(rows):
    k = (norm(cell(r, 1)), norm(cell(r, 2)))
    if k[0]:
        groups[k].append(i + FIRST)

drop = []
for k, lines in groups.items():
    if len(lines) < 2:
        continue
    keep = next((ln for ln in lines
                 if cell(rows[ln - FIRST], 4) not in ("", "Not Applied")), lines[0])
    losers = [ln for ln in lines if ln != keep]
    drop += losers
    print(f"{len(lines)}x {k[0][:28]} | {k[1][:40]} -> keep row {keep} {cell(rows[keep - FIRST], 0)}, drop {losers}")

print(f"rows {len(rows)} dup groups {sum(1 for v in groups.values() if len(v) > 1)} drop {len(drop)}")
delete_rows(drop)

rows = read()
keys = [(norm(cell(r, 1)), norm(cell(r, 2))) for r in rows if cell(r, 1)]
print(f"after: rows {len(rows)} residual dup groups {len(keys) - len(set(keys))}")
print("status", collections.Counter(cell(r, 4) for r in rows).most_common())
