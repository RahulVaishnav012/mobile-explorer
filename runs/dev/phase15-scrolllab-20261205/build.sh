#!/bin/bash
# Build the ScrollLab fixture APK with the plain SDK tools already installed (no Gradle, no AndroidX, no network, no installation). Run from this directory.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}"; BT="${BUILD_TOOLS:-$SDK/build-tools/36.1.0}"; JAR="${ANDROID_JAR:-$SDK/platforms/android-29/android.jar}"
JAVAC="${JAVAC:-/opt/android-studio/jbr/bin/javac}"; JAVA="${JAVA:-/opt/android-studio/jbr/bin/java}"; KEYTOOL="${KEYTOOL:-/opt/android-studio/jbr/bin/keytool}"
OUT="${1:-$HERE/build}"; rm -rf "$OUT"; mkdir -p "$OUT/classes" "$OUT/dex" "$OUT/modelclasses"
# 1 the model test on a JVM (no Android classes)
"$JAVAC" --release 8 -Xlint:-options -d "$OUT/modelclasses" "$HERE/source/me/fixture/scrolllab/ScrollModel.java" "$HERE/model-test/ModelTest.java"
"$JAVA" -cp "$OUT/modelclasses" ModelTest | tee "$OUT/model-test.txt"
# 2 the APK
"$BT/aapt2" link -o "$OUT/unsigned-resources.apk" -I "$JAR" --manifest "$HERE/source/AndroidManifest.xml" --min-sdk-version 24 --target-sdk-version 29 --version-code 1 --version-name 1.0
mapfile -t SRC < <(find "$HERE/source" -name '*.java')
"$JAVAC" --release 8 -Xlint:-options -cp "$JAR" -d "$OUT/classes" "${SRC[@]}"
mapfile -t CLS < <(find "$OUT/classes" -name '*.class')
"$BT/d8" --lib "$JAR" --release --min-api 24 --output "$OUT/dex" "${CLS[@]}"
cp "$OUT/unsigned-resources.apk" "$OUT/unsigned.apk"
( cd "$OUT/dex" && zip -q -j "$OUT/unsigned.apk" classes.dex )
"$BT/zipalign" -f -p 4 "$OUT/unsigned.apk" "$OUT/aligned.apk"
# a throw-away debug key for THIS fixture only (generated here, never shared with another app, not a secret of anything)
[ -f "$HERE/fixture-debug.keystore" ] || "$KEYTOOL" -genkeypair -keystore "$HERE/fixture-debug.keystore" -storepass fixture-debug -keypass fixture-debug -alias scrolllab -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=ScrollLab fixture, O=ME test"
"$BT/apksigner" sign --ks "$HERE/fixture-debug.keystore" --ks-pass pass:fixture-debug --key-pass pass:fixture-debug --ks-key-alias scrolllab --out "$OUT/base.apk" "$OUT/aligned.apk"
"$BT/apksigner" verify --verbose --print-certs "$OUT/base.apk" > "$OUT/signature.txt"; grep -E "^Verifies|Verified using v[23] " "$OUT/signature.txt"
sha256sum "$OUT/base.apk" | tee "$OUT/base.apk.sha256"
