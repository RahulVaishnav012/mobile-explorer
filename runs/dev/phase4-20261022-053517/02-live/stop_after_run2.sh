#!/bin/bash
# The owner asked for no duplicate data: once the second wdiodemoapp run is recorded, the third (a further repeat) is not started.
P4="$1"
until grep -q "WD-dfs2" "$P4/02-live/stages/livesuite.log" 2>/dev/null; do sleep 2; done
for p in $(pgrep -f "02-live/livesuite.sh"); do kill -TERM $p; done
echo "$(date -Is) driver stopped after WD-dfs2 (third repeat not started, by the owner's instruction to avoid duplicate runs)" >> "$P4/02-live/stages/livesuite.log"
echo stopped > "$P4/02-live/stages/stopped_after_run2.done"
