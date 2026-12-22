#!/usr/bin/env python3
"""Fail if CHANGELOG.md drifts from Keep a Changelog 1.1.0.

Checks: `[Unreleased]` sits first and is empty; every release heading is
`## [x.y.z] - YYYY-MM-DD`; versions strictly descend; categories come from the
allowed six, in canonical order, never empty; every version has a link target.

Run: python .github/check_changelog.py  (exit 1 on any violation)
"""
import re
import sys

PATH = "CHANGELOG.md"
ALLOWED = ["Added", "Changed", "Deprecated", "Removed", "Fixed", "Security"]
VER = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
LINK = re.compile(r"^\[([^\]]+)\]:\s*(\S+)$", re.M)


def main():
    lines = open(PATH, encoding="utf8").read().split("\n")
    heads = [(i, l) for i, l in enumerate(lines) if l.startswith("## ")]
    link_start = next((i for i, l in enumerate(lines) if l.startswith("[Unreleased]:")), len(lines))
    problems = []

    for n, (i, heading) in enumerate(heads):
        end = heads[n + 1][0] if n + 1 < len(heads) else link_start
        body = lines[i + 1:end]
        if heading == "## [Unreleased]":
            if [x for x in body if x.strip()] != ["_Nothing yet._"]:
                problems.append("Unreleased is not empty")
            continue
        if not VER.match(heading):
            problems.append(f"bad heading: {heading}")
            continue
        cats = [b[4:] for b in body if b.startswith("### ")]
        unknown = [c for c in cats if c not in ALLOWED]
        if unknown:
            problems.append(f"{heading}: unknown category {unknown}")
        order = [ALLOWED.index(c) for c in cats if c in ALLOWED]
        if order != sorted(order) or len(set(order)) != len(order):
            problems.append(f"{heading}: categories out of order or repeated: {cats}")
        for k, b in enumerate(body):
            if b.startswith("### "):
                rest = [x for x in body[k + 1:] if x.strip()]
                if not rest or rest[0].startswith("###"):
                    problems.append(f"{heading}: empty category {b}")

    versions = []
    for _, h in heads:
        m = VER.match(h)
        if m:
            versions.append(m.group(1))
    key = lambda v: tuple(int(p) for p in v.split("."))
    if any(key(a) <= key(b) for a, b in zip(versions, versions[1:])):
        problems.append(f"versions do not strictly descend: {versions}")
    links = dict(LINK.findall(open(PATH, encoding="utf8").read()))
    for v in versions:
        if v not in links:
            problems.append(f"missing link for {v}")
    for k in links:
        if k not in versions and k != "Unreleased":
            problems.append(f"stale link target {k}")

    for p in problems:
        print("DEFECT:", p)
    print("changelog OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
