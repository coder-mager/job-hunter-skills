# Per-job cover letter generator (docx + pdf, provenance-checked)

Every tailored letter is a small Python script under `<SCRIPT_DIR>/<company>_letter_<yyyymmdd>.py`,
not a hand-written Word file. The script writes a spec JSON, builds the docx, exports the PDF, and
asserts its own honesty constraints. Clone the most recent `*_letter_*.py` and edit it.

## Why a script

- Claims resolve from `cv_content.json` by unique substring, so no invented metrics survive.
- Word-count band and provenance gate fail loudly before a file is produced.
- The `.spec.json` next to the docx is the reusable artefact; rerunning regenerates identically.

## Mechanics

```python
AUTOM = Path(os.environ["JOBHUNT_DIR"])          # cv_content.json + experience_years.json
OUT   = Path(os.environ["LETTERS_DIR"])          # delivered .docx/.pdf land here
NAME  = "<NAME> - <Company> <Role>"              # docx + pdf basenames
SPEC  = OUT / f"<Company>_<Role>_<yyyymmdd>.spec.json"

sys.path.insert(0, str(AUTOM))
sys.path.insert(0, str(Path(os.environ["SKILLS_DIR"]) / "productivity/docx/scripts"))
from jobhunt.provenance import check as provenance_check

BANK = json.loads((AUTOM / "cv_content.json").read_text(encoding="utf8"))
EY   = json.loads((AUTOM / "experience_years.json").read_text(encoding="utf8"))
_IDX = [b["text"] for job in BANK["experience"] for b in job["bullets"]]

def b(sub):
    hits = [t for t in _IDX if sub.lower() in t.lower()]
    if len(hits) != 1:
        raise SystemExit(f"bullet lookup '{sub}' -> {len(hits)} hits")
    return hits[0]
```

Then:

```python
SPEC.write_text(json.dumps(SPEC_DICT, ensure_ascii=False, indent=1), encoding="utf8")
from docx_create import main as create_main
argv = sys.argv[:]; sys.argv = ["docx_create", str(SPEC), str(DOCX)]
try: create_main()
finally: sys.argv = argv

import win32com.client as w
app = w.Dispatch("Word.Application"); app.Visible = False
doc = app.Documents.Open(str(DOCX))
try: doc.SaveAs(str(PDF), FileFormat=17)
finally: doc.Close(False); app.Quit()
```

Run with the interpreter that has python-docx and win32com (`<WORD_PYTHON>`), not the agent
venv — a single script that renders and also calls Gmail fails with `ModuleNotFoundError` on one
side. The `sys.argv` swap is required because `docx_create` reads argv, not arguments.

## Spec shape

```python
SPEC_DICT = {
  "page": {"width_mm": 210, "height_mm": 297,
           "margins_mm": {"top": 14, "bottom": 12, "left": 20, "right": 20}},
  "styles": [{"name": "LName", "base": "Normal", "font": "Calibri", "size_pt": 14, "bold": True},
             {"name": "LContact", "base": "Normal", "font": "Calibri", "size_pt": 9},
             {"name": "LBody", "base": "Normal", "font": "Calibri", "size_pt": 10.5}],
  "blocks": BLOCKS,
}
```

Block order that fits one page: name → contact line → availability line → date → letterhead
(recipient + "Re: <Role> — <Location>") → "Dear Hiring Team," → P1 → "What the role asks for, and
what I do today:" → `{"type": "bullet_list", "items": BULLETS}` → gap paragraph → eligibility
paragraph → motive paragraph → "Sincerely," → name.

## Gates before the file is written

```python
words = sum(len(t.split()) for t in PROSE + BULLETS)
assert 250 <= words <= 420, f"prose word count out of band: {words}"
# Claim-bearing text ONLY: the motive paragraph quotes the ad's own figures, and the
# gap paragraph names credentials to deny them. Scanning those flags the letter
# against itself ('CPA' unsupported on a sentence that says there is no CPA).
prov = provenance_check("\n\n".join([P1, P2] + [f"- {x}" for x in BULLETS]), facts())
if not prov["ok"]: raise SystemExit(1)
```

`facts()` returns the JSON dumps of `cv_content.json` + `experience_years.json` plus the numericfacts the letter cites (years, headcount, before/after counts). If provenance fails on a figure,
the fix is to add the figure to `facts()` only when it is real in the bank — never to soften the check.

Scope provenance to the candidate's own claims. A paragraph that quotes the employer ("$100 million
revenue") or states a gap ("not CA or CPA") is describing the ad or the absence of a credential, so
it must sit outside the scanned text; wide-scope scanning leaves no honest way to disclose a gap.

Calibrate the band before the first run. Drafting five paragraphs of prose at long-form length
lands at 440–540 words and blows the ceiling on the first run; expect two or three trimming
passes. Target ~330–370. Trim the motive and gap paragraphs, not the concrete bullets — and cut
a bullet rather than a gap disclosure when still over.

## Verify the render, do not trust the exit code

```python
import pymupdf
d = pymupdf.open(PDF); print("pages", d.page_count)
for i, p in enumerate(d):
    print(i, len(p.get_text()), [(round(x[1]), round(x[3]), x[4][:90]) for x in p.get_text("blocks")])
    p.get_pixmap(dpi=110).save(f"letter_p{i}.png")
```

Import `pymupdf` rather than `fitz`, and print `page_count` plus per-page text length first — a
silent empty string means you read a page that does not exist or a half-written file, not a
layout problem. Re-run the generator rather than re-exporting by hand.

Confirm page count is 1 and the last block ends well above the bottom margin. A letter that spills
to page 2 is a defect even when every assertion passed.

Then check for **orphan last lines** — a paragraph whose final rendered line holds one word. It reads
as a typo and is invisible to word count and page count. Print the last line of every paragraph block
with its word count and flag any block with fewer than 2 words on its last line:

```python
for i, p in enumerate(d):
    for b in p.get_text("blocks"):
        last = b[4].strip().splitlines()[-1]
        if len(last.split()) < 2: print("ORPHAN", i, round(b[1]), last)
```

Fix an orphan by **re-wording, not shortening**: move a word into the previous clause or swap a
long word for a shorter one (`preparing files for quarterly and annual audits` → `prepared the audit
files each quarter and year end` keeps the count flat). Trimming is the wrong reflex here — it
shifts the break again and can cascade into a new orphan two paragraphs down.

Page fit is geometry, not word count: ~420 words at `LBody` 10.5 pt with 14/12/20/20 mm margins
overflows to a second page. Before cutting prose, drop `LBody` to 10 pt and margins to
12/10/18/18 mm, then re-check page count. Same words, one page.

## Ads that disqualify the candidate

Some postings require citizenship/PR and state sponsorship is not available. Write the letter
anyway — do not silently omit the eligibility paragraph, and never imply the requirement is met.
State the mismatch plainly in the eligibility paragraph (nationality, that sponsorship is needed,
passport current, ready to relocate) and close by asking to be considered for future vacancies
where sponsorship is open. Naming the disqualifier in the letter is the honest move; the real
value is the recruiter relationship and the next req.

Tell the user the odds in the delivery message, in one sentence, before they spend time on it.
Do not dress a hard requirement as a soft one.

## Deliverables

Keep the generator script, the `.spec.json`, the `.docx`, and the `.pdf` together. Report the
three paths plus the prose word count back to the user; the letter text itself goes in the chat
only when asked for.

When the ask is "cover letter and my motive", the motive is two deliverables: one motive paragraph
inside the letter (grounded in the ad's own specifics — growth target, team already using AI and
automation, the role being newly created under an experienced lead) and a 3-item breakdown in the
chat, each item naming what in the ad triggered it. Never answer the motive half with a prose
restatement of the letter.
