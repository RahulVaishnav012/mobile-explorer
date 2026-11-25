#!/usr/bin/env python3
"""AC-0.1 validation of me_runner.py. Test processes are inert `sleep` commands with unique markers;
nothing touches the emulator except (a) one read-only `adb devices`, (b) test-owned `adb forward` entries,
(c) Appium sessions in tests T9a-c (read-only screenshot/source of an already-installed, authorized app).
Verification uses INDEPENDENT ssh probes, not the runner's own reports."""
import contextlib, json, os, random, signal, subprocess, sys, time, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import me_runner as R
from me_runner import RunScope, DeviceBusy, RunnerError
from engine_appium import AppiumAdapter

HOST = os.environ["ME_SSH_ALIAS"]; SDK = os.environ["ME_ANDROID_SDK_ROOT"]
OUT = os.environ["ME_TEST_OUT"]; os.makedirs(OUT, exist_ok=True)
RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "me_runner.py")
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
    # lock: lease = TO+10 s after start; stale takeover must work only after that
    s2 = RunScope(); got = None; t_lock = None
    for _ in range(40):
        try:
            got = s2.acquire_device(SER, "runner_test", 10); t_lock = time.monotonic() - t0; break
        except DeviceBusy: time.sleep(1)
    assert got and got.startswith("ACQUIRED_AFTER_STALE"), got
    s2.release_device()
    for o in orphan:
        with contextlib.suppress(Exception): os.kill(int(o), signal.SIGKILL)
    assert lock_state(SER) == "FREE" and owned(json.load(open(os.path.join(d, "result.json")))["run_id"] if os.path.exists(os.path.join(d, "result.json")) else "me-none") == 0
    return dict(runner_killed_at_s=round(t_kill, 1), remote_alive_after_runner_kill=bool(alive_after_kill), remote_gone_at_s=round(t_gone, 1),
                expected_deadman_s=TO + R.DEADMAN_GRACE_S, lock_busy_while_leased=True, lock_taken_over_at_s=round(t_lock, 1), lease_s=TO + 10, got=got.split()[0])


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
    s = RunScope(); a = AppiumAdapter(s, SER); err = None
    try:
        with s.session(SER, "appium", 120):
            a.start_server()
            try: a.create_session(udid="emulator-9999")      # engine failure: unknown device, device never touched
            except RunnerError as e: err = str(e)
    finally: pass
    assert err and "not" in err.lower(), err
    lf = appium_leftovers(s.run_id, 4733); assert lf == dict(owned=0, listening="0", lock="FREE"), lf
    return dict(engine_error=err[:160], leftovers=lf)

def ui2_procs():                               # host-side grep: the pattern cannot match its own process on the device
    return int(sh(f"{SDK}/platform-tools/adb shell ps -A </dev/null | grep -c io.appium.uiautomator2.server; true")[1] or 0)

def fwd_list():
    return sh(f"{SDK}/platform-tools/adb forward --list </dev/null")[1]

def t9b():
    s = RunScope(); a = AppiumAdapter(s, SER); err = None
    dec_port = 47850 + random.randint(0, 40)
    sh(f"{SDK}/platform-tools/adb -s {SER} forward tcp:{dec_port} localabstract:me-test-decoy2 </dev/null")   # foreign forward
    with s.session(SER, "appium", 180):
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
    s = RunScope(); a = AppiumAdapter(s, SER)
    with s.session(SER, "appium", 180):
        a.start_server(); a.create_session(PKG, ACT)
        src = a.source(); png = a.screenshot(); a.delete_session()
        open(os.path.join(OUT, "t9c-reconnect.png"), "wb").write(png)
    assert len(src) > 500 and png[:8] == b"\x89PNG\r\n\x1a\n" and png[-8:-4] == b"IEND", (len(src), png[:8])
    lf = appium_leftovers(s.run_id, 4733); assert lf == dict(owned=0, listening="0", lock="FREE"), lf
    assert ui2_procs() == 0 and "tcp:8211" not in fwd_list(), "residue after normal session end"
    return dict(page_source_chars=len(src), png_bytes=len(png), leftovers=lf, run_id=s.run_id)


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


for name, fn in [("T1 control: stdout/stderr/exit statuses", t1), ("T2 timeout kills remote tree (incl. setsid escapee)", t2),
                 ("T3 control after timeout", t3), ("T4 cancellation SIGTERM/SIGINT", t4), ("T5 SSH disconnect", t5),
                 ("T6 runner SIGKILL: dead-man + lease", t6), ("T7 exclusive device lock", t7),
                 ("T8 owned daemon/forward/tunnel cleanup only", t8), ("T10 input validation", t10), ("T12 exit-code classification", t12)]:
    record(name, fn)
if PKG and ACT:
    for name, fn in [("T9a engine failure (Appium bad device)", t9a), ("T9b Appium crash mid-session", t9b), ("T9c Appium reconnect after failures", t9c)]:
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
