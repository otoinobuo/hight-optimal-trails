#!/usr/bin/env python3
"""Check 1: the model's own addition clauses (Model.add) versus Lipmaa-Moriai and versus brute force.

(a) brute force: counts[a,b,c] = #{(x,y) in (Z/256)^2 : ((x^a)+(y^b)) ^ (x+y) = c} for ALL 2^24 (a,b,c).
(b) LM (own implementation from the paper) vs brute force on all 2^24 triples: possible iff count>0, count == 2^(16-w).
(c) trailcheck.lm vs brute force on all 2^24 triples (the checker used for published trails).
(d) The actual clauses produced by Model.add(A,B,C) (var+var) are evaluated, vectorised, on ALL 2^24 difference triples:
    sat(a,b,c) = all weight-free clauses satisfied; minweight = number of weight vars forced true
    (valid because every weight var occurs only positively in clauses with no other weight var: asserted structurally,
    so the remaining weight vars can be set to 0 independently).  Compared with LM and with brute force.
(e) same for the var+key addition (B=None), all 2^16 (a,c), versus brute force with b=0 (y plays the key).
(f) structural locality report: which bit positions each clause touches.
(g) real solver (pysat cadical195) on the same clauses: 200,000 random var+var triples (+ all 65,536 var+key pairs):
    SAT iff possible, #forced weight vars == LM weight, and the assignment with all other weight vars 0 is SAT.
"""
import sys, time, random, collections
from common import *
import numpy as np
import hight_diff
from hight_diff import Model, NW
import trailcheck

t0 = banner("check1_addition")
fails = collections.Counter()
rep = lambda *a: print(*a, flush=True)

# ---------------------------------------------------------------- (a) brute force
t = time.time()
X, Y = np.meshgrid(np.arange(256, dtype=np.int16), np.arange(256, dtype=np.int16), indexing="ij")
S = (X + Y) & 255
counts = np.zeros((256, 256, 256), dtype=np.uint32)
for a in range(256):
    for b in range(256):
        c = (((X ^ a) + (Y ^ b)) & 255) ^ S
        counts[a, b] = np.bincount(c.ravel(), minlength=256)
assert int(counts.sum()) == 1 << 32  # 2^16 pairs for each of 2^16 (a,b)
rep(f"(a) brute-force table over all 2^16 (a,b) x 2^16 (x,y) done in {time.time()-t:.0f}s")

# ---------------------------------------------------------------- (b) LM vs brute force
idx = np.arange(1 << 24, dtype=np.int64)
A_ = idx & 255; B_ = (idx >> 8) & 255; C_ = (idx >> 16) & 255
valid, w = lm_vec(A_, B_, C_)
cnt = counts[A_, B_, C_].astype(np.int64)
bad_pos = int(np.sum(valid != (cnt > 0)))
expect = np.where(valid, 1 << (16 - w), 0)
bad_w = int(np.sum(expect != cnt))
rep(f"(b) LM vs brute force, all 2^24 triples: possible={int(valid.sum())} impossible={int((~valid).sum())}; "
    f"possibility mismatches={bad_pos}; (count != 2^(16-w)) mismatches={bad_w}")
fails["b"] = bad_pos + bad_w

# ---------------------------------------------------------------- (c) trailcheck.lm on all triples
t = time.time()
mism = 0
lmf = trailcheck.lm
vl = valid.tolist(); wl = w.tolist()
for i in range(1 << 24):
    r = lmf(i & 255, (i >> 8) & 255, i >> 16)
    if (r is None) == vl[i] or (r is not None and r != wl[i]):
        mism += 1
rep(f"(c) trailcheck.lm vs LM/brute on all 2^24 triples: mismatches={mism} ({time.time()-t:.0f}s)")
fails["c"] = mism
del vl, wl

# ---------------------------------------------------------------- clause extraction from the real code
def build_add(keyadd):
    m = bare_model(Model)
    A = [m.v(f"A{i}") for i in range(8)]
    C = [m.v(f"C{i}") for i in range(8)]
    B = None if keyadd else [m.v(f"B{i}") for i in range(8)]
    ws = m.add(A, B, C, "t")
    return m, A, B, C, ws

def eval_clauses(m, A, B, C, ws, bits):  # bits: dict var -> bool ndarray
    W = set(ws)
    ok = np.ones(next(iter(bits.values())).shape, dtype=bool)
    forced = {w_: np.zeros_like(ok) for w_ in ws}
    for cl in m.cnf.clauses:
        wl_ = [l for l in cl if abs(l) in W]
        assert len(wl_) <= 1 and all(l > 0 for l in wl_), cl
        other = np.zeros_like(ok)
        for l in cl:
            if abs(l) in W:
                continue
            v = bits[abs(l)]
            other |= v if l > 0 else ~v
        if wl_:
            forced[wl_[0]] |= ~other
        else:
            ok &= other
    wt = sum(f.astype(np.int64) for f in forced.values())
    return ok, wt

# ---------------------------------------------------------------- (d) var+var, all triples
t = time.time()
m, A, B, C, ws = build_add(False)
rep(f"(d) var+var clauses: {len(m.cnf.clauses)} clauses, {len(ws)} weight vars, vars={m.cnf.nv}")
ok_all = np.zeros(1 << 24, dtype=bool); wt_all = np.zeros(1 << 24, dtype=np.int64)
CH = 1 << 21
for s in range(0, 1 << 24, CH):
    ii = idx[s:s + CH]
    bits = {}
    for i in range(8):
        bits[A[i]] = ((ii >> i) & 1).astype(bool)
        bits[B[i]] = ((ii >> (8 + i)) & 1).astype(bool)
        bits[C[i]] = ((ii >> (16 + i)) & 1).astype(bool)
    ok, wt = eval_clauses(m, A, B, C, ws, bits)
    ok_all[s:s + CH] = ok; wt_all[s:s + CH] = wt
m1 = int(np.sum(ok_all != valid)); m2 = int(np.sum(ok_all & valid & (wt_all != w)))
m3 = int(np.sum(ok_all != (cnt > 0))); m4 = int(np.sum(ok_all & (cnt != (1 << (16 - wt_all)))))
rep(f"(d) clauses vs LM: SAT-iff-possible mismatches={m1}; min-weight!=LM-weight mismatches={m2}")
rep(f"(d) clauses vs brute force: SAT-iff-count>0 mismatches={m3}; count!=2^(16-minweight) mismatches={m4}  ({time.time()-t:.0f}s)")
rep(f"(d) weight histogram over possible triples (w:count): {dict(zip(*[x.tolist() for x in np.unique(wt_all[ok_all], return_counts=True)]))}")
fails["d"] = m1 + m2 + m3 + m4

# ---------------------------------------------------------------- (e) var+key
mk, Ak, Bk, Ck, wsk = build_add(True)
rep(f"(e) var+key clauses: {len(mk.cnf.clauses)} clauses, vars={mk.cnf.nv}")
ii = np.arange(1 << 16, dtype=np.int64)
a_k = ii & 255; c_k = ii >> 8
bits = {}
for i in range(8):
    bits[Ak[i]] = ((a_k >> i) & 1).astype(bool); bits[Ck[i]] = ((c_k >> i) & 1).astype(bool)
okk, wtk = eval_clauses(mk, Ak, None, Ck, wsk, bits)
vk, wk = lm_vec(a_k, np.zeros_like(a_k), c_k)
cntk = counts[a_k, 0, c_k].astype(np.int64)
e1 = int(np.sum(okk != vk)); e2 = int(np.sum(okk & vk & (wtk != wk)))
e3 = int(np.sum(okk != (cntk > 0))); e4 = int(np.sum(okk & (cntk != (1 << (16 - wtk)))))
rep(f"(e) var+key vs LM: possibility mismatches={e1}, weight mismatches={e2}; vs brute force (b=0): {e3}, {e4}; possible pairs={int(okk.sum())}")
fails["e"] = e1 + e2 + e3 + e4

# ---------------------------------------------------------------- (f) locality report
def pos_of(m, names):  # var id -> (kind, bit)
    d = {}
    for kind, vec in names.items():
        for i, v in enumerate(vec):
            d[v] = (kind, i)
    return d
for label, mm, names in (("var+var", m, {"A": A, "B": B, "C": C, "w": ws}), ("var+key", mk, {"A": Ak, "C": Ck, "w": wsk})):
    d = pos_of(mm, names)
    spans = collections.Counter()
    wbad = 0
    for cl in mm.cnf.clauses:
        bitsets = sorted({d[abs(l)][1] for l in cl})
        kinds = {d[abs(l)][0] for l in cl}
        if "w" in kinds:
            nw = [l for l in cl if d[abs(l)][0] == "w"]
            if len(nw) != 1 or nw[0] < 0 or bitsets != [d[abs(nw[0])][1]]:
                wbad += 1          # a weight clause must touch only bit i of A/B/C and w_i
        spans[(min(bitsets), max(bitsets))] += 1
    maxspan = max(hi - lo for lo, hi in spans)
    rep(f"(f) {label}: all clauses touch bit positions within a window of width <= {maxspan} (i-1,i); "
        f"distinct (lo,hi) spans={sorted(spans)}; weight-clause violations of 'w_i with bit i only'={wbad}; "
        f"each w_i occurs only positively and alone: ok (asserted above)")
    fails["f_" + label] = wbad + (1 if maxspan > 1 else 0)

# ---------------------------------------------------------------- (g) real solver sample
from pysat.solvers import Solver
def solver_check(mm, Avec, Bvec, Cvec, wsv, triples):
    bad = 0
    with Solver(name="cadical195", bootstrap_with=mm.cnf.clauses) as s:
        for (a, b, c) in triples:
            asm = [(v if (a >> i) & 1 else -v) for i, v in enumerate(Avec)]
            asm += [(v if (c >> i) & 1 else -v) for i, v in enumerate(Cvec)]
            if Bvec is not None:
                asm += [(v if (b >> i) & 1 else -v) for i, v in enumerate(Bvec)]
            lm = lm_scalar(a, b if Bvec is not None else 0, c)
            sat = s.solve(assumptions=asm)
            if (lm is not None) != sat:
                bad += 1; continue
            if sat:
                forced = [wv for wv in wsv if not s.solve(assumptions=asm + [-wv])]
                if len(forced) != lm:
                    bad += 1; continue
                if not s.solve(assumptions=asm + [-wv for wv in wsv if wv not in forced]):
                    bad += 1
    return bad
rnd = random.Random(20261209)
tr = []
for _ in range(100000):
    tr.append((rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
for _ in range(100000):   # biased towards possible differentials
    a, b, x, y = (rnd.randrange(256) for _ in range(4))
    c = (((x ^ a) + (y ^ b)) & 255) ^ ((x + y) & 255)
    tr.append((a, b, c))
t = time.time()
nposs = sum(lm_scalar(*q) is not None for q in tr)
g1 = solver_check(m, A, B, C, ws, tr)
rep(f"(g) solver (cadical195) on actual var+var clauses, {len(tr)} random triples ({nposs} possible): failures={g1} ({time.time()-t:.0f}s)")
t = time.time()
g2 = solver_check(mk, Ak, None, Ck, wsk, [(a, 0, c) for a in range(256) for c in range(256)])
rep(f"(g) solver on actual var+key clauses, all 65536 pairs: failures={g2} ({time.time()-t:.0f}s)")
fails["g"] = g1 + g2

# independent sample check of brute-force probability vs solver weight was covered by (d)/(g) (weights == LM == brute).
tot = sum(fails.values())
rep(f"RESULT check1: total failures = {tot}  {dict(fails)}  runtime {time.time()-t0:.0f}s")
sys.exit(1 if tot else 0)
