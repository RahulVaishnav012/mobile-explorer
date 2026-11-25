A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid; MARK="10-21 15:00:52.000"
echo "removed dump file present? [$($A -s $S shell 'ls /sdcard/me-probe-dump-20261021.xml 2>/dev/null' </dev/null | tr -d '\r')]"
echo "keystore BEFORE tap: [$($A -s $S shell "su 0 sh -c 'ls /data/misc/keystore/user_0 | grep -E \"^1015[05]_\"'" </dev/null | tr -d '\r' | tr '\n' ' ')]"
echo "TAP at 540 1940 (Flags Overview button) at $($A -s $S shell date </dev/null | tr -d '\r')"
$A -s $S shell input tap 540 1940 </dev/null; sleep 4
echo "fg after tap: $($A -s $S shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity | tr -d '\r' | cut -c1-110)"; echo "pids: [$($A -s $S shell pidof $P </dev/null | tr -d '\r')]"
L(){ $A -s $S shell "logcat -d -v time -T '$MARK' $1" </dev/null 2>&1 | tr -d '\r'; }
echo "## activity manager lines for the app since the marker:"; L '-b main -b system -b crash' | grep -E "ActivityTaskManager|ActivityManager" | grep -i -E "b3nac|FlagsOverview" | sed 's/[[:space:]]\+/ /g' | cut -c1-200 | head -12
echo "## indicator counts since the marker:"
for PAT in "FATAL EXCEPTION" "Process: $P" "AEADBadTag" "InvalidProtocolBufferException" "GeneralSecurityException" "KeyStoreException" "UnrecoverableKey" "androidx.security" "MasterKey" "EncryptedSharedPreferences" "keystore" "KeyStore"; do echo "   $PAT: $(L '-b main -b system -b crash' | grep -c -E "$PAT")"; done
echo "## matching lines (exception class names / the app process; first 25):"; L '-b main -b system -b crash' | grep -E "FATAL EXCEPTION|Process: $P|AEADBadTag|InvalidProtocolBuffer|GeneralSecurity|KeyStoreException|UnrecoverableKey|androidx\.security|MasterKey|EncryptedSharedPreferences" | cut -c1-230 | head -25
echo "keystore AFTER tap: [$($A -s $S shell "su 0 sh -c 'ls /data/misc/keystore/user_0 | grep -E \"^1015[05]_\"'" </dev/null | tr -d '\r' | tr '\n' ' ')]"
echo "prefs AFTER: $($A -s $S shell "su 0 sh -c 'ls -ln /data/data/$P/shared_prefs; sha256sum /data/data/$P/shared_prefs/*'" </dev/null | tr -d '\r' | awk 'NR>1{print substr($0,1,100)}' | tr '\n' ' ')"
