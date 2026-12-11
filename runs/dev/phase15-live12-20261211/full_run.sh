#!/bin/bash
# ONE NIA navigation-suite attempt. Usage: full_run.sh LABEL SPECDIR KEY "OWNER INSTRUCTION"
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live12-20261211; APP=nia; LAB=$1; SPEC=$2; KEY=$3; INSTR=$4; R=$L/r-$LAB
[ -e $R ] && { echo "run directory exists: $R"; exit 2; }
echo "== $LAB $(date +%T)"
pf(){ python3 -B $L/accounting.py preflight $LAB "$@"; }
$L/live.sh $APP $LAB avd; grep -q ME_Android14_API34 $R/avd.txt || { pf fail "AVD not verified"; exit 4; }
$L/live.sh $APP $LAB pre
python3 -B $L/state_fp.py "$PWD" $APP $LAB pre > $R/state-pre.out 2>&1 || { pf fail "pre-state fingerprint failed (read-only pre-check): $(tail -1 $R/state-pre.out | cut -c1-120)"; exit 3; }
python3 -c "import json;d=json.load(open('$R/state-pre.json'));print('identity_ok',d['identity_ok'],d['identity']['avd'],d['apk_sha256'][:12],d['process'])"
python3 -c "import json,sys;sys.exit(0 if json.load(open('$R/state-pre.json'))['identity_ok'] else 1)" || { pf fail "identity mismatch"; exit 4; }
python3 -B $L/mk_auth3.py "$PWD" $APP $SPEC $LAB $R/authorization.json "$INSTR" '{}' '{}' "Q1-1733ca355ac07578,Q1-a2aa2f2197d25ebc,Q1-4a9e26dc650b8fd9" '[]' '' || { pf fail "authorization could not be built"; exit 5; }
pf pass "identity, build, spec hashes and authorization verified"
python3 -B $L/accounting.py consume $KEY $LAB || exit 9      # the live execution lifecycle starts HERE
$L/live.sh $APP $LAB launch | tee $R/launch.out
grep -q "launched_foreground\|launched_prompt_pending" $R/launch.out || { echo "LAUNCH NOT VERIFIED: no suite run (this attempt stays consumed)"; $L/live.sh $APP $LAB stop; exit 6; }
$L/live.sh $APP $LAB run $SPEC 0 | tee $R/run.out
$L/live.sh $APP $LAB stop | tee $R/stop.out
$L/live.sh $APP $LAB post
python3 -B $L/state_fp.py "$PWD" $APP $LAB post | cut -c1-400
QD=$(python3 -c "import json;print(json.load(open('$R/qa-run.json')).get('run_dir',''))" 2>/dev/null); [ -n "$QD" ] && python3 -B $L/accounting.py deliveries $LAB "$QD"
echo "== done $LAB $(date +%T)"
