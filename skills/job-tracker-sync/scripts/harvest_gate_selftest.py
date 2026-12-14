"""Self-check for col N normalisation + the 80% entry rule. Run: python harvest_gate_selftest.py"""
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from harvest_gate import score_pct, passes_score

cases = [
    ("5", 100), ("4", 80), ("3", 60), ("-2", -40), ("1", 20),
    ("84", 84), ("68", 68), ("100", 100), ("80", 80),
    ("High (88% - 4.4/5.0)", 88),
    ("Medium-High (80% - 4.0/5.0)", 80),
    ("Very High (95% - 4.8/5.0)", 95),
    ("Medium (75% - 3.75/5.0)", 75),
    ("Low-Medium (65% - 3.25/5.0)", 65),
    ("", None), ("Not stated", None),
]
bad = 0
for raw, want in cases:
    got = score_pct(raw)
    ok = (got is None and want is None) or (got is not None and want is not None and abs(got - want) < .01)
    if not ok:
        bad += 1
        print("FAIL", repr(raw), "->", got, "want", want)
assert bad == 0, f"{bad} score_pct failures"

pass_cases = [("4", True), ("80", True), ("Medium-High (80% - 4.0/5.0)", True),
              ("5", True), ("3", False), ("79", False), ("", False), ("Not stated", False)]
for raw, want in pass_cases:
    assert passes_score(raw) is want, f"passes_score({raw!r}) != {want}"
print(f"score_pct: {len(cases)} cases OK | passes_score: {len(pass_cases)} cases OK")
