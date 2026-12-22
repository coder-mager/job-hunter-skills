# Page fit and widow detection (render → measure → sweep)

Page count is the gate; word count is not. Measure by rendering, never by estimating line height.

## Tools and interpreters

| Tool | Interpreter | What it gives |
|---|---|---|
| `scripts/page_count.ps1 -Docx <abs> -Pdf <abs>` | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File '<abs path>'` | Word's own `pages=` and `words=`, plus the PDF export |
| `scripts/docx_to_pdf.py <name>` | `C:/Python314/python.exe` | PDF export with fresh `Dispatch` + retry, no `Visible` set |
| `scripts/last_line_words.py <pdf>` | `C:/Python314/python.exe` | last-line word count per block — the widow authority |
| `scripts/check_indonesia_jargon.py <path>` | `C:/Python314/python.exe` | jargon gate (see `indonesian-jargon.md`) |

`pymupdf` is not in the Hermes venv; always `C:/Python314/python.exe` for it, and invoke scripts by
absolute path (the venv python mangles `$HOME`-relative paths into `C:\c\Users\...`).

**Probe `C:/Python314/python.exe` before splitting the pipeline across interpreters.** When it imports
`docx`, `win32com.client` and `pymupdf` in one probe, one interpreter renders, exports, page-counts and
tail-scans — no cross-interpreter handoff, no `PYTHONPATH` leakage. A ~20-line local script that does
`Dispatch` → `Open(abspath, ReadOnly=True)` → `ComputeStatistics(2)` → `SaveAs(FileFormat=17)` →
`Quit()`, then reads the PDF with `pymupdf` and prints `page_count` plus the last text block's word
count, replaces the PowerShell path entirely and gives the page and widow verdict in one call.

## Path rules

- Word COM (`Documents.Open`) cannot resolve a path containing `!` or spaces — a workspace root may
  contain both, so `cp` the docx to a quote-free scratch dir under a plain name
  (`<SCRATCH>/<company>_p1.docx`) and pass that native absolute path.
- `pymupdf` refuses the same paths. Render, measure and verify on the scratch copy, then
  `shutil.copy` the verified PDF over the deliverable and re-check size/mtime.
- `-File page_count.ps1` relative fails (`The argument ... does not exist`) — PowerShell does not
  inherit the bash cwd. Always absolute.
- Inline `powershell.exe -Command "$d = ..."` launched from git-bash loses every `$` sigil. Use
  `-File` with a `.ps1` on disk.

## A copied letter script carries the previous letter's word-band assert

A per-job letter script cloned from the last delivered job keeps its `assert 260 <= words <= 440`
verbatim, so the first run for a new letter dies with `AssertionError: prose word count out of band`
while the prose is fine. Delete that assert in the copy before touching prose, and count words from
the body strings in memory between trim passes so only the final pass renders. The gate is
`pages == 1`; the band is informational.

## Widows: the defect the render pass exists to catch

A block whose last line holds one word (`Manager.`, `it.`, `required.`) is a layout defect even when
the word count is in band. Judge body paragraphs and bullets only — `last_line_words.py` also lists
the contact line, the availability line, `Kind regards,` and the typed name, which are short by design.
Ask the vision pass explicitly about single-word last lines; a general "anything broken?" read skips them.

Fix by rewording, never by type size or margins:

1. Sweep: build 4-6 rewrites of that one block into distinct scratch names, run page count + tail scan
   on each, take the first whose last line carries 4+ words.
2. **Each variant must differ in word count by 3-4 words, not just wording.** Three paraphrases at the
   same length wrap at the same point and return the same tail.
3. Build the sweep as a second script that does `import <letter_script> as L`, mutates the one `BODY`
   entry and `L.OUT`, then calls `L.build()` — one source of truth for header, margins, banned list.
4. Set each variant's `OUT` to an explicit absolute scratch path. Deriving it by string-replacing the
   delivered filename drops a variant docx into `<LETTERS_DIR>` beside the deliverable.
5. Judge **both** the edited block and the block below it: a shorter bullet pulls the paragraph under it
   up and can open a new widow further down.
6. Re-scan the whole PDF after every trim pass, not only the block you changed.

**A product name that must not break across lines gets a non-breaking space**, not a reword: `Power\u00a0BI`, `Looker\u00a0Studio`, `Power\u00a0Query`, `Microsoft\u00a0365`. A break inside `Power | BI` reads as a typo to a recruiter who knows the tool, and rewording around it costs a whole sentence. NBSP is not in the banned-character list (that list is em/en dash and plus-minus), so it survives `verify()`; check the export after inserting it, since the wider word can push a new wrap.

A 1-word tail on a long bullet is usually cheapest fixed by ADDING the missing scope word
(`from four person-days to one` → `from four person-days per cycle to one`); cutting a 40-word
bullet by four words just re-wraps it. After extending a tail, check the new line end — added words
can strand a preposition or article (`...could audit and` / `rely on.`).

## Failure modes that look like something else

| Symptom | Cause | Fix |
|---|---|---|
| `Device or resource busy` copying onto the deliverable PDF | a viewer (Edge/PDF24/Acrobat) holds it | write `<letter>_v2.pdf` alongside, report both paths, do not kill the viewer |
| `COMException` re-running `page_count.ps1` on the same scratch name | Word still holds the previous doc and its export | fresh scratch name per pass |
| `InvokeMethodOnNull` at `$doc.ComputeStatistics(2)` | COM document came back `null` | fresh plain scratch name; if it still refuses, count `/Type /Page` in the PDF bytes and say which method produced the number |
| PDF text layer stale after a wording fix | `page_count.ps1` writes `-Pdf` only when the target does not exist | delete the target PDF before every re-run |
| `We can't save this file because it's read-only` | leftover `.pdf` attribute | `os.chmod(pdf, 0o666)` then remove, then re-run |
| `This file is in use by another application` on export | an open `pymupdf` document in the kernel | `d.close()` before re-exporting |
| `ModuleNotFoundError: No module named 'pymupdf'` | agent venv python | `<WORD_PYTHON>` |
| `Sorry, we couldn't find your file ... <path>%20<path>` | path contains `!` or spaces | quote-free scratch copy |

**Prefix scratch names with the employer** (`<company>_p1.docx`): generic names collide with leftovers
from earlier sessions and `last_line_words.py` then reads a different employer's letter and reports its
tails as clean. Assert the exported PDF's mtime is newer than the docx before trusting any tail count.

## Fit levers, in order

1. Remove blank paragraphs — the `("", "")` separator entries each cost a full 10 pt line. Skip them
   and take the gap from `space_after` (`p` 9 pt, `b` 3 pt, block lines 4 pt).
2. Tighten vertical margins (12-16 mm); tighten paragraph spacing.
3. Cut words: opening and bullets first, gap paragraph last.

**With one build() that skips the separator rows and takes gaps from `space_before`, a 398-prose-word
letter with 3 bullets, a 2-line header block and a 3-line recipient renders to ONE page** — first
build, no trim pass. So a body past the 250-310 drafting band is not a reason to trim or to widen an
assert; render it and read `pages`. Trimming a compliant letter to hit the band costs the recruiter
the extra evidence for nothing.

Hard floors: body 9.5 pt, side margins 0.8 in (20 mm). Never shrink type or margins to buy a line,
and never nudge body size between 10.0 and 10.5 to chase a wrap — it re-wraps every block on the page
and trades one tail for another.

Rasterise page 1 with `pymupdf` at ~110 dpi and `vision_analyze` it with a fixed question list (orphan
words, broken hyphenated compounds, header block, availability line wrapping, section-order damage).

**Ask the vision pass to transcribe text errors too — it reads grammar the layout checks cannot.**
Agreement and enumeration defects survive `verify()` (banned-word, placeholder, `JOB-` scans) and the
page count because they are not layout facts: a compound subject taking a singular verb
(`a role and a team ... is what I am after`), or `Level 1 and 2` where `Levels 1 and 2` belongs. Fix
those in the same pass as the layout defects, then re-render — a reworded sentence can move a wrap,
so the tail scan has to run again after a grammar fix, not before.
