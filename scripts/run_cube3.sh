#!/bin/bash
# run_cube3.sh CNF TIMEOUT_S  -- proof run (copy of run_cube.sh "proof" mode, used from 12/02 23:xx):
#  * work files in runs_p/ (runs/ holds the non-proof runs' locks)
#  * drat-trim status parsed after stripping \r (drat-trim prints "\rs VERIFIED"; run_cube.sh missed it)
#  * memory gate: drat-trim starts only when MemAvailable > 1.8 x proof size + 3 GB (cap 20 GB AS)
set -u
D=~/exp_runs/hight-20261202; cd "$D"; mkdir -p runs_p
KIS=~/kissat/build/kissat; DT=~/explore/aradi/shifted/tools/drat-trim
CNF=$1; T=$2; NAME=$(basename "$CNF" .cnf); R=runs_p/$NAME
mkdir $R.lock 2>/dev/null || exit 0
P=$R.drat; START=$(date +%FT%T)
CSHA=$(sha256sum "$CNF" | cut -d" " -f1)
prlimit --as=$((4*1024*1024*1024)) -- nice -n 10 /usr/bin/time -v -o $R.time \
  timeout "$T" $KIS -q "$CNF" $P > $R.out 2>&1
RC=$?
ST=$(grep -m1 "^s " $R.out | awk "{print \$2}"); [ -z "$ST" ] && ST="UNKNOWN(rc=$RC)"
UT=$(awk -F": " "/User time/{print \$2}" $R.time); RSS=$(awk -F": " "/Maximum resident/{print \$2}" $R.time)
EXTRA=""
if [ -f "$P" ]; then
  PSHA=$(sha256sum "$P" | cut -d" " -f1); PMB=$(du -m "$P" | cut -f1)
  if [ "$ST" = UNSATISFIABLE ]; then
    NEED=$(( PMB*18/10 + 3072 ))
    while [ $(awk "/MemAvailable/{print int(\$2/1024)}" /proc/meminfo) -lt $NEED ]; do sleep 20; done
    /usr/bin/time -v -o $R.dt.time prlimit --as=$((20*1024*1024*1024)) -- nice -n 10 \
      timeout 36000 $DT "$CNF" "$P" -t 36000 > $R.drattrim 2>&1
    DST=$(tr -d "\r" < $R.drattrim | grep -m1 -E "^s (VERIFIED|NOT VERIFIED)" | cut -c3-)
    [ -z "$DST" ] && DST="DRAT_FAIL"
    DUT=$(awk -F": " "/User time/{print \$2}" $R.dt.time); DRSS=$(awk -F": " "/Maximum resident/{print \$2}" $R.dt.time)
    [ "$DST" = VERIFIED ] && ST=UNSAT_VERIFIED || ST="UNSAT_$DST"
    EXTRA="proof_sha=$PSHA	proof_MB=$PMB	drat_s=$DUT	drat_rss_kB=$DRSS"
  fi
  rm -f "$P"
fi
printf "%s\t%s\t%s\tcnf_sha=%s\tkissat_s=%s\trss_kB=%s\ttimeout=%s\t%s\n" "$START" "$NAME" "$ST" "$CSHA" "$UT" "$RSS" "$T" "$EXTRA" >> results.tsv
