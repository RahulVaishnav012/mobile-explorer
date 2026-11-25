export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64; AZ=/home/kali/Android/Sdk/cmdline-tools/latest/bin/apkanalyzer
APK=/home/kali/.me-runs/me-20261021T034650-b2671a39/lifecycle/apk/base.apk
echo "## which classes start FlagsOverview or SettingsActivity (references by type)"
for C in $($AZ dex packages --defined-only $APK 2>/dev/null | grep -E "^C d " | awk '{print $NF}' | grep -E "^b3nac\.injuredandroid\." | grep -v -E "\.R\$|\.R$|BuildConfig"); do
  for T in FlagsOverview SettingsActivity; do
    N=$($AZ dex code --class "$C" $APK 2>/dev/null | grep -c "Lb3nac/injuredandroid/$T;")
    [ "$N" -gt 0 ] && echo "  $C -> $T ($N)"
  done
done
echo "## MainActivity: menu / click handlers (method names and activity targets)"
$AZ dex code --class b3nac.injuredandroid.MainActivity $APK 2>/dev/null | grep -E "^\.method|const-class|Lb3nac/injuredandroid/(FlagsOverview|SettingsActivity|ContactActivity|[A-Za-z]*Activity);|fav|onOptionsItemSelected" | head -40
echo "## resource names containing fav / overview (from the resource table, names only)"
/home/kali/Android/Sdk/build-tools/34.0.0/aapt2 dump resources $APK 2>/dev/null | grep -i -E "id/fav|overview|menu/" | head -8
