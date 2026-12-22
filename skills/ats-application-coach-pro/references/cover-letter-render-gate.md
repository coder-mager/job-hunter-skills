# Cover letter render gate

Verification order for a finished letter. Each step catches a failure the previous one cannot.

0. **Forbidden-claim scan** — `scripts/check_forbidden_claims.py <docx>` before the gates below. Hard-fails on CPA/CA/ACCA/chartered (no professional qualification exists) and on a bare `Xero` claim (certified only, never used in production); warns on ERP/platform names in a non-negative sentence. Every gate below passes a letter that quietly claims a tool the candidate never operated — this is the only mechanical check for it.
1. **Word count** — prose words only (skip bullet labels and header block), 250–310 target, warn >340. The builder asserts its band in code; widen the band by editing that assert deliberately, never by cutting a fact that has to stay.
2. **Page count via Word COM** (`scripts/page_count.ps1` / `docx_to_pdf.py`, open with `C:/Python314/python.exe`). One page is asserted from the DOCX/PDF, never from word count. **Word's `ComputeStatistics(0)` returns the whole document** — header block, recipient, salutation, signature — so it runs 50-90 words above the prose band and must not be compared against the 250-310 target; use `ComputeStatistics(2)` for pages only, and count prose in the builder.
3. **Text layer must-haves** — `scripts/verify_cover_letter.py <pdf> "<date>" "<company>" "<salutation>"`. This is the step that catches the common self-inflicted defect: writing a per-job `build()` that loops `for kind, text in BODY: add_para(..., bullet=(kind == "b"))` drops the template's `("", DATE)` / `("", RECIPIENT)` / `("", SALUTATION)` entries, because they render as empty paragraphs. The letter is still one page, still tidy, and passes steps 1 and 2 — it just has no date and no employer address on it. Emit the header block explicitly before the body loop (`add_para(doc, TARGET["date"], space_after=8)`, then recipient, then salutation) and assert the strings survive the export.
4. **Last-line words** — `scripts/last_line_words.py <pdf>` on every paragraph; a last line of one or two words is a re-wrap, not acceptable.
5. **Vision pass** — render page 1 to PNG (`pymupdf`, dpi 110) and read it. Catches what the text layer cannot: an orphan line, a header that wraps badly, a bullet indent out of rhythm.

When the vision pass is clean but the text layer is missing a header string, the build is wrong — fix the build, not the copy.

## Template coupling

Editing `BODY` breaks the render script if a tuple is replaced by a bare string; the loop unpacks two values. Keep every entry a `(kind, text)` tuple, kinds `p` / `b`.

Per-job copies of `build()` drift from the template. Prefer importing `templates/cover_letter_render.py` and passing the target's date, recipient and salutation into it, so the template's header handling and spacing stay in one place.
