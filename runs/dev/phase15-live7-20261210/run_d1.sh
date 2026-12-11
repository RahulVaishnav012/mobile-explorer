#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live7-20261210
$L/full_run3.sh scrolllab diag-2 runs/dev/phase15-live6-20261209/specs-diag-g1 SL-scrollview-demo '{"swipe_gestures": true, "persistent_state_change": true}' '{}' diag-run-2 "$(python3 -c "import json;print(json.load(open('$L/auth-preview/g1.json'))['owner_instruction'])")" '[]' </dev/null > $L/out-diag-1.txt 2>&1
echo done > $L/d2.done
