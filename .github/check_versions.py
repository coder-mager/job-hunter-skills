#!/usr/bin/env python3
"""Assert the frontmatter version of every skill matches the newest release in CHANGELOG.md.

Why this exists: the repo carried two numbering systems that disagreed (changelog 2.7.0 while the
skills said 1.0.0, 2.2.0, 1.10.0, and one skill had no version at all). Prose asking people to keep
them in step is not a check — the values drift the first time someone forgets, and a mixed set tells
nobody which state they installed.

Exit 0 in sync, 1 the first mismatch (printed with both numbers).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def newest_release(changelog: Path) -> str:
    """First `## [x.y.z] - date` heading — [Unreleased] is skipped."""
    for line in changelog.read_text(encoding="utf8").splitlines():
        m = re.match(r"^## \[(\d+\.\d+\.\d+)\]", line)
        if m:
            return m.group(1)
    raise SystemExit("FAIL — no `## [x.y.z] - date` release heading in CHANGELOG.md")


def skill_version(skill: Path) -> str:
    text = skill.read_text(encoding="utf8")
    if not text.startswith("---"):
        raise SystemExit(f"FAIL — {skill} has no YAML frontmatter")
    fm = text.split("---", 2)[1]
    m = re.search(r"^version:\s*\"?([0-9]+\.[0-9]+\.[0-9]+)\"?", fm, re.M)
    if not m:
        raise SystemExit(f"FAIL — {skill} has no `version:` in its frontmatter. "
                         f"Every skill is stamped with the repo release number.")
    return m.group(1)


def main() -> int:
    want = newest_release(ROOT / "CHANGELOG.md")
    bad = []
    skills = sorted(ROOT.glob("skills/*/SKILL.md"))
    if not skills:
        raise SystemExit("FAIL — no skills/*/SKILL.md found")
    for s in skills:
        got = skill_version(s)
        name = s.parent.name
        print(f"{'OK  ' if got == want else 'FAIL'} {name:32} {got} (release {want})")
        if got != want:
            bad.append(f"{name}: frontmatter {got} != release {want}")
    if bad:
        print(f"\nversion skew — {len(bad)} skill(s) out of step:")
        for b in bad:
            print(f"  - {b}")
        return 1
    print(f"\nversions OK — {len(skills)} skills at {want}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
