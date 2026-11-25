A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
D "su 0 sh -c 'rm -f /data/misc/keychain/cacerts-added/c8750f0d.0; rmdir /data/misc/keychain/cacerts-added; ls -laZ /data/misc/keychain'"
echo "proxy now: $(D 'settings get global http_proxy')"; "$A" -s $S reverse --list </dev/null; echo "(rev end)"
ps -eo pid,args | grep -E "[m]itmdump" | cut -c1-120
