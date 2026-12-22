"""Print the word count and text of the last rendered line of every text block.

Usage: python3 last_line_words.py <letter.pdf>

The PDF comes from `scripts/page_count.ps1 -Docx <copy.docx> -Pdf <out.pdf>`.
Needs pymupdf, which lives under `python3` in this workspace, not the venv.

A block (paragraph or bullet) whose last line holds 1-2 words is a widow: reword
that block to shed 2-4 words so the final line fills, then rebuild and re-render.
Never fix a widow by shrinking type or moving margins.

The single-word sign-off line ("Kind regards," / "Sincerely,") is legitimate.
"""
import sys

import pymupdf


def main(path):
    doc = pymupdf.open(path)
    page = doc[0]
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        lines = [" ".join(s["text"] for s in line["spans"]).strip()
                 for line in block["lines"]]
        lines = [line for line in lines if line]
        if lines:
            print(f"{len(lines[-1].split()):>2} | {lines[-1]}")
    doc.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "letter.pdf")
