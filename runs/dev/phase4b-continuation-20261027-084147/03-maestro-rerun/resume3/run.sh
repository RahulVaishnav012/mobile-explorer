#!/bin/bash
D="$(cat /tmp/p4d.txt)"; . "$D/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
echo "$(date -Is) start maestro explore --resume (continuation of me-20261028T010915-d31216cf, itself interrupted on purpose after 0 actions)" >> "$D/03-maestro-rerun/resume3/log.txt"
python3 -B mobile-explorer/scripts/me.py explore --engine maestro --package com.wdiodemoapp --authorized --settle-seconds 1 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json --resume "/home/kali/Desktop/Mobile Exploration/runs/dev/phase4b-continuation-20261027-084147/runs/me-20261028T010915-d31216cf" > "$D/03-maestro-rerun/resume3/explore.json" 2> "$D/03-maestro-rerun/resume3/explore.err"
echo "$(date -Is) end rc=$?" >> "$D/03-maestro-rerun/resume3/log.txt"; echo done > "$D/03-maestro-rerun/resume3/done"
