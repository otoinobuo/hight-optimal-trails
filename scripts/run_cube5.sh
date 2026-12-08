#!/bin/bash
# run_cube5.sh CNF TIMEOUT_S -- 12R proof run (12/08 23:xx), replaces run_cube4.sh after the 11:43 OOM (unit killed whole).
#  * resume: if runs_p/NAME.drat exists and NAME.out says UNSATISFIABLE (kissat finished earlier), skip kissat and check that proof
#  * drat-trim admission by reservation, not by polling MemAvailable (polling let ~10 start at once):
#    under flock logs/drat.mutex, admit only if sum(reserved MB in logs/drat.resv) + need <= BUDGET_MB; need = 1.3 x proof + 1 GB
#  * disk gate (80 GB) before kissat; kissat AS 4 GB; drat-trim AS 32 GB, 36000 s
set -u
D=~/exp_runs/hight-20261202; cd "$D"; mkdir -p runs_p
KIS=~/kissat/build/kissat; DT=~/explore/aradi/shifted/tools/drat-trim
BUDGET_MB=${BUDGET_MB:-38000}; RESV=logs/drat.resv; MUT=logs/drat.mutex; touch $RESV $MUT
CNF=$1; T=$2; NAME=$(basename "$CNF" .cnf); R=runs_p/$NAME
mkdir $R.lock 2>/dev/null || exit 0
P=$R.drat; START=$(date +%FT%T)
CSHA=$(sha256sum "$CNF" | cut -d" " -f1)
if [ -f "$P" ] && grep -q "^s UNSATISFIABLE" $R.out 2>/dev/null && [ -f $R.time ]; then
  echo "$(date +%FT%T) resume $NAME" >> logs/proof12.log
else
  rm -f "$P"
  while [ $(df -m --output=avail $D | tail -1) -lt 80000 ]; do sleep 30; done
  prlimit --as=$((4*1024*1024*1024)) -- nice -n 10 /usr/bin/time -v -o $R.time \
    timeout "$T" $KIS -q "$CNF" $P > $R.out 2>&1
fi
ST=$(grep -m1 "^s " $R.out | awk "{print \$2}"); [ -z "$ST" ] && ST="UNKNOWN(timeout_or_rc)"
UT=$(awk -F": " "/User time/{print \$2}" $R.time); RSS=$(awk -F": " "/Maximum resident/{print \$2}" $R.time)
EXTRA=""
if [ -f "$P" ]; then
  PSHA=$(sha256sum "$P" | cut -d" " -f1); PMB=$(du -m "$P" | cut -f1)
  if [ "$ST" = UNSATISFIABLE ]; then
    NEED=$(( PMB*13/10 + 1024 ))
    while :; do
      ok=$(flock $MUT bash -c "s=\$(awk \"{t+=\\\$2} END{print t+0}\" $RESV); if [ \$((s+$NEED)) -le $BUDGET_MB ] || [ \$s -eq 0 ]; then echo \"$NAME $NEED\" >> $RESV; echo y; fi")
      [ "$ok" = y ] && break; sleep 20
    done
    /usr/bin/time -v -o $R.dt.time prlimit --as=$((32*1024*1024*1024)) -- nice -n 10 \
      timeout 36000 $DT "$CNF" "$P" -t 36000 > $R.drattrim 2>&1
    flock $MUT sed -i "/^$NAME /d" $RESV
    DST=$(tr -d "\r" < $R.drattrim | grep -m1 -E "^s (VERIFIED|NOT VERIFIED)" | cut -c3-)
    [ -z "$DST" ] && DST="DRAT_FAIL"
    DUT=$(awk -F": " "/User time/{print \$2}" $R.dt.time); DRSS=$(awk -F": " "/Maximum resident/{print \$2}" $R.dt.time)
    [ "$DST" = VERIFIED ] && ST=UNSAT_VERIFIED || ST="UNSAT_$DST"
    EXTRA="proof_sha=$PSHA	proof_MB=$PMB	drat_s=$DUT	drat_rss_kB=$DRSS"
  fi
  rm -f "$P"
fi
printf "%s\t%s\t%s\tcnf_sha=%s\tkissat_s=%s\trss_kB=%s\ttimeout=%s\t%s\n" "$START" "$NAME" "$ST" "$CSHA" "$UT" "$RSS" "$T" "$EXTRA" >> results.tsv
