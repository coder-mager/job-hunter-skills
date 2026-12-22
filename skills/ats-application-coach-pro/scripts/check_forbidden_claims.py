#!/usr/bin/env python3
"""Scan a finished cover letter / CV for claims the candidate cannot make.

Usage: C:/Python314/python.exe check_forbidden_claims.py <letter.docx|letter.pdf>
Exit 1 on a hard violation, 0 with warnings otherwise.

HARD FAILS (credential or platform claims references/candidate-facts.md forbids):
  CPA, CA, ACCA, ACA, CIMA, chartered, fully qualified  -> no professional qualification exists
  Xero outside an allowed phrase                        -> certified only, never used in production

WARNS (a human must read these; a true sentence and a false one look identical
       to a regex):
  SAP, TM1, Oracle, NetSuite, Dynamics, Workday, Pronto, MYOB, QuickBooks,
  Viewpoint, Sage, Jonas, CMiC, Procore, Tableau, PeopleSoft
  -> fine only in a negative sentence ("I have not used SAP") or a
     desirable/I-can-learn framing; never as the candidate's own system.

Why this exists: word-count and page-count gates pass a letter that quietly
claims a platform the candidate never operated. Facts live in
references/candidate-facts.md; this script is the mechanical backstop.
"""
import re
import sys
from pathlib import Path

CREDENTIAL = re.compile(r"\b(?:CPA|ACCA|ACA|CIMA)\b|\bchartered\b|\bfully qualified\b", re.I)
PLATFORM = re.compile(
    r"\b(?:SAP|TM1|Oracle|NetSuite|Dynamics|Workday|Pronto|MYOB|QuickBooks|Viewpoint|"
    r"Sage|Jonas|CMiC|Procore|Tableau|PeopleSoft|Xero)\b", re.I)
NEG = re.compile(r"\b(?:not|never|no|without|haven't|has not|have not)\b", re.I)
XERO_OK = [
    r"Xero Certified (?:Associate|Professional)",
    r"Xero certification",
    r"Xero L[12]",
    r"never used (?:it|Xero) in a production",
    r"not used in a production",
    r"have not used Xero",
]
SENT = re.compile(r"[^.!?\n]+[.!?]?")


def text_of(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        import fitz
        return "\n".join(p.get_text() for p in fitz.open(path))
    import docx
    return "\n".join(p.text for p in docx.Document(str(path)).paragraphs)


def sentence_at(text: str, pos: int) -> str:
    for m in SENT.finditer(text):
        if m.start() <= pos < m.end():
            return m.group(0).strip()
    return ""


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    text = text_of(Path(argv[1]))
    fails, warns = [], []

    for m in CREDENTIAL.finditer(text):
        fails.append((m.group(0), sentence_at(text, m.start())))

    for m in PLATFORM.finditer(text):
        sent = sentence_at(text, m.start())
        if m.group(0).lower() == "xero":
            if not any(re.search(p, sent, re.I) for p in XERO_OK):
                fails.append((m.group(0), sent))
        elif not NEG.search(sent):
            warns.append((m.group(0), sent[:160]))

    for tok, sent in fails:
        print(f"FAIL {tok!r}: {sent}")
    for tok, sent in warns:
        print(f"WARN {tok!r} in a non-negative sentence: {sent}")

    if fails:
        print(f"\n{len(fails)} hard violation(s) — fix the copy, do not soften the gate.")
        return 1
    print(f"no hard violations; {len(warns)} platform mention(s) need a human read")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
