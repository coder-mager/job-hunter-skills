"""Cover letter renderer — A4, Georgia, monochrome house style.

Run with the interpreter that has python-docx (`<WORD_PYTHON>`), not the agent venv.
Edit CANDIDATE / TARGET / BODY, set OUT, run.

count()  -> prose word/char count from BODY, no save; use between trim passes.
build()  -> writes the .docx.
verify() -> count + banned-word / JOB- / placeholder scan on the saved file.
dump()   -> prints the saved text layer for a proofread.
A compliant letter is exactly one page. There is NO character cap and no hard
word cap: 250-310 prose words is the drafting range that has held one page in this
house style. Verify with the rendered page count (scripts/page_count.ps1), not with
the word count alone.

The spacing defaults (space_after=5, 0.6/0.55 in vertical margins) are tuned so a
272-word letter with three 2-line bullets and a 4-line recipient block stays on
ONE page in Word. The older 7/0.75/0.7 values spilled it to page 2 at the same
word count. Verify with scripts/page_count.ps1 rather than trusting the count.
"""
import html
import os
import re
import zipfile

from docx import Document
from docx.shared import Inches, Pt

CANDIDATE = {
    "name": "Full Name",
    # Two lines: city/phone/email, then LinkedIn + portfolio URL. One line never fits at 9 pt.
    "contact": "City, Country | +00 000-0000 | email@example.com\nlinkedin.com/in/handle | https://site.example.com",
    "availability": "Open to relocate to [Target City] | Requires employer work permit sponsorship",
}

TARGET = {
    "date": "1 January 2026",
    "recipient": "Recruitment Team\nCompany\nRequisition XXXX\nJob Title\nCity, Country",
    "salutation": "Dear Hiring Manager,",
    "sign_off": "Kind regards,",  # AU/NZ/UK/IE/NL/EU; use "Sincerely," for US/CA/DE/CH
}

# kind: "p" = prose paragraph, "b" = bullet, "" = block line (date, address, sign-off)
BODY = [
    ("", TARGET["date"]),
    ("", ""),
    ("", TARGET["recipient"]),
    ("", ""),
    ("", TARGET["salutation"]),
    ("", ""),
    ("p", "Opening: the role, the years of relevant work, and the one fact that proves the fit."),
    ("", ""),
    ("p", "What I would bring:"),
    ("b", "Claim one. What was done day to day, in the posting's own vocabulary."),
    ("b", "Claim two. The month-end or reporting ownership that matches the JD."),
    ("b", "Claim three. Contract, compliance or audit exposure."),
    ("", ""),
    ("p", "Honest gap paragraph: name the missing platform or language, the adjacent real capability, and the learning speed."),
    ("", ""),
    ("p", "Location and availability, plus the portfolio link."),
    ("", ""),
    ("p", "Closing thanks and an invitation to discuss."),
    ("", ""),
    ("", TARGET["sign_off"]),
    ("", ""),
    ("", CANDIDATE["name"]),
]

OUT_DIR = os.environ.get("LETTERS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "_out"))
OUT = os.path.join(OUT_DIR, "Full Name - Company Role.docx")  # no < > : Windows rejects them

FONT = "Georgia"
SIZE = 10.5
BANNED = [
    "thrive", "spearhead", "leverage", "delve", "testament", "game-changer",
    "passionate", "dynamic", "immediate value", "seamless", "elevate",
    "robust", "utilize", "landscape", "excited", "thrilled", "dream",
    "\u2014", "\u2013", "\u00b1",
]


def add_para(doc, text, bullet=False, size=SIZE, space_after=5):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if bullet:
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.18)
        p.add_run("\u2022  ").font.size = Pt(size)
    lines = text.split("\n")
    for i, line in enumerate(lines):
        run = p.add_run(line)
        run.font.size = Pt(size)
        run.font.name = FONT
        if i < len(lines) - 1:
            run.add_break()
    return p


def build():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(SIZE)

    head = doc.add_paragraph()
    head.paragraph_format.space_after = Pt(2)
    run = head.add_run(CANDIDATE["name"])
    run.bold = True
    run.font.size = Pt(14)
    run.font.name = FONT

    contact = doc.add_paragraph()
    contact.paragraph_format.space_after = Pt(2)
    lines = CANDIDATE["contact"].split("\n")
    for i, line in enumerate(lines):
        run = contact.add_run(line)
        run.font.size = Pt(9)
        run.font.name = FONT
        if i < len(lines) - 1:
            run.add_break()

    avail = doc.add_paragraph()
    avail.paragraph_format.space_after = Pt(12)
    run = avail.add_run(CANDIDATE["availability"])
    run.font.size = Pt(9)
    run.italic = True
    run.font.name = FONT

    for kind, text in BODY:
        add_para(doc, text, bullet=(kind == "b"))

    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    doc.save(OUT)
    return OUT


def count():
    """Prose-only word/char count straight from BODY — no save, no zip read.
    Call this between trim passes; only build() when the band is met."""
    prose = [t for k, t in BODY if k in ("p", "b")]
    words = sum(len(t.split()) for t in prose)
    chars = sum(len(t) for t in prose)
    note = "warn: likely spills a page, cut" if words > 340 else ""
    print("prose words", words, "prose chars", chars, note)
    return words, chars


def dump(path):
    """Text-layer proofread: print the letter as the .docx actually holds it.
    add_break() lines join into one string here (w:br is a real Word break)."""
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf8")
    for para in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        # <w:t(?: [^>]*)?> — a bare <w:t[^>]*> also matches the <w:tab/> stop
        runs = re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", para, re.S)
        text = "".join(runs)
        if runs and runs[0].startswith("\u2022"):
            print(text)  # runs[0] already carries the bullet glyph — prefixing doubles it
        elif text.strip():
            print(text)
        else:
            print()


def verify(path):
    prose = [t for k, t in BODY if k in ("p", "b")]
    words = sum(len(t.split()) for t in prose)
    chars = sum(len(t) for t in prose)

    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml").decode("utf8")
    # Strip only real XML tags: `<[^>]+>` would also eat literal placeholders
    # such as `<Target City>`, so the placeholder scan could never fire.
    text = html.unescape(" ".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", xml, re.S)))
    flat = " ".join(text.split())
    hits = [b for b in BANNED if b in flat.lower()]

    print("saved", path, os.path.getsize(path), "bytes")
    print("prose words", words, "prose chars", chars)
    print("banned hits", hits)
    print("job-id leak", "JOB-" in flat)
    left = re.findall(r"\[[^\]]*\]|<[^>]{2,}>", flat)
    print("placeholders", left)
    if words > 340:
        print("LONG: 340+ prose words almost always renders to 2 pages -- check page count")
    if hits or "JOB-" in flat or left:
        print("FIX BEFORE DELIVERY")
    return bool(hits or "JOB-" in flat or left)


if __name__ == "__main__":
    import sys
    count()
    bad = verify(build())
    dump(OUT)
    sys.exit(1 if bad else 0)
