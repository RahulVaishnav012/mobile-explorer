A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid
d(){ $A -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "## device clock: $(d date)"
echo "## logcat buffers present (read-only: logcat -d; nothing cleared)"; d "logcat -g" | head -6
for B in main crash system; do
  echo "--- buffer $B: total lines $(d "logcat -b $B -d" | wc -l); oldest: $(d "logcat -b $B -d -v time -t 1" | head -1 | cut -c1-30)"
  echo "    matches for decryption/keystore failures: $(d "logcat -b $B -d" | grep -c -i -E 'AEADBadTag|InvalidProtocolBuffer|GeneralSecurityException|KeyStoreException|UnrecoverableKeyException|KeyPermanentlyInvalidated|androidx.security|MasterKey|EncryptedSharedPreferences|Keystore.*b3nac|b3nac.*(Keystore|KeyStore)')"
  d "logcat -b $B -d -v time" | grep -i -E 'AEADBadTag|InvalidProtocolBuffer|GeneralSecurityException|KeyStoreException|UnrecoverableKey|androidx.security|MasterKey|EncryptedSharedPreferences' | head -5 | cut -c1-220
  echo "    app crashes (FATAL EXCEPTION naming the app): $(d "logcat -b $B -d" | grep -c -E 'FATAL EXCEPTION|Process: b3nac.injuredandroid')"
done
echo "## old Phase 0 backup (must stay untouched): contents list only"; tar -tvf ~/me-engines/backup/injuredandroid-data-before-clear.tar 2>&1 | awk '{print $NF}' | sed 's#^\./##' | grep -v '^$' | head -40; echo "   members: $(tar -tf ~/me-engines/backup/injuredandroid-data-before-clear.tar | wc -l); mentions shared_prefs: $(tar -tf ~/me-engines/backup/injuredandroid-data-before-clear.tar | grep -c shared_prefs); mentions encrypted: $(tar -tf ~/me-engines/backup/injuredandroid-data-before-clear.tar | grep -c -i encrypted)"
sha256sum ~/me-engines/backup/injuredandroid-data-before-clear.tar | cut -c1-64
echo "## current keystore entries by uid pattern (names only)"; d "su 0 sh -c 'ls /data/misc/keystore/user_0 | grep -E \"^1015[05]_\"'"
echo "## current data: shared_prefs"; d "su 0 sh -c 'ls -ln /data/data/$P/shared_prefs; sha256sum /data/data/$P/shared_prefs/*'" | awk '{print substr($0,1,120)}'
