#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live3-20261206
ins(){ python3 -c "import json;print(json.load(open('$L/auth-preview/$1.json'))['owner_instruction'])"; }
run(){ $L/full_run3.sh "$@" </dev/null > $L/out-$2.txt 2>&1; }
run scrolllab sv-run $L/specs-scrolllab-sv SL-scrollview-demo '{}' '{}' scrolllab-sv "$(ins SV)" '[]'
run scrolllab lv-run $L/specs-scrolllab-lv SL-listview-demo '{}' '{}' scrolllab-lv "$(ins LV)" '[]'
run wdio e-swipe runs/dev/phase15-live2-20261204/specs-wdio-e2 Q1-f7579282d45dcf9c '{"swipe_gestures": true, "persistent_state_change": true}' '{}' e-swipe "$(ins E)" '[]'
echo done > $L/chain4.done
