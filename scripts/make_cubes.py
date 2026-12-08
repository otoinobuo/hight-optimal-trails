#!/usr/bin/env python3
"""Cubes for R-round ≤k: fix P1 = weight(round 1) = a and P2 = weight(rounds 1-2) = b exactly,
for 0 ≤ a ≤ b ≤ BMAX, plus one residual cube P2 ≥ BMAX+1. Coverage: every assignment has
some (P1,P2) with 0≤P1≤P2; either P2 ≥ BMAX+1 (residual) or it equals exactly one (a,b).
Writes cubes/<name>.cnf and cubes/manifest.tsv (name, constraint, sha256).
  make_cubes.py --rounds 11 --k 44 --bounds B --bmax 14 --outdir cubes11 [--split3]
--split3 additionally fixes P3 exactly (c = b..CMAX) + residual P3 ≥ CMAX+1 per (a,b).
"""
import argparse, hashlib, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hight_diff import Model, parse_bounds
from pysat.formula import CNF

ap = argparse.ArgumentParser()
ap.add_argument("--rounds", type=int, required=True)
ap.add_argument("--k", type=int, required=True)
ap.add_argument("--bounds", required=True)
ap.add_argument("--bmax", type=int, required=True)
ap.add_argument("--outdir", required=True)
a = ap.parse_args()
B = parse_bounds(a.bounds)
m = Model(a.rounds); m.constrain(a.k, B)
os.makedirs(a.outdir, exist_ok=True)
man = open(os.path.join(a.outdir, "manifest.tsv"), "w")
def ge(rounds, t):
    return [[m.lit(m.b[rounds], t)]]
def write(name, extra, desc):
    f = CNF(from_clauses=m.cnf.clauses + extra); f.nv = max(f.nv, m.cnf.nv)
    p = os.path.join(a.outdir, name + ".cnf")
    f.to_file(p, comments=[f"c HIGHT diff R={a.rounds} k<={a.k} bounds={B} cube {desc}"])
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    man.write(f"{name}\t{desc}\t{h}\n")
n = 0
for x in range(0, a.bmax + 1):
    for y in range(x, a.bmax + 1):
        write(f"c_{x:02d}_{y:02d}", m.prefix_eq(1, x) + m.prefix_eq(2, y), json.dumps({"P1": [x, x], "P2": [y, y]}))
        n += 1
write("c_rest", ge(2, a.bmax + 1), json.dumps({"P2": [a.bmax + 1, None]}))
man.close()
print(f"{n + 1} cubes in {a.outdir}")
