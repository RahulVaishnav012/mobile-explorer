#!/bin/bash
# Step A diagnostic for "UiAutomation not connected" (Maestro on wdiodemoapp). READ-ONLY: it only lists, reads logs and dumps buffers.
# It never kills, stops, clears, installs, removes or changes anything. Run it (1) before the Maestro rerun, with no ME session on the device, and (2) right after a failure.
# usage: diagnose-readonly.sh <label>
. "$(dirname "$0")/../env.sh"
L="${1:-run}"; OUT="$(dirname "$0")/diag-$L-$(date +%H%M%S).txt"
ADB="$ME_ANDROID_SDK_ROOT/platform-tools/adb -s ${ME_DEVICE_SERIAL}"
r() { echo; echo "### $*"; ssh -o BatchMode=yes -o ConnectTimeout=15 mobile-explorer-host "$@" 2>&1 | grep -v "Pseudo-terminal"; }
{
echo "# diagnostic $L at $(date -Is) (read-only)"
r "$ADB devices -l </dev/null"
r "$ADB shell 'ps -A' </dev/null | grep -iE 'instrument|uiautomator|maestro|appium|io.appium|dev.mobile' || echo none"
r "$ADB shell pm list instrumentation </dev/null"
r "$ADB shell 'dumpsys activity instrumentation' </dev/null | head -60"
r "$ADB shell 'dumpsys activity processes' </dev/null | grep -iE 'instrument|uiautomation|maestro|appium' | head -30"
r "$ADB shell 'dumpsys accessibility' </dev/null | grep -iE 'uiautomation|bound|enabled services|crashed' | head -30"
r "$ADB logcat -d -v time </dev/null | grep -iE 'uiautomation|UiAutomationService|maestro|AccessibilityManager.*(die|death)|Process .*(died|killed)|ActivityManager.*Killing' | tail -80"
r "$ADB shell 'dumpsys meminfo' </dev/null | head -12"
r "$ADB shell 'df /data' </dev/null"
echo; echo "### host: ME-owned and engine processes (by ME_RUN_ID and name, listing only)"
r "ps -eo pid,etime,args | grep -E 'ME_RUN_ID|maestro|appium|mcp-server|me-engines' | grep -v grep | cut -c1-200"
r "ls ~/.me-runs | tail -5; tail -30 ~/me-engines/appium-server.log 2>/dev/null | cut -c1-200"
r "ls -t ~/.maestro/tests 2>/dev/null | head -3; ls ~/.maestro/deps 2>/dev/null"
} > "$OUT" 2>&1
echo "$OUT"
