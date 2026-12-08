#!/usr/bin/env python3
"""Independent HIGHT single-key XOR-differential trail checker (no CNF code shared).
A trail is a list of states; each state is 8 byte differences given as ΔX7..ΔX0 (paper order).
Every modular addition is scored with the Lipmaa-Moriai formula (n=8); key additions have β=0.
Rounds use the full byte rotation (whitening and the last-round no-rotation are ignored).
"""
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from hight import F0, F1  # F0/F1 are linear, so they map differences directly

M = 0xFF


def lm(a, b, c):
    """Return LM weight of a ⊞ b -> c on 8 bits, or None if impossible."""
    eq = lambda x, y, z: (~x ^ y) & (~x ^ z) & M
    sh = lambda v: (v << 1) & M
    if eq(sh(a), sh(b), sh(c)) & (a ^ b ^ c ^ sh(b)):
        return None
    return bin(~eq(a, b, c) & 0x7F).count("1")


def lm_brute(a, b, c):
    """Exhaustive check of lm() (256*256 pairs)."""
    import math
    cnt = sum(1 for x in range(256) for y in range(256)
              if (((x ^ a) + (y ^ b)) & M) ^ ((x + y) & M) == c)
    return None if cnt == 0 else -math.log2(cnt / 65536)


def round_weight(X, Y):
    """X, Y: lists indexed 0..7 (X[0] = ΔX0). Returns (weight, detail) or raises."""
    for d, s in ((1, 0), (3, 2), (5, 4), (7, 6)):
        if Y[d] != X[s]:
            raise ValueError(f"wire X{d}' != X{s}")
    parts = []
    # X2' = X1 ⊞ (F1(X0) ⊕ SK): var+var
    w = lm(X[1], F1(X[0]), Y[2]); parts.append(("X1+F1(X0)->X2'", w))
    # X4' = X3 ⊕ (F0(X2) ⊞ SK): var+key, output diff of the addition = X4' ⊕ X3
    w = lm(F0(X[2]), 0, Y[4] ^ X[3]); parts.append(("F0(X2)+SK", w))
    # X6' = X5 ⊞ (F1(X4) ⊕ SK)
    w = lm(X[5], F1(X[4]), Y[6]); parts.append(("X5+F1(X4)->X6'", w))
    # X0' = X7 ⊕ (F0(X6) ⊞ SK)
    w = lm(F0(X[6]), 0, Y[0] ^ X[7]); parts.append(("F0(X6)+SK", w))
    for name, w in parts:
        if w is None:
            raise ValueError(f"invalid transition at {name}")
    return sum(w for _, w in parts), parts


def check(trail_msb_first):
    states = [list(reversed(s)) for s in trail_msb_first]
    if not any(states[0]):
        raise ValueError("zero input difference")
    ws = []
    for r in range(len(states) - 1):
        w, _ = round_weight(states[r], states[r + 1])
        ws.append(w)
    return sum(ws), ws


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

if __name__ == "__main__":
    import random
    random.seed(1)
    for _ in range(3000):
        a, b, c = (random.randrange(256) for _ in range(3))
        if random.random() < .5:
            c = (a ^ b) ^ (random.randrange(256) & random.randrange(256) & random.randrange(256))
        if random.random() < .3:
            b = 0
        x, y = lm(a, b, c), lm_brute(a, b, c)
        assert (x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-9), (a, b, c, x, y)
    print("LM formula agrees with brute force on 3000 random (a,b,c)")
    trail = [[int(t, 16) for t in line.split()] for line in LIU10.splitlines()]
    tot, ws = check(trail)
    print("Liu 10R trail: per-round", ws, "total", tot)
