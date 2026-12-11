#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live7-20261210
ok=0; for i in $(seq 1 10); do timeout 6 ssh -o BatchMode=yes -o ConnectTimeout=4 mobile-explorer-host true </dev/null 2>/dev/null && ok=$((ok+1)); done; echo "link probe $ok/10" > $L/link-probe-d3.txt
[ $ok -ge 9 ] || { echo "LINK NOT HEALTHY: not started" >> $L/link-probe-d3.txt; echo done > $L/d3.done; exit 7; }
$L/full_run3.sh scrolllab diag-3 runs/dev/phase15-live6-20261209/specs-diag-g2 SL-scrollview-demo '{}' '{}' diag-run-3 "$(python3 -c "import json;print(json.load(open('$L/auth-preview/g2.json'))['owner_instruction'])")" '[]' </dev/null > $L/out-diag-3.txt 2>&1
echo done > $L/d3.done
