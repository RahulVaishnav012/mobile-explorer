A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
date -u +%FT%TZ; "$A" devices -l | tail -n +2
echo "== qemu"; ps -eo pid,etime,args | grep "[q]emu-system" | cut -c1-170; "$A" -s $S emu avd name </dev/null 2>&1 | head -1 | tr -d '\r'
echo "== boot"; D "uptime"; D "getprop sys.boot_completed"; D "getprop ro.build.fingerprint"; D "getprop ro.boot.verifiedbootstate"; D "getprop ro.boot.veritymode"; D "getprop ro.debuggable"; D "getprop ro.build.type"
echo "== proxy"; for k in http_proxy global_http_proxy_host global_http_proxy_port captive_portal_mode captive_portal_detection_enabled; do echo "$k=$(D "settings get global $k")"; done
echo "== reverse"; "$A" -s $S reverse --list </dev/null; echo "(end)"
echo "== mitmdump processes"; ps -eo pid,ppid,etime,user,args | grep -E "[m]itmdump" | cut -c1-260
echo "== listeners"; ss -ltnp 2>/dev/null | grep -E ":(18080|18081|18443|8080) "
echo "== ME CA public fingerprint"; openssl x509 -in ~/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem -noout -subject_hash -fingerprint -sha256 -enddate
ls -la ~/me-engines/mitmproxy-conf | awk '{print $1,$NF}' | tail -n +2
echo "== system CA state (init ns / zygote ns)"; Z=$(D "pidof zygote64" | awk '{print $1}')
D "su 0 sh -c 'echo init: \$(ls /apex/com.android.conscrypt/cacerts | wc -l); ls /apex/com.android.conscrypt/cacerts | grep -c c8750f0d; echo zygote: \$(nsenter --mount=/proc/$Z/ns/mnt -- sh -c \"ls /apex/com.android.conscrypt/cacerts | wc -l; ls /apex/com.android.conscrypt/cacerts | grep c8750f0d\"); ls /system/etc/security/cacerts | wc -l; ls /system/etc/security/cacerts | grep c8750f0d; ls /data/misc/user/0/cacerts-added 2>&1 | head -3; mount | grep -E \"cacerts|conscrypt\" | head -5'"
D "su 0 ls -la /data/local/tmp/me-ca 2>&1 | head -4"
