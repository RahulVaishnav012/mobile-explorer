# Operator step (outside the skill): BACK key events only, until the target app has left the foreground.
A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid
fgnow(){ $A -s $S shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity | tr -d '\r'; }
echo "before: $(fgnow | cut -c1-120)"
n=0
while [ $n -lt 8 ]; do
  case "$(fgnow)" in *"$P/"*) $A -s $S shell input keyevent 4 </dev/null; n=$((n+1)); sleep 1;; *) break;; esac
done
echo "BACK presses: $n"; echo "after: $(fgnow | cut -c1-120)"
