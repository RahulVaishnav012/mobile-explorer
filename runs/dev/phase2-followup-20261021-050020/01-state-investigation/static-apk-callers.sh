export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64; AZ=/home/kali/Android/Sdk/cmdline-tools/latest/bin/apkanalyzer
APK=/home/kali/.me-runs/me-20261021T034650-b2671a39/lifecycle/apk/base.apk
echo "## who references the helper class b3nac.injuredandroid.j (smali type Lb3nac/injuredandroid/j;)"
for C in $($AZ dex packages --defined-only $APK 2>/dev/null | grep -E "^C d " | awk '{print $NF}' | grep -E "^b3nac\.injuredandroid\." | grep -v -E "\.R\$|\.R$|BuildConfig"); do
  N=$($AZ dex code --class "$C" $APK 2>/dev/null | grep -c "Lb3nac/injuredandroid/j;")
  [ "$N" -gt 0 ] && echo "  $C : $N reference(s)"
done
echo "## what class j does (method names/signatures only)"; $AZ dex code --class b3nac.injuredandroid.j $APK 2>/dev/null | grep -E "^\.method|MasterKeys|EncryptedSharedPreferences|\.field" | head -20
echo "## SettingsActivity / FlagsOverview: methods touching encrypted prefs"; for C in SettingsActivity FlagsOverview; do echo " [$C]"; $AZ dex code --class b3nac.injuredandroid.$C $APK 2>/dev/null | grep -E "^\.method|MasterKeys|EncryptedSharedPreferences|injuredandroid\.encrypted" | head -12; done
