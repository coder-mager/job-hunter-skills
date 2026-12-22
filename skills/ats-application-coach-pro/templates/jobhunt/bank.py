"""Fact-bank reader: the bullet/tenure lookups a letter generator is allowed to use.

Ship beside `provenance.py` inside your `JOBHUNT_DIR` (the folder holding `cv_content.json` and
`experience_years.json`). Every bullet a letter uses is resolved here by a unique lowercase
substring — never typed from memory. A lookup that returns 0 hits or more than 1 hit is a hard
error: 0 means the claim does not exist, >1 means the substring is ambiguous and the letter would
silently cite the wrong duty.

    from jobhunt.bank import Bank
    bank = Bank(".")                 # directory holding both JSON files
    bank.bullet("reconciled")        # -> the one bullet containing that substring
    bank.years("specialism")         # -> whole-year count for a skill key
    bank.facts_text()                # -> the blob provenance.check() searches

Run its self-check as a module from inside that directory: `python -m jobhunt.bank`.

Pure stdlib. No candidate data ships with this file.
"""
from __future__ import annotations

import json
from pathlib import Path

from .provenance import facts as _facts_blob


class Bank:
    def __init__(self, root: str | Path = "."):
        root = Path(root)
        self.content = json.loads((root / "cv_content.json").read_text(encoding="utf8"))
        ey = root / "experience_years.json"
        self.years_bank = json.loads(ey.read_text(encoding="utf8")) if ey.is_file() else {}
        self._bullets = [
            b["text"]
            for job in self.content.get("experience", [])
            for b in job.get("bullets", [])
            if b.get("text")
        ]

    # -- bullets -----------------------------------------------------------------
    def bullet(self, sub: str) -> str:
        hits = [t for t in self._bullets if sub.lower() in t.lower()]
        if len(hits) != 1:
            raise SystemExit(f"bullet lookup '{sub}' -> {len(hits)} hits")
        return hits[0]

    def bullets(self) -> list[str]:
        return list(self._bullets)

    # -- tenure ------------------------------------------------------------------
    def years(self, skill: str) -> int:
        """Whole years for one skill key. Two counts are never merged."""
        whole = self.years_bank.get("skills_whole", {})
        if skill in whole:
            return int(whole[skill])
        raw = self.years_bank.get("skills", {}).get(skill)
        if raw is None:
            raise SystemExit(f"unknown tenure key '{skill}' in experience_years.json")
        return int(raw)

    def total_years(self) -> int:
        return int(self.years_bank.get("total_work_whole",
                                       self.years_bank.get("total_work_experience", 0)))

    # -- provenance --------------------------------------------------------------
    def facts_text(self, extra: str = "") -> str:
        return _facts_blob(self.content, self.years_bank, extra=extra)


def _selftest() -> int:
    import tempfile

    root = Path(tempfile.mkdtemp(prefix="bank_"))
    (root / "cv_content.json").write_text(json.dumps({
        "experience": [{"bullets": [
            {"text": "Reconciled 4 sites monthly."},
            {"text": "Reconciled 900 payroll records."},
        ]}],
    }), encoding="utf8")
    (root / "experience_years.json").write_text(json.dumps({
        "skills_whole": {"a": 9}, "total_work_whole": 11,
    }), encoding="utf8")

    bank = Bank(root)
    cases: list[tuple[str, bool]] = []

    cases.append(("unique bullet resolved",
                  bank.bullet("4 sites") == "Reconciled 4 sites monthly."))
    cases.append(("tenure lookup", bank.years("a") == 9 and bank.total_years() == 11))

    for sub in ("reconciled", "invented duty"):
        try:
            bank.bullet(sub)
        except SystemExit as exc:
            cases.append((f"{sub} lookup raises", "hits" in str(exc)))
        else:
            cases.append((f"{sub} lookup raises", False))

    from .provenance import check
    cases.append(("bank supports a real claim",
                  check("Payroll for 900 records across 4 sites.", bank.facts_text())["ok"]))
    cases.append(("bank rejects an invented figure",
                  not check("Payroll for 5000 records.", bank.facts_text())["ok"]))

    fails = [name for name, ok in cases if not ok]
    for name in fails:
        print("FAIL", name)
    print(f"bank self-check: {len(cases) - len(fails)}/{len(cases)} cases OK")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(_selftest())
