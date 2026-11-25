#!/bin/bash
D56="$(cat /tmp/p56d.txt)"; . "/home/kali/Desktop/Mobile Exploration/$D56/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
python3 -B mobile-explorer/scripts/me.py explore --engine appium --package com.wdiodemoapp --authorized --settle-seconds 1 --max-actions 14 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json > "$D56/02-live/explore2.json" 2> "$D56/02-live/explore2.err"
echo "$(date -Is) end rc=$?" >> "$D56/02-live/explore2.log"; echo done > "$D56/02-live/explore2.done"
