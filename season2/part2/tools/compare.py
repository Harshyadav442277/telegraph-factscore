"""Paired comparison of packages scored by the same run: wins, fixed / broke, exact McNemar p.

    python compare.py <scores.json> <base name> <candidate name>
scores.json is a list of {file, package, wins, n, kinds, scores}, scores holding chosen, rejected, chosen, rejected ...
"""
import json
import sys
from math import comb
from pathlib import Path


def mcnemar(f, b):
    n = f + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(f, b) + 1)) / 2 ** n)


def main():
    res, base, cand = json.loads(Path(sys.argv[1]).read_text()), sys.argv[2], sys.argv[3]
    by = {}
    for r in res:
        s = r["scores"]
        by.setdefault(Path(r["file"]).stem, {})[Path(r["package"]).stem] = [s[2 * i] > s[2 * i + 1] for i in range(r["n"])]
    pooled = [0, 0, 0, 0, 0]
    for name, p in by.items():
        x, y = p[base], p[cand]
        f, b = sum(v and not u for u, v in zip(x, y)), sum(u and not v for u, v in zip(x, y))
        print(f"{name:14s} n={len(x):3d}  {base} {sum(x)}  {cand} {sum(y)}  fixed {f} broke {b}  p={mcnemar(f, b):.2g}")
        if name.startswith("fresh"):
            pooled = [a + c for a, c in zip(pooled, (len(x), sum(x), sum(y), f, b))]
    if pooled[0]:
        n, a, c, f, b = pooled
        print(f"{'fresh together':14s} n={n:3d}  {base} {a}  {cand} {c}  fixed {f} broke {b}  p={mcnemar(f, b):.2g}")


if __name__ == "__main__":
    main()
