"""Export <name>.docx to <name>.pdf and print Word's own page + word count.

Usage (from the folder that holds the docx):
    python scripts/docx_to_pdf.py <name>

Why this exists instead of a one-liner:
  * `app.Visible = False` raises AttributeError ("Property 'Word.Application.Visible'
    can not be set") on this machine — never set it.
  * A second `Dispatch` in the same shell can hand back an object whose
    `.Documents` raises AttributeError. A fresh Dispatch per document plus a
    retry loop is what makes the export land.
  * Word holds the previous document/PDF, so an existing target PDF must be
    chmod'ed and removed before re-export, else 'read-only' / COMException.

Copy the docx to a quote-free scratch name first: Word COM cannot resolve paths
containing `!` or spaces, and a workspace root may contain both.
"""
import os
import sys
import time

import win32com.client as w

name = sys.argv[1]
base = os.path.dirname(os.path.abspath(name))
stem = os.path.basename(name)
if stem.lower().endswith(".docx"):
    stem = stem[:-5]

docx = os.path.join(base, stem + ".docx")
pdf = os.path.join(base, stem + ".pdf")

if os.path.exists(pdf):
    os.chmod(pdf, 0o666)
    os.remove(pdf)

for attempt in range(3):
    app = None
    try:
        app = w.Dispatch("Word.Application")
        doc = app.Documents.Open(docx)
        print(stem, "pages", doc.ComputeStatistics(2), "words", doc.ComputeStatistics(0))
        doc.ExportAsFixedFormat(pdf, 17)
        doc.Close(0)
        app.Quit()
        print("pdf", pdf)
        break
    except Exception as exc:  # COM hiccup: retry with a clean Dispatch
        print("retry", attempt, exc)
        try:
            if app is not None:
                app.Quit()
        except Exception:
            pass
        time.sleep(2)
else:
    sys.exit(1)
