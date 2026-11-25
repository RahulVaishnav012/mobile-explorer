#!/bin/bash
D="$(cat /tmp/p4d.txt)"; . "$D/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
python3 -B mobile-explorer/scripts/me.py explore --engine appium --package com.wdiodemoapp --authorized --settle-seconds 1 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json > "$D/05-final-validation/rerun2/live-appium.json" 2> "$D/05-final-validation/rerun2/live-appium.err"
echo "$(date -Is) end rc=$?" >> "$D/05-final-validation/rerun2/live-appium.log"; echo done > "$D/05-final-validation/rerun2/live-appium.done"
