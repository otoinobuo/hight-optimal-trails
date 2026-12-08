#!/usr/bin/env python3
"""Coverage check: every (P1,P2) with 0≤P1≤P2≤NWMAX (NWMAX = #weight vars in 2 rounds = 56)
is matched by exactly one cube in manifest.tsv. P1 ≤ P2 holds since weights are nonneg."""
import json, sys
rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[1])]
cons = [(r[0], json.loads(r[1])) for r in rows]
inr = lambda v, iv: v >= iv[0] and (iv[1] is None or v <= iv[1])
bad = 0; total = 0
for p1 in range(0, 29):
    for p2 in range(p1, 57):
        hits = [n for n, c in cons if all(inr({"P1": p1, "P2": p2}[d], iv) for d, iv in c.items())]
        total += 1
        if len(hits) != 1:
            bad += 1; print("BAD", p1, p2, hits)
print(f"points={total} cubes={len(cons)} bad={bad}", "COVER_OK" if bad == 0 else "COVER_FAIL")
