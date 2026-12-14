# Optimal differential characteristics of HIGHT up to twelve rounds

Artifact for the preprint *Optimal differential characteristics of the block cipher HIGHT up to
twelve rounds* (Nobuo Otoi, ba-cybersecurity.com, version 2, 14 December 2026; version 1, 9 December 2026).
Summary page: https://ba-cybersecurity.com/research/hight-optimal-trails/ · Preprint, artifact and proofs (latest version): https://doi.org/10.5281/zenodo.24987291

Single-key XOR-differential characteristics of HIGHT-64 in the standard Markov model of modular
addition (Lipmaa–Moriai weights), the model of Liu et al. (IEEE TIT 2021) and Xu (2022).

| Rounds | Optimal weight | Evidence |
|---|---|---|
| 1–10 | 0,0,3,8,11,15,19,26,30,38 | one unsatisfiable instance at w−1 each, DRAT proof checked by drat-trim (`cnf/cert/`); the proofs for 3–10 rounds are in the Zenodo record (`proofs/cert3to10/`) |
| 11 | 45 | 290 unsatisfiable leaves at k=44, all DRAT proofs checked; three characteristics of weight 45 (`trails/k45_sat.trail`) |
| 12 | 53 | 2777 unsatisfiable leaves at k=52, all DRAT proofs checked (1147 CPU h solving with proof logging, 887 CPU h drat-trim, 5.9 TiB of proofs); characteristic of weight 53 from Liu et al. Table 9 (`trails/liu12_table9.trail`) |

## Layout

- `hight-optimal-trails-v2.pdf` — the preprint, version 2 (`hight-optimal-trails-v1.pdf`: version 1).
- `scripts/` — `hight.py` (reference cipher, reproduces the 15 Crypto++ vectors), `trailcheck.py`
  (independent checker), `hight_diff.py` (CNF generator), `make_cubes.py`, `make_subcubes3.py`,
  `make_split.py` (cube generators), `check_cover.py`, `check_cover11.py`, `tree12.py`
  (coverage on the cube descriptions), `run_cube3.sh`, `run_cube5.sh` (solve with proof and check),
  `run_cert_keep.sh` (version 2: solve a 3–10 round instance again, check the proof, keep it
  compressed with zstd), `search.py`, `decode_out.py`.
- `results.tsv` — one row per run: time, instance, verdict, `cnf_sha`, kissat time, memory, time
  limit, and for proof runs `proof_sha`, proof size (MiB), drat-trim time. `UNSAT_VERIFIED` means
  drat-trim printed `s VERIFIED`. Rows are never edited; corrections are appended (the 3–10 round
  rows were first misparsed as `UNSAT_DRAT_FAIL` and corrected by appended rows).
- `cnf/*/manifest.tsv` — every instance: name, cube description (JSON prefix-weight ranges), SHA-256.
  `cubes11_k44` + `sub11` = eleven-round lower bound; `cubes12_k52` + `sub12` + `split12` =
  twelve-round lower bound; `*_k45` = the eleven-round search at k=45 that found the weight-45
  characteristics. `cnf/cert/` = the 3–10 round instances.
- `coverage/` — `regen.py` regenerates every CNF from the generator and its description and compares
  its SHA-256 with the manifests (all 3691 match); `taut.py` builds the formula base ∧ ¬cube for all
  leaves, which must be unsatisfiable; `taut_r11.cnf`, `taut_r12.cnf` with their DRAT proofs
  (`s VERIFIED`).
- `checks/encoding/` — exhaustive checks of the clauses for one addition (all 2^24 triples), the
  linear layers, random characteristics of 1–4 rounds, counter and windows (`REPORT.md`).
- `checks/markov/` — exact counting showing that the Markov model is not exact for two
  consecutive additions, and 2^24-sample measurements of two-round windows of the reported
  characteristics (`emp.log`).
- `trails/` — characteristics, one state per line or per record, bytes ΔX7..ΔX0 in hex.
- `proofs/cert3to10/` (version 2) — `results_keep.tsv`, one row per 3–10 round instance: verdict,
  drat-trim result, SHA-256 of the CNF and of the proof, kissat and drat-trim time, whether the
  proof has the same SHA-256 as in the first run of 2 December (`same_as_1202`: all eight do),
  SHA-256 of the compressed proof; and the drat-trim logs. `proof_MB` and `zst_MB` are `du -m`
  (rounded up); the times in the preprint's table are those of the first run in `results.tsv`. The proofs themselves (`*.drat.zst`, 7.5 GiB raw,
  2.6 GiB compressed, with `SHA256SUMS`) are in the Zenodo record only. To check one:
  `zstd -dc cert_r10_k37.drat.zst > p.drat && drat-trim cnf/cert/cert_r10_k37.cnf p.drat`.

## Reproduce

Python 3 with `python-sat` (pysat) for the generator; kissat 4.0.4 and drat-trim for solving.

```
python3 scripts/tree12.py UNSAT          # twelve-round tree closed on solver results
python3 scripts/tree12.py UNSAT_VERIFIED # same, counting only checked proofs (CLOSED_OK since version 2)
python3 scripts/check_cover11.py results.tsv UNSAT_VERIFIED  # eleven rounds, checked proofs only
python3 coverage/regen.py                # regenerate all CNFs, compare SHA-256
python3 coverage/taut.py                 # coverage formulas (then: kissat + drat-trim)
```

To re-check a leaf, regenerate its CNF (`regen.py` shows how) and run `scripts/run_cube3.sh CNF LIMIT`.
The run scripts hard-code the solver paths (`KIS`, `DT`) and the working directory of the original host; edit them before use. The CNF files of the 11- and 12-round leaves (only the 3–10 round CNFs are in `cnf/cert/`) and their proofs (several terabytes) are not shipped.

## Versions

- kissat 4.0.4, commit 8af8e56f174b778aef3aa45af9f739b2a5f492c2, binary sha256
  c24b795d9950657085803136f35cef920b6ca73e803cd42208ee4daa17592c48
- drat-trim binary sha256 92bf19b6e2173516cb6f42fa097e69e7ec5ee12085638b7594ec1f6a12f6aede
- zstd 1.5.7 (`-19`) for the compressed proofs of version 2.
- Host: AMD Ryzen 9 9900X, Ubuntu 26.04.

## Use of AI

An AI coding assistant wrote the scripts, ran the computations and drafted the preprint; the author
chose the problem and the claims and checked the results.
