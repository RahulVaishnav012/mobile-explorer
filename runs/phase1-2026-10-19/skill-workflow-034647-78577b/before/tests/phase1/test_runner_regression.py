# REGENERATED FROM phase0-tools/test_runner_ac01.py: only the import/helper PATH lines differ (see tests/phase1/README-regression.txt).
# It runs the unchanged Phase 0 runner test suite against mobile-explorer/scripts/ (the promoted copies).
#!/usr/bin/env python3
"""AC-0.1 validation of me_runner.py. Test processes are inert `sleep` commands with unique markers;
nothing touches the emulator except (a) one read-only `adb devices`, (b) test-owned `adb forward` entries,
(c) Appium sessions in tests T9a-c (read-only screenshot/source of an already-installed, authorized app).
Verification uses INDEPENDENT ssh probes, not the runner's own reports."""
import base64, contextlib, json, os, random, signal, subprocess, sys, time, hashlib
sys.dont_write_bytecode = True
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_SCRIPTS = os.path.join(_ROOT, "mobile-explorer", "scripts")      # run the suite against the PROMOTED code
sys.path.insert(0, _SCRIPTS)
import me_runner as R
from me_runner import RunScope, DeviceBusy, DeviceMismatch, StaleOwnerAmbiguous, StaleCleanupFailed, RunnerError
from engine_appium import AppiumAdapter

HOST = os.environ["ME_SSH_ALIAS"]; SDK = os.environ["ME_ANDROID_SDK_ROOT"]
OUT = os.environ["ME_TEST_OUT"]; os.makedirs(OUT, exist_ok=True)
RUNNER = os.path.join(_SCRIPTS, "me_runner.py")
PKG, ACT = os.environ.get("ME_TARGET_PACKAGE"), os.environ.get("ME_TARGET_ACTIVITY")
RESULTS = []


def sh(cmd, timeout=30):
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, cmd], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def mark():                                   # unique sleep argument, e.g. 612.483920
    return f"6{random.randint(10,99)}.{random.randint(100000,999999)}"


def count_marker(m):                          # anchored + bracket => cannot self-match the probe's own shell
    m = m.replace(".", "[.]")
    return int(sh(f"pgrep -fc '^sleep {m}$' || true")[1] or 0)


def owned(run_id):                            # independent env-marker scan
    s = ('c=0; for e in /proc/[0-9]*/environ; do grep -qazx "ME_RUN_ID=%s" "$e" 2>/dev/null && c=$((c+1)); done; echo $c' % run_id)
    return int(sh(s)[1] or 0)


def lock_state(serial):
    return sh(f'cat "$HOME/.me-locks/{serial}/meta" 2>/dev/null || echo FREE')[1]


def local_ssh_for(run_id):
    p = subprocess.run(["pgrep", "-f", run_id], capture_output=True, text=True)
    return [x for x in p.stdout.split() if int(x) != os.getpid()]


CRITICAL_SCRIPT = r'''
A="$1/platform-tools/adb"
echo "qemu=$(pgrep -f '[q]emu-system.*-avd' | tr '\n' ',')"
echo "adb_server=$(pgrep -f '[a]db -L tcp:5037' | tr '\n' ',')"
$A devices </dev/null | sed -n 2p
echo "pkgs=$($A shell pm list packages </dev/null | wc -l)"
echo "ui2_server_procs=$($A shell ps -A </dev/null | grep -c io.appium.uiautomator2.server)"
echo "engines=$(ls ~/me-engines | tr '\n' ' ')"
echo "maestro_cfg=$(test -d ~/.maestro && echo yes)"
echo "backup=$(sha256sum ~/me-engines/backup/injuredandroid-data-before-clear.tar | cut -c1-16)"
echo "forwards=$($A forward --list </dev/null | grep -c tcp)"
'''


def critical():
    p = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"bash -s -- '{SDK}'"], input=CRITICAL_SCRIPT, capture_output=True, text=True, timeout=60)
    return p.stdout.strip()


def record(name, fn):
    t = time.monotonic(); d = {"test": name}
    try:
        info = fn(); d.update(passed=True, **(info or {}))
    except AssertionError as e:
        d.update(passed=False, failure=f"assertion: {e}")
    except Exception as e:
        d.update(passed=False, failure=f"{type(e).__name__}: {e}")
    d["seconds"] = round(time.monotonic() - t, 1)
    try:                                                         # ordinary commands must still work after every scenario
        c = RunScope().exec("echo control_ok", 20); d["control_after"] = c["status"]
        if not (c["status"] == "ok" and c["stdout"].strip() == "control_ok"):
            d["passed"] = False; d["failure"] = (d.get("failure", "") + " | control command failed after test").strip(" |")
    except Exception as e:
        d["passed"] = False; d["control_after"] = f"{type(e).__name__}: {e}"[:80]
    RESULTS.append(d)
    print(("PASS " if d["passed"] else "FAIL ") + name, d.get("failure", ""), flush=True)
    json.dump(RESULTS, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    return d


def cli(args, **kw):
    return subprocess.Popen([sys.executable, RUNNER] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **kw)


def wait_for(cond, secs, step=0.5):
    t = time.monotonic()
    while time.monotonic() - t < secs:
        if cond(): return time.monotonic() - t
        time.sleep(step)
    return None


def serial():
    s = os.environ.get("ME_DEVICE_SERIAL")
    if s: return s
    devs = [l.split()[0] for l in sh(f"{SDK}/platform-tools/adb devices </dev/null")[1].splitlines()[1:] if "\tdevice" in l]
    assert len(devs) == 1, f"need exactly one ready device or ME_DEVICE_SERIAL; found {devs}"
    return devs[0]

SER = serial()
decoy_m = mark()
rc, decoy_pid, _ = sh(f"setsid nohup sleep {decoy_m} >/dev/null 2>&1 </dev/null & echo $!")
decoy_pid = int(decoy_pid)
BEFORE = critical()
open(os.path.join(OUT, "00-critical-before.txt"), "w").write(BEFORE + f"\ndecoy_pid={decoy_pid} decoy_marker={decoy_m}\n")
print("serial:", SER, "decoy pid", decoy_pid)


# ---- T1 control: ordinary commands, stdout/stderr separation, exit statuses -------------------------------
def t1():
    s = RunScope(); m = mark()
    r = s.exec(f"echo OUT_{m}; echo ERR_{m} >&2; exit 0", 20)
    assert r["status"] == "ok" and r["exit_code"] == 0, r
    assert f"OUT_{m}" in r["stdout"] and f"ERR_{m}" not in r["stdout"] and f"ERR_{m}" in r["stderr"] and f"OUT_{m}" not in r["stderr"], r
    r2 = s.exec("echo bye; exit 7", 20); assert r2["status"] == "nonzero_exit" and r2["exit_code"] == 7 and "bye" in r2["stdout"], r2
    r3 = s.exec("no_such_command_xyz", 20); assert r3["status"] == "nonzero_exit" and r3["exit_code"] == 127, r3
    r4 = s.exec("exit 255", 20); assert r4["status"] == "nonzero_exit" and r4["exit_code"] == 255, ("remote 255 must not look like ssh failure", r4)
    r5 = s.exec("printf '%s|' 'quote\"d' \"it's\" '$(echo no_expansion)'; printf 'line1\nline2'", 20)
    assert r5["stdout"] == "quote\"d|it's|$(echo no_expansion)|line1\nline2", r5["stdout"]
    return dict(statuses=[r["status"], r2["status"], r3["status"], r4["status"]], exit_codes=[r["exit_code"], r2["exit_code"], r3["exit_code"], r4["exit_code"]],
                elapsed=[r["elapsed_s"], r2["elapsed_s"]])


# ---- T2 timeout enforcement + REMOTE process-tree termination ----------------------------------------------
def t2():
    ms = [mark() for _ in range(4)]
    cmd = (f"echo START; sleep {ms[0]} & sleep {ms[1]} & bash -c 'sleep {ms[2]} & wait' & "
           f"setsid sleep {ms[3]} </dev/null >/dev/null 2>&1 & echo SPAWNED; wait")
    s = RunScope(); T = 4
    with s.session(SER, "runner_test", T + 15):
        r = s.exec(cmd, T)
        mid = [count_marker(m) for m in ms]       # observed AFTER exec returned, BEFORE session cleanup finished? (reap already ran in exec)
    assert r["status"] == "timeout", r["status"]
    assert r["stdout"].split() == ["START", "SPAWNED"], ("partial stdout must be preserved exactly once", r["stdout"])
    assert r["exit_code"] is None and r["timed_out"] is True, ("timeout must not report a fake remote exit status", r["exit_code"])
    assert T <= r["elapsed_s"] <= T + 9, ("elapsed", r["elapsed_s"])
    gone = [count_marker(m) for m in ms]
    assert gone == [0, 0, 0, 0], ("remote processes still running", gone)
    assert owned(s.run_id) == 0 and local_ssh_for(s.run_id) == [], "owned remote or local ssh leftovers"
    assert lock_state(SER) == "FREE", lock_state(SER)
    assert count_marker(decoy_m) == 1, "decoy (not owned) must survive"
    return dict(status=r["status"], elapsed_s=r["elapsed_s"], exit_code=r["exit_code"], reap=r["cleanup"]["out"], remaining_markers=gone,
                includes_setsid_escapee=True, decoy_alive=True, lock_free=True, partial_stdout=r["stdout"].split(), ssh_exit_code=r["ssh_exit_code"])


# ---- T3 control after timeout ---------------------------------------------------------------------------------
def t3():
    s = RunScope(); r = s.exec("echo after_timeout_ok", 15)
    assert r["status"] == "ok" and r["stdout"].strip() == "after_timeout_ok", r
    with s.session(SER, "runner_test", 30):
        r2 = s.exec("echo locked_ok", 15)
    assert r2["status"] == "ok" and lock_state(SER) == "FREE"
    return dict(plain=r["status"], with_lock=r2["status"])


# ---- T4 cancellation by SIGTERM and SIGINT (CLI) --------------------------------------------------------------
def cancel_case(sig):
    m = mark(); d = os.path.join(OUT, f"t4-{sig.name}")
    p = cli(["run", "--timeout", "60", "--lock-serial", SER, "--engine", "runner_test", "--out", d, "--",
             f"echo up_{m}; sleep {m} & setsid sleep {m} </dev/null >/dev/null 2>&1 & wait"])
    up = wait_for(lambda: count_marker(m) == 2, 20)
    assert up is not None, "test processes did not start"
    assert lock_state(SER).split()[1:2] == ["runner_test"], lock_state(SER)
    t = time.monotonic(); p.send_signal(sig)
    out, err = p.communicate(timeout=30); took = time.monotonic() - t
    res = json.load(open(os.path.join(d, "result.json")))
    assert p.returncode == 130 and res["status"] == "cancelled", (p.returncode, res["status"], err[-300:])
    assert count_marker(m) == 0 and owned(res["run_id"]) == 0 and lock_state(SER) == "FREE"
    assert local_ssh_for(res["run_id"]) == []
    return dict(signal=sig.name, exit=p.returncode, status=res["status"], cancel_to_exit_s=round(took, 1), run_id=res["run_id"])

def t4(): return {"sigterm": cancel_case(signal.SIGTERM), "sigint": cancel_case(signal.SIGINT)}


# ---- T5 SSH disconnect (kill -9 the runner's ssh client mid-command) ---------------------------------------------
def t5():
    m = mark(); d = os.path.join(OUT, "t5-disconnect")
    p = cli(["run", "--timeout", "60", "--lock-serial", SER, "--engine", "runner_test", "--out", d, "--", f"sleep {m} & sleep {m}; wait"])
    assert wait_for(lambda: count_marker(m) == 2, 20) is not None
    kids = subprocess.run(["pgrep", "-P", str(p.pid), "ssh"], capture_output=True, text=True).stdout.split()
    assert kids, "no ssh child found"
    # pgrep -P also matches the later reap/quick ssh; kill only the long-lived exec client (first)
    os.kill(int(kids[0]), signal.SIGKILL)
    out, err = p.communicate(timeout=60)
    res = json.load(open(os.path.join(d, "result.json")))
    assert res["status"] == "ssh_disconnect", res["status"]
    assert count_marker(m) == 0 and owned(res["run_id"]) == 0 and lock_state(SER) == "FREE"
    return dict(status=res["status"], exit=p.returncode, reap=(res.get("cleanup") or {}).get("out"), elapsed=res["elapsed_s"])


# ---- T6 runner killed -9: dead-man timer bounds the remote command; lock lease expires ------------------------------
def t6():
    m = mark(); d = os.path.join(OUT, "t6-runner-sigkill"); TO = 6
    p = cli(["run", "--timeout", str(TO), "--lock-serial", SER, "--engine", "runner_test", "--out", d, "--", f"sleep {m}"])
    t0 = time.monotonic()
    assert wait_for(lambda: count_marker(m) == 1, 20) is not None
    orphan = subprocess.run(["pgrep", "-P", str(p.pid), "ssh"], capture_output=True, text=True).stdout.split()
    p.kill(); p.wait()
    t_kill = time.monotonic() - t0
    alive_after_kill = count_marker(m)            # reproduces TS-002: remote survives the runner
    busy = RunScope(); busy_msg = None
    try: busy.acquire_device(SER, "maestro", 5)
    except DeviceBusy as e: busy_msg = str(e)
    assert alive_after_kill == 1 and busy_msg, (alive_after_kill, busy_msg)
    gone_at = wait_for(lambda: count_marker(m) == 0, 30, 1.0)
    assert gone_at is not None, "dead-man timer did not end the remote command"
    t_gone = time.monotonic() - t0
    # lock: heartbeat-renewed lease (R.LEASE_S = 30 s); the runner died before its first beat, so the lease runs out
    # LEASE_S after acquisition; takeover must work only after that (and reaps the stale run first)
    s2 = RunScope(); got = None; t_lock = None
    for _ in range(70):
        try:
            got = s2.acquire_device(SER, "runner_test"); t_lock = time.monotonic() - t0; break
        except DeviceBusy: time.sleep(1)
    assert got and got.startswith("ACQUIRED_AFTER_STALE"), got
    s2.release_device()
    for o in orphan:
        with contextlib.suppress(Exception): os.kill(int(o), signal.SIGKILL)
    assert lock_state(SER) == "FREE" and owned(json.load(open(os.path.join(d, "result.json")))["run_id"] if os.path.exists(os.path.join(d, "result.json")) else "me-none") == 0
    return dict(runner_killed_at_s=round(t_kill, 1), remote_alive_after_runner_kill=bool(alive_after_kill), remote_gone_at_s=round(t_gone, 1),
                expected_deadman_s=TO + R.DEADMAN_GRACE_S, lock_busy_while_leased=True, lock_taken_over_at_s=round(t_lock, 1), lease_s=R.LEASE_S, got=got.split()[0])


# ---- T7 exclusivity: second engine on the same device is refused --------------------------------------------------
def t7():
    m = mark(); dA = os.path.join(OUT, "t7-holder")
    A = cli(["run", "--timeout", "60", "--lock-serial", SER, "--engine", "appium", "--out", dA, "--", f"sleep {m}"])
    assert wait_for(lambda: count_marker(m) == 1, 20) is not None
    flag = f"/tmp/me_b_ran_{random.randint(1000,9999)}"
    outcomes = {}
    for eng in ("maestro", "mobile_mcp", "appium"):
        t = time.monotonic(); dB = os.path.join(OUT, f"t7-{eng}")
        B = cli(["run", "--timeout", "10", "--lock-serial", SER, "--engine", eng, "--out", dB, "--", f"touch {flag}; echo ran"])
        B.communicate(timeout=30); took = time.monotonic() - t
        res = json.load(open(os.path.join(dB, "result.json")))
        assert B.returncode == 75 and res["status"] == "device_busy" and "appium" in res["stderr"], (eng, res)
        outcomes[eng] = dict(status=res["status"], exit=B.returncode, seconds=round(took, 1))
    assert sh(f"test -e {flag} && echo RAN || echo NOT_RAN")[1] == "NOT_RAN", "refused engine still executed its command"
    A.send_signal(signal.SIGTERM); A.communicate(timeout=30)
    assert lock_state(SER) == "FREE"
    B = cli(["run", "--timeout", "10", "--lock-serial", SER, "--engine", "maestro", "--out", os.path.join(OUT, "t7-after"), "--", "echo now_free"])
    o, e = B.communicate(timeout=30); assert B.returncode == 0 and "now_free" in o, (o, e)
    return dict(refused=outcomes, refused_command_never_ran=True, acquired_after_release=True)


# ---- T8 run-owned daemon, port forward, local tunnel cleaned; foreign ones untouched -----------------------------
def t8():
    pf, pd = 47831 + random.randint(0, 50), 47901 + random.randint(0, 50)
    name_own, name_dec = "me-test-own", "me-test-decoy"
    adb = f"{SDK}/platform-tools/adb"
    sh(f"{adb} -s {SER} forward tcp:{pd} localabstract:{name_dec} </dev/null")      # test-owned decoy (not run-owned)
    dm = mark(); s = RunScope(); tun_pid = None
    try:
        with s.session(SER, "runner_test", 60):
            s.start_daemon("testd", f"exec sleep {dm}")
            s.adb_forward(SER, pf, name_own)
            tun = s.local_tunnel(47990 + random.randint(0, 9), 22); tun_pid = tun.pid
            assert count_marker(dm) == 1 and f"tcp:{pf}" in sh(f"{adb} forward --list </dev/null")[1]
            during = sh(f"{adb} forward --list </dev/null")[1]
        after = sh(f"{adb} forward --list </dev/null")[1]
        assert f"tcp:{pf} " not in after + " " and f"tcp:{pf}\n" not in after, ("own forward not removed", after)
        assert f"tcp:{pd}" in after, ("decoy forward must remain", after)
        assert count_marker(dm) == 0 and owned(s.run_id) == 0
        assert not os.path.exists(f"/proc/{tun_pid}") or open(f"/proc/{tun_pid}/stat").read().split()[2] == "Z", "tunnel still running"
        assert count_marker(decoy_m) == 1 and lock_state(SER) == "FREE"
        return dict(own_forward_removed=True, decoy_forward_remains=True, daemon_gone=True, tunnel_closed=True, events=[e["kind"] for e in s.events if e["kind"] in ("forward_removed", "tunnel_closed", "reap", "lock_release")])
    finally:
        sh(f"{adb} -s {SER} forward --remove tcp:{pd} </dev/null")                       # remove my decoy


# ---- T9 engine failure, crash mid-session, then reconnect --------------------------------------------------------
def appium_leftovers(run_id, port):
    return dict(owned=owned(run_id), listening=sh(f"ss -ltn | awk '$4 ~ /:{port}$/' | wc -l")[1], lock=lock_state(SER))

def t9a():
    s = RunScope(); err = None
    with s.session(SER, "appium"):
        a = AppiumAdapter(s, SER)
        a.start_server()
        try: a.create_session(PKG, ACT, caps_extra={"appium:automationName": "NoSuchDriver"})   # engine failure; device not touched
        except RunnerError as e: err = str(e)
    assert err and "nosuchdriver" in err.lower(), err
    lf = appium_leftovers(s.run_id, 4733); assert lf == dict(owned=0, listening="0", lock="FREE"), lf
    return dict(engine_error=err[:170], leftovers=lf, device=s.device["serial"])

def ui2_procs():                               # host-side grep: the pattern cannot match its own process on the device
    return int(sh(f"{SDK}/platform-tools/adb shell ps -A </dev/null | grep -c io.appium.uiautomator2.server; true")[1] or 0)

def fwd_list():
    return sh(f"{SDK}/platform-tools/adb forward --list </dev/null")[1]

def t9b():
    s = RunScope(); err = None
    dec_port = 47850 + random.randint(0, 40)
    sh(f"{SDK}/platform-tools/adb -s {SER} forward tcp:{dec_port} localabstract:me-test-decoy2 </dev/null")   # foreign forward
    with s.session(SER, "appium"):
        a = AppiumAdapter(s, SER)
        a.start_server(); a.create_session(PKG, ACT)
        during = ui2_procs(); assert during >= 1, ("probe sanity: server must be visible while session open", during)
        a.kill_server_for_test()
        try: a.source()
        except RunnerError as e: err = str(e)
    assert err and "unreachable" in err, err
    lf = appium_leftovers(s.run_id, 4733); assert lf == dict(owned=0, listening="0", lock="FREE"), lf
    fl = fwd_list()
    sh(f"{SDK}/platform-tools/adb -s {SER} forward --remove tcp:{dec_port} </dev/null")                     # remove my decoy
    assert "tcp:8211" not in fl, ("engine-created system-port forward leaked", fl)
    assert f"tcp:{dec_port}" in fl, ("foreign forward must survive", fl)
    after = ui2_procs(); assert after == 0, ("device-side UiAutomator2 server left running after engine crash", after)
    return dict(engine_error=err[:120], leftovers=lf, system_port_forward_removed=True, foreign_forward_survived=True, ui2_server_procs_during_session=during, ui2_server_procs_after_cleanup=after)

def t9c():
    s = RunScope()
    with s.session(SER, "appium"):
        a = AppiumAdapter(s)                                   # serial taken from the held lock
        a.start_server(); a.create_session(PKG, ACT)
        src = a.source(); png = a.screenshot(); a.delete_session()
        open(os.path.join(OUT, "t9c-reconnect.png"), "wb").write(png)
    assert len(src) > 500 and png[:8] == b"\x89PNG\r\n\x1a\n" and png[-8:-4] == b"IEND", (len(src), png[:8])
    lf = appium_leftovers(s.run_id, 4733); assert lf == dict(owned=0, listening="0", lock="FREE"), lf
    assert ui2_procs() == 0 and "tcp:8211" not in fwd_list(), "residue after normal session end"
    return dict(page_source_chars=len(src), png_bytes=len(png), leftovers=lf, run_id=s.run_id, device=s.device)


# ---- T10 input validation -----------------------------------------------------------------------------------------
def t10():
    s = RunScope(); bad = {}
    for name, fn in {
        "serial_injection": lambda: s.acquire_device("x;touch /tmp/me_pwn", "appium", 5),
        "serial_space": lambda: s.acquire_device("emulator 5554", "appium", 5),
        "engine_upper": lambda: s.acquire_device(SER, "Appium;ls", 5),
        "empty_cmd": lambda: s.exec("   ", 5),
        "zero_timeout": lambda: s.exec("echo x", 0),
        "huge_timeout": lambda: s.exec("echo x", 99999),
        "oversize_cmd": lambda: s.exec("echo " + "A" * 70000, 5),
        "forward_bad_name": lambda: s.adb_forward(SER, 47000, "a b;rm"),
        "forward_low_port": lambda: s.adb_forward(SER, 22, "ok"),
    }.items():
        try: fn(); bad[name] = "ACCEPTED"
        except RunnerError: pass
    assert not bad, bad
    assert sh("test -e /tmp/me_pwn && echo YES || echo NO")[1] == "NO"
    return dict(rejected=9)


# ---- T12 exit-code classification (pure function + live commands; no device) -----------------------------------
def t12():
    cases = [(0, 0.2, 11, "ok", False), (3, 0.2, 11, "nonzero_exit", False), (124, 0.25, 11, "nonzero_exit", False),
             (137, 0.25, 11, "nonzero_exit", False), (124, 10.99, 11, "nonzero_exit", False),
             (124, 11.0, 11, "remote_timeout_ambiguous", True), (137, 14.5, 11, "remote_timeout_ambiguous", True),
             (143, 20.0, 11, "nonzero_exit", False), (255, 0.2, 11, "nonzero_exit", False)]
    for rc, el, lim, st, amb in cases:
        got = R.classify_exit(rc, el, lim); assert got == (st, amb), (rc, el, lim, got, (st, amb))
    s = RunScope(); live = {}
    for cmd, code in (("exit 124", 124), ("exit 137", 137), ("echo hi; exit 124", 124)):
        r = s.exec(cmd, 20); assert r["status"] == "nonzero_exit" and r["exit_code"] == code and r["ambiguous"] is False, (cmd, r["status"])
        live[cmd] = (r["status"], r["exit_code"])
    return dict(unit_cases=len(cases), live=live)


# ---- T11 final control + protected resources unchanged ---------------------------------------------------------------
def t11():
    s = RunScope(); r = s.exec("echo final_control_ok", 15); assert r["status"] == "ok"
    after = critical()
    b = {l.split("=")[0]: l for l in BEFORE.splitlines() if "=" in l}; a = {l.split("=")[0]: l for l in after.splitlines() if "=" in l}
    diffs = {k: (b.get(k), a.get(k)) for k in set(a) | set(b) if b.get(k) != a.get(k)}
    assert not diffs, diffs
    assert after.count("device") >= 1
    open(os.path.join(OUT, "99-critical-after.txt"), "w").write(after)
    return dict(protected_unchanged=True, snapshot_lines=len(after.splitlines()))



# ---- T13 device identity: matching / mismatching / no lock / metadata --------------------------------------------
def t13():
    s = RunScope(); out = {}
    helper_ok = False
    with s.session(SER, "appium"):
        a1 = AppiumAdapter(s, SER); a2 = AppiumAdapter(s)                        # matching explicit + implicit binding
        assert a1.serial == SER and a2.serial == SER
        dev = s.device; assert dev["serial"] == SER and dev["props"].get("ro.build.version.sdk") and dev["props"].get("ro.product.cpu.abi"), dev
        assert any(e["kind"] == "device_selected" and e["serial"] == SER for e in s.events), "device_selected not logged"
        idx0 = s.idx; ev0 = len(s.events)
        refusals = {}
        for label, fn in {
            "adapter_init": lambda: AppiumAdapter(s, "emulator-9999"),
            "create_session_udid": lambda: a1.create_session(PKG, ACT, udid="emulator-9999"),
            "adb_forward": lambda: s.adb_forward("emulator-9999", 47123, "x"),
            "own_forward": lambda: s.own_forward("emulator-9999", "tcp:47124", "tcp:6790"),
            "device_shell": lambda: s.device_shell("emulator-9999", "am force-stop com.me.test.absent"),
            "add_cleanup": lambda: s.add_cleanup("x", lambda: None, descriptor=dict(kind="device_shell", serial="emulator-9999", command="am force-stop a.b.c")),
        }.items():
            try: fn(); refusals[label] = "ACCEPTED"
            except DeviceMismatch: refusals[label] = "rejected"
        assert all(v == "rejected" for v in refusals.values()), refusals
        assert s.idx == idx0, ("a mismatched target caused remote commands", s.idx - idx0)           # nothing was executed
        assert not any(e["kind"] in ("daemon_started", "exec_start") for e in s.events[ev0:]), "commands/daemons started after mismatch"
        mism_events = [e for e in s.events if e["kind"] == "device_mismatch_rejected"]
        assert len(mism_events) >= 6, len(mism_events)
        out.update(refusals=refusals, remote_commands_after_mismatch=s.idx - idx0, mismatch_events=len(mism_events), device=dev)
    try: AppiumAdapter(RunScope(), SER); no_lock = "ACCEPTED"
    except RunnerError: no_lock = "rejected"
    assert no_lock == "rejected"
    # CLI records device identity in its result
    d = os.path.join(OUT, "t13-cli-device"); p = cli(["run", "--timeout", "10", "--lock-serial", SER, "--engine", "runner_test", "--out", d, "--", "echo meta"])
    p.communicate(timeout=60); res = json.load(open(os.path.join(d, "result.json")))
    assert res["status"] == "ok" and res["device"]["serial"] == SER and res["device"]["props"].get("ro.build.version.release"), res.get("device")
    assert lock_state(SER) == "FREE"
    out.update(adapter_without_lock=no_lock, cli_result_device=res["device"])
    return out


# ---- T14 layer 1: lease-bound daemon ends itself after its runner is SIGKILLed (no new run needed) ----------------
def t14():
    m = mark(); child = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_helper_orphan.py")
    t0 = time.monotonic()
    p = subprocess.run([sys.executable, child, "l1", SER, m], capture_output=True, text=True, timeout=90)
    kill_t = time.monotonic() - t0
    assert p.returncode == -9 and "READY" in p.stdout, (p.returncode, p.stdout, p.stderr[-200:])
    rid = p.stdout.split()[1]
    alive_early = count_marker(m)                                      # runner dead; daemon must still be there for a while
    gone_at = wait_for(lambda: count_marker(m) == 0, R.LEASE_S + 20, 1.0)
    assert alive_early == 1, "daemon vanished instantly (test not meaningful)"
    assert gone_at is not None, "lease-bound daemon was NOT ended after its runner died"
    t_daemon_gone = time.monotonic() - t0 - kill_t
    # the watcher itself lingers for its TERM->KILL grace (sleep 3) after the daemon process is gone; wait for ALL run-owned processes
    all_gone_at = wait_for(lambda: owned(rid) == 0, R.KILL_GRACE_S + 8, 0.5)
    assert all_gone_at is not None, ("run-owned processes still present", owned(rid))
    since_kill = time.monotonic() - t0 - kill_t
    bound = R.LEASE_S + 2 + R.KILL_GRACE_S + 6                          # lease + watcher poll + kill grace + slack
    assert since_kill <= bound, (since_kill, bound)
    assert owned(rid) == 0 and count_marker(decoy_m) == 1, "owned leftovers or decoy lost"
    meta = lock_state(SER)                                              # lock left behind, expired
    s2 = RunScope(); got = s2.acquire_device(SER, "runner_test"); s2.release_device()   # a new run takes over cleanly
    assert got.startswith("ACQUIRED_AFTER_STALE") and lock_state(SER) == "FREE", got
    return dict(daemon_alive_right_after_kill=bool(alive_early), daemon_process_gone_after_s=round(t_daemon_gone, 1), all_owned_gone_after_s=round(since_kill, 1), documented_bound_s=bound,
                lease_s=R.LEASE_S, stale_lock_left=meta.split()[0] == rid, takeover=got.split()[0], owned_left=0)


# ---- T15 layer 3: successor reaps ONLY the stale run's resources before taking the lock; unrelated things survive ---
def t15():
    adb = f"{SDK}/platform-tools/adb"; child = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_helper_orphan.py")
    m1, m2, m3 = mark(), mark(), mark(); pf = 47600 + random.randint(0, 80); pd = 47700 + random.randint(0, 80)
    live_dir = os.path.join(OUT, "t15-live-run-B"); live_serial = "test-live-b"
    B = cli(["run", "--timeout", "150", "--lock-serial", live_serial, "--engine", "runner_test", "--out", live_dir, "--", f"sleep {m3}"])
    assert wait_for(lambda: count_marker(m3) == 1, 25) is not None, "live run B did not start"
    sh(f"{adb} -s {SER} forward tcp:{pd} localabstract:me-test-decoy3 </dev/null")                  # unrelated forward (not run-owned)
    try:
        p = subprocess.run([sys.executable, child, "l3", SER, m1, m2, str(pf)], capture_output=True, text=True, timeout=120)
        assert p.returncode == -9 and "READY" in p.stdout, (p.returncode, p.stdout, p.stderr[-300:])
        rid = p.stdout.split()[1]
        assert count_marker(m1) == 1 and count_marker(m2) == 1 and f"tcp:{pf}" in fwd_list(), "stale resources not present before takeover"
        time.sleep(15 + 5)                                                                          # lease (15 s) has expired
        nolease_alive = count_marker(m1)
        assert nolease_alive == 1, "daemon without layer 1 should still be alive (test precondition)"
        lease_daemon_alive_before_takeover = count_marker(m2)
        C = RunScope(); got = C.acquire_device(SER, "runner_test")
        rep = C.stale_cleanup
        assert got.startswith("ACQUIRED_AFTER_STALE") and rep and rep["stale_run"] == rid, (got, rep)
        assert "survivors=0" in rep["reap"] and count_marker(m1) == 0 and count_marker(m2) == 0 and owned(rid) == 0, rep
        fl = fwd_list(); assert f"tcp:{pf}" not in fl, ("stale run's forward not removed", fl)
        assert f"tcp:{pd}" in fl, ("unrelated forward must survive", fl)
        assert count_marker(decoy_m) == 1 and count_marker(m3) == 1, "decoy or live run B was touched"
        assert lock_state(live_serial) != "FREE", "live run B lost its lock"
        kinds = [(a["kind"], a["result"]) for a in rep["actions"]]
        C.release_device()
        return dict(stale_run=rid, reap=rep["reap"], actions=kinds, no_lease_daemon_alive_before_takeover=bool(nolease_alive),
                    lease_daemon_alive_before_takeover=bool(lease_daemon_alive_before_takeover), unrelated_forward_survived=True,
                    decoy_process_survived=True, live_run_B_survived=True, takeover=got.split()[0])
    finally:
        sh(f"{adb} -s {SER} forward --remove tcp:{pd} </dev/null")
        B.send_signal(signal.SIGTERM); B.communicate(timeout=40)


# ---- T16 fail closed: ambiguous ownership / failed reap / foreign descriptors never lead to takeover or kills ---------
def fake_stale(serial, run_id, descriptors=(), expiry=1000000000):
    cmds = [f'mkdir -p "$HOME/.me-locks/{serial}" "$HOME/.me-runs/{run_id}"', f'echo "{run_id} runner_test {expiry}" > "$HOME/.me-locks/{serial}/meta"']
    for d in descriptors:
        cmds.append(f'echo {base64.b64encode(json.dumps(d).encode()).decode()} >> "$HOME/.me-runs/{run_id}/cleanup"')
    sh("; ".join(cmds))

def t16():
    out = {}; canary = f"/tmp/me_canary_{random.randint(10000, 99999)}"; created_locks, created_runs = [], []
    sh(f"echo canary > {canary}")
    try:
        # (a) garbage lock metadata, older than the grace period
        sh('mkdir -p "$HOME/.me-locks/test-ambig1"; echo garbage > "$HOME/.me-locks/test-ambig1/meta"; touch -d "2 minutes ago" "$HOME/.me-locks/test-ambig1"'); created_locks.append("test-ambig1")
        try: RunScope().acquire_device("test-ambig1", "runner_test"); r = "ACQUIRED"
        except StaleOwnerAmbiguous: r = "refused"
        assert r == "refused" and sh('cat "$HOME/.me-locks/test-ambig1/meta"')[1] == "garbage", r
        out["garbage_meta"] = r
        # (b) stale run recorded a descriptor for ANOTHER device
        rid_b = "me-20200101T000000-deadbeef"; created_runs.append(rid_b); created_locks.append("test-ambig2")
        fake_stale("test-ambig2", rid_b, [dict(kind="forward", serial="other-dev", local="tcp:47999", remote="tcp:6790")])
        try: RunScope().acquire_device("test-ambig2", "runner_test"); r = "ACQUIRED"
        except StaleOwnerAmbiguous: r = "refused"
        assert r == "refused" and lock_state("test-ambig2").startswith(rid_b), (r, lock_state("test-ambig2"))
        out["foreign_device_descriptor"] = r
        # (c) descriptor not on the allow-list must never execute
        rid_c = "me-20200101T000000-cafebabe"; created_runs.append(rid_c); created_locks.append("test-ambig3")
        fake_stale("test-ambig3", rid_c, [dict(kind="device_shell", serial="test-ambig3", command=f"rm -f {canary}")])
        try: RunScope().acquire_device("test-ambig3", "runner_test"); r = "ACQUIRED"
        except StaleOwnerAmbiguous: r = "refused"
        assert r == "refused" and sh(f"test -e {canary} && echo EXISTS || echo GONE")[1] == "EXISTS", r
        out["non_allowlisted_descriptor"] = r
        # (d) reap leaves survivors => StaleCleanupFailed and the lock is NOT taken over; a later honest attempt succeeds
        rid_d = "me-20200101T000000-feedbeef"; created_runs.append(rid_d); created_locks.append("test-ambig4")
        fake_stale("test-ambig4", rid_d)
        S = RunScope(); S._reap_run = lambda run_id, grace=3: dict(rc=1, out=f"reap run={run_id} found=1 survivors=1", err="")
        try: S.acquire_device("test-ambig4", "runner_test"); r = "ACQUIRED"
        except StaleCleanupFailed: r = "failed_closed"
        assert r == "failed_closed" and lock_state("test-ambig4").startswith(rid_d) and S.lock is None, (r, lock_state("test-ambig4"))
        S2 = RunScope(); got = S2.acquire_device("test-ambig4", "runner_test"); S2.release_device()
        assert got.startswith("ACQUIRED_AFTER_STALE")
        out["reap_survivors"] = r; out["retry_after_clean"] = got.split()[0]
        # (e) a fresh (non-expired) lock is never touched
        H = RunScope(); H.acquire_device("test-ambig5", "appium"); created_locks.append("test-ambig5")
        try: RunScope().acquire_device("test-ambig5", "maestro"); r = "ACQUIRED"
        except DeviceBusy: r = "busy"
        H.release_device(); assert r == "busy"; out["fresh_lock"] = r
        assert count_marker(decoy_m) == 1
        return out
    finally:
        for n in created_locks: sh(f'rm -rf "$HOME/.me-locks/{n}" "$HOME/.me-locks/.{n}.flock"')
        for n in created_runs: sh(f'rm -rf "$HOME/.me-runs/{n}"')
        sh(f"rm -f {canary}")


# ---- T18 heartbeat keeps a LIVE run's lock beyond the lease (a live run is never mistaken for stale) ---------------
def t18():
    m = mark(); d = os.path.join(OUT, "t18-holder")
    A = cli(["run", "--timeout", "90", "--lock-serial", SER, "--engine", "appium", "--out", d, "--", f"sleep {m}"])
    t0 = time.monotonic()
    assert wait_for(lambda: count_marker(m) == 1, 25) is not None
    time.sleep(max(0, R.LEASE_S + 8 - (time.monotonic() - t0)))              # well past one full lease
    meta = lock_state(SER)
    try: RunScope().acquire_device(SER, "maestro"); r = "ACQUIRED"
    except DeviceBusy as e: r = "busy:" + str(e)[-60:]
    assert r.startswith("busy:") and "STALE" not in r and count_marker(m) == 1, (r, meta)
    exp = int(meta.split()[2]); host_now = int(sh("date +%s")[1])
    A.send_signal(signal.SIGTERM); A.communicate(timeout=40)
    assert lock_state(SER) == "FREE"
    return dict(held_for_s=round(time.monotonic() - t0, 1), lease_s=R.LEASE_S, still_busy_after_lease=True, lease_remaining_s=exp - host_now, holder_process_alive=True)


for name, fn in [("T1 control: stdout/stderr/exit statuses", t1), ("T2 timeout kills remote tree (incl. setsid escapee)", t2),
                 ("T3 control after timeout", t3), ("T4 cancellation SIGTERM/SIGINT", t4), ("T5 SSH disconnect", t5),
                 ("T6 runner SIGKILL: dead-man + lease", t6), ("T7 exclusive device lock", t7),
                 ("T8 owned daemon/forward/tunnel cleanup only", t8), ("T10 input validation", t10), ("T12 exit-code classification", t12),
                 ("T13 device identity: match / mismatch / no lock / metadata", t13), ("T14 daemon ends itself after runner SIGKILL (lease)", t14),
                 ("T15 stale takeover reaps only the stale run", t15), ("T16 fail closed on ambiguity", t16),
                 ("T18 heartbeat keeps a live lock beyond the lease", t18)]:
    record(name, fn)
if PKG and ACT:
    for name, fn in [("T9a engine failure (Appium bad driver)", t9a), ("T9b Appium crash mid-session", t9b), ("T9c Appium reconnect after failures", t9c)]:
        record(name, fn)
else:
    print("SKIP T9: set ME_TARGET_PACKAGE / ME_TARGET_ACTIVITY")
record("T11 final control + protected resources unchanged", t11)

alive = count_marker(decoy_m); sh(f"kill {decoy_pid} 2>/dev/null; true")     # remove my own decoy
RESULTS.append({"test": "decoy", "decoy_survived_all_tests": alive == 1, "decoy_removed": count_marker(decoy_m) == 0})
json.dump(RESULTS, open(os.path.join(OUT, "results.json"), "w"), indent=1)
ok = all(r.get("passed", True) for r in RESULTS)
print("\nSUMMARY:", sum(1 for r in RESULTS if r.get("passed")), "passed,", sum(1 for r in RESULTS if r.get("passed") is False), "failed")
sys.exit(0 if ok else 1)
