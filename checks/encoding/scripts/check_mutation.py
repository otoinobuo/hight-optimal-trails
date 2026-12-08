#!/usr/bin/env python3
"""Check 5 (sanity of the checks themselves): single-clause mutations of the addition encoding and of a counter instance are detected
by the exhaustive evaluators, i.e. the checks have teeth.  Every clause of Model.add (var+var: 88, var+key: 30) is (i) deleted,
(ii) has one literal negated; the all-2^24 (resp. 2^16) evaluation is compared with LM.  Mutants that are NOT detected are logically
redundant (deleted) or equivalent; they are listed.  Same for the counter clauses (n=6,k=3, exhaustive over 2^6 assignments)."""
import sys, time, itertools
from common import *
import numpy as np
from hight_diff import Model
from pysat.solvers import Solver

t0 = banner("check_mutation")
rep = lambda *a: print(*a, flush=True)

def mk(keyadd):
    m = bare_model(Model)
    A = [m.v(f"A{i}") for i in range(8)]; C = [m.v(f"C{i}") for i in range(8)]
    B = None if keyadd else [m.v(f"B{i}") for i in range(8)]
    ws = m.add(A, B, C, "t")
    return m, A, B, C, ws

def evaluate(clauses, ws, bits, shape):
    W = set(ws)
    ok = np.ones(shape, dtype=bool)
    forced = {w: np.zeros(shape, dtype=bool) for w in ws}
    for cl in clauses:
        other = np.zeros(shape, dtype=bool); wl = []
        for l in cl:
            if abs(l) in W: wl.append(l); continue
            v = bits[abs(l)]; other |= v if l > 0 else ~v
        if wl:
            if wl[0] < 0:
                return None
            forced[wl[0]] |= ~other
        else:
            ok &= other
    return ok, sum(f.astype(np.int64) for f in forced.values())

def setup(keyadd):
    m, A, B, C, ws = mk(keyadd)
    n = (1 << 16) if keyadd else (1 << 24)
    ii = np.arange(n, dtype=np.int64)
    bits = {}
    for i in range(8):
        bits[A[i]] = ((ii >> i) & 1).astype(bool)
        if keyadd:
            bits[C[i]] = ((ii >> (8 + i)) & 1).astype(bool)
        else:
            bits[B[i]] = ((ii >> (8 + i)) & 1).astype(bool); bits[C[i]] = ((ii >> (16 + i)) & 1).astype(bool)
    a = ii & 255; b = np.zeros_like(a) if keyadd else (ii >> 8) & 255; c = (ii >> 8) & 255 if keyadd else ii >> 16
    v, w = lm_vec(a, b, c)
    return m, ws, bits, (n,), v, w

fails = 0
for label, keyadd in (("var+key", True), ("var+var", False)):
    m, ws, bits, shape, v, w = setup(keyadd)
    base = m.cnf.clauses
    ok, wt = evaluate(base, ws, bits, shape)
    assert (ok == v).all() and (wt[v] == w[v]).all()
    for kind in ("delete", "negate-lit"):
        det = 0; undet = []
        for ci in range(len(base)):
            variants = []
            if kind == "delete":
                variants.append([c for j, c in enumerate(base) if j != ci])
            else:
                for li in range(len(base[ci])):
                    cl = [list(c) for c in base]; cl[ci][li] = -cl[ci][li]; variants.append(cl)
            hit = False
            for cl in variants:
                r = evaluate(cl, ws, bits, shape)
                if r is None or not (r[0] == v).all() or not (r[1][v] == w[v]).all():
                    hit = True; break
            det += hit
            if not hit: undet.append(ci)
        rep(f"{label}: {kind}: {det}/{len(base)} clause mutants detected by the exhaustive evaluation; undetected clause indices {undet}")

# counter mutation: n=6, k=3 single group
def counter_clauses():
    mm = bare_model(Model); mm.R = 1
    xs = [mm.v(f"x{i}") for i in range(6)]; mm.w.append(xs)
    mm.constrain(3, [0])
    return mm.cnf.clauses, xs
def counter_ok(cls, xs):
    s = Solver(name="cadical195", bootstrap_with=cls)
    good = True
    for mask in range(64):
        asm = [(v if (mask >> i) & 1 else -v) for i, v in enumerate(xs)]
        if s.solve(assumptions=asm) != (bin(mask).count("1") <= 3): good = False; break
    s.delete(); return good
cls, xs = counter_clauses()
assert counter_ok(cls, xs)
det = sum(not counter_ok([c for j, c in enumerate(cls) if j != ci], xs) for ci in range(len(cls)))
rep(f"counter (n=6,k=3): {det}/{len(cls)} single-clause deletions detected by exhaustive 2^6 check")

# counter + windows mutation: groups [3,3,3], bounds [0,1,2], k=6 ; reference semantics as in check_counter.py
def win_clauses():
    mm = bare_model(Model); mm.R = 3
    xs = []
    for g in (3, 3, 3):
        vs = [mm.v(f"x{len(xs)+i}") for i in range(g)]; xs += vs; mm.w.append(vs)
    mm.constrain(6, [0, 1, 2])
    return mm.cnf.clauses, xs
def win_ok(cls, xs):
    s = Solver(name="cadical195", bootstrap_with=cls); good = True
    for mask in range(512):
        bits = [(mask >> i) & 1 for i in range(9)]
        ref = sum(bits) <= 6
        for st in range(3):
            for e in range(st, 3):
                if st == 0 and e == 2: continue
                p, q = st, 2 - e
                if p < 3 and q < 3 and sum(bits[3*st:3*e+3]) > 6 - [0, 1, 2][p] - [0, 1, 2][q]: ref = False
        if s.solve(assumptions=[(v if b else -v) for v, b in zip(xs, bits)]) != ref: good = False; break
    s.delete(); return good
cls, xs = win_clauses()
assert win_ok(cls, xs)
det = sum(not win_ok([c for j, c in enumerate(cls) if j != ci], xs) for ci in range(len(cls)))
rep(f"counter+windows (3 groups of 3, bounds 0,1,2, k=6): {det}/{len(cls)} single-clause deletions detected by exhaustive 2^9 check")
rep(f"RESULT check_mutation: baseline passes; runtime {time.time()-t0:.0f}s (informational, no pass/fail beyond baseline)")
