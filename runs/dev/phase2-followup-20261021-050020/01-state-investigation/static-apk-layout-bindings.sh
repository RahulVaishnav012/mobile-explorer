APK=/home/kali/.me-runs/me-20261021T034650-b2671a39/lifecycle/apk/base.apk; AAPT=/home/kali/Android/Sdk/build-tools/34.0.0/aapt2
echo "## layout/menu files that mention the handler goToFlagFlagsOverview or goToFlagsOverview (names only)"
for f in $($AAPT dump resources $APK 2>/dev/null | grep -E "^\s+\(\) \(file\) res/(layout|menu)[^ ]*\.xml" | awk '{print $3}'); do
  if $AAPT dump xmltree $APK --file "$f" 2>/dev/null | grep -q -i "FlagsOverview"; then echo "  $f"; $AAPT dump xmltree $APK --file "$f" 2>/dev/null | grep -i -B6 -A3 "goToFlagFlagsOverview" | grep -E "E: |onClick|text|id\(|contentDescription|title|icon" | sed 's/^ *//' | cut -c1-150 | head -14; fi
done
echo "## strings for the menu items and the flags overview"; $AAPT dump strings $APK 2>/dev/null | grep -i -E "overview|settings|contact" | head -6
