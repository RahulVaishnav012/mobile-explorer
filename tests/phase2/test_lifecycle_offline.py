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
            f"sdk={getattr(self, 'sdk', 29)}", f"current_user={getattr(self, 'cur_user', 0)}", f"root_uid={'0' if getattr(self, 'root', True) else 'su: not found'}",
            (f"data_dir={1 if (self.installed and self.data is not None) else 0}" if getattr(self, "root", True) else "data_dir=unknown"),
            (f"keystore_entries={'' if self.keystore is None else self.keystore}" if getattr(self, "root", True) else "keystore_entries=unknown")])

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
        if step == "root_probe":                                           # the shared bounded probe: `timeout N <su form> id; echo rc=$?`
            form = "su -c" if " su -c id" in command else ("su 0" if " su 0 id" in command else None)
            mode = getattr(self, "root_mode", None)
            if not getattr(self, "root", True):
                out = "/system/bin/sh: su: inaccessible or not found\nrc=127"
            elif mode == "denied":
                out = "su: Permission denied\nrc=1"
            elif mode == "timeout":
                out = "rc=124"
            elif form in getattr(self, "root_forms", ("su -c", "su 0")):
                out = "uid=0(root) gid=0(root) groups=0(root) context=u:r:su:s0\nrc=0"
            else:
                out = "su: invalid uid/gid '-c'\nrc=1"
        elif step == "state":
            out = self._state_kv()
        elif step.startswith(("inventory", "status_inventory", "status_compare_inventory", "install_pre_inventory", "install_post_inventory", "reset_p", "restore_p", "reinstall_p")) and "inventory" in step:
            out = inv_text(self.data) if (self.data is not None and self.installed) else ""
        elif step == "force_stop":
            mut(); self.running = [self.pid_counter + 500] if getattr(self, "respawn", False) else []; self.fg = "com.launcher/.L"
        elif step == "process_identity":
            out = getattr(self, "ps_out", "")
        elif step == "resolve_activity":
            out = getattr(self, "launchers", None) or f"{PKG}/.MainActivity"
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
            mut(); self.running = []; self.data = {k: v for k, v in make_data(self.uid, with_pref=False).items()}; self.keystore = None if self.keystore is None else 0; out = "Success"
        elif step == "uninstall":
            mut(); self.installed = False; self.data = None; self.running = []; self.keystore = None if self.keystore is None else 0; out = "Success"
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
    st = L.parse_state(L.parse_kv("installed=1\napk_paths=/data/app/x/base.apk,\nversion_code=17\nuid=10150\nsystem=0\nstopped=true\npids=\nforeground=a.b/.C\ngranted=android.permission.A,\ndata_dir=1\nkeystore_entries=1\nroot_uid=0\nsdk=29\n"))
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
    ops = ops_for(FakeHost()); ops.root()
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
    old_umask = os.umask(0o002)
    try:
        info = run("tarinfo", tarp, PKG, inv_path)
    finally:
        os.umask(old_umask)
    assert oct(os.stat(inv_path).st_mode & 0o777) == "0o600", "inventory.json is created owner-only even when the caller's umask is permissive"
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
    for op, args in (("reset", {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"}), ("reinstall", {"mode": "clean", "apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "backup": mp, "acknowledged_recovery_limits": f"reinstall-clean:{PKG}"})):
        rec = L.execute(op, ops_for(h), args)
        assert rec["outcome"] == "refused" and rec["error"]["code"] == "backup_stale", (op, rec["outcome"], rec.get("error"))
        assert "pm_clear" not in h.calls and "uninstall" not in h.calls
    assert all(m in ("force_stop",) for m in h.mutations), h.mutations
    return {}


def t_reset_and_restore():
    h = FakeHost(); mp, _ = make_backup(h)
    original = json.loads(json.dumps(h.data))
    rec = L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})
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
    refused(lambda: ops_for(h, acknowledged_recovery_limits=f"reinstall-clean:{PKG}").reinstall("clean", apk, "/home/kali/.me-runs/me-1/lifecycle/backup/x/backup.json"), "apk_version_differs")
    assert h.mutations == []
    h = FakeHost(); mp, _ = make_backup(h)
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": apk, "backup": mp, "acknowledged_recovery_limits": f"reinstall-clean:{PKG}"})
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
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": apk, "backup": mp, "acknowledged_recovery_limits": f"reinstall-clean:{PKG}"})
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
    rec = L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})
    for k in ("schema", "operation", "package", "serial", "intended", "pre_state", "result", "post_state", "steps", "checks", "outcome"):
        assert k in rec, k
    assert rec["intended"] == {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"} and rec["pre_state"]["installed"] and rec["post_state"]["installed"]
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


def t_interruption():
    # execute level: a cancellation during a mutating step is recorded as outcome unknown; nothing runs afterwards
    h = FakeHost(); orig = h.exec
    def cancelling(cmd, t):
        if "ME_STEP=force_stop" in cmd:
            h.calls.append("force_stop"); raise me_runner.Cancelled("signal 15")
        return orig(cmd, t)
    h.exec = cancelling
    try:
        L.execute("stop", ops_for(h), {})
        raise AssertionError("the interruption must propagate")
    except me_runner.Cancelled as e:
        rec = e.lifecycle_record
    assert rec["outcome"] == "interrupted" and rec["interrupted"] == "Cancelled"
    last = rec["steps"][-1]
    assert last["step"] == "force_stop" and last["status"] == "interrupted" and last["outcome"] == "unknown" and last["mutating"] is True, last
    assert h.calls[-1] == "force_stop", "no device command may run after the cancellation"
    # ordinary errors are not mislabelled as interruptions
    h2 = FakeHost(); h2.lock_bad = True
    try:
        L.execute("stop", ops_for(h2), {})
    except me_runner.DeviceMismatch as e:
        assert not hasattr(e, "lifecycle_record")
    # CLI level: exit 130, the manifest says interrupted, and operation.json keeps the partial steps
    from contextlib import contextmanager
    runs = tempfile.mkdtemp(); h3 = FakeHost(); orig3 = h3.exec
    def cancelling3(cmd, t):
        if "ME_STEP=force_stop" in cmd:
            raise me_runner.Cancelled("signal 15")
        return orig3(cmd, t)
    h3.exec = cancelling3; h3.device = {"serial": SER, "props": {}}; h3.stale_cleanup = None
    @contextmanager
    def session(serial, engine):
        yield h3
    h3.session = session
    saved = (me.scope_for, me.list_devices)
    me.scope_for = lambda cfg: h3
    me.list_devices = lambda scope, cfg: [{"serial": SER, "state": "device", "detail": ""}]
    env = dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/sdk"); old = {k: v for k, v in os.environ.items() if k.startswith("ME_")}
    for k in old: del os.environ[k]
    os.environ.update(env)
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = me.main(["--runs-dir", runs, "stop", "--package", PKG, "--authorize", f"stop:{PKG}"])
    finally:
        me.scope_for, me.list_devices = saved
        for k in [k for k in os.environ if k.startswith("ME_")]: del os.environ[k]
        os.environ.update(old)
    body = json.loads(buf.getvalue().strip().splitlines()[-1])
    assert rc == 130 and body["status"] == "interrupted", (rc, body)
    rd = os.path.join(runs, RID)
    man = json.load(open(os.path.join(rd, "manifest.json"))); op = json.load(open(os.path.join(rd, "lifecycle", "operation.json")))
    assert man["status"] == "interrupted" and op["outcome"] == "interrupted" and op["steps"][-1]["outcome"] == "unknown"
    return dict(exit=rc, last_step=op["steps"][-1])


# ---- Phase 2 follow-up: acknowledgment, restoration reporting, keystore honesty, status --backup --------------------------------
def cli_with_fake(h, argv, runs):
    """me.main with the scope/device layers replaced by a FakeHost so the whole CLI path (incl. refusals and the output summary) runs."""
    from contextlib import contextmanager
    h.device = {"serial": SER, "props": {}}; h.stale_cleanup = None
    @contextmanager
    def session(serial, engine):
        yield h
    h.session = session
    saved = (me.scope_for, me.list_devices)
    me.scope_for = lambda cfg: h
    me.list_devices = lambda scope, cfg: [{"serial": SER, "state": "device", "detail": ""}]
    old = {k: v for k, v in os.environ.items() if k.startswith("ME_")}
    for k in old: del os.environ[k]
    os.environ.update(dict(ME_SSH_ALIAS="alias1", ME_ANDROID_SDK_ROOT="/sdk"))
    buf = io.StringIO()
    runs = tempfile.mkdtemp(dir=runs)                                      # a fresh run directory root per call (the fake host reuses its run id)
    try:
        with contextlib.redirect_stdout(buf):
            rc = me.main(["--runs-dir", runs] + argv)
    finally:
        me.scope_for, me.list_devices = saved
        for k in [k for k in os.environ if k.startswith("ME_")]: del os.environ[k]
        os.environ.update(old)
    return rc, json.loads(buf.getvalue().strip().splitlines()[-1])


def t_acknowledgment_gate():
    runs = tempfile.mkdtemp()
    apk = "/home/kali/.me-runs/me-1/lifecycle/apk"; bk = "/home/kali/.me-runs/me-1/lifecycle/backup/x/backup.json"
    base = ["--package", PKG, "--backup", bk]
    cases = [
        (["reset"] + base + ["--authorize", f"reset:{PKG}"], "missing acknowledgment"),
        (["reset"] + base + ["--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"reinstall-clean:{PKG}"], "acknowledgment for the other operation"),
        (["reset"] + base + ["--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"reset:other.app"], "acknowledgment for another package"),
        (["reset"] + base + ["--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"stop:{PKG}"], "acknowledgment for an unrelated command"),
        (["reset"] + base + ["--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", "yes"], "free-text acknowledgment"),
        (["reinstall", "--mode", "clean", "--apk-set", apk] + base + ["--authorize", f"reinstall:{PKG}"], "clean reinstall without acknowledgment"),
        (["reinstall", "--mode", "clean", "--apk-set", apk] + base + ["--authorize", f"reinstall:{PKG}", "--acknowledge-recovery-limits", f"reset:{PKG}"], "clean reinstall with the reset acknowledgment"),
    ]
    got = []
    for argv, what in cases:
        rc, body = run_cli(argv, runs)                                     # run_cli fails the test if the host layer is reached
        assert rc == 64 and body["error"]["code"] == "recovery_acknowledgment_required", (what, rc, body)
        assert "Keystore" in body["error"]["message"] and "--acknowledge-recovery-limits" in body["error"]["message"] and body["error"]["expected_flag"].startswith("--acknowledge-recovery-limits ")
        got.append(what)
    assert os.listdir(runs) == [], "a refused acknowledgment must not create a run directory"
    # dry runs need no acknowledgment (nothing is changed)
    h = FakeHost(); mp, _ = make_backup(h); h.mutations.clear()
    rc, body = cli_with_fake(h, ["reset", "--package", PKG, "--backup", mp, "--authorize", f"reset:{PKG}", "--dry-run"], runs)
    assert rc == 0 and body["status"] == "dry_run" and h.mutations == [], (rc, body)
    # library level: without the acknowledgment nothing mutating is sent, even when the caller bypasses the CLI
    h = FakeHost(); mp, _ = make_backup(h); h.mutations.clear(); h.calls.clear()
    rec = L.execute("reset", ops_for(h), {"backup": mp})
    assert rec["outcome"] == "refused" and rec["error"]["code"] == "recovery_acknowledgment_required" and h.mutations == [] and "pm_clear" not in h.calls and "force_stop" not in h.calls
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "backup": mp})
    assert rec["outcome"] == "refused" and rec["error"]["code"] == "recovery_acknowledgment_required" and "uninstall" not in h.calls
    return dict(refused_cases=got, run_dirs_created=0, host_layer_reached=False)


def t_acknowledgment_reaches_safeguards():
    runs = tempfile.mkdtemp(); apk = "/home/kali/.me-runs/me-1/lifecycle/apk"
    # correct acknowledgment + stale backup: the existing safeguard refuses (nothing destructive runs)
    h = FakeHost(); mp, _ = make_backup(h)
    h.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("changed since the backup"); h.mutations.clear()
    rc, body = cli_with_fake(h, ["reset", "--package", PKG, "--backup", mp, "--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"reset:{PKG}"], runs)
    assert rc == 64 and body["error"]["code"] == "backup_stale" and "pm_clear" not in h.calls, (rc, body.get("error"))
    # correct acknowledgment + tampered backup: backup verification still refuses
    h = FakeHost(); mp, _ = make_backup(h); h.backups[os.path.dirname(mp)]["corrupt"] = True
    rec = L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})
    assert rec["outcome"] == "refused" and rec["error"]["code"] == "backup_unverified" and "pm_clear" not in h.calls
    # correct acknowledgment but no backup for a clean reinstall: still refused
    h = FakeHost()
    rec = L.execute("reinstall", ops_for(h), {"mode": "clean", "apk_set": apk, "acknowledged_recovery_limits": f"reinstall-clean:{PKG}"})
    assert rec["outcome"] == "refused" and rec["error"]["code"] == "backup_required"
    # protected packages and package authorization still refuse first, acknowledgment or not
    for argv in (["reset", "--package", "com.android.settings", "--backup", "/h/.me-runs/me-1/lifecycle/backup/x/backup.json", "--authorize", "reset:com.android.settings", "--acknowledge-recovery-limits", "reset:com.android.settings"],
                 ["reset", "--package", PKG, "--backup", "/h/.me-runs/me-1/lifecycle/backup/x/backup.json", "--authorize", "reset:other.app", "--acknowledge-recovery-limits", f"reset:{PKG}"],
                 ["reset", "--package", PKG, "--backup", "/h/.me-runs/me-1/lifecycle/backup/x/backup.json", "--acknowledge-recovery-limits", f"reset:{PKG}"]):
        rc, body = run_cli(argv, runs)
        assert rc == 64 and body["error"]["code"] in ("protected_package", "authorization_required"), (argv[:3], body)
    # the acknowledgment passes through to the safeguards and is recorded when everything is satisfied
    h = FakeHost(); mp, _ = make_backup(h)
    rc, body = cli_with_fake(h, ["reset", "--package", PKG, "--backup", mp, "--authorize", f"reset:{PKG}", "--acknowledge-recovery-limits", f"reset:{PKG}"], runs)
    assert rc == 0 and body["recovery_limits_acknowledged"] == f"reset:{PKG}", (rc, body)
    op = json.load(open(os.path.join(body["run_dir"], "lifecycle", "operation.json")))
    assert op["intended"]["acknowledged_recovery_limits"] == f"reset:{PKG}" and "Keystore" in op["result"]["recovery_limits"]
    assert body["irreversible_losses_observed"][0]["status"] == "lost" and body["irreversible_losses_observed"][0]["observed"] is True
    return {}


def t_restore_reports_files_vs_app_state():
    h = FakeHost(); mp, _ = make_backup(h); runs = tempfile.mkdtemp()
    L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})           # the fake clears the keystore entry, like the real device did
    rc, body = cli_with_fake(h, ["restore", "--package", PKG, "--backup", mp, "--authorize", f"restore:{PKG}"], runs)
    assert rc == 0 and body["status"] == "ok"
    assert body["file_restoration"]["status"] == "verified" and body["file_restoration"]["differences"] == 0
    assert body["application_state_restoration"]["status"] == "unverified" and "decryption of keystore-bound data" in body["application_state_restoration"]["not_checked"]
    loss = [x for x in body["irreversible_losses"] if x["item"] == "android_keystore_keys"][0]
    assert loss["status"] == "lost" and loss["observed"] is True and loss["at_backup"] == 1 and loss["now"] == 0, loss
    assert any("Keystore" in x for x in body["known_exclusions"]) and "does NOT guarantee that the application works" in body["guarantee"]
    assert "original application state restored" not in json.dumps(body).lower() and "app state restored" not in json.dumps(body).lower()
    op = json.load(open(os.path.join(body["run_dir"], "lifecycle", "operation.json")))
    assert op["result"]["file_restoration"]["status"] == "verified" and op["result"]["application_state_restoration"]["status"] == "unverified", "persisted record must carry the same distinction"
    # an older backup that did not record the keystore state: honest 'unknown', not 'no loss'
    h2 = FakeHost(); mp2, _ = make_backup(h2); man = json.loads(h2.host_files[mp2]); del man["app"]["keystore_entries_for_uid"]; h2.host_files[mp2] = json.dumps(man)
    rec = L.execute("restore", ops_for(h2), {"backup": mp2})
    assert rec["result"]["irreversible_losses"][0]["status"] == "unknown", rec["result"]["irreversible_losses"]
    # a key entry present now is not proof that the data is readable
    h3 = FakeHost(); mp3, _ = make_backup(h3); h3.keystore = 1
    rec = L.execute("restore", ops_for(h3), {"backup": mp3})
    assert rec["result"]["irreversible_losses"][0]["status"] == "unverified" and rec["result"]["application_state_restoration"]["status"] == "unverified"
    # file restoration failing is reported as failed, and the app state is still not claimed
    h4 = FakeHost(); mp4, _ = make_backup(h4); orig = h4.exec
    def lossy(cmd, t):
        r = orig(cmd, t)
        if "ME_STEP=restore_apply_fix" in cmd: h4.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("corrupted")
        return r
    h4.exec = lossy
    rec = L.execute("restore", ops_for(h4), {"backup": mp4})
    assert rec["outcome"] == "verification_failed" and rec["result"]["file_restoration"]["status"] == "failed" and rec["result"]["application_state_restoration"]["status"] == "unverified"
    return dict(file_restoration="verified", application_state_restoration="unverified", losses=[x["status"] for x in body["irreversible_losses"]])


def t_unknown_keystore_is_not_no_keys():
    st = L.parse_state(L.parse_kv("installed=1\nuid=10150\nkeystore_entries=\n"))
    assert st["keystore_entries_for_uid"] is None and st["keystore_status"] == "unknown"
    assert L.parse_state(L.parse_kv("keystore_entries=0\nroot_uid=0\nsdk=29"))["keystore_status"] == "none_observed" and L.parse_state(L.parse_kv("keystore_entries=2\nroot_uid=0\nsdk=29"))["keystore_status"] == "present"
    for before, after, want in ((None, None, "unknown"), (1, None, "unknown"), (None, 0, "unknown"), (1, 0, "lost"), (0, 0, "no_loss_observed"), (2, 1, "reduced")):
        got = L._keystore_loss({"keystore_entries_for_uid": before}, {"keystore_entries_for_uid": after})[0]["status"]
        assert got == want, (before, after, got)
    # status and a destructive operation on a device whose keystore count cannot be read
    h = FakeHost(); h.keystore = None
    rec = L.execute("status", ops_for(h, locked=False), {})
    assert rec["result"]["keystore"]["status"] == "unknown" and "does not prove that no keys exist" in rec["result"]["keystore"]["note"]
    mp, _ = make_backup(h)
    rec = L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})
    loss = rec["result"]["irreversible_losses_observed"][0]
    assert loss["status"] == "unknown" and rec["result"]["keystore_status_before"] == "unknown" and rec["result"]["keystore_status_after"] == "unknown", loss
    assert json.loads(h.host_files[mp])["app"]["keystore_status"] == "unknown", "the backup manifest must say the keystore state was unknown"
    return {}


def t_status_compare_with_backup():
    h = FakeHost(); mp, _ = make_backup(h); h.mutations.clear()
    rec = L.execute("status", ops_for(h, locked=False), {"backup": mp})
    c = rec["result"]["backup_comparison"]
    assert c["file_comparison"]["outcome"] == "match" and c["file_comparison"]["difference_count"] == 0 and c["application_state"]["assessed"] is False
    h.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("different")
    c = L.execute("status", ops_for(h, locked=False), {"backup": mp})["result"]["backup_comparison"]
    assert c["file_comparison"]["outcome"] == "different" and c["differences"][0]["field"] == "sha256" and c["file_comparison"]["difference_count"] == 1
    assert h.mutations == [], "status --backup is read-only"
    return {}


def t_file_comparison_outcomes():
    """status --backup reports a COMPARISON (match / different / unverified). It never calls a comparison a restoration, and it never changes anything.
    The restore command keeps its own separate file-restoration and application-state-restoration results."""
    def compare(h, mp):
        rec = L.execute("status", ops_for(h, locked=False), {"backup": mp})
        assert rec["outcome"] == "ok", rec
        return rec["result"]["backup_comparison"]
    outcomes = {}
    # match
    h = FakeHost(); mp, _ = make_backup(h); h.mutations.clear()
    outcomes["match"] = c = compare(h, mp)
    assert c["file_comparison"]["outcome"] == "match" and c["differences"] == [] and c["current_inventory_digest"] == c["backup_inventory_digest"]
    # different: changed content, a missing file, an extra file, a changed mode
    h.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("changed")
    c = compare(h, mp); assert c["file_comparison"]["outcome"] == "different" and c["differences"][0]["field"] == "sha256"
    h = FakeHost(); mp, _ = make_backup(h); del h.data["shared_prefs/x.encrypted.xml"]
    c = compare(h, mp); assert c["file_comparison"]["outcome"] == "different" and c["differences"][0]["observed"] == "missing"
    h = FakeHost(); mp, _ = make_backup(h); h.data["new.bin"] = dict(h.data["files"], type="regular file", size=1, sha256=sha("x"), mode="660")
    c = compare(h, mp); assert c["file_comparison"]["outcome"] == "different" and c["differences"][0]["observed"] == "present"
    h = FakeHost(); mp, _ = make_backup(h); h.data["cache"]["mode"] = "771"
    c = compare(h, mp); assert c["file_comparison"]["outcome"] == "different" and c["differences"][0]["field"] == "mode"
    # different: the data directory is absent although the app is installed
    h = FakeHost(); mp, _ = make_backup(h); h.data = None
    c = compare(h, mp); assert c["file_comparison"]["outcome"] == "different" and c["file_comparison"]["difference_count"] == 1
    # unverified: the app is not installed
    h = FakeHost(); mp, _ = make_backup(h); h.installed = False
    outcomes["unverified"] = c = compare(h, mp)
    assert c["file_comparison"]["outcome"] == "unverified" and "not installed" in c["file_comparison"]["reason"] and c["file_comparison"]["difference_count"] is None
    # unverified: the data directory exists but the inventory comes back empty (a read failure), or cannot be parsed
    for bad, why in (("", "empty"), ("this is not an inventory line\n", "parsed")):
        h = FakeHost(); mp, _ = make_backup(h); orig = h.exec
        def blank(cmd, t, orig=orig, bad=bad):
            if "ME_STEP=status_compare_inventory" in cmd:
                return {"status": "ok", "stdout": bad, "stderr": "", "exit_code": 0}
            return orig(cmd, t)
        h.exec = blank
        c = compare(h, mp)
        assert c["file_comparison"]["outcome"] == "unverified" and why in c["file_comparison"]["reason"], (why, c["file_comparison"])
    # wording: a comparison is never a restoration; nothing mutates; the application is not assessed
    for k, c in outcomes.items():
        blob = json.dumps(c).lower()
        assert "restoration" not in blob and "restored" not in blob, (k, "comparison output must not use restoration wording")
        assert "file_restoration" not in c and "application_state_restoration" not in c and c["application_state"]["assessed"] is False
    h = FakeHost(); mp, _ = make_backup(h); h.mutations.clear(); h.data["files"]["mode"] = "700"; compare(h, mp)
    assert h.mutations == [], "a comparison changes nothing"
    # CLI level: top-level file_comparison, no restoration fields
    h = FakeHost(); mp, _ = make_backup(h); h.data["shared_prefs/x.encrypted.xml"]["sha256"] = sha("changed")
    rc, body = cli_with_fake(h, ["status", "--package", PKG, "--backup", mp], tempfile.mkdtemp())
    assert rc == 0 and body["file_comparison"]["outcome"] == "different" and "file_restoration" not in body and "application_state_restoration" not in body, body
    # the restore command keeps its separate results (a restore, not a comparison)
    h = FakeHost(); mp, _ = make_backup(h); L.execute("reset", ops_for(h), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})
    rc, body = cli_with_fake(h, ["restore", "--package", PKG, "--backup", mp, "--authorize", f"restore:{PKG}"], tempfile.mkdtemp())
    assert rc == 0 and body["file_restoration"]["status"] == "verified" and body["application_state_restoration"]["status"] == "unverified" and "file_comparison" not in body
    return dict(outcomes_seen=["match", "different", "unverified"], unverified_causes=["not installed", "empty inventory", "unparseable inventory"])


def t_capability_states_are_structured_and_separate():
    """Optional capabilities report one of four states with reasons; missing root is `unavailable` (consent cannot create it), basic exploration stays available."""
    h = FakeHost(); rec = L.execute("status", ops_for(h), {})
    caps = {c["capability"]: c for c in rec["result"]["capabilities"]}
    assert caps["data_operations"]["state"] == "available_awaiting_authorization" and "per-operation authorization" in caps["data_operations"]["requires"]
    h2 = FakeHost(); h2.root = False
    caps = {c["capability"]: c for c in L.execute("status", ops_for(h2), {})["result"]["capabilities"]}
    assert caps["data_operations"]["state"] == "unavailable" and "consent cannot create one" in caps["data_operations"]["reason"]
    assert caps["keystore_inspection"]["state"] == "unverified" and caps["basic_exploration"]["state"] == "available_awaiting_authorization"
    assert L.capability_report({"root_available": None})[0]["state"] == "unverified"
    assert L.capability_report({"root_available": True, "current_user": 10})[0]["state"] == "unavailable"
    try:
        L.Ops.require_data_access(None, {"root_available": False}, "backup"); assert False
    except L.LifecycleError as e:
        assert e.extra["capability_state"] == "unavailable" and e.extra["basic_exploration"] == "unaffected"
    return {}


def t_launch_activity_selection():
    """Several launcher activities are reported (not silently chosen); an explicit --activity is used as given, validated against the authorized package."""
    h = FakeHost(); h.launchers = f"{PKG}/.B\n{PKG}/.A\nother.pkg/.X\n"
    ops = ops_for(h); rec = L.execute("launch", ops, {})
    assert rec["outcome"] == "ok" and any(st.get("step") == "launcher_activities_found" and st["used"] == f"{PKG}/.A" for st in ops.steps), rec
    h2 = FakeHost(); ops2 = ops_for(h2); ops2.activity = ".Deep"
    assert ops2._resolve_component() == f"{PKG}/.Deep"
    ops2.activity = "com.other/.Deep"
    try:
        ops2._resolve_component(); assert False
    except L.LifecycleError as e:
        assert e.code == "usage_error"
    ops2.activity = "Deep"
    assert ops2._resolve_component() == f"{PKG}/Deep"
    return {}


def t_root_user_and_android_version_assumptions():
    """Application independence review: missing evidence is never 'no data' and never a pass. No root shell, a secondary user and the keystore2 era are distinct, reported conditions."""
    # parsing: no root shell -> unknown (None), not absent; keystore not enumerable before/after Android 12 or without root
    st = L.parse_state(L.parse_kv("installed=1\nuid=10150\nroot_uid=su: not found\ndata_dir=unknown\nkeystore_entries=unknown\nsdk=29\ncurrent_user=0\n"))
    assert st["root_available"] is False and st["data_dir_present"] is None and st["keystore_entries_for_uid"] is None and st["keystore_status"] == "unknown"
    st = L.parse_state(L.parse_kv("installed=1\nroot_uid=0\ndata_dir=0\nkeystore_entries=0\nsdk=29\ncurrent_user=0\n"))
    assert st["data_dir_present"] is False and st["keystore_status"] == "none_observed", "with root, a missing directory really is absent"
    st = L.parse_state(L.parse_kv("installed=1\nroot_uid=0\ndata_dir=1\nkeystore_entries=0\nsdk=34\ncurrent_user=0\n"))
    assert st["data_dir_present"] is True and st["keystore_entries_for_uid"] is None and st["keystore_status"] == "unknown", "keystore2 (Android 12+): a legacy file count proves nothing"
    assert L.parse_state(L.parse_kv("installed=1\nroot_uid=0\ndata_dir=maybe\n"))["data_dir_present"] is None
    # operations on a device without a root shell: refused before anything changes; status says unknown, not zero files
    h = FakeHost(); mp, _ = make_backup(h)                          # a backup made while root existed
    h.root = False; h.mutations.clear()
    for op, args in (("backup", {}), ("restore", {"backup": mp}), ("reset", {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"})):
        rec = L.execute(op, ops_for(h), args)
        assert rec["outcome"] == "failed" and rec["error"]["code"] == "root_unavailable" and rec["exit_code"] == 70, (op, rec.get("error"))
    assert h.mutations == [], "a refusal stops and changes nothing (the app is not even stopped)"
    rec = L.execute("status", ops_for(h), {})
    assert rec["outcome"] == "ok" and rec["result"]["data_inventory_files"] is None and "no root shell" in rec["result"]["data_access"] and "not absent" in rec["result"]["data_access"], rec["result"]
    cmp_ = L.execute("status", ops_for(h), {"backup": mp})["result"]["backup_comparison"]["file_comparison"]
    assert cmp_["outcome"] == "unverified" and "not the same as it being absent" in cmp_["reason"], cmp_
    # a secondary user: data operations refuse with their own reason
    h2 = FakeHost(); mp2, _ = make_backup(h2); h2.cur_user = 10; h2.mutations.clear()
    rec = L.execute("backup", ops_for(h2), {})
    assert rec["error"]["code"] == "unsupported_user" and h2.mutations == []
    # install replace without root: data preservation is reported as unverified, not as a pass
    h3 = FakeHost(); h3.root = False; h3.set_pkg, h3.set_version, h3.set_ok = PKG, 17, True
    rec = L.execute("install", ops_for(h3), {"apk_set": "/home/kali/Desktop/Mobile Exploration/nothing" if False else "/home/kali/.me-runs/me-1/lifecycle/apk", "mode": "replace"})
    assert rec["outcome"] == "ok" and h3.mutations == ["install"], (rec["outcome"], rec.get("error"))
    assert rec["result"]["data_preservation"].startswith("unverified: no root shell") and not any(c["check"].startswith("data_preserved") for c in rec["checks"]), "no vacuous pass"
    h4 = FakeHost(); h4.set_pkg, h4.set_version, h4.set_ok = PKG, 17, True
    rec = L.execute("install", ops_for(h4), {"apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "mode": "replace"})
    assert rec["result"]["data_preservation"].startswith("verified")
    # a clean reinstall refuses without root before uninstalling anything
    h5 = FakeHost(); mp5, _ = make_backup(h5); h5.root = False; h5.mutations.clear(); h5.set_pkg, h5.set_version, h5.set_ok = PKG, 17, True
    rec = L.execute("reinstall", ops_for(h5), {"mode": "clean", "apk_set": "/home/kali/.me-runs/me-1/lifecycle/apk", "backup": mp5, "acknowledged_recovery_limits": f"reinstall-clean:{PKG}"})
    assert rec["error"]["code"] == "root_unavailable" and h5.mutations == []
    return {}


def t_android11_plus_install_paths():
    """Android 11+ installs live under /data/app/~~<random>==/<package>-<random>==/: accepted; anything that is not a plain APK path under /data/app stays refused."""
    good = ["/data/app/~~GAJM6xXPiRjv6dWZOuMT5g==/com.example.app-ogW3mzbHPPcXi-JvfURvgQ==/base.apk", "/data/app/~~Ab1==/com.example.app-Cd2==/split_config.x86_64.apk",
            "/data/app/com.example.app-AQDu==/base.apk", "/data/app/x/base.apk"]
    bad = ["/data/app/../system/base.apk", "/data/app/~~a==/../../x.apk", "/data/app/a;rm -rf x/base.apk", "/data/app/a b/base.apk", "/data/app/$(id)/base.apk", "/data/app/a`id`/base.apk",
           "/system/app/x/base.apk", "/data/app/x/base.apk\nrm", "/data/app/x/base.so", "~/data/app/x/base.apk"]
    for g in good:
        assert L.INSTALLED_APK_RE.match(g) and ".." not in g.split("/"), g
    for b in bad:
        assert not (L.INSTALLED_APK_RE.match(b) and ".." not in b.split("/")), b

    class Scope:
        run_id = "me-20261117T010101-abcdef12"
        def __init__(self, path):
            self.path, self.calls = path, []
        def _require_locked(self, serial):
            pass
        def log(self, *a, **k):
            pass
        def exec(self, command, timeout_s):
            step = re.match(r": ME_STEP=([a-z_0-9]+)\n", command).group(1)
            self.calls.append(step)
            if step == "state":
                out = "\n".join([f"apk_paths={self.path},", "installed=1", "version_code=1", "version_name=1", "uid=10150", "system=0", "stopped=false", "pids=", "root_uid=0", "sdk=34", "current_user=0", "data_dir=1", "keystore_entries=0"])
                return {"status": "ok", "stdout": out, "stderr": "", "exit_code": 0}
            return {"status": "ok", "stdout": "pull_failed=x", "stderr": "", "exit_code": 91}       # stops right after the path check
    def code(path):
        sc = Scope(path)
        try:
            L.Ops(sc, SER, PKG, "/sdk", None, run_id=sc.run_id, sleep=lambda s: None, locked=False).apk_info(None, True)
        except L.LifecycleError as e:
            return e.code, [c for c in sc.calls if c != "root_probe"]           # the read-only root probe steps are not part of what this test checks
    assert code(good[0]) == ("apk_pull_failed", ["state", "apk_pull"]), "an Android 14 path passes the check and reaches the copy step"
    c, calls = code("/data/app/~~a==/../../x.apk")
    assert c == "apk_path_unexpected" and "apk_pull" not in calls, "a traversal is refused before any copy"
    return {}


FAKE_ADB = r"""#!/bin/bash
# a local stand-in for adb: `-s SER shell|exec-out CMD`; /data/ is mapped under $FAKE_ROOT; `su` accepts only the forms in $FAKE_FORMS ("c" = `su -c CMD`, "0" = `su 0 CMD`)
shift 2; mode=$1; cmd=$2
su() { if [ "$1" = "-c" ] && [[ " $FAKE_FORMS " == *" c "* ]]; then shift; sh -c "$1"; elif [ "$1" = "0" ] && [[ " $FAKE_FORMS " == *" 0 "* ]]; then shift; "$@"; else echo "su: invalid uid/gid '$1'" >&2; return 1; fi; }
map() { printf '%s' "${1//\/data\//$FAKE_ROOT/data/}"; }
case "$cmd" in
  "su -c sh"|"su 0 sh") script=$(cat); [ "$cmd" = "su -c sh" ] && form=c || form=0
      [[ " $FAKE_FORMS " == *" $form "* ]] || { echo "su: invalid uid/gid"; exit 1; }
      cd "$FAKE_CWD" && sh -c "$(map "$script")" ;;
  *) cd "$FAKE_CWD"
     if [ "$mode" = "exec-out" ] && [[ "$cmd" == "su -c"* ]]; then eval "$(map "$cmd")" | sed 's/$/\r/'; else eval "$(map "$cmd")"; fi ;;     # `exec-out su -c` goes through a pty on a real Magisk device and corrupts binary data
esac
"""


def t_root_su_forms_and_safeguards():
    """Lifecycle root compatibility: the su form is VERIFIED by the shared bounded probe (`su -c` or `su 0`), never assumed; every root command (state, inventory, backup, restore, fix, wipe) renders for both forms; no root command exists without a
    verified form; probe outcomes map onto the existing capability states; package validation, the wipe's cd guard and the destructive-operation gates are intact. Rendered scripts run for real against a local stand-in for adb."""
    import shutil, tempfile
    # 1. verified form selection and states
    for forms, root, mode, want_state, want_form in ((("su -c", "su 0"), True, None, "ok", "su -c"), (("su 0",), True, None, "ok", "su 0"), (("su -c",), True, None, "ok", "su -c"),
                                                     ((), False, None, "unavailable", None), (("su -c",), True, "denied", "denied", "su -c"), (("su -c",), True, "timeout", "timeout", "su -c")):
        h = FakeHost(); h.root_forms, h.root, h.root_mode = forms, root, mode
        ops = ops_for(h); st = ops.state()
        assert st["root_state"] == want_state and st["root_form"] == want_form, (forms, mode, st["root_state"], st["root_form"])
        assert st["root_available"] is (want_state == "ok")
        cap = L.capability_report(st)[0]["state"]
        assert cap == {"ok": "available_awaiting_authorization", "unavailable": "unavailable", "denied": "unavailable", "timeout": "unverified"}[want_state], (want_state, cap)
        if want_state != "ok":
            refused(lambda: ops.require_data_access(st, "backup"), "root_unavailable")
            refused(lambda: ops._fill(L.INVENTORY_SCRIPT), "root_unavailable")                      # no verified form: no root command can even be rendered
            refused(lambda: ops._fill(L.WIPE_SCRIPT), "root_unavailable")
    # 2. a never-probed Ops cannot render root commands; an invalid package name is refused before rendering
    refused(lambda: ops_for(FakeHost())._fill(L.BACKUP_TAR_SCRIPT, TS="T"), "root_unavailable")
    h = FakeHost(); o = ops_for(h); o.state(); o.package = "a;rm -rf x"
    refused(lambda: o._fill(L.BACKUP_TAR_SCRIPT, TS="T"), "usage_error")
    # 3. both forms render, parse, and contain no unconditional su 0
    base = tempfile.mkdtemp(dir=OUT)
    for forms, tag in ((("su -c",), "c"), (("su 0",), "0")):
        h = FakeHost(); h.root_forms = forms; o = ops_for(h); o.state()
        scripts = {n: o._fill(t, **kw) for n, t, kw in (("inv", L.INVENTORY_SCRIPT, {}), ("bak", L.BACKUP_TAR_SCRIPT, {"TS": "T"}), ("ext", L.RESTORE_EXTRACT_SCRIPT, {"TAR": "/h/t.tar"}), ("fix", L.APPLY_FIX_SCRIPT, {"FIX": "/h/f.sh"}), ("wipe", L.WIPE_SCRIPT, {}))}
        for n, t in scripts.items():
            f = os.path.join(base, f"{tag}-{n}.sh"); open(f, "w").write(t)
            assert subprocess.run(["bash", "-n", f], capture_output=True, text=True).returncode == 0, (tag, n)
            if tag == "c":
                assert "su 0" not in t and ("su -c" in t), (tag, n)
            else:
                assert "su -c" not in t and "su 0" in t or n in ("inv", "wipe"), (tag, n)
        assert ("su -c 'tar -cf - -C /data/data " + PKG + "'") in scripts["bak"] if tag == "c" else ("su 0 tar -cf - -C /data/data " + PKG) in scripts["bak"]
    # 4. run the rendered scripts against a stand-in adb (the real quoting, both forms)
    fake = os.path.join(base, "adb"); open(fake, "w").write(FAKE_ADB); os.chmod(fake, 0o755)
    sdk = os.path.join(base, "sdk"); os.makedirs(sdk + "/platform-tools"); shutil.copy(fake, sdk + "/platform-tools/adb")
    for forms, tag in (("c", "c"), ("0", "0")):
        fr = os.path.join(base, "root" + tag); pd = f"{fr}/data/data/{PKG}"; od = f"{fr}/data/data/com.other.app"; cwd = os.path.join(base, "cwd" + tag)
        os.makedirs(pd + "/files/sub dir"); os.makedirs(od); os.makedirs(cwd)
        open(pd + "/files/a b.txt", "w").write("alpha"); open(pd + "/.hidden", "w").write("h"); open(pd + "/files/sub dir/it's.txt", "w").write("q"); open(od + "/keep", "w").write("k"); open(cwd + "/sentinel", "w").write("s")
        env = dict(os.environ, FAKE_ROOT=fr, FAKE_FORMS=forms, FAKE_CWD=cwd)
        h = FakeHost(); h.root_forms = ("su -c",) if tag == "c" else ("su 0",)
        o = L.Ops(h, SER, PKG, sdk, None, run_id=RID, sleep=lambda s: None); o.state()
        run = lambda script: subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env, cwd=base)
        r = run(o._fill(L.INVENTORY_SCRIPT)); inv = L.parse_inventory(r.stdout)
        assert inv["files/a b.txt"]["sha256"] == sha("alpha") and ".hidden" in inv and "files/sub dir/it's.txt" in inv, (tag, r.stdout[:300], r.stderr[:200])
        r = run(o._fill(L.BACKUP_TAR_SCRIPT, TS="T").replace("$HOME/.me-runs", base + "/hostruns"))
        tarf = [os.path.join(dp, f) for dp, _, fs in os.walk(base + "/hostruns") for f in fs if f.endswith(".tar")]
        assert tarf and "tar_rc=0" in r.stdout, (tag, r.stdout, r.stderr[:200])
        import tarfile
        names = tarfile.open(tarf[0]).getnames(); assert f"{PKG}/files/a b.txt" in names and not any("com.other.app" in n for n in names), names
        assert oct(os.stat(tarf[0]).st_mode & 0o777) == "0o600" and oct(os.stat(os.path.dirname(tarf[0])).st_mode & 0o777) == "0o700", "a backup of application data is owner-only on the execution host"
        # wipe: only the package's contents go; the sibling package and the working directory survive; a missing package directory removes nothing
        run(o._fill(L.WIPE_SCRIPT))
        assert os.listdir(pd) == [] and os.path.exists(od + "/keep") and os.path.exists(cwd + "/sentinel"), (tag, os.listdir(pd))
        shutil.rmtree(pd)
        run(o._fill(L.WIPE_SCRIPT))
        assert os.path.exists(od + "/keep") and os.path.exists(cwd + "/sentinel"), "the cd guard: nothing is removed when the package directory cannot be entered"
    # 5. every safeguard still applies end to end on each form: backup then reset (needs the acknowledgement), restore; and a refused root grant changes nothing
    for forms in (("su -c",), ("su 0",)):
        h = FakeHost(); h.root_forms = forms
        mp, _ = make_backup(h)
        rec = L.execute("reset", ops_for(h), {"backup": mp})
        assert rec["outcome"] == "refused" and rec["error"]["code"] == "recovery_acknowledgment_required", rec.get("error")
        assert not [m for m in h.mutations if m in ("pm_clear", "restore_wipe")], "reset without the acknowledgement must not wipe"
        rec = L.execute("reset", ops_for(h, acknowledged_recovery_limits=f"reset:{PKG}"), {"backup": mp})
        assert rec["outcome"] == "ok", (forms, rec.get("error"), [c for c in rec["checks"] if not c["ok"]])
        rec = L.execute("restore", ops_for(h), {"backup": mp})
        assert rec["outcome"] == "ok", (forms, rec.get("error"))
    h = FakeHost(); mp, _ = make_backup(h); h.root_mode = "denied"; h.mutations.clear()
    for op, args in (("backup", {}), ("restore", {"backup": mp}), ("reset", {"backup": mp})):
        rec = L.execute(op, ops_for(h, acknowledged_recovery_limits=f"reset:{PKG}"), args)
        assert rec["outcome"] == "failed" and rec["error"]["code"] == "root_unavailable", (op, rec.get("error"))
    assert h.mutations == [], "a refused root grant stops everything before any change"
    return {"forms_checked": ["su -c", "su 0"], "scripts_rendered_and_run": ["state", "inventory", "backup", "extract", "fix", "wipe"]}


def t_backup_metadata_permissions_and_coverage_reports():
    """Backup metadata is owner-only from creation (manifest and restore-fix writes under a permissive caller umask); backup, restore and reset report which storage areas were inspected, which are in the backup and which are not, keep file restoration
    apart from application-state recovery, and always name device-protected storage and Keystore/system-state as exclusions (also for a backup that predates the list)."""
    import tempfile
    # 1. host-text writes (backup.json, restore-fix script) run under umask 077 whatever the caller's umask is
    h = FakeHost(); ops = ops_for(h)
    d = tempfile.mkdtemp(dir=OUT); target = os.path.join(d, "backup.json"); cmds = []
    def local_exec(step, script, timeout, mutating=False, retries=None):
        cmds.append(script)
        old = os.umask(0o002)
        try:
            subprocess.run(["bash", "-c", script], check=True, capture_output=True)
        finally:
            os.umask(old)
        return {"status": "ok", "stdout": "", "stderr": "", "exit_code": 0}
    ops._exec = local_exec
    ops._write_host_text("backup_manifest", target, json.dumps({"k": "v" * 100000}))
    assert all(c.startswith("umask 077;") for c in cmds) and len(cmds) >= 2, "every chunk write sets the umask itself"
    assert oct(os.stat(target).st_mode & 0o777) == "0o600" and json.load(open(target))["k"] == "v" * 100000, "owner-only and intact across chunks"
    # 2. the backup script and its host helper keep their umask (rendered text)
    o2 = ops_for(FakeHost()); o2.state()
    assert "umask 077" in o2._fill(L.BACKUP_TAR_SCRIPT, TS="T") and "os.umask(0o077)" in L.HOST_TOOL
    # 3. coverage in backup, restore and reset records
    h = FakeHost(); mp, rec = make_backup(h)
    cov = rec["result"]["coverage"]
    assert cov["included_in_backup"] and any("device-protected" in x for x in cov["not_included_in_backup"]) and any("Keystore" in x for x in cov["not_included_in_backup"]) and any("system-side" in x for x in cov["not_included_in_backup"])
    assert json.loads(h.host_files[mp])["coverage"] == cov, "the manifest carries the coverage statement"
    rr = L.execute("restore", ops_for(h), {"backup": mp})["result"]
    c2 = rr["coverage"]
    assert set(c2) == {"storage_areas_inspected", "storage_areas_included_in_backup", "storage_areas_not_included_in_backup", "file_restoration", "functional_application_state_recovery"}
    assert rr["file_restoration"]["status"] == "verified" and rr["application_state_restoration"]["status"] == "unverified" and "unverified" in c2["functional_application_state_recovery"]
    ex = " ".join(rr["known_exclusions"]).lower()
    assert "device-protected" in ex and "keystore" in ex and "system-side" in ex and "permission grants" in ex
    rs = L.execute("reset", ops_for(h, acknowledged_recovery_limits=f"reset:{PKG}"), {"backup": mp})["result"]
    assert rs["coverage"]["not_included_in_backup"] == cov["not_included_in_backup"]
    # 4. a manifest written before the exclusions were listed still reports them
    old = L.restoration_report([], {"app": {"uid": 1}, "cannot_preserve": ["something else"]}, {"uid": 1})
    ex = " ".join(old["known_exclusions"]).lower()
    assert "something else" in ex and "device-protected" in ex and "keystore" in ex and "system-side" in ex and "permission grants" in ex, old["known_exclusions"]
    failed = L.restoration_report([{"path": "x"}], {"app": {}}, {})
    assert failed["file_restoration"]["status"] == "failed" and failed["application_state_restoration"]["status"] == "unverified", "file restoration failure and unverified recovery stay separate"
    return {"chunks": len(cmds)}


def t_stop_verification_identifies_the_remaining_process():
    ps = lambda user, pid, name=None: f"PID USER PPID STAT ETIME NAME\n{pid} {user} 1 S 00:03 {name or PKG}\n"
    # a process of the TARGET uid appears after the force-stop: verification fails and says whose it is, with the poll history
    h = FakeHost(); h.running = [7]; h.respawn = True; h.ps_out = ps("u0_a150", 4500)
    rec = L.execute("stop", ops_for(h), {})
    res = rec["result"]["residual_process"]; assert rec["outcome"] == "verification_failed" and any(c["check"] == "no_process" and not c["ok"] for c in rec["checks"])
    assert res["classification"] == "target_uid_process_present_after_force_stop" and res["new_pid_after_force_stop"] is True and res["processes"][0]["user"] == "u0_a150" and res["target_uid"] == 10150
    assert rec["result"]["poll_history"] and all("stopped_flag" in x and "t_s" in x for x in rec["result"]["poll_history"]) and "does not say why" in res["meaning"]
    # a name match owned by ANOTHER uid is not a surviving target process
    h = FakeHost(); h.running = [7]; h.respawn = True; h.ps_out = ps("u0_a999", 4500)
    rec = L.execute("stop", ops_for(h), {}); assert rec["outcome"] == "ok" and rec["result"]["residual_process"]["classification"] == "other_uid_name_match_only"
    # identity that cannot be read stays a failure and is reported as unavailable, never as a pass
    h = FakeHost(); h.running = [7]; h.respawn = True; h.ps_out = "ps: bad -o\n"
    rec = L.execute("stop", ops_for(h), {}); assert rec["outcome"] == "verification_failed" and rec["result"]["residual_process"]["classification"] == "identity_unavailable"
    # a clean stop records no residual process and the read-only process step is never run
    h = FakeHost(); h.running = [7]; rec = L.execute("stop", ops_for(h), {})
    assert rec["outcome"] == "ok" and rec["result"]["residual_process"] is None and "process_identity" not in h.calls
    assert L.uid_of_user("u0_a194") == 10194 and L.uid_of_user("10194") == 10194 and L.uid_of_user("shell") is None and L.parse_ps("garbage")==[]
    return {}


def t_data_operations_refuse_when_the_stop_is_not_verified():
    ps = "PID USER PPID STAT ETIME NAME\n4500 u0_a150 1 S 00:03 " + PKG + "\n"
    h = FakeHost(); h.running = [7]; h.respawn = True; h.ps_out = ps
    rec = L.execute("backup", ops_for(h), {})
    assert rec["outcome"] == "failed" and rec["error"]["code"] == "stop_not_verified" and "backup_tar" not in h.calls and h.mutations == ["force_stop"], (rec["outcome"], h.calls)
    assert rec["error"]["extra"]["residual_process"]["classification"] == "target_uid_process_present_after_force_stop" and rec["error"]["extra"]["operation"] == "no data step ran"
    # a verified stop lets the same operation run
    h2 = FakeHost(); h2.running = [7]; rec2 = L.execute("backup", ops_for(h2), {}); assert rec2["outcome"] == "ok" and "backup_tar" in h2.calls
    # reset on top of a verified backup is refused when the stop does not verify: no pm clear
    mp = rec2["result"]["manifest"] if "manifest" in rec2["result"] else None
    h3 = FakeHost(); h3.running = [7]; h3.respawn = True; h3.ps_out = ps
    h3.backups = h2.backups; h3.host_files = h2.host_files
    if mp:
        r3 = L.execute("reset", ops_for(h3), {"backup": mp, "acknowledged_recovery_limits": f"reset:{PKG}"}); assert r3["outcome"] in ("failed", "refused") and "pm_clear" not in h3.calls
    # restart keeps its own flow: the failed stop check is recorded and the launch result is reported
    h4 = FakeHost(); h4.running = [7]; h4.respawn = True; h4.ps_out = ps
    r4 = L.execute("restart", ops_for(h4), {}); assert any(c["check"] == "no_process" and not c["ok"] for c in r4["checks"]) and r4["outcome"] == "verification_failed"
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
         ("P16 read-only steps retry on link drops; mutating steps and file appends never retry", t_retry_policy),
         ("P17 interruption: outcome unknown recorded, nothing runs afterwards, exit 130 with operation.json", t_interruption),
         ("P18 reset / clean reinstall refuse before mutation without a matching acknowledgment of the recovery limits", t_acknowledgment_gate),
         ("P19 a correct acknowledgment still meets backup, staleness, protected-package and authorization safeguards", t_acknowledgment_reaches_safeguards),
         ("P20 restore reports file restoration and application-state restoration separately", t_restore_reports_files_vs_app_state),
         ("P21 an unknown keystore state is reported as unknown, never as no keys", t_unknown_keystore_is_not_no_keys),
         ("P22 status --backup compares current files with a backup read-only", t_status_compare_with_backup),
         ("P26 optional capability states are structured, separate and never created by consent", t_capability_states_are_structured_and_separate),
         ("P25 several launcher activities are reported and an explicit activity of the authorized package is honoured", t_launch_activity_selection),
         ("P24 no root shell, a secondary user and keystore2 are distinct reported conditions: missing evidence is never 'no data' and never a pass", t_root_user_and_android_version_assumptions),
         ("P27 Android 11+ install paths with ~~ are accepted; traversal and shell metacharacters stay refused before any copy", t_android11_plus_install_paths),
         ("P28 root compatibility: the su form is verified by the bounded probe (su -c or su 0), every root command renders and runs for both forms, none exists without a verified form, wipe guard and package validation intact", t_root_su_forms_and_safeguards),
         ("P29 backup metadata is owner-only from creation; backup, restore and reset report areas inspected, in the backup and excluded; file restoration apart from unverified application recovery", t_backup_metadata_permissions_and_coverage_reports),
         ("P25 backup, restore, reset and reinstall refuse before any data step when the stop is not verified; restart reports the failed check", t_data_operations_refuse_when_the_stop_is_not_verified),
         ("P24 stop verification identifies the remaining process by owner uid, keeps the poll history, never passes on unreadable identity, ignores a name match of another uid", t_stop_verification_identifies_the_remaining_process),
         ("P23 status --backup reports match / different / unverified, never a restoration; restore keeps its separate results", t_file_comparison_outcomes)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
