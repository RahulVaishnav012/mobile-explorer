A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "== host time"; date -u +%FT%TZ; uptime
echo "== emulator processes"; ps -eo pid,etime,args | grep -E "[q]emu-system" | cut -c1-260
echo "== adb devices"; "$A" devices -l | tail -n +2
echo "== avd identity"; "$A" -s $S emu avd name </dev/null 2>&1 | tr -d '\r' | head -3
echo "== props"; for k in ro.build.version.release ro.build.version.sdk ro.build.version.security_patch ro.build.type ro.build.tags ro.debuggable ro.secure ro.boot.verifiedbootstate ro.boot.veritymode ro.product.model sys.boot_completed ro.boot.qemu.avd_name; do echo "$k=$(D "getprop $k")"; done
echo "== proxy settings"; for k in http_proxy global_http_proxy_host global_http_proxy_port global_http_proxy_exclusion_list global_proxy_pac_url; do echo "$k=$(D "settings get global $k")"; done
echo "== root"; D "id"; D "su 0 id"
echo "== selinux"; D "getenforce"
echo "== mounts (system, apex, cacerts)"; D "su 0 sh -c 'mount | grep -E \" /system | / | /apex/com.android.conscrypt| /system/etc\"'"
echo "== system partition rw?"; D "su 0 sh -c 'touch /system/.me_probe 2>&1 && rm /system/.me_probe && echo writable || echo not-writable'"
echo "== conscrypt apex"; D "su 0 sh -c 'ls -ld /apex/com.android.conscrypt /apex/com.android.conscrypt/cacerts; ls /apex | grep -i conscrypt; ls /apex/com.android.conscrypt/cacerts | wc -l'"
echo "== system cacerts dir"; D "su 0 sh -c 'ls -ldZ /system/etc/security/cacerts; ls /system/etc/security/cacerts | wc -l; ls -lZ /system/etc/security/cacerts | head -3'"
echo "== user cacerts"; D "su 0 sh -c 'ls -laZ /data/misc/user/0/ 2>&1 | head -8; ls -la /data/misc/user/0/cacerts-added 2>&1 | head -3'"
echo "== apex package info"; D "pm list packages --apex-only 2>/dev/null | grep -i conscrypt; dumpsys package com.android.conscrypt 2>/dev/null | grep -m3 -E 'versionName|versionCode|codePath'"
echo "== cacerts apex mountns"; D "su 0 sh -c 'cat /proc/mounts | grep -E \"conscrypt|cacerts\"'"
echo "== zygote mount namespaces (does the apex bind mount propagate?)"; D "su 0 sh -c 'for p in \$(pidof zygote64 zygote); do echo zygote \$p; readlink /proc/\$p/ns/mnt; done; echo init; readlink /proc/1/ns/mnt'"
echo "== overlay/other"; D "su 0 sh -c 'ls /data/adb 2>&1 | head; which magisk 2>&1'"
echo "== packages not-system"; D "pm list packages -3"
echo "== host ports and tools"; ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\n' ' '; echo; ls ~/me-engines 2>&1; python3 --version; command -v mitmdump || echo no-mitmdump
