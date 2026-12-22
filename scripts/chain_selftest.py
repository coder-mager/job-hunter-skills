#!/usr/bin/env python3
"""chain_selftest.py — one synthetic row through all five steps, no network, no credential, no sheet.

Every other check in this repo tests one skill in isolation: `harvest_gate` knows its own verdicts,
`score_match` its own axes, `ats_coverage` its own keywords, `safe_append` its own layout. None of
them proves the contracts *between* the skills still hold. That is what breaks quietly — a rename in
one skill's output leaves the next skill reading a key that no longer exists, and every unit test
stays green.

What this pins down:
  1. DISCOVER — the fields `harvest_gate.gate()` returns are exactly the fields the tracker reads.
  2. SCORE    — `score_match.score()` returns `pct` + `axes`, and `fmt()` takes the number, not the dict.
  3. CHECK    — `ats_coverage.coverage()` and `blockers()` run on the same JD text step 2 scored.
  4. TAILOR   — the CV renderer refuses a placeholder template (exit 1) and writes a real .docx.
  5. TRACK    — the row built from steps 1–3 is accepted by `safe_append.plan()` at the tab's width.

Run: python scripts/chain_selftest.py     (from the repo root, or from any directory)
Exit 0 all five contracts hold, 1 the first broken one is printed.

This does not test a live posting, a real Google Sheet or a rendered PDF for a real job — those need
network, credentials and a Word interpreter. It tests that the wiring is intact.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def load(name, path):
    """Import a skill script by file path. Each skill is its own directory, not a package, so a
    plain `import` depends on sys.path order — which silently picks the wrong copy if two skills
    ever ship a file with the same name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


harvest_gate = load("harvest_gate", SKILLS / "job-tracker-sync" / "scripts" / "harvest_gate.py")
score_match = load("score_match", SKILLS / "job-tracker-sync" / "scripts" / "score_match.py")
safe_append = load("safe_append", SKILLS / "job-tracker-sync" / "scripts" / "safe_append.py")

# Step 3 lives in `resume-ats-optimizer`, not in the tracker: one owner per artifact. An install
# that copied only the coach is missing this file, and the chain cannot run — say so by name
# instead of dying on a FileNotFoundError traceback.
ATS = SKILLS / "resume-ats-optimizer" / "scripts" / "ats_coverage.py"
if not ATS.is_file():
    raise SystemExit(
        f"FAIL — step 3 is absent: {ATS} not found.\n"
        "The chain needs all five skills. `ats_coverage.py` ships in `resume-ats-optimizer` "
        "only; copy that skill, or step 3 (CHECK) cannot run."
    )
ats_coverage = load("ats_coverage", ATS)

# One JD, written the way a real posting writes it: a named employer, a location line the Canadian
# boards print, an explicit sponsorship green flag, no red flag, no closing date.
JD = """Location
Calgary, Alberta

Senior Project Accountant
Northwind Energy Ltd

We are hiring a Senior Project Accountant to own cost control and monthly reporting across two
sites. Advanced Excel and SAP are required. Power BI and SQL are an asset.

We welcome applications from candidates requiring visa sponsorship. Relocation support available.

Responsibilities: cost control, variance analysis, month-end close, audit support.
"""
TITLE = "Senior Project Accountant"
COMPANY = "Northwind Energy Ltd"

fails = []


def check(step, label, cond, detail=""):
    print(f"{'OK  ' if cond else 'FAIL'} {step} {label}" + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(f"{step} {label}: {detail}")


# ---------------------------------------------------------------- 1 DISCOVER
# gate() fetches the URL; the fetch is the only network call, so it is replaced with the fixture text.
harvest_gate.fetch = lambda url: JD
raw = {"url": "https://example.invalid/jobs/1", "source": "lmia.ca",
       "company": COMPANY, "title": TITLE, "id": "SYN-1"}
rec = harvest_gate.gate(raw)
check("1", "verdict is a gate verdict", rec["verdict"] in ("PASS", "CAUTION"), rec.get("verdict"))
check("1", "employer is named", rec["named_employer"] is True)
check("1", "no visa bar", rec["visa"]["visa"] != "barred", str(rec["visa"]))
check("1", "carries every field the tracker reads",
      {"verdict", "reason", "visa", "named_employer", "deadline", "city"} <= set(rec), str(sorted(rec)))

# ---------------------------------------------------------------- 2 SCORE
sc = score_match.score(TITLE, JD)
check("2", "score returns pct + five axes",
      isinstance(sc.get("pct"), float) and len(sc.get("axes", {})) == 5, str(sc.get("axes")))
check("2", "fmt() takes the number, not the dict",
      isinstance(score_match.fmt(sc["pct"]), str) and not isinstance(score_match.fmt(sc["pct"]), dict))
check("2", "a sponsorable on-field role clears the floor", sc["pct"] >= 60, f"{sc['pct']}%")
chart = f"| Score {sc['pct']}% (" + ", ".join(f"{k} {v}" for k, v in sc["axes"].items()) + ") — JD read from URL |"

# ---------------------------------------------------------------- 3 CHECK
kw = ["cost control", "month-end close", "excel", "sap", "power bi", "sql", "audit support"]
cvr = "Project Accountant with eleven years of cost control, month-end close, audit support and " \
      "Excel and SAP reporting across two sites."
cov = ats_coverage.coverage(cvr, kw)
check("3", "coverage is 0-100 and split into matched/missing",
      0 <= cov["pct"] <= 100 and len(cov["matched"]) + len(cov["missing"]) == len(kw), str(cov["pct"]))
check("3", "coverage sees an absent keyword", "power bi" in cov["missing"], str(cov["missing"]))
check("3", "blocker scan on the same JD finds nothing", ats_coverage.blockers(JD) == [],
      str(ats_coverage.blockers(JD)))

# ---------------------------------------------------------------- 4 TAILOR
tpl = SKILLS / "ats-application-coach-pro" / "templates" / "cv_render.py"
with tempfile.TemporaryDirectory() as d:
    env = dict(os.environ, CV_OUT_DIR=d)
    r = subprocess.run([sys.executable, str(tpl)], capture_output=True, text=True, env=env)
    check("4", "placeholder CV template is refused (exit 1)", r.returncode == 1, f"exit {r.returncode}")
    made = [p for p in Path(d).glob("*.docx")]
    check("4", "the refusal still names the deliverable", bool(made), "no .docx written")

# ---------------------------------------------------------------- 5 TRACK
# The row is assembled from what steps 1-3 produced, at the tab's own width, with the ID left blank
# so safe_append numbers it.
HEADER = ["Job ID", "Company / Employer", "Job Title", "Country", "Application Status"]
# A real tab is never empty — safe_append refuses to number the first row of a blank sheet, because
# that is how it catches "wrong tab". The fixture carries one existing row for the same reason.
sheet = [["", "", "", "", "MASTER PLAN"], ["Fixture"], [""], HEADER,
         ["JOB-001", "Existing Co", "Accountant", "Ireland", "Applied"]]
# col V = the 22nd column = index 21. Everything between the five identity fields and col V is blank.
row = ["", COMPANY, TITLE, "Canada", "Not Applied"] + [""] * 16 + [chart]
try:
    hdr, start, out = safe_append.plan(sheet, "Job Tracker (INTL)", [row])
    ok = hdr == 4 and start == 6 and out[0][0] == "JOB-002" and len(out[0]) == 25
    check("5", "the chain's row is accepted at INTL width", ok, f"hdr={hdr} start={start} id={out[0][0]}")
    check("5", "the provenance string survives the pad in col V",
          len(out[0]) == 25 and out[0][21].startswith("| Score "), str(out[0][21])[:40])
except AssertionError as e:
    check("5", "the chain's row is accepted at INTL width", False, str(e))

print()
if fails:
    print(f"chain selftest FAILED — {len(fails)} contract(s) broken:")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1)
print("chain selftest OK — 5 steps, 0 failures")
