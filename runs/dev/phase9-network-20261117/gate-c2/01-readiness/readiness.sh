A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "== time"; date -u +%FT%TZ; uptime -p
echo "== adb server (execution host)"; "$A" version | head -1; ps -eo pid,etime,args | grep -E "[a]db .*fork-server|[a]db -L" | cut -c1-120; "$A" devices -l | tail -n +2
echo "== emulator process / avd"; ps -eo pid,etime,args | grep "[q]emu-system" | cut -c1-200; "$A" -s $S emu avd name </dev/null 2>&1 | tr -d '\r' | head -1
echo "== boot (reboot check)"; D "uptime"; D "getprop sys.boot_completed"
echo "== proxy settings"; for k in http_proxy global_http_proxy_host global_http_proxy_port global_http_proxy_exclusion_list global_proxy_pac_url; do echo "$k=$(D "settings get global $k")"; done
echo "== adb reverse mappings (device) and forwards (host)"; "$A" -s $S reverse --list </dev/null 2>&1; echo "(end reverse)"; "$A" forward --list; echo "(end forward)"
echo "== fixture identity"; D "pm list packages me.fixture.netlab"; P=$(D "pm path me.fixture.netlab" | sed 's/package://'); echo "path=$P"; D "su 0 sha256sum $P"; D "dumpsys package me.fixture.netlab | grep -E 'versionName|versionCode|firstInstallTime|lastUpdateTime|requested permissions' -A0 | head -5"; D "dumpsys package me.fixture.netlab | grep -A3 'requested permissions' | head -4"
echo "== host copy of the APK"; sha256sum ~/me-engines/netlab-server/base.apk
echo "== ME CA (public only)"; openssl x509 -in ~/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem -noout -subject -fingerprint -sha256 -enddate; ls -la ~/me-engines/mitmproxy-conf | awk '{print $1,$NF}' | tail -n +2
echo "== system CA mount state"; Z=$(D "pidof zygote64" | awk '{print $1}'); echo "zygote=$Z"; D "su 0 nsenter --mount=/proc/$Z/ns/mnt -- sh -c 'ls /apex/com.android.conscrypt/cacerts | wc -l; ls -lnZ /apex/com.android.conscrypt/cacerts/c8750f0d.0 2>&1'"; D "su 0 ls /data/local/tmp/me-ca 2>&1 | tr '\n' ' '"
echo "== mitmdump install"; ~/me-engines/mitmproxy/bin/mitmdump --version | head -2
echo "== ports and leftovers on the host"; ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\n' ' '; echo; ps -eo args | grep -E "[m]itmdump|[f]ixture_server|[p]assive.sh" | wc -l
for p in 18080 18081 18443; do ss -ltn | grep -q ":$p " && echo "$p BUSY" || echo "$p free"; done
echo "== server cert (fixture) fingerprint"; openssl x509 -in ~/me-engines/netlab-server/server-cert.pem -noout -subject -fingerprint -sha256 -ext subjectAltName 2>&1 | head -4
