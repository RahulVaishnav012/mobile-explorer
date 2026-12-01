#!/bin/bash
# READ-ONLY diagnostic of the Now in Android process state on the intended emulator (no launch, stop, kill, restart, log clear or data read).
cd "$(dirname "$0")/../../.." || exit 1
X=runs/dev/phase14-qa-diag-20261201; P=com.google.samples.apps.nowinandroid.demo.debug; S=emulator-5556
ssh -o BatchMode=yes -o ConnectTimeout=20 mobile-explorer-host "bash -s" > $X/diag-raw.txt 2>$X/diag-raw.err <<REMOTE
ADB=\$HOME/Android/Sdk/platform-tools/adb
echo "@@avd"; \$ADB -s $S emu avd name </dev/null | head -1
echo "@@device_time"; \$ADB -s $S shell 'date "+%Y-%m-%dT%H:%M:%S%z"; date +%s' </dev/null
echo "@@ps_target_and_children"; \$ADB -s $S shell 'ps -A -o PID,USER,PPID,STAT,ETIME,NAME' </dev/null | awk 'NR==1 || /nowinandroid/'
echo "@@package_state"; \$ADB -s $S shell 'dumpsys package $P' </dev/null | grep -E "userId=|stopped=|lastUpdateTime=|versionName=|versionCode=" | head -8
echo "@@activity_processes"; \$ADB -s $S shell 'dumpsys activity processes' </dev/null | grep -n -A6 "nowinandroid" | head -60
echo "@@events_buffer"; \$ADB -s $S logcat -b events -d -v epoch </dev/null | grep -E "am_proc_start|am_proc_died|am_kill|am_proc_bound|am_create_service|am_destroy_service" | grep nowinandroid | tail -40
echo "@@events_buffer_oldest_and_newest_line"; \$ADB -s $S logcat -b events -d -v epoch </dev/null | sed -n '1p;\$p'
echo "@@activitymanager_main"; \$ADB -s $S logcat -b main -d -v epoch -s ActivityManager:I </dev/null | grep nowinandroid | tail -30
echo "@@activitymanager_main_oldest_and_newest"; \$ADB -s $S logcat -b main -d -v epoch </dev/null | sed -n '1p;\$p'
echo "@@end"
REMOTE
echo "exit=$?"; wc -c $X/diag-raw.txt
