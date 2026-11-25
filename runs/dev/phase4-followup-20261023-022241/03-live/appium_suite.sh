#!/bin/bash
# Phase 4 follow-up: Appium runs on the final code (test-only driver). Sequential, link-gated, no destructive operation.
. "$(dirname "$0")/stage.sh"
EXPL="$ROOT/setup/policies"
run() { local name="$1"; shift; stage "$name" "$@" > "$L/stages/$name.rc" 2>&1; }
note() { echo "$(date -Is) $*" >> "$L/stages/suite.log"; }
note "start"
B=$(sed 's/BACKUP_JSON=//' "$L/wdio-backup-ref.txt")
run "FU-WD-status-before" status --package $W --backup "$B"
run "FU-FX-restart" restart --package $X --authorize restart:$X; sleep 4
run "FU-FX-dfs1" explore --package $X --authorized --settle-seconds 1 --policy-file "$EXPL/me.fixture.statelab.json"; note "FU-FX-dfs1"
for Q_k in 1 2 3; do
  run "FU-WD-restart$Q_k" restart --package $W --authorize restart:$W; sleep 4
  run "FU-WD-dfs$Q_k" explore --package $W --authorized --settle-seconds 1 --policy-file "$EXPL/com.wdiodemoapp.json" --input-policy "$EXPL/com.wdiodemoapp.input.json"; note "FU-WD-dfs$Q_k"
done
run "FU-WD-status-after" status --package $W --backup "$B"; note "status after"
run "FU-WD-stop" stop --package $W --authorize stop:$W
run "FU-FX-stop" stop --package $X --authorize stop:$X
note "finished"
echo finished > "$L/stages/appium_suite.done"
