#!/bin/bash
# Phase 4 follow-up item 3b: one run per engine per target on the final code, strictly sequential (one engine on the device at a time), started automatically
# when the Appium suite has finished. Each engine first gets a read-only sanity observation; if it fails the engine's DFS runs are skipped and recorded.
. "$(dirname "$0")/stage.sh"
EXPL="$ROOT/setup/policies"
run() { local name="$1"; shift; stage "$name" "$@" > "$L/stages/$name.rc" 2>&1; }
note() { echo "$(date -Is) $*" >> "$L/stages/engine_suite.log"; }
until [ -f "$L/stages/appium_suite.done" ]; do sleep 15; done
note "start (appium suite finished)"
for ENG in mobilemcp maestro; do
  case $ENG in mobilemcp) P=MM ;; maestro) P=MA ;; esac
  run "$P-sanity" observe --engine $ENG --package $W --authorized --settle-seconds 1 --step capture
  if ! python3 -c "import json,sys; d=json.load(open('$L/stages/$P-sanity.json')); sys.exit(0 if d.get('status')=='completed' else 1)"; then
    note "$P sanity failed: engine DFS runs skipped"; continue
  fi
  note "$P sanity ok"
  run "$P-FX-restart" restart --package $X --authorize restart:$X; sleep 4
  run "$P-FX-dfs1" explore --engine $ENG --package $X --authorized --settle-seconds 1 --policy-file "$EXPL/me.fixture.statelab.json"; note "$P-FX-dfs1"
  run "$P-WD-restart" restart --package $W --authorize restart:$W; sleep 4
  run "$P-WD-dfs1" explore --engine $ENG --package $W --authorized --settle-seconds 1 --policy-file "$EXPL/com.wdiodemoapp.json" --input-policy "$EXPL/com.wdiodemoapp.input.json"; note "$P-WD-dfs1"
done
run "EN-WD-stop" stop --package $W --authorize stop:$W
run "EN-FX-stop" stop --package $X --authorize stop:$X
B=$(sed 's/BACKUP_JSON=//' "$L/wdio-backup-ref.txt")
run "EN-WD-status-after" status --package $W --backup "$B"
note "finished"
echo finished > "$L/stages/engine_suite.done"
