#!/bin/bash
# usage: snap.sh LABEL   (read-only storage snapshot of the default target; series nia-p10b-20261124; run-as)
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk; D=runs/dev/phase10-storage-20261124/05-follow-unfollow-B
pid=$(ssh -o BatchMode=yes mobile-explorer-host "~/Android/Sdk/platform-tools/adb -s emulator-5556 shell pidof com.google.samples.apps.nowinandroid.demo.debug" </dev/null | tr -d '\r')
python3 -B mobile-explorer/scripts/me.py --runs-dir $D storage-snapshot --package com.google.samples.apps.nowinandroid.demo.debug --serial emulator-5556 --label "$1" --series nia-p10b-20261124 --access run-as > $D/snap-$1.json 2> $D/snap-$1.err </dev/null
echo "$(date +%T) snapshot $1 app_pid=$pid $(python3 -c "import json;r=json.load(open('$D/snap-$1.json')).get('result',{});print(r.get('evidence_completeness'),r.get('entries'),'gaps',r.get('gaps'))")" | tee -a $D/steps.log
