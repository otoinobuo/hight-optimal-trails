#!/usr/bin/env python3
"""Check 2: linear layers F0/F1 of the model versus the reference cipher hight.py.
 (a) rotation tuples F0R/F1R reproduce hight.F0/F1 on all 256 inputs (own rotation helper).
 (b) Model.lin (the clause generator) : for all 256 inputs the CNF has exactly one solution for the output and it is F(x)
     (solver: SAT with output = F(x); UNSAT when each output bit is flipped).
 (c) linearity: hight.F(a)^hight.F(b) == Model.lin-output(a^b) for all 65536 pairs (a,b), for F0 and F1.
 (d) inside Model(1): putting an input difference d on X0 / X2 / X4 / X6 (others 0), the round's lin variables
     f1a0 / f0b0 / f1c0 / f0d0 equal F1(d)/F0(d)/F1(d)/F0(d) for all 256 d (wiring of the linear layers to the right bytes).
"""
import sys, time
from common import *
import hight, hight_diff
from hight_diff import Model, F0R, F1R
from pysat.solvers import Solver

t0 = banner("check2_linear")
fails = 0
rep = lambda *a: print(*a, flush=True)
rol = lambda x, s: ((x << s) | (x >> (8 - s))) & 0xFF
tup = lambda x, rots: (lambda r: r)(__import__("functools").reduce(lambda p, s: p ^ rol(x, s), rots, 0))
rep("F0R =", F0R, " F1R =", F1R)
bad = sum(tup(x, F0R) != hight.F0(x) for x in range(256)) + sum(tup(x, F1R) != hight.F1(x) for x in range(256))
rep(f"(a) rotation tuples vs hight.F0/F1 on 256 inputs: mismatches={bad}"); fails += bad

def lin_table(rots):
    m = bare_model(Model)
    src = [m.v(f"s{i}") for i in range(8)]
    out = m.lin(src, rots, "o")
    tab, bad = [], 0
    with Solver(name="cadical195", bootstrap_with=m.cnf.clauses) as s:
        for x in range(256):
            asm = [(v if (x >> i) & 1 else -v) for i, v in enumerate(src)]
            assert s.solve(assumptions=asm)
            mod = set(l for l in s.get_model() if l > 0)
            y = sum(1 << i for i, v in enumerate(out) if v in mod)
            tab.append(y)
            for i in range(8):  # flipped output bit must be UNSAT => output functionally determined
                flip = [(-v if j == i else v) if (y >> j) & 1 else (v if j == i else -v) for j, v in enumerate(out)]
                if s.solve(assumptions=asm + flip):
                    bad += 1
    return tab, bad
fl = {}
for name, rots, ref in (("F0", F0R, hight.F0), ("F1", F1R, hight.F1)):
    tab, bad_uniq = lin_table(rots)
    b2 = sum(tab[x] != ref(x) for x in range(256))
    rep(f"(b) Model.lin {name}: output != hight.{name} on {b2}/256 inputs; non-unique outputs={bad_uniq}")
    fails += b2 + bad_uniq
    b3 = sum(ref(a) ^ ref(b) != tab[a ^ b] for a in range(256) for b in range(256))
    rep(f"(c) {name}(a)^{name}(b) == Model.lin(a^b) for all 65536 pairs: mismatches={b3}")
    fails += b3

# (d) wiring inside Model(1)
m = Model(1)
byte_of = {"f1a0": (0, hight.F1), "f0b0": (2, hight.F0), "f1c0": (4, hight.F1), "f0d0": (6, hight.F0)}
bad = 0
with Solver(name="cadical195", bootstrap_with=m.cnf.clauses) as s:
    for name, (j, F) in byte_of.items():
        outv = [m.v(f"{name}_{i}") for i in range(8)]
        for d in range(256):
            if d == 0 and False:
                continue
            asm = []
            for jj in range(8):
                for i in range(8):
                    x = m.X[0][jj][i]
                    asm.append(x if (jj == j and (d >> i) & 1) else -x)
            if d == 0:
                continue  # model demands a nonzero input difference
            if not s.solve(assumptions=asm):
                bad += 1; continue
            mod = set(l for l in s.get_model() if l > 0)
            y = sum(1 << i for i, v in enumerate(outv) if v in mod)
            if y != F(d):
                bad += 1
rep(f"(d) Model(1) wiring: lin output for difference d on X0/X2/X4/X6 vs F1/F0/F1/F0(d), 255 d each: mismatches={bad}")
fails += bad
rep(f"RESULT check2: total failures = {fails}  runtime {time.time()-t0:.1f}s")
sys.exit(1 if fails else 0)
