#!/usr/bin/env python3
"""Phase 2 offline tests for the lifecycle commands. No host, device or network is used.

A stateful FakeHost dispatches on the step tag each command starts with (`: ME_STEP=<name>`), so the orchestration logic
(authorization, refusals, ordering, verification, recording) is exercised against a simulated device. The real shell scripts are
syntax-checked with `bash -n`; the host-side tar/inventory helper is run for real on a local tar. Live behaviour of the scripts is
validated separately on the emulator.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase2/test_lifecycle_offline.py
"""
import sys
sys.dont_write_bytecode = True
import ast, contextlib, hashlib, io, json, os, re, shutil, subprocess, tarfile, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_lifecycle as L, me_runner                                                    # noqa: E402

PKG, SER, SDK = "b3nac.injuredandroid", "emulator-5554", "/sdk"
RID = "me-20261021T010203-abcdef12"


# ---- fixtures captured from the real device (read-only inspection, 2026-10-21) --------------------------------------
REAL_INVENTORY = """S|directory|4096|700|10150|10150|.
S|directory|4096|2771|10150|20150|./cache
S|directory|4096|771|10150|10150|./shared_prefs
S|regular file|1282|660|10150|10150|./shared_prefs/b3nac.injuredandroid.encrypted.xml
S|directory|4096|771|10150|10150|./files
S|directory|4096|2771|10150|20150|./code_cache
S|directory|4096|771|10150|10150|./app_sslcache
S|directory|4096|771|10150|10150|./databases
Z|u:object_r:app_data_file:s0:c150,c256,c512,c768|.
Z|u:object_r:app_data_file:s0:c150,c256,c512,c768|./cache
Z|u:object_r:app_data_file:s0:c150,c256,c512,c768|./shared_prefs
Z|u:object_r:app_data_file:s0:c150,c256,c512,c768|./shared_prefs/b3nac.injuredandroid.encrypted.xml
H|5de5b011c313ea2a000000000000000000000000000000000000000000000000|./shared_prefs/b3nac.injuredandroid.encrypted.xml
"""


def sha(x):
    return hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()


def inv_text(data):
    out = []
    for p, e in sorted(data.items()):
        n = "." if p == "." else "./" + p
        out.append(f"S|{e['type']}|{e['size']}|{e['mode']}|{e['uid']}|{e['gid']}|{n}")
    for p, e in sorted(data.items()):
        out.append(f"Z|{e['ctx']}|{'.' if p == '.' else './' + p}")
    for p, e in sorted(data.items()):
        if e["sha256"]:
            out.append(f"H|{e['sha256']}|./{p}")
    return "\n".join(out) + "\n"


def make_data(uid=10150, with_pref=True):
    cat = f"c{uid % 10000},c256,c512,c768"
    ctx = f"u:object_r:app_data_file:s0:{cat}"
    d = {".": dict(type="directory", size=4096, mode="700", uid=uid, gid=uid, ctx=ctx, sha256=None)}
    for n, m in (("cache", "2771"), ("code_cache", "2771"), ("files", "771"), ("shared_prefs", "771"), ("databases", "771")):
        d[n] = dict(type="directory", size=4096, mode=m, uid=uid, gid=uid + 10000 if m == "2771" else uid, ctx=ctx, sha256=None)
    if with_pref:
        d["shared_prefs/x.encrypted.xml"] = dict(type="regular file", size=1282, mode="660", uid=uid, gid=uid, ctx=ctx, sha256=sha("prefs-content"))
    return d


class FakeHost:
    """Simulated execution host + one device. exec() matches the RunScope.exec contract."""
    def __init__(self):
        self.run_id = RID
        self.lock = (SER, "lifecycle", 30)
        self.events, self.calls, self.mutations = [], [], []
        self.installed, self.version, self.uid, self.running, self.fg = True, 17, 10150, [], "com.launcher/.L"
        self.data = make_data(10150)
        self.keystore = 1
        self.host_files, self.backups = {}, {}
        self.apk_sha = sha("base-apk")
        self.set_pkg, self.set_version, self.set_ok = PKG, 17, True
        self.fail = set()
        self.pid_counter = 4000
        self.sigs = "signatures:[4b5abae7]"
        self.lock_bad = False

    def _require_locked(self, serial):
        if self.lock_bad or serial != self.lock[0]:
            raise me_runner.DeviceMismatch("device lock does not protect this device")

    def log(self, *a, **k):
        pass

    def _state_kv(self):
        pk = PKG if self.installed else ""
        return "\n".join([
            f"apk_paths={'/data/app/%s-AQDu==/base.apk,' % PKG if self.installed else ''}", f"installed={1 if self.installed else 0}",
            f"version_code={self.version if self.installed else ''}", f"version_name={'1.0.9' if self.installed else ''}", f"uid={self.uid if self.installed else ''}",
            f"first_install=2026-03-18 18:05:24", f"last_update=2026-03-18 18:05:24", f"signatures={self.sigs if self.installed else ''}", "system=0",
            f"stopped={'false' if self.running else 'true'}", "granted=", f"foreground={self.fg}", f"pids={' '.join(map(str, self.running))}",
            f"data_dir={1 if (self.installed and self.data is not None) else 0}", f"keystore_entries={self.keystore}"])

    def _snapshot_hash(self):
        return sha(json.dumps(self.data, sort_keys=True))

    def exec(self, command, timeout_s):
        m = re.match(r": ME_STEP=([a-z_0-9]+)\n", command)
        step = m.group(1)
        self.calls.append(step)
        out, rc = "", 0
        mut = lambda: self.mutations.append(step)
        if step in self.fail:
            return {"status": "nonzero_exit", "stdout": "Failure [INSTALL_FAILED_X]", "stderr": "", "exit_code": 1}
        if step == "state":
            out = self._state_kv()
        elif step.startswith(("inventory", "status_inventory", "install_pre_inventory", "install_post_inventory", "reset_p", "restore_p", "reinstall_p")) and "inventory" in step:
            out = inv_text(self.data) if (self.data is not None and self.installed) else ""
        elif step == "force_stop":
            mut(); self.running = []; self.fg = "com.launcher/.L"
        elif step == "resolve_activity":
            out = f"{PKG}/.MainActivity"
        elif step == "am_start":
            mut(); self.pid_counter += 1; self.running = [self.pid_counter]; self.fg = f"{PKG}/.MainActivity"
        elif step == "apk_pull":
            out = "dir=/home/kali/.me-runs/%s/lifecycle/apk\nhost_sha=%s  base.apk\n" % (RID, self.apk_sha)
        elif step in ("apk_device_sha", "installed_apk_sha"):
            out = f"device_sha={self.apk_sha}  base.apk\n"
        elif step == "apk_inspect":
            out = json.dumps(dict(dir="x", files=[dict(name="base.apk", sha256=self.apk_sha, package=self.set_pkg, version_code=self.set_version)], problems=[] if self.set_ok else ["bad"],
                                  ok=self.set_ok, package=self.set_pkg, version_code=self.set_version, version_name="1.0.9", launchable_activity=".MainActivity", signer_sha256=["ab"]))
        elif step == "backup_tar":
            mut(); ts = "T1"
            self.cur_backup = f"/home/kali/.me-runs/{RID}/lifecycle/backup/{len(self.backups)}-{ts}"
            self.backups[self.cur_backup] = {"data": json.loads(json.dumps(self.data)), "hash": self._snapshot_hash(), "corrupt": False}
            out = f"tar_rc=0\ndir={self.cur_backup}\ntar_stderr_bytes=0"
        elif step == "backup_tarinfo":
            b = self.backups[self.cur_backup]
            entries = {p: dict(type=e["type"], size=e["size"] if e["type"] == "regular file" else None, mode=e["mode"], uid=e["uid"], gid=e["gid"], sha256=e["sha256"]) for p, e in b["data"].items()}
            self.host_files[f"{self.cur_backup}/inventory.json"] = json.dumps({"package": PKG, "entries": entries})
            out = json.dumps(dict(sha256=b["hash"], bytes=1234, members=len(entries), regular_files=1, problems=[]))
        elif step == "backup_read_inventory":
            out = self.host_files[command.split("cat ")[1].strip().strip("'")]
        elif step.startswith("backup_manifest_"):
            path = re.search(r"> '?([^ ']+)'?$", command.strip()).group(1)
            raw = re.search(r"printf %s ('?)([A-Za-z0-9+/=]+)\1 \|", command).group(2)
            import base64
            self.host_files[path] = base64.b64decode(raw).decode()
        elif step in ("backup_verify", "backup_reverify"):
            d = [k for k in self.backups if command.find(k) >= 0]
            ok = bool(d) and not self.backups[d[0]]["corrupt"]
            out = json.dumps(dict(ok=ok, readable=ok, sha_ok=ok, bytes_ok=ok, inventory_ok=ok, problems=[] if ok else ["checksum mismatch"]))
        elif step in ("backup_load", "backup_load_inventory"):
            path = command.split("cat ")[1].strip().strip("'")
            out = self.host_files.get(path, "")
        elif step == "pm_clear":
            mut(); self.running = []; self.data = {k: v for k, v in make_data(self.uid, with_pref=False).items()}; self.keystore = 0; out = "Success"
        elif step == "uninstall":
            mut(); self.installed = False; self.data = None; self.running = []; self.keystore = 0; out = "Success"
        elif step in ("install", "install_after_uninstall"):
            mut()
            if "-r" not in command and self.installed:
                return {"status": "nonzero_exit", "stdout": "Failure [INSTALL_FAILED_ALREADY_EXISTS]", "stderr": "", "exit_code": 1}
            if not self.installed:
                self.uid = 10222; self.data = make_data(self.uid, with_pref=False)
            self.installed, self.version, self.apk_sha = True, self.set_version, self.apk_sha
            out = "Performing Streamed Install\nSuccess"
        elif step == "restore_wipe":
            mut(); self.data = {}
        elif step == "restore_fix_upload_0":
            pass
        elif step == "restore_extract":
            mut(); b = self.backups[[k for k in self.backups if k in command or True][0]] if False else None
            src = [v for k, v in self.backups.items() if command.find(f"{k}/") >= 0][0]
            self.data = json.loads(json.dumps(src["data"])); out = "extract_rc=0"
        elif step == "restore_apply_fix":
            mut(); old = None
            for e in self.data.values():
                pass
            new = self.uid
            first = self.data.get(".")
            old = first["uid"]
            for e in self.data.values():
                if e["uid"] == old: e["uid"] = new
                if e["gid"] == old: e["gid"] = new
                elif e["gid"] == old + 10000: e["gid"] = new + 10000
                e["ctx"] = "u:object_r:app_data_file:s0:c%d,c256,c512,c768" % (new % 10000)
            out = "fix_rc=0"
        else:
            raise AssertionError(f"FakeHost: unhandled step {step}")
        return {"status": "ok", "stdout": out, "stderr": "", "exit_code": rc}


def ops_for(host, **kw):
    kw.setdefault("sleep", lambda s: None)
    return L.Ops(host, SER, PKG, SDK, None, run_id=RID, **kw)


def refused(fn, code):
    try:
        fn()
    except L.LifecycleError as e:
        assert e.code == code, (e.code, str(e)); return e
    raise AssertionError(f"expected refusal {code}")


RESULTS = []
def record(name, fn):
    t = time.monotonic(); d = {"test": name}
    try:
        info = fn(); d.update(passed=True, **(info or {}))
    except AssertionError as e:
        d.update(passed=False, failure=f"assertion: {e}")
    except Exception as e:
        d.update(passed=False, failure=f"{type(e).__name__}: {e}")
    d["seconds"] = round(time.monotonic() - t, 2); RESULTS.append(d)
    print(("PASS " if d["passed"] else "FAIL ") + name, d.get("failure", ""), flush=True)
    json.dump(RESULTS, open(os.path.join(OUT, "results.json"), "w"), indent=1)


# ================================================================ tests =================================================================
def t_authorization():
    for op in L.MUTATING:
        assert L.check_authorization(op, PKG, f"{op}:{PKG}")
        for bad in (None, "", op, PKG, f"explore:{PKG}", f"{op}:other.app", f"other:{PKG}", f"{op}:{PKG} ", f"{op}:*", f"{op}:{PKG}:{op}"):
            refused(lambda: L.check_authorization(op, PKG, bad), "authorization_required")
    refused(lambda: L.check_authorization("status", PKG, "status:" + PKG), "usage_error")
    return dict(operations=list(L.MUTATING), rejected_token_shapes=10)


def t_protected():
    for p in ("com.android.settings", "android.test", "com.google.android.gms", "io.appium.settings", "io.appium.uiautomator2.server"):
        refused(lambda: L.check_package_allowed(p), "protected_package")
    refused(lambda: L.check_package_allowed("com.example.app", system_flag=True), "protected_package")
    refused(lambda: L.check_package_allowed("not a package"), "usage_error")
    assert L.check_package_allowed(PKG)
    return {}


def run_cli(argv, runs):
    """me.main with scope/device layers replaced so that ANY attempt to reach the host fails the test."""
    calls = []
    orig = (me.scope_for, me.list_devices)
    me.scope_for = lambda cfg: (_ for _ in ()).throw(AssertionError("host layer reached"))
    me.list_devices = lambda *a: (_ for _ in ()).throw(AssertionError("host layer reached"))
    env = dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/sdk")
    old = {k: os.environ.get(k) for k in env}; os.environ.update(env)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = me.main(["--runs-dir", runs] + argv)
    finally:
        me.scope_for, me.list_devices = orig
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return rc, json.loads(buf.getvalue().strip().splitlines()[-1])


def t_cli_refusals_before_host():
    runs = tempfile.mkdtemp()
    cases = [
        (["stop", "--package", PKG], "authorization_required"),
        (["stop", "--package", PKG, "--authorize", f"explore:{PKG}"], "authorization_required"),
        (["reset", "--package", PKG, "--authorize", f"reset:{PKG}"], "usage_error"),                       # no --backup
        (["reinstall", "--package", PKG, "--authorize", f"reinstall:{PKG}", "--mode", "clean", "--apk-set", "/h/.me-runs/me-1/lifecycle/apk"], "usage_error"),   # clean without backup
        (["stop", "--package", "com.android.settings", "--authorize", "stop:com.android.settings"], "protected_package"),
        (["restart", "--package", "io.appium.settings", "--authorize", "restart:io.appium.settings"], "protected_package"),
        (["install", "--package", PKG, "--authorize", f"install:{PKG}", "--apk-set", "/x"], "usage_error"),   # no --mode
        (["apk-info", "--package", PKG], "usage_error"),
        (["stop", "--package", "bad package", "--authorize", "stop:bad package"], "usage_error"),
    ]
    got = []
    for argv, code in cases:
        rc, body = run_cli(argv, runs)
        assert rc == 64 and body["error"]["code"] == code, (argv, rc, body)
        got.append(code)
    assert os.listdir(runs) == [], f"a refusal must not create a run directory: {os.listdir(runs)}"
    return dict(refusals=got, host_layer_reached=False, run_dirs_created=0)


def t_parsers_real_fixtures():
    inv = L.parse_inventory(REAL_INVENTORY)
    assert len(inv) == 8 and inv["."]["mode"] == "700" and inv["cache"]["mode"] == "2771" and inv["cache"]["gid"] == 20150
    f = inv["shared_prefs/b3nac.injuredandroid.encrypted.xml"]
    assert f["type"] == "regular file" and f["size"] == 1282 and f["sha256"].startswith("5de5b011c313") and f["ctx"].endswith("c150,c256,c512,c768")
    assert L.parse_inventory("S|regular empty file|0|660|1|1|./e\n")["e"]["type"] == "regular file"
    refused_inv = False
    try: L.parse_inventory("garbage line")
    except L.LifecycleError: refused_inv = True
    assert refused_inv
    st = L.parse_state(L.parse_kv("installed=1\napk_paths=/data/app/x/base.apk,\nversion_code=17\nuid=10150\nsystem=0\nstopped=true\npids=\nforeground=a.b/.C\ngranted=android.permission.A,\ndata_dir=1\nkeystore_entries=1\n"))
    assert st["installed"] and st["version_code"] == 17 and st["pids"] == [] and st["stopped"] and st["granted_permissions"] == ["android.permission.A"] and st["keystore_entries_for_uid"] == 1
    assert not L.parse_state(L.parse_kv("installed=0"))["installed"]
    assert L.inventory_digest(inv) == L.inventory_digest(L.parse_inventory(REAL_INVENTORY))
    return dict(entries=len(inv))


def t_compare_and_mapping():
    a = L.parse_inventory(inv_text(make_data(10150)))
    assert L.compare_inventories(a, a) == []
    b = L.parse_inventory(inv_text(make_data(10222)))
    d = L.compare_inventories(a, b)
    assert d, "different uid must differ without mapping"
    assert L.compare_inventories(a, b, old_uid=10150, new_uid=10222, new_categories=L.categories_of(b["."]["ctx"])) == [], "ownership/context mapping must reconcile a new uid"
    c = json.loads(json.dumps(a)); c["shared_prefs/x.encrypted.xml"]["sha256"] = sha("other")
    assert L.compare_inventories(a, c)[0]["field"] == "sha256"
    c = json.loads(json.dumps(a)); del c["files"]
    assert L.compare_inventories(a, c)[0] == {"path": "files", "field": "presence", "expected": "present", "observed": "missing"}
    c = json.loads(json.dumps(a)); c["extra"] = dict(a["files"])
    assert L.compare_inventories(a, c)[0]["observed"] == "present"
    c = json.loads(json.dumps(a)); c["cache"]["mode"] = "771"
    assert L.compare_inventories(a, c)[0]["field"] == "mode"
    assert L.inventory_digest(a) != L.inventory_digest(c)
    uid_only = json.loads(json.dumps(a))
    for e in uid_only.values(): e["uid"] = 1
    assert L.inventory_digest(uid_only) == L.inventory_digest(a), "the digest must ignore owner ids (they change on reinstall)"
    return {}


def t_fix_script():
    inv = L.parse_inventory(inv_text(make_data(10150)))
    s = L.build_fix_script(PKG, inv, 10150, 10222, "c222,c256,c512,c768")
    assert s.startswith(f"cd /data/data/{PKG} || exit 1") and "chown 10222:10222 '.'" in s and "chown 10222:20222 'cache'" in s and "chmod 2771 'cache'" in s
    assert "chcon u:object_r:app_data_file:s0:c222,c256,c512,c768 'cache'" in s
    p = tempfile.mktemp(suffix=".sh"); open(p, "w").write(s)
    assert subprocess.run(["bash", "-n", p]).returncode == 0
    bad = dict(inv); bad["it's"] = dict(inv["files"])
    refused(lambda: L.build_fix_script(PKG, bad, 1, 2, None), "unsupported_filename")
    return {}


def t_scripts_syntax_and_helper():
    ops = ops_for(FakeHost())
    rendered = {
        "state": ops._fill(L.STATE_SCRIPT), "inventory": ops._fill(L.INVENTORY_SCRIPT), "pull": ops._fill(L.PULL_SCRIPT, PATHS="'/data/app/x/base.apk'"),
        "device_sha": ops._fill(L.DEVICE_SHA_SCRIPT, PATHS="'/data/app/x/base.apk'"), "backup_tar": ops._fill(L.BACKUP_TAR_SCRIPT, TS="T"),
        "extract": ops._fill(L.RESTORE_EXTRACT_SCRIPT, TAR="/h/t.tar"), "fix": ops._fill(L.APPLY_FIX_SCRIPT, FIX="/h/f.sh"),
        "install": ops._fill(ops._install_cmd({"files": [{"name": "base.apk"}, {"name": "split_a.apk"}]}, "/h/.me-runs/me-1/lifecycle/apk", True)),
    }
    for name, text in rendered.items():
        p = os.path.join(OUT, f"script-{name}.sh"); open(p, "w").write(text)
        assert subprocess.run(["bash", "-n", p], capture_output=True, text=True).returncode == 0, f"{name}: bash -n failed"
    assert "install-multiple -r base.apk split_a.apk" in rendered["install"]
    ast.parse(L.HOST_TOOL)
    # run the host helper for real on a local tar shaped like the device backup
    d = tempfile.mkdtemp(); src = os.path.join(d, "src", PKG); os.makedirs(os.path.join(src, "shared_prefs")); os.makedirs(os.path.join(src, "cache"))
    open(os.path.join(src, "shared_prefs", "a.xml"), "w").write("<map/>"); open(os.path.join(src, "empty"), "w").close()
    tarp = os.path.join(d, f"{PKG}.tar")
    with tarfile.open(tarp, "w") as t:
        t.add(src, arcname=PKG)
    run = lambda *a: json.loads(subprocess.run([sys.executable, "-", *a], input=L.HOST_TOOL, capture_output=True, text=True, env=dict(os.environ, SDK="/nonexistent")).stdout.strip().splitlines()[-1])
    inv_path = os.path.join(d, "inventory.json")
    info = run("tarinfo", tarp, PKG, inv_path)
    assert info["sha256"] == hashlib.sha256(open(tarp, "rb").read()).hexdigest() and info["regular_files"] == 2 and info["problems"] == []
    entries = json.load(open(inv_path))["entries"]
    assert entries["."]["type"] == "directory" and entries["shared_prefs/a.xml"]["sha256"] == sha("<map/>") and entries["empty"]["size"] == 0
    assert run("verify", tarp, inv_path, info["sha256"], str(info["bytes"]), PKG)["ok"] is True
    data = bytearray(open(tarp, "rb").read()); data[1100] ^= 0xFF; open(tarp, "wb").write(bytes(data))
    v = run("verify", tarp, inv_path, info["sha256"], str(info["bytes"]), PKG)
    assert v["ok"] is False and v["sha_ok"] is False, v
    evil = os.path.join(d, "evil.tar")
    with tarfile.open(evil, "w") as t:
        ti = tarfile.TarInfo("../escape"); ti.size = 0; t.addfile(ti)
    assert run("tarinfo", evil, PKG, os.path.join(d, "e.json"))["problems"], "unsafe member names must be reported"
    return dict(scripts_checked=sorted(rendered), helper_detects_corruption=True, helper_flags_unsafe_members=True)


def t_state_transitions():
    h = FakeHost(); ops = ops_for(h)
    rec = L.execute("status", ops, {})
    assert rec["outcome"] == "ok" and rec["pre_state"]["version_code"] == 17 and h.mutations == []
    rec = L.execute("launch", ops_for(h), {})
    assert rec["outcome"] == "ok" and rec["post_state"]["foreground"].startswith(PKG) and rec["post_state"]["pids"] == h.running
    pid1 = h.running[0]
    rec = L.execute("restart", ops_for(h), {})
    assert rec["outcome"] == "ok" and h.running and h.running[0] != pid1, (h.running, pid1)
    assert any(c["check"].startswith("new_process") and c["ok"] for c in rec["checks"])
    rec = L.execute("stop", ops_for(h), {})
    assert rec["outcome"] == "ok" and rec["post_state"]["pids"] == [] and not (rec["post_state"]["foreground"] or "").startswith(PKG)
    # a stop that did not take effect is a verification failure, not a success
    h2 = FakeHost(); h2.running = [1]
    h2.exec_orig = h2.exec
    def sticky(cmd, t, o=h2.exec):
        if "ME_STEP=force_stop" in cmd: h2.calls.append("force_stop"); return {"status": "ok", "stdout": "", "stderr": "", "exit_code": 0}
        return o(cmd, t)
    h2.exec = sticky
    rec = L.execute("stop", ops_for(h2, sleep=lambda s: None, clock=iter(range(0, 10000, 5)).__next__), {})
    assert rec["outcome"] == "verification_failed" and any(not c["ok"] for c in rec["checks"])
    return {}


def t_install_modes():
    h = FakeHost()
    refused(lambda: ops_for(h).install("/home/kali/.me-runs/me-1/lifecycle/apk", "fresh"), "already_installed")
    assert h.mutations == []
    h.set_pkg = "other.app"
    refused(lambda: ops_for(h).install("/home/kali/.me-runs/me-1/lifecycle/apk", "replace"), "package_mismatch")
    assert h.mutations == [], "a wrong-package APK must be refused before anything changes"
    h.set_pkg, h.set_version = PKG, 16
    refused(lambda: ops_for(h).install("/home/kali/.me-runs/me-1/lifecycle/apk", "replace"), "downgrade_refused")
    h.set_version, h.set_ok = 17, False
    refused(lambda: ops_for(h).install("/home/kali/.me-runs/me-1/lifecycle/apk", "replace"), "apk_set_invalid")
    assert h.mutations == []
    refused(lambda: ops_for(h).install("/etc/passwd", "replace"), "usage_error")
    h.set_ok = True
    before = L.inventory_digest(L.parse_inventory(inv_text(h.data)))
    rec = L.execute("install", ops_for(h), {"apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "mode": "replace"})
    assert rec["outcome"] == "ok" and h.mutations == ["install"], (rec["outcome"], h.mutations)
    assert any(c["check"].startswith("data_preserved") and c["ok"] for c in rec["checks"])
    assert before == L.inventory_digest(L.parse_inventory(inv_text(h.data)))
    # command failure: nonzero installer exit is reported, not hidden
    h3 = FakeHost(); h3.fail.add("install")
    rec = L.execute("install", ops_for(h3), {"apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "mode": "replace"})
    assert rec["outcome"] == "verification_failed" and any(c["check"].startswith("install_command_reported_success") and not c["ok"] for c in rec["checks"])
    return {}


def make_backup(h):
    rec = L.execute("backup", ops_for(h), {})
    assert rec["outcome"] == "ok", [c for c in rec["checks"] if not c["ok"]]
    return rec["result"]["manifest"], rec


def t_backup_and_gates():
    h = FakeHost()
    mp, rec = make_backup(h)
    assert mp in h.host_files and json.loads(h.host_files[mp])["inventory_digest"] == rec["result"]["inventory_digest"]
    man = json.loads(h.host_files[mp]); assert man["cannot_preserve"] and "checksum" in man["note"] and man["restore_method"]
    assert "Keystore" in " ".join(man["cannot_preserve"])
    # a backup that is tampered with, for another device or another package is refused
    d = os.path.dirname(mp)
    h.backups[d]["corrupt"] = True
    refused(lambda: ops_for(h).load_backup(mp), "backup_unverified")
    h.backups[d]["corrupt"] = False
    m2 = json.loads(h.host_files[mp]); m2["package"] = "other.app"; h.host_files[mp] = json.dumps(m2)
    refused(lambda: ops_for(h).load_backup(mp), "backup_mismatch")
    h.host_files[mp] = json.dumps(man)
    refused(lambda: ops_for(h).load_backup("/etc/passwd/backup.json"), "usage_error")
    refused(lambda: ops_for(h).load_backup(d + "/other.json"), "usage_error")
    # reset and clean reinstall refuse when the data changed after the backup (stale), without any destructive step
    h.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("changed")
    h.mutations.clear()
    for op, args in (("reset", {"backup": mp}), ("reinstall", {"mode": "clean", "apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "backup": mp})):
        rec = L.execute(op, ops_for(h), args)
        assert rec["outcome"] == "refused" and rec["error"]["code"] == "backup_stale", (op, rec["outcome"], rec.get("error"))
        assert "pm_clear" not in h.calls and "uninstall" not in h.calls
    assert all(m in ("force_stop",) for m in h.mutations), h.mutations
    return {}


def t_reset_and_restore():
    h = FakeHost(); mp, _ = make_backup(h)
    original = json.loads(json.dumps(h.data))
    rec = L.execute("reset", ops_for(h), {"backup": mp})
    assert rec["outcome"] == "ok" and "shared_prefs/x.encrypted.xml" not in h.data, rec["outcome"]
    assert rec["result"]["keystore_entries_before"] == 1 and rec["result"]["keystore_entries_after"] == 0
    rec = L.execute("restore", ops_for(h), {"backup": mp})
    assert rec["outcome"] == "ok", [c for c in rec["checks"] if not c["ok"]]
    assert rec["result"]["pre_restore_snapshot"], "restore must snapshot the current data first"
    assert h.data == original, "restored data must equal the original inventory"
    # restore after the app was reinstalled (new uid): owners and SELinux categories are mapped
    h2 = FakeHost(); mp2, _ = make_backup(h2)
    h2.data = None; h2.installed = False; h2.uid = 10222
    h2.installed = True; h2.data = make_data(10222, with_pref=False)
    rec = L.execute("restore", ops_for(h2), {"backup": mp2})
    assert rec["outcome"] == "ok", [c for c in rec["checks"] if not c["ok"]]
    assert rec["result"]["uid_before_backup"] == 10150 and rec["result"]["uid_now"] == 10222 and rec["result"]["differences"] == []
    assert h2.data["cache"]["gid"] == 20222 and h2.data["shared_prefs/x.encrypted.xml"]["uid"] == 10222
    # a restore that does not reproduce the data is reported as a verification failure with the differences
    h3 = FakeHost(); mp3, _ = make_backup(h3)
    orig_exec = h3.exec
    def lossy(cmd, t):
        r = orig_exec(cmd, t)
        if "ME_STEP=restore_apply_fix" in cmd: h3.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("corrupted")
        return r
    h3.exec = lossy
    rec = L.execute("restore", ops_for(h3), {"backup": mp3})
    assert rec["outcome"] == "verification_failed" and rec["result"]["differences"][0]["field"] == "sha256"
    return {}


def t_reinstall_semantics():
    apk = "/home/kali/.me-runs/me-1/lifecycle/apk"
    h = FakeHost()
    refused(lambda: ops_for(h).reinstall("sideways", apk), "usage_error")
    refused(lambda: ops_for(h).reinstall("clean", apk, None), "backup_required")
    h.set_version = 18
    refused(lambda: ops_for(h).reinstall("clean", apk, "/home/kali/.me-runs/me-1/lifecycle/backup/x/backup.json"), "apk_version_differs")
    assert h.mutations == []
    h = FakeHost(); mp, _ = make_backup(h)
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": apk, "backup": mp})
    r = rec["result"]
    assert rec["outcome"] == "ok" and r["mode_requested"] == "clean" and r["mode_performed"] == "clean" and r["data_preserved"] is False
    assert r["uid_before"] == 10150 and r["uid_after"] == 10222 and h.mutations.count("uninstall") == 1
    assert "shared_prefs/x.encrypted.xml" not in h.data
    assert rec["checks"] and all(c["ok"] for c in rec["checks"]), [c for c in rec["checks"] if not c["ok"]]
    # replace keeps data
    h = FakeHost(); before = json.loads(json.dumps(h.data))
    rec = L.execute("reinstall", ops_for(h), {"mode": "replace", "apk_set": apk})
    assert rec["outcome"] == "ok" and rec["result"]["mode_requested"] == "replace" and rec["result"]["mode_performed"] == "replace" and h.data == before
    assert "uninstall" not in h.calls
    # failure after the uninstall: reported with the real state; backup and APK set are untouched
    h = FakeHost(); mp, _ = make_backup(h); h.fail.add("install_after_uninstall")
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": apk, "backup": mp})
    assert rec["outcome"] == "verification_failed" and rec["post_state"]["installed"] is False, rec["outcome"]
    assert any(c["check"].startswith("install_command_reported_success") and not c["ok"] for c in rec["checks"])
    assert mp in h.host_files, "the backup must still be there"
    return {}


def t_dry_run_and_locking():
    h = FakeHost(); mp, _ = make_backup(h)
    h.mutations.clear(); h.calls.clear()
    rec = L.execute("reset", ops_for(h, dry_run=True), {"backup": mp})
    assert rec["outcome"] == "dry_run" and h.mutations == [] and "pm_clear" not in h.calls
    rec = L.execute("restart", ops_for(h, dry_run=True), {})
    assert rec["outcome"] == "dry_run" and h.mutations == []
    assert any(s.get("dry_run") for s in rec["steps"])
    # a lock that does not protect this device stops every mutating step before it is sent
    h = FakeHost(); h.lock_bad = True
    try:
        L.execute("stop", ops_for(h), {})
        raise AssertionError("expected DeviceMismatch")
    except me_runner.DeviceMismatch:
        pass
    assert h.mutations == [] and "force_stop" not in h.calls
    # read-only operations do not need the lock
    h = FakeHost(); h.lock_bad = True
    assert L.execute("status", ops_for(h, locked=False), {})["outcome"] == "ok"
    # not installed: a clear refusal, nothing changed
    h = FakeHost(); h.installed = False
    rec = L.execute("stop", ops_for(h), {})
    assert rec["outcome"] == "refused" and rec["error"]["code"] == "not_installed" and h.mutations == []
    return {}


def imports_of(path):
    """Module names actually imported by a source file (AST, not text search)."""
    names = set()
    for n in ast.walk(ast.parse(open(path).read())):
        if isinstance(n, ast.Import):
            names.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            names.add(n.module or "")
    return names


def t_separation_from_exploration():
    for f in ("me_explorer.py", "me_engine.py", "me_sim.py", "ui_appium.py", "engine_appium.py", "me_run.py", "me_config.py", "me_runner.py"):
        assert "me_lifecycle" not in imports_of(os.path.join(SCRIPTS, f)), f"{f} imports me_lifecycle"
    mine = imports_of(os.path.join(SCRIPTS, "me_lifecycle.py"))
    assert not mine & {"me_explorer", "ui_appium", "engine_appium", "me_engine", "me_sim"}, f"lifecycle imports exploration/engine code: {mine}"
    tree = ast.parse(open(os.path.join(SCRIPTS, "me.py")).read())
    top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert not any("me_lifecycle" in ast.dump(n) for n in top), "me.py must import me_lifecycle lazily (inside the lifecycle command)"
    explore = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "cmd_explore")
    assert "lifecycle" not in ast.dump(explore).lower(), "cmd_explore must not reference lifecycle code"
    # a negative control: the AST check really detects an import
    probe = os.path.join(OUT, "probe_import.py"); open(probe, "w").write("import me_lifecycle\n")
    assert "me_lifecycle" in imports_of(probe)
    import me_explorer
    assert me_explorer.DEFAULT_BUDGET == {"max_depth": None, "max_actions": None, "max_states": None, "max_seconds": None}
    return dict(lifecycle_imports=sorted(mine))


def t_run_record_layout():
    h = FakeHost(); mp, _ = make_backup(h)
    rec = L.execute("reset", ops_for(h), {"backup": mp})
    for k in ("schema", "operation", "package", "serial", "intended", "pre_state", "result", "post_state", "steps", "checks", "outcome"):
        assert k in rec, k
    assert rec["intended"] == {"backup": mp} and rec["pre_state"]["installed"] and rec["post_state"]["installed"]
    assert all(set(c) == {"check", "expected", "observed", "ok"} for c in rec["checks"])
    d = os.path.join(OUT, "record-sample"); os.makedirs(d, exist_ok=True)
    json.dump(rec, open(os.path.join(d, "operation.json"), "w"), indent=1)
    # RunDir for lifecycle runs creates only lifecycle folders (no exploration folders)
    import me_run
    rd = me_run.RunDir(os.path.join(OUT, "rundirs"), RID, subdirs=("device", "lifecycle", "logs", "errors"))
    assert sorted(os.listdir(rd.path)) == ["device", "errors", "lifecycle", "logs"]
    rd2 = me_run.RunDir(os.path.join(OUT, "rundirs"), "me-20261021T010204-abcdef13")
    assert "screenshots" in os.listdir(rd2.path) and "states" in os.listdir(rd2.path), "exploration runs keep their folders"
    return {}


def flaky_host(counts):
    h = FakeHost(); orig = h.exec
    def flaky(cmd, t):
        st = re.match(r": ME_STEP=([a-z_0-9]+)", cmd).group(1)
        if counts.get(st, 0) > 0:
            counts[st] -= 1; h.calls.append(st)
            return {"status": "ssh_disconnect", "stdout": "", "stderr": "ssh: connect to host x port 22: No route to host", "exit_code": 255}
        return orig(cmd, t)
    h.exec = flaky
    return h


def t_retry_policy():
    # read-only steps survive up to four link drops, with growing waits
    h = flaky_host({"state": 4}); waits = []
    rec = L.execute("status", ops_for(h, locked=False, sleep=waits.append), {})
    assert rec["outcome"] == "ok" and [s.get("retry") for s in rec["steps"] if s["step"] == "state"][:5] == [None, 1, 2, 3, 4], rec["steps"][:5]
    assert waits == [4, 8, 16, 30], waits
    # a persistent outage is reported (exit 69), not hidden
    h = flaky_host({"state": 5})
    rec = L.execute("status", ops_for(h, locked=False), {})
    assert rec["outcome"] == "failed" and rec["exit_code"] == 69 and rec["error"]["code"] == "runner_unavailable"
    # a mutating step is attempted exactly once; the real state afterwards is read and reported
    h = flaky_host({"force_stop": 1}); h.running = [77]
    rec = L.execute("stop", ops_for(h), {})
    assert h.calls.count("force_stop") == 1 and rec["outcome"] == "failed" and rec["exit_code"] == 69, (h.calls.count("force_stop"), rec["outcome"])
    assert rec["post_state"] is not None and rec["post_state"]["pids"] == [77], "the state after the failure must be reported (the app is still running)"
    assert not any(s.get("retry") for s in rec["steps"] if s["mutating"])
    # chunked file writes are never retried (an appended chunk must not be repeated)
    h = flaky_host({"backup_manifest_0": 1})
    rec = L.execute("backup", ops_for(h), {})
    assert rec["outcome"] == "failed" and h.calls.count("backup_manifest_0") == 1
    return {}


TESTS = [("P1 exact operation:package authorization", t_authorization), ("P2 protected packages refused", t_protected),
         ("P3 CLI refusals happen before any host contact or run directory", t_cli_refusals_before_host),
         ("P4 parsers on real device output", t_parsers_real_fixtures), ("P5 inventory comparison and owner/context mapping", t_compare_and_mapping),
         ("P6 restore fix script", t_fix_script), ("P7 scripts pass bash -n; host helper on a real tar", t_scripts_syntax_and_helper),
         ("P8 launch/stop/restart state transitions are verified", t_state_transitions), ("P9 install modes, wrong package, downgrade, command failure", t_install_modes),
         ("P10 backup verification and tamper/stale gates", t_backup_and_gates), ("P11 reset, restore (same and new uid), lossy restore detected", t_reset_and_restore),
         ("P12 reinstall clean vs replace, requested vs performed, failure after uninstall", t_reinstall_semantics),
         ("P13 dry-run, lock enforcement, read-only without lock, not installed", t_dry_run_and_locking),
         ("P14 lifecycle code is separate from exploration", t_separation_from_exploration), ("P15 operation record and run directory layout", t_run_record_layout),
         ("P16 read-only steps retry on link drops; mutating steps and file appends never retry", t_retry_policy)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
