#!/bin/bash
# Phase 4 authorized live validation driver (test-only). Sequential; every stage is gated on link health and logged; nothing destructive.
. "$(dirname "$0")/stage.sh"
EXPL="$ROOT/setup/policies"
run() { local name="$1"; shift; stage "$name" "$@" > "$L/stages/$name.rc" 2>&1; }
note() { echo "$(date -Is) $*" >> "$L/stages/livesuite.log"; }
note "start"
# 1. controlled fixture: two complete DFS runs
for Q_k in 1 2; do
  run "FX-restart$Q_k" restart --package $X --authorize restart:$X; sleep 4
  run "FX-dfs$Q_k" explore --package $X --authorized --settle-seconds 1; note "FX-dfs$Q_k $(cat $L/stages/FX-dfs$Q_k.rc)"
done
# 2. fixture: interruption with a real SIGTERM, then resume
run "FX-restartI" restart --package $X --authorize restart:$X; sleep 4
python3 -B "$ROOT/mobile-explorer/scripts/me.py" explore --package $X --authorized --settle-seconds 1 > "$L/stages/FX-dfsI.json" 2> "$L/stages/FX-dfsI.err" &
PID_I=$!
for t in $(seq 1 120); do
  sleep 5
  R=$(ls -dt "$L"/runs/me-* 2>/dev/null | head -1)
  n=$(wc -l < "$R/actions/actions.jsonl" 2>/dev/null || echo 0)
  [ "$n" -ge 5 ] && break
done
kill -TERM $PID_I; note "SIGTERM sent to $PID_I after $n action lines"
wait $PID_I; echo "exit=$?" > "$L/stages/FX-dfsI.rc"
note "FX-dfsI $(cat $L/stages/FX-dfsI.rc)"
R=$(ls -dt "$L"/runs/me-* | head -1); echo "$R" > "$L/stages/FX-interrupted-run.txt"
run "FX-resume" explore --package $X --authorized --settle-seconds 1 --resume "$R"; note "FX-resume $(cat $L/stages/FX-resume.rc)"
# 3. wdiodemoapp: three complete DFS runs from a restarted app, with the target policies
for Q_k in 1 2 3; do
  run "WD-restart$Q_k" restart --package $W --authorize restart:$W; sleep 4
  run "WD-dfs$Q_k" explore --package $W --authorized --settle-seconds 1 --policy-file "$EXPL/com.wdiodemoapp.json" --input-policy "$EXPL/com.wdiodemoapp.input.json"; note "WD-dfs$Q_k $(cat $L/stages/WD-dfs$Q_k.rc)"
done
B=$(sed 's/BACKUP_JSON=//' "$L/wdio-backup-ref.txt")
run "WD-status-after" status --package $W --backup "$B"; note "WD-status-after $(cat $L/stages/WD-status-after.rc)"
run "WD-stop" stop --package $W --authorize stop:$W
run "FX-stop" stop --package $X --authorize stop:$X
note "finished"
echo finished > "$L/stages/livesuite.done"
