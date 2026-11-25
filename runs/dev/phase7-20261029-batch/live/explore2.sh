#!/bin/bash
V="$(cat /tmp/p7v.txt)"; L="$V/live"; . "$V/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
python3 -B mobile-explorer/scripts/me.py explore --engine appium --package com.wdiodemoapp --authorized --settle-seconds 1 --policy-file setup/policies/com.wdiodemoapp.json --input-policy setup/policies/com.wdiodemoapp.input.json > "$L/explore2.json" 2> "$L/explore2.err"
echo "$(date -Is) end rc=$?" >> "$L/explore2.log"; echo done > "$L/explore2.done"
