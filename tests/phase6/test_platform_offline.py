#!/usr/bin/env python3
"""Phase 6 offline tests: Android platform intelligence. Parsers run on real captured device and aapt2 output (tests/phase6/fixtures); the collector runs
against a fake execution host; the correlation runs on recorded states. No device, no host.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase6/test_platform_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import json, os, re, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
FX = os.path.join(ROOT, "tests", "phase6", "fixtures")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_platform as P                                                     # noqa: E402
import me_lifecycle as L                                                    # noqa: E402

RESULTS = []
WDIO = "com.wdiodemoapp"
SER, RID = "emulator-5554", "me-20261028T000000-abcdef12"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def fx(name):
    return open(os.path.join(FX, name), encoding="utf-8").read()


# a manifest in the aapt2 format that matches the captured dumpsys of com.wdiodemoapp (written for the test; the captured ones are the two real manifests)
WDIO_MANIFEST = '''N: android=http://schemas.android.com/apk/res/android (line=2)
  E: manifest (line=2)
    A: http://schemas.android.com/apk/res/android:versionCode(0x0101021b)=21
    A: http://schemas.android.com/apk/res/android:versionName(0x0101021c)="2.2.0" (Raw: "2.2.0")
    A: package="com.wdiodemoapp" (Raw: "com.wdiodemoapp")
      E: uses-sdk (line=3)
        A: http://schemas.android.com/apk/res/android:minSdkVersion(0x0101020c)=24
        A: http://schemas.android.com/apk/res/android:targetSdkVersion(0x01010270)=36
      E: uses-permission (line=4)
        A: http://schemas.android.com/apk/res/android:name(0x01010003)="android.permission.CAMERA" (Raw: "android.permission.CAMERA")
      E: application (line=5)
        A: http://schemas.android.com/apk/res/android:allowBackup(0x01010280)=(type 0x12)0xffffffff
          E: activity (line=6)
            A: http://schemas.android.com/apk/res/android:name(0x01010003)=".MainActivity" (Raw: ".MainActivity")
            A: http://schemas.android.com/apk/res/android:exported(0x01010010)=(type 0x12)0xffffffff
              E: intent-filter (line=7)
                  E: action (line=8)
                    A: http://schemas.android.com/apk/res/android:name(0x01010003)="android.intent.action.MAIN" (Raw: "android.intent.action.MAIN")
                  E: category (line=9)
                    A: http://schemas.android.com/apk/res/android:name(0x01010003)="android.intent.category.LAUNCHER" (Raw: "android.intent.category.LAUNCHER")
              E: intent-filter (line=10)
                  E: action (line=11)
                    A: http://schemas.android.com/apk/res/android:name(0x01010003)="android.intent.action.VIEW" (Raw: "android.intent.action.VIEW")
                  E: data (line=12)
                    A: http://schemas.android.com/apk/res/android:scheme(0x01010027)="wdio" (Raw: "wdio")
          E: receiver (line=14)
            A: http://schemas.android.com/apk/res/android:name(0x01010003)="androidx.profileinstaller.ProfileInstallReceiver" (Raw: "androidx.profileinstaller.ProfileInstallReceiver")
            A: http://schemas.android.com/apk/res/android:exported(0x01010010)=(type 0x12)0xffffffff
              E: intent-filter (line=15)
                  E: action (line=16)
                    A: http://schemas.android.com/apk/res/android:name(0x01010003)="androidx.profileinstaller.action.INSTALL_DEX_METADATA" (Raw: "x")
'''


def t_manifest_parsing_real_and_exported_rules():
    m = P.parse_manifest(fx("fixture-statelab.xmltree.txt"))
    assert (m["package"], m["version_code"], m["min_sdk"], m["target_sdk"]) == ("me.fixture.statelab", 1, 24, 29)
    assert [(c["kind"], c["name"], c["exported"], c["exported_basis"], c["entry_point"]) for c in m["components"]] == [("activity", "me.fixture.statelab.MainActivity", True, "explicit", "launcher")]
    text = fx("injuredandroid.xmltree.txt")
    ia = P.parse_manifest(text)
    declared = len(re.findall(r"E: (?:activity|activity-alias|service|receiver|provider) \(", text))
    assert len(ia["components"]) == declared == 35, "every component element of the manifest is reported (independent count)"
    kinds = {}
    for c in ia["components"]:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    assert kinds["activity"] > 20 and kinds.get("provider") and kinds.get("receiver", 0) + kinds.get("service", 0) >= 1, kinds
    bases = {c["exported_basis"] for c in ia["components"]}
    assert {"explicit", "implied_by_intent_filter", "default_false_no_intent_filter"} <= bases, bases
    for c in ia["components"]:
        if c["exported_basis"] == "implied_by_intent_filter":
            assert c["exported"] and c["intent_filters"], c["name"]
        if c["exported_basis"] == "default_false_no_intent_filter":
            assert not c["exported"] and not c["intent_filters"]
    assert any(c["entry_point"] == "deep_link" and c.get("deep_link_schemes") for c in ia["components"]), "deep-link entry points are found"
    assert any(c["entry_point"] == "launcher" for c in ia["components"])
    w = P.parse_manifest(WDIO_MANIFEST)
    act = [c for c in w["components"] if c["kind"] == "activity"][0]
    assert act["exported"] and act["entry_point"] == "launcher" and act["deep_link_schemes"] == ["wdio"], "typed-integer booleans are read"
    try:
        P.parse_manifest("nothing here"); raise AssertionError("accepted")
    except ValueError:
        pass
    return {"injuredandroid_components": declared}


def t_dumpsys_package_parsing():
    d = P.parse_dumpsys_package(fx("wdiodemoapp.dumpsys-package.txt"), WDIO)
    assert d["found"] and d["uid"] == 10150 and d["version_code"] == 21 and d["version_name"] == "2.2.0" and d["min_sdk"] == 24 and d["target_sdk"] == 36
    assert d["code_path"].startswith("/data/app/com.wdiodemoapp-") and d["data_dir"] == "/data/user/0/com.wdiodemoapp" and d["primary_cpu_abi"] == "x86_64"
    assert d["first_install_time"] == "2026-10-22 11:39:07" and not d["system"] and "ALLOW_BACKUP" in d["package_flags"]
    assert d["runtime_permissions"]["android.permission.CAMERA"] is True and len(d["requested_permissions"]) == 18
    assert d["user0"]["stopped"] == "false" and d["user0"]["installed"] == "true"
    assert d["resolver_components"]["activity"] == ["com.wdiodemoapp.MainActivity"] and d["resolver_components"]["receiver"] == ["androidx.profileinstaller.ProfileInstallReceiver"]
    assert not P.parse_dumpsys_package(fx("wdiodemoapp.dumpsys-package.txt"), "com.other.app")["found"], "a package that is not listed is not invented"
    api34 = fx("wdiodemoapp.dumpsys-package.txt").replace("userId=10150", "appId=10150")           # Android 14 prints appId= instead of userId=
    assert "appId=10150" in api34 and P.parse_dumpsys_package(api34, WDIO)["uid"] == 10150, "uid is read from appId= when userId= is absent"
    return {}


def t_runtime_context_and_resumed_activity():
    txt = fx("emulator-runtime.txt")
    ctx = P.runtime_context(P.parse_props(txt), SER)
    assert ctx["android_release"] == "10" and ctx["sdk_level"] == 29 and ctx["abi"] == "x86_64" and ctx["device_kind"] == "emulator" and "ro.kernel.qemu=1" in ctx["device_kind_basis"]
    phys = P.runtime_context({"ro.build.version.release": "13", "ro.build.version.sdk": "33", "ro.hardware": "qcom", "ro.kernel.qemu": "0"}, "R58M1234ABC")
    assert phys["device_kind"] == "physical" and phys["sdk_level"] == 33
    assert P.runtime_context({}, "X")["device_kind"] == "unknown"
    assert P.parse_resumed(txt, WDIO) == ["com.wdiodemoapp.MainActivity"] and P.parse_resumed(txt, "com.other") == []
    return {}


class FakeHost:
    """Execution host that answers the platform collector steps with captured output."""
    def __init__(self, manifest=WDIO_MANIFEST, dumpsys=None, fail=()):
        self.run_id, self.lock, self.events, self.calls = RID, (SER, "lifecycle", 30), [], []
        self.manifest, self.dumpsys, self.fail = manifest, dumpsys or fx("wdiodemoapp.dumpsys-package.txt"), set(fail)

    def _require_locked(self, serial):
        pass

    def log(self, *a, **k):
        pass

    def exec(self, command, timeout_s):
        step = re.match(r": ME_STEP=([a-z_0-9]+)\n", command).group(1)
        self.calls.append(step)
        if step in self.fail:
            return {"status": "nonzero_exit", "stdout": "", "stderr": "failed", "exit_code": 1}
        rt = fx("emulator-runtime.txt")
        props = "\n".join(l for l in rt.splitlines() if re.match(r"ro\.", l))
        out = ""
        if step == "root_probe":                                     # the shared bounded root probe (read-only); this fake device has a verified root shell
            out = "uid=0(root) gid=0(root) groups=0(root)\nrc=0"
        elif step == "state":
            out = "\n".join(["apk_paths=/data/app/com.wdiodemoapp-x/base.apk,", "installed=1", "version_code=21", "version_name=2.2.0", "uid=10150", "first_install=2026-10-22 11:39:07",
                             "last_update=2026-10-22 11:39:07", "signatures=signatures:[51ed3f60]", "system=0", "stopped=false", "granted=", "foreground=com.wdiodemoapp/.MainActivity",
                             "pids=15892", "root_uid=0", "sdk=29", "current_user=0", "data_dir=1", "keystore_entries=0"])
        elif step == "platform_collect":
            assert "su " not in command, "the collector is read-only and needs no root"
            out = "@@props\n" + props + "\n@@pm_path\npackage:/data/app/com.wdiodemoapp-x/base.apk\n@@dumpsys_package\n" + self.dumpsys + "\n@@resumed\n" + \
                  "\n".join(l for l in rt.splitlines() if "ResumedActivity" in l) + "\n@@pids\n15892 \n@@end\n"
        elif step == "apk_pull":
            out = f"dir=/home/kali/.me-runs/{RID}/lifecycle/apk\nhost_sha=aa  base.apk\n"
        elif step == "apk_device_sha":
            out = "device_sha=aa  base.apk\n"
        elif step == "apk_inspect":
            out = json.dumps(dict(dir="x", files=[dict(name="base.apk", sha256="aa", package=WDIO, version_code=21, split=None, signer_sha256=["51ed3f60"])], problems=[], ok=True,
                                  package=WDIO, version_code=21, version_name="2.2.0", launchable_activity=".MainActivity", signer_sha256=["51ed3f60"]))
        elif step == "manifest":
            out = json.dumps(dict(dir="x", name="base.apk", sha256="aa", problems=[] if self.manifest else ["aapt2 could not read AndroidManifest.xml"], **({"xmltree": self.manifest} if self.manifest else {})))
        else:
            raise AssertionError("unhandled step " + step)
        return {"status": "ok", "stdout": out, "stderr": "", "exit_code": 0}


def run_platform(host):
    ops = L.Ops(host, SER, WDIO, "/sdk", None, run_id=RID, sleep=lambda s: None)
    return L.execute("platform", ops, {}), ops


def t_collector_end_to_end():
    host = FakeHost()
    rec, ops = run_platform(host)
    assert rec["outcome"] == "ok", rec.get("error")
    inv = rec["result"]["inventory"]
    assert inv["schema"] == P.SCHEMA and inv["runtime_context"]["android_release"] == "10" and inv["runtime_context"]["device_kind"] == "emulator"
    pi = inv["package_info"]
    assert (pi["name"], pi["version_name"], pi["version_code"], pi["min_sdk"], pi["target_sdk"]) == (WDIO, "2.2.0", 21, 24, 36)
    assert pi["install_location"]["apk_paths"] == ["/data/app/com.wdiodemoapp-x/base.apk"] and pi["install_location"]["data_dir"] == "/data/user/0/com.wdiodemoapp"
    assert [c["name"] for c in inv["components"] if c["kind"] == "activity"] == ["com.wdiodemoapp.MainActivity"] and inv["components"][0]["entry_point"] == "launcher"
    assert inv["runtime"]["foreground_activities"] == ["com.wdiodemoapp.MainActivity"] and inv["runtime"]["pids"] == [15892] and inv["runtime"]["stopped"] == "false"
    assert inv["limitations"] == [], inv["limitations"]
    assert all(inv["sources"][k] for k in ("runtime_context", "installed_package", "declared", "foreground", "process")) and inv["sources"]["declared"] == "manifest:aa"
    assert "platform_collect" in host.calls and not [c for c in host.calls if c in ("force_stop", "am_start", "install", "uninstall", "pm_clear")], "read-only: no mutating step"
    return {"steps": host.calls}


def t_missing_sources_are_reported_not_guessed():
    rec, _ = run_platform(FakeHost(manifest=None))
    assert rec["outcome"] == "failed" and rec["error"]["code"] == "manifest_unreadable", "an unreadable manifest is a failure, not an empty inventory"
    inv = P.build_inventory(WDIO, SER, {"props": "ro.build.version.sdk=29", "dumpsys_package": "", "pm_path": "", "resumed": "", "pids": ""}, None, None, "now")
    assert inv["components"] == [] and inv["package_info"]["version_code"] is None
    assert any("dumpsys package did not list" in x for x in inv["limitations"]) and any("manifest was not read" in x for x in inv["limitations"])
    other = P.build_inventory(WDIO, SER, {"props": "", "dumpsys_package": fx("wdiodemoapp.dumpsys-package.txt"), "pm_path": "", "resumed": "", "pids": ""},
                              fx("fixture-statelab.xmltree.txt"), {"sha256": "bb"}, "now")
    assert any("version code differs" in x for x in other["limitations"]) and any("resolver lists activity" in x for x in other["limitations"]), other["limitations"]
    return {}


def make_run(states, pkg=WDIO):
    d = tempfile.mkdtemp(dir=OUT)
    os.makedirs(os.path.join(d, "states"))
    json.dump({"run_id": os.path.basename(d), "target": {"package": pkg}}, open(os.path.join(d, "manifest.json"), "w"))
    for i, act in enumerate(states, 1):
        json.dump({"id": f"S{i:04d}", "package": pkg, "activity": act}, open(os.path.join(d, "states", f"S{i:04d}.json"), "w"))
    return d


def inventory(acts):
    comps = [{"kind": "activity", "name": a, "exported": e, "exported_basis": "explicit", "entry_point": ep, "intent_filters": []} for a, e, ep in acts]
    return {"schema": P.SCHEMA, "package": WDIO, "sources": {"declared": "manifest:aa"}, "components": comps, "package_info": {}}


def t_correlation():
    inv = inventory([("com.wdiodemoapp.MainActivity", True, "launcher"), ("com.wdiodemoapp.HiddenActivity", False, None)])
    run = make_run([".MainActivity", ".MainActivity", "com.wdiodemoapp.GhostActivity"])
    co = P.correlate(inv, run)
    kinds = {(d["kind"], d["activity"]) for d in co["discrepancies"]}
    assert ("declared_not_observed", "com.wdiodemoapp.HiddenActivity") in kinds and ("observed_not_declared", "com.wdiodemoapp.GhostActivity") in kinds, kinds
    main = [r for r in co["activities"] if r["activity"].endswith("MainActivity")][0]
    assert main["observed"] and main["states"] == ["S0001", "S0002"] and main["sources"][0] == "manifest:aa" and "states/*.json" in main["sources"][1], "each row names both sources"
    assert co["launcher_activities"] == ["com.wdiodemoapp.MainActivity"] and co["first_screen_activity"] == "com.wdiodemoapp.MainActivity"
    assert not [d for d in co["discrepancies"] if d["kind"] == "first_screen_not_launcher"]
    co2 = P.correlate(inv, make_run(["com.wdiodemoapp.HiddenActivity"]))
    assert any(d["kind"] == "first_screen_not_launcher" for d in co2["discrepancies"])
    noact = P.correlate(inv, make_run([None, None]))
    assert noact["discrepancies"] == [] and any("no recorded state names an activity" in x for x in noact["limitations"]), "an engine without activity names gives a limitation, not guesses"
    other = P.correlate(inv, make_run([".Main"], pkg="com.other.app"))
    assert other["activities"] == [] and any("nothing was correlated" in x for x in other["limitations"])
    md = P.render_correlation(co)
    assert "Discrepancies" in md and "GhostActivity" in md
    return {}


def t_cli_correlate_leaves_inputs_unchanged():
    pr = tempfile.mkdtemp(dir=OUT)
    os.makedirs(os.path.join(pr, "device"))
    json.dump(inventory([("com.wdiodemoapp.MainActivity", True, "launcher")]), open(os.path.join(pr, "device", "platform.json"), "w"))
    run = make_run([".MainActivity"])
    def tree(p):
        return sorted((os.path.relpath(os.path.join(r, f), p), open(os.path.join(r, f), "rb").read()) for r, _, fs in os.walk(p) for f in fs)
    before = (tree(pr), tree(run))
    out = os.path.join(OUT, "corr")
    cli = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *a], capture_output=True, text=True, timeout=60)
    r = cli("correlate", "--platform", pr, "--run", run, "--out", out)
    d = json.loads(r.stdout)
    assert r.returncode == 0 and d["counts"]["declared_and_observed"] == 1 and os.path.isfile(os.path.join(out, "correlation.json")) and os.path.isfile(os.path.join(out, "correlation.md"))
    assert (tree(pr), tree(run)) == before, "inputs are never modified"
    for bad in (out, os.path.join(run, "c")):
        assert cli("correlate", "--platform", pr, "--run", run, "--out", bad).returncode == 64
    assert cli("correlate", "--platform", run, "--run", run, "--out", os.path.join(OUT, "x")).returncode == 64, "a directory without an inventory is refused"
    return {}


def t_platform_is_a_read_only_command():
    assert "platform" in L.READ_ONLY and "platform" not in L.MUTATING
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "platform", "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "--authorize" not in r.stdout, "no authorization token is needed or accepted for a read-only operation"
    return {}


def t_gap_corrections():
    ia = P.parse_manifest(fx("injuredandroid.xmltree.txt"))
    prov = {c["name"].split(".")[-1]: c for c in ia["components"] if c["kind"] == "provider"}
    assert prov["FileProvider"]["grant_uri_permissions"] is True and prov["FirebaseInitProvider"]["grant_uri_permissions"] is False, "grantUriPermissions is recorded"
    prov_xml = WDIO_MANIFEST + """          E: provider (line=20)
            A: http://schemas.android.com/apk/res/android:name(0x01010003)=".Docs" (Raw: ".Docs")
            A: http://schemas.android.com/apk/res/android:exported(0x01010010)=true
            A: http://schemas.android.com/apk/res/android:authorities(0x01010018)="com.wdiodemoapp.docs"
            A: http://schemas.android.com/apk/res/android:readPermission(0x01010007)="com.wdiodemoapp.READ" (Raw: "x")
            A: http://schemas.android.com/apk/res/android:writePermission(0x01010008)="com.wdiodemoapp.WRITE" (Raw: "x")
              E: path-permission (line=21)
"""
    c = [x for x in P.parse_manifest(prov_xml)["components"] if x["kind"] == "provider"][0]
    assert c["exported"] and c["read_permission"] == "com.wdiodemoapp.READ" and c["write_permission"] == "com.wdiodemoapp.WRITE" and c["path_permissions"] == 1, "a protected provider is not shown as unprotected"
    other = "ActivityRecord{1 u0 com.android.launcher3/.Launcher t1}\nActivityRecord{2 u0 com.wdiodemoapp/.MainActivity t2}"
    sec = {"props": "", "dumpsys_package": fx("wdiodemoapp.dumpsys-package.txt"), "pm_path": "", "resumed": other, "pids": ""}
    inv = P.build_inventory(WDIO, SER, sec, WDIO_MANIFEST, {"sha256": "aa"}, "now")
    fg = inv["runtime"]["foreground"]
    assert fg == {"package": "com.android.launcher3", "activity": "com.android.launcher3.Launcher", "is_target_app": False}, "the device's foreground activity is recorded even when it is another app"
    assert inv["runtime"]["foreground_activities"] == ["com.wdiodemoapp.MainActivity"]
    assert inv["limitations"] == [] and len(inv["scope_notes"]) >= 4 and any("not a claim that the platform inventory is complete" in n for n in inv["scope_notes"]), "empty limitations is not presented as completeness"
    sec2 = dict(sec, resumed="")
    assert any("no resumed activity" in x for x in P.build_inventory(WDIO, SER, sec2, WDIO_MANIFEST, {"sha256": "aa"}, "now")["limitations"])
    # the cross-check runs in both directions and compares SDK levels
    dump = fx("wdiodemoapp.dumpsys-package.txt").replace("Receiver Resolver Table:", "Receiver Resolver Table:\n  Non-Data Actions:\n      x:\n        1 com.wdiodemoapp/.Ghost filter 2", 1)
    lim = P.build_inventory(WDIO, SER, dict(sec, dumpsys_package=dump.replace("androidx.profileinstaller.ProfileInstallReceiver", "androidx.profileinstaller.Other")), WDIO_MANIFEST, {"sha256": "aa"}, "now")["limitations"]
    assert any("resolver lists receiver" in x for x in lim) and any("does not list it" in x and "ProfileInstallReceiver" in x for x in lim), lim
    lim2 = P.build_inventory(WDIO, SER, dict(sec, dumpsys_package=fx("wdiodemoapp.dumpsys-package.txt").replace("targetSdk=36", "targetSdk=33")), WDIO_MANIFEST, {"sha256": "aa"}, "now")["limitations"]
    assert any("target_sdk differs" in x for x in lim2), lim2
    # correlation says what declared, observed and reachable mean; a single-activity app is called out
    co = P.correlate(inventory([("com.wdiodemoapp.MainActivity", True, "launcher")]), make_run([".MainActivity", ".MainActivity", ".MainActivity"]))
    assert "Reachability was not tested" in co["meaning"] and any("single-activity app" in x for x in co["limitations"]), co["limitations"]
    assert "Reachability was not tested" in P.render_correlation(co)
    return {}


TESTS = [("P6-1 manifest parsing on real aapt2 output: every component, exported state with its basis, launcher and deep-link entry points", t_manifest_parsing_real_and_exported_rules),
         ("P6-2 dumpsys package parsing on a real capture: identity, SDK levels, locations, permissions, user state, resolver tables", t_dumpsys_package_parsing),
         ("P6-3 runtime context (release, SDK, ABI, emulator or physical with its basis) and the resumed activity", t_runtime_context_and_resumed_activity),
         ("P6-4 the collector end to end on a fake host: every group has a source, no mutating step runs", t_collector_end_to_end),
         ("P6-5 missing or inconsistent sources are reported as limitations or failures, never guessed", t_missing_sources_are_reported_not_guessed),
         ("P6-6 correlation: declared versus observed activities, launcher versus first screen, engines without activity names, other packages", t_correlation),
         ("P6-7 `correlate` writes a new directory and never modifies its inputs", t_cli_correlate_leaves_inputs_unchanged),
         ("P6-8 `platform` is a read-only operation", t_platform_is_a_read_only_command),
         ("P6-9 provider permissions and grantUriPermissions, the device's own foreground activity, two-way cross-check, scope notes, correlation meaning", t_gap_corrections)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
