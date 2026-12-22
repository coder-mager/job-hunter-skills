# Font consistency and tone in `docx_create`-spec letters

Two defects the user reports back on spec-rendered letters, both avoidable before export.

## 1. Two fonts, because `List Bullet` does not inherit the body style

`docx_create` (from the separate `productivity/docx` skill, not this repo) renders
`{"type": "bullet_list", ...}` with Word's built-in `List Bullet` style (see its `add_block`), which inherits **Cambria 11 pt** from the template's Normal. Declaring an `LBody` style at Calibri 10.2 does not reach the list, so bullets render a full point larger and in a different typeface than the paragraphs. The user reads it as "kok ukuran font beda, gimana sih, yang rapih dong".

Fix after `docx_create` returns, before the PDF export:

```python
from docx import Document
from docx.shared import Pt, Mm
doc_obj = Document(str(DOCX))
for sty_name in ("List Bullet", "List Number"):
    try:
        sty = doc_obj.styles[sty_name]
    except KeyError:
        continue
    sty.font.name = "Calibri"
    sty.font.size = Pt(10.2)      # same value as LBody
    sty.paragraph_format.left_indent = Mm(5)
    sty.paragraph_format.space_after = Pt(0)
doc_obj.save(str(DOCX))
```

Verify from the rendered PDF, not by eye:

```python
import pymupdf
d = pymupdf.open(pdf)
seen = set()
for pg in d:
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                seen.add((round(s["size"], 2), s["font"]))
print(seen)
```

Pass condition: header sizes (`14.04 Calibri-Bold`, `9.0 Calibri`) plus **one** body size for every paragraph and bullet. A second body size or a `Cambria` span is the defect. `SymbolMT` / `ArialMT` at the body size are the bullet glyph runs and are fine.

## 2. Blank spacer blocks are the page-2 culprit, not font size

`{"type": "paragraph", "style": "LBody", "text": " "}` is a full line of air. One spacer plus a 408-word body rendered `pages=2`; deleting the spacer rendered `pages=1` with the same prose. 10.5 → 10.2 pt bought nothing. Delete spacers and take the gap from the style's paragraph spacing before touching font size or cutting a bullet.

Keep `" "` only where the spec genuinely needs vertical air (between the contact block and the date), and give that block no `space_before`/`space_after` so the two levers never fight.

## 3. Tone: no self-elevating comparison

The user rejects sentences that rank the candidate against other applicants as boasting, even when each is true. Cut on sight:

- `The second half is where I differ: I build the reporting layer myself rather than wait for a system.`
- `so the ramp is about your systems and your sector, not your finance`
- `that is what makes me different`, `unlike most controllers`, `I bring`, `most finance staff`

Replace with the plain fact and let the reader draw the comparison:

> I also build the reporting tools I work with: I consolidated 14 payroll Excel files into one Google Sheets and Apps Script system, built an expense approval web app, and maintain Power BI and Looker Studio dashboards that Project Managers use to read site cash position.

Also cut ease-of-onboarding assertions (`the ramp would be weeks`) and abstractions a reader cannot picture — `risk flagged before it reaches the project` becomes `risk and opportunity raised early`, mirroring the JD's own vocabulary.

Sweep the finished prose for `where I differ`, `unlike`, `I bring`, `most `, `the ramp is`, `not your`, `makes me`.

## 4. Word band is informational; the page is the gate

A `260 <= words <= 400` assert blocked two already-fine drafts and had to be widened mid-task. Print the prose count for information, assert `pages == 1` on the rendered PDF plus the last-line widow check, and trim only when the page spills.

## 6. Report the path the build printed, not the filename you meant

A generator holds `NAME` / `OUT` as constants, and a stale copy under an earlier name keeps sitting
in `<LETTERS_DIR>` looking like the deliverable. The user then reports "mana cover letter
nya kok ga ada" while the file exists under a name nobody told them. After every rebuild:

- Read the script's own last two lines (`docx <abs path> <bytes>` / `pdf <abs path> <bytes>`) and
  quote that exact stem to the user.
- `ls -la --time-style=full-iso` the folder before replying; confirm the mtime is the build you just
  ran and that no older sibling shares the posting.
- A stem carrying a doubled space (`<NAME> - General  Accountant.docx`) is the fingerprint of
  a filename produced by string-patching instead of being set once in the constant. Fix the constant,
  re-run, and delete or rename the malformed duplicate — one posting keeps one letter.
- When two files exist for one employer, say which supersedes which in the reply rather than leaving
  the user to guess.

## 5. Rebuild crashes when a viewer holds the PDF

`PDF.unlink()` before `SaveAs` raises `PermissionError: [WinError 32]` while a preview pane or reader has the file open; writing straight over the open file raises `pywintypes.com_error ... Command failed` first. Never kill the viewer.

```python
tmp_pdf = PDF.with_suffix(".tmp.pdf")
if tmp_pdf.exists():
    tmp_pdf.unlink()
doc = app.Documents.Open(str(DOCX))
try:
    doc.SaveAs(str(tmp_pdf), FileFormat=17)
finally:
    doc.Close(False)
    app.Quit()
try:
    tmp_pdf.replace(PDF)
except PermissionError:
    alt = PDF.with_name(PDF.stem + " (new).pdf")
    tmp_pdf.replace(alt)
    print("PDF locked by viewer -> wrote", alt)
```

A leftover orphan `WINWORD.EXE` from an earlier crashed run holds the target too: `taskkill /F /IM WINWORD.EXE` (single slash in git-bash; `//F` errors with `Invalid argument/option`), then re-run. Inside a function that reassigns the output path, declare `global PDF` or the reassignment dies with `UnboundLocalError`.