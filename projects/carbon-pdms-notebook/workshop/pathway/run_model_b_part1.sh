#!/usr/bin/env bash
# Study 8, model B, part 1: NEB -> Hessian at the climbing image -> saddle -> frequencies -> both IRC
# branches -> optimized IRC ends, with remaining frequencies alongside. Stops on any failed check.
# Usage, from the run folder holding opt/:
#   PY=psi4/python S=workshop/pathway [REACT=opt/prereactive] [NEBDIR=neb] [SEED="a.xyz b.xyz"] [SKIP_NEB=1] bash run_model_b_part1.sh
# REACT is the reactant-side minimum (without .xyz); SEED lists intermediate geometries that, with REACT
# and opt/product, seed the band through make_band.py instead of a fresh IDPP interpolation.
set -u
REACT=${REACT:-opt/reactant}
NEBDIR=${NEBDIR:-neb}
SEED=${SEED:-}
SKIP_NEB=${SKIP_NEB:-}   # set to 1 to start from an existing $NEBDIR/climbing_image.xyz
J="$PY -W ignore $S/psi4_job.py"
check() { "$PY" -W ignore -c "$1" || { echo "CHECK FAILED: $2"; exit 2; }; }

for f in "$REACT.json" opt/product.json; do
  until [ -f "$f" ]; do sleep 15; done
done
check "import json; r=json.load(open('$REACT.json')); p=json.load(open('opt/product.json'))
assert r['converged'] and p['converged']
assert r['key_distances_A']['O_h-Si_e'] > 2.3 and r['key_distances_A']['O_h-H_h'] < 1.1, r['key_distances_A']
assert p['key_distances_A']['Si_e-O_f'] > 2.3 and p['key_distances_A']['O_f-H_h'] < 1.1, p['key_distances_A']" "endpoint connectivity"
echo "endpoints ok $(date +%T)"

mkdir -p "$NEBDIR"
if [ -z "$SKIP_NEB" ]; then
if [ -n "$SEED" ] && [ ! -f "$NEBDIR/band.xyz" ]; then
  $PY -W ignore $S/make_band.py "$NEBDIR/band.xyz" 9 "$REACT.xyz" $SEED opt/product.xyz || { echo "band seeding failed"; exit 3; }
fi
$PY -W ignore $S/neb_psi4.py "$REACT.xyz" opt/product.xyz "$NEBDIR" --images 9 --threads 3 --grid 75,302 > "$NEBDIR/run.log" 2>&1 || { echo "NEB failed"; exit 3; }
echo "neb done $(date +%T)"; tail -16 "$NEBDIR/run.log"
fi

mkdir -p ts freq irc
$J freq "$NEBDIR/climbing_image.xyz" ts/ci --threads 16 > ts/ci.log 2>&1 || { echo "CI Hessian failed"; exit 4; }
check "import json; r=json.load(open('ts/ci.json')); print('CI imaginary modes', r['n_imaginary'], [round(f) for f in r['frequencies_cm'][:3]]); assert r['n_imaginary']>=1" "climbing image has a negative curvature"
$J ts "$NEBDIR/climbing_image.xyz" ts/ts --hessian ts/ci.hess --threads 16 > ts/ts.log 2>&1 || { echo "TS optimization failed"; exit 5; }
$J freq ts/ts.xyz freq/ts --threads 16 > freq/ts.log 2>&1 || { echo "TS Hessian failed"; exit 6; }
check "import json; r=json.load(open('freq/ts.json')); print('TS', r['n_imaginary'], [round(f) for f in r['frequencies_cm'][:3]], {k: round(v, 3) for k, v in r.get('imaginary_mode_bond_changes', {}).items()}); assert r['n_imaginary']==1" "exactly one imaginary mode at the saddle"
echo "saddle ok $(date +%T)"

( $J irc ts/ts.xyz irc/forward --hessian freq/ts.hess --direction forward --threads 8 > irc/forward.log 2>&1
  $J aseopt irc/forward_last.xyz opt/irc_forward_end --threads 8 > opt/irc_forward_end.log 2>&1 ) &
( $J irc ts/ts.xyz irc/backward --hessian freq/ts.hess --direction backward --threads 8 > irc/backward.log 2>&1
  $J aseopt irc/backward_last.xyz opt/irc_backward_end --threads 8 > opt/irc_backward_end.log 2>&1 ) &
( for m in $(basename "$REACT") ring; do [ -f freq/$m.json ] || $J freq opt/$m.xyz freq/$m --threads 8 > freq/$m.log 2>&1; done ) &
( for m in product reactant; do [ -f freq/$m.json ] || $J freq opt/$m.xyz freq/$m --threads 8 > freq/$m.log 2>&1; done ) &
wait
echo "part 1 finished $(date +%T)"
