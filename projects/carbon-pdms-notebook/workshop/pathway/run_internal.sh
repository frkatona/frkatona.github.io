#!/usr/bin/env bash
# Study 8, chain-internal route (model B', silyl-capped): from the constrained pre-optimized guess,
# exact Hessian -> RS-PRFO saddle -> frequencies (exactly one imaginary mode required) -> IRC both ways
# -> optimized ends and their frequencies, plus the open-chain conformer. Stops on a failed check.
# Usage, from the run folder (e.g. runs/Bint) after:
#   python build_internal.py ../B/ts/ts.xyz start/ts_guess.xyz
#   python psi4_job.py opt start/ts_guess.xyz opt/ts_preopt --convergence gau --optking '{"frozen_distance": "8 5 5 6 6 9 8 9"}'
#   PY=psi4/python S=workshop/pathway bash run_internal.sh
set -u
J="$PY -W ignore $S/psi4_job.py"
check() { "$PY" -W ignore -c "$1" || { echo "CHECK FAILED: $2"; exit 2; }; }
mkdir -p ts freq irc opt

$J freq opt/ts_preopt.xyz ts/guess --threads 16 > ts/guess.log 2>&1 || { echo "guess Hessian failed"; exit 4; }
check "import json; r=json.load(open('ts/guess.json')); print('guess imaginary modes', r['n_imaginary'], [round(f) for f in r['frequencies_cm'][:3]]); assert r['n_imaginary']>=1" "guess has a negative curvature"
$J ts opt/ts_preopt.xyz ts/ts --hessian ts/guess.hess --threads 16 > ts/ts.log 2>&1 || { echo "TS optimization failed"; exit 5; }
$J freq ts/ts.xyz freq/ts --threads 16 > freq/ts.log 2>&1 || { echo "TS Hessian failed"; exit 6; }
check "import json; r=json.load(open('freq/ts.json')); print('TS', r['n_imaginary'], [round(f) for f in r['frequencies_cm'][:3]], {k: round(v, 3) for k, v in r.get('imaginary_mode_bond_changes', {}).items()}); assert r['n_imaginary']==1" "exactly one imaginary mode at the saddle"
echo "saddle ok $(date +%T)"

for d in forward backward; do
  ( $J irc ts/ts.xyz irc/$d --hessian freq/ts.hess --direction $d --points 30 --threads 8 > irc/$d.log 2>&1 &&
    $J aseopt irc/${d}_last.xyz opt/irc_${d}_end --threads 8 > opt/irc_${d}_end.log 2>&1 &&
    $J freq opt/irc_${d}_end.xyz freq/irc_${d}_end --threads 8 > freq/irc_${d}_end.log 2>&1; echo "$d exit $?" ) &
done
wait
echo "irc finished $(date +%T)"
