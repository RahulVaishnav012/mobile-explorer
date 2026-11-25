#!/bin/bash
cd "/home/kali/Desktop/Mobile Exploration"
export ME_SSH_ALIAS=mobile-explorer-host ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk; D=runs/dev/phase10-storage-20261124/03-persistence-A; P=com.google.samples.apps.nowinandroid.demo.debug; SER=emulator-5556
ME="python3 -B mobile-explorer/scripts/me.py --runs-dir $D"
chk(){ ssh -o BatchMode=yes mobile-explorer-host "~/Android/Sdk/platform-tools/adb -s $SER shell 'pidof $P; echo rc=\$?'" </dev/null | tr -d '\r' | tr '\n' ' '; }
echo "$(date +%T) repeat force-stop (the two earlier attempts of this step did not run: shell quoting); before: $(chk)" | tee -a $D/steps.log
$ME stop --package $P --serial $SER --authorize stop:$P > $D/stop2.json 2> $D/stop2.err </dev/null; rc=$?; echo "$(date +%T) stop2 rc=$rc ; process after: $(chk)" | tee -a $D/steps.log
$ME storage-snapshot --package $P --serial $SER --label A2b-after-force-stop-repeat --series nia-p10-20261124 --access run-as > $D/A2b.json 2> $D/A2b.err </dev/null; rc=$?; echo "$(date +%T) snapshot A2b rc=$rc ; process after: $(chk)" | tee -a $D/steps.log
