# Empirical probability of 2-round windows of the listed characteristics under uniform random states and
# independent uniform round keys (full round function, numpy), compared with 2^-(model weight).
import sys, os, numpy as np, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "checks" in os.path.abspath(__file__) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from trailcheck import check, LIU10
rng = np.random.default_rng(20261209)
def rol(x, s): return ((x << np.uint8(s)) | (x >> np.uint8(8 - s))).astype(np.uint8)
def F0(x): return rol(x, 1) ^ rol(x, 2) ^ rol(x, 7)
def F1(x): return rol(x, 3) ^ rol(x, 4) ^ rol(x, 6)
def rnd(X, sk):
    n2 = (X[1] + (F1(X[0]) ^ sk[0])).astype(np.uint8); n4 = X[3] ^ (F0(X[2]) + sk[1]).astype(np.uint8)
    n6 = (X[5] + (F1(X[4]) ^ sk[2])).astype(np.uint8); n0 = X[7] ^ (F0(X[6]) + sk[3]).astype(np.uint8)
    return [n0, X[0], n2, X[2], n4, X[4], n6, X[6]]
def freq(states, N=1 << 22, chunks=4):
    """states: list of states (dX7..dX0); returns hits over N*chunks samples for following all of them"""
    D = [[np.uint8(v) for v in reversed(s)] for s in states]
    hits = 0
    for _ in range(chunks):
        X = [rng.integers(0, 256, N, dtype=np.uint8) for _ in range(8)]
        Y = [x ^ d for x, d in zip(X, D[0])]
        ok = np.ones(N, dtype=bool)
        for r in range(len(states) - 1):
            sk = [rng.integers(0, 256, N, dtype=np.uint8) for _ in range(4)]
            X = rnd(X, sk); Y = rnd(Y, sk)
            for j in range(8): ok &= (X[j] ^ Y[j]) == D[r + 1][j]
        hits += int(ok.sum())
    return hits, N * chunks
# (0) the two-round counterexample from the exact computation: dX1 = 01 -> dX2' = 3f -> (dX3'' = 3f, dX4'' = 05)
ex = [[0, 0, 0, 0, 0, 0, 1, 0], [0, 0, 0, 0, 0, 0x3f, 0, 0], [0, 0, 0, 0x05, 0x3f, 0, 0, 0]]
w, ws = check(ex); h, n = freq(ex)
print(f"counterexample: model weight {w} {ws}; hits {h}/{n} = 2^{math.log2(h/n):.2f}")
trails = {}
for l in open(os.path.join(ROOT, "trails", "k45_sat.trail")):
    if l.strip(): trails[l.split()[0]] = [[int(t, 16) for t in s.split()] for s in l.split("trail=")[1].split("|")]
trails["Liu12"] = [[int(t, 16) for t in l.split()] for l in LIU10.splitlines()] + [[int(t, 16) for t in "e8 0 bc f8 1 0 0 2".split()], [int(t, 16) for t in "0 b6 f8 1 0 90 2 e8".split()]]
for name, tr in trails.items():
    W, ws = check(tr); out = []
    for r in range(len(tr) - 2):
        w2 = ws[r] + ws[r + 1]
        h, n = freq(tr[r:r + 3]); exp = n * 2.0 ** -w2
        z = (h - exp) / math.sqrt(exp)
        out.append((r + 1, w2, h, round(exp), round(z, 1), round(math.log2(h / exp), 2) if h else None))
    print(name, "weight", W)
    for o in out: print("   rounds %d-%d: model w=%d hits=%d expected=%d z=%s log2(ratio)=%s" % (o[0], o[0] + 1, o[1], o[2], o[3], o[4], o[5]))
