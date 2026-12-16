#!/usr/bin/env python3
"""Phase 16 offline tests of cleanup and ownership (roadmap item 3b and the interrupted-run rules): the REAL remote scripts of the run scope (device lock, marker-based reap, forward removal)
are executed LOCALLY under a temporary HOME with a fake adb, and the local identity-verified cleanup (`me_cleanup`) is exercised with real local processes. No device, no host, no network.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase16/test_cleanup_offline.py
"""
import sys
sys.dont_write_bytecode = True
import json, os, signal, subprocess, tempfile, time, traceback, io, contextlib, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, SCRIPTS)
import me, me_runner as R, me_cleanup as CL, me_recovery as RC          # noqa: E402

RESULTS = []
SER = "emulator-5556"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def tmp():
    return tempfile.mkdtemp(dir=OUT)


SPAWNED = []


def spawn(run_id=None, trap_term=False, argv=("sleep", "300")):
    env = dict(os.environ)
    env.pop("ME_RUN_ID", None)
    if run_id:
        env["ME_RUN_ID"] = run_id
    cmd = list(argv) if not trap_term else ["bash", "-c", "trap '' TERM; while true; do sleep 0.2; done"]
    p = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    SPAWNED.append(p)
    time.sleep(0.15)
    return p


def alive(p):
    return p.poll() is None and CL.proc_identity(p.pid) is not None and CL.proc_identity(p.pid)["state"] not in ("Z", "X")


def reap_all():
    for p in SPAWNED:
        if p.poll() is None:
            p.kill()
        try:
            p.wait(timeout=5)
        except Exception:
            pass


def run_dir_for(run_id):
    d = os.path.join(tmp(), run_id)
    os.makedirs(os.path.join(d, "recovery"), mode=0o700)
    return d


RID_A, RID_B, RID_C = "me-20261215T010101-aaaaaaaa", "me-20261215T020202-bbbbbbbb", "me-20261215T030303-cccccccc"


# ================= K1-K3 local identity-verified cleanup =================
def t_identity_verification():
    rid = RID_A; rd = run_dir_for(rid)
    p = spawn(rid)
    rec = CL.record_process(rd, "tunnel", p.pid, rid, marker=True)
    ok, why = CL.verify(rec, rd); assert ok, why
    def bad(**over):
        r = dict(rec, **over); return CL.verify(r, rd)
    cases = {"start_ticks": rec["start_ticks"] + 1, "cmdline": ["sleep", "301"], "boot_id": "00000000-0000-0000-0000-000000000000", "uid": rec["uid"] + 1,
             "run_id": RID_B, "run_dir_name": "me-other", "pid": 1, "expects_marker": True}
    refused = {}
    for k, v in cases.items():
        if k == "expects_marker":
            q = spawn(None); r2 = CL.record_process(rd, "tunnel", q.pid, rid, marker=True)       # recorded as marked, but the process carries no marker
            ok2, why2 = CL.verify(r2, rd); assert not ok2 and "marker" in why2, why2; refused[k] = why2; continue
        ok2, why2 = bad(**{k: v}); assert not ok2, (k, why2); refused[k] = why2
    ok2, why2 = bad(pid=os.getpid()); assert not ok2
    # a process of the same user with the SAME command line and a different start is never accepted (pid reuse is modelled by changing the pid of a recorded identity)
    q = spawn(rid)
    ok2, why2 = bad(pid=q.pid); assert not ok2 and "start time differs" in why2, why2
    # a marker of another run is not this run's
    o = spawn(RID_B); r3 = CL.record_process(rd, "tunnel", o.pid, rid, marker=True); ok3, why3 = CL.verify(r3, rd); assert not ok3 and "marker" in why3
    # ended and zombie
    z = spawn(rid); r4 = CL.record_process(rd, "tunnel", z.pid, rid, marker=True); z.kill(); time.sleep(0.2)
    ok4, why4 = CL.verify(r4, rd); assert not ok4 and ("zombie" in why4 or "no longer exists" in why4), why4
    z.wait(); ok5, why5 = CL.verify(r4, rd); assert not ok5 and "no longer exists" in why5
    return {"refusals": refused}


def t_cleanup_only_verified_and_not_live_runs():
    rid = RID_A; rd = run_dir_for(rid)
    runner, tunnel, decoy_same_cmd, decoy_other_run, ignorer = spawn(None, argv=("sleep", "301")), spawn(rid), spawn(None), spawn(RID_B), spawn(rid, trap_term=True)
    CL.record_process(rd, "runner", runner.pid, rid)
    CL.record_process(rd, "tunnel", tunnel.pid, rid, marker=True)
    CL.record_process(rd, "tunnel", ignorer.pid, rid, marker=True)
    pl = CL.plan(rd); assert pl["runner_alive"] and all(x["verified"] for x in pl["resources"])
    # the run is not interrupted (its own process is alive with the recorded identity): nothing is touched
    out = CL.cleanup(rd, execute=True); assert "not an interrupted run" in out["refused"] and out["actions"] == [] and alive(tunnel) and alive(ignorer)
    runner.kill(); runner.wait(); time.sleep(0.2)
    # plan only: nothing signalled
    out = CL.cleanup(rd, execute=False); assert all(a["signalled"] == [] for a in out["actions"]) and alive(tunnel)
    # execute: both verified children end (the TERM-ignoring one only after the re-verified KILL); lookalikes and the other run's process survive
    out = CL.cleanup(rd, execute=True, grace_s=0.6)
    time.sleep(0.3)
    assert not alive(tunnel) and not alive(ignorer) and alive(decoy_same_cmd) and alive(decoy_other_run), [(a["role"], a["signalled"]) for a in out["actions"]]
    assert sorted(len(a["signalled"]) for a in out["actions"]) == [1, 2]
    log = [json.loads(l) for l in open(os.path.join(rd, CL.CLEANUP_FILE))]; assert any(x["event"] == "cleanup_action" for x in log)
    # a forged record naming a decoy's pid is refused and the decoy survives
    rd2 = run_dir_for(RID_C); d = spawn(RID_C); rec = CL.record_process(rd2, "tunnel", d.pid, RID_C, marker=True)
    forged = dict(rec, pid=decoy_same_cmd.pid); json.dump(forged, open(os.path.join(rd2, "x"), "w"))
    with open(os.path.join(rd2, CL.RES_FILE), "w") as fh:
        fh.write(json.dumps(dict(forged, event="resource")) + "\n")
    out = CL.cleanup(rd2, execute=True); assert alive(decoy_same_cmd) and out["actions"][0]["verified"] is False
    return {}


def t_signal_resource():
    rid = RID_B; rd = run_dir_for(rid)
    t = spawn(rid); CL.record_process(rd, "tunnel", t.pid, rid, marker=True)
    perm = [{"role": "tunnel", "signal": "STOP"}, {"role": "tunnel", "signal": "CONT"}]
    assert CL.signal_resource(rd, "tunnel", "KILL", perm)["sent"] is False and alive(t)                       # not permitted
    assert CL.signal_resource(rd, "runner", "STOP", perm)["sent"] is False                                       # no such record / role
    r = CL.signal_resource(rd, "tunnel", "STOP", perm); assert r["sent"]
    time.sleep(0.2); assert CL.proc_identity(t.pid)["state"] == "T"
    assert CL.signal_resource(rd, "tunnel", "CONT", perm)["sent"]
    time.sleep(0.2); assert CL.proc_identity(t.pid)["state"] in ("S", "R")
    # identity lost between the record and the signal: refused
    t.kill(); t.wait()
    r = CL.signal_resource(rd, "tunnel", "CONT", perm); assert not r["sent"] and "no longer exists" in r["reason"]
    # two records for one role: refused (ambiguous)
    t2 = spawn(rid); CL.record_process(rd, "tunnel", t2.pid, rid, marker=True); t3 = spawn(rid); CL.record_process(rd, "tunnel", t3.pid, rid, marker=True)
    assert not CL.signal_resource(rd, "tunnel", "STOP", perm)["sent"] and CL.proc_identity(t2.pid)["state"] != "T"
    return {}


# ================= K4-K6 the real run-scope scripts, executed locally =================
class LocalHost:
    """Runs the scope's static scripts locally with HOME=<tmp> and a fake adb (forward list in a file). Nothing is contacted."""
    def __init__(self):
        self.home = tmp(); self.sdk = os.path.join(self.home, "sdk"); os.makedirs(os.path.join(self.sdk, "platform-tools"))
        self.state = os.path.join(self.home, "forwards.txt"); open(self.state, "w").close()
        adb = os.path.join(self.sdk, "platform-tools", "adb")
        with open(adb, "w") as fh:
            fh.write('#!/bin/bash\nS="$FAKE_ADB_STATE"\nif [ "$1" = "forward" ] && [ "$2" = "--list" ]; then cat "$S"; exit 0; fi\n'
                     'if [ "$1" = "-s" ]; then ser="$2"; shift 2; fi\n'
                     'if [ "$1" = "forward" ] && [ "$2" = "--remove" ]; then grep -v "^$ser $3 " "$S" > "$S.n"; mv "$S.n" "$S"; exit 0; fi\n'
                     'if [ "$1" = "forward" ]; then echo "$ser $2 $3" >> "$S"; exit 0; fi\n'
                     'if [ "$1" = "shell" ]; then echo "shell $*" >> "$S.shell"; exit 0; fi\nexit 1\n')
        os.chmod(adb, 0o755)
        self.env = dict(os.environ, HOME=self.home, FAKE_ADB_STATE=self.state, ME_ANDROID_SDK_ROOT=self.sdk)
        self.calls = []

    def quick(self, host, script, args, timeout=30):
        self.calls.append(args)
        p = subprocess.run(["bash", "-s", "--"] + [str(a) for a in args], input=script.encode(), capture_output=True, timeout=timeout, env=self.env)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def forwards(self):
        return [l for l in open(self.state).read().splitlines() if l]

    def add_forward(self, ser, local, remote):
        with open(self.state, "a") as fh: fh.write(f"{ser} {local} {remote}\n")

    def lock_meta(self, serial=SER):
        try: return open(os.path.join(self.home, ".me-locks", serial, "meta")).read().split()
        except OSError: return None

    def set_expiry(self, serial, rid, eng, epoch):
        with open(os.path.join(self.home, ".me-locks", serial, "meta"), "w") as fh: fh.write(f"{rid} {eng} {epoch}\n")


class Env:
    def __enter__(self):
        self.h = LocalHost(); self.saved = (R._quick, os.environ.get("ME_ANDROID_SDK_ROOT"))
        R._quick = self.h.quick; os.environ["ME_ANDROID_SDK_ROOT"] = self.h.sdk
        return self.h
    def __exit__(self, *a):
        R._quick = self.saved[0]
        if self.saved[1] is None: os.environ.pop("ME_ANDROID_SDK_ROOT", None)
        else: os.environ["ME_ANDROID_SDK_ROOT"] = self.saved[1]


def persist_local(h, rid, desc):
    import base64
    d = os.path.join(h.home, ".me-runs", rid); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "cleanup"), "a") as fh: fh.write(base64.b64encode(json.dumps(desc, sort_keys=True).encode()).decode() + "\n")


def t_lock_lifecycle():
    with Env() as h:
        a, b = R.RunScope(host="h", run_id=RID_A), R.RunScope(host="h", run_id=RID_B)
        assert a.acquire_device(SER, "appium").startswith("ACQUIRED")
        try: b.acquire_device(SER, "appium"); raise AssertionError("second owner")
        except R.DeviceBusy: pass
        assert h.lock_meta()[0] == RID_A
        # release by a non-owner is refused and changes nothing; the owner's release works
        out = h.quick("h", R.LOCK_RELEASE, [SER, RID_B])[1]; assert out.startswith("NOT_OWNER") and h.lock_meta()[0] == RID_A
        assert a.release_device().startswith("RELEASED") and h.lock_meta() is None
        # heartbeat renews only for the owner and reports a lost lock
        a.acquire_device(SER, "appium"); out = h.quick("h", R.LOCK_HEARTBEAT, [SER, RID_A, 30])[1]; assert out.startswith("RENEWED")
        out = h.quick("h", R.LOCK_HEARTBEAT, [SER, RID_B, 30])[1]; assert out.startswith("LOST")
        # ambiguous metadata: fail closed, nothing taken over
        open(os.path.join(h.home, ".me-locks", SER, "meta"), "w").write("garbage\n"); os.utime(os.path.join(h.home, ".me-locks", SER), (1, 1))
        try: b.acquire_device(SER, "appium"); raise AssertionError("took an ambiguous lock")
        except R.StaleOwnerAmbiguous: pass
    return {}


def t_stale_takeover_reaps_only_owned():
    with Env() as h:
        a, b = R.RunScope(host="h", run_id=RID_A), R.RunScope(host="h", run_id=RID_B)
        a.acquire_device(SER, "appium")
        owned1, owned2 = spawn(RID_A), spawn(RID_A)
        decoy_other, decoy_nomarker = spawn(RID_C), spawn(None, argv=("bash", "-c", "sleep 300 # " + RID_A))              # another run's process; a process whose command line merely mentions the run id
        pidfile_decoy = spawn(None)                                                                          # a recorded pid that is NOT owned: pid files are never used to find processes
        d = os.path.join(h.home, ".me-runs", RID_A); os.makedirs(d); open(os.path.join(d, "pid.1"), "w").write(str(pidfile_decoy.pid))
        persist_local(h, RID_A, {"kind": "forward", "serial": SER, "local": "tcp:8211", "remote": "tcp:6790"})
        persist_local(h, RID_A, {"kind": "device_shell", "serial": SER, "command": "am force-stop io.appium.uiautomator2.server"})
        h.add_forward(SER, "tcp:8211", "tcp:6790")                                                          # run A's forward
        persist_local(h, RID_A, {"kind": "forward", "serial": SER, "local": "tcp:8300", "remote": "tcp:6790"})
        h.add_forward(SER, "tcp:8300", "tcp:5555")                                                          # A's recorded local port now points elsewhere (re-pointed by someone else): exact line absent, must stay
        h.add_forward(SER, "tcp:9999", "tcp:6790")                                                          # foreign forward
        h.add_forward("emulator-5554", "tcp:8211", "tcp:6790")                                              # another device
        # while A's lease is valid nobody may take over
        try: b.acquire_device(SER, "appium"); raise AssertionError("took a live lock")
        except R.DeviceBusy: pass
        assert alive(owned1) and h.forwards().count(f"{SER} tcp:8211 tcp:6790") == 1
        h.set_expiry(SER, RID_A, "appium", int(time.time()) - 5)                                             # A died: lease expired
        out = b.acquire_device(SER, "appium"); assert out.startswith("ACQUIRED_AFTER_STALE"), out
        time.sleep(0.3)
        assert not alive(owned1) and not alive(owned2), "owned processes survived"
        assert alive(decoy_other) and alive(decoy_nomarker) and alive(pidfile_decoy), ("a process that is not owned was touched", alive(decoy_other), alive(decoy_nomarker), alive(pidfile_decoy))
        fw = h.forwards(); assert f"{SER} tcp:8211 tcp:6790" not in fw and f"{SER} tcp:8300 tcp:5555" in fw and f"{SER} tcp:9999 tcp:6790" in fw and "emulator-5554 tcp:8211 tcp:6790" in fw, fw
        assert h.lock_meta()[0] == RID_B and b.stale_cleanup["stale_run"] == RID_A
        assert os.path.exists(os.path.join(h.home, ".me-runs", RID_A, "reaped"))
    return {"forwards_left": fw}


def t_takeover_refusals():
    with Env() as h:
        # a descriptor for another device, a malformed forward, a disallowed device command, an unknown kind and an unreadable line: all refuse BEFORE anything is touched
        for desc, why in (({"kind": "forward", "serial": "emulator-5554", "local": "tcp:8211", "remote": "tcp:6790"}, "another device"), ({"kind": "forward", "serial": SER, "local": "tcp:1", "remote": "tcp:6790"}, "malformed"),
                          ({"kind": "device_shell", "serial": SER, "command": "rm -rf /sdcard"}, "allow-list"), ({"kind": "mystery", "serial": SER}, "unknown kind")):
            h2 = LocalHost(); R._quick = h2.quick; os.environ["ME_ANDROID_SDK_ROOT"] = h2.sdk
            a, b = R.RunScope(host="h", run_id=RID_A), R.RunScope(host="h", run_id=RID_B)
            a.acquire_device(SER, "appium"); victim = spawn(RID_A); persist_local(h2, RID_A, desc); h2.add_forward(SER, "tcp:8211", "tcp:6790")
            h2.set_expiry(SER, RID_A, "appium", int(time.time()) - 5)
            try: b.acquire_device(SER, "appium"); raise AssertionError(why)
            except R.StaleOwnerAmbiguous: pass
            assert alive(victim) and h2.forwards() == [f"{SER} tcp:8211 tcp:6790"] and h2.lock_meta()[0] == RID_A, why                 # nothing was touched, the lock still names A
        h3 = LocalHost(); R._quick = h3.quick; os.environ["ME_ANDROID_SDK_ROOT"] = h3.sdk
        a, b = R.RunScope(host="h", run_id=RID_A), R.RunScope(host="h", run_id=RID_B)
        a.acquire_device(SER, "appium"); open(os.path.join(h3.home, ".me-runs", "x"), "w") if False else None
        os.makedirs(os.path.join(h3.home, ".me-runs", RID_A)); open(os.path.join(h3.home, ".me-runs", RID_A, "cleanup"), "w").write("not-base64!!\n")
        h3.set_expiry(SER, RID_A, "appium", int(time.time()) - 5)
        try: b.acquire_device(SER, "appium"); raise AssertionError("unreadable descriptor")
        except R.StaleOwnerAmbiguous: pass
        # the lock changed hands between the reap and the takeover: refused, not forced
        h4 = LocalHost(); R._quick = h4.quick; os.environ["ME_ANDROID_SDK_ROOT"] = h4.sdk
        a = R.RunScope(host="h", run_id=RID_A); a.acquire_device(SER, "appium"); h4.set_expiry(SER, RID_A, "appium", int(time.time()) - 5)
        out = h4.quick("h", R.LOCK_ACQUIRE, [SER, RID_B, "appium", 30])[1]; assert out.startswith("STALE")
        h4.set_expiry(SER, RID_C, "appium", int(time.time()) + 60)                                           # a third run took the lock meanwhile
        out = h4.quick("h", R.LOCK_TAKEOVER, [SER, RID_B, "appium", 30, RID_A])[1]; assert out.startswith("TAKEOVER_REFUSED") and h4.lock_meta()[0] == RID_C
    return {}


def t_scope_cleanup_exact_resources():
    with Env() as h:
        s = R.RunScope(host="h", run_id=RID_A); s.acquire_device(SER, "appium")
        tun = spawn(RID_A); s.tunnels.append(tun)                                                           # the scope's own handle (a Popen)
        owned = spawn(RID_A); foreign = spawn(RID_B); lookalike = spawn(None, argv=("bash", "-c", "sleep 300 # " + RID_A))
        s.forwards.append((SER, "tcp:8211", "tcp:6790")); h.add_forward(SER, "tcp:8211", "tcp:6790"); h.add_forward(SER, "tcp:8212", "tcp:1234"); h.add_forward(SER, "tcp:7000", "tcp:6790")
        hooks = []; s.add_cleanup("hook", lambda: hooks.append(1) or {"status": "ok"})
        s.cleanup()
        time.sleep(0.3)
        assert not alive(tun) and not alive(owned) and alive(foreign) and alive(lookalike) and hooks == [1], (alive(tun), alive(owned), alive(foreign), alive(lookalike), hooks)
        assert h.forwards() == [f"{SER} tcp:8212 tcp:1234", f"{SER} tcp:7000 tcp:6790"], h.forwards()
        assert h.lock_meta() is None and s.lock is None
        s.cleanup()                                                                                          # idempotent
        # a run that never held the lock cannot release another run's lock
        a, b = R.RunScope(host="h", run_id=RID_A), R.RunScope(host="h", run_id=RID_B); a.acquire_device(SER, "appium")
        b.lock = (SER, "appium", 30); b.cleanup_done = False; b.release_device(); assert h.lock_meta()[0] == RID_A
    return {}


def t_local_tunnel_is_recorded():
    # `qa run` wraps the scope's local_tunnel so that the ssh tunnel's identity (pid, start time, command line, user) is recorded; the promoted runner itself is unchanged and sets no marker,
    # so cleanup verifies that tunnel by identity alone (expects_marker False)
    rd = run_dir_for(RID_A)
    s = R.RunScope(host="h", run_id=RID_A)
    saved, saved_sleep = R.subprocess.Popen, R.time.sleep
    R.subprocess.Popen = lambda argv, **kw: saved(["sleep", "300"], **{k: v for k, v in kw.items() if k != "argv"})
    R.time.sleep = lambda x: None
    try:
        orig = s.local_tunnel
        def rec_tunnel(*a, **k):
            before = {t.pid for t in s.tunnels}; out = orig(*a, **k)
            for t in s.tunnels:
                if t.pid not in before: CL.record_process(rd, "tunnel", t.pid, RID_A, marker=False)
            return out
        s.local_tunnel = rec_tunnel
        s.local_tunnel(14733, 4733)
    finally:
        R.subprocess.Popen = saved; R.time.sleep = saved_sleep
    SPAWNED.extend(s.tunnels); time.sleep(0.15)
    recs = CL.resources(rd); assert len(recs) == 1 and recs[0]["role"] == "tunnel" and recs[0]["expects_marker"] is False
    ok, why = CL.verify(recs[0], rd); assert ok, why
    return {}


# ================= K7 CLI =================
def t_cli_cleanup_and_fault_signal():
    rid = RID_C; rd = run_dir_for(rid)
    runner, tun = spawn(None, argv=("sleep", "302")), spawn(rid)
    CL.record_process(rd, "runner", runner.pid, rid); CL.record_process(rd, "tunnel", tun.pid, rid, marker=True)
    fa = {"schema": RC.FAULT_SCHEMA, "fault_id": "F-1", "permitted_signals": [{"role": "tunnel", "signal": "STOP"}, {"role": "tunnel", "signal": "CONT"}]}
    fpath = os.path.join(os.path.dirname(rd), "fa.json"); json.dump(fa, open(fpath, "w"))
    def cli(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, json.loads(buf.getvalue())
    rc, j = cli(["qa", "cleanup-plan", "--run-dir", rd]); assert rc == 0 and j["runner_alive"] and all(x["verified"] for x in j["resources"]) and "never touches them" in j["remote_resources"]
    rc, j = cli(["qa", "cleanup-run", "--run-dir", rd, "--execute"]); assert "refused" in j and alive(tun)                  # live run: refused
    # fault-signal needs the manifest record of this very authorization
    rc, j = cli(["qa", "fault-signal", "--run-dir", rd, "--fault-authorization", fpath, "--role", "tunnel", "--signal", "STOP"]); assert rc != 0
    json.dump({"fault_injection": {"fault_id": "F-1", "sha256": hashlib.sha256(open(fpath, "rb").read()).hexdigest()}}, open(os.path.join(rd, "manifest.json"), "w"))
    rc, j = cli(["qa", "fault-signal", "--run-dir", rd, "--fault-authorization", fpath, "--role", "tunnel", "--signal", "KILL"]); assert rc != 0 and not j["sent"] and alive(tun)
    rc, j = cli(["qa", "fault-signal", "--run-dir", rd, "--fault-authorization", fpath, "--role", "tunnel", "--signal", "STOP"]); assert rc == 0 and j["sent"]
    cli(["qa", "fault-signal", "--run-dir", rd, "--fault-authorization", fpath, "--role", "tunnel", "--signal", "CONT"])
    runner.kill(); runner.wait(); time.sleep(0.2)
    rc, j = cli(["qa", "cleanup-run", "--run-dir", rd, "--execute"]); assert rc == 0 and j["executed"]; time.sleep(0.3); assert not alive(tun)
    return {}


TESTS = [
    ("K1 identity verification: every recorded field must still match; pid reuse, other runs' markers, zombies, forged records are refused", t_identity_verification),
    ("K2 local cleanup: never while the run's own process is alive; only verified resources; TERM then re-verified KILL; lookalikes and other runs untouched", t_cleanup_only_verified_and_not_live_runs),
    ("K3 audited signals only for permitted role/signal pairs on a verified resource", t_signal_resource),
    ("K4 device lock scripts (real, run locally): exclusive, owner-only release and heartbeat, ambiguous metadata fails closed", t_lock_lifecycle),
    ("K5 stale takeover (real scripts): only marked processes and exact forward lines of the dead run go; pid files, lookalikes, other runs, other devices untouched", t_stale_takeover_reaps_only_owned),
    ("K6 takeover refusals: foreign device, malformed or unlisted descriptors, unreadable records, lock changed meanwhile: nothing is touched", t_takeover_refusals),
    ("K7 scope cleanup: own tunnel, own processes, exact forwards, hooks, lock; idempotent; cannot release another run's lock", t_scope_cleanup_exact_resources),
    ("K8 the scope's local tunnel is recorded with its identity (the promoted runner is unchanged)", t_local_tunnel_is_recorded),
    ("K9 CLI: cleanup-plan, cleanup-run, fault-signal (needs the run's own fault record)", t_cli_cleanup_and_fault_signal),
]

if __name__ == "__main__":
    try:
        for name, fn in TESTS:
            record(name, fn)
    finally:
        reap_all()
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
