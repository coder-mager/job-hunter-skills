"""Claim-bank provenance gate: every figure in a letter must exist in the fact bank.

Why this exists: a tailored letter is written from `cv_content.json` bullets and the tenure
numbers in `experience_years.json`. Any number typed from memory — a percentage, a headcount, a
year count — is a claim the CV never made and a recruiter can check in one line. This gate fails
loudly, before a file is produced.

Ship this package inside your `JOBHUNT_DIR` (the folder holding `cv_content.json`), so the letter
generator can do:

    sys.path.insert(0, str(JOBHUNT_DIR))
    from jobhunt.provenance import check

Limits worth knowing: this gate catches numbers the bank never contains. It cannot tell "eleven
years in <specialism>" from "eleven years in <field>" when both counts exist in the bank — that
blending is prevented by the rule, not by the regex: build the tenure sentence from
`experience_years.json` numbers only, and state both counts when both are cited.

Scope the check to claim-bearing prose ONLY — the opening paragraph, the bullets, and the
availability line. Do not scan the gap paragraph (it names credentials in order to deny them) or
the motive paragraph (it quotes the advert's own figures); scanning those flags the letter
against itself and leaves no honest way to disclose a gap.

Usage:

    import json
    from pathlib import Path
    from jobhunt.provenance import facts, check

    bank = json.loads(Path("cv_content.json").read_text(encoding="utf8"))
    ey   = json.loads(Path("experience_years.json").read_text(encoding="utf8"))
    res  = check("\\n\\n".join([OPENING, AVAIL] + [f"- {b}" for b in BULLETS]),
                 facts(bank, ey, extra="9 years project accounting 11 years in the field"))
    if not res["ok"]:
        raise SystemExit(f"unsupported claim(s): {res['missing']}")

Pure stdlib, no network, no candidate data.
"""
from __future__ import annotations

import json
import re
from typing import Iterable

# A claim-bearing number: 900, 1,200, 98%, 3.5, 24+, 1.5M
NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?:\s?[%+]|\s?[mk]\b)?", re.IGNORECASE)
# "9 years", "11+ yrs", "3 year" — the tenure class that gets rounded by accident.
YEARS = re.compile(r"(\d+)\s*\+?\s*(?:years?|yrs?)", re.IGNORECASE)
WORD_YEARS = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)"
    r"\s*(?:\+)?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
WORD_TO_DIGIT = {w: i for i, w in enumerate(
    ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
     "eleven", "twelve"], start=1)}
WORD_TO_DIGIT.update({"fifteen": 15, "twenty": 20})
# A bare calendar year is not a claim about the candidate; it is usually a date or a deadline.
BARE_YEAR = re.compile(r"^(19|20)\d{2}$")


def facts(*banks: dict, extra: str = "") -> str:
    """Flatten the fact banks into one text blob the gate can search.

    `extra` carries numericfacts the letter cites that live outside the JSON banks — the two
    tenure counts, a headcount, a before/after pair. Put a figure there ONLY when it is real in
    the bank; never widen `extra` to make a failing check pass.
    """
    return "\n".join([json.dumps(b, ensure_ascii=False, sort_keys=True) for b in banks] + [extra])


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def check(text: str, fact_text: str, *, ignore_years: bool = True) -> dict:
    """Return {"ok", "checked", "missing", "reasons"}.

    A number passes when its normalized form appears in the normalized fact blob. Containment is
    one-directional on purpose: the bank writing `900+` satisfies a letter saying `900 workers`,
    because the bank number is the stronger statement.
    """
    fact_norm = _norm(fact_text)
    missing: list[str] = []
    reasons: dict[str, str] = {}

    # 1. Numeric claims, incl. percentages and magnitudes.
    for raw in NUMBER.findall(text):
        tok = raw.strip()
        if ignore_years and BARE_YEAR.fullmatch(tok):
            continue
        if _norm(tok) not in fact_norm:
            missing.append(tok)
            reasons[tok] = "number not in the fact bank"

    # 2. Tenure in words. "eleven years in <specialism>" is the classic rounding error —
    #    the bank holds 9 in the specialism and 11 in the field, and blending them is a claim.
    for word in WORD_YEARS.findall(text):
        n = WORD_TO_DIGIT.get(word.lower())
        if n is None:
            continue
        if _norm(str(n)) not in fact_norm and _norm(word) not in fact_norm:
            missing.append(f"{n} years")
            reasons[f"{n} years"] = "tenure written as a word the bank does not hold"

    # 3. Digit tenure, caught twice so the reason string is useful.
    for n in YEARS.findall(text):
        key = f"{n} years"
        if key in missing:
            continue
        if _norm(n) not in fact_norm:
            missing.append(key)
            reasons[key] = "tenure number not in the fact bank"

    return {
        "ok": not missing,
        "checked": len(NUMBER.findall(text)) + len(YEARS.findall(text)),
        "missing": missing,
        "reasons": reasons,
    }


def _selftest() -> int:
    bank = {
        "experience": [
            {"employer": "Example Ltd", "bullets": [{"text": "Reconciled 4 sites monthly."}]}
        ],
        "skill_groups": [{"text": "Payroll for 900+ workers"}],
    }
    f = facts(bank, extra="9 years in the specialism, 11 years in the field")
    cases = [
        ("Payroll for 900 workers across 4 sites.", True, "bank number satisfies a narrower claim"),
        ("Reconciled 4 sites and 98% of accounts.", False, "98% is invented"),
        ("I have 9 years in the specialism and 11 in the field.", True, "both counts stated"),
        ("I have eleven years in the specialism.", True,
         "KNOWN LIMIT: the bank holds 11 for the field, so a regex cannot tell the two apart"),
        ("I have twelve years in the specialism.", False, "word tenure absent from the bank"),
        ("Employer is hiring through 2026.", True, "bare calendar year is not a claim"),
        ("Managed 3.5 FTE and 24+ invoices.", False, "two invented figures"),
    ]
    fails = 0
    for text, want_ok, why in cases:
        res = check(text, f)
        got = res["ok"]
        if got != want_ok:
            fails += 1
            print(f"FAIL want ok={want_ok} got={got}: {why} -> {res['missing']}")
    print(f"provenance self-check: {len(cases) - fails}/{len(cases)} cases OK")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
