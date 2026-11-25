#!/bin/bash
# read-only baseline probe of the fixture (runs on the execution host through ssh; root form su -c)
A=~/Android/Sdk/platform-tools/adb; S=emulator-5556; P=me.fixture.statelab
d(){ $A -s $S shell "$1" </dev/null | tr -d '\r'; }
r(){ printf '%s\n' "$1" | $A -s $S shell "su -c sh" | tr -d '\r'; }       # one command line as root through a stdin-fed root sh (no nested quoting)
echo "== identity"; $A devices | grep -v List; echo "avd=$(d 'getprop ro.boot.qemu.avd_name')"; echo "serial_prop=$(d 'getprop ro.serialno')"; echo "fingerprint=$(d 'getprop ro.build.fingerprint')"; echo "sdk=$(d 'getprop ro.build.version.sdk')"; echo "current_user=$(d 'am get-current-user')"
echo "== package"; d "pm path $P"; d "dumpsys package $P" | grep -E "userId=|versionName=|versionCode=|firstInstallTime|lastUpdateTime|flags=|dataDir=|installerPackageName|signatures:" | head -12
echo "== process / foreground"; echo "pid=$(d "pidof $P")"; d "dumpsys activity activities | grep -m1 topResumedActivity | cut -c1-140"
echo "== runtime grants"; d "dumpsys package $P" | sed -n '/runtime permissions:/,/disabledComponents\|enabledComponents/p' | head -8
echo "== data dirs"; for p in /data/data/$P /data/user/0/$P /data/user_de/0/$P; do echo "-- $p"; r "ls -ldZ $p; stat -c 'inode=%i uid=%u gid=%g mode=%a' $p"; done
echo "== data tree (type|size|mode|uid|gid|mtime|ctx|path)"; r "cd /data/data/$P && find . -exec stat -c '%F|%s|%a|%u|%g|%Y|%C|%n' {} +"
echo "== sha256 of regular files"; r "cd /data/data/$P && find . -type f -exec sha256sum {} +"
echo "== system-side"; echo "jobs=$(d 'dumpsys jobscheduler' | grep -c "$P")"; echo "notification_channel_lines=$(d 'dumpsys notification' | grep "$P" | grep -c NotificationChannel)"; echo "standby=$(d "am get-standby-bucket $P")"; echo "appops:"; d "appops get $P" | head -5; echo "keystore2_entries=unknown (not enumerable on Android 14)"
