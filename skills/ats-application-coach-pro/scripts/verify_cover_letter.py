#!/usr/bin/env python3
"""Gate a rendered cover letter PDF before it ships.

Run:  <WORD_PYTHON> scripts/verify_cover_letter.py letter.pdf "<date>" "<company>" "Dear Hiring Manager,"

Why this exists: a per-job build() that loops over BODY calling
add_para(..., bullet=(kind == "b")) renders the template's ("", DATE) /
("", RECIPIENT) / ("", SALUTATION) entries as EMPTY PARAGRAPHS. The letter
still comes out one page, word count unchanged, and last_line_words.py
tidy — it just has no date, no employer address, no salutation. Only the
PDF text layer (or a vision pass) catches it. Assert, don't eyeball.

Exit 1 on any defect so it can gate a batch.
"""
import sys


def check(pdf, must_have=(), expect_pages=1):
    import pymupdf
    d = pymupdf.open(pdf)
    defects = []
    if len(d) != expect_pages:
        defects.append(f"pages: {len(d)} (expected {expect_pages})")
    text = "\n".join(p.get_text() for p in d)
    norm = " ".join(text.split())
    for needle in must_have:
        if needle and " ".join(needle.split()) not in norm:
            defects.append(f"missing from text layer: {needle!r}")
    return len(d), defects


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    pdf, must = argv[1], argv[2:]
    if not pdf.lower().endswith(".pdf"):
        # pymupdf will happily open a .docx as a nonsense document and report a
        # fake page count, which reads as a real defect. Refuse instead.
        print(f"FAIL — {pdf!r} is not a PDF; run scripts/docx_to_pdf.py first")
        return 2
    pages, defects = check(pdf, must)
    print(f"pages {pages}")
    for d in defects:
        print("DEFECT:", d)
    if defects:
        print("FAIL — header block or body truncated by the build, not a copy edit")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
