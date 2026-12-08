#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live3-20261206
ins(){ python3 -c "import json;print(json.load(open('$L/auth-preview/$1.json'))['owner_instruction'])"; }
NIA=com.google.samples.apps.nowinandroid.demo.debug
$L/full_run3.sh nia i-wifi $L/specs-nia-i Q1-1733ca355ac07578 '{"network_changes": true, "persistent_state_change": true}' '{}' i-wifi "$(ins I)" "[\"device-behavior:network:$NIA\"]" </dev/null > $L/out-i-wifi.txt 2>&1
echo done > $L/run_i.done
