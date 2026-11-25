#!/bin/bash
# usage: dfsrun.sh <n>  : restart wdiodemoapp (authorized), then one family DFS run with the target policies; writes W-dfs<n>.done
. "$(dirname "$0")/stage.sh"
n="$1"
stage "W6-restart$n" restart --package $W --authorize restart:$W > /dev/null 2>&1; sleep 4
stage "W7-dfs$n" explore --package $W --authorized --settle-seconds 1 --policy-file "$ROOT/setup/policies/com.wdiodemoapp.json" --input-policy "$ROOT/setup/policies/com.wdiodemoapp.input.json" > "$L/stages/W7-dfs$n.rc" 2>&1
echo "done $(date -Is) $(cat "$L/stages/W7-dfs$n.rc")" > "$L/stages/W7-dfs$n.done"
