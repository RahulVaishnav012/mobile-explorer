#!/bin/bash
# runs ON the execution host: independent tool evidence for owner-supplied APKs (read-only; these are expectations, not ME findings)
B=~/Android/Sdk/build-tools/37.0.0-rc2
for f in ~/Downloads/InjuredAndroid.apk ~/Downloads/noor_academy.apk; do
  echo "######## $f"; ls -la "$f" | awk '{print "size", $5, "mtime", $6, $7, $8}'; echo "sha256 $(sha256sum "$f" | cut -d' ' -f1)"
  echo "--- apksigner"; $B/apksigner verify --print-certs -v "$f" 2>&1 | grep -E "Verifies|Verified using|Number of signers|certificate SHA-256|WARNING|ERROR" | head -12
  echo "--- badging (selected)"; $B/aapt2 dump badging "$f" 2>&1 | grep -E "^package:|sdkVersion|targetSdkVersion|compileSdk|launchable-activity|^uses-permission|native-code|locales:|densities:" | cut -c1-200
  echo "--- manifest element counts"; for t in activity activity-alias service receiver provider uses-permission permission meta-data uses-library intent-filter; do echo "$t=$($B/aapt2 dump xmltree --file AndroidManifest.xml "$f" 2>/dev/null | grep -c "^ *E: $t ")"; done
  echo "--- manifest attributes of interest"; $B/aapt2 dump xmltree --file AndroidManifest.xml "$f" 2>/dev/null | grep -E "debuggable|allowBackup|usesCleartextTraffic|networkSecurityConfig|extractNativeLibs|android:exported|testOnly|isSplit|split|requestLegacyExternalStorage" | sed 's#http://schemas.android.com/apk/res/android:##' | cut -c1-170 | sort | uniq -c | sort -rn | head -20
  echo "--- archive summary"; unzip -l "$f" | awk 'NR>3 && $4!="" {n=split($4,a,"/"); k=(n>1? a[1]"/" : $4); c[k]++; s[k]+=$1} END{for(k in c) printf "%s %d entries %d bytes\n", k, c[k], s[k]}' | sort | head -30
  echo "--- dex and native and markers"; unzip -Z1 "$f" | grep -E "\.dex$|^lib/|assets/flutter_assets|libflutter|libapp\.so|libhermes|index\.android\.bundle|libreactnative|assets/www|libunity|assemblies/|\.kotlin_module$" | sed -E 's#(lib/[^/]+/).*#\1...#' | sort | uniq -c | sort -rn | head -20
  echo "--- res/xml and config-specific dirs"; unzip -Z1 "$f" | grep -E "^res/xml|^res/values|^res/raw|network_security|file_paths" | sed -E 's#/[^/]*$#/#' | sort | uniq -c | head -15
  echo "--- resource configs (aapt2 dump configurations)"; $B/aapt2 dump configurations "$f" 2>&1 | head -15 | cut -c1-80; $B/aapt2 dump configurations "$f" 2>&1 | wc -l
done
