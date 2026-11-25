#!/bin/bash
# start one agent-led session with a named policy; usage: start.sh <policy-name> [ENV=VALUE ...]  (values are loaded from the private file, overrides only for named variables)
V="/home/kali/Desktop/Mobile Exploration/runs/dev/phase8-validation-20261113"; . "$V/env.sh"; . "/home/kali/.me-private/authlab-env-20261113.sh"; cd "/home/kali/Desktop/Mobile Exploration"
NAME="$1"; shift
ame agent start --package me.fixture.authlab --authorized --serial emulator-5554 --policy-file "setup/policies/me.fixture.authlab.$NAME.json" > "$V/live/start-$NAME-$(date +%H%M%S).json" 2>"$V/live/start.err"; tail -1 "$(ls -t "$V"/live/start-$NAME-*.json | head -1)" | python3 -c "import sys,json; d=json.loads(sys.stdin.read()); print(d.get('ok'), d.get('run_id'), d.get('error'))"
ame agent look | python3 "$V/live/show.py" | cut -c1-230 | head -24
