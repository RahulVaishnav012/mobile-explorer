A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "before:"; D "su 0 ls -laZ /data/misc/keychain /data/misc/user/0 2>&1 | head -14"
