#!/usr/bin/env python3
"""11R <=44 closure check: top-level cubes partition (P1,P2) (check_cover.py), and each top cube is
either UNSAT itself (cnf_sha matches manifest) or replaced by sub-cubes whose P3 intervals partition
[P2, inf) (P3 >= P2 since weights are nonneg) and are all UNSAT with matching cnf_sha.
usage: [TOP=cubes11_k45 SUB=sub11_k45] check_cover11.py [results.tsv] [status_prefix]   (status_prefix 'UNSAT' or 'UNSAT_VERIFIED')"""
import json, sys, os, subprocess
D = os.environ.get("HIGHT_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
res = sys.argv[1] if len(sys.argv) > 1 else D + "/results.tsv"
want = sys.argv[2] if len(sys.argv) > 2 else "UNSAT"
ok = {}  # name -> set of cnf_sha with a qualifying status
for l in open(res):
    f = l.rstrip("\n").split("\t")
    if len(f) < 4 or not f[3].startswith("cnf_sha="): continue
    st = f[2]
    good = st == "UNSAT_VERIFIED" if want == "UNSAT_VERIFIED" else (st == "UNSATISFIABLE" or st.startswith("UNSAT_"))
    if good and "DRAT_FAIL" not in st and "NOT" not in st: ok.setdefault(f[1], set()).add(f[3][8:])
top = D + "/cnf/" + os.environ.get("TOP", "cubes11_k44") + "/manifest.tsv"
r = subprocess.run([sys.executable, D + "/scripts/check_cover.py", top], capture_output=True, text=True)
print("top:", r.stdout.strip().splitlines()[-1])
bad = 0; nsub = 0; ntop = 0
for l in open(top):
    name, desc, sha = l.rstrip("\n").split("\t")[:3]
    if sha in ok.get(name, ()): ntop += 1; continue
    sd = f"{D}/cnf/{os.environ.get('SUB', 'sub11')}/{name}/manifest.tsv"
    if not os.path.exists(sd): bad += 1; print("OPEN", name); continue
    b = json.loads(desc)["P2"][0]
    ivs = []
    for s in open(sd):
        sn, sdesc, ssha = s.rstrip("\n").split("\t")[:3]
        d = json.loads(sdesc); assert d["P2"] == [b, b] and d["P1"] == json.loads(desc)["P1"]
        ivs.append(tuple(d["P3"]))
        if ssha in ok.get(sn, ()): nsub += 1
        else: bad += 1; print("OPEN", sn)
    ivs.sort(key=lambda x: x[0]); cur = b
    for lo, hi in ivs:
        if lo != cur: bad += 1; print("GAP/OVERLAP", name, cur, lo)
        cur = None if hi is None else hi + 1
    if cur is not None: bad += 1; print("UNBOUNDED_MISSING", name)
print(f"want={want} top_closed={ntop} sub_closed={nsub} bad={bad}", "CLOSED_OK" if bad == 0 and "COVER_OK" in r.stdout else "NOT_CLOSED")
