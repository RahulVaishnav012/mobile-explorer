#!/bin/bash
D="$(cat /tmp/p4d.txt)"; . "$D/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
echo "$(date -Is) start maestro explore wdiodemoapp (corrected recovery)" >> "$D/03-maestro-rerun/log.txt"
python3 -B mobile-explorer/scripts/me.py explore --engine maestro --package com.wdiodemoapp --authorized --settle-seconds 1 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json > "$D/03-maestro-rerun/explore.json" 2> "$D/03-maestro-rerun/explore.err"
echo "$(date -Is) end rc=$?" >> "$D/03-maestro-rerun/log.txt"; echo done > "$D/03-maestro-rerun/done"
