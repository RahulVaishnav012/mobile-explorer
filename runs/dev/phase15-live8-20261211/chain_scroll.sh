#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live8-20261211
ins(){ python3 -c "import json;print(json.load(open('$L/auth-preview/$1.json'))['owner_instruction'])"; }
run(){ $L/full_run4.sh "$@" </dev/null > $L/out-$2.txt 2>&1; }
run scrolllab sv-run $L/specs-sv SL-scrollview-demo '{}' '{}' scrolllab-sv "$(ins sv)" '[]'
run scrolllab lv-run $L/specs-lv SL-listview-demo '{}' '{}' scrolllab-lv "$(ins lv)" '[]'
run nia nia-interests $L/specs-nia Q1-1733ca355ac07578,Q1-a2aa2f2197d25ebc '{}' '{}' nia-interests "$(ins nia)" '[]'
echo done > $L/chain_scroll.done
