#!/usr/bin/env python3
"""Scan outward-facing application text for home-jurisdiction jargon.

Run:  <WORD_PYTHON> scripts/check_local_jargon.py <path> [<path> ...]
      (a directory recurses over .docx/.pdf/.txt/.md/.json/.py, skipping .eml)

Why this exists: an overseas hiring manager does not know the candidate's home
statutory acronyms, and an unexplained one reads as a gap the reader never
notices, not as a qualification. Every outward text must either spell the term
out in the same sentence or drop it.

The vocabulary lives in `references/local-jargon.json`, not in this file, so the
same gate works for any home jurisdiction:

    {"<TERM>": {"regex": "<regex>",
                "gloss": ["<plain-English phrase that must appear in the sentence>", ...]}}

Exit 1 on any unexplained hit so it can gate a batch.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get(
    "LOCAL_JARGON",
    os.path.join(HERE, "..", "references", "local-jargon.json"),
)
SKIP_DIRS = {".git", "__pycache__", "node_modules", "cache", "BACKUPS"}
# Repo documents, not outward application text: a vocabulary that matches its own docs would
# flag every term it exists to gate.
SKIP_FILES = {"CHANGELOG.md", "README.md", "LICENSE"}
TEXT_EXT = {".txt", ".md", ".json", ".py"}
DOC_EXT = {".docx", ".pdf"}


def load_rules(path):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return {k: (v["regex"], v["gloss"]) for k, v in raw.items()
            if not k.startswith("_")}


def extract(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(path).paragraphs)
    if ext == ".pdf":
        import pymupdf
        return "\n".join(p.get_text() for p in pymupdf.open(path))
    if ext in TEXT_EXT:
        return open(path, encoding="utf-8", errors="ignore").read()
    return ""


def scan_text(text, label, rules):
    flat = " ".join(text.split())
    bad = []
    for term, (rx, gloss) in rules.items():
        for m in re.finditer(rx, flat):
            start = flat.rfind(". ", 0, m.start()) + 2
            end = flat.find(". ", m.end())
            sentence = flat[start:end if end > 0 else m.end() + 200]
            if not any(g.lower() in sentence.lower() for g in gloss):
                bad.append((label, term, sentence.strip()[:220]))
    return bad


def walk(targets):
    for target in targets:
        if os.path.isfile(target):
            if os.path.basename(target) in SKIP_FILES:
                continue
            yield target
            continue
        for root, dirs, files in os.walk(target):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in files:
                if f in SKIP_FILES:
                    continue
                if os.path.splitext(f)[1].lower() in TEXT_EXT | DOC_EXT:
                    yield os.path.join(root, f)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if not os.path.isfile(CONFIG):
        print(f"no vocabulary at {CONFIG} — set LOCAL_JARGON or create the file")
        return 2
    rules = load_rules(CONFIG)
    if not rules:
        print(f"vocabulary at {CONFIG} is empty — no term to gate, so this run proves nothing.")
        print("Add your home jurisdiction's terms (see the _example_shape key) or delete the gate.")
        return 2
    found = []
    scanned = 0
    for path in walk(argv[1:]):
        try:
            text = extract(path)
        except Exception as exc:  # unreadable file is not a verdict
            print("SKIP", path, exc)
            continue
        if not text.strip():
            continue
        scanned += 1
        found += scan_text(text, os.path.basename(path), rules)
    print(f"scanned {scanned} files")
    for label, term, sentence in found:
        print(f"UNEXPLAINED {term} in {label}: {sentence}")
    if found:
        print(f"FAIL — {len(found)} home-jurisdiction term(s) with no plain-English gloss")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
