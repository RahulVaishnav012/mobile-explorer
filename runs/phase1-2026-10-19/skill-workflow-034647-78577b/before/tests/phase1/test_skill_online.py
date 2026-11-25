#!/usr/bin/env python3
"""Phase 1 host-dependent validation of the mobile-explorer skill. REQUIRES the execution host and an unlocked ssh key.

Env: ME_SSH_ALIAS, ME_ANDROID_SDK_ROOT (required); ME_JAVA_HOME, ME_ENGINES_DIR (optional); ME_TARGET_PACKAGE (an
already-installed, AUTHORIZED app); ME_TEST_OUT (evidence directory).
Safety: only the skill's own commands are used (taps inside the target app, BACK, activate). No install, uninstall,
data clearing, force-stop or emulator control. The host is probed read-only before and after.
Exit code 2 = host unreachable (nothing was run).
"""
import sys
sys.dont_write_bytecode = True
import json, os, re, signal, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ME = os.path.join(ROOT, "mobile-explorer", "scripts", "me.py")
RUNNER = os.path.join(ROOT, "mobile-explorer", "scripts", "me_runner.py")
HOST, SDK = os.environ["ME_SSH_ALIAS"], os.environ["ME_ANDROID_SDK_ROOT"]
PKG = os.environ.get("ME_TARGET_PACKAGE")
OUT = os.environ.get("ME_TEST_OUT") or tempfile.mkdtemp(prefix="me-phase1-online-")
RUNS = os.path.join(OUT, "test-runs"); os.makedirs(RUNS, exist_ok=True)
RESULTS = []


def sh(cmd, timeout=40):
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", HOST, cmd], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip()


def me(args, timeout=420):
    p = subprocess.run([sys.executable, "-B", ME, "--runs-dir", RUNS] + args, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    try:
        body = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        body = None
    return p.returncode, body, p.stderr


SNAP = r'''
A="$1/platform-tools/adb"
echo "qemu=$(pgrep -f '[q]emu-system.*-avd' | tr '\n' ',')"
echo "pkgs=$($A shell pm list packages </dev/null | wc -l)"
echo "forwards=$($A forward --list </dev/null | grep -c tcp)"
echo "locks=$(ls -A ~/.me-locks 2>/dev/null | grep -v '^\.' | tr '\n' ',')"
echo "ui2_server_procs=$($A shell ps -A </dev/null | grep -c io.appium.uiautomator2.server)"
echo "appium_procs=$(pgrep -fc '[a]ppium/node_modules/.bin/appium')"
echo "owned=$(for e in /proc/[0-9]*/environ; do grep -qaz '^ME_RUN_ID=' $e 2>/dev/null && echo 1; done | wc -l)"
echo "engines=$(ls ~/me-engines | wc -l) backup=$(ls ~/me-engines/backup | wc -l) maestro_cfg=$(test -d ~/.maestro && echo yes)"
'''


def snapshot():
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"bash -s -- '{SDK}'"], input=SNAP, capture_output=True, text=True, timeout=60)
    return dict(l.split("=", 1) for l in p.stdout.strip().splitlines() if "=" in l)


def record(name, fn):
    t = time.monotonic(); d = {"test": name}
    try:
        info = fn(); d.update(passed=True, **(info or {}))
    except AssertionError as e:
        d.update(passed=False, failure=f"assertion: {e}")
    except Exception as e:
        d.update(passed=False, failure=f"{type(e).__name__}: {e}")
    d["seconds"] = round(time.monotonic() - t, 1)
    RESULTS.append(d); print(("PASS " if d["passed"] else "FAIL ") + name, d.get("failure", ""), flush=True)
    json.dump(RESULTS, open(os.path.join(OUT, "results.json"), "w"), indent=1)


STATE = {}


def o_doctor():
    rc, b, _ = me(["doctor"], 120)
    assert rc == 0 and b["ok"], (rc, b)
    assert all(c["status"] == "pass" for c in b["checks"]), b["checks"]
    return dict(checks={c["name"]: c["detail"][:60] for c in b["checks"]})


def o_devices():
    rc, b, _ = me(["devices"], 120)
    assert rc == 0 and b["ok"], (rc, b)
    ready = [d for d in b["devices"] if d["state"] == "device"]
    assert ready, "no ready device"
    for d in ready:
        for k in ("ro.build.version.release", "ro.build.version.sdk", "ro.product.cpu.abi", "ro.product.model"):
            assert d["props"].get(k), f"{d['serial']}: property {k} not discovered"
    STATE["ready"] = ready
    return dict(devices=[{"serial": d["serial"], **d["props"]} for d in ready])


def o_select():
    ready = STATE["ready"]
    rc, b, _ = me(["select"], 120)
    if len(ready) == 1:
        assert rc == 0 and b["device"]["serial"] == ready[0]["serial"], (rc, b)
    else:
        assert rc == 64 and b["error"]["code"] == "device_selection_ambiguous", (rc, b)
    serial = ready[0]["serial"]; STATE["serial"] = serial
    rc, b, _ = me(["select", "--serial", serial], 120)
    assert rc == 0 and b["device"]["serial"] == serial and b["device"]["props"], (rc, b)
    rc, b, _ = me(["select", "--serial", "no-such-serial-zz"], 120)
    assert rc == 69 and b["error"]["code"] == "device_not_found", (rc, b)
    assert not snapshot().get("locks"), "select must not take a lock"
    return dict(auto_selected=len(ready) == 1, explicit_ok=True, missing_serial_exit=rc)


def o_explore_real():
    before = snapshot(); STATE["before"] = before
    rc, b, err = me(["explore", "--package", PKG, "--authorized", "--serial", STATE["serial"], "--max-depth", "2", "--max-actions", "10",
                     "--max-states", "8", "--max-seconds", "300"])
    assert rc in (0, 3) and b and b["run_dir"], (rc, b, err[-400:])
    d = b["run_dir"]; m = json.load(open(f"{d}/manifest.json")); tr = json.load(open(f"{d}/traversal.json"))
    acts = [json.loads(l) for l in open(f"{d}/actions/actions.jsonl")]
    assert m["device"]["serial"] == STATE["serial"] and m["device"]["props"].get("ro.build.version.sdk"), m["device"]
    assert m["status"] in ("completed", "partial") and m["finished_at"], m["status"]
    assert len(tr["visit_order"]) >= 2, f"expected at least 2 states, got {tr['visit_order']}"
    assert tr["strategy"] == "dfs" and any(e["event"] == "descend" and e["depth"] >= 1 for e in tr["trace"]), "no descent recorded"
    from PIL import Image
    for sid in tr["visit_order"]:
        im = Image.open(f"{d}/screenshots/{sid}.png"); im.load()
        assert os.path.getsize(f"{d}/hierarchy/{sid}.xml") > 200
    assert os.path.exists(f"{d}/logs/events.jsonl") and os.path.exists(f"{d}/device/device.json")
    taps = [a for a in acts if a["seq"]]
    assert taps, "no actions were attempted"
    after = snapshot()
    for k in ("locks", "forwards", "ui2_server_procs", "appium_procs", "owned", "qemu", "pkgs"):
        assert after.get(k) == before.get(k), f"host state changed: {k}: {before.get(k)!r} -> {after.get(k)!r}"
    STATE["real_run"] = d
    return dict(exit=rc, status=m["status"], termination=m["termination_reason"], states=len(tr["visit_order"]), actions=len(taps),
                outcomes={o: sum(1 for a in acts if a["outcome"] == o) for o in {a["outcome"] for a in acts}}, max_depth_seen=tr["max_depth_seen"],
                device=m["device"], host_state_unchanged=True, run_dir=os.path.relpath(d, ROOT))


def o_not_installed():
    rc, b, _ = me(["explore", "--package", "com.example.notinstalledzz", "--authorized", "--serial", STATE["serial"]], 240)
    assert rc == 64 and b["error"]["code"] == "package_not_installed", (rc, b)
    m = json.load(open(f"{b['run_dir']}/manifest.json")); assert m["status"] == "failed" and m["errors"], m
    s = snapshot(); assert not s.get("locks") and s.get("forwards") == STATE["before"]["forwards"] and s.get("appium_procs") == "0", s
    return dict(exit=rc, run_status=m["status"], lock_released=True)


def o_busy():
    holder = subprocess.Popen([sys.executable, "-B", RUNNER, "run", "--timeout", "120", "--lock-serial", STATE["serial"], "--engine", "appium", "--", "sleep 618.77"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    try:
        for _ in range(40):
            if STATE["serial"] in snapshot().get("locks", ""):
                break
            time.sleep(1)
        else:
            raise AssertionError("holder never took the lock")
        rc, b, _ = me(["explore", "--package", PKG or "com.example.app", "--authorized", "--serial", STATE["serial"]], 120)
        assert rc == 75 and b["error"]["code"] == "device_busy", (rc, b)
        m = json.load(open(f"{b['run_dir']}/manifest.json")); assert m["status"] == "failed"
        assert STATE["serial"] in snapshot().get("locks", ""), "the holder's lock must be untouched by the refused run"
    finally:
        holder.send_signal(signal.SIGTERM); holder.communicate(timeout=60)
    s = snapshot(); assert not s.get("locks"), "lock not released after the holder ended"
    return dict(refused_exit=rc, holder_lock_untouched=True, released_after_holder=True)


def o_interrupt():
    p = subprocess.Popen([sys.executable, "-B", ME, "--runs-dir", RUNS, "explore", "--package", PKG, "--authorized", "--serial", STATE["serial"],
                          "--max-depth", "4", "--max-actions", "60", "--max-states", "40", "--max-seconds", "600"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT)
    for _ in range(90):                                            # wait until the session is really running
        if STATE["serial"] in snapshot().get("locks", "") and snapshot().get("appium_procs") not in (None, "0"):
            break
        time.sleep(1)
    else:
        p.kill(); raise AssertionError("session never started")
    time.sleep(12); p.send_signal(signal.SIGTERM)
    so, se = p.communicate(timeout=120)
    b = json.loads(so.strip().splitlines()[-1])
    assert p.returncode == 130 and b["status"] == "interrupted", (p.returncode, b, se[-300:])
    d = b["run_dir"]; m = json.load(open(f"{d}/manifest.json")); tr = json.load(open(f"{d}/traversal.json"))
    assert m["status"] == "interrupted" and m["finished_at"] and tr["termination"]["reason"] == "interrupted"
    time.sleep(3); s = snapshot()
    for k in ("locks", "forwards", "ui2_server_procs", "appium_procs", "owned"):
        assert s.get(k) == STATE["before"].get(k), f"left behind after interruption: {k}={s.get(k)!r} (before {STATE['before'].get(k)!r})"
    return dict(exit=p.returncode, partial_states=len(tr["visit_order"]), cleaned_up=True)


def o_final_state():
    s, b = snapshot(), STATE["before"]
    for k in ("qemu", "pkgs", "forwards", "locks", "ui2_server_procs", "appium_procs", "owned", "engines", "backup", "maestro_cfg"):
        assert s.get(k) == b.get(k), f"{k}: {b.get(k)!r} -> {s.get(k)!r}"
    return dict(snapshot=s)


if __name__ == "__main__":
    rc, _ = sh("echo ok", 20)
    if rc != 0:
        print("SKIPPED: the execution host is unreachable; no online test was run."); sys.exit(2)
    if not PKG:
        print("SKIPPED: set ME_TARGET_PACKAGE to an installed, authorized app."); sys.exit(2)
    for name, fn in [("O1 doctor against the real host", o_doctor), ("O2 devices with runtime metadata", o_devices), ("O3 select: auto, explicit, missing", o_select),
                     ("O4 real exploration (small budgets)", o_explore_real), ("O5 package not installed: refused, lock released", o_not_installed),
                     ("O6 device busy: refused without touching the holder", o_busy), ("O7 SIGTERM during a real run: partial results, full cleanup", o_interrupt),
                     ("O8 host state unchanged at the end", o_final_state)]:
        if "serial" not in STATE and name[:2] not in ("O1", "O2", "O3"):
            RESULTS.append({"test": name, "passed": False, "failure": "skipped: no device selected"}); print("FAIL", name, "(no device)"); continue
        if "before" not in STATE and name[:2] in ("O5", "O6", "O7", "O8") and name[:2] != "O4":
            STATE.setdefault("before", snapshot())
        record(name, fn)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})"); sys.exit(0 if bad == 0 else 1)
