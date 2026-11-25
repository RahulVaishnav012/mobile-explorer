A=/home/kali/Desktop/Android/Sdk/platform-tools/adb
A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; X=/sdcard/me-probe-dump-20261021.xml
$A -s $S shell "uiautomator dump $X" </dev/null >/dev/null 2>&1
echo "---UIDUMP---"; $A -s $S shell "cat $X" </dev/null | tr -d '\r'
$A -s $S shell "rm -f $X" </dev/null; echo "---REMOVED: $($A -s $S shell "ls $X 2>&1" </dev/null | tr -d '\r')"
