"""Self-check for check_local_jargon.py: empty vocabulary, unglossed term, glossed term.

Run:  python scripts/check_local_jargon_selftest.py
Exit 0 on all cases OK. No candidate data, no network.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "check_local_jargon.py")

VOCAB = {
    "_comment": "ignored by the parser",
    "XYZ": {"regex": r"\bXYZ\b", "gloss": ["plain-English words"]},
}


def run(vocab_path, target):
    env = dict(os.environ, LOCAL_JARGON=vocab_path)
    return subprocess.run([sys.executable, GATE, target], capture_output=True,
                          text=True, env=env).returncode


def main():
    tmp = tempfile.mkdtemp(prefix="jargon_")
    empty = os.path.join(tmp, "empty.json")
    with open(empty, "w", encoding="utf8") as f:
        json.dump({"_comment": "no terms"}, f)

    vocab = os.path.join(tmp, "vocab.json")
    with open(vocab, "w", encoding="utf8") as f:
        json.dump(VOCAB, f)

    bad = os.path.join(tmp, "bad.txt")
    with open(bad, "w", encoding="utf8") as f:
        f.write("I filed the XYZ return each month.")

    good = os.path.join(tmp, "good.txt")
    with open(good, "w", encoding="utf8") as f:
        f.write("I filed the XYZ return, which is plain-English words, each month.")

    cases = [
        ("empty vocabulary exits 2 (no gate, not a pass)", run(empty, good), 2),
        ("unglossed term exits 1", run(vocab, bad), 1),
        ("glossed term exits 0", run(vocab, good), 0),
        ("repo docs are not outward text", run(vocab, os.path.join(HERE, "..", "..")), 0),
    ]
    fails = 0
    for name, got, want in cases:
        if got != want:
            fails += 1
            print(f"FAIL {name}: got {got}, want {want}")
    print(f"jargon gate self-check: {len(cases) - fails}/{len(cases)} cases OK")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
