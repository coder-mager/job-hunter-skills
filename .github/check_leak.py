#!/usr/bin/env python3
"""Fail if a personal identifier or a machine-specific path appears in the tree.

The patterns that define this gate live in this file, so the file excludes
itself — otherwise the scan would flag its own rules and never be usable.

Run: python .github/check_leak.py   (exit 1 on any hit)
"""
import re
import subprocess
import sys

SELF = ".github/check_leak.py"

PATTERNS = [
    r"djolly",                       # author's real name
    r"tjakrapawiradjolly",           # author's mailbox
    r"geotekindo",                  # author's employer
    r"pranata",
    r"C:\\\\Python3",                # a specific interpreter path
    r"profiles/personal",            # agent profile dir
    r"/home/[a-z]+/",                # unix home dir
    r"C:\\\\Users\\\\[A-Za-z]",      # windows home dir
]


def main():
    files = subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, check=True
    ).stdout.split()
    rx = re.compile("|".join(PATTERNS), re.I)
    hits = []
    for f in files:
        if f == SELF:
            continue
        try:
            text = open(f, encoding="utf8", errors="replace").read()
        except (IsADirectoryError, FileNotFoundError):
            continue
        for n, line in enumerate(text.split("\n"), 1):
            if rx.search(line):
                hits.append(f"{f}:{n}: {line.strip()[:100]}")
    for h in hits:
        print("LEAK:", h)
    print(f"{len(hits)} hit(s)" if hits else "leak scan clean")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
