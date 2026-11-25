#!/bin/bash
# Proposal A (owner-authorized 2026-11-24): persistence across force-stop and restart on the default target. Sequence is fixed; every step logs to steps.log.
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk
D=runs/dev/phase10-storage-20261124/03-persistence-A; P=com.google.samples.apps.nowinandroid.demo.debug; SER=emulator-5556; SERIES=nia-p10-20261124
ME="python3 -B mobile-explorer/scripts/me.py --runs-dir $D"
log(){ echo "$(date +%T) $*" | tee -a $D/steps.log; }
appstate(){ ssh -o BatchMode=yes mobile-explorer-host "A=~/Android/Sdk/platform-tools/adb; echo pid=\$(\$A -s $SER shell pidof $P | tr -d '\r'); \$A -s $SER shell 'dumpsys activity activities | grep -m1 topResumedActivity | cut -c1-140' | tr -d '\r'" 2>&1 | tr '\n' ' ' | tee -a $D/steps.log; echo | tee -a $D/steps.log; }
snap(){ $ME storage-snapshot --package $P --serial $SER --label "$1" --series $SERIES --access run-as > $D/$1.json 2> $D/$1.err; log "snapshot $1 rc=$? $(python3 -c "import json;r=json.load(open('$D/$1.json')).get('result',{});print(r.get('evidence_completeness'),r.get('entries'),'gaps',r.get('gaps'))")"; }
settle(){ log "settling $1 s"; python3 -c "import time;time.sleep($1)"; }
log "START"; appstate
snap A0-baseline-stopped
$ME launch --package $P --serial $SER --authorize launch:$P > $D/launch.json 2> $D/launch.err; log "launch rc=$? $(python3 -c "import json;d=json.load(open('$D/launch.json'));print(d.get('outcome'),(d.get('result') or {}).get('foreground'))")"; appstate
settle 25
snap A1-running-after-launch; appstate
$ME stop --package $P --serial $SER --authorize stop:$P > $D/stop1.json 2> $D/stop1.err; log "stop rc=$?"; appstate
snap A2-after-force-stop
$ME restart --package $P --serial $SER --authorize restart:$P > $D/restart.json 2> $D/restart.err; log "restart rc=$? $(python3 -c "import json;d=json.load(open('$D/restart.json'));print(d.get('outcome'))")"; appstate
settle 25
snap A3-running-after-restart; appstate
log "DONE (app left running for proposal B)"
