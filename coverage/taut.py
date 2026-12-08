# Cube-and-conquer tautology check at CNF level: base AND (for every leaf: NOT(all its cube units)) must be UNSAT.
# Leaves = nodes of the tree that carry the UNSAT result (top cubes not split + children), units derived from descriptors
# by the same independent code as regen.py (whose SHA comparison showed these units are exactly the extra clauses in each CNF).
import sys, os, json, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "checks" in os.path.abspath(__file__) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from hight_diff import Model
from pysat.formula import CNF
M = os.path.join(ROOT, "cnf")
RES = os.path.join(ROOT, "results.tsv")
def man(p): return [(a, json.loads(b), c) for a, b, c in (l.rstrip("\n").split("\t")[:3] for l in open(p))]
def units(m, desc, k):
    out = []
    for key, (lo, hi) in desc.items():
        i = 28 * int(key[1:]); c = lambda j: m.pool.obj2id[f"c{i}_{j}"]
        if hi is None: out.append(c(lo))
        else:
            if lo >= 1: out.append(c(lo))
            out.append(-c(lo + 1))
    return out
def leaves11():
    L = []
    for n, d, s in man(M + "/cubes11_k44/manifest.tsv"):
        sd = f"{M}/sub11/{n}/manifest.tsv"
        L += man(sd) if os.path.exists(sd) else [(n, d, s)]
    return L
def leaves12():
    import tree12
    return [(n, d, s) for n, d, s, p, st, kd in tree12.walk(tree12.rows()) if st == "DONE"]
for tag, R, k, B, L in (("r11", 11, 44, [0,0,0,3,8,11,15,19,26,30,38], leaves11()), ("r12", 12, 52, [0,0,0,3,8,11,15,19,26,30,38,45], leaves12())):
    m = Model(R); m.constrain(k, B)
    neg = [[-u for u in units(m, d, k)] for n, d, s in L]
    f = CNF(from_clauses=m.cnf.clauses + neg); f.nv = max(f.nv, m.cnf.nv); f.to_file(f"taut_{tag}.cnf")
    # counter-only variant: drop cipher clauses? keep it simple: also write a variant without the Matsui windows is not needed
    print(tag, "leaves", len(L), "clauses", len(f.clauses), "max neg clause len", max(map(len, neg)))
