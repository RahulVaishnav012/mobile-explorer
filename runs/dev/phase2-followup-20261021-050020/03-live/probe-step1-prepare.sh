# Operator step (outside the skill): BACK key events until the target app has left the foreground, then record a log marker.
A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid
fgnow(){ $A -s $S shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity | tr -d '\r'; }
echo "before: $(fgnow | cut -c1-110)"; n=0
while [ $n -lt 8 ]; do case "$(fgnow)" in *"$P/"*) $A -s $S shell input keyevent 4 </dev/null; n=$((n+1)); sleep 1;; *) break;; esac; done
echo "BACK presses: $n"; echo "after: $(fgnow | cut -c1-110)"
echo "keystore names for uids 10150/10155 BEFORE: [$($A -s $S shell "su 0 sh -c 'ls /data/misc/keystore/user_0 | grep -E \"^1015[05]_\"'" </dev/null | tr -d '\r' | tr '\n' ' ')]"
echo "prefs BEFORE: $($A -s $S shell "su 0 sh -c 'ls -ln /data/data/$P/shared_prefs; sha256sum /data/data/$P/shared_prefs/*'" </dev/null | tr -d '\r' | awk 'NR>1{print substr($0,1,100)}' | tr '\n' ' ')"
echo "LOG_MARKER=$($A -s $S shell date '+%m-%d %H:%M:%S.000' </dev/null | tr -d '\r')"
