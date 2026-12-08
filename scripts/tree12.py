#!/usr/bin/env python3
"""Cube tree for 12R k<=52. Nodes: top cubes cnf/cubes12_k52/manifest.tsv; children of X in cnf/sub12/X or cnf/split12/X.
check mode: tree12.py [UNSAT|UNSAT_VERIFIED] -> verifies top coverage (check_cover.py), every split partitions its parent,
every leaf has a qualifying row with matching cnf_sha."""
import json, os, sys, subprocess
D = os.environ.get("HIGHT_DIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); K = 52
def rows():
    st = {}
    for l in open(D + "/results.tsv"):
        f = l.rstrip("\n").split("\t")
        if len(f) > 3 and f[3].startswith("cnf_sha="): st.setdefault(f[1], []).append((f[2], f[3][8:]))
    return st
def kids_dir(name):
    for sub in ("sub12", "split12"):
        p = f"{D}/cnf/{sub}/{name}"
        if os.path.exists(p + "/manifest.tsv"): return p
def read_man(p): return [(a, json.loads(b), c) for a, b, c in (l.rstrip("\n").split("\t")[:3] for l in open(p))]
def cnf_path(name, parent_dir): return f"{parent_dir}/{name}.cnf"
def walk(st, want="UNSAT"):
    """yield (name, desc, sha, path, state) for every node; state in DONE/SPLIT/TIMEOUT/PENDING/SAT"""
    stack = [(n, d, s, f"{D}/cnf/cubes12_k52") for n, d, s in read_man(D + "/cnf/cubes12_k52/manifest.tsv")]
    while stack:
        n, d, s, pd = stack.pop()
        rs = [r for r in st.get(n, []) if r[1] == s]
        good = any((r[0] == "UNSAT_VERIFIED") if want == "UNSAT_VERIFIED" else (r[0] == "UNSATISFIABLE" or (r[0].startswith("UNSAT_") and "FAIL" not in r[0] and "NOT" not in r[0])) for r in rs)
        kd = kids_dir(n)
        if any(r[0] == "SATISFIABLE" for r in rs): state = "SAT"
        elif good: state = "DONE"
        elif kd: state = "SPLIT"; stack += [(a, b, c, kd) for a, b, c in read_man(kd + "/manifest.tsv")]
        elif any(r[0] == "UNKNOWN(rc=124)" for r in rs): state = "TIMEOUT"
        else: state = "PENDING"
        yield n, d, s, f"{pd}/{n}.cnf", state, kd
def partition_ok(pd, kids):
    pdims = sorted(int(k[1:]) for k in pd); kdims = sorted(int(k[1:]) for k in kids[0])
    if kdims == pdims: s = pdims[-1]; lo = pd[f"P{s}"][0]; assert pd[f"P{s}"][1] is None
    else:
        assert kdims == pdims + [pdims[-1] + 1]; s = kdims[-1]
        a, b = pd[f"P{s-1}"]; assert a == b; lo = a
    for kd in kids:
        if {k: v for k, v in kd.items() if k != f"P{s}"} != {k: v for k, v in pd.items() if k != f"P{s}"}: return False
    ivs = sorted((kd[f"P{s}"][0], kd[f"P{s}"][1]) for kd in kids); cur = lo
    for a, b in ivs:
        if a != cur: return False
        cur = None if b is None else b + 1
        if cur is None: break
    return cur is None or cur > K
if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else "UNSAT"
    r = subprocess.run([sys.executable, D + "/scripts/check_cover.py", D + "/cnf/cubes12_k52/manifest.tsv"], capture_output=True, text=True)
    print("top:", r.stdout.strip().splitlines()[-1])
    cnt = {}; bad = 0
    for n, d, s, p, state, kd in walk(rows(), want):
        cnt[state] = cnt.get(state, 0) + 1
        if state == "SPLIT" and not partition_ok(d, [b for _, b, _ in read_man(kd + "/manifest.tsv")]): bad += 1; print("BADSPLIT", n)
    open_ = sum(v for k, v in cnt.items() if k not in ("DONE", "SPLIT"))
    print(want, cnt, "badsplit=", bad, "CLOSED_OK" if bad == 0 and open_ == 0 and "COVER_OK" in r.stdout else "NOT_CLOSED")
