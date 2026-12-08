# HIGHT-64 differential SAT model: encoding soundness checks

Date: 2026-12-09. Host: Ryzen (`ryzen`, Linux, Python 3.14.4, python-sat 1.9.dev20 with cadical195, numpy 2.5.5), run in
`~/exp_runs/hight-encoding-check-20261209/` (own venv; nothing in `~/exp_runs/hight-20261202/` was written; files were only read/copied).
Each process ran under `nice -n 15`, single thread, well under 1 GB. Raw logs: `logs/`. Scripts: `scripts/` (copies of the files that were run).

Files under test (sha256, identical on Ryzen `~/exp_runs/hight-20261202/scripts/` and `~/work/hight-trails/scripts/`):

| file | sha256 |
|---|---|
| hight_diff.py (model, `Model.add`, `Model.lin`, `Model.constrain`) | 919d890c4eb0641378e0e11605a08c7036587921ee8969dc3e7e6aed333f3c6f |
| trailcheck.py (independent LM checker) | afcde83b6cfe5748feb5325f4dba0a5b485d013a0d3d19f5f10b552d81bfb5b3 |
| hight.py (reference cipher) | 6253918b76fd17cd5579f1815ded543429ce5abaa4f6e7922629e6909432638f |

No encoding code was re-implemented: all checks call the model's own `Model.add`, `Model.lin`, `Model.round`, `Model.constrain`
(on a bare `Model` instance, or `Model(R)`). Only the reference side (LM formula, brute force, round semantics) is separate code.
The task text lists the bounds as `0,0,3,8,...`; the campaign CNFs use `[0,0,0,3,8,11,15,19,26,30,38,45]` (B0..B11, see cnf header
"bounds=[0, 0, 0, 3, 8, 11, 15, 19, 26, 30, 38, 45]"). Checks use the campaign list; the shorter list is discussed under check 4.

**Overall: all checks pass, 0 failures.**

## Check 1: addition encoding (`check1_addition.py`, log `logs/check1_addition.log`, 15 s)

Model.add var+var: 88 clauses, 7 weight vars (bits 0..6); var+key (B=None): 30 clauses, 7 weight vars.

* (a) Brute force: for all 2^16 (alpha,beta) and all 2^16 (x,y): `count[a,b,c] = #{(x,y): ((x^a)+(y^b)) ^ (x+y) = c}` mod 2^8, i.e. the exact
  differential table for all 2^24 triples (total count 2^32 verified).
* (b) LM (own implementation of the Lipmaa-Moriai theorem: valid iff `eq(a<<1,b<<1,c<<1) & (a^b^c^(b<<1)) = 0`, weight `HW(~eq(a,b,c) & 0x7f)`)
  vs brute force on all 2^24 triples: 3,294,172 possible / 13,483,044 impossible; possibility mismatches 0; `count != 2^(16-w)` mismatches 0
  (so brute-force probability equals 2^-weight for every possible triple, not only for a sample).
* (c) `trailcheck.lm` (the checker used for published trails) vs LM/brute force on all 2^24 triples: 0 mismatches.
* (d) The clauses of `Model.add` (var+var) evaluated on **all 2^24** difference triples (vectorised, numpy, no solver):
  a triple is satisfiable iff every weight-free clause holds; the minimum number of true weight vars is the number of weight vars forced by
  a clause whose other literals are all false. This is exact because (asserted in code) every weight var occurs only positively and
  alone in its clauses, so all non-forced weight vars can be set to 0 independently. Result: SAT iff LM-possible (0 mismatches),
  min weight = LM weight (0), SAT iff brute-force count > 0 (0), brute-force count = 2^(16 - min weight) (0).
* (e) Same for var+key (B=None, beta=0) on all 2^16 (alpha,gamma): 9,232 possible pairs, 0 mismatches against LM and against brute force
  with beta = 0 (y plays the key, 2^16 (x,y) pairs).
* (f) Locality, structural: for every clause the set of bit positions of A/B/C variables it touches is within {i-1,i} (width <= 1);
  spans found: (0,0),(0,1),(1,1),(1,2),...,(6,7). Every weight clause touches only bit i of A/B/C and w_i, each w_i appears positively and
  alone. Hence the encoding is a conjunction of per-bit-position constraints chained over adjacent positions, plus independent weight
  definitions. Because (d),(e) enumerate every difference triple with the actual clauses, the locality argument is not needed for the
  proof; it is reported as an explanation of why the clause sets are small and exact.
* (g) Real solver (pysat cadical195) on the same clauses: 200,000 random var+var triples (100,000 uniform + 100,000 drawn from real
  (x,y) pairs, 119,702 possible), and all 65,536 var+key pairs: SAT iff LM-possible; the number of weight vars that cannot be false
  (solver, UNSAT under assumption `-w_i`) equals the LM weight; with all other weight vars set to 0 it is SAT. Failures 0.

The weight counted is bits 0..6 only (bit 7 is not weighted), consistent with LM for n = 8.

## Check 2: linear layers (`check2_linear.py`, `logs/check2_linear.log`)

* F0R=(1,2,7), F1R=(3,4,6) reproduce `hight.F0/F1` on all 256 inputs (0 mismatches).
* `Model.lin` clauses: for all 256 inputs the output is functionally determined (flipping any output bit is UNSAT) and equals `hight.F0/F1` (0 mismatches).
* Linearity: `F(a)^F(b) == Model.lin(a^b)` for all 65,536 pairs, both F0 and F1 (0 mismatches).
* Wiring in `Model(1)`: difference d (255 values) placed on X0 / X2 / X4 / X6 gives round variables f1a/f0b/f1c/f0d equal to F1/F0/F1/F0(d) (0 mismatches).

## Check 3: round structure (`check3_rounds.py`, `logs/check3_rounds.log`, 84 s)

* (A) 300,000 random (state, round keys, input difference) through the reference `hight.round_fn`: the actual output difference is always accepted
  by `trailcheck.round_weight` (all four LM transitions possible, wires consistent): 0 rejections.
* (B) Empirical probability: 50 characteristics (25 with R=1, 25 with R=2, weight <= 8), 2^18 random plaintexts/round keys each through `hight.round_fn`:
  measured frequency matches 2^-weight, worst |z| = 1.91, none above 5.
* (C) Random valid characteristics produced by forward propagation with random valid output differences per addition (own LM tables; half uniform choice,
  half chosen with probability proportional to 2^-w), weight from `trailcheck.check`; `Model(R).constrain(k, BOUNDS)` with all state difference bits fixed:
  SAT at k = weight (decoded model equals the trail) and UNSAT at k = weight-1.
  R=1: 10,000 trails (weights 0..28, 29 distinct); R=2: 10,000 (weights 0..51); bonus R=3: 2,000 (6..74); R=4: 2,000 (13..98). Failures 0.
  A separate Model/solver is built per (R,k) with the model's own counter and windows (B0..B11 campaign list).
* (D) Negative/mixed: per R the same number of perturbed trails (1-3 random bit flips in a state, half in the last state): model SAT with k = 28R
  iff `trailcheck.check` accepts (R=1: 1,895 valid / 8,105 invalid; R=2: 2,103 / 7,897; R=3: 453 / 1,547; R=4: 475 / 1,525); for the accepted ones also the
  k = w SAT / k = w-1 UNSAT test. Disagreements 0.

## Check 4: counter and Matsui windows

4a. `check4_published.py` (`logs/check4_published.log`): full `Model(R)` + `constrain(k, bounds)` with the campaign bounds, trail fixed.

| trail | R | trailcheck weight / per round | k = w | k = w-1 |
|---|---|---|---|---|
| k45_c_01_09 | 11 | 45 / 1,8,2,3,0,3,4,9,3,7,5 | SAT | UNSAT |
| k45_c_01_10 | 11 | 45 / 1,9,1,5,0,4,1,10,1,11,2 | SAT | UNSAT |
| k45_c_03_09 | 11 | 45 / 3,6,2,4,1,2,3,8,5,6,5 | SAT | UNSAT |
| ub11_k47 (extra) | 11 | 46 / 6,10,1,8,2,3,0,4,2,8,2 | SAT | UNSAT |
| Liu 12-round (table 9) | 12 | 53 / 3,8,4,1,5,3,2,3,8,5,6,5 | SAT | UNSAT |

The 12-round trail was reconstructed completely: states 0..10 are the `LIU10` array in `trailcheck.py` and the two rows dropped earlier
(`e8 0 bc f8 1 0 0 2`, `0 b6 f8 1 0 90 2 e8`) from `data/STATE-ryzen.md` ("訂正"); trailcheck gives exactly the per-round weights 3,8,4,1,5,3,2,3,8,5,6,5 = 53.
So the windows (bounds up to B11 = 45) do not cut these trails at their optimum weight.

**Suspicious item for the record**: with the bounds list exactly as written in the task text (`0,0,3,8,11,15,19,26,30,38,45`, one zero short, so every
B_i is shifted by one round) all five trails become UNSAT at k = w (see second block of the log): that list would be unsound. The campaign CNF headers
show the correct list `[0,0,0,3,8,11,15,19,26,30,38,45]`, which passes. (Note `parse_bounds` only prepends 0 if the first entry is non-zero.)

4b. `check_counter.py` (`logs/check_counter.log`, 2.7 s): `Model.constrain` run unchanged on a bare model with free weight variables.
(i) single counter, n = 1..12, k = 0..n+1 (102 configurations, 106,494 assignments): SAT iff popcount <= k, 0 failures.
(ii) windows: 600 random configurations (2..6 groups of 1..4 vars, n <= 12, random bound lists incl. prefixes of the real list, random k; 713,184 assignments, all 2^n each):
SAT iff popcount <= k and every window [s,e] (not the full range, with pre/post inside the bounds list) has weight <= k - B[pre] - B[post]; m < 0 gives UNSAT. 0 failures.

## Check 5: do the checks have teeth? (`check_mutation.py`, `logs/check_mutation.log`, informational)

Single-clause mutants of the real clause sets, evaluated by the same exhaustive evaluators: every literal negation of `Model.add` is detected
(var+var 88/88, var+key 30/30); clause deletions are detected for 82/88 (var+var) and 28/30 (var+key). The undetected deletions are logically
redundant clauses (e.g. var+var idx 8..11 are the "previous bits all 1" clauses at bit 1, vacuous because bit 0 forces a0^b0=c0; idx 61,63 and var+key idx 16,17 duplicate
the effect of the bit-0 parity clauses). Counter: only 21/74 (single counter n=6,k=3) and 39/178 (3 groups of 3 with windows) deletions are detected, as expected for a
Tseitin-style counter whose reverse-direction clauses are semantically redundant for plain satisfiability.

## Scope / not covered

* Only the model's own claim is tested: LM model of mod-2^8 addition, single key, independent uniformly random round keys (Markov assumption), no whitening, last-round
  no-rotation ignored, difference-only (no value/key-schedule constraints). Real-key effects (key schedule dependencies, linear hulls, clustering) are out of scope.
* The Matsui bound values B_i are not re-proved here; checks only show that the window clause generator implements `weight(window) <= k - B[pre] - B[post]`
  correctly and does not cut the known optimal trails. The optimality of B3..B11 is the DRAT-certified result of the campaign itself.
* Cube/prefix-eq clauses (`prefix_eq`, `window_le`, make_cubes scripts) are not tested here.
