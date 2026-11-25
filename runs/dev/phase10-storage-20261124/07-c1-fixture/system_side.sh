#!/bin/bash
# read-only baseline probe of the fixture (runs on the execution host through ssh; root form su -c)
A=~/Android/Sdk/platform-tools/adb; S=emulator-5556; P=me.fixture.statelab
d(){ $A -s $S shell "$1" </dev/null | tr -d '\r'; }
r(){ printf '%s\n' "$1" | $A -s $S shell "su -c sh" | tr -d '\r'; }       # one command line as root through a stdin-fed root sh (no nested quoting)
echo "== package/uid"; d "dumpsys package $P" | grep -E "userId=|versionCode=|flags=|dataDir=" | head -4
echo "pid=$(d "pidof $P")"
echo "== runtime grants"; d "dumpsys package $P" | sed -n '/runtime permissions:/,/disabledComponents\|enabledComponents\|^$/p' | grep -E "permission\." | head -8
echo "== data dirs"; for p in /data/data/$P /data/user/0/$P /data/user_de/0/$P; do r "stat -c '%n|inode=%i|uid=%u|gid=%g|mode=%a|%C' $p"; done
echo "== system-side"; echo "jobscheduler_lines=$(d 'dumpsys jobscheduler' | grep -c "$P")"; echo "notification_channel_lines=$(d 'dumpsys notification' | grep "$P" | grep -c NotificationChannel)"; echo "standby_bucket=$(d "am get-standby-bucket $P")"; echo "appops:"; d "appops get $P" | head -6; echo "keystore2_entries=unknown (not enumerable on Android 14)"
echo "== data tree"; r "cd /data/data/$P && find . -exec stat -c '%F|%s|%a|%u|%g|%C|%n' {} +" | sort -t'|' -k7
