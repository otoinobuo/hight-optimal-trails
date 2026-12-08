#!/usr/bin/env python3
"""HIGHT-64 single-key XOR-differential trail SAT model (rounds only, no whitening).

State difference X[r][j] (byte j = ΔX_j, bit 0 = LSB), r = 0..R. Per round 4 additions:
  A0: X2' = X1 ⊞ F1(X0)            var+var (LM)
  A1: g   = F0(X2) ⊞ SK, X4' = X3⊕g var+key (LM with β=0)
  A2: X6' = X5 ⊞ F1(X4)            var+var
  A3: h   = F0(X6) ⊞ SK, X0' = X7⊕h var+key
  wires X1'=X0, X3'=X2, X5'=X4, X7'=X6 (aliased, no new variables).
Weight variables: 7 per addition (bits 0..6), w_i ⇐ not(a_i=b_i=c_i). Total ≤ k via one
sequential counter over all weight vars in round order + Matsui windows (Sun-Wang-Wang style),
copied in spirit from ~/speck-gen/speck_diff.py.

  hight_diff.py --rounds 10 --k 38 --bounds 0,0,0,3,8,11,15,19,26,30 [--solver cadical195]
  hight_diff.py --rounds 11 --k 44 --bounds ... --dump out.cnf [--cube 'r0:3,r1:8' | --prefix-eq 2:11]
"""
import argparse
import json
import os
import sys
import time

from pysat.formula import CNF, IDPool

F0R = (1, 2, 7)
F1R = (3, 4, 6)
NW = 7  # weight bits per 8-bit addition


class Model:
    def __init__(self, R):
        self.R = R
        self.pool = IDPool()
        self.cnf = CNF()
        X = [[[self.v(f"x0_{j}_{i}") for i in range(8)] for j in range(8)]]
        self.w = []          # w[r] = list of 28 weight vars
        self.wadd = []       # wadd[r][a] = 7 vars of addition a in round r
        for r in range(R):
            X.append(self.round(r, X[r]))
        self.X = X
        self.cnf.append([b for byte in X[0] for b in byte])  # nonzero input

    def v(self, name):
        return self.pool.id(name)

    def rotl(self, vec, s):  # (vec <<< s)_i = vec_{i-s}
        return [vec[(i - s) % 8] for i in range(8)]

    def xor_eq(self, lits, rhs_var):
        """XOR of lits equals rhs_var (all as variables)."""
        vs = list(lits) + [rhs_var]
        n = len(vs)
        for m in range(1 << n):
            if bin(m).count("1") % 2 == 1:  # forbid odd-parity assignments
                self.cnf.append([(-x if (m >> k) & 1 else x) for k, x in enumerate(vs)])

    def lin(self, src, rots, name):
        out = [self.v(f"{name}_{i}") for i in range(8)]
        for i in range(8):
            self.xor_eq([src[(i - s) % 8] for s in rots], out[i])
        return out

    def add(self, A, B, C, tag):
        """LM constraints for A ⊞ B -> C; B=None means zero difference (key addition)."""
        if B is None:
            # bit 0: a0 = c0
            self.cnf.extend([[-A[0], C[0]], [A[0], -C[0]]])
            for i in range(1, 8):
                # (a_{i-1}=0 ∧ c_{i-1}=0) → a_i = c_i
                p = [A[i - 1], C[i - 1]]
                self.cnf.extend([p + [-A[i], C[i]], p + [A[i], -C[i]]])
            ws = []
            for i in range(NW):
                wi = self.v(f"w{tag}_{i}")
                self.cnf.extend([[-A[i], wi], [-C[i], wi]])
                ws.append(wi)
            return ws
        self.xor_eq([A[0], B[0]], C[0])
        for i in range(1, 8):
            prev = (A[i - 1], B[i - 1], C[i - 1])
            cur = (A[i], B[i], C[i])
            for e in (0, 1):
                for bits in range(8):
                    ai, bi, ci = (bits >> 2) & 1, (bits >> 1) & 1, bits & 1
                    if (ai ^ bi ^ ci ^ e) == 1:
                        lits = [(-x if e else x) for x in prev]
                        lits += [(-x if t else x) for x, t in zip(cur, (ai, bi, ci))]
                        self.cnf.append(lits)
        ws = []
        for i in range(NW):
            wi = self.v(f"w{tag}_{i}")
            a_, b_, c_ = A[i], B[i], C[i]
            self.cnf.extend([[-a_, b_, wi], [a_, -b_, wi], [-a_, c_, wi], [a_, -c_, wi]])
            ws.append(wi)
        return ws

    def round(self, r, X):
        N = [None] * 8
        N[1], N[3], N[5], N[7] = X[0], X[2], X[4], X[6]
        N[2] = [self.v(f"x{r+1}_2_{i}") for i in range(8)]
        N[4] = [self.v(f"x{r+1}_4_{i}") for i in range(8)]
        N[6] = [self.v(f"x{r+1}_6_{i}") for i in range(8)]
        N[0] = [self.v(f"x{r+1}_0_{i}") for i in range(8)]
        f1a = self.lin(X[0], F1R, f"f1a{r}")
        f0b = self.lin(X[2], F0R, f"f0b{r}")
        f1c = self.lin(X[4], F1R, f"f1c{r}")
        f0d = self.lin(X[6], F0R, f"f0d{r}")
        g = [self.v(f"g{r}_{i}") for i in range(8)]
        h = [self.v(f"h{r}_{i}") for i in range(8)]
        wa = [
            self.add(X[1], f1a, N[2], f"{r}_0"),
            self.add(f0b, None, g, f"{r}_1"),
            self.add(X[5], f1c, N[6], f"{r}_2"),
            self.add(f0d, None, h, f"{r}_3"),
        ]
        for i in range(8):
            self.xor_eq([X[3][i], g[i]], N[4][i])
            self.xor_eq([X[7][i], h[i]], N[0][i])
        self.wadd.append(wa)
        self.w.append([x for ws in wa for x in ws])
        return N

    # ---- cardinality --------------------------------------------------
    def constrain(self, k, bounds):
        R = self.R
        xs = [w for ws in self.w for w in ws]
        N, K = len(xs), k + 1
        self.K = K
        T = self.v("TRUE")
        self.cnf.append([T])
        c = [[None] * (K + 1) for _ in range(N + 1)]
        lit = lambda i, j: T if j <= 0 else (-T if i == 0 or j > i else c[i][j])
        self.lit = lit
        for i in range(1, N + 1):
            xi = xs[i - 1]
            for j in range(1, min(i, K) + 1):
                c[i][j] = self.v(f"c{i}_{j}")
                p, q, z = lit(i - 1, j), lit(i - 1, j - 1), c[i][j]
                self.cnf.extend([[-p, z], [-xi, -q, z], [-z, p, xi], [-z, p, q]])
        b = [0]
        for ws in self.w:
            b.append(b[-1] + len(ws))
        self.b = b
        if N >= K:
            self.cnf.append([-c[N][K]])
        for s in range(R):
            for e in range(s, R):
                if s == 0 and e == R - 1:
                    continue
                pre, post = s, R - 1 - e
                if pre >= len(bounds) or post >= len(bounds):
                    continue
                m = k - bounds[pre] - bounds[post]
                if m < 0:
                    self.cnf.append([])
                    return
                lo, hi = b[s], b[e + 1]
                for j in range(0, K):
                    t = j + m + 1
                    if t > K or t > hi:
                        break
                    self.cnf.append([-lit(hi, t), lit(lo, j + 1)])

    def prefix_eq(self, rounds, t):
        """Clauses: weight of the first `rounds` rounds equals t (exactly)."""
        i = self.b[rounds]
        cl = []
        if t >= 1:
            cl.append([self.lit(i, t)])
        if t + 1 <= min(i, self.K):
            cl.append([-self.lit(i, t + 1)])
        elif t + 1 > i:
            pass
        return cl

    def window_le(self, s, e, m):
        """weight of rounds s..e (0-based inclusive) ≤ m"""
        lo, hi = self.b[s], self.b[e + 1]
        cl = []
        for j in range(0, self.K):
            t = j + m + 1
            if t > self.K or t > hi:
                break
            cl.append([-self.lit(hi, t), self.lit(lo, j + 1)])
        return cl

    def fix_input(self, bytes_msb_first):
        vals = list(reversed(bytes_msb_first))
        cl = []
        for j in range(8):
            for i in range(8):
                x = self.X[0][j][i]
                cl.append([x if (vals[j] >> i) & 1 else -x])
        return cl

    def decode(self, model):
        pos = set(l for l in model if l > 0)
        val = lambda vec: sum(1 << i for i, x in enumerate(vec) if x in pos)
        return [[val(self.X[r][j]) for j in range(7, -1, -1)] for r in range(self.R + 1)]


def parse_bounds(s):
    known = [int(t) for t in s.split(",") if t != ""]
    if known and known[0] != 0:
        known = [0] + known
    return known or [0]


def run_kissat(clauses, nv, tag, workdir, timeout=None, extra=()):
    import subprocess
    path = os.path.join(workdir, f"{tag}.cnf")
    f = CNF(from_clauses=clauses)
    f.nv = max(f.nv, nv)
    f.to_file(path)
    cmd = [os.environ.get("KISSAT", os.path.expanduser("~/kissat/build/kissat")), "-q"] + list(extra) + [path]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    dt = time.time() - t0
    model = []
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            model += [int(t) for t in line[2:].split() if t != "0"]
    os.remove(path)
    return p.returncode, dt, model


def solve(R, k, bounds, solver, extra_clauses=(), workdir=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work")):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from trailcheck import check
    t0 = time.time()
    m = Model(R)
    m.constrain(k, bounds)
    cls = m.cnf.clauses + [list(c) for c in extra_clauses]
    tgen = time.time() - t0
    if solver == "kissat":
        rc, dt, model = run_kissat(cls, m.cnf.nv, f"tmp_R{R}_k{k}_{os.getpid()}", workdir)
        ok = rc == 10
        if rc not in (10, 20):
            raise RuntimeError(f"kissat rc={rc}")
    else:
        from pysat.solvers import Solver
        with Solver(name=solver, bootstrap_with=cls) as s:
            t1 = time.time()
            ok = s.solve()
            dt = time.time() - t1
            model = s.get_model() if ok else None
    res = {"R": R, "k": k, "sat": ok, "gen_s": round(tgen, 2), "solve_s": round(dt, 2),
           "vars": m.cnf.nv, "clauses": len(cls)}
    if ok:
        trail = m.decode(model)
        w, ws = check(trail)
        res.update({"checker_weight": w, "per_round": ws,
                    "trail": [" ".join(f"{b:x}" for b in s) for s in trail]})
        assert w <= k
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--bounds", default="0", help="optimal weights B0,B1,..(B0=0)")
    ap.add_argument("--solver", default="cadical195")
    ap.add_argument("--fix-input", default="", help="8 hex bytes ΔX7..ΔX0, comma/space sep")
    ap.add_argument("--dump", help="write DIMACS here instead of solving")
    ap.add_argument("--prefix-eq", action="append", default=[], help="ROUNDS:T weight of first ROUNDS rounds = T")
    a = ap.parse_args()
    bounds = parse_bounds(a.bounds)
    m = Model(a.rounds)
    m.constrain(a.k, bounds)
    extra = []
    if a.fix_input:
        extra += m.fix_input([int(t, 16) for t in a.fix_input.replace(",", " ").split()])
    for pe in a.prefix_eq:
        rr, t = (int(x) for x in pe.split(":"))
        extra += m.prefix_eq(rr, t)
    if a.dump:
        f = CNF(from_clauses=m.cnf.clauses + extra)
        f.nv = max(f.nv, m.cnf.nv)
        f.to_file(a.dump)
        print(json.dumps({"dump": a.dump, "vars": f.nv, "clauses": len(f.clauses)}))
        return
    print(json.dumps(solve(a.rounds, a.k, bounds, a.solver, extra)), flush=True)


if __name__ == "__main__":
    main()
