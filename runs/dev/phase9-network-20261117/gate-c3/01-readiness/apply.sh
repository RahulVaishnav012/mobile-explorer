A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
echo "JOURNAL before: mode=$(D 'settings get global captive_portal_mode') detect=$(D 'settings get global captive_portal_detection_enabled') (null means the key was unset: restore = delete)"
D "settings put global captive_portal_mode 0"; D "settings put global captive_portal_detection_enabled 0"
echo "after: mode=$(D 'settings get global captive_portal_mode') detect=$(D 'settings get global captive_portal_detection_enabled')"
D "svc wifi disable"; sleep 4; D "svc wifi enable"; sleep 12
D "dumpsys connectivity | grep -oE 'ni\{WIFI[^}]*\}|VALIDATED' | sort | uniq -c"
D "dumpsys connectivity | grep -c 'Capabilities:.*VALIDATED.*SSID'"
D "ping -c1 -W3 8.8.8.8 | tail -2"
