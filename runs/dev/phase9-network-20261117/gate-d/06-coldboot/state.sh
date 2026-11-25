A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "label=$LABEL"; date -u +%FT%TZ
echo "boot_completed=$(D 'getprop sys.boot_completed') uptime=$(D uptime | sed 's/,.*//')"
echo "boot_id=$(D 'cat /proc/sys/kernel/random/boot_id')"
echo "qemu_pid=$(pgrep -f 'qemu-system-x86_64.*5556' | head -1) etime=$(ps -o etime= -p $(pgrep -f 'qemu-system-x86_64.*5556' | head -1))"
Z=$(D "pidof zygote64" | awk '{print $1}')
D "su 0 sh -c 'cd /apex/com.android.conscrypt/cacerts; echo init_ns_count=\$(ls | wc -l); echo init_ns_me_ca=\$(ls | grep -c c8750f0d); echo init_ns_stock_sha256_of_hashes=\$(sha256sum * | grep -v c8750f0d | sha256sum | cut -c1-16)'"
D "su 0 sh -c 'nsenter --mount=/proc/$Z/ns/mnt -- sh -c \"cd /apex/com.android.conscrypt/cacerts; echo zygote_ns_count=\\\$(ls | wc -l); echo zygote_ns_me_ca=\\\$(ls | grep -c c8750f0d); echo zygote_ns_stock_hash=\\\$(sha256sum * | grep -v c8750f0d | sha256sum | cut -c1-16); sha256sum c8750f0d.0 2>/dev/null\"'"
D "su 0 sh -c 'echo system_dir_count=\$(ls /system/etc/security/cacerts | wc -l); ls /data/misc/keychain /data/misc/user/0 | head -5; mount | grep -c \"tmpfs.*cacerts\\|me-ca\"'"
echo "proxy=$(D 'settings get global http_proxy') captive=$(D 'settings get global captive_portal_mode')/$(D 'settings get global captive_portal_detection_enabled')"
"$A" -s $S reverse --list </dev/null; echo "(rev end)"
D "pm path com.google.samples.apps.nowinandroid.demo.debug | head -1; dumpsys package com.google.samples.apps.nowinandroid.demo.debug | grep -E 'versionCode|lastUpdateTime' | head -2; su 0 ls /data/data/com.google.samples.apps.nowinandroid.demo.debug | head -4"
echo "ME CA public sha256: $(openssl x509 -in ~/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem -noout -fingerprint -sha256)"; ls -l ~/me-engines/mitmproxy-conf/mitmproxy-ca.pem | awk '{print "private key mode", $1}'
