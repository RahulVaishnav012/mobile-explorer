A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554
echo "LOG_MARKER=$($A -s $S shell "date '+%m-%d %H:%M:%S.000'" </dev/null | tr -d '\r')"
$A -s $S shell input swipe 540 1700 540 500 400 </dev/null; sleep 1.5
echo "---UIDUMP---"; $A -s $S shell uiautomator dump /dev/stdout </dev/null 2>/dev/null | tr -d '\r' | sed 's/UI hierarchy dumped to.*//'
