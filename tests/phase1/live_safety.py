"""Shared helpers that make the host-dependent Phase 1 tests safe. TEST-ONLY: nothing here is part of the skill.

* LIVE_TEST_DENY   — extra deny pattern passed to live `explore` runs so the live suite cannot open the app's menu
                     (the only route to its Settings screen) nor tap Dark Mode, Settings, Contact, CLEAR FLAGS or the
                     'fav' icon. It narrows what the LIVE TESTS may touch; it is NOT validation of unrestricted coverage.
* evidence_ready   — deterministic synchronization: true only when a run has really produced exploration evidence.
* emergency_cleanup— ownership-based cleanup of a TEST-OWNED run id (never by process name).
* PREFLIGHT / evaluate_preflight — read-only host/device checks and the pure decision whether live work may start.
"""
import os, re, sys
sys.dont_write_bytecode = True

LIVE_TEST_DENY = r"more options|settings|contact|dark mode|clear flags|\bfav\b"
RUN_ID_RE = re.compile(r"^me-\d{8}T\d{6}-[0-9a-f]{8}$")
SERIAL_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")


def new_runs(runs_root, known):
    """Run directories under runs_root that were not in `known` (a set of names taken before the command started)."""
    if not os.path.isdir(runs_root):
        return []
    return sorted(d for d in os.listdir(runs_root) if RUN_ID_RE.match(d) and d not in known)


def evidence_ready(run_dir, min_taps=2):
    """True only when exploration is really under way: state 1 and its screenshot exist AND at least `min_taps` taps were
    actually ATTEMPTED (action lines with a sequence number; lines for skipped actions are written earlier and do not count)."""
    import json
    try:
        if not (os.path.exists(os.path.join(run_dir, "states", "S0001.json")) and os.path.getsize(os.path.join(run_dir, "screenshots", "S0001.png")) > 0):
            return False
        taps = 0
        with open(os.path.join(run_dir, "actions", "actions.jsonl")) as fh:
            for line in fh:
                try:
                    if json.loads(line).get("seq") is not None:
                        taps += 1
                except ValueError:
                    continue                                   # a half-written last line: not counted yet
        return taps >= min_taps
    except OSError:
        return False


def emergency_cleanup(host, run_id, serial, quick):
    """Release resources owned by a TEST-OWNED run: reap by ME_RUN_ID (never by name), then release the lock if it is ours.

    `quick(host, script, args, timeout)` is me_runner._quick. Refuses anything that is not a well-formed run id/serial.
    """
    if not RUN_ID_RE.match(run_id or "") or not SERIAL_RE.match(serial or ""):
        raise ValueError("refusing emergency cleanup: malformed run id or serial")
    import me_runner
    out = {}
    out["reap"] = quick(host, me_runner.REAP, [run_id, 3], 60)
    out["lock_release"] = quick(host, me_runner.LOCK_RELEASE, [serial, run_id], 30)
    return out


PREFLIGHT = r'''
SDK="$1"; PKG="$2"; A="$SDK/platform-tools/adb"
echo "devices_ready=$($A devices </dev/null | awk 'NR>1 && $2=="device"{print $1}' | tr '\n' ',')"
echo "target_installed=$($A shell pm list packages "$PKG" </dev/null | tr -d '\r' | grep -cx "package:$PKG")"
echo "foreground=$($A shell dumpsys activity activities </dev/null | grep -m1 mResumedActivity | tr -d '\r' | sed 's/.* u0 //' | cut -d/ -f1)"
echo "locks=$(ls -A ~/.me-locks 2>/dev/null | grep -v '^\.' | tr '\n' ',')"
echo "forwards=$($A forward --list </dev/null | grep -c tcp)"
echo "ui2_server_procs=$($A shell ps -A </dev/null | grep -c io.appium.uiautomator2.server)"
echo "appium_procs=$(pgrep -fc '[a]ppium/node_modules/.bin/appium')"
echo "mobilecli_procs=$(pgrep -fc '[m]obilecli')"
echo "maestro_procs=$(pgrep -fc '[m]aestro/lib')"
echo "owned=$(for e in /proc/[0-9]*/environ; do grep -qaz '^ME_RUN_ID=' $e 2>/dev/null && echo 1; done | wc -l)"
echo "listeners=$(ss -ltn 2>/dev/null | awk '$4 ~ /:(4733|8211|47[0-9][0-9][0-9])$/' | wc -l)"
echo "fixed_run_dirs=$(ls -d ~/.me-runs/me-20200101T0000* 2>/dev/null | tr '\n' ',')"
echo "canary=$(ls /tmp/me_canary_* 2>/dev/null | tr '\n' ',')"
echo "qemu=$(pgrep -f '[q]emu-system.*-avd' | tr '\n' ',')"
'''


def evaluate_preflight(kv, serial, package, allow_foreground_substrings=("launcher",)):
    """Pure decision: may live work start? Returns {"ok": bool, "blockers": [...]}. Any ambiguity is a blocker."""
    b = []
    ready = [x for x in kv.get("devices_ready", "").split(",") if x]
    if serial not in ready:
        b.append(f"selected device {serial!r} is not ready (ready: {ready})")
    if kv.get("target_installed") != "1":
        b.append(f"target package {package!r} is not installed")
    if kv.get("locks"):
        b.append(f"device lock(s) present, ownership unproven: {kv['locks']}")
    for key, what in (("forwards", "adb forwards present"), ("ui2_server_procs", "UiAutomator2 server running on the device"),
                      ("appium_procs", "an Appium server is running"), ("mobilecli_procs", "a Mobile MCP daemon is running"),
                      ("maestro_procs", "a Maestro process is running"), ("owned", "run-owned (ME_RUN_ID) processes exist"),
                      ("listeners", "ports used by the tests are already listening")):
        if kv.get(key) not in ("0",):
            b.append(f"{what} ({key}={kv.get(key)!r})")
    if kv.get("fixed_run_dirs"):
        b.append(f"fixed-name regression run directories exist: {kv['fixed_run_dirs']}")
    if kv.get("canary"):
        b.append(f"fixed-name canary files exist: {kv['canary']}")
    fg = (kv.get("foreground") or "").strip()
    if fg and fg != package and not any(s in fg.lower() for s in allow_foreground_substrings):
        b.append(f"foreground app is {fg!r}: another user/tool may be using the device")
    return {"ok": not b, "blockers": b}
