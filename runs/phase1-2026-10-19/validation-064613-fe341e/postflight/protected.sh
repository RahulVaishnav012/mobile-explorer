A=/home/kali/Android/Sdk/platform-tools/adb
echo "device: $($A devices </dev/null | awk 'NR>1&&$2=="device"{print $1}')"
echo "packages total: $($A shell pm list packages </dev/null | wc -l); target installed: $($A shell pm list packages b3nac.injuredandroid </dev/null | tr -d '\r')"
echo "helper pkgs (io.appium): $($A shell pm list packages </dev/null | grep -c io.appium)"
echo "emulator process: $(pgrep -f '[q]emu-system.*-avd' | tr '\n' ' ')"
echo "me-engines: $(ls ~/me-engines | tr '\n' ' ')"; echo "backup: $(ls ~/me-engines/backup | tr '\n' ' ')"; echo ".maestro: $(ls ~/.maestro | tr '\n' ' ')"
echo "locks: [$(ls ~/.me-locks | tr '\n' ' ')] hidden flock: $(ls -A ~/.me-locks | tr '\n' ' ')"
echo "forwards: $($A forward --list </dev/null | grep -c tcp); owned: $(for e in /proc/[0-9]*/environ; do grep -qaz '^ME_RUN_ID=' $e 2>/dev/null && echo 1; done | wc -l); appium: $(pgrep -fc '[a]ppium/node_modules'); ui2: $($A shell ps -A </dev/null | grep -c io.appium.uiautomator2.server)"
echo "leftover diag/decoy files: $(ls /tmp/me_diag_* /tmp/me_canary_* 2>/dev/null | wc -l); decoy sleeps: $(pgrep -fc 'sleep 6[0-9][0-9]\.')"
