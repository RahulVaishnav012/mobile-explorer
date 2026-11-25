export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64; AZ=/home/kali/Android/Sdk/cmdline-tools/latest/bin/apkanalyzer
APK=/home/kali/.me-runs/me-20261021T034650-b2671a39/lifecycle/apk/base.apk
echo "apk: $(sha256sum $APK | cut -c1-16)  size $(stat -c %s $APK)"
echo "## string evidence in dex (names only)"; unzip -p $APK 'classes*.dex' 2>/dev/null | strings -n 8 | grep -E "^b3nac\.injuredandroid\.encrypted$|androidx/security/crypto/EncryptedSharedPreferences;|MasterKeys|androidx/security/crypto/MasterKey" | sort | uniq -c | head
echo "## app classes (defined)"; $AZ dex packages --defined-only $APK 2>/dev/null | grep -E "^C d .*b3nac\.injuredandroid\.[A-Za-z0-9_$]+\s*$" | awk '{print $NF}' | sed 's/.*\.//' | head -80 | tr '\n' ' '; echo
echo "## classes whose code mentions the encrypted prefs file / EncryptedSharedPreferences"
for C in $($AZ dex packages --defined-only $APK 2>/dev/null | grep -E "^C d " | awk '{print $NF}' | grep -E "^b3nac\.injuredandroid\." | grep -v -E "\.R\$|\.R$|BuildConfig"); do
  $AZ dex code --class "$C" $APK 2>/dev/null | grep -q -i -E "EncryptedSharedPreferences|injuredandroid\.encrypted|MasterKey" && echo "  USES: $C"
done
echo done
