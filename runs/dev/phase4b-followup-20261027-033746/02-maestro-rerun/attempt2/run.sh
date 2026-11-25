#!/bin/bash
D="$(cat /tmp/p4c.txt)"; . "$D/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
echo "$(date -Is) start maestro explore wdiodemoapp" >> "$D/02-maestro-rerun/attempt2/log.txt"
python3 -B mobile-explorer/scripts/me.py explore --engine maestro --package com.wdiodemoapp --authorized --settle-seconds 1 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json > "$D/02-maestro-rerun/attempt2/explore.json" 2> "$D/02-maestro-rerun/attempt2/explore.err"
echo "$(date -Is) end rc=$?" >> "$D/02-maestro-rerun/attempt2/log.txt"; echo done > "$D/02-maestro-rerun/attempt2/done"
