#!/bin/bash
# Build the NetLab fixture APK with the plain SDK tools (no Gradle, no AndroidX, no network). Run from this directory. Output: ./build/base.apk (not installed by this script).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}"; BT="${BUILD_TOOLS:-$SDK/build-tools/36.1.0}"; JAR="${ANDROID_JAR:-$SDK/platforms/android-29/android.jar}"
JAVAC="${JAVAC:-/opt/android-studio/jbr/bin/javac}"; KEYTOOL="${KEYTOOL:-/opt/android-studio/jbr/bin/keytool}"
OUT="${1:-$HERE/build}"; rm -rf "$OUT"; mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/res"
"$BT/aapt2" compile --dir "$HERE/source/res" -o "$OUT/res.zip"
"$BT/aapt2" link -o "$OUT/unsigned-resources.apk" -I "$JAR" --manifest "$HERE/source/AndroidManifest.xml" -R "$OUT/res.zip" --min-sdk-version 24 --target-sdk-version 29 --version-code 1 --version-name 1.0
mapfile -t SRC < <(find "$HERE/source" -name '*.java')
"$JAVAC" --release 8 -Xlint:-options -cp "$JAR" -d "$OUT/classes" "${SRC[@]}"
mapfile -t CLS < <(find "$OUT/classes" -name '*.class')
"$BT/d8" --lib "$JAR" --release --min-api 24 --output "$OUT/dex" "${CLS[@]}"
cp "$OUT/unsigned-resources.apk" "$OUT/unsigned.apk"
( cd "$OUT/dex" && zip -q -j "$OUT/unsigned.apk" classes.dex )
"$BT/zipalign" -f -p 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
[ -f "$HERE/fixture-debug.keystore" ] || "$KEYTOOL" -genkeypair -keystore "$HERE/fixture-debug.keystore" -storepass fixture-debug -keypass fixture-debug -alias fixture -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=NetLab fixture, O=Mobile Explorer tests" >/dev/null 2>&1
"$BT/apksigner" sign --ks "$HERE/fixture-debug.keystore" --ks-pass pass:fixture-debug --key-pass pass:fixture-debug --ks-key-alias fixture --out "$OUT/base.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose "$OUT/base.apk" | head -4
sha256sum "$OUT/base.apk" | tee "$OUT/base.apk.sha256"
