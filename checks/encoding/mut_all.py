# For EVERY literal of EVERY clause of Model.add: negate it and test whether the exhaustive evaluation
# (validity set + minimum weight on valid triples) changes. Reports undetected (equivalent) literal mutants.
import sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "checks" in os.path.abspath(__file__) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import numpy as np
from hight_diff import Model
from pysat.formula import CNF, IDPool
def bare():
    m = Model.__new__(Model); m.pool = IDPool(); m.cnf = CNF(); m.w = []; m.wadd = []
    return m
def run(keyadd):
    m = bare()
    A = [m.v(f"A{i}") for i in range(8)]; C = [m.v(f"C{i}") for i in range(8)]
    B = None if keyadd else [m.v(f"B{i}") for i in range(8)]
    ws = m.add(A, B, C, "t"); W = set(ws)
    n = (1 << 16) if keyadd else (1 << 24)
    ii = np.arange(n, dtype=np.int64); bits = {}
    for i in range(8):
        bits[A[i]] = ((ii >> i) & 1).astype(bool)
        if keyadd: bits[C[i]] = ((ii >> (8 + i)) & 1).astype(bool)
        else:
            bits[B[i]] = ((ii >> (8 + i)) & 1).astype(bool); bits[C[i]] = ((ii >> (16 + i)) & 1).astype(bool)
    del ii
    def other(cl):
        o = np.zeros(n, dtype=bool)
        for l in cl:
            if abs(l) in W: continue
            v = bits[abs(l)]; o |= v if l > 0 else ~v
        return o
    base = [list(c) for c in m.cnf.clauses]
    wfree = [j for j, c in enumerate(base) if not any(abs(l) in W for l in c)]
    wcl = [j for j, c in enumerate(base) if any(abs(l) in W for l in c)]
    ok = np.ones(n, dtype=bool)
    for j in wfree: ok &= other(base[j])
    forced = {w: np.zeros(n, dtype=bool) for w in ws}
    for j in wcl:
        w = [l for l in base[j] if abs(l) in W][0]; assert w > 0
        forced[w] |= ~other(base[j])
    undet = []; total = 0
    for ci in wfree:
        rest = np.ones(n, dtype=bool)
        for j in wfree:
            if j != ci: rest &= other(base[j])
        for li in range(len(base[ci])):
            total += 1
            cl = list(base[ci]); cl[li] = -cl[li]
            ok2 = rest & other(cl)
            # validity changed -> detected. (if validity unchanged, weights are unchanged too)
            if (ok2 == ok).all(): undet.append((ci, li, base[ci]))
    for ci in wcl:
        w = [l for l in base[ci] if abs(l) in W][0]
        for li in range(len(base[ci])):
            total += 1
            if abs(base[ci][li]) in W: continue  # negated weight literal: evaluator returns None -> detected
            cl = list(base[ci]); cl[li] = -cl[li]
            f2 = np.zeros(n, dtype=bool)
            for j in wcl:
                if w in base[j]: f2 |= ~other(cl if j == ci else base[j])
            if (f2[ok] == forced[w][ok]).all(): undet.append((ci, li, base[ci]))
    names = {v: k for k, v in m.pool.obj2id.items()}
    print(("var+key" if keyadd else "var+var"), "clauses", len(base), "literal mutants", total, "undetected", len(undet))
    for ci, li, cl in undet:
        print("   clause", ci, [("-" if l < 0 else "") + str(names[abs(l)]) for l in cl], "negated literal index", li)
t = time.time(); run(True); run(False); print("time", round(time.time() - t))
