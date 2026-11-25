A=/home/kali/Android/Sdk/platform-tools/adb; S=emulator-5554; P=b3nac.injuredandroid
sh_(){ $A -s $S shell "$@" </dev/null 2>&1 | tr -d '\r'; }
echo "## pm path (split APKs show as several lines)"; sh_ pm path $P
echo "## dumpsys package: version/uid/flags/signing/install times"; sh_ dumpsys package $P | grep -E "versionCode|versionName|userId=|flags=|firstInstallTime|lastUpdateTime|installerPackageName|signatures|Signing|apkSigningVersion|signing|codePath|dataDir|primaryCpuAbi|targetSdk|minSdk|splits|installed=|stopped=|enabled=" | head -30
echo "## requested/granted permissions (names only)"; sh_ dumpsys package $P | sed -n '/requested permissions:/,/^$/p' | head -25
echo "## on-device tools"; for t in su tar sha256sum find stat chown restorecon toybox; do printf "%s: " $t; sh_ "which $t || command -v $t || echo MISSING"; done
echo "## su identity"; sh_ "su 0 id" | cut -c1-80
echo "## data dir (names/sizes only)"; sh_ "su 0 sh -c 'ls -ld /data/data/$P; cd /data/data/$P && find . -maxdepth 3 | sort | head -60; echo; du -sk /data/data/$P'"
echo "## external app dirs"; sh_ "ls -ld /sdcard/Android/data/$P /sdcard/Android/obb/$P 2>&1"
echo "## shared_prefs: is it AndroidX EncryptedSharedPreferences? (marker NAME present, values not shown)"; sh_ "su 0 sh -c 'grep -c __androidx_security_crypto_encrypted_prefs /data/data/$P/shared_prefs/*.xml 2>&1'"
echo "## keystore files for this uid"; sh_ "su 0 sh -c 'ls /data/misc/keystore/user_0 2>&1 | head -5'" 
echo "## existing OLD backup (must stay untouched)"; ls -l ~/me-engines/backup/; tar -tf ~/me-engines/backup/injuredandroid-data-before-clear.tar 2>&1 | head -5; sha256sum ~/me-engines/backup/injuredandroid-data-before-clear.tar
echo "## host free space"; df -h ~ | tail -1
