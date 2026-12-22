"""Georgia house CV renderer (A4, monochrome, single column).

Copy into a scratch dir, fill the DATA block, run with an interpreter that has python-docx.
After build(): copy the .docx to a plain scratch name and run
  scripts/page_count.ps1 -Docx <scratch.docx> -Pdf <scratch.pdf>
  scripts/last_line_words.py <scratch.pdf>   # 1-2 word tails are defects
"""
import html
import os
import re
import zipfile

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.shared import Inches, Pt

FONT = "Georgia"
# Default to a git-ignored subfolder: writing into the skill dir puts a filled CV
# one `git add -A` away from a public commit. `CV_OUT_DIR` overrides it.
OUT_DIR = os.environ.get("CV_OUT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_out"))
OUT = os.path.join(OUT_DIR, "Full Name_CV_Company Role.docx")  # no < > : Windows rejects them

# ------------------------------------------------------------------- DATA block
NAME = "<FULL NAME, UPPERCASE>"
CONTACT = "<City, Country> | <phone> | <email> | <linkedin URL>"
AVAIL = "<Open to relocate to City, Country | work-rights line | portfolio URL>"

# One page at Georgia 10 pt holds roughly 460-470 words including the header.
SUMMARY = "<2-3 lines: the JD's headline responsibility proved with the strongest verified numbers.>"

# (company, location, title, dates, [bullets]) — bullets ordered so the JD's headline
# responsibility comes first; routine volume last.
EXPERIENCE = [
    ("<Company>", "<Location>", "<Title>", "<Start> - Present", ["<bullet>", "<bullet>"]),
    ("<Company>", "<Location>", "<Title>", "<Start> - <End>", ["<bullet>"]),
]

# Category labels are the first ATS match: rename them to the JD's own vocabulary.
SKILLS = [
    ("<Category label>: ", "<items>"),
    ("<Category label>: ", "<items>"),
    ("Systems: ", "<items, with a certified-only flag if the facts file carries one>"),
    ("Languages: ", "<language (level, evidence), ...>"),
]

EDUCATION = [
    ("<Degree, institution, country>", "<Month Year>"),
    ("<Certificate, issuer>", "<Month Year>"),
]

BANNED = [
    "thrive", "spearhead", "leverage", "delve", "testament", "game-changer",
    "passionate", "dynamic", "immediate value", "seamless", "elevate",
    "robust", "utilize", "landscape", "\u2014", "\u2013", "\u00b1",
]
# ----------------------------------------------------------------------------


def _run(p, text, size, bold=False, italic=False):
    r = p.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    return r


def heading(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    _run(p, text, 12, bold=True)
    return p


def tabbed(doc, left, right, size=10, bold=False, italic=False, after=2):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(6.27), WD_TAB_ALIGNMENT.RIGHT)
    _run(p, left, size, bold=bold, italic=italic)
    p.add_run("\t")
    _run(p, right, size, bold=bold, italic=italic)
    return p


def plain(doc, text, size=10, italic=False, after=2):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(after)
    _run(p, text, size, italic=italic)
    return p


def bullet(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.left_indent = Pt(13)
    p.paragraph_format.first_line_indent = Pt(-13)
    _run(p, "\u2022  " + text, 10)
    return p


def label_para(doc, label, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    _run(p, label, 10, bold=True)
    _run(p, text, 10)
    return p


def build():
    doc = Document()
    s = doc.sections[0]
    s.page_width = Inches(8.27)
    s.page_height = Inches(11.69)
    s.top_margin = Inches(0.55)
    s.bottom_margin = Inches(0.5)
    s.left_margin = Inches(0.9)
    s.right_margin = Inches(0.9)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    _run(p, NAME, 14, bold=True)
    plain(doc, CONTACT, 9, after=1)
    plain(doc, AVAIL, 9, italic=True, after=4)

    heading(doc, "SUMMARY")
    plain(doc, SUMMARY, after=2)

    heading(doc, "EXPERIENCE")
    for i, (co, loc, title, dates, bullets) in enumerate(EXPERIENCE):
        tabbed(doc, co, loc, bold=True, after=0)
        tabbed(doc, title, dates, italic=True, after=2)
        for b in bullets:
            bullet(doc, b)
        if i < len(EXPERIENCE) - 1:
            doc.add_paragraph().paragraph_format.space_after = Pt(0)

    heading(doc, "SKILLS")
    for label, text in SKILLS:
        label_para(doc, label, text)

    heading(doc, "EDUCATION AND CERTIFICATIONS")
    for left, right in EDUCATION:
        tabbed(doc, left, right, after=1)

    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    doc.save(OUT)
    return OUT


def dump(path):
    """Read the saved file back; `<w:t[^>]*>` would also eat `<w:tab/>` elements."""
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf8")
    for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        runs = re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", para, re.S)
        text = "".join(runs)
        print(text if text.strip() else "")


def verify(path):
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf8")
    # Only real XML tags are stripped: replacing `<[^>]+>` would also eat the literal
    # template placeholders (`<Company>`), so the placeholder scan could never fire.
    runtext = " ".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", xml, re.S))
    runtext = html.unescape(runtext)
    flat = " ".join(runtext.split()).lower()
    banned_hits = [b for b in BANNED if b in flat]
    job_id_leak = "job-" in flat
    left = re.findall(r"\[[^\]]*\]|<[^>]{2,}>", runtext)
    words = len(runtext.split())
    print("saved", path, os.path.getsize(path), "bytes")
    print("banned hits", banned_hits)
    print("job-id leak", job_id_leak)
    print("placeholders", left)
    print("docx words", words, "(one-page budget ~460-470)")
    if banned_hits:
        print("FIX BEFORE DELIVERY — banned word in a CV: a recruiter reads it as filler")
    if job_id_leak:
        print("FIX BEFORE DELIVERY — a Job ID leaked into the CV")
    if left:
        print("FIX BEFORE DELIVERY — unfilled template placeholders")
    # A gate that prints a defect and exits 0 is not a gate.
    return bool(banned_hits or job_id_leak or left)


if __name__ == "__main__":
    import sys
    sys.exit(1 if verify(build()) else 0)
