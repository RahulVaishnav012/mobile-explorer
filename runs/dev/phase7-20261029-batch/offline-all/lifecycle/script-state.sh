D(){ /sdk/platform-tools/adb -s emulator-5554 shell "$1" </dev/null 2>&1 | tr -d '\r'; }

PP=$(D "pm path b3nac.injuredandroid")
echo "apk_paths=$(echo "$PP" | grep '^package:' | sed 's/^package://' | tr '\n' ',')"
if echo "$PP" | grep -q '^package:'; then echo installed=1; else echo installed=0; fi
DS=$(D "dumpsys package b3nac.injuredandroid")
echo "version_code=$(echo "$DS" | grep -m1 -o 'versionCode=[0-9]*' | cut -d= -f2)"
echo "version_name=$(echo "$DS" | grep -m1 'versionName=' | sed 's/.*versionName=//' | tr -d ' ')"
UIDV=$(echo "$DS" | grep -m1 -o 'userId=[0-9]*' | cut -d= -f2); echo "uid=$UIDV"
echo "first_install=$(echo "$DS" | grep -m1 'firstInstallTime=' | sed 's/.*firstInstallTime=//')"
echo "last_update=$(echo "$DS" | grep -m1 'lastUpdateTime=' | sed 's/.*lastUpdateTime=//')"
echo "signatures=$(echo "$DS" | grep -m1 -o 'signatures:\[[0-9a-f,]*\]')"
echo "system=$(echo "$DS" | grep -m1 'flags=' | grep -c 'SYSTEM')"
echo "stopped=$(echo "$DS" | grep -m1 -o 'stopped=[a-z]*' | cut -d= -f2)"
echo "granted=$(echo "$DS" | sed -n '/runtime permissions:/,/^$/p' | grep 'granted=true' | sed 's/^ *//; s/:.*//' | tr '\n' ',')"
echo "foreground=$(D "dumpsys activity activities" | grep -m1 mResumedActivity | sed 's/.* u0 //; s/ .*//')"
echo "pids=$(D "pidof b3nac.injuredandroid" | tr '\n' ' ' | sed 's/ *$//')"
echo "data_dir=$(D "su 0 sh -c 'test -d /data/data/b3nac.injuredandroid && echo 1 || echo 0'")"
echo "keystore_entries=$(D "su 0 sh -c 'ls /data/misc/keystore/user_0 2>/dev/null | grep -c \"^${UIDV}_\"'")"
