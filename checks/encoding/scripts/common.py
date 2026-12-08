import os, sys, hashlib, platform, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (os.path.join(ROOT, "lib"), os.path.join(ROOT, "src")):
    if os.path.isdir(p):
        sys.path.insert(0, p)
# Correct Matsui bounds B0..B11 as actually used by the campaign (cnf header: bounds=[0, 0, 0, 3, 8, 11, 15, 19, 26, 30, 38, 45])
BOUNDS = [0, 0, 0, 3, 8, 11, 15, 19, 26, 30, 38, 45]
# literal list from the task text (one zero short -> misaligned by one round)
BOUNDS_TASK_LITERAL = [0, 0, 3, 8, 11, 15, 19, 26, 30, 38, 45]


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def banner(name):
    import hight_diff
    print(f"== {name} ==", flush=True)
    print("host", platform.node(), "python", sys.version.split()[0], "started", time.strftime("%Y-%m-%d %H:%M:%S"), flush=True)
    print("hight_diff.py sha256", sha256(hight_diff.__file__), hight_diff.__file__, flush=True)
    return time.time()


def bare_model(Model):
    """A Model instance without building any rounds (so that individual clause builders can be called)."""
    from pysat.formula import CNF, IDPool
    m = Model.__new__(Model)
    m.R = 0
    m.pool = IDPool()
    m.cnf = CNF()
    m.w = []
    m.wadd = []
    return m


def lm_vec(a, b, c):
    """Lipmaa-Moriai (2001), Thm 2, n=8, written from the paper, numpy-vectorised.
    returns (valid, weight): valid iff eq(a<<1,b<<1,c<<1) & (a^b^c^(b<<1)) == 0 ; weight = HW(~eq(a,b,c) & 0x7f)."""
    import numpy as np
    M = 0xFF
    a = a.astype(np.int64); b = b.astype(np.int64); c = c.astype(np.int64)
    def eq(x, y, z):
        return ((~x) ^ y) & ((~x) ^ z) & M
    sh = lambda v: (v << 1) & M
    valid = (eq(sh(a), sh(b), sh(c)) & (a ^ b ^ c ^ sh(b)) & M) == 0
    t = (~eq(a, b, c)) & 0x7F
    w = np.zeros_like(t)
    for i in range(7):
        w += (t >> i) & 1
    return valid, w


def lm_scalar(a, b, c):
    """scalar LM (own copy, from the paper): (weight or None)"""
    M = 0xFF
    eq = lambda x, y, z: ((~x) ^ y) & ((~x) ^ z) & M
    sh = lambda v: (v << 1) & M
    if eq(sh(a), sh(b), sh(c)) & (a ^ b ^ c ^ sh(b)) & M:
        return None
    return bin((~eq(a, b, c)) & 0x7F).count("1")
