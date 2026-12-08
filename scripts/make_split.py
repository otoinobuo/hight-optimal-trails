#!/usr/bin/env python3
"""Split one cube further. desc = {"P1":[a,a],...,"Pn":[lo,hi|null]} (Pi = weight of rounds 1..i).
 - last dim Pn exact c  -> new dim P(n+1): exact c..c+W1-1 (capped at K) + rest P(n+1) >= c+W1  (P(n+1) >= Pn = c, weights >= 0)
 - last dim Pn = [lo,null] -> Pn exact lo..lo+W2-1 (capped at K) + rest Pn >= lo+W2
 values above K are impossible (prefix <= total <= K), so no rest piece is written when the exact range reaches K.
 make_split.py --rounds 12 --k 52 --bounds B --name N --desc JSON --outdir cnf/split12/N"""
import argparse, hashlib, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hight_diff import Model, parse_bounds
from pysat.formula import CNF
ap = argparse.ArgumentParser()
for x in ("rounds", "k"): ap.add_argument("--" + x, type=int, required=True)
for x in ("bounds", "name", "desc", "outdir"): ap.add_argument("--" + x, required=True)
ap.add_argument("--w1", type=int, default=8); ap.add_argument("--w2", type=int, default=6)
A = ap.parse_args(); K = A.k
d = json.loads(A.desc); dims = sorted(int(x[1:]) for x in d)
assert dims == list(range(1, len(dims) + 1))
m = Model(A.rounds); m.constrain(K, parse_bounds(A.bounds))
def cons(desc):
    cl = []
    for key, (lo, hi) in desc.items():
        n = int(key[1:])
        if hi is not None and lo == hi: cl += m.prefix_eq(n, lo)
        elif hi is None:
            if lo > K: cl.append([])
            elif lo >= 1: cl.append([m.lit(m.b[n], lo)])
        else: raise SystemExit("range with finite hi not supported")
    return cl
n = dims[-1]; lo, hi = d[f"P{n}"]
if hi is not None and lo == hi:
    s, start, W = n + 1, lo, A.w1
    if s >= A.rounds: raise SystemExit("cannot split further")
else:
    s, start, W = n, lo, A.w2
kids = []
base = {k: v for k, v in d.items() if k != f"P{s}"}
for v in range(start, min(start + W - 1, K) + 1): kids.append((f"{v:02d}", {**base, f"P{s}": [v, v]}))
if start + W <= K: kids.append(("r%02d" % (start + W), {**base, f"P{s}": [start + W, None]}))
os.makedirs(A.outdir, exist_ok=True)
man = open(os.path.join(A.outdir, "manifest.tsv"), "w")
for suf, kd in kids:
    nm = f"{A.name}_{suf}"; p = os.path.join(A.outdir, nm + ".cnf")
    f = CNF(from_clauses=m.cnf.clauses + cons(kd)); f.nv = max(f.nv, m.cnf.nv)
    f.to_file(p, comments=[f"c HIGHT diff R={A.rounds} k<={K} bounds={parse_bounds(A.bounds)} split {json.dumps(kd)}"])
    man.write(f"{nm}\t{json.dumps(kd)}\t{hashlib.sha256(open(p,'rb').read()).hexdigest()}\n")
print(len(kids), "children on", f"P{s}")
