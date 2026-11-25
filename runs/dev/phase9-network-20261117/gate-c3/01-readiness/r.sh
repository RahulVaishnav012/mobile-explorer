A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556
D(){ "$A" -s $S shell "$1" </dev/null 2>&1 | tr -d '\r'; }
date -u +%FT%TZ; "$A" devices | tail -n +2; D "getprop sys.boot_completed"
for k in captive_portal_mode captive_portal_detection_enabled captive_portal_http_url captive_portal_https_url http_proxy wifi_on airplane_mode_on; do echo "$k=$(D "settings get global $k")"; done
"$A" -s $S reverse --list </dev/null; echo "(rev end)"
D "pm list packages | grep -iE 'chrome|webview|browser'"
D "dumpsys connectivity | grep -E 'NetworkAgentInfo|Active default|VALIDATED|captive' | head -8"
D "ping -c1 -W3 8.8.8.8 | tail -2"; D "ping -c1 -W3 hackerone.com | tail -2"
D "getprop net.dns1; getprop net.eth0.dns1"
D "cmd package resolve-activity --brief -a android.intent.action.VIEW -d https://example.org | tail -1"
