#!/usr/bin/env python3
"""Fail if a personal identifier or a machine-specific path appears in the tree.

The patterns that define this gate live in this file, so the file excludes
itself — otherwise the scan would flag its own rules and never be usable.

Machine paths are matched drive-agnostically: a pattern written as `C:\\\\Python3`
became the regex `C:\\Python3`, which matches neither `C:/Python314/python.exe`
nor `C:\\Python314\\python.exe`. Half the gate was dead, and only a scan of a real
tree would have shown it.

Extend the list through `LEAK_PATTERNS` (newline-separated) so a fork can gate
its own identifiers without editing this file — the author's own names are here
only because this repo is theirs.

Run: python .github/check_leak.py   (exit 1 on any hit)
"""
import os
import re
import subprocess
import sys

SELF = ".github/check_leak.py"

# Drive-agnostic: `[A-Za-z]:[\\/]` covers C:\, C:/, D:/ and a lowercase drive.
WIN_HOME = r"[A-Za-z]:[\\/]+Users[\\/]+[A-Za-z0-9_.-]+"
WIN_PYTHON = r"[A-Za-z]:[\\/]+Python[0-9]*[\\/]*"

PATTERNS = [
    r"djolly",                       # author's real name
    r"tjakrapawiradjolly",           # author's mailbox
    r"geotekindo",                   # author's employer
    r"pranata",
    WIN_PYTHON,                      # a specific interpreter path
    r"profiles[\\/]personal",        # agent profile dir
    r"/home/[a-z]+/",                # unix home dir
    WIN_HOME,                        # windows home dir
]


def extra_patterns():
    """Fork-owned patterns from `LEAK_PATTERNS`, one regex per line, `#` comments."""
    raw = os.environ.get("LEAK_PATTERNS", "")
    if not raw:
        return []
    path = raw if os.path.isfile(raw) else None
    if path:
        with open(path, encoding="utf8") as f:
            raw = f.read()
    return [l.strip() for l in raw.splitlines() if l.strip() and not l.strip().startswith("#")]


def selftest():
    """Prove the regexes still fire on the shapes they exist for.

    The gate went dead once because the escapes were doubled; a scan of a tree with no
    leaks would have said `clean` either way. This makes the regexes fail loudly.
    """
    rx = re.compile("|".join(PATTERNS), re.I)
    cases = [
        (r"C:/Python314/python.exe", True),
        (r"C:\Python314\python.exe", True),
        (r"C:/Python27/python.exe", True),
        (r"C:\Users\user\x", True),
        (r"D:\Users\jane\Documents", True),
        (r"C:/Users/user/x", True),
        ("profiles/personal", True),
        (r"profiles\personal", True),
        ("/home/bob/x", True),
        ("month-end close and variance analysis", False),
    ]
    bad = [s for s, want in cases if bool(rx.search(s)) != want]
    for s in bad:
        print("FAIL pattern(s) missed:", repr(s))
    print(f"leak regex self-check — {len(cases)} cases, {len(bad)} failures")
    return 1 if bad else 0


def main():
    files = subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, check=True
    ).stdout.split()
    rx = re.compile("|".join(PATTERNS + extra_patterns()), re.I)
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
    sys.exit(selftest() if "--selftest" in sys.argv else main())
