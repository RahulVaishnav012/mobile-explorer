A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "== cmdline"; D "su 0 cat /proc/cmdline" | tr ' ' '\n' | grep -iE "verity|avb|dm|slot|verified|dynamic|super|androidboot.hardware|qemu" | head -20
echo "== props"; for p in ro.boot.dynamic_partitions ro.boot.hardware ro.build.system_root_image ro.apex.updatable ro.product.cpu.abi persist.sys.apex ro.boot.avb_version ro.boot.vbmeta.device_state init.svc.apexd; do echo "$p=$(D "getprop $p")"; done
echo "== mounts"; D "su 0 sh -c 'mount | grep -E \" / | /system | /system_ext | /product | /vendor | /data | /apex/com.android.conscrypt\"'" | cut -c1-170
echo "== block/mapper"; D "su 0 ls /dev/block/mapper"
echo "== conscrypt apex"; D "su 0 sh -c 'ls -la /apex/ | grep conscrypt; ls /system/apex | grep -i conscrypt; ls -la /data/apex/active /data/apex/decompressed 2>&1 | head; ls -la /data/misc/apexdata/com.android.conscrypt 2>&1 | head; ls -la /data/misc/keychain 2>&1 | head'"
echo "== system cacerts dir"; D "su 0 sh -c 'ls /system/etc/security/cacerts | wc -l; ls -ld /system/etc/security/cacerts; readlink -f /system/etc/security/cacerts'"
echo "== remount capability (read-only probes)"; D "su 0 sh -c 'which remount; getprop ro.boot.verifiedbootstate; getprop partition.system.verified; getprop partition.system.verified.hash_alg; getprop ro.boot.veritymode; mount | grep -c overlay; ls /sys/fs/overlayfs 2>&1 | head -2; ls -ld /system'"
echo "== sepolicy mode"; D "getenforce"
echo "== init rc dirs writable?"; D "su 0 sh -c 'ls -ld /system/etc/init /vendor/etc/init /data/local/tmp /data/adb 2>&1; ls /data/adb 2>&1 | head'"
echo "== conscrypt jar store paths"; D "su 0 sh -c 'cd /data/local/tmp; ls /apex/com.android.conscrypt/javalib/; unzip -p /apex/com.android.conscrypt/javalib/conscrypt.jar classes.dex 2>/dev/null | strings | grep -iE \"cacerts|apexdata|misc/keychain|/etc/security\" | sort -u | head -12'"
