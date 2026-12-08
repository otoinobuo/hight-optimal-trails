#!/usr/bin/env python3
"""Split cube (P1=a, P2=b) further on P3 = weight(rounds 1-3) = c, c = b..CMAX, plus residual P3 >= CMAX+1.
Coverage within the parent: P3 >= P2 = b always, so {c=b..CMAX} ∪ {>=CMAX+1} partitions it.
  make_subcubes3.py --rounds 11 --k 44 --bounds B --a 3 --b 10 --cmax 18 --outdir cnf/sub11/c_03_10
"""
import argparse, hashlib, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hight_diff import Model, parse_bounds
from pysat.formula import CNF
ap = argparse.ArgumentParser()
for x in ("rounds", "k", "a", "b", "cmax"):
    ap.add_argument("--" + x, type=int, required=True)
ap.add_argument("--bounds", required=True); ap.add_argument("--outdir", required=True)
A = ap.parse_args()
B = parse_bounds(A.bounds)
m = Model(A.rounds); m.constrain(A.k, B)
os.makedirs(A.outdir, exist_ok=True)
man = open(os.path.join(A.outdir, "manifest.tsv"), "w")
base = m.prefix_eq(1, A.a) + m.prefix_eq(2, A.b)
def write(name, extra, desc):
    f = CNF(from_clauses=m.cnf.clauses + base + extra); f.nv = max(f.nv, m.cnf.nv)
    p = os.path.join(A.outdir, name + ".cnf")
    f.to_file(p, comments=[f"c HIGHT diff R={A.rounds} k<={A.k} bounds={B} subcube {desc}"])
    man.write(f"{name}\t{desc}\t{hashlib.sha256(open(p,'rb').read()).hexdigest()}\n")
for c in range(A.b, A.cmax + 1):
    write(f"c_{A.a:02d}_{A.b:02d}_{c:02d}", m.prefix_eq(3, c), json.dumps({"P1": [A.a]*2, "P2": [A.b]*2, "P3": [c, c]}))
write(f"c_{A.a:02d}_{A.b:02d}_rest", [[m.lit(m.b[3], A.cmax + 1)]], json.dumps({"P1": [A.a]*2, "P2": [A.b]*2, "P3": [A.cmax + 1, None]}))
print(A.cmax - A.b + 2, "subcubes")
