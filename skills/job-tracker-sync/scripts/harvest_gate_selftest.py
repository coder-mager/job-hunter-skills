"""Self-check for col N normalisation, the entry-score rule, employer naming and the
visa/RTW keyword screen. Run: python harvest_gate_selftest.py"""
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from harvest_gate import score_pct, passes_score, has_named_employer, visa_gate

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

employer_cases = [
    ("(name withheld — client)", False),
    ("Board (employer hidden - contractor)", False),
    ("Private Advertiser", False),
    ("Confidential (employer not disclosed)", False),
    ("(employer not shown on LinkedIn)", False),
    ("Michael Page (Client Undisclosed)", True),
    ("Pavago (client undisclosed)", True),
    ("Acme Manufacturing Ltd", True),
    ("", False),
]
for co, want in employer_cases:
    assert has_named_employer(co) is want, f"has_named_employer({co!r}) != {want}"

# Each phrasing below is one an employer actually posted and one a narrow regex missed.
visa_cases = [
    # explicit offers -> open
    ("We offer visa sponsorship for the right candidate.", "open"),
    ("Eligible for a Certificate of Sponsorship under the Skilled Worker route.", "open"),
    ("Open to international applicants; relocation package included.", "open"),
    ("AEWV accredited employer, we support work visa applications.", "open"),
    ("EU Blue Card sponsorship available.", "open"),
    # hard bars, including noun forms a bare 'right to work' regex misses
    ("Applicants must have eligibility to work in Australia.", "barred"),
    ("You must have full working rights in Australia.", "barred"),
    ("Unrestricted eligibility for employment in Australia is required.", "barred"),
    ("Do not apply if you are not authorized to work in Canada.", "barred"),
    ("We are unable to sponsor visas for this position.", "barred"),
    ("Candidates must have the right to work in the UK; this role does not qualify for a "
     "certificate of sponsorship.", "barred"),
    ("Permanent residency within New Zealand is required.", "barred"),
    ("Australian citizens only.", "barred"),
    ("This position requires an existing security clearance.", "barred"),
    # offer + refusal in one ad: refusal wins
    ("We will sponsor the right person. However, sponsorship is not available at this level.",
     "barred"),
    # silence is its own verdict, never a pass
    ("Manage the month-end close and support the annual audit.", "silent"),
    ("", "silent"),
    # board policy chrome is not the employer's refusal
    ("We don't take CVs or sponsor visas. A sponsor licence does not mean this role is "
     "sponsored. Finance analyst role.", "silent"),
    # a conditional offer is an offer: the red hit sits in the same sentence as the route
    ("You must have the right to work in the UK, or be eligible for visa sponsorship "
     "under the Skilled Worker route.", "open"),
    ("Candidates must have the right to work in Canada, or be willing to sponsor the "
     "right candidate.", "open"),
    # ...but an explicit refusal in that same sentence keeps the bar
    ("You must have the right to work in the UK, or be eligible for sponsorship. "
     "We will not sponsor.", "barred"),
]
for text, want in visa_cases:
    got = visa_gate(text)["visa"]
    assert got == want, f"visa_gate({text[:60]!r}) -> {got}, want {want}"

print(f"score_pct: {len(cases)} cases OK | passes_score: {len(pass_cases)} cases OK | "
      f"has_named_employer: {len(employer_cases)} cases OK | visa_gate: {len(visa_cases)} cases OK")
