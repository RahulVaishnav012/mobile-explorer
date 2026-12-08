#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live2-20261204
ins(){ python3 -c "import json;print(json.load(open('$L/auth-preview/$1.json'))['owner_instruction'])"; }
run(){ $L/full_run2.sh "$@" </dev/null > $L/out-$2.txt 2>&1; }
run authlab c-corrected $L/specs-authlab-c Q3-a5bdb816a148696e '{"persistent_state_change": true, "cleanup": true}' '{"account:reg-email": "env:ME_FIX_EMAIL", "account:reg-password": "env:ME_FIX_PW"}' c-corrected "$(ins C)" private
run nia d-corrected $L/specs-nia-d2 Q1-1733ca355ac07578,Q1-a2aa2f2197d25ebc '{}' '{}' d-corrected "$(ins D)"
run wdio e-corrected $L/specs-wdio-e2 Q1-f7579282d45dcf9c '{"swipe_gestures": true, "persistent_state_change": true}' '{}' e-corrected "$(ins E)"
run holdlab f-holdlab $L/specs-holdlab-f Q1-ea54e4b9752b70ab '{"long_press_gestures": true}' '{}' f-holdlab "$(ins F)"
echo done > $L/chain3.done
