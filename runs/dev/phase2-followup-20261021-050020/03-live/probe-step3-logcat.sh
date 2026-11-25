A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid; MARK="10-21 14:59:05.000"
L(){ $A -s $S shell "logcat -d -v time -T '$MARK' $1" </dev/null 2>&1 | tr -d '\r'; }
echo "device now: $($A -s $S shell date </dev/null | tr -d '\r')   marker: $MARK"
echo "## lines since marker (main+system+crash): $(L '-b main -b system -b crash' | wc -l)"
echo "## app-related activity manager lines (start/displayed/crash/died), activity names only:"
L '-b main -b system -b crash' | grep -E "ActivityTaskManager|ActivityManager" | grep -i -E "b3nac|FlagsOverview" | sed 's/[[:space:]]\+/ /g' | cut -c1-210 | head -25
echo "## decryption / keystore / crash indicators since marker (counts):"
for PAT in "AEADBadTag" "InvalidProtocolBufferException" "GeneralSecurityException" "KeyStoreException" "UnrecoverableKey" "androidx.security" "MasterKey" "EncryptedSharedPreferences" "FATAL EXCEPTION" "AndroidRuntime" "Process: $P" "keystore"; do
  echo "   $PAT: $(L '-b main -b system -b crash' | grep -c -i -E "$PAT")"
done
echo "## matching lines (exception class names and the app process only; first 20):"
L '-b main -b system -b crash' | grep -i -E "AEADBadTag|InvalidProtocolBuffer|GeneralSecurity|KeyStoreException|UnrecoverableKey|androidx\.security|MasterKey|EncryptedSharedPreferences|FATAL EXCEPTION|Process: $P" | cut -c1-220 | head -20
echo "## foreground / pids now"; echo "fg: $($A -s $S shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity | tr -d '\r' | cut -c1-110)"; echo "pids: [$($A -s $S shell pidof $P </dev/null | tr -d '\r')]"
echo "keystore names for uids 10150/10155 AFTER: [$($A -s $S shell "su 0 sh -c 'ls /data/misc/keystore/user_0 | grep -E \"^1015[05]_\"'" </dev/null | tr -d '\r' | tr '\n' ' ')]"
echo "prefs AFTER: $($A -s $S shell "su 0 sh -c 'ls -ln /data/data/$P/shared_prefs; sha256sum /data/data/$P/shared_prefs/*'" </dev/null | tr -d '\r' | awk 'NR>1{print substr($0,1,100)}' | tr '\n' ' ')"
