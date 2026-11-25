#!/bin/bash
# Phase 4 follow-up, second pass after the owner's stop. Sequential, link-gated. Earlier stages (FU-WD-dfs1..3, MM-FX-dfs1, MM-WD-dfs1) are kept as they are.
# FU-WD-dfs3 is the one finished wdiodemoapp run so far; dfs4 and dfs5 complete the three required by AC-4.6 (a run that dies on a link error is resumed with --resume).
# MM2-* repeat the Mobile MCP runs after the adapter window-grouping fix.
. "$(dirname "$0")/stage.sh"
EXPL="$ROOT/setup/policies"
run() { local name="$1"; shift; stage "$name" "$@" > "$L/stages/$name.rc" 2>&1; }
note() { echo "$(date -Is) $*" >> "$L/stages/resume_suite.log"; }
wd_run() {  # name, extra me.py args
  local name="$1"; shift
  run "$name" explore "$@" --package $W --authorized --settle-seconds 1 --policy-file "$EXPL/com.wdiodemoapp.json" --input-policy "$EXPL/com.wdiodemoapp.input.json"
  local rc; rc=$(sed -n 's/^rc=//p' "$L/stages/$name.rc")
  if [ "$rc" = "70" ]; then
    local rd; rd=$(ls -td "$L"/runs/me-* | head -1); note "$name link failure; resuming from $rd"
    run "$name-resume" explore "$@" --resume "$rd" --package $W --authorized --settle-seconds 1 --policy-file "$EXPL/com.wdiodemoapp.json" --input-policy "$EXPL/com.wdiodemoapp.input.json"
  fi
  note "$name done"
}
note "start"
for Q_k in 4 5; do
  run "FU-WD-restart$Q_k" restart --package $W --authorize restart:$W; sleep 4
  wd_run "FU-WD-dfs$Q_k"
done
run "MM2-FX-restart" restart --package $X --authorize restart:$X; sleep 4
run "MM2-FX-dfs1" explore --engine mobilemcp --package $X --authorized --settle-seconds 1 --policy-file "$EXPL/me.fixture.statelab.json"; note "MM2-FX-dfs1"
run "MM2-WD-restart" restart --package $W --authorize restart:$W; sleep 4
wd_run "MM2-WD-dfs1" --engine mobilemcp
for ENG_P in "maestro MA"; do
  set -- $ENG_P; ENG=$1; P=$2
  run "$P-sanity" observe --engine $ENG --package $W --authorized --settle-seconds 1 --step capture
  if ! python3 -c "import json,sys; d=json.load(open('$L/stages/$P-sanity.json')); sys.exit(0 if d.get('status')=='completed' else 1)"; then
    note "$P sanity failed: engine DFS runs skipped"; continue
  fi
  note "$P sanity ok"
  run "$P-FX-restart" restart --package $X --authorize restart:$X; sleep 4
  run "$P-FX-dfs1" explore --engine $ENG --package $X --authorized --settle-seconds 1 --policy-file "$EXPL/me.fixture.statelab.json"; note "$P-FX-dfs1"
  run "$P-WD-restart" restart --package $W --authorize restart:$W; sleep 4
  wd_run "$P-WD-dfs1" --engine $ENG
done
run "EN-WD-stop" stop --package $W --authorize stop:$W
run "EN-FX-stop" stop --package $X --authorize stop:$X
B=$(sed 's/BACKUP_JSON=//' "$L/wdio-backup-ref.txt")
run "EN-WD-status-after" status --package $W --backup "$B"
note "finished"
echo finished > "$L/stages/resume_suite.done"
