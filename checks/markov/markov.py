# Is the probability of a 2-round HIGHT characteristic, averaged over independent uniform round keys and uniform
# plaintext, always 2^-(sum of LM weights)?  Chain tested: round 1  X2' = X1 [+] (F1(X0) ^ SK)  with dX1 = a, dX0 = 0
# (transition a,0 -> g), round 2  F0(X2') [+] SK'  (transition F0(g),0 -> e).  All other words have zero difference.
import sys, os, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "checks" in os.path.abspath(__file__) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from trailcheck import lm, check
from hight import F0, F1
F0t = np.array([F0(v) for v in range(256)])
k = np.arange(256)
# T[u, d, e] = #{k : ((u^d)+k) ^ (u+k) == e}
T = np.zeros((256, 256, 256), dtype=np.int32)
for u in range(256):
    for d in range(256):
        T[u, d] = np.bincount((((u ^ d) + k) ^ (u + k)) & 255, minlength=256)
x = np.arange(256)[:, None]; y = np.arange(256)[None, :]
worst = []; n = 0; ndev = 0
for a in range(1, 256):
    g = (((x ^ a) + y) ^ (x + y)) & 255; z = (x + y) & 255
    cnt = np.zeros((256, 256), dtype=np.int64)
    np.add.at(cnt, (g.ravel(), z.ravel()), 1)
    for gg in np.nonzero(cnt.sum(1))[0]:
        w1 = lm(a, 0, int(gg)); d = F0(int(gg))
        exact = (cnt[gg][:, None] * T[F0t, d, :]).sum(0)   # over z, per e ; total samples 2^24
        for e in np.nonzero(exact)[0]:
            w2 = lm(d, 0, int(e))
            n += 1
            model = 2.0 ** (24 - w1 - w2) if w2 is not None else 0.0
            if exact[e] != model:
                ndev += 1; worst.append((abs(np.log2(exact[e] / model)) if model else 99, a, int(gg), int(e), w1, w2, int(exact[e]), model))
        # also transitions the model allows but that never happen
        for e in range(256):
            w2 = lm(d, 0, e)
            if w2 is not None and exact[e] == 0:
                ndev += 1; worst.append((99, a, int(gg), e, w1, w2, 0, 2.0 ** (24 - w1 - w2)))
worst.sort(reverse=True)
print("two-addition chains checked:", n, " with exact probability != 2^-(w1+w2):", ndev)
for r in worst[:8]: print("  |log2 ratio|=%.3f a=%02x g=%02x e=%02x w1=%s w2=%s exact_count=%d model_count=%.1f (of 2^24)" % r)
import collections
print("distribution of |log2 ratio| (rounded):", sorted(collections.Counter(round(min(r[0], 99), 1) for r in worst).items())[:25])
low = [r for r in worst if r[4] + (r[5] or 0) <= 10 and r[0] < 99]
print("deviating chains with w1+w2<=10:", len(low), "max |log2 ratio| among them:", max(r[0] for r in low) if low else None)
for r in sorted(low, key=lambda r: -r[0])[:5]: print("  low-weight example: |log2 ratio|=%.3f a=%02x g=%02x e=%02x w1=%s w2=%s exact=%d model=%.1f" % r)
