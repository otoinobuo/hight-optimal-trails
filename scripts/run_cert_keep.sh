#!/bin/bash
# run_cert_keep.sh NAME  (v2, 2026-12-14) -- same kissat call as run_cube.sh (kissat -q CNF PROOF, 4 GB AS cap, nice 10),
# but the binary DRAT proof is KEPT: drat-trim check, sha256 of the raw proof (compare with the 12/02 row),
# zstd -19 compress + test, sha256 of the .zst, then remove the raw proof. Output in keep/cert3to10/.
set -u
D=~/exp_runs/hight-20261202; cd "$D"
KIS=~/kissat/build/kissat; DT=~/explore/aradi/shifted/tools/drat-trim
N=$1; CNF=cnf/cert/$N.cnf; K=keep/cert3to10; P=$K/$N.drat
CSHA=$(sha256sum "$CNF" | cut -d" " -f1)
prlimit --as=$((4*1024*1024*1024)) -- nice -n 10 /usr/bin/time -v -o $K/$N.time $KIS -q "$CNF" "$P" > $K/$N.out 2>&1
ST=$(grep -m1 "^s " $K/$N.out | awk '{print $2}')
PSHA=$(sha256sum "$P" | cut -d" " -f1); PMB=$(du -m "$P" | cut -f1)
OLD=$(grep -P "\t$N\tUNSAT_VERIFIED\t" results.tsv | tail -1 | grep -o "proof_sha=[0-9a-f]*" | cut -d= -f2)
/usr/bin/time -v -o $K/$N.dt.time prlimit --as=$((16*1024*1024*1024)) -- nice -n 10 $DT "$CNF" "$P" -t 36000 > $K/$N.drattrim 2>&1
DST=$(tr '\r' '\n' < $K/$N.drattrim | grep -m1 -E "^s (VERIFIED|NOT VERIFIED)" | cut -c3-)
nice -n 10 zstd -q -19 -T6 "$P" -o "$P.zst" && zstd -q -t "$P.zst" && ZOK=ok || ZOK=FAIL
ZSHA=$(sha256sum "$P.zst" | cut -d" " -f1); ZMB=$(du -m "$P.zst" | cut -f1)
[ "$ZOK" = ok ] && rm -f "$P"
cp -n "$CNF" $K/
UT=$(awk -F": " "/User time/{print \$2}" $K/$N.time); DUT=$(awk -F": " "/User time/{print \$2}" $K/$N.dt.time)
SAME=$([ "$PSHA" = "$OLD" ] && echo same_as_1202 || echo differs_from_1202)
printf "%s\t%s\t%s\tdrat=%s\tcnf_sha=%s\tkissat_s=%s\tproof_sha=%s\tproof_MB=%s\t%s\tdrat_s=%s\tzst=%s\tzst_sha=%s\tzst_MB=%s\n" \
  "$(date +%FT%T)" "$N" "$ST" "${DST:-DRAT_FAIL}" "$CSHA" "$UT" "$PSHA" "$PMB" "$SAME" "$DUT" "$ZOK" "$ZSHA" "$ZMB" >> $K/results_keep.tsv
