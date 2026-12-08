#!/usr/bin/env python3
"""Optimal weights for R = 1..Rmax with Matsui bounds from earlier R. Logs JSON lines."""
import json, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hight_diff import solve
Rmax = int(sys.argv[1]); solver = sys.argv[2] if len(sys.argv) > 2 else "cadical195"
bounds = [0]
for R in range(1, Rmax + 1):
    k = bounds[-1]
    while True:
        res = solve(R, k, bounds, solver)
        print(json.dumps(res), flush=True)
        if res["sat"]:
            bounds.append(res["checker_weight"] if res["checker_weight"] == k else k)
            break
        k += 1
    print(json.dumps({"R": R, "optimal": bounds[-1], "bounds": bounds, "t": time.strftime("%H:%M:%S")}), flush=True)
