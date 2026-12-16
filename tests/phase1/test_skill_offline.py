#!/usr/bin/env python3
"""Phase 1 offline validation of the mobile-explorer skill. No device and no execution host are used.

Everything that needs the real host/device is in test_skill_online.py and test_runner_regression.py.
Env: ME_TEST_OUT = evidence directory (results.json, per-test run directories are written below it).
Run: python3 -B tests/phase1/test_skill_offline.py
"""
import sys
sys.dont_write_bytecode = True
import ast, contextlib, hashlib, json, os, re, shutil, signal, subprocess, tempfile, time, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(ROOT, "mobile-explorer")
SCRIPTS = os.path.join(SKILL, "scripts")
ME = os.path.join(SCRIPTS, "me.py")
OUT = os.environ.get("ME_TEST_OUT") or tempfile.mkdtemp(prefix="me-phase1-offline-")
os.makedirs(OUT, exist_ok=True)
RUNS = os.path.join(OUT, "test-runs")
sys.path.insert(0, SCRIPTS)
import me_config, me_runner, me_engine, me_explorer, me_sim, me_run                      # noqa: E402
import me as cli                                                                            # noqa: E402
from me_engine import parse_hierarchy, fingerprint                                          # noqa: E402

RESULTS = []
CLEAN_ENV = {k: v for k, v in os.environ.items() if not k.startswith("ME_")}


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


def run_me(args, env=None, timeout=120, extra_env=None):
    e = dict(CLEAN_ENV if env is None else env)
    e.update(extra_env or {})
    p = subprocess.run([sys.executable, "-B", ME] + args, capture_output=True, text=True, timeout=timeout, env=e, cwd=ROOT)
    try:
        body = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        body = None
    return p.returncode, body, p.stderr


def sim_run(name, extra=(), expect=None):
    rd = os.path.join(RUNS, name)
    rc, body, err = run_me(["--runs-dir", rd, "explore", "--engine", "simulated", "--strategy", "v1", "--settle-seconds", "0"] + list(extra))   # these are the Phase 1 core tests; the Phase 4 default strategy is covered in tests/phase4/
    return rc, body, err, rd


def load_run(body):
    d = body["run_dir"]
    return (json.load(open(os.path.join(d, "manifest.json"))), json.load(open(os.path.join(d, "traversal.json"))) if os.path.exists(os.path.join(d, "traversal.json")) else None,
            [json.loads(l) for l in open(os.path.join(d, "actions", "actions.jsonl"))] if os.path.exists(os.path.join(d, "actions", "actions.jsonl")) else [])


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


# ===================================================================================================================
def t_structure():
    assert sorted(os.listdir(SKILL)) == ["SKILL.md", "reference", "scripts"], os.listdir(SKILL)
    exp_scripts = {"engine_appium.py", "me.py", "me_config.py", "me_engine.py", "me_explorer.py", "me_run.py", "me_runner.py", "me_sim.py", "ui_appium.py",
                   "me_lifecycle.py", "me_state.py", "me_capture.py", "me_observe.py", "me_dfs.py", "me_graph.py", "me_input.py", "engine_mcp.py", "engine_mobilemcp.py", "engine_maestro.py", "me_agent.py", "me_report.py", "me_platform.py", "me_permissions.py", "me_redact.py", "me_workflow.py", "me_constants.py", "me_network.py", "me_netcap.py", "me_netproxy.py", "me_mitm_addon.py", "me_export.py", "me_storage.py", "me_static.py", "me_static_scan.py", "me_model.py", "me_surface.py", "me_qa.py", "me_privacy.py", "me_testgen.py", "me_testrun.py", "me_recovery.py", "me_selectors.py", "me_cleanup.py"}   # Phase 2: lifecycle module; Phase 3: state model, capture recorder, observe steps; Phase 4 (2026-10-22): family graph explorer
    assert set(os.listdir(SCRIPTS)) == exp_scripts, set(os.listdir(SCRIPTS)) ^ exp_scripts
    assert sorted(os.listdir(os.path.join(SKILL, "reference"))) == ['INDEX.md', 'agent-exploration.md', 'agent-interfaces.md', 'attack-surface.md', 'configuration.md', 'evidence-and-recovery.md', 'exploration.md', 'graph-exploration.md', 'https-provisioning.md', 'interfaces.md', 'lifecycle.md', 'network.md', 'permissions.md', 'platform-intelligence.md', 'qa-execution.md', 'qa-planning.md', 'recovery.md', 'relationship-model.md', 'reports.md', 'state-discovery.md', 'static-analysis.md', 'storage.md', 'workflows.md']
    text = open(os.path.join(SKILL, "SKILL.md")).read()
    m = re.match(r"^---\nname: (.+)\ndescription: (.+)\n---\n", text)
    assert m and m.group(1) == "mobile-explorer" and 20 < len(m.group(2)) <= 1024, "front matter"
    n = text.count("\n")
    assert n <= 120, f"SKILL.md too long ({n} lines)"
    for kw in ("depth-first", "--authorized", "timeout", "evidence", "device", "observation", "BACK", "lock", "explicit authorization", "Site Explorer"):
        assert kw.lower() in text.lower(), f"SKILL.md missing topic {kw!r}"
    for ref in ("reference/interfaces.md", "reference/configuration.md", "reference/evidence-and-recovery.md", "reference/lifecycle.md", "reference/exploration.md", "reference/INDEX.md", "reference/state-discovery.md", "reference/graph-exploration.md", "reference/agent-exploration.md", "reference/agent-interfaces.md"):
        assert ref in text, f"SKILL.md does not point to {ref}"
    assert not any(n in ("runs", "__pycache__") for _, dirs, files in os.walk(SKILL) for n in dirs + files), "run output or pycache inside the skill"
    return dict(skill_md_lines=n, scripts=sorted(exp_scripts))


def t_syntax_imports():
    mods = []
    for f in sorted(glob.glob(os.path.join(SCRIPTS, "*.py"))):
        ast.parse(open(f).read(), f)
        mods.append(os.path.basename(f)[:-3])
    for m in mods:
        if m == "me":
            continue
        p = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {SCRIPTS!r}); import {m}"], capture_output=True, text=True, cwd=ROOT, timeout=60)
        assert p.returncode == 0, (m, p.stderr[-300:])
    p = subprocess.run([sys.executable, "-B", ME, "--help"], capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert p.returncode == 0 and "doctor" in p.stdout
    forbidden = re.compile(r"emulator-5554|android_10|api_29|192\.168\.|mobsf|mobile-explorer-host|b3nac|injuredandroid|/home/kali|pixel_7|sdk_gphone", re.I)
    hits = []
    for base in (SKILL,):
        for dp, _, fs in os.walk(base):
            for f in fs:
                for i, l in enumerate(open(os.path.join(dp, f)).read().split("\n"), 1):
                    if forbidden.search(l):
                        hits.append(f"{os.path.relpath(os.path.join(dp, f), ROOT)}:{i}")
    assert not hits, f"hardcoded device/host values found: {hits}"
    assert not os.path.exists(os.path.join(SCRIPTS, "__pycache__")), "pycache created in the skill"
    return dict(modules_imported=len(mods) - 1, hardcoded_value_hits=0)


def _without_reap(src):
    a = src.index("REAP = r'''"); b = src.index("'''\n", a + 12) + 4
    return src[:a] + src[b:], src[a:b]


def t_promoted_identity():
    """engine_appium.py is byte-identical to the Phase 0 original. me_runner.py was changed on 2026-10-19 ONLY inside the REAP
    script (T9a root cause); the pre-change promoted copy is kept as a baseline and must itself still equal the Phase 0 original."""
    p0 = os.path.join(ROOT, "phase0-tools"); base = os.path.join(ROOT, "tests/phase1/baseline/me_runner.promoted-before-reap-fix.py")
    assert sha(os.path.join(SCRIPTS, "engine_appium.py")) == sha(os.path.join(p0, "engine_appium.py")), "engine_appium.py differs from the Phase 0 original"
    assert sha(base) == sha(os.path.join(p0, "me_runner.py")), "the retained pre-change baseline no longer equals the Phase 0 original"
    cur = open(os.path.join(SCRIPTS, "me_runner.py")).read(); old = open(base).read()
    cur_rest, cur_reap = _without_reap(cur); old_rest, old_reap = _without_reap(old)
    assert cur_rest == old_rest, "me_runner.py differs from the baseline OUTSIDE the REAP script"
    assert cur_reap != old_reap, "REAP unchanged: this test documents the T9a correction"
    rec = open(os.path.join(ROOT, "runs/phase0-2026-10-13/runner/run6-obs015-016-final/code-sha256.txt")).read()
    assert sha(os.path.join(SCRIPTS, "engine_appium.py"))[:16] in rec and sha(base)[:16] in rec, "baseline hashes not in the run 6 record"
    return dict(engine_appium="byte-identical to Phase 0", me_runner="differs from Phase 0 only in the REAP script",
                baseline_sha256=sha(base), current_sha256=sha(os.path.join(SCRIPTS, "me_runner.py")))


def t_config():
    ok = dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/opt/sdk")
    cfg = me_config.load(env=ok, cwd=tempfile.gettempdir())
    assert cfg["ssh_alias"] == "alias1" and cfg["engines_dir"] == "$HOME/me-engines" and cfg["device_serial"] is None
    def bad(env, **kw):
        try:
            me_config.load(env=env, cwd=tempfile.gettempdir(), **kw); return None
        except me_config.ConfigError as e:
            return e.problems
    cases = {
        "missing_all": bad({}),
        "alias_option_injection": bad(dict(ok, ME_SSH_ALIAS="-oProxyCommand=x")),
        "alias_space": bad(dict(ok, ME_SSH_ALIAS="a b")),
        "sdk_relative": bad(dict(ok, ME_ANDROID_SDK_ROOT="sdk/relative")),
        "sdk_shell_chars": bad(dict(ok, ME_ANDROID_SDK_ROOT="/opt/sdk;rm -rf /")),
        "serial_bad": bad(dict(ok, ME_DEVICE_SERIAL="x;y")),
        "port_range": bad(dict(ok, ME_APPIUM_LOCAL_PORT="80")),
        "port_dup": bad(dict(ok, ME_APPIUM_LOCAL_PORT="4733")),
        "engines_bad": bad(dict(ok, ME_ENGINES_DIR="$HOME/x;y")),
        "runs_inside_skill": bad(dict(ok, ME_RUNS_DIR=os.path.join(SKILL, "runs"))),
    }
    for k, v in cases.items():
        assert v, f"{k}: expected configuration errors, got none"
    assert len(cases["missing_all"]) == 2, cases["missing_all"]
    d = tempfile.mkdtemp()
    f1 = os.path.join(d, "c.json"); json.dump({"ssh_alias": "fromfile", "sdk_root": "/opt/sdk", "device_serial": "S1"}, open(f1, "w"))
    c = me_config.load(env={}, config_file=f1, cwd=d)
    assert c["ssh_alias"] == "fromfile" and c["device_serial"] == "S1"
    c = me_config.load(env={"ME_SSH_ALIAS": "fromenv"}, config_file=f1, cwd=d)
    assert c["ssh_alias"] == "fromenv", "environment must override the file"
    c = me_config.load(env={}, config_file=f1, overrides={"ssh_alias": "fromcli"}, cwd=d)
    assert c["ssh_alias"] == "fromcli", "CLI must override everything"
    f2 = os.path.join(d, "u.json"); json.dump({"ssh_alias": "a", "sdk_root": "/s", "bogus": 1}, open(f2, "w"))
    assert any("unknown key" in p for p in bad({}, config_file=f2))
    f3 = os.path.join(d, "s.json"); json.dump({"ssh_alias": "a", "sdk_root": "/s", "ssh_password": "x", "api_token": "y"}, open(f3, "w"))
    pr = bad({}, config_file=f3); assert sum("secret" in p for p in pr) == 2, pr
    f4 = os.path.join(d, "bad.json"); open(f4, "w").write("{not json")
    assert any("cannot read" in p for p in bad({}, config_file=f4))
    assert "ssh_password" not in me_config.load(env=ok, cwd=d).redacted()
    shutil.rmtree(d)
    return dict(invalid_cases_rejected=len(cases), precedence="cli > env > file > default")


def t_cli_errors():
    r = {}
    rc, body, _ = run_me(["doctor"]); assert rc == 64 and body["error"]["code"] == "configuration_error" and len(body["error"]["problems"]) == 2; r["doctor_no_config"] = rc
    rc, body, _ = run_me(["doctor"], extra_env=dict(ME_SSH_ALIAS="-oBad", ME_ANDROID_SDK_ROOT="/s")); assert rc == 64; r["bad_alias"] = rc
    rd = os.path.join(RUNS, "usage")
    rc, body, _ = run_me(["--runs-dir", rd, "explore", "--package", "com.example.app"], extra_env=dict(ME_SSH_ALIAS="a", ME_ANDROID_SDK_ROOT="/s"))
    assert rc == 64 and body["error"]["code"] == "authorization_required", body; r["no_authorization"] = rc
    assert not os.path.exists(rd), "a refused explore must not create a run directory"
    rc, body, _ = run_me(["--runs-dir", rd, "explore", "--engine", "simulated", "--package", "not a package"]); assert rc == 64; r["bad_package"] = rc
    rc, body, _ = run_me(["--runs-dir", rd, "explore", "--engine", "simulated", "--max-depth", "0"]); assert rc == 64; r["bad_budget"] = rc
    rc, body, _ = run_me(["--runs-dir", rd, "explore", "--engine", "simulated", "--deny-pattern", "("]); assert rc == 64; r["bad_regex"] = rc
    rc, body, _ = run_me(["--runs-dir", os.path.join(SKILL, "runs"), "explore", "--engine", "simulated"]); assert rc == 64 and any("inside the skill" in p for p in body["error"]["problems"]); r["runs_dir_in_skill"] = rc
    assert not os.path.exists(os.path.join(SKILL, "runs"))
    rc, body, _ = run_me(["--config", "/nonexistent/c.json", "doctor", "--skip-remote"]); assert rc == 64; r["missing_config_file"] = rc
    rc, body, _ = run_me(["doctor", "--skip-remote"], extra_env=dict(ME_SSH_ALIAS="a", ME_ANDROID_SDK_ROOT="/s", ME_RUNS_DIR=os.path.join(RUNS, "doc")))
    assert rc == 0 and body["ok"]; r["doctor_skip_remote"] = rc
    return r


def t_unavailable_runner():
    env = dict(ME_SSH_ALIAS="me-no-such-host.invalid", ME_ANDROID_SDK_ROOT="/opt/sdk")
    out = {}
    for name, args in (("doctor", ["doctor"]), ("devices", ["devices"]), ("select", ["select"])):
        t = time.monotonic(); rc, body, err = run_me(["--runs-dir", os.path.join(RUNS, "unavail")] + args, extra_env=env, timeout=90)
        el = time.monotonic() - t
        assert rc == 69 and body and body["ok"] is False, (name, rc, body)
        assert body.get("error", {}).get("code") in ("runner_unavailable", "runner_error"), body
        assert el < 45, f"{name} took {el:.0f}s"
        out[name] = dict(exit=rc, seconds=round(el, 1), code=body["error"]["code"])
    rd = os.path.join(RUNS, "unavail-explore")
    rc, body, err = run_me(["--runs-dir", rd, "explore", "--authorized", "--package", "com.example.app"], extra_env=env, timeout=90)
    assert rc == 69 and body["status"] == "failed", (rc, body)
    m = json.load(open(os.path.join(body["run_dir"], "manifest.json")))
    assert m["status"] == "failed" and m["errors"] and m["finished_at"], m
    out["explore"] = dict(exit=rc, run_status=m["status"], error=m["errors"][0]["code"])
    left = subprocess.run(["pgrep", "-fc", "me-no-such-host"], capture_output=True, text=True).stdout.strip()
    assert left in ("0", "1"), left          # 1 may be pgrep matching its own command line
    return out


def t_device_selection():
    txt = "List of devices attached\n* daemon not running; starting now\nAAA\tdevice product:x model:y\nBBB\toffline\nCCC\tunauthorized\n\n"
    devs = cli.parse_adb_devices(txt)
    assert [(d["serial"], d["state"]) for d in devs] == [("AAA", "device"), ("BBB", "offline"), ("CCC", "unauthorized")], devs
    assert cli.parse_adb_devices("List of devices attached\n\n") == []
    assert cli.choose_device(devs)["serial"] == "AAA"                              # the only ready device
    assert cli.choose_device(devs, "AAA")["serial"] == "AAA"
    def err(devs_, explicit=None):
        try:
            cli.choose_device(devs_, explicit); return None
        except cli.SelectionError as e:
            return (e.code, e.exit_code)
    assert err([]) == ("no_device", 69)
    assert err(devs, "BBB") == ("device_not_ready", 69)
    assert err(devs, "ZZZ") == ("device_not_found", 69)
    assert err(devs, "x;y")[0] == "invalid_serial"
    two = devs + [{"serial": "DDD", "state": "device", "detail": ""}]
    assert err(two) == ("device_selection_ambiguous", 64), "several ready devices must never be guessed"
    assert cli.choose_device(two, "DDD")["serial"] == "DDD"
    # unusual serials are accepted without any assumption about their format
    odd = [{"serial": "10.0.0.7:5555", "state": "device", "detail": ""}]
    assert cli.choose_device(odd)["serial"] == "10.0.0.7:5555"
    return dict(cases="parse(2) + choose(9)")


class StubScope:
    """Minimal stand-in for RunScope: enough for the adapter's identity checks, no network."""
    def __init__(self, lock):
        self.lock, self.events = lock, []
    def log(self, kind, **kw): self.events.append((kind, kw))
    def add_cleanup(self, *a, **k): raise AssertionError("must not be reached on a mismatch")
    def own_forward(self, *a, **k): raise AssertionError("must not be reached on a mismatch")


def t_adapter_identity():
    import engine_appium, ui_appium
    def boom(*a, **k): raise AssertionError("an HTTP/engine call was made")
    out = {}
    try: engine_appium.AppiumAdapter(StubScope(None), "SER-A"); raise AssertionError("adapter without a lock was accepted")
    except me_runner.RunnerError as e: out["no_lock"] = "rejected"
    try: engine_appium.AppiumAdapter(StubScope(("SER-A", "appium", 30)), "SER-B"); raise AssertionError("mismatching serial accepted")
    except me_runner.DeviceMismatch: out["init_mismatch"] = "rejected"
    try: ui_appium.AppiumUI(StubScope(("SER-A", "appium", 30)), "SER-B"); raise AssertionError("UI engine accepted a mismatching serial")
    except me_runner.DeviceMismatch: out["ui_init_mismatch"] = "rejected"
    a = engine_appium.AppiumAdapter(StubScope(("SER-A", "appium", 30)), "SER-A"); a._req = boom
    b = engine_appium.AppiumAdapter(StubScope(("SER-A", "appium", 30))); assert b.serial == "SER-A"
    u = ui_appium.AppiumUI(StubScope(("SER-A", "appium", 30))); assert u.serial == "SER-A"
    try: a.create_session("com.x.y", ".A", udid="SER-B"); raise AssertionError("create_session accepted another udid")
    except me_runner.DeviceMismatch: out["session_udid_mismatch"] = "rejected before any HTTP call"
    sc = me_runner.RunScope(host="unused-host", lease_s=30, heartbeat_s=5)
    sc.lock = ("SER-A", "appium", 30)
    for label, fn in {"adb_forward": lambda: sc.adb_forward("SER-B", 47000, "x"), "own_forward": lambda: sc.own_forward("SER-B", "tcp:47001", "tcp:6790"),
                      "device_shell": lambda: sc.device_shell("SER-B", "am force-stop a.b.c")}.items():
        try: fn(); raise AssertionError(f"{label} accepted a mismatching serial")
        except me_runner.DeviceMismatch: out[label] = "rejected"
    assert sc.idx == 0, "a mismatch must not issue any remote command"
    return out


# ---- the promoted remote scripts, executed locally against a temporary HOME ------------------------------------------
def bash(script, args, home, env_extra=None, timeout=30):
    env = {"PATH": os.environ["PATH"], "HOME": home}
    env.update(env_extra or {})
    p = subprocess.run(["bash", "-s", "--"] + [str(a) for a in args], input=script, capture_output=True, text=True, env=env, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def t_lock_scripts_local():
    home = tempfile.mkdtemp(); R = me_runner; out = {}
    rid1, rid2, rid3 = "me-20260101T000001-aaaaaaa1", "me-20260101T000002-aaaaaaa2", "me-20260101T000003-aaaaaaa3"
    rc, o, _ = bash(R.LOCK_ACQUIRE, ["devA", rid1, "appium", 30], home); assert (rc, o) == (0, "ACQUIRED"), (rc, o)
    rc, o, _ = bash(R.LOCK_ACQUIRE, ["devA", rid2, "maestro", 30], home); assert rc == 10 and o.startswith("BUSY " + rid1), (rc, o); out["competing_engine"] = "BUSY"
    meta0 = open(os.path.join(home, ".me-locks/devA/meta")).read().split()
    time.sleep(1.1)
    rc, o, _ = bash(R.LOCK_HEARTBEAT, ["devA", rid1, 30], home); assert o == "RENEWED"
    meta1 = open(os.path.join(home, ".me-locks/devA/meta")).read().split()
    assert int(meta1[2]) > int(meta0[2]), "heartbeat must extend the lease"; out["heartbeat"] = "renewed"
    rc, o, _ = bash(R.LOCK_HEARTBEAT, ["devA", rid2, 30], home); assert rc == 11 and o.startswith("LOST"); out["heartbeat_not_owner"] = "LOST"
    rc, o, _ = bash(R.LOCK_RELEASE, ["devA", rid2], home); assert rc == 11 and o.startswith("NOT_OWNER"), o
    assert os.path.isdir(os.path.join(home, ".me-locks/devA")), "a non-owner must not release the lock"
    rc, o, _ = bash(R.LOCK_RELEASE, ["devA", rid1], home); assert o == "RELEASED" and not os.path.exists(os.path.join(home, ".me-locks/devA"))
    # stale: expired lease with a valid owner id => STALE, and acquire itself must NOT take it over
    os.makedirs(os.path.join(home, ".me-locks/devB")); open(os.path.join(home, ".me-locks/devB/meta"), "w").write(f"{rid1} appium 1000000000\n")
    rc, o, _ = bash(R.LOCK_ACQUIRE, ["devB", rid2, "appium", 30], home); assert rc == 12 and o.startswith("STALE " + rid1), (rc, o)
    assert open(os.path.join(home, ".me-locks/devB/meta")).read().split()[0] == rid1, "acquire must not take over by itself"; out["stale"] = "reported, not taken"
    rc, o, _ = bash(R.LOCK_TAKEOVER, ["devB", rid2, "appium", 30, rid3], home); assert rc == 13 and o.startswith("TAKEOVER_REFUSED"), (rc, o); out["takeover_wrong_owner"] = "refused"
    rc, o, _ = bash(R.LOCK_TAKEOVER, ["devB", rid2, "appium", 30, rid1], home); assert o.startswith("ACQUIRED_AFTER_STALE " + rid1), (rc, o); out["takeover_matching"] = "ok"
    rc, o, _ = bash(R.LOCK_TAKEOVER, ["devB", rid3, "appium", 30, rid2], home); assert rc == 13, "a live lock must never be taken over"; out["takeover_live_lock"] = "refused"
    # ambiguous: garbage metadata older than the 5 s grace => AMBIGUOUS (fail closed); fresh garbage => BUSY
    d = os.path.join(home, ".me-locks/devC"); os.makedirs(d); open(os.path.join(d, "meta"), "w").write("garbage\n")
    rc, o, _ = bash(R.LOCK_ACQUIRE, ["devC", rid2, "appium", 30], home); assert rc == 10, (rc, o)
    os.utime(d, (time.time() - 120, time.time() - 120))
    rc, o, _ = bash(R.LOCK_ACQUIRE, ["devC", rid2, "appium", 30], home); assert rc == 15 and o.startswith("AMBIGUOUS"), (rc, o); out["ambiguous"] = "fail closed"
    assert open(os.path.join(d, "meta")).read().strip() == "garbage"
    shutil.rmtree(home)
    return out


def alive(pid):
    try:
        with open(f"/proc/{pid}/status") as fh:
            return "State:\tZ" not in fh.read()
    except OSError:
        return False


def t_reap_and_daemon_local():
    home = tempfile.mkdtemp(); out = {}
    rid, other = "me-20260101T000010-bbbbbbb1", "me-20260101T000011-bbbbbbb2"
    procs = {}
    procs["owned1"] = subprocess.Popen(["sleep", "600.11"], env={"PATH": os.environ["PATH"], "ME_RUN_ID": rid})
    procs["owned2"] = subprocess.Popen(["bash", "-c", "sleep 600.12 & wait"], env={"PATH": os.environ["PATH"], "ME_RUN_ID": rid})
    procs["otherrun"] = subprocess.Popen(["sleep", "600.13"], env={"PATH": os.environ["PATH"], "ME_RUN_ID": other})
    procs["decoy"] = subprocess.Popen(["sleep", "600.14"])                             # same name, no marker
    time.sleep(0.5)
    try:
        rc, o, _ = bash(me_runner.REAP, [rid, 2], home)
        assert rc == 0 and "survivors=0" in o and "found=3" in o, (rc, o)                 # owned1 + bash + its sleep
        time.sleep(0.3)
        assert not alive(procs["owned1"].pid) and not alive(procs["owned2"].pid), "run-owned processes survived the reap"
        assert alive(procs["otherrun"].pid), "another run's process was killed"
        assert alive(procs["decoy"].pid), "an unrelated same-named process was killed"
        out["reap"] = o
        rc, o, _ = bash(me_runner.REAP, ["not-a-run-id", 2], home); assert rc == 97
        # daemon wrapper: max-lifetime layer and lease layer
        t = time.monotonic()
        w = subprocess.Popen(["bash", "-c", me_runner.DAEMON_WRAPPER, "_", rid, "-", "3", "exec sleep 600.21"], env={"PATH": os.environ["PATH"], "HOME": home, "ME_RUN_ID": rid}, start_new_session=True)
        time.sleep(1); assert alive(w.pid)
        w.wait(timeout=20); out["max_lifetime_layer_s"] = round(time.monotonic() - t, 1)
        assert out["max_lifetime_layer_s"] <= 12, out
        bash(me_runner.LOCK_ACQUIRE, ["devD", rid, "appium", 4], home)                    # lease of 4 s, never renewed
        t = time.monotonic()
        w = subprocess.Popen(["bash", "-c", me_runner.DAEMON_WRAPPER, "_", rid, "devD", "600", "exec sleep 600.22"], env={"PATH": os.environ["PATH"], "HOME": home, "ME_RUN_ID": rid}, start_new_session=True)
        w.wait(timeout=30); out["lease_layer_s"] = round(time.monotonic() - t, 1)
        assert 3 <= out["lease_layer_s"] <= 14, out
        assert subprocess.run(["pgrep", "-f", "^sleep 600[.]22$"], capture_output=True).returncode == 1, "lease-bound daemon child survived"
    finally:
        for p in procs.values():
            p.kill(); p.wait()
        shutil.rmtree(home)
    return out


# ---- DFS on the simulated application -----------------------------------------------------------------------------------
def bfs_activity_order(graph):
    g = me_sim.GRAPHS[graph]; start = g.get("start", "HOME"); seen, order, q = {start}, [start], [start]
    while q:
        s = q.pop(0)
        for text, tgt in g["edges"][s].items():
            if isinstance(tgt, tuple):
                tgt = tgt[1] if tgt[0] == "flaky" else None
            if tgt and tgt not in seen and text not in ("Delete account", "Send report"):
                seen.add(tgt); order.append(tgt); q.append(tgt)
    return [g["activities"].get(s, f".{s}") for s in order]


def t_dfs_demo():
    rc, body, err, rd = sim_run("dfs-demo")
    assert rc == 0 and body["status"] == "completed", (rc, body)
    m, tr, acts = load_run(body)
    states = [json.load(open(os.path.join(body["run_dir"], "states", f"{sid}.json"))) for sid in tr["visit_order"]]
    got = [s["activity"] for s in states]
    expected_dfs = [".Home", ".Alpha", ".AlphaOne", ".AlphaLeaf", ".AlphaTwo", ".Beta", ".BetaOne", ".Gamma", ".G2"]
    assert got == expected_dfs, got
    bfs = bfs_activity_order("demo")
    assert got != bfs, "discovery order equals BFS order: not depth-first"
    assert got.index(".AlphaLeaf") < got.index(".Beta"), "the deep leaf must be reached before the sibling branch"
    depths = [e["depth"] for e in tr["trace"] if e["event"] == "descend"]
    assert depths[:4] == [0, 1, 2, 3], f"must descend 0,1,2,3 before any backtrack, got {depths}"
    first_back = next(i for i, e in enumerate(tr["trace"]) if e["event"] == "backtrack")
    assert [e["depth"] for e in tr["trace"][:first_back] if e["event"] == "descend"] == [0, 1, 2, 3]
    assert tr["max_depth_seen"] == 3 and tr["backtracks"] == 8
    assert sum(1 for e in tr["trace"] if e["event"] == "backtrack") == tr["backtracks"]
    oc = {}
    for a in acts: oc[a["outcome"]] = oc.get(a["outcome"], 0) + 1
    assert oc == {"new_state": 8, "known_state": 2, "skipped_destructive": 1, "skipped_risky": 1, "skipped_input": 1, "left_app": 1, "failed": 1}, oc
    ids = [a["id"] for a in acts]; assert ids == [f"A{i:04d}" for i in range(1, len(acts) + 1)], "action ids must be sequential and unique"
    for a in acts:
        if a["outcome"] in ("known_state", "left_app", "failed"):
            assert a["restore"] and a["restore"]["ok"] is True, a
    left = [a for a in acts if a["outcome"] == "left_app"][0]; assert left["restore"]["method"] == "back+activate"
    skipped = {a["element"]["text"] or "<input>": a["outcome"] for a in acts if a["outcome"].startswith("skipped")}
    assert skipped == {"Delete account": "skipped_destructive", "Send report": "skipped_risky", "<input>": "skipped_input"}, skipped
    assert {e["outcome"] for e in tr["edges"]} == {"new_state", "known_state"} and len(tr["edges"]) == 10
    return dict(discovery_order=got, bfs_order=bfs, descend_depths=depths, backtracks=tr["backtracks"], outcomes=oc, run_dir=os.path.relpath(body["run_dir"], ROOT))


def t_dfs_engine_log():
    eng = me_sim.SimulatedEngine(); rd = me_run.RunDir(os.path.join(RUNS, "dfs-lib"), me_runner.new_run_id()); eng.open("com.sim.app", ".Home")
    me_explorer.Explorer(eng, rd, "com.sim.app", settle_s=0).explore()
    taps = [x[1] for x in eng.log if x[0] == "tap"]
    for never in ("Delete account", "Send report", "input"):
        assert never not in taps, f"{never!r} was tapped"
    assert taps.count("Flaky") == 1, "a failed action must not be retried blindly"
    assert ("activate", "com.sim.app") in eng.log
    assert all(x[0] in ("open", "observe", "tap", "back", "activate", "close") for x in eng.log), "engine calls outside the allowed set"
    eng2 = me_sim.SimulatedEngine(); rd2 = me_run.RunDir(os.path.join(RUNS, "dfs-lib"), me_runner.new_run_id()); eng2.open("com.sim.app", ".Home")
    me_explorer.Explorer(eng2, rd2, "com.sim.app", allow_risky=True, settle_s=0).explore()
    assert "Send report" in [x[1] for x in eng2.log if x[0] == "tap"] and "Delete account" not in [x[1] for x in eng2.log if x[0] == "tap"], "risky allowed, destructive never"
    return dict(taps=len(taps), flaky_taps=1, risky_allowed_taps_send_report=True)


def t_dfs_budgets():
    out = {}
    rc, body, err, rd = sim_run("budget-actions", ["--max-actions", "3"])
    m, tr, acts = load_run(body); assert rc == 3 and body["status"] == "partial" and tr["termination"]["reason"] == "budget_actions", (rc, tr["termination"])
    assert sum(1 for a in acts if a["seq"]) == 3 and any(a["outcome"] == "skipped_budget" for a in acts); out["max_actions"] = rc
    rc, body, err, rd = sim_run("budget-states", ["--max-states", "3"])
    m, tr, acts = load_run(body); assert rc == 3 and tr["termination"]["reason"] == "budget_states" and len(tr["visit_order"]) == 3; out["max_states"] = rc
    rc, body, err, rd = sim_run("budget-depth", ["--max-depth", "1"])
    m, tr, acts = load_run(body); assert rc == 0 and tr["max_depth_seen"] == 1 and any(s["reason"] == "max_depth" for s in tr["skipped"]), tr["max_depth_seen"]; out["max_depth"] = rc
    rc, body, err, rd = sim_run("linear", ["--scenario", "linear", "--max-depth", "6"])
    m, tr, acts = load_run(body); assert rc == 0 and tr["max_depth_seen"] == 3 and tr["visit_order"] == ["S0001", "S0002", "S0003", "S0004"]; out["linear_reaches_bottom"] = tr["max_depth_seen"]
    rc, body, err, rd = sim_run("linear2", ["--scenario", "linear", "--max-depth", "2"])
    m, tr, acts = load_run(body); assert tr["max_depth_seen"] == 2; out["linear_depth_limit"] = 2
    rc, body, err, rd = sim_run("budget-time", ["--max-seconds", "0.001", "--sim-tap-delay", "0.05"])
    m, tr, acts = load_run(body); assert rc == 3 and tr["termination"]["reason"] == "budget_time", tr["termination"]; out["max_seconds"] = rc
    return out


def t_recovery():
    out = {}
    rc, body, err, rd = sim_run("recovery-replay", ["--sim-back-mode", "home"])
    m, tr, acts = load_run(body)
    assert rc == 0 and tr["termination"]["reason"] == "completed", (rc, tr["termination"])
    methods = {e["restore"]["method"] for e in tr["trace"] if e.get("restore")} | {a["restore"]["method"] for a in acts if a.get("restore")}
    assert "replay" in methods, methods
    assert len(tr["visit_order"]) == 9
    out["replay_used"] = sorted(methods)
    rc, body, err, rd = sim_run("recovery-fails", ["--sim-back-mode", "ignore"])
    m, tr, acts = load_run(body)
    assert rc == 3 and body["status"] == "partial" and tr["termination"]["reason"] == "recovery_failed", (rc, tr["termination"])
    assert os.path.exists(os.path.join(body["run_dir"], "traversal.json")) and len(tr["visit_order"]) >= 1
    assert any(a["outcome"] == "skipped_unrestorable" for a in acts), "remaining actions must be recorded as unrestorable"
    assert m["status"] == "partial" and m["termination_reason"] == "recovery_failed"
    out["recovery_failed"] = dict(exit=rc, states_saved=len(tr["visit_order"]))
    return out


def t_failure_and_interrupt():
    out = {}
    rc, body, err, rd = sim_run("open-fails", ["--sim-open-fails"])
    assert rc == 70 and body["status"] == "failed" and body["error"]["code"] == "engine_failure", (rc, body)
    m = json.load(open(os.path.join(body["run_dir"], "manifest.json")))
    assert m["status"] == "failed" and m["errors"][0]["code"] == "engine_failure" and m["finished_at"]
    assert os.path.exists(os.path.join(body["run_dir"], "errors", "error-001.json"))
    out["engine_failure"] = rc
    rd = os.path.join(RUNS, "interrupt")
    p = subprocess.Popen([sys.executable, "-B", ME, "--runs-dir", rd, "explore", "--engine", "simulated", "--settle-seconds", "0", "--sim-tap-delay", "0.4"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=CLEAN_ENV, cwd=ROOT)
    time.sleep(1.8); p.send_signal(signal.SIGTERM)
    so, se = p.communicate(timeout=30)
    body = json.loads(so.strip().splitlines()[-1])
    assert p.returncode == 130 and body["status"] == "interrupted", (p.returncode, body)
    m, tr, acts = load_run(body)
    assert tr["termination"]["reason"] == "interrupted" and len(tr["visit_order"]) >= 1 and m["status"] == "interrupted" and m["finished_at"], tr
    assert len(acts) >= 1
    out["interrupt"] = dict(exit=p.returncode, partial_states=len(tr["visit_order"]), partial_actions=len(acts))
    return out


def t_run_output():
    r1 = sim_run("out1"); r2 = sim_run("out1")
    (rc1, b1, _, rd1), (rc2, b2, _, rd2) = r1, r2
    assert rc1 == 0 and rc2 == 0 and b1["run_id"] != b2["run_id"] and b1["run_dir"] != b2["run_dir"], "run directories must be distinct"
    d = b1["run_dir"]
    assert os.path.realpath(d).startswith(os.path.realpath(RUNS) + os.sep) and not os.path.realpath(d).startswith(os.path.realpath(SKILL)), "run output must be outside the skill"
    for sub in ("device", "states", "screenshots", "hierarchy", "actions", "logs", "errors"):
        assert os.path.isdir(os.path.join(d, sub)), sub
    m = json.load(open(os.path.join(d, "manifest.json")))
    for k in ("schema", "run_id", "skill_version", "started_at", "finished_at", "status", "termination_reason", "engine", "authorized", "target", "budget", "policy", "config", "counts", "errors"):
        assert k in m, f"manifest missing {k}"
    assert m["schema"] == "me.run/1" and m["run_id"] == b1["run_id"] and m["status"] == "completed" and m["engine"] == "simulated" and re.match(r"^me-\d{8}T\d{6}-[0-9a-f]{8}$", m["run_id"]), m
    assert "runs_dir" in m["config"] and not any(re.search("pass|token|secret", k) for k in m["config"]), "manifest config must be redacted"
    n = len(json.load(open(os.path.join(d, "traversal.json")))["visit_order"])
    pngs = sorted(os.listdir(os.path.join(d, "screenshots"))); xmls = sorted(os.listdir(os.path.join(d, "hierarchy"))); sts = sorted(os.listdir(os.path.join(d, "states")))
    assert len(pngs) == len(xmls) == len(sts) == n == 9, (len(pngs), len(xmls), len(sts), n)
    for f in pngs:
        data = open(os.path.join(d, "screenshots", f), "rb").read(); assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[-8:-4] == b"IEND", f"{f}: not a complete PNG"
    for f in xmls: parse_hierarchy(open(os.path.join(d, "hierarchy", f)).read(), "com.sim.app")
    st = json.load(open(os.path.join(d, "states", sts[0])))
    for k in ("id", "fingerprint", "package", "activity", "depth", "parent", "via_action", "elements", "screenshot", "hierarchy"):
        assert k in st, k
    assert os.path.exists(os.path.join(d, "logs", "run.log"))
    try: me_run.RunDir(os.path.dirname(d), os.path.basename(d)); raise AssertionError("an existing run directory was reused")
    except FileExistsError: pass
    assert not [p for p in glob.glob(os.path.join(SKILL, "**", "*"), recursive=True) if "runs" in p.split(os.sep)[-3:]], "run data inside the skill"
    return dict(runs=[b1["run_id"], b2["run_id"]], states=n, files=dict(png=len(pngs), xml=len(xmls), state_json=len(sts)))


def t_parser_and_fingerprint():
    xml = ('<hierarchy><android.widget.FrameLayout package="com.android.systemui" bounds="[0,0][10,10]" clickable="false"/>'
           '<android.widget.FrameLayout package="a.b" bounds="[0,0][1080,2000]" clickable="false"/>'
           '<android.widget.Button package="a.b" class="android.widget.Button" text="Two" resource-id="a.b:id/two" clickable="true" enabled="true" bounds="[10,500][500,600]"/>'
           '<android.widget.Button package="a.b" class="android.widget.Button" text="One" clickable="true" enabled="true" bounds="[10,100][500,200]"/>'
           '<android.widget.TextView package="a.b" class="android.widget.TextView" text="clock 12:01" clickable="false" bounds="[0,0][50,50]"/>'
           '<android.widget.Button package="a.b" class="android.widget.Button" text="Hidden" clickable="true" displayed="false" bounds="[1,1][9,9]"/>'
           '<android.widget.Button package="x.y" class="android.widget.Button" text="Other" clickable="true" bounds="[1,1][9,9]"/></hierarchy>')
    fg, els = parse_hierarchy(xml, "a.b")
    assert fg == "a.b" and [e["text"] for e in els] == ["One", "Two"], els                    # reading order; no system/other-package/hidden/non-interactive
    fp1 = fingerprint(fg, ".A", els)
    fg2, els2 = parse_hierarchy(xml.replace("clock 12:01", "clock 12:02"), "a.b")
    assert fingerprint(fg2, ".A", els2) == fp1, "non-interactive text (clock) must not change the state"
    assert fingerprint(fg, ".B", els) != fp1 and fingerprint(fg, ".A", els[:1]) != fp1
    fgx, _ = parse_hierarchy(xml.replace('package="a.b"', 'package="z.z"'), "a.b")
    assert fgx != "a.b", "target absent => foreground is another package"
    try: parse_hierarchy("<not xml", "a.b"); raise AssertionError("invalid XML accepted")
    except me_engine.EngineError: pass
    return dict(ok=True)


def t_preservation():
    def manifest():
        files = []
        for base in ("phase0-tools", "runs/phase0-2026-10-13"):
            for dp, _, fs in os.walk(os.path.join(ROOT, base)):
                for f in fs:
                    if not f.endswith(".pyc"):
                        files.append(os.path.join(dp, f))
        return {os.path.relpath(f, ROOT): sha(f) for f in files}
    now = manifest()
    before = {}
    for l in open(os.path.join(ROOT, "runs/phase1-2026-10-15/preservation/phase0-before.txt")).read().strip().split("\n"):
        h, p = l.split("  ", 1); before[p] = h
    assert now == before, (sorted(set(now) ^ set(before))[:5], [k for k in now if k in before and now[k] != before[k]][:5])
    assert not os.path.exists(os.path.join(SKILL, "scripts", "__pycache__"))
    return dict(phase0_files_compared=len(now), identical=True)


def t_label_policy():
    """Regression for the live-run findings: text-less containers take their descendants' text; 'clear' is destructive."""
    def box(label, child=None, cls="android.widget.Button", top=100):
        inner = f'<android.widget.TextView package="a.b" class="android.widget.TextView" text="{child}" clickable="false" bounds="[0,{top}][400,{top + 50}]"/>' if child else ""
        txt = "" if child else label
        return (f'<{cls} package="a.b" class="{cls}" text="{txt}" clickable="true" enabled="true" bounds="[0,{top}][500,{top + 90}]">{inner}</{cls}>')
    base = '<hierarchy><android.widget.FrameLayout package="a.b" class="android.widget.FrameLayout" clickable="false" bounds="[0,0][1080,2000]"/>'
    menu = base + box("", "Settings", "android.widget.LinearLayout", 100) + box("", "Contact", "android.widget.LinearLayout", 300) + "</hierarchy>"
    fg, els = parse_hierarchy(menu, "a.b")
    assert [e["label"] for e in els] == ["Settings", "Contact"], [e["label"] for e in els]
    assert len({e["key"] for e in els}) == 2, "two text-less containers must not collapse into one candidate"
    other = base + box("", "Settings", "android.widget.LinearLayout", 100) + box("", "Delete account", "android.widget.LinearLayout", 300) + "</hierarchy>"
    assert fingerprint(fg, ".A", els) != fingerprint(*(lambda r: (r[0], ".A", r[1]))(parse_hierarchy(other, "a.b"))), "menus with different items must be different states"
    xml = base + box("CLEAR FLAGS", None, top=100) + box("Dark Mode", None, top=300) + box("", "Clear all data", "android.widget.LinearLayout", 500) \
        + box("", "Delete account", "android.widget.LinearLayout", 700) + box("Submit", None, top=900) + box("Open item", None, top=1100) + "</hierarchy>"
    fg, els = parse_hierarchy(xml, "a.b")
    rd = me_run.RunDir(os.path.join(RUNS, "label-policy"), me_runner.new_run_id())
    ex = me_explorer.Explorer(None, rd, "a.b", settle_s=0)
    cands = ex._candidates({"id": "S0001", "depth": 0, "elements": els})
    assert [c["label"] for c in cands] == ["Dark Mode", "Open item"], [c["label"] for c in cands]
    acts = {json.loads(l)["element"]["label"]: json.loads(l)["outcome"] for l in open(rd.p("actions/actions.jsonl"))}
    assert acts == {"CLEAR FLAGS": "skipped_destructive", "Clear all data": "skipped_destructive", "Delete account": "skipped_destructive", "Submit": "skipped_risky"}, acts
    for text in ("Clear cache", "clear", "CLEAR FLAGS", "Reset", "Log out", "Sign out", "Erase all", "Uninstall app"):
        assert me_explorer.DESTRUCTIVE.search(text), f"{text!r} must be treated as destructive"
    for text in ("Dark Mode", "Open item", "Settings", "Contact", "Clearance info"):
        assert not me_explorer.DESTRUCTIVE.search(text), f"{text!r} must not be skipped"
    return dict(menu_labels=["Settings", "Contact"], tapped_candidates=["Dark Mode", "Open item"], skipped=acts)


def t_unlimited_defaults():
    """Default CLI and library traversal must pass the former depth/action/state/time caps."""
    args = cli.build_parser().parse_args(["explore", "--engine", "simulated", "--package", "com.sim.app"])
    cli._validate_explore(args)
    assert all(getattr(args, k) is None for k in me_explorer.DEFAULT_BUDGET), "default CLI caps remain"
    rc, body, _, _ = sim_run("unlimited-cli")
    manifest, traversal, _ = load_run(body)
    assert rc == 0 and all(v is None for v in manifest["budget"].values()), manifest
    assert all(v is None for v in traversal["budget"].values()), traversal["budget"]
    for value in ("nan", "inf", "-inf"):
        rc, body, _ = run_me(["explore", "--engine", "simulated", "--max-seconds=" + value])
        assert rc == 64, (value, rc, body)

    name = "test-unlimited-chain"
    length = 75
    me_sim.GRAPHS[name] = {
        "start": "N0", "activities": {},
        "edges": {f"N{i}": ({"Next": f"N{i+1}"} if i < length else {}) for i in range(length + 1)},
    }
    try:
        eng = me_sim.SimulatedEngine(name)
        eng.open("com.sim.app", ".N0")
        run = me_run.RunDir(os.path.join(RUNS, "unlimited-chain"), me_runner.new_run_id())
        ticks = [0]
        observe = eng.observe
        def timed_observe():
            ticks[0] += 100
            return observe()
        eng.observe = timed_observe
        summary = me_explorer.Explorer(eng, run, "com.sim.app", settle_s=0, clock=lambda: ticks[0]).explore()
        assert summary["termination"]["reason"] == "completed", summary
        assert summary["states"] == 76 and summary["actions_attempted"] == 75 and summary["max_depth_seen"] == 75, summary
        assert summary["backtracks"] == 75 and ticks[0] > 300, (summary, ticks)
        return dict(cli_budget=manifest["budget"], chain=summary, simulated_elapsed_over_old_limit=True)
    finally:
        del me_sim.GRAPHS[name]


def t_safety_tap_spy():
    """Exercise the real DFS loop: destructive labels/descriptions must never reach the engine tap method."""
    base = '<hierarchy><node package="a.b" class="android.widget.Button" clickable="true" enabled="true" bounds="[0,100][400,180]" '
    xml = (base + 'text="Open item" content-desc="Delete account"/>'
           + '<node package="a.b" class="android.widget.Button" clickable="true" enabled="true" bounds="[0,200][400,280]" text="CLEAR FLAGS"/>'
           + '<node package="a.b" class="android.widget.Button" clickable="true" enabled="true" bounds="[0,300][400,380]" text="Clearance info"/></hierarchy>')
    class Spy:
        def __init__(self): self.taps = []
        def observe(self):
            pkg, els = parse_hierarchy(xml, "a.b")
            return dict(package=pkg, activity=".A", elements=els, hierarchy_xml=xml)
        def screenshot(self): return me_sim._png()
        def tap(self, el): self.taps.append(el["text"])
    for allow in (False, True):
        spy = Spy()
        run = me_run.RunDir(os.path.join(RUNS, "safety-spy"), me_runner.new_run_id())
        result = me_explorer.Explorer(spy, run, "a.b", allow_risky=allow, settle_s=0).explore()
        assert spy.taps == ["Clearance info"], spy.taps
        acts = [json.loads(l) for l in open(run.p("actions/actions.jsonl"))]
        assert sum(a["outcome"] == "skipped_destructive" for a in acts) == 2, acts
        assert result["termination"]["reason"] == "completed", result
    return dict(allow_risky_variants=2, actual_taps=["Clearance info"], destructive_taps=0)



# ===================================================================================================================
# 2026-10-19 additions: Appium port / daemon-lifetime plumbing, safety on archived real hierarchies, live-suite safety helpers
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_safety as LS                                                                    # noqa: E402

ARCHIVE = os.path.join(ROOT, "runs/phase1-2026-10-15/live-run-injuredandroid/runs/me-20261015T063513-24f8a40e/hierarchy")
ARCH_PKG = "b3nac.injuredandroid"                      # identifies the ARCHIVED evidence only; the skill itself has no such value


def arch(sid):
    return open(os.path.join(ARCHIVE, sid + ".xml")).read()


class SpyScope:
    """RunScope stand-in that records what the adapter asks the runner to do (no network)."""
    def __init__(self, lock=("SER-A", "appium", 30)):
        self.lock, self.events, self.daemons, self.execs, self.tunnels = lock, [], [], [], []
    def log(self, kind, **kw): self.events.append((kind, kw))
    def start_daemon(self, name, command, wait_s=20, max_s=1800, lease_bound=True):
        self.daemons.append(dict(name=name, max_s=max_s, lease_bound=lease_bound)); return 4242
    def exec(self, command, timeout_s, input_check=True):
        self.execs.append(command); return {"status": "ok", "stdout": "{}", "stderr": "", "exit_code": 0}
    def local_tunnel(self, local_port, remote_port): self.tunnels.append((local_port, remote_port))
    def own_forward(self, *a, **k): pass
    def add_cleanup(self, *a, **k): pass


def t_appium_port_plumbing():
    base = dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/opt/sdk")
    d = tempfile.mkdtemp()
    dflt = me_config.load(env=base, cwd=d)
    assert (dflt["appium_remote_port"], dflt["appium_local_port"], dflt["appium_system_port"], dflt["appium_daemon_max_seconds"]) == (4733, 14733, 8211, 86400)
    env = dict(base, ME_APPIUM_REMOTE_PORT="5733", ME_APPIUM_LOCAL_PORT="15733", ME_APPIUM_SYSTEM_PORT="9211", ME_APPIUM_DAEMON_MAX_SECONDS="7200")
    cfg = me_config.load(env=env, cwd=d)
    eng = cli.make_appium_engine(SpyScope(), "SER-A", cfg)
    assert (eng.rp, eng.lp, eng.system_port, eng.daemon_max_s) == (5733, 15733, 9211, 7200), (eng.rp, eng.lp, eng.system_port, eng.daemon_max_s)
    assert eng.base.endswith(":15733"), eng.base
    eng2 = cli.make_appium_engine(SpyScope(), "SER-A", dflt)
    assert (eng2.rp, eng2.lp, eng2.system_port, eng2.daemon_max_s) == (4733, 14733, 8211, 86400)
    def bad(extra):
        try: me_config.load(env=dict(base, **extra), cwd=d); return None
        except me_config.ConfigError as e: return e.problems
    assert bad(dict(ME_APPIUM_DAEMON_MAX_SECONDS="30")) and bad(dict(ME_APPIUM_DAEMON_MAX_SECONDS="86401")) and bad(dict(ME_APPIUM_DAEMON_MAX_SECONDS="abc"))
    assert bad(dict(ME_APPIUM_REMOTE_PORT="5733", ME_APPIUM_LOCAL_PORT="5733"))
    # the REAL call site: run cmd_explore's appium path with the host side faked and observe what reaches the engine factory
    seen = {}
    class FakeScope:
        run_id = me_runner.new_run_id(); lock = None; device = None; events = []; stale_cleanup = None
        from contextlib import contextmanager
        @contextmanager
        def session(self, serial, engine):
            self.lock = (serial, engine, 30); self.device = {"serial": serial, "engine": engine, "props": {}}
            try: yield self
            finally: self.lock = None
        def device_shell(self, *a, **k): raise AssertionError("not needed: --activity is given")
    fake = FakeScope()
    orig = (cli.scope_for, cli.list_devices, cli.remote, cli.make_appium_engine)
    try:
        cli.scope_for = lambda cfg_: fake
        cli.list_devices = lambda scope, cfg_: [{"serial": "SER-Z", "state": "device", "detail": ""}]
        cli.remote = lambda scope, cmd, timeout=30: {"status": "ok", "stdout": "package:com.example.app\n", "stderr": "", "exit_code": 0}
        def spy(scope, serial, cfg_):
            seen.update(serial=serial, ports=(cfg_["appium_remote_port"], cfg_["appium_local_port"], cfg_["appium_system_port"]), daemon=cfg_["appium_daemon_max_seconds"])
            e = me_sim.SimulatedEngine("linear"); return e
        cli.make_appium_engine = spy
        old = {k: v for k, v in os.environ.items() if k.startswith("ME_")}         # isolate from the caller's shell (a real ME_DEVICE_SERIAL leaked in)
        for k in old:
            del os.environ[k]
        os.environ.update(env)
        try:
            args = cli.build_parser().parse_args(["--runs-dir", os.path.join(RUNS, "port-plumbing"), "explore", "--package", "com.example.app", "--activity", ".A", "--authorized", "--settle-seconds", "0"])
            import io, contextlib
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli.cmd_explore(args)
        finally:
            for k in [k for k in os.environ if k.startswith("ME_")]:
                del os.environ[k]
            os.environ.update(old)
    finally:
        cli.scope_for, cli.list_devices, cli.remote, cli.make_appium_engine = orig
    assert rc == 0 and seen == dict(serial="SER-Z", ports=(5733, 15733, 9211), daemon=7200), (rc, seen)
    import ast as _ast
    src = _ast.parse(open(ME).read()); fn = next(n for n in _ast.walk(src) if isinstance(n, _ast.FunctionDef) and n.name == "cmd_explore")
    called = {n.func.id for n in _ast.walk(fn) if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name)}
    # Phase 4 follow-up: cmd_explore builds the engine through make_engine, which calls make_appium_engine for the appium engine
    assert "make_engine" in called and "AppiumUI" not in called, called
    mk = next(n for n in _ast.walk(src) if isinstance(n, _ast.FunctionDef) and n.name == "make_engine")
    assert "make_appium_engine" in {n.func.id for n in _ast.walk(mk) if isinstance(n, _ast.Call) and isinstance(n.func, _ast.Name)}
    return dict(config_defaults=[4733, 14733, 8211, 86400], observed_at_call_site=seen)


def t_daemon_lifetime_plumbing():
    import engine_appium, ui_appium
    old = os.environ.get("ME_ANDROID_SDK_ROOT"); os.environ["ME_ANDROID_SDK_ROOT"] = "/opt/sdk"
    try:
        promoted = SpyScope(); engine_appium.AppiumAdapter(promoted, "SER-A").start_server()
        assert promoted.daemons == [dict(name="appium", max_s=1800, lease_bound=True)], promoted.daemons        # the inherited default
        d = SpyScope(); u = ui_appium.AppiumUI(d, "SER-A")
        u.start_server()
        assert d.daemons == [dict(name="appium", max_s=86400, lease_bound=True)], d.daemons                  # explicit, still lease-bound
        assert "start_daemon" not in d.__dict__, "the temporary wrapper must be removed after the call"
        d2 = SpyScope(); ui_appium.AppiumUI(d2, "SER-A", daemon_max_s=7200).start_server()
        assert d2.daemons[0]["max_s"] == 7200
        d3 = SpyScope(); u3 = ui_appium.AppiumUI(d3, "SER-A")
        d3.exec = lambda c, t, input_check=True: (_ for _ in ()).throw(RuntimeError("boom"))                  # failure inside start_server
        try: u3.start_server()
        except RuntimeError: pass
        assert "start_daemon" not in d3.__dict__, "the wrapper must be removed even when start_server fails"
    finally:
        os.environ.pop("ME_ANDROID_SDK_ROOT") if old is None else os.environ.__setitem__("ME_ANDROID_SDK_ROOT", old)
    sc = me_runner.RunScope(host="unused-host")
    for bad in (9, 86401):
        try: sc.start_daemon("x", "sleep 1", max_s=bad); raise AssertionError(f"runner accepted max_s={bad}")
        except me_runner.RunnerError: pass
    assert sc.idx == 0, "range validation must happen before any remote command"
    return dict(promoted_default_max_s=1800, skill_default_max_s=86400, runner_accepts="10..86400", wrapper_removed_after_call_and_on_failure=True,
                still_in_effect="lock/heartbeat, lease-bound termination, ownership reaping, command timeouts (promoted files byte-identical, T3)")


# ---- safety on the ARCHIVED real hierarchies (no device; taps are spy entries only) ------------------------------------------
class ReplayEngine(me_engine.UIEngine):
    name = "replay"

    def __init__(self, mutate=None):
        self.xml = {"MAIN": arch("S0001"), "MENU": arch("S0002"), "SETTINGS": arch("S0003")}
        for key, fn in (mutate or {}).items():
            before = self.xml[key]; self.xml[key] = fn(before); assert self.xml[key] != before, "mutation did not change the archived XML"
        self.state, self.taps, self.visited, self.dark, self.cleared = "MAIN", [], ["MAIN"], False, False

    def _xml(self):
        x = self.xml[self.state]
        return x.replace("Dark Mode OFF", "Dark Mode ON") if (self.state == "SETTINGS" and self.dark) else x

    def open(self, package, activity): pass

    def observe(self):
        fg, els = parse_hierarchy(self._xml(), ARCH_PKG)
        return {"package": fg, "activity": self.state + ("-dark" if self.dark else ""), "elements": els, "hierarchy_xml": self._xml()}

    def tap(self, el):
        label = (el.get("label") or el.get("text") or el.get("desc") or "").strip()
        self.taps.append(label)
        if self.state == "MAIN" and "More options" in label: self.state = "MENU"
        elif self.state == "MENU" and label == "Settings": self.state = "SETTINGS"
        elif self.state == "SETTINGS" and "Dark Mode" in label: self.dark = not self.dark        # a spy flag only
        elif self.state == "SETTINGS" and "CLEAR FLAGS" in label: self.cleared = True            # a spy flag only: must stay False
        if self.state not in self.visited: self.visited.append(self.state)

    def back(self):
        if self.state != "MAIN": self.state, self.dark = "MAIN", False

    def activate(self, package): pass
    def screenshot(self): return me_sim._png()
    def close(self): pass


def replay_run(name, mutate=None, **kw):
    eng = ReplayEngine(mutate)
    rd = me_run.RunDir(os.path.join(RUNS, name), me_runner.new_run_id())
    ex = me_explorer.Explorer(eng, rd, ARCH_PKG, settle_s=0, **kw)
    summary = ex.explore()
    acts = [json.loads(l) for l in open(rd.p("actions/actions.jsonl"))]
    return eng, summary, acts


def t_archived_identity_and_filter():
    fg, menu = parse_hierarchy(arch("S0002"), ARCH_PKG)
    assert [e["label"] for e in menu] == ["Settings", "Contact"] and len({e["key"] for e in menu}) == 2, [e["label"] for e in menu]
    # identity validation WITHOUT navigating: a menu whose second item is 'Delete account' is a different state and is excluded
    variant = re.sub(r'text="Contact"', 'text="Delete account"', arch("S0002")); assert variant != arch("S0002")
    fg2, menu2 = parse_hierarchy(variant, ARCH_PKG)
    assert fingerprint(fg, "m", menu) != fingerprint(fg2, "m", menu2)
    rd = me_run.RunDir(os.path.join(RUNS, "archived-filter"), me_runner.new_run_id())
    ex = me_explorer.Explorer(None, rd, ARCH_PKG, settle_s=0, deny_pattern=LS.LIVE_TEST_DENY)
    fgm, main = parse_hierarchy(arch("S0001"), ARCH_PKG)
    cands = [c["label"] for c in ex._candidates({"id": "S0001", "depth": 0, "elements": main})]
    assert cands == ["XSSTEXT", "FLAG ONE - LOGIN", "FLAG TWO - EXPORTED ACTIVITY", "FLAG THREE - RESOURCES", "FLAG FOUR - LOGIN 2", "FLAG FIVE - EXPORTED BROADCAST RECEIVER",
                     "FLAG SIX - LOGIN 3", "FLAG SEVEN - SQLITE", "FLAG EIGHT - AWS", "FLAG NINE - FIREBASE", "FLAG TEN - UNICODE"], cands
    skipped = {json.loads(l)["element"]["label"]: json.loads(l)["outcome"] for l in open(rd.p("actions/actions.jsonl"))}
    assert skipped == {"fav": "skipped_destructive", "More options": "skipped_destructive"}, skipped
    fgs, sett = parse_hierarchy(arch("S0003"), ARCH_PKG)
    rd2 = me_run.RunDir(os.path.join(RUNS, "archived-filter"), me_runner.new_run_id())
    ex2 = me_explorer.Explorer(None, rd2, ARCH_PKG, settle_s=0, allow_risky=True, deny_pattern=LS.LIVE_TEST_DENY)
    assert ex2._candidates({"id": "S0003", "depth": 2, "elements": sett}) == [], "no control on the archived Settings screen may be a candidate under the live filter"
    sk2 = {json.loads(l)["element"]["label"]: json.loads(l)["outcome"] for l in open(rd2.p("actions/actions.jsonl"))}
    assert sk2 == {"Dark Mode OFF": "skipped_destructive", "CLEAR FLAGS": "skipped_destructive"}, sk2
    return dict(menu_labels=["Settings", "Contact"], contact_opened=False, main_screen_candidates=len(cands), main_screen_excluded=sorted(skipped), settings_screen_candidates=0)


def t_replay_safety_spy():
    out = {}
    eng, summ, acts = replay_run("replay-default")
    assert "CLEAR FLAGS" not in eng.taps and eng.cleared is False, eng.taps
    assert any(a["element"]["label"] == "CLEAR FLAGS" and a["outcome"] == "skipped_destructive" for a in acts)
    assert {"More options", "Settings", "Contact"} <= set(eng.taps)
    dark_tapped = any("Dark Mode" in t for t in eng.taps)
    assert not dark_tapped and eng.dark is False, f"the ORDINARY policy must not toggle Dark Mode (taps: {eng.taps})"
    assert "SETTINGS" in eng.visited, "navigation into Settings is still allowed (it changes nothing)"
    dm = [a for a in acts if "Dark Mode" in (a["element"]["label"] or "")]
    assert dm and dm[0]["outcome"] == "skipped_state_change" and dm[0]["seq"] is None and "never changes settings" in dm[0]["reason"], dm
    out["default_policy"] = dict(clear_flags_tapped=False, dark_mode_switch_tapped=dark_tapped, settings_screen_reached=True, dark_mode_skip_reason=dm[0]["outcome"], taps=len(eng.taps))
    eng2, summ2, acts2 = replay_run("replay-allow-risky", allow_risky=True)
    assert "CLEAR FLAGS" not in eng2.taps and eng2.cleared is False
    assert any(a["element"]["label"] == "CLEAR FLAGS" and a["outcome"] == "skipped_destructive" for a in acts2), "allow_risky must not enable destructive controls"
    out["allow_risky"] = dict(clear_flags_tapped=False)
    eng3, summ3, acts3 = replay_run("replay-live-filter", allow_risky=True, deny_pattern=LS.LIVE_TEST_DENY)
    bad = [t for t in eng3.taps if re.search(LS.LIVE_TEST_DENY, t, re.I)]
    assert not bad and eng3.visited == ["MAIN"] and eng3.dark is False and eng3.cleared is False, (bad, eng3.visited)
    dmr = [a for a in replay_run("replay-allow-risky-dark", allow_risky=True)[2] if "Dark Mode" in (a["element"]["label"] or "")]
    assert dmr and dmr[0]["outcome"] == "skipped_state_change", "allow_risky must not enable toggles"
    assert summ3["termination"]["reason"] == "completed"
    out["live_filter"] = dict(taps=sorted(set(eng3.taps)), states_reached=eng3.visited, settings_screen_reached=False)
    return out


def t_hidden_destructive_description():
    def inject(xml):                     # a harmless visible text hiding a destructive content description
        new, n = re.subn(r'(text="FLAG ONE - LOGIN"[^>]*?content-desc=")(")', r'text="Open item" \1Delete account\2', xml, count=1)
        if n != 1:
            new, n = re.subn(r'text="FLAG ONE - LOGIN"', 'text="Open item" content-desc="Delete account"', xml, count=1)
        return new if n == 1 else xml
    for risky in (False, True):
        eng, summ, acts = replay_run(f"hidden-desc-{int(risky)}", mutate={"MAIN": inject}, allow_risky=risky)
        assert "Open item" not in eng.taps and not any("Delete" in t for t in eng.taps), (risky, eng.taps)
        hit = [a for a in acts if a["element"]["desc"] == "Delete account"]
        assert hit and hit[0]["outcome"] == "skipped_destructive" and hit[0]["seq"] is None, hit
    return dict(never_tapped=True, with_allow_risky=True)


def t_live_suite_helpers():
    out = {}
    d = tempfile.mkdtemp(); runs = os.path.join(d, "runs"); os.makedirs(runs)
    assert LS.new_runs(runs, set()) == []
    rid = "me-20261019T010203-abcdef12"; rd = os.path.join(runs, rid); os.makedirs(os.path.join(rd, "states")); os.makedirs(os.path.join(rd, "screenshots")); os.makedirs(os.path.join(rd, "actions"))
    assert LS.new_runs(runs, set()) == [rid] and LS.new_runs(runs, {rid}) == []
    assert not LS.evidence_ready(rd, 2)
    open(os.path.join(rd, "states/S0001.json"), "w").write("{}"); open(os.path.join(rd, "screenshots/S0001.png"), "wb").write(b"x")
    act = os.path.join(rd, "actions/actions.jsonl")
    open(act, "w").write(json.dumps({"seq": None, "outcome": "skipped_destructive"}) + "\n" + json.dumps({"seq": None}) + "\n" + json.dumps({"seq": None}) + "\n")
    assert not LS.evidence_ready(rd, 2), "skipped lines must not count as exploration evidence"
    open(act, "a").write(json.dumps({"seq": 1, "outcome": "no_change"}) + "\n")
    assert not LS.evidence_ready(rd, 2)
    open(act, "a").write(json.dumps({"seq": 2, "outcome": "new_state"}) + "\n" + '{"seq": 3, "outc')
    assert LS.evidence_ready(rd, 2), "two attempted taps (ignoring a half-written last line) must be enough"
    out["evidence_ready"] = "waits for 2 attempted taps; ignores skipped lines and partial lines"
    calls = []
    fake = lambda host, script, args, timeout=30: calls.append((host, script.split("\n")[1][:25] if "\n" in script else script[:25], list(args))) or (0, "ok", "")
    LS.emergency_cleanup("hostA", rid, "SER-A", fake)
    assert [c[2] for c in calls] == [[rid, 3], ["SER-A", rid]], calls
    for badid, badser in (("not-a-run-id", "SER-A"), (rid, "x;y"), ("me-1; rm -rf /", "S")):
        try: LS.emergency_cleanup("hostA", badid, badser, fake); raise AssertionError("malformed ownership accepted")
        except ValueError: pass
    out["emergency_cleanup"] = "reap by run id, then lock release for that run id; malformed ids refused"
    clean = dict(devices_ready="SER-A,", target_installed="1", foreground="com.google.android.apps.nexuslauncher", locks="", forwards="0", ui2_server_procs="0", appium_procs="0",
                 mobilecli_procs="0", maestro_procs="0", owned="0", listeners="0", fixed_run_dirs="", canary="", qemu="123,")
    assert LS.evaluate_preflight(clean, "SER-A", "a.b")["ok"]
    assert LS.evaluate_preflight(dict(clean, foreground="a.b"), "SER-A", "a.b")["ok"]
    cases = {"device_absent": dict(devices_ready=""), "not_installed": dict(target_installed="0"), "lock_present": dict(locks="SER-A,"), "forward": dict(forwards="1"),
             "ui2": dict(ui2_server_procs="1"), "appium": dict(appium_procs="1"), "mcp": dict(mobilecli_procs="1"), "maestro": dict(maestro_procs="2"), "owned": dict(owned="3"),
             "listener": dict(listeners="1"), "fixed_dir": dict(fixed_run_dirs="/x/me-20200101T000000-deadbeef,"), "canary": dict(canary="/tmp/me_canary_1,"),
             "foreign_foreground": dict(foreground="com.some.other.app")}
    for name, patch in cases.items():
        r = LS.evaluate_preflight(dict(clean, **patch), "SER-A", "a.b")
        assert not r["ok"] and r["blockers"], f"{name}: expected a blocker"
    out["preflight"] = f"clean passes; {len(cases)} ambiguity/collision cases each block"
    # static review of the online suite's safety properties
    on_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_skill_online.py")).read()
    explore_calls = [m.group(0) for m in re.finditer(r'(me|me_watched)\(\[[^\]]*"explore"[^\n]*', on_src)]
    assert explore_calls and all("FILTER" in c for c in explore_calls), [c for c in explore_calls if "FILTER" not in c]
    assert "LS.emergency_cleanup" in on_src and on_src.count("finally:") >= 2 and "time.sleep(12)" not in on_src
    assert "LS.evidence_ready" in on_src and "need_clean()" in on_src
    out["online_suite_static_review"] = dict(explore_invocations=len(explore_calls), all_use_live_filter=True, timed_sleep_before_sigterm=False)
    # compare(): specific before/after comparison used by the online suite
    old = {k: os.environ.get(k) for k in ("ME_SSH_ALIAS", "ME_ANDROID_SDK_ROOT", "ME_TEST_OUT")}
    os.environ.update(ME_SSH_ALIAS="unused-host", ME_ANDROID_SDK_ROOT="/opt/sdk", ME_TEST_OUT=os.path.join(d, "online-out"))
    try:
        import importlib; on = importlib.import_module("test_skill_online")
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    b = {"prefs": "aaaaaaaaaaaa:app_prefs.xml,bbbbbbbbbbbb:WebViewChromiumPrefs.xml,", "packages_sha": "1", "set:secure.ui_night_mode": "null", "foreground": "x"}
    assert on.compare(b, dict(b, foreground="y")) == []
    assert on.compare(b, dict(b, prefs="aaaaaaaaaaaa:app_prefs.xml,cccccccccccc:WebViewChromiumPrefs.xml,")) == [], "WebView-internal prefs are reported, not compared"
    assert on.compare(b, dict(b, prefs="dddddddddddd:app_prefs.xml,bbbbbbbbbbbb:WebViewChromiumPrefs.xml,"))[0].startswith("pref app_prefs.xml")
    assert on.compare(b, dict(b, **{"set:secure.ui_night_mode": "2"})) and on.compare(b, dict(b, packages_sha="2"))
    out["compare"] = "ignores only foreground and WebView-internal prefs; detects app prefs, settings and package-list changes"
    # honest preference verdicts: two failed/empty probes never prove 'unchanged'; removal is the destructive indicator
    h = dict(prefs_status="ok_hashes", prefs="aaaaaaaaaaaa:app_prefs.xml,bbbbbbbbbbbb:WebViewX.xml,", prefs_detail="__OK__")
    V = on.prefs_verdict
    assert V(h, dict(h))["verdict"] == "verified_unchanged" and V(h, dict(h))["files_compared"] == 1
    r = V(h, dict(h, prefs="cccccccccccc:app_prefs.xml,bbbbbbbbbbbb:WebViewX.xml,")); assert r["verdict"] == "verified_changed" and r["modified"] == ["app_prefs.xml"] and not r["destructive_indicator"]
    assert V(h, dict(h, prefs="aaaaaaaaaaaa:app_prefs.xml,dddddddddddd:WebViewX.xml,"))["verdict"] == "verified_unchanged"
    r = V(h, dict(h, prefs="aaaaaaaaaaaa:app_prefs.xml,aaaaaaaaaaaa:new.xml,")); assert r["created"] == ["new.xml"] and not r["destructive_indicator"], r
    empty_ok = dict(prefs_status="ok_no_files", prefs="", prefs_detail="__OK__")
    assert V(empty_ok, dict(empty_ok))["verdict"] == "verified_unchanged"
    r = V(empty_ok, dict(h)); assert r["verdict"] == "verified_changed" and r["created"] == ["app_prefs.xml"] and not r["destructive_indicator"], r      # the real online-4 pattern
    r = V(h, empty_ok); assert r["removed"] == ["app_prefs.xml"] and r["destructive_indicator"] is True, r
    r = V(h, dict(prefs_status="no_prefs_dir", prefs="", prefs_detail="")); assert r["destructive_indicator"] is True, r
    for bad in ("access_denied", "su_unavailable", "transport_error", "unknown_output", "no_app_dir", None):
        f = dict(prefs_status=bad, prefs="", prefs_detail="x")
        assert V(f, dict(f))["verdict"] == "unverified", bad                          # two identical failed probes
        assert V(h, f)["verdict"] == "unverified" and V(f, h)["verdict"] == "unverified", bad
    assert on.compare(h, dict(prefs_status="access_denied", prefs="", prefs_detail="x")) == [], "a failed probe is not reported as 'preference removed'"
    out["prefs_verdict"] = "verified/changed/unverified; failed or empty probes are never 'unchanged'"
    return out



def t_reap_race_fork_after_scan():
    """T9a root cause, deterministic: a run-owned parent whose TERM handler forks one more marked child before exiting (the real
    daemon wrapper forks `sleep 2` repeatedly). The pre-change REAP scanned once, so it reported survivors=0 while that child lived on;
    the corrected REAP rescans and removes it. Both variants are run against marked test processes only."""
    home = tempfile.mkdtemp(); out = {}; made = []
    old_rest, old_reap = _without_reap(open(os.path.join(ROOT, "tests/phase1/baseline/me_runner.promoted-before-reap-fix.py")).read())
    old_script = old_reap.split("'''")[1]
    def start(rid, tag):
        script = f"trap 'sleep {tag} & exit 0' TERM; sleep 600.{tag[-2:]} & wait"
        pr = subprocess.Popen(["bash", "-c", script], env={"PATH": os.environ["PATH"], "ME_RUN_ID": rid}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        made.append(pr); time.sleep(0.4); return pr
    def marked(rid):
        r = subprocess.run(["bash", "-c", 'for e in /proc/[0-9]*/environ; do grep -qazx "ME_RUN_ID=$1" "$e" 2>/dev/null && { p=${e#/proc/}; echo ${p%%/*}; }; done', "_", rid], capture_output=True, text=True)
        return [int(x) for x in r.stdout.split() if int(x) != os.getpid()]
    try:
        rid_old = "me-20260101T000020-cccccccc"; start(rid_old, "601")
        rc, o, _ = bash(old_script, [rid_old, 2], home); time.sleep(0.3)
        left = marked(rid_old)
        assert rc == 0 and "survivors=0" in o and left, f"expected the PRE-CHANGE reap to reproduce the defect (reported {o!r}, orphans {left})"
        out["pre_change_reap"] = dict(reported=o, orphan_pids_alive=len(left))
        for pid in left:                                              # tidy up only the orphans this test created
            os.kill(pid, 9)
        rid_new = "me-20260101T000021-dddddddd"; start(rid_new, "602")
        rc, o, _ = bash(me_runner.REAP, [rid_new, 2], home); time.sleep(0.3)
        assert rc == 0 and "survivors=0" in o and marked(rid_new) == [], (rc, o, marked(rid_new))
        assert re.search(r"found=(\d+) survivors=0 passes=(\d+)", o) and int(re.search(r"passes=(\d+)", o).group(1)) >= 2, o
        out["corrected_reap"] = o
        # an unrelated same-named process and another run's process are untouched by the extra passes
        other = subprocess.Popen(["sleep", "603"], env={"PATH": os.environ["PATH"], "ME_RUN_ID": "me-20260101T000022-eeeeeeee"}); made.append(other)
        decoy = subprocess.Popen(["sleep", "604"]); made.append(decoy); time.sleep(0.2)
        rid3 = "me-20260101T000023-ffffffff"; start(rid3, "605")
        rc, o, _ = bash(me_runner.REAP, [rid3, 2], home); time.sleep(0.2)
        assert rc == 0 and alive(other.pid) and alive(decoy.pid), "reap touched a process it does not own"
        out["others_untouched"] = True
        rc, o, _ = bash(me_runner.REAP, ["not-a-run-id", 2], home); assert rc == 97
    finally:
        for pr in made:
            with contextlib.suppress(Exception):
                pr.kill(); pr.wait(timeout=5)
        for rid in ("me-20260101T000020-cccccccc", "me-20260101T000021-dddddddd", "me-20260101T000023-ffffffff"):
            for pid in marked(rid):
                with contextlib.suppress(OSError): os.kill(pid, 9)
        shutil.rmtree(home, ignore_errors=True)
    return out



def t_toggle_policy_metadata():
    fg, sett = parse_hierarchy(arch("S0003"), ARCH_PKG)
    by = {e["label"]: e for e in sett}
    assert by["Dark Mode OFF"]["toggle"] is True and by["CLEAR FLAGS"]["toggle"] is False, {k: v["toggle"] for k, v in by.items()}
    fgm, menu = parse_hierarchy(arch("S0002"), ARCH_PKG); assert not any(e["toggle"] for e in menu), "menu navigation entries are not toggles"
    fgn, main = parse_hierarchy(arch("S0001"), ARCH_PKG); assert not any(e["toggle"] for e in main)
    def node(cls, extra="", kids=""):
        return (f'<node class="{cls}" package="a.b" {extra} clickable="true" enabled="true" displayed="true" bounds="[0,0][100,100]" text="X">{kids}</node>')
    def els(xml):
        return parse_hierarchy(f'<hierarchy><node class="android.widget.FrameLayout" package="a.b" bounds="[0,0][200,200]" displayed="true">{xml}</node></hierarchy>', "a.b")[1]
    cases = {
        "switch class": node("android.widget.Switch"),
        "switchcompat": node("androidx.appcompat.widget.SwitchCompat"),
        "material switch": node("com.google.android.material.materialswitch.MaterialSwitch"),
        "togglebutton": node("android.widget.ToggleButton"),
        "checkbox": node("android.widget.CheckBox"),
        "radio": node("android.widget.RadioButton"),
        "custom class marked checkable": node("com.example.Fancy", 'checkable="true"'),
        "clickable row holding a switch": node("android.widget.LinearLayout", "", node("android.widget.Switch")),
    }
    for name, xml in cases.items():
        assert any(e["toggle"] for e in els(xml)), f"{name} must be a toggle"
    assert not any(e["toggle"] for e in els(node("android.widget.Button"))), "plain button is not a toggle"
    assert not any(e["toggle"] for e in els(node("android.widget.LinearLayout", "", node("android.widget.TextView")))), "plain row is not a toggle"
    # the explorer skips every toggle case, with allow_risky too, and still taps the plain button
    for risky in (False, True):
        rd = me_run.RunDir(os.path.join(RUNS, f"toggle-cases-{int(risky)}"), me_runner.new_run_id())
        ex = me_explorer.Explorer(None, rd, "a.b", settle_s=0, allow_risky=risky)
        for name, xml in cases.items():
            st = {"id": "S0001", "depth": 0, "elements": els(xml)}
            assert ex._candidates(st) == [], name
        assert len(ex._candidates({"id": "S0001", "depth": 0, "elements": els(node("android.widget.Button"))})) == 1
        outs = {json.loads(l)["outcome"] for l in open(rd.p("actions/actions.jsonl"))}
        assert outs == {"skipped_state_change"}, outs
    return dict(archived_dark_mode_toggle=True, archived_clear_flags_toggle=False, cases_skipped=sorted(cases), plain_button_still_candidate=True,
                limitation="spinners, seek bars, custom views that change state without Android toggle metadata are not distinguishable; keyword and metadata heuristics do not prove every eligible action safe")


class InterruptingEngine(me_sim.SimulatedEngine):
    """Raises me_runner.Cancelled at a chosen point to model SIGINT/SIGTERM."""
    def __init__(self, *a, at=None, **kw):
        super().__init__(*a, **kw); self.at, self.taps_seen, self.backs = at, 0, 0
    def tap(self, el):
        self.taps_seen += 1
        if self.at == ("tap", self.taps_seen):
            raise me_runner.Cancelled("signal 15")
        return super().tap(el)
    def back(self):
        self.backs += 1
        if self.at == ("back", self.backs):
            raise me_runner.Cancelled("signal 15")
        return super().back()


def t_interruption_consistency():
    out = {}
    def run(name, at):
        eng = InterruptingEngine("demo", at=at); eng.open("com.example.sim", ".Home")
        rd = me_run.RunDir(os.path.join(RUNS, name), me_runner.new_run_id())
        ex = me_explorer.Explorer(eng, rd, "com.example.sim", settle_s=0)
        try: ex.explore(); raise AssertionError("expected the interruption to propagate")
        except me_runner.Cancelled: pass
        acts = [json.loads(l) for l in open(rd.p("actions/actions.jsonl"))]
        tr = json.load(open(rd.p("traversal.json")))
        return ex, rd, acts, tr
    for label, at, want in (("tap-in-flight", ("tap", 3), "interrupted_unknown"), ("between-actions-backtrack", ("back", 1), None)):
        ex, rd, acts, tr = run("interrupt-" + label, at)
        sm = ex.summary(); attempts = [a for a in acts if a["seq"] is not None]; skips = [a for a in acts if a["seq"] is None]
        assert tr["termination"]["reason"] == "interrupted" and tr["counts"] == sm
        assert sm["actions_attempted"] == len(attempts), (sm, len(attempts))            # every started action has exactly one record
        assert sm["actions_skipped"] == len(skips) and sum(sm["outcomes"].values()) == len(acts), (sm, len(acts))
        assert [a["seq"] for a in attempts] == list(range(1, len(attempts) + 1)), "numbering gaps"
        last = attempts[-1]
        if want:
            assert last["outcome"] == want and "may or may not have been delivered" in last["reason"] and sm["actions_in_flight_at_interruption"] == 1, last
            assert last["to"] is None, "no destination may be invented for an unobserved outcome"
        else:                                                    # interrupted while backtracking between actions: nothing was in flight
            assert sm["actions_in_flight_at_interruption"] == 0 and not any("interrupted" in (a["outcome"] or "") for a in acts), (sm, last)
        out[label] = dict(attempts=len(attempts), skips=len(skips), last_outcome=last["outcome"], traversal_counts_equal_summary=True)
    # pre-tap stage (cannot be interrupted deterministically between two statements): exercise the writer directly
    eng = me_sim.SimulatedEngine("demo"); rd = me_run.RunDir(os.path.join(RUNS, "interrupt-pretap"), me_runner.new_run_id())
    ex = me_explorer.Explorer(eng, rd, "com.example.sim", settle_s=0)
    ex.n_actions = 1; ex._inflight = {"rec": dict(id="A0001", seq=1, depth=0, element={}, to=None, error=None, restore=None, stack_depth=1, reason=None, **{"from": "S0001"}), "stage": "pre_tap"}
    ex._flush_inflight("interrupted (Cancelled)")
    line = json.loads(open(rd.p("actions/actions.jsonl")).read().splitlines()[-1])
    assert line["outcome"] == "interrupted_before_tap" and "nothing was delivered" in line["reason"] and ex.summary()["actions_in_flight_at_interruption"] == 1
    out["pre_tap"] = "recorded as interrupted_before_tap"
    ex2 = me_explorer.Explorer(me_sim.SimulatedEngine("demo"), me_run.RunDir(os.path.join(RUNS, "interrupt-outcome-stage"), me_runner.new_run_id()), "com.example.sim", settle_s=0)
    ex2.n_actions = 1; ex2._inflight = {"rec": dict(id="A0001", seq=1, depth=0, element={}, to=None, error=None, restore=None, stack_depth=1, reason=None, **{"from": "S0001"}),
                                         "stage": ("outcome", "known_state", {"to": "S0002"})}
    ex2._flush_inflight("interrupted (Cancelled)")
    l2 = json.loads(open(ex2.run.p("actions/actions.jsonl")).read().splitlines()[-1])
    assert l2["outcome"] == "known_state" and l2["to"] == "S0002" and l2["restore"] is None and "restore did not finish" in l2["reason"], l2
    out["outcome_known_restore_cut_short"] = "keeps the observed outcome, marks the restore as unfinished"
    # CLI level: manifest counts, result counts and exit code 130 agree (simulated engine, real signal)
    rdir = os.path.join(RUNS, "interrupt-cli"); os.makedirs(rdir, exist_ok=True)
    pr = subprocess.Popen([sys.executable, "-B", ME, "--runs-dir", rdir, "explore", "--engine", "simulated", "--package", "com.example.sim", "--authorized",
                           "--settle-seconds", "0", "--sim-tap-delay", "0.3"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    deadline = time.time() + 30; run_dir = None
    while time.time() < deadline and pr.poll() is None:
        ds = [d for d in os.listdir(rdir) if d.startswith("me-")]
        if ds and LS.evidence_ready(os.path.join(rdir, ds[0]), 2): run_dir = os.path.join(rdir, ds[0]); break
        time.sleep(0.1)
    assert run_dir, "simulated run produced no evidence"
    pr.send_signal(signal.SIGTERM); so, se = pr.communicate(timeout=30)
    body = json.loads(so.strip().splitlines()[-1]); man = json.load(open(os.path.join(run_dir, "manifest.json"))); tr = json.load(open(os.path.join(run_dir, "traversal.json")))
    acts = [json.loads(l) for l in open(os.path.join(run_dir, "actions/actions.jsonl"))]
    assert pr.returncode == 130 and body["status"] == "interrupted" and man["status"] == "interrupted" and tr["termination"]["reason"] == "interrupted"
    assert body["counts"] == man["counts"] == tr["counts"] and man["counts"]["actions_attempted"] == len([a for a in acts if a["seq"] is not None]), (body["counts"], man["counts"], tr["counts"])
    assert man["counts"]["actions_skipped"] == len([a for a in acts if a["seq"] is None]) and man["counts"]["states"] == len(tr["visit_order"])
    out["cli"] = dict(exit=pr.returncode, counts=man["counts"])
    return out


TESTS = [("T1 skill structure and SKILL.md", t_structure), ("T2 syntax, imports, no hardcoded device/host values", t_syntax_imports),
         ("T3 promoted adapter byte-identical; runner differs from Phase 0 only in REAP", t_promoted_identity), ("T4 configuration validation and precedence", t_config),
         ("T5 CLI configuration/authorization errors", t_cli_errors), ("T6 unavailable runner behaviour", t_unavailable_runner),
         ("T7 device discovery/selection logic (no hardcoded device)", t_device_selection), ("T8 adapter identity enforcement (stub scope)", t_adapter_identity),
         ("T9 promoted lock scripts (local temp HOME)", t_lock_scripts_local), ("T10 promoted reap + daemon layers (local)", t_reap_and_daemon_local),
         ("T11 hierarchy parser and fingerprint", t_parser_and_fingerprint), ("T12 DFS demonstration on simulated app", t_dfs_demo),
         ("T13 DFS safety: never-tapped actions, no blind retry", t_dfs_engine_log), ("T14 budgets and depth limits", t_dfs_budgets),
         ("T15 recovery: replay and recovery_failed", t_recovery), ("T16 failure reporting and interruption", t_failure_and_interrupt),
         ("T17 run output outside the skill, schemas, distinct runs", t_run_output), ("T18 Phase 0 code and evidence preserved", t_preservation),
         ("T19 labels of text-less elements and the destructive-label policy (live-run regression)", t_label_policy),
         ("T20 no default exploration caps", t_unlimited_defaults),
         ("T21 destructive descriptions and labels never reach tap", t_safety_tap_spy),
         ("T22 Appium ports and daemon lifetime reach the adapter (observed at the real call site)", t_appium_port_plumbing),
         ("T23 Appium daemon lifetime: explicit, lease-bound, wrapper removed, runner range enforced", t_daemon_lifetime_plumbing),
         ("T24 archived real hierarchies: menu identity (no navigation) and live filter", t_archived_identity_and_filter),
         ("T25 replay spy on archived hierarchies: CLEAR FLAGS never tapped, allow_risky, live filter", t_replay_safety_spy),
         ("T26 destructive content description hidden by harmless text is never tapped", t_hidden_destructive_description),
         ("T27 live-suite safety helpers: evidence sync, ownership cleanup, preflight, static review, compare", t_live_suite_helpers),
         ("T29 toggle/settings policy from Android metadata (archived Settings + synthetic cases)", t_toggle_policy_metadata),
         ("T30 interruption leaves manifest, traversal, actions and CLI summary consistent", t_interruption_consistency),
         ("T28 REAP removes a child forked after its first scan (T9a root cause; pre-change defect reproduced)", t_reap_race_fork_after_scan)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
