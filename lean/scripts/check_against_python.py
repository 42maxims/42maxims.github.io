#!/usr/bin/env python3
"""Differential test: the Lean model (run in IEEE doubles by `lake exe scores`) against scoring.py.

Usage (from the repo root):
    (cd lean && lake exe scores ../data/maxims.json) > /tmp/lean-scores.json
    python3 lean/scripts/check_against_python.py /tmp/lean-scores.json

It recomputes every maxim's Q, K, T, R, E and Moral Rank with scoring.py exactly as build.py does,
then checks that the Lean output has the same 64-bit floating-point values, the same full ranking
order and the same The 42. Exit status 1 on any difference. Standard library only.
"""
import json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from scoring import evidence, moral_rank  # noqa: E402

TOP_N = 42  # build.py


def bits(x):
    return str(struct.unpack("<Q", struct.pack("<d", float(x)))[0])


def python_scores(D):
    """The scoring lines of build.py, unchanged."""
    TR = D["traditions"]
    quotes_by = {}
    for q in D["quotes"]:
        quotes_by.setdefault(q["concept"], []).append(q)
    E, BD = {}, {}
    for c in D["concepts"]:
        E[c["slug"]], BD[c["slug"]] = evidence(quotes_by.get(c["slug"], []), TR)
    MR, _ = moral_rank(E, [])
    order = sorted(D["concepts"], key=lambda c: (-MR[c["slug"]], -BD[c["slug"]]["T"], -BD[c["slug"]]["K"]))
    qualifying = [c for c in order if BD[c["slug"]]["traditions"] >= 2 and not c.get("hold")]
    return BD, MR, [c["slug"] for c in order], [c["slug"] for c in qualifying[:TOP_N]]


def main():
    lean = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else sys.stdin)
    D = json.load(open(os.path.join(ROOT, "data/maxims.json")))
    BD, MR, order, top = python_scores(D)
    errors = []
    rows = {m["slug"]: m for m in lean["maxims"]}
    if set(rows) != set(BD):
        errors.append(f"maxim sets differ: {sorted(set(rows) ^ set(BD))}")
    for slug, b in BD.items():
        m = rows.get(slug)
        if not m:
            continue
        for f in ("Q", "K", "T", "E"):
            if m[f] != bits(b[f]):
                errors.append(f"{slug}: {f} differs (Python {b[f]!r})")
        if m["moral_rank"] != bits(MR[slug]):
            errors.append(f"{slug}: moral_rank differs (Python {MR[slug]!r}, Lean {m['moral_rank_value']})")
        for f in ("R", "traditions"):
            if m[f] != b[f]:
                errors.append(f"{slug}: {f} differs (Python {b[f]}, Lean {m[f]})")
    if lean["order"] != order:
        errors.append("ranking order differs")
    if lean["the42"] != top:
        errors.append("The 42 differs")
    if errors:
        print("Lean model and scoring.py DISAGREE:\n  " + "\n  ".join(errors))
        sys.exit(1)
    print(f"OK: Lean and scoring.py agree bit for bit on Q, K, T, R, E and Moral Rank for all {len(BD)} maxims, "
          f"on the full ranking order and on The 42 ({len(top)} maxims).")


if __name__ == "__main__":
    main()
