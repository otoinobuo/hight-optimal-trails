#!/usr/bin/env python3
"""HIGHT-64/128 reference implementation written from the CHES 2006 spec (Hong et al.).
Byte index convention: X[0..7], P = P7..P0, MK = MK15..MK0.
"""
M8 = 0xFF
rol = lambda x, s: ((x << s) | (x >> (8 - s))) & M8
F0 = lambda x: rol(x, 1) ^ rol(x, 2) ^ rol(x, 7)
F1 = lambda x: rol(x, 3) ^ rol(x, 4) ^ rol(x, 6)
add = lambda a, b: (a + b) & M8


def deltas():
    s = [0, 1, 0, 1, 1, 0, 1]
    while len(s) < 128 + 6:
        i = len(s) - 6
        s.append(s[i + 2] ^ s[i - 1])
    # delta_i = s_{i+6} ... s_i  (s_{i+6} is the MSB)
    return [sum(s[i + t] << t for t in range(7)) for i in range(128)]


def key_schedule(MK):  # MK[0..15]
    WK = [MK[i + 12] for i in range(4)] + [MK[i - 4] for i in range(4, 8)]
    d = deltas()
    SK = [0] * 128
    for i in range(8):
        for j in range(8):
            SK[16 * i + j] = add(MK[(j - i) % 8], d[16 * i + j])
        for j in range(8):
            SK[16 * i + j + 8] = add(MK[((j - i) % 8) + 8], d[16 * i + j + 8])
    return WK, SK


def round_fn(X, sk, last=False):
    """One round; sk = (SK_{4i}, SK_{4i+1}, SK_{4i+2}, SK_{4i+3})."""
    n2 = add(X[1], F1(X[0]) ^ sk[0])
    n4 = X[3] ^ add(F0(X[2]), sk[1])
    n6 = add(X[5], F1(X[4]) ^ sk[2])
    n0 = X[7] ^ add(F0(X[6]), sk[3])
    if last:
        return [X[0], n2, X[2], n4, X[4], n6, X[6], n0]
    return [n0, X[0], n2, X[2], n4, X[4], n6, X[6]]


def encrypt(P, MK, rounds=32):
    WK, SK = key_schedule(MK)
    X = [add(P[0], WK[0]), P[1], P[2] ^ WK[1], P[3], add(P[4], WK[2]), P[5], P[6] ^ WK[3], P[7]]
    for i in range(rounds):
        X = round_fn(X, SK[4 * i:4 * i + 4], last=(i == rounds - 1))
    return [add(X[0], WK[4]), X[1], X[2] ^ WK[5], X[3], add(X[4], WK[6]), X[5], X[6] ^ WK[7], X[7]]


def _hx(s):
    return [int(t, 16) for t in s.split()]


def selftest(path=None):
    ok = 0
    # CHES 2006 paper (Appendix) vectors, written MSB-byte first (P7..P0, MK15..MK0, C7..C0)
    paper = [
        ("00 11 22 33 44 55 66 77 88 99 aa bb cc dd ee ff", "00 00 00 00 00 00 00 00", "00 f4 18 ae d9 4f 03 f2"),
        ("ff ee dd cc bb aa 99 88 77 66 55 44 33 22 11 00", "00 11 22 33 44 55 66 77", "23 ce 9f 72 e5 43 e6 d8"),
        ("00 01 02 03 04 05 06 07 08 09 0a 0b 0c 0d 0e 0f", "01 23 45 67 89 ab cd ef", "7a 6f b2 a2 8d 0f a1 7a"),
        ("28 db c3 bc 49 ff d8 7d cf a5 09 b1 1d 42 2b e7", "b4 1e 6b e2 eb a8 4a 14", "cc 04 7a 75 20 9c 1f c6"),
    ]
    res = {}
    for name, rev in (("as-written(index0=first)", False), ("reversed(index0=last)", True)):
        f = (lambda v: v[::-1]) if rev else (lambda v: v)
        res[name] = [f(encrypt(f(_hx(p)), f(_hx(k)))) == _hx(c) for k, p, c in paper]
    print("paper vectors (from memory of CHES'06 appendix):", res)
    if path:
        vecs, cur, mode = [], {}, None
        for line in open(path):
            if ":" in line:
                k, v = line.split(":", 1)
                cur[k.strip()] = v.strip()
                if k.strip() == "Name":
                    mode = v.strip()
                if k.strip() == "Test":
                    cur["mode"] = mode
                    try:
                        if mode == "HIGHT/ECB" and len(_hx(cur["Plaintext"])) == 8 and len(_hx(cur["Key"])) == 16 and len(_hx(cur["Ciphertext"])) == 8:
                            vecs.append(cur)
                    except Exception:
                        pass
                    cur = {}
        for name, rev in (("as-written", False), ("reversed", True)):
            f = (lambda v: v[::-1]) if rev else (lambda v: v)
            good = sum(f(encrypt(f(_hx(v["Plaintext"])), f(_hx(v["Key"])))) == _hx(v["Ciphertext"]) for v in vecs)
            print(f"Crypto++ KISA vectors {name}: {good}/{len(vecs)}")


if __name__ == "__main__":
    import sys
    selftest(sys.argv[1] if len(sys.argv) > 1 else None)
