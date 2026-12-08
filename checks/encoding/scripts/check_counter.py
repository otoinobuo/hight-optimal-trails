#!/usr/bin/env python3
"""Check 4b: the sequential counter and the Matsui window clauses produced by Model.constrain, exhaustive for small n.
Model.constrain is run unchanged on a bare Model whose weight variables are free inputs (no addition clauses).
 (i)  single group, n in 1..12 variables, every k in 0..n+1, all 2^n assignments: SAT iff popcount <= k.
 (ii) windows: R groups of sizes 1..4 (n<=12), random bounds lists (incl. prefixes of the real bound list), random k:
      SAT iff popcount<=k and for every window [s,e] (not the full range) whose pre/post indices are inside the bounds list,
      weight(window) <= k - B[pre] - B[post]  (m<0 => UNSAT).  Exhaustive over all 2^n assignments.
"""
import sys, time, random
from common import *
from hight_diff import Model
from pysat.solvers import Solver

t0 = banner("check_counter")
rep = lambda *a: print(*a, flush=True)

def build(groups, k, bounds):
    m = bare_model(Model)
    m.R = len(groups)
    xs = []
    for g in groups:
        vs = [m.v(f"x{len(xs)+i}") for i in range(g)]
        xs += vs
        m.w.append(vs)
    m.constrain(k, bounds)
    return m, xs

def run(groups, k, bounds):
    m, xs = build(groups, k, bounds)
    n = len(xs)
    has_empty = any(len(c) == 0 for c in m.cnf.clauses)
    cls = [c for c in m.cnf.clauses if len(c) > 0]
    bad = 0; cases = 0
    s = Solver(name="cadical195", bootstrap_with=cls)
    starts = [0]
    for g in groups:
        starts.append(starts[-1] + g)
    R = len(groups)
    for mask in range(1 << n):
        bits = [(mask >> i) & 1 for i in range(n)]
        got = (not has_empty) and s.solve(assumptions=[(v if b else -v) for v, b in zip(xs, bits)])
        ok = sum(bits) <= k
        for st in range(R):
            for e in range(st, R):
                if st == 0 and e == R - 1:
                    continue
                p, q = st, R - 1 - e
                if p >= len(bounds) or q >= len(bounds):
                    continue
                if sum(bits[starts[st]:starts[e + 1]]) > k - bounds[p] - bounds[q]:
                    ok = False
        cases += 1
        if bool(got) != ok:
            bad += 1
    s.delete()
    return bad, cases

fails = 0; total = 0; ncfg = 0
for n in range(1, 13):
    for k in range(0, n + 2):
        b, c = run([n], k, [0])
        fails += b; total += c; ncfg += 1
rep(f"(i) single counter n=1..12, k=0..n+1: configs={ncfg} assignments checked={total} failures={fails}")
f1 = fails
rnd = random.Random(7)
tot2 = 0; cfg2 = 0; cut = 0
for trial in range(600):
    R = rnd.randint(2, 6)
    groups = [rnd.randint(1, 4) for _ in range(R)]
    while sum(groups) > 12:
        groups.pop()
    if trial % 3 == 0:
        bounds = BOUNDS[:rnd.randint(1, 5)]
    else:
        bounds = sorted([0] + [rnd.randint(0, 3) for _ in range(rnd.randint(0, R + 1))])
    k = rnd.randint(0, sum(groups))
    b, c = run(groups, k, bounds)
    fails += b; tot2 += c; cfg2 += 1
rep(f"(ii) windows: configs={cfg2} assignments checked={tot2} failures={fails - f1}")
rep(f"RESULT counter: total failures = {fails}  runtime {time.time()-t0:.1f}s")
sys.exit(1 if fails else 0)
