#!/usr/bin/env python3
"""decode_out.py CNF KISSAT_OUT: rebuild the variable map from the CNF header (R, k), decode the
model, run the independent checker. Prints 'weight=W per_round=[..] trail=...'."""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hight_diff import Model
from trailcheck import check
hdr = open(sys.argv[1]).readline()
R = int(re.search(r"R=(\d+)", hdr).group(1))
m = Model(R)  # state vars are allocated before any counter vars, so ids match
model = []
for l in open(sys.argv[2]):
    if l.startswith("v "): model += [int(t) for t in l[2:].split()]
trail = m.decode(model)
w, ws = check(trail)
print(f"weight={w} per_round={ws} trail=" + " | ".join(" ".join(f"{b:x}" for b in s) for s in trail))
