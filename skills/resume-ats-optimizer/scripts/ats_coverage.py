"""ats_coverage.py — deterministic keyword-coverage and format audit for one resume against one JD.

Coverage answers "would this JD's search terms find my resume". It is NOT a job-fit score and
NOT a pass/fail gate — the fit score (5 dimensions, col N) belongs to job-tracker-sync's
score_match.py, and the same resume ranks differently in Workday, Greenhouse, Lever and Taleo.

The keyword list is an input, never guessed: automated keyword extraction picks nouns an ATS
does not search for, and a coverage number built on a guessed list is a plausible-looking
fabrication. Supply the terms — one per line, `#` starts a comment.

Usage:
    python ats_coverage.py --resume CV.pdf --jd jd.txt --keywords kw.txt
    python ats_coverage.py --resume CV.docx --jd jd.txt --keywords kw.txt --json
    python ats_coverage.py --selftest

Exit codes: 0 report produced | 2 input missing or unreadable (wrong file, no text layer).
"""
import argparse
import json
import re
import sys
from pathlib import Path

PAGE_MIN_CHARS = 50  # below this a PDF page is an image, not a text layer
RESUME_MIN_CHARS = 200


def die(msg):
    """Exit 2 for unusable input. sys.exit("text") would exit 1, which reads like a real finding."""
    print(f"FAIL — {msg}", file=sys.stderr)
    sys.exit(2)

# Registers a hard blocker, not a percentage. Nothing averages them away.
BLOCKERS = (
    (r"\bmust\s+(?:be|hold)\b[^.\n]{0,60}\b(?:aca|acca|cima|cpa|ca|chartered|registered|licensed)\b",
     "mandatory credential"),
    (r"\b(?:citizenship|citizen\s+only|permanent\s+resident|security\s+clearance|clearance\s+required)\b",
     "eligibility/clearance"),
)


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def count_kw(hay, kw):
    """Occurrences of kw in normalised hay, tolerant of hyphen/slash spacing."""
    parts = norm(kw).split()
    if not parts:
        return 0
    pat = r"\b" + r"\s+".join(re.escape(p) for p in parts) + r"\b"
    return len(re.findall(pat, hay))


def blockers(jd_text):
    """Hard blockers found in the JD. Language fluency counts only when not English."""
    hits = []
    low = (jd_text or "").lower()
    for pat, label in BLOCKERS:
        for m in re.finditer(pat, low):
            hits.append((label, m.group(0).strip()))
    for m in re.finditer(r"\bfluen(?:t|cy)\s+in\s+([a-z]+)", low):
        if m.group(1) not in ("english",):
            hits.append(("language fluency", m.group(0).strip()))
    return hits


def audit_docx(path):
    from docx import Document
    doc = Document(str(path))
    defects = []
    if doc.tables:
        defects.append(f"{len(doc.tables)} table(s) — parsers drop table text or read it out of order")
    xml = doc.element.xml
    if "txbxContent" in xml:
        defects.append("text box content — invisible to most parsers")
    for sect in doc.sections:
        heads = [p.text.strip() for p in sect.header.paragraphs if p.text.strip()]
        if heads:
            defects.append(f"header carries text ({heads[0][:40]!r}) — move contact details into the body")
            break
    m = re.search(r'<w:cols[^>]*\bw:num="(\d+)"', xml)
    if m and int(m.group(1)) > 1:
        defects.append(f"{m.group(1)} column layout — single column only")
    text = "\n".join(p.text for p in doc.paragraphs)
    return text, defects


def audit_pdf(path):
    try:
        import pymupdf as fitz           # >= 1.24 renamed the module
    except ImportError:
        import fitz                      # older, emits a FutureWarning
    doc = fitz.open(str(path))
    pages = len(doc)
    chars = [len(pg.get_text().strip()) for pg in doc]
    text = "\n".join(pg.get_text() for pg in doc)
    defects = []
    if pages and min(chars) < PAGE_MIN_CHARS:
        defects.append(f"page with almost no text layer (min {min(chars)} chars) — scanned image, ATS reads nothing")
    return text, defects, pages


def load_resume(path):
    """Return (text, defects, meta). Raises SystemExit(2) when the file cannot be read."""
    p = Path(path)
    if not p.exists():
        die(f"{p} does not exist; pass the real resume file, not a guessed path")
    suf = p.suffix.lower()
    if suf == ".pdf":
        text, defects, pages = audit_pdf(p)
        meta = {"format": "pdf", "pages": pages, "size_kb": round(p.stat().st_size / 1024)}
    elif suf == ".docx":
        text, defects = audit_docx(p)
        meta = {"format": "docx", "size_kb": round(p.stat().st_size / 1024)}
    else:
        die(f"{suf or 'no extension'} is not a resume format an ATS parses; "
            f"use .docx or a text-based .pdf")
    if len(text.strip()) < RESUME_MIN_CHARS:
        # pdf: almost always a scan. docx: text sat in a table/text box, which the paragraph
        # reader never sees — a real defect worth reporting, not a fake score.
        why = ("no readable text layer — a scanned image scores as an empty resume" if suf == ".pdf"
               else "too little body text was extracted (text in tables or boxes, or the file is "
                    "nearly empty); a coverage score on it would be invented")
        die(f"only {len(text.strip())} characters came out of {p.name}: {why}")
    return text, defects, meta


def load_keywords(path):
    p = Path(path)
    if not p.exists():
        die(f"keyword file {p} does not exist")
    words = [ln.strip() for ln in p.read_text(encoding="utf8").splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    if not words:
        die("keyword list is empty; an empty vocabulary would score every resume 0% and every "
            "resume 100%, so it is refused rather than reported")
    return words


def coverage(resume_text, keywords):
    hay = norm(resume_text)
    rows = []
    for kw in keywords:
        rows.append({"keyword": kw, "hits": count_kw(hay, kw)})
    matched = [r for r in rows if r["hits"]]
    pct = round(len(matched) / len(rows) * 100, 1)
    return {
        "pct": pct,
        "matched": matched,
        "missing": [r["keyword"] for r in rows if not r["hits"]],
        "thin": [r["keyword"] for r in matched if r["hits"] == 1],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--resume", help=".docx or text-layer .pdf")
    ap.add_argument("--jd", help="job description text file (for blockers)")
    ap.add_argument("--keywords", help="required keywords, one per line")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    missing = [f for f in ("resume", "jd", "keywords") if not getattr(a, f)]
    if missing:
        die(f"missing --{', --'.join(missing)}. A coverage score needs the resume, the JD and an "
            f"explicit keyword list; none are guessed here.")

    text, defects, meta = load_resume(a.resume)
    if not Path(a.jd).exists():
        die(f"JD file {a.jd} does not exist")
    jd = Path(a.jd).read_text(encoding="utf8")
    cov = coverage(text, load_keywords(a.keywords))
    hard = blockers(jd)
    report = {"resume": str(a.resume), "meta": meta, "coverage": cov,
              "blockers": [{"kind": k, "phrase": p} for k, p in hard],
              "format_defects": defects}

    if a.json:
        print(json.dumps(report, indent=1, ensure_ascii=False))
        return 0

    print(f"resume   {Path(a.resume).name} ({meta['format']}, {meta.get('pages', '-')} pages)")
    print(f"coverage {cov['pct']:.1f}%  ({len(cov['matched'])}/{len(cov['matched']) + len(cov['missing'])} keywords)")
    if cov["missing"]:
        print("missing  " + ", ".join(cov["missing"]))
    if cov["thin"]:
        print("thin     " + ", ".join(cov["thin"]) + "  (1 mention — visible to search, weak to a reader)")
    if hard:
        print("BLOCKERS (not percentages):")
        for k, p in hard:
            print(f"  - {k}: {p}")
    if defects:
        print("format defects:")
        for d in defects:
            print(f"  - {d}")
    print("\nnot a pass/fail gate — coverage is relative to this one JD, and the fit score is "
          "job-tracker-sync's job.")
    return 0


def selftest():
    cases = [
        ("norm", norm("Project-Accountant / Cost  Control"), "project accountant cost control"),
        ("hyphen tolerance", count_kw(norm("Power-BI dashboards"), "power bi"), 1),
        ("word boundary", count_kw(norm("accounting practices"), "account"), 0),
        ("coverage math", coverage("excel and sap and sql",
                                   ["excel", "sap", "python", "sql"])["pct"], 75.0),
        ("missing list", coverage("excel", ["excel", "sql"])["missing"], ["sql"]),
        ("thin flag", coverage("excel", ["excel"])["thin"], ["excel"]),
        ("blocker credential", [k for k, _ in blockers("Candidates must be ACA qualified")],
         ["mandatory credential"]),
        ("blocker clearance", [k for k, _ in blockers("A security clearance required for this role")],
         ["eligibility/clearance"]),
        ("english fluency is not a blocker",
         [k for k, _ in blockers("Fluent in English required")], []),
        ("other-language fluency is a blocker",
         [k for k, _ in blockers("Fluent in French required")], ["language fluency"]),
    ]
    bad = 0
    for name, got, want in cases:
        ok = got == want
        print(f"{'OK  ' if ok else 'FAIL'} {name}")
        bad += 0 if ok else 1
    assert bad == 0, f"{bad} selftest cases failed"
    print(f"ats_coverage self-check OK — {len(cases)} cases, {bad} failures")
    return 0


if __name__ == "__main__":
    sys.exit(main())