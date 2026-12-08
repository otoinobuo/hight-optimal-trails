#!/usr/bin/env python3
"""Check 4a: the published weight-45 11-round trails (k45_sat.trail), the weight-46 11R trail (ub11_k47.trail) and the 12-round
Liu et al. trail (weight 53) are accepted by the full model (counter + Matsui windows) at k = weight and rejected at k = weight-1.
Bounds: the list actually used by the campaign (cnf header) B0..B11 = 0,0,0,3,8,11,15,19,26,30,38,45, and also the literal list
from the task text (one zero shorter, i.e. shifted by one round) for information.
"""
import sys, re, time, os
from common import *
import hight_diff, trailcheck
from hight_diff import Model
from pysat.solvers import Solver

t0 = banner("check4_published")
rep = lambda *a: print(*a, flush=True)
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data")

LIU10 = """0 0 81 e2 b0 0 c0 3
0 0 e2 b0 0 e8 3 0
0 0 b0 2 e8 7 0 0
0 0 2 79 7 0 0 0
0 0 79 7 0 0 0 0
0 0 7 0 0 0 0 0
0 1 0 0 0 0 0 0
1 0 0 0 0 0 0 82
0 0 0 0 0 9c 82 1
0 0 0 3 9c 7a 1 0
0 e8 3 bc 7a 1 0 0"""
LIU_EXTRA = ["e8 0 bc f8 1 0 0 2", "0 b6 f8 1 0 90 2 e8"]   # rows r=11, r=12 (STATE-ryzen.md, "訂正")

def parse_states(s):
    return [[int(t, 16) for t in part.split()] for part in s.split("|")]

trails = []
for line in open(os.path.join(DATA, "k45_sat.trail")):
    mm = re.match(r"(\S+) weight=(\d+) per_round=\[([^\]]*)\] trail=(.*)", line.strip())
    if mm:
        trails.append((mm.group(1), int(mm.group(2)), [int(x) for x in mm.group(3).split(",")], parse_states(mm.group(4))))
line = open(os.path.join(DATA, "ub11_k47.trail")).read().strip()
mm = re.match(r"weight=(\d+) per_round=\[([^\]]*)\] trail=(.*)", line)
trails.append(("ub11_k47", int(mm.group(1)), [int(x) for x in mm.group(2).split(",")], parse_states(mm.group(3))))
liu = [[int(t, 16) for t in l.split()] for l in LIU10.splitlines()] + [[int(t, 16) for t in l.split()] for l in LIU_EXTRA]
trails.append(("Liu12", 53, [3, 8, 4, 1, 5, 3, 2, 3, 8, 5, 6, 5], liu))

fails = 0
for bname, bounds in (("campaign BOUNDS", BOUNDS), ("task-literal list (shifted)", BOUNDS_TASK_LITERAL)):
    rep(f"--- bounds = {bounds}  [{bname}]")
    for name, w_claim, pr_claim, tr in trails:
        w, pr = trailcheck.check(tr)
        R = len(tr) - 1
        assert w == w_claim and pr == pr_claim, (name, w, pr)
        res = {}
        for k in (w, w - 1):
            t = time.time()
            m = Model(R)
            m.constrain(k, bounds)
            cls = [c for c in m.cnf.clauses if c]
            empty = len(cls) != len(m.cnf.clauses)
            asm = []
            for r, st in enumerate(tr):
                for j in range(8):
                    for i in range(8):
                        x = m.X[r][j][i]
                        asm.append(x if (list(reversed(st))[j] >> i) & 1 else -x)
            with Solver(name="cadical195", bootstrap_with=cls) as s:
                ok = (not empty) and s.solve(assumptions=asm)
            res[k] = ok
        good = res[w] and not res[w - 1]
        rep(f"{name}: R={R} trailcheck weight {w} per-round {pr} | model k={w}: {'SAT' if res[w] else 'UNSAT'}; k={w-1}: {'SAT' if res[w-1] else 'UNSAT'} "
            f"| clauses(k={w-1})={len(m.cnf.clauses)} vars={m.cnf.nv} -> {'PASS' if good else 'FAIL'}")
        if bname == "campaign BOUNDS":
            fails += (not good)
        elif not good:
            rep(f"    (informational) task-literal bounds list cuts / mis-handles {name}")
rep(f"RESULT check4a: failures (campaign bounds) = {fails}  runtime {time.time()-t0:.0f}s")
sys.exit(1 if fails else 0)
