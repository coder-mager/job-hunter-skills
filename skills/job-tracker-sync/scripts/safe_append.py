#!/usr/bin/env python3
"""Append tracker rows at the BOTTOM of a tab — never at the top.

Why this exists: `values().append` guesses the table and has landed rows on row 1,
above the title rows and above the header, which breaks every header-relative read.
This resolves the header row itself, computes the first free row, and writes with
`values().update` so the target range is chosen by us, not by Sheets' table detection.

Usage:
    PY=<venv with googleapiclient>
    export TRACKER_SHEET_ID=<your spreadsheet id>
    export TRACKER_TOKEN=<path to google_token.json>
    "$PY" safe_append.py rows.json --tab "Job Tracker (INTL)"            # plan only
    "$PY" safe_append.py rows.json --tab "Job Tracker (INTL)" --commit   # write + verify
    "$PY" safe_append.py --selfcheck

rows.json: {"rows": [[...], ...]} — each row at the tab's own width
(INTL 25 = A:Y, LOCAL 22 = A:V). Col A may be "" to auto-number from the tab's
current max ID, or a concrete ID that must not already exist in the tab.

Notes learned in production:
  - `values().append` returning success is not proof the row is at the bottom; this
    script never uses it.
  - If the tab's rowCount equals the last populated row, Sheets refuses the write with
    `Range (...) exceeds grid limits`. Call `grow()` first (appendDimension).
  - Read back with the identity columns (A + E), not just the status: an off-by-N write
    lands a valid-looking row on the neighbour.
"""
import json
import os
import re
import sys

SHEET = os.environ.get("TRACKER_SHEET_ID", "")
TOKEN = os.environ.get("TRACKER_TOKEN", "")
WIDTH = {"Job Tracker (INTL)": 25, "Job Tracker (LOCAL)": 22}
PREFIX = {"Job Tracker (INTL)": "JOB-", "Job Tracker (LOCAL)": "LOC-"}


def col_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def header_index(values):
    """1-based row of the 'Job ID' header, or None."""
    for i, r in enumerate(values):
        if r and str(r[0]).strip() == "Job ID":
            return i + 1
    return None


def id_map(values, hdr, prefix):
    pat = re.compile(r"^" + re.escape(prefix) + r"\d+$")
    return {str(r[0]).strip(): i + 1 for i, r in enumerate(values)
            if i >= hdr and r and pat.match(str(r[0]).strip())}


def next_ids(pos, prefix, n):
    """Continue the tab's numbering, keeping its own zero-padding width."""
    top = max(pos, key=lambda k: int(k[len(prefix):]))
    pad = len(top) - len(prefix)
    base = int(top[len(prefix):])
    return [f"{prefix}{str(base + 1 + i).zfill(pad)}" for i in range(n)]


def plan(values, tab, rows):
    hdr = header_index(values)
    assert hdr, f"{tab}: no 'Job ID' header found — refusing to write"
    hdr_row = list(values[hdr - 1]) + [""] * 5
    assert str(hdr_row[4]).strip() == "Application Status", f"{tab}: row {hdr} is not the header"
    pos = id_map(values, hdr, PREFIX[tab])
    assert pos, f"{tab}: no data rows found — refusing to write"
    last = max(pos.values())
    width = WIDTH[tab]
    fresh = next_ids(pos, PREFIX[tab], len(rows))
    out = []
    for i, row in enumerate(rows):
        row = list(row)
        assert len(row) <= width, f"row is {len(row)} cells, wider than {width} (A:{col_letter(width)})"
        row += [""] * (width - len(row))
        if not str(row[0]).strip():
            row[0] = fresh[i]
        assert str(row[0]).strip() not in pos, f"ID collision: {row[0]}"
        out.append(row)
    ids = [r[0] for r in out]
    assert len(set(ids)) == len(ids), "duplicate IDs inside the batch"
    return hdr, last + 1, out


HEADER = ["Job ID", "Company / Employer", "Job Title", "Country", "Application Status"]


def selfcheck():
    intl = [["", "", "", "", "MASTER PLAN"], ["Candidate"], [""], HEADER,
            ["JOB-001", "A", "T", "Australia", "Applied"], ["JOB-002", "B", "T", "Canada", "Applied"]]
    hdr, start, out = plan(intl, "Job Tracker (INTL)", [["", "C", "T", "Ireland", "Applied"]])
    assert (hdr, start, out[0][0], len(out[0])) == (4, 7, "JOB-003", 25), (hdr, start, out[0][:1])
    loc = [["", "", "", "", "MASTER PLAN"], ["Candidate"], [""], HEADER,
           ["LOC-009", "A", "T", "Local Market", "Applied"]]
    hdr_l, start_l, out_l = plan(loc, "Job Tracker (LOCAL)", [[], ["LOC-020", "B", "T", "Local Market", "Applied"]])
    assert (hdr_l, start_l, [r[0] for r in out_l]) == (4, 6, ["LOC-010", "LOC-020"]), (hdr_l, start_l, out_l)
    assert len(out_l[0]) == 22 and col_letter(25) == "Y" and col_letter(22) == "V"
    for bad in ([[ "Job ID"]], [], [HEADER[:4] + ["Status"]]):
        try:
            plan(bad + [[]], "Job Tracker (INTL)", [[]])
            raise RuntimeError("a tab without a real header must be refused")
        except AssertionError:
            pass
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        return selfcheck()
    assert SHEET and TOKEN, "set TRACKER_SHEET_ID and TRACKER_TOKEN first"
    path = sys.argv[1]
    tab = sys.argv[sys.argv.index("--tab") + 1]
    commit = "--commit" in sys.argv
    rows = json.load(open(path, encoding="utf-8"))["rows"]

    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(TOKEN, ["https://www.googleapis.com/auth/spreadsheets"])
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    svc = build("sheets", "v4", credentials=creds)
    get = lambda rng: svc.spreadsheets().values().get(
        spreadsheetId=SHEET, range=rng, valueRenderOption="UNFORMATTED_VALUE").execute().get("values", [])

    width = col_letter(WIDTH[tab])
    values = get(f"'{tab}'!A1:{width}")
    hdr, start, out = plan(values, tab, rows)
    end = start + len(out) - 1
    rng = f"'{tab}'!A{start}:{width}{end}"
    print(f"header row {hdr}; append {len(out)} rows at {rng}; ids {out[0][0]}..{out[-1][0]}")
    if not commit:
        print("plan only — pass --commit to write")
        return

    # A tab sitting at its grid capacity refuses the next row: grow it first.
    meta = svc.spreadsheets().get(spreadsheetId=SHEET, includeGridData=False).execute()
    for sh in meta["sheets"]:
        props = sh["properties"]
        if props["title"] != tab:
            continue
        if end > props["gridProperties"]["rowCount"]:
            svc.spreadsheets().batchUpdate(spreadsheetId=SHEET, body={"requests": [{"appendDimension": {
                "sheetId": props["sheetId"], "dimension": "ROWS", "length": end - props["gridProperties"]["rowCount"]}}]}).execute()
            print(f"grew grid to {end} rows")

    svc.spreadsheets().values().update(spreadsheetId=SHEET, range=rng,
                                       valueInputOption="USER_ENTERED", body={"values": out}).execute()
    back = get(f"'{tab}'!A1:{width}")
    assert header_index(back) == hdr, f"header moved to row {header_index(back)} — inspect before any further write"
    got = [str(r[0]).strip() for r in back[start - 1:end]]
    assert got == [r[0] for r in out], f"read-back mismatch: {got}"
    # Identity, not just the ID column: an off-by-N write lands a valid row one row up.
    for i, row in enumerate(back[start - 1:end]):
        assert str(row[2]).strip() == str(out[i][2]).strip(), f"row {start + i}: title mismatch (wrong row?)"
        assert str(row[4]).strip() == str(out[i][4]).strip(), f"row {start + i}: status mismatch"
    print(f"VERIFY OK — {len(got)} rows at {start}..{end}, header still row {hdr}")


if __name__ == "__main__":
    main()
