#!/bin/bash
# One complete live run. Usage: full_run3.sh APP LABEL SPECDIR CASES_CSV EFFECTS_JSON BINDINGS_JSON ALLOWANCE_KEY "OWNER INSTRUCTION" [private]
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live7-20261210; APP=$1; LAB=$2; SPEC=$3; CASES=$4; EFF=$5; BIND=$6; KEY=$7; INSTR=$8; TOK=${9:-[]}; PRIV=${10:-}; POL=${11:-}; R=$L/r-$LAB
[ -e $R ] && { echo "run directory exists: $R"; exit 2; }
echo "== $LAB $(date +%T)"
$L/live.sh $APP $LAB avd
$L/live.sh $APP $LAB pre
python3 -B $L/state_fp.py "$PWD" $APP $LAB pre > $R/state-pre.out 2>&1 || { echo "state fingerprint failed"; tail -3 $R/state-pre.out; exit 3; }
python3 -c "import json;d=json.load(open('$R/state-pre.json'));print('identity_ok',d['identity_ok'],d['identity']['avd'],d['apk_sha256'][:12],d['process'])"
python3 -c "import json,sys;sys.exit(0 if json.load(open('$R/state-pre.json'))['identity_ok'] else 1)" || { echo "IDENTITY MISMATCH: nothing launched"; exit 4; }
python3 -B $L/allowance.py consume $KEY || exit 9
python3 -B $L/mk_auth3.py "$PWD" $APP $SPEC $LAB $R/authorization.json "$INSTR" "$EFF" "$BIND" "$CASES" "$TOK" "$POL" || exit 5
$L/live.sh $APP $LAB launch | tee $R/launch.out
grep -q "launched_foreground\|launched_prompt_pending" $R/launch.out || { echo "LAUNCH NOT VERIFIED: no run"; $L/live.sh $APP $LAB stop; exit 6; }
$L/live.sh $APP $LAB run $SPEC 0 $PRIV | tee $R/run.out
$L/live.sh $APP $LAB stop | tee $R/stop.out
$L/live.sh $APP $LAB post
python3 -B $L/state_fp.py "$PWD" $APP $LAB post | cut -c1-400
echo "== done $LAB $(date +%T)"
