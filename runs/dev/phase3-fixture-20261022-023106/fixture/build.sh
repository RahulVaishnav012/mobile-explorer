#!/bin/bash
# Reproducible build of the ME state fixture. Needs: Android SDK build-tools (aapt2, d8, zipalign, apksigner), platform android-29, a JDK with the
# jdk.compiler module (no ct.sym in this JRE, so -source/-target 17 instead of --release; used as `java -m jdk.compiler/com.sun.tools.javac.Main`), keytool, python3.
# Usage: ./build.sh <fresh-output-dir>   (the directory must not exist; nothing is deleted). Result: <out>/me-fixture-statelab.apk
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$1"
[ ! -e "$OUT" ] || { echo "output directory exists: $OUT" >&2; exit 2; }
mkdir -p "$OUT/gen" "$OUT/classes"
SDK="${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}"; BT="$SDK/build-tools/${BUILD_TOOLS:-36.1.0}"; AJ="$SDK/platforms/android-29/android.jar"
"$BT/aapt2" compile --dir "$HERE/res" -o "$OUT/compiled.zip"
"$BT/aapt2" link -I "$AJ" --manifest "$HERE/AndroidManifest.xml" --java "$OUT/gen" --min-sdk-version 24 --target-sdk-version 29 --version-code 1 --version-name 1.0 -o "$OUT/base.unsigned.apk" "$OUT/compiled.zip"
# argument files (one quoted path per line) because the project path contains a space
find "$HERE/src" "$OUT/gen" -name '*.java' | sed 's/.*/"&"/' > "$OUT/sources.txt"
java -m jdk.compiler/com.sun.tools.javac.Main -source 17 -target 17 -Xlint:-options -cp "$AJ" -d "$OUT/classes" @"$OUT/sources.txt"
mapfile -t CLS < <(find "$OUT/classes" -name '*.class')
"$BT/d8" --min-api 24 --lib "$AJ" --output "$OUT" "${CLS[@]}"
python3 - "$OUT" <<'PY'
import sys, zipfile, shutil
o = sys.argv[1]
shutil.copy(o + "/base.unsigned.apk", o + "/with-dex.apk")
with zipfile.ZipFile(o + "/with-dex.apk", "a", zipfile.ZIP_DEFLATED) as z:
    z.write(o + "/classes.dex", "classes.dex")
PY
"$BT/zipalign" -p -f 4 "$OUT/with-dex.apk" "$OUT/aligned.apk"
# A throwaway debug key for this fixture only (not a secret of any value); created next to the output.
keytool -genkeypair -keystore "$OUT/debug.keystore" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=ME Fixture Debug" >/dev/null 2>&1
"$BT/apksigner" sign --ks "$OUT/debug.keystore" --ks-pass pass:android --key-pass pass:android --out "$OUT/me-fixture-statelab.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT/me-fixture-statelab.apk"
sha256sum "$OUT/me-fixture-statelab.apk"
