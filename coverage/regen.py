# Independent descriptor -> CNF check: rebuild base model with the generator, derive the cube unit
# clauses from the JSON descriptor with code written here (not prefix_eq/cons), and compare SHA-256 with manifests.
import sys, os, json, hashlib, glob, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "checks" in os.path.abspath(__file__) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from hight_diff import Model
M = os.path.join(ROOT, "cnf")
def base(R, k, B):
    m = Model(R); m.constrain(k, B)
    txt = "".join(" ".join(str(l) for l in cl) + " 0\n" for cl in m.cnf.clauses)
    return m, txt, len(m.cnf.clauses)
def units(m, desc, k):
    # P_n = number of true weight variables among the first 28 n; counter var c{i}_{j} <=> at least j of first i
    out = []
    for key, (lo, hi) in desc.items():   # generator order = dict order
        n = int(key[1:]); i = 28 * n
        def c(j):
            assert 1 <= j <= min(i, k + 1), (desc, j)
            name = f"c{i}_{j}"
            assert name in m.pool.obj2id, name
            return m.pool.obj2id[name]
        if hi is None:
            assert 1 <= lo
            out.append([c(lo)])
        else:
            assert lo == hi
            if lo >= 1: out.append([c(lo)])
            out.append([-c(lo + 1)])
    return out
def sha(m, btxt, ncl, comment, us):
    s = comment + "\n" + f"p cnf {m.cnf.nv} {ncl + len(us)}\n" + btxt + "".join(" ".join(map(str, u)) + " 0\n" for u in us)
    return hashlib.sha256(s.encode()).hexdigest()
tot = collections.Counter()
def run(R, k, B, sets):
    m, btxt, ncl = base(R, k, B)
    for label, pattern, kind, strip in sets:
        for mf in sorted(glob.glob(M + "/" + pattern)):
            for l in open(mf):
                name, dj, h = l.rstrip("\n").split("\t")[:3]
                d = json.loads(dj)
                try: us = units(m, d, k)
                except AssertionError as e:
                    tot[label + ":assert"] += 1; print("ASSERT", name, dj, e); continue
                comment = f"c HIGHT diff R={R} k<={k} bounds={B} {kind} {dj}"
                ok = sha(m, btxt, ncl, comment, us) == h
                tot[label + (":ok" if ok else ":MISMATCH")] += 1
                if not ok and tot[label + ":MISMATCH"] <= 5: print("MISMATCH", label, name, dj)
B11 = [0, 0, 0, 3, 8, 11, 15, 19, 26, 30, 38]
run(11, 44, B11, [("cubes11_k44", "cubes11_k44/manifest.tsv", "cube", 0), ("sub11", "sub11/*/manifest.tsv", "subcube", 0)])
run(11, 45, B11, [("cubes11_k45", "cubes11_k45/manifest.tsv", "cube", 0), ("sub11_k45", "sub11_k45/*/manifest.tsv", "subcube", 0)])
run(12, 52, B11 + [45], [("cubes12_k52", "cubes12_k52/manifest.tsv", "cube", 0), ("sub12", "sub12/*/manifest.tsv", "subcube", 0), ("split12", "split12/*/manifest.tsv", "split", 0)])
print(sorted(tot.items()))
