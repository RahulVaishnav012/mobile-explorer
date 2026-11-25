#!/usr/bin/env bash
# Start the ME test emulator (Android 14, API 34, Google APIs) without Android Studio.
# Run this ON THE EXECUTION HOST. It starts only this AVD; it never kills other emulators or the adb server.
#
# Optional overrides (environment variables):
#   ME_AVD_NAME      AVD to start                      (default: ME_Android14_API34)
#   ME_EMU_PORT      emulator console port; the adb serial is emulator-<port>   (default: 5556)
#   ME_EMU_HEADLESS  1 = no emulator window            (default: 0)
#   ME_BOOT_TIMEOUT  seconds to wait for boot          (default: 240)
set -u

AVD_NAME="${ME_AVD_NAME:-ME_Android14_API34}"
PORT="${ME_EMU_PORT:-5556}"
HEADLESS="${ME_EMU_HEADLESS:-0}"
BOOT_TIMEOUT="${ME_BOOT_TIMEOUT:-240}"

export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.config/.android/avd}"
SDK="${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}"
EMULATOR="$SDK/emulator/emulator"
ADB="$SDK/platform-tools/adb"
SERIAL="emulator-$PORT"
LOG_DIR="$HOME/.me-emulator"
LOG="$LOG_DIR/$AVD_NAME.log"

die() { echo "ERROR: $*" >&2; exit 1; }

echo "========================================"
echo "   Mobile Explorer test emulator"
echo "========================================"

[ -x "$EMULATOR" ] || die "emulator not found: $EMULATOR"
[ -x "$ADB" ] || die "adb not found: $ADB"
[ -f "$ANDROID_AVD_HOME/$AVD_NAME.ini" ] || die "AVD '$AVD_NAME' not found in $ANDROID_AVD_HOME"
mkdir -p "$LOG_DIR"

# Step 1: make sure an adb server is running (never kill an existing one).
echo "[1/4] Checking adb server..."
"$ADB" start-server >/dev/null 2>&1 || die "adb server did not start"

# Step 2: if this AVD is already running, reuse it; never start a second copy.
echo "[2/4] Looking for a running '$AVD_NAME'..."
running_serial=""
for s in $("$ADB" devices | awk '/^emulator-[0-9]+/ {print $1}'); do
    name="$("$ADB" -s "$s" emu avd name 2>/dev/null | head -n1 | tr -d '\r')"
    if [ "$name" = "$AVD_NAME" ]; then running_serial="$s"; break; fi
done

if [ -n "$running_serial" ]; then
    SERIAL="$running_serial"
    echo "  Already running as $SERIAL; not starting another."
else
    # An emulator process for this AVD that adb cannot see is stuck: report, never kill.
    if pgrep -f "qemu-system.*-avd $AVD_NAME( |$)" >/dev/null 2>&1; then
        die "a process for '$AVD_NAME' exists but adb cannot see it. Stop it yourself (pgrep -af 'avd $AVD_NAME') and run this again."
    fi
    # The chosen port must be free so the serial is predictable.
    if "$ADB" devices | grep -q "^$SERIAL"; then
        die "$SERIAL is used by another emulator. Choose another port: ME_EMU_PORT=5558 $0"
    fi

    echo "[3/4] Launching $AVD_NAME on port $PORT (cold boot, log: $LOG)..."
    opts=(-avd "$AVD_NAME" -port "$PORT" -no-snapshot-load -no-boot-anim)
    [ "$HEADLESS" = "1" ] && opts+=(-no-window)
    nohup setsid "$EMULATOR" "${opts[@]}" >"$LOG" 2>&1 &

    "$ADB" -s "$SERIAL" wait-for-device
fi

# Step 3: wait for Android to finish booting.
echo "[3/4] Waiting for boot to finish (up to ${BOOT_TIMEOUT}s)..."
waited=0
until [ "$("$ADB" -s "$SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; do
    [ "$waited" -ge "$BOOT_TIMEOUT" ] && die "boot did not complete in ${BOOT_TIMEOUT}s (see $LOG)"
    sleep 3; waited=$((waited + 3))
done

# Step 4: verify this is the image ME needs.
echo "[4/4] Verifying the device..."
prop() { "$ADB" -s "$SERIAL" shell getprop "$1" 2>/dev/null | tr -d '\r'; }
sdk="$(prop ro.build.version.sdk)"
dbg="$(prop ro.debuggable)"
rootid="$("$ADB" -s "$SERIAL" shell su 0 id 2>/dev/null | tr -d '\r' | cut -c1-40)"

echo "  Serial:        $SERIAL"
echo "  Android:       $(prop ro.build.version.release) (API $sdk), $(prop ro.product.cpu.abi)"
echo "  ro.debuggable: $dbg"
echo "  su 0 id:       ${rootid:-FAILED}"
"$ADB" devices

status=0
[ "$sdk" = "34" ] || { echo "WARNING: expected API 34, got '$sdk'" >&2; status=2; }
case "$rootid" in uid=0*) ;; *) echo "WARNING: root (su 0) unavailable: wrong image? ME needs Google APIs, not Google Play." >&2; status=2 ;; esac

echo "========================================"
echo "  Tell ME to use device: $SERIAL"
echo "========================================"
exit "$status"
