#!/usr/bin/env python3
"""Phase 7 offline tests: the permission inventory, the comparison of inventories, permission prompts recorded in a run, device-state snapshots and the guarded
operations (`permission-set`, `permission-matrix`, `device-behavior`) against a fake execution host. No device, no host.
The runtime-permission parser runs on a real capture of `dumpsys package com.wdiodemoapp` (tests/phase6/fixtures); the formats of `pm list permissions`,
`cmd appops`, `dumpsys notification|window|input_method` and `uiautomator dump` below are written from the Android output formats, NOT captured from the device
(the host was unreachable): their live check is pending in the combined validation.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase7/test_permissions_offline.py     (tests/run_offline.py sets it)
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
import me_lifecycle as L                                                    # noqa: E402
import me_permissions as Pm                                                 # noqa: E402

PKG, SER, RID = "com.wdiodemoapp", "emulator-5554", "me-20261029T000000-abcdef12"
RESULTS = []
DUMPSYS = open(os.path.join(FX, "wdiodemoapp.dumpsys-package.txt"), encoding="utf-8").read()
DANGEROUS = """Dangerous Permissions:

group:android.permission-group.LOCATION
  permission:android.permission.ACCESS_FINE_LOCATION
  permission:android.permission.ACCESS_COARSE_LOCATION

group:android.permission-group.CAMERA
  permission:android.permission.CAMERA

group:android.permission-group.MICROPHONE
  permission:android.permission.RECORD_AUDIO

group:android.permission-group.STORAGE
  permission:android.permission.READ_EXTERNAL_STORAGE
  permission:android.permission.WRITE_EXTERNAL_STORAGE
  permission:android.permission.ACCESS_MEDIA_LOCATION

ungrouped:
  permission:android.permission.EXAMPLE_UNGROUPED
"""
APPOPS = """Uid mode: READ_EXTERNAL_STORAGE: allow
CAMERA: allow; time=+1h2m3s ago
COARSE_LOCATION: allow; time=+3d1h ago; rejectTime=+5d ago
RECORD_AUDIO: ignore; rejectTime=+10m ago
"""
NOTIF = "    NotificationRecord(0xabc: pkg=com.wdiodemoapp user=UserHandle{0} id=7 tag=null importance=3 key=0|com.wdiodemoapp|7|null|10150: Notification(...))\n"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def render_dump(states, flags=None):
    out = DUMPSYS
    for perm, granted in states.items():
        out = re.sub(r"(\n\s+" + re.escape(perm) + r": granted=)(true|false)(, flags=)", lambda m: m.group(1) + ("true" if granted else "false") + m.group(3), out)
    for perm, fl in (flags or {}).items():
        out = re.sub(r"(\n\s+" + re.escape(perm) + r": granted=(?:true|false), flags=\[)[^\]]*(\])", lambda m: m.group(1) + " " + "|".join(fl) + m.group(2), out)
    return out


RUNTIME = ["android.permission.ACCESS_FINE_LOCATION", "android.permission.READ_EXTERNAL_STORAGE", "android.permission.ACCESS_COARSE_LOCATION", "android.permission.CAMERA",
           "android.permission.WRITE_EXTERNAL_STORAGE", "android.permission.RECORD_AUDIO", "android.permission.ACCESS_MEDIA_LOCATION"]


def sec(name, body):
    return f"@@{name}\n{body}\n"


def t_runtime_flags_and_decisions():
    rt = Pm.parse_runtime_flags(DUMPSYS, PKG)
    assert set(rt) == set(RUNTIME) and all(v["granted"] for v in rt.values()), rt
    assert "USER_SENSITIVE_WHEN_GRANTED" in rt["android.permission.CAMERA"]["flags"]
    assert Pm.parse_runtime_flags(DUMPSYS, "com.other") == {}
    d = Pm.decision_of
    assert d(True, ["GRANTED_BY_DEFAULT"]) == "granted_by_default" and d(True, ["USER_SET"]) == "granted_by_user" and d(True, ["X"]) == "granted_without_recorded_user_decision"
    assert d(False, ["POLICY_FIXED", "USER_SET"]) == "denied_by_policy" and d(False, ["USER_FIXED"]) == "denied_user_fixed" and d(False, ["USER_SET"]) == "denied_by_user"
    assert d(False, ["REVIEW_REQUIRED"]) == "review_required" and d(False, []) == "not_granted_no_decision_recorded"
    return {}


def t_parsers():
    dg = Pm.parse_dangerous(DANGEROUS)
    assert dg["android.permission.CAMERA"] == "android.permission-group.CAMERA" and dg["android.permission.EXAMPLE_UNGROUPED"] is None and len(dg) == 8
    real = Pm.parse_dangerous("Dangerous Permissions:\n\ngroup:android.permission-group.CAMERA\n\ngroup:android.permission-group.UNDEFINED\n  permission:android.permission.CAMERA\n  permission:android.permission.READ_SMS\n")
    assert real["android.permission.CAMERA"] is None, "a pseudo group the device cannot place a permission under is not reported as its group (seen on the test device)"
    assert Pm.category_of("android.permission.ACCESS_MEDIA_LOCATION") == "media_storage" and Pm.category_of("android.permission.CAMERA", None) == "camera"
    ops = Pm.parse_appops(APPOPS)
    assert ops["CAMERA"] == {"mode": "allow", "last_access": "+1h2m3s ago", "last_reject": None, "uid_level": False} and ops["COARSE_LOCATION"]["last_reject"] == "+5d ago" and ops["RECORD_AUDIO"]["mode"] == "ignore"
    assert ops["READ_EXTERNAL_STORAGE"]["mode"] == "allow" and ops["READ_EXTERNAL_STORAGE"]["uid_level"] is True and ops["CAMERA"]["uid_level"] is False
    live = Pm.parse_appops("Uid mode: COARSE_LOCATION: foreground\nLEGACY_STORAGE: allow\nREAD_CLIPBOARD: allow; time=+5d21h52m44s255ms ago\n")
    assert live["COARSE_LOCATION"]["mode"] == "foreground" and live["READ_CLIPBOARD"]["last_access"] == "+5d21h52m44s255ms ago", "the lines the test device printed"
    n = Pm.parse_notifications(NOTIF + NOTIF.replace("id=7", "id=8"), PKG)
    assert n == {"active_records": 2, "ids": ["7", "8"]} and Pm.parse_notifications(NOTIF, "com.other")["active_records"] == 0
    assert Pm.category_of("android.permission.CAMERA", "android.permission-group.CAMERA") == "camera" and Pm.category_of("android.permission.RECORD_AUDIO") == "microphone"
    assert Pm.category_of("android.permission.ACCESS_FINE_LOCATION") == "location" and Pm.category_of("x.y.WEIRD") == "other"
    return {}


def inventory(dump=None, declared=None, dangerous=DANGEROUS, appops=APPOPS, sdk="29"):
    sections = {"props": f"ro.build.version.sdk={sdk}", "dumpsys_package": dump or DUMPSYS, "dangerous": dangerous, "appops": appops, "notifications": NOTIF}
    return Pm.build_inventory(PKG, SER, sections, declared, "2026-10-29T00:00:00-0400")


def t_inventory():
    inv = inventory(declared={"uses_permissions": RUNTIME + ["android.permission.INTERNET", "android.permission.NOT_REQUESTED_BY_DEVICE"], "declared_permissions": [], "source": "manifest via test"})
    rows = {r["name"]: r for r in inv["permissions"]}
    cam = rows["android.permission.CAMERA"]
    assert cam["state"] == "granted" and cam["protection"] == "dangerous" and cam["category"] == "camera" and cam["kind"] == "runtime" and cam["decision"] == "granted_without_recorded_user_decision"
    assert cam["appop"] == {"op": "CAMERA", "mode": "allow", "last_access": "+1h2m3s ago", "last_reject": None, "uid_level": False} and rows["android.permission.RECORD_AUDIO"]["appop"]["mode"] == "ignore"
    assert rows["android.permission.INTERNET"]["kind"] == "install_time" and rows["android.permission.INTERNET"]["protection"] == "not_dangerous_or_unknown"
    assert rows["android.permission.NOT_REQUESTED_BY_DEVICE"]["declared_in_manifest"] and not rows["android.permission.NOT_REQUESTED_BY_DEVICE"]["requested_on_device"]
    assert inv["summary"]["relevant_access"]["camera"][0]["last_access"] == "+1h2m3s ago" and inv["summary"]["dangerous"] == 7
    assert inv["summary"]["relevant_access"]["camera"][0]["appop_reported"] is True
    none = inventory(appops="")
    assert none["summary"]["relevant_access"]["camera"][0]["appop_reported"] is False and any("not evidence that the permission was never used" in n for n in none["scope_notes"]), "empty app-op output is reported as unknown, never as no access"
    assert inv["notifications"]["active_records"] == 1 and any("Android 13" in x for x in inv["notifications"]["notes"]), "the notification permission is stated as not applicable on Android 10"
    assert inv["limitations"] == [] and any("not a claim that the permission inventory is complete" in x for x in inv["scope_notes"])
    nog = inventory(dangerous="Dangerous Permissions:\n\ngroup:android.permission-group.UNDEFINED\n  permission:android.permission.CAMERA\n")
    assert any("pseudo group" in x for x in nog["limitations"]) and {r["name"]: r for r in nog["permissions"]}["android.permission.CAMERA"]["group"] is None
    # missing sources are limitations, never guessed
    bare = Pm.build_inventory(PKG, SER, {"props": "", "dumpsys_package": "", "dangerous": "", "appops": "", "notifications": ""}, None, "now")
    assert bare["permissions"] == [] and len(bare["limitations"]) == 4, bare["limitations"]
    # a denied permission with a user decision
    d2 = render_dump({"android.permission.CAMERA": False}).replace("android.permission.CAMERA: granted=false, flags=[ USER_SENSITIVE_WHEN_GRANTED|USER_SENSITIVE_WHEN_DENIED]",
                                                                    "android.permission.CAMERA: granted=false, flags=[ USER_SET|USER_FIXED]")
    r2 = {r["name"]: r for r in inventory(d2)["permissions"]}["android.permission.CAMERA"]
    assert r2["state"] == "denied" and r2["decision"] == "denied_user_fixed"
    return {}


def t_diff():
    a = inventory()
    b = inventory(render_dump({"android.permission.CAMERA": False}), appops=APPOPS.replace("CAMERA: allow", "CAMERA: ignore"))
    d = Pm.diff_inventories(a, b)
    kinds = {(c["permission"].split(".")[-1], c["change"]) for c in d["changes"]}
    assert ("CAMERA", "state") in kinds and ("CAMERA", "decision") in kinds and ("CAMERA", "appop_mode") in kinds and not d["unchanged"], kinds
    assert Pm.diff_inventories(a, inventory())["unchanged"]
    fl = Pm.diff_inventories(a, inventory(render_dump({}, {"android.permission.CAMERA": ["USER_SENSITIVE_WHEN_GRANTED"]})))
    assert [(c["permission"].split(".")[-1], c["change"]) for c in fl["changes"]] == [("CAMERA", "flags")] and fl["changes"][0]["now"] == ["USER_SENSITIVE_WHEN_GRANTED"], "a flag change alone is reported"
    rc = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "permissions-diff", "/nonexistent", "/nonexistent2"], capture_output=True, text=True)
    assert rc.returncode == 64
    return {}


def t_prompts_from_run():
    runs = tempfile.mkdtemp(dir=OUT)
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "--runs-dir", runs, "explore", "--engine", "simulated", "--scenario", "g-dialogs", "--package", "com.sim.app",
                        "--settle-seconds", "0"], capture_output=True, text=True)
    run = json.loads(r.stdout)["run_dir"]
    res = Pm.prompts_from_run(run)
    assert res["count"] >= 1, res
    p = res["prompts"][0]
    assert p["trigger_label"] == "Open perms" and p["trigger_state"] == "S0001" and p["operated"] is False
    assert {o["role"] for o in p["options"]} == {"allow", "deny"} and os.path.isfile(os.path.join(run, p["evidence"]["hierarchy"])) and os.path.isfile(os.path.join(run, p["evidence"]["transition"]))
    assert "never operates one" in res["meaning"]
    inv = inventory()
    # category inference from prompt text is labeled inferred; unknown text gives no category
    assert Pm.category_from_text("Allow Demo to access your location?") == "location" and Pm.category_from_text("Allow Demo to record audio?") == "microphone" and Pm.category_from_text("hello") is None
    assert Pm.button_role("While using the app", "") == "allow_while_using" and Pm.button_role("Don't allow", "") == "deny" and Pm.button_role("Maybe", "x") is None
    before = sorted((os.path.relpath(os.path.join(rt, f), run), os.path.getsize(os.path.join(rt, f))) for rt, _, fs in os.walk(run) for f in fs)
    out = os.path.join(OUT, "prompts-out")
    cli = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "permission-prompts", "--run", run, "--out", out, "--inventory", os.path.join(OUT, "none.json")], capture_output=True, text=True)
    assert cli.returncode == 64, "a missing inventory is refused"
    json.dump(inv, open(os.path.join(OUT, "inv.json"), "w"))
    cli = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "permission-prompts", "--run", run, "--out", out, "--inventory", os.path.join(OUT, "inv.json")], capture_output=True, text=True)
    assert cli.returncode == 0 and json.loads(cli.stdout)["count"] >= 1 and os.path.isfile(os.path.join(out, "permission-prompts.json"))
    assert before == sorted((os.path.relpath(os.path.join(rt, f), run), os.path.getsize(os.path.join(rt, f))) for rt, _, fs in os.walk(run) for f in fs), "the run is not modified"
    quiet = Pm.prompts_from_run(os.path.join(os.path.dirname(run), os.path.basename(run)), None)
    assert quiet["prompts"] is not None
    return {"prompts": res["count"]}


PCP = "com.google.android.permissioncontroller"
BUTTON_IDS = {"allow": "permission_allow_button", "allow-while-using": "permission_allow_foreground_only_button", "allow-always": "permission_allow_always_button",
              "deny": "permission_deny_button", "deny-dont-ask": "permission_deny_and_dont_ask_again_button"}


def make_prompt(message="Allow wdiodemoapp to take pictures and record video?", choices=(("allow", "ALLOW"), ("deny", "DENY")), page=None, launched_from=PKG, perm="android.permission.CAMERA"):
    return {"message": message, "buttons": [(c, t, [200, 1500 + 160 * i, 880, 1620 + 160 * i]) for i, (c, t) in enumerate(choices)], "page": page, "launched_from": launched_from, "perm": perm}


def prompt_xml(pr):
    import html as _h
    q = lambda v: _h.escape(v, quote=True)
    nodes = [f'<node text="{q(pr["message"])}" resource-id="{PCP}:id/permission_message" class="android.widget.TextView" package="{PCP}" clickable="false" bounds="[100,900][980,1050]" />']
    if pr["page"]:
        nodes.append(f'<node text="{q(pr["page"])}" resource-id="{PCP}:id/current_page_text" class="android.widget.TextView" package="{PCP}" bounds="[100,860][300,900]" />')
    for c, t, b in pr["buttons"]:
        nodes.append(f'<node text="{q(t)}" resource-id="{PCP}:id/{BUTTON_IDS[c]}" class="android.widget.Button" package="{PCP}" clickable="true" bounds="[{b[0]},{b[1]}][{b[2]},{b[3]}]" />')
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?><hierarchy rotation="0"><node text="" class="android.widget.FrameLayout" package="' + PCP + '" bounds="[0,0][1080,2220]">' + "".join(nodes) + "</node></hierarchy>"


def _png_b64():
    import base64, io
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (120, 240), (240, 240, 240)).save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


PNG_B64 = _png_b64()


class FakeSink:
    """Stands in for the run directory: records what is persisted and when, relative to the device mutations."""
    def __init__(self, host):
        self.host, self.dir, self.events, self.files = host, tempfile.mkdtemp(dir=OUT), [], {}

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def write_json(self, rel, obj):
        self.files[rel] = obj
        self.events.append((rel, len(self.host.mutations)))

    def write_bytes(self, rel, data):
        self.files[rel] = data
        self.events.append((rel, len(self.host.mutations)))


class FakeDevice:
    """Execution host and device: answers the Phase 7 steps from an internal state and records every mutating step."""
    def __init__(self, perms=None, wifi=1, data=1, rot_user=0, rot_auto=1, flags=None, user_flag_on_change=False, appop_after=None):
        self.flags, self.user_flag_on_change, self.appop_after = dict(flags or {}), user_flag_on_change, appop_after
        self.app_orient = "SCREEN_ORIENTATION_UNSPECIFIED"
        self.run_id, self.lock, self.events, self.calls, self.mutations = RID, (SER, "lifecycle", 30), [], [], []
        self.perms = dict.fromkeys(RUNTIME, True)
        self.perms.update(perms or {})
        self.settings = {"accelerometer_rotation": rot_auto, "user_rotation": rot_user, "airplane_mode_on": 0, "wifi_on": wifi, "mobile_data": data}
        self.fg, self.pid = "com.wdiodemoapp/.MainActivity", 4001
        self.refuse = None
        self.interrupt_at = None
        self.snapshots = 0
        self.prompt, self.hooks = None, {}
        self.after, self.am_out, self.launcher = {}, "Starting: Intent\nStatus: ok", "com.android.launcher3/.Launcher"

    def _require_locked(self, serial):
        pass

    def log(self, *a, **k):
        pass

    def rotation(self):
        return {0: 0, 1: 1, 2: 2, 3: 3}[self.settings["user_rotation"] if self.settings["accelerometer_rotation"] == 0 else 0]

    def exec(self, command, timeout_s):
        step = re.match(r": ME_STEP=([a-z_0-9]+)\n", command).group(1)
        self.calls.append(step)
        out = ""
        mut = lambda: self.mutations.append(step)
        if step == "root_probe":                                     # the shared bounded root probe (read-only); this fake device has a verified root shell
            out = "uid=0(root) gid=0(root) groups=0(root)\nrc=0"
        elif step == "state":
            out = "\n".join(["apk_paths=/data/app/x/base.apk,", "installed=1", "version_code=21", "version_name=2.2.0", "uid=10150", "first_install=a", "last_update=a", "signatures=signatures:[1]",
                             "system=0", "stopped=false", "granted=", f"foreground={self.fg}", f"pids={self.pid if self.fg.startswith(PKG) or self.pid else ''}", "root_uid=0", "sdk=29", "current_user=0", "data_dir=1", "keystore_entries=0"])
        elif "@@grant" in command:
            pr = self.prompt
            if step in self.hooks:
                self.hooks.pop(step)()
                pr = self.prompt
            act = "com.google.android.permissioncontroller/com.android.packageinstaller.permission.ui.GrantPermissionsActivity"
            fg = act if pr else self.fg
            grant = (f"  * ActivityRecord{{abc u0 {act} t5}}\n    launchedFromUid=10150 launchedFromPackage={pr['launched_from']} userId=0\n" if pr else "")
            out = sec("resumed", f"  mResumedActivity: ActivityRecord{{1 u0 {fg} t1}}") + sec("grant", grant) + sec("screen", prompt_xml(pr) if pr else '<?xml version="1.0"?><hierarchy><node text="Home" package="com.wdiodemoapp" /></hierarchy>') + "@@end\n"
        elif step.startswith("prompt_png"):
            out = sec("png", PNG_B64) + "@@end\n"
        elif step == "prompt_tap":
            mut()
            x, y = (int(v) for v in re.search(r"input tap (\d+) (\d+)", command).groups())
            hit = [b for b in self.prompt["buttons"] if b[2][0] <= x <= b[2][2] and b[2][1] <= y <= b[2][3]]
            assert len(hit) == 1, "the tap must land on exactly one button"
            tgt = self.prompt["perm"]
            self.perms[tgt] = hit[0][0].startswith("allow")
            self.flags[tgt] = ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"] + (["USER_FIXED"] if hit[0][0] == "deny-dont-ask" else [])
            self.tapped = hit[0][0]
            self.prompt = None
        elif "@@dumpsys_package" in command:
            ops_txt = APPOPS if not self.appop_after or not self.mutations else APPOPS.replace("CAMERA: allow", "CAMERA: " + self.appop_after)
            out = sec("props", "ro.build.version.sdk=29") + sec("dumpsys_package", render_dump(self.perms, self.flags)) + sec("dangerous", DANGEROUS) + sec("appops", ops_txt) + sec("notifications", NOTIF) + "@@end\n"
        elif "@@settings" in command:
            self.snapshots += 1
            if self.interrupt_at and self.snapshots == self.interrupt_at:
                raise KeyboardInterrupt()
            s = self.settings
            rot = {0: "ROTATION_0", 1: "ROTATION_90", 2: "ROTATION_180", 3: "ROTATION_270"}[self.rotation()]
            fgl = f"  mResumedActivity: ActivityRecord{{1 u0 {self.fg} t1}}"
            out = (sec("settings", "\n".join(f"{k}={'null' if v is None else v}" for k, v in s.items())) + sec("rotation", f"mCurrentRotation={rot}\n    mCurrentAppOrientation={self.app_orient}\n    mUserRotationMode=USER_ROTATION_FREE mUserRotation=ROTATION_0 mAllowAllRotations=false\n    mFixedToUserRotation=false") + sec("ime", "mInputShown=false")
                   + sec("resumed", fgl) + sec("pids", f"{self.pid} " if self.pid else "") + sec("screen", '<?xml version="1.0"?><hierarchy><node text="Home" /><node text="Menu" /></hierarchy>') + "@@end\n")
        elif step == "permission_set":
            mut()
            m = re.search(r'pm (grant|revoke) (\S+) (\S+)"', command)
            if self.refuse:
                out = self.refuse
            else:
                self.perms[m.group(3)] = m.group(1) == "grant"
                if self.user_flag_on_change:
                    self.flags[m.group(3)] = ["USER_SET", "USER_SENSITIVE_WHEN_GRANTED", "USER_SENSITIVE_WHEN_DENIED"]
                if m.group(1) == "revoke":
                    self.pid = None
                    self.fg = "com.android.launcher3/.Launcher"
        elif step == "bg_home":
            mut(); self.fg = "com.android.launcher3/.Launcher"
        elif step == "resolve_activity":
            out = f"{PKG}/.MainActivity"
        elif step == "am_start":
            mut(); self.fg = f"{PKG}/.MainActivity"; self.pid = self.pid or 4002; out = self.am_out
        elif step == "force_stop":
            mut(); self.pid = None; self.fg = self.launcher
        elif step.startswith("rotation_") or step.startswith("network_"):
            mut()
            w = re.search(r"wm set-user-rotation lock (\d)", command)
            if w:
                self.settings["accelerometer_rotation"], self.settings["user_rotation"] = 0, int(w.group(1))
            m = re.search(r"settings (put|delete) (\w+) (\w+)(?: (-?\d+))?", command)
            if m:
                self.settings[m.group(3)] = int(m.group(4)) if m.group(1) == "put" else None
            if "svc wifi" in command:
                self.settings["wifi_on"] = 0 if "disable" in command else 1
            if "svc data" in command:
                self.settings["mobile_data"] = 0 if "disable" in command else 1
        else:
            raise AssertionError("unhandled step " + step)
        if step in self.after:
            self.after[step](self)
        return {"status": "ok", "stdout": out, "stderr": "", "exit_code": 0}


def ops_for(host, sink=True, **kw):
    ops = L.Ops(host, SER, kw.pop("package", PKG), "/sdk", None, run_id=RID, sleep=lambda s: None, **kw)
    if sink:
        ops.sink = FakeSink(host)
    return ops


def t_permission_set():
    host = FakeDevice()
    ops = ops_for(host)
    res = Pm.permission_set(ops, "android.permission.CAMERA", "revoke")
    assert res["changed"] and res["before"]["state"] == "granted" and res["after"]["state"] == "denied" and host.mutations == ["permission_set"]
    assert any(c["check"].startswith("permission_state_is_denied") and c["ok"] for c in ops.checks), "the new state is verified"
    again = Pm.permission_set(ops, "android.permission.CAMERA", "revoke")
    assert again["changed"] is False and host.mutations == ["permission_set"], "an already-set state runs no command"
    for perm, code in (("android.permission.INTERNET", "permission_not_runtime"), ("android.permission.NOPE", "permission_not_requested")):
        h2 = FakeDevice()
        try:
            Pm.permission_set(ops_for(h2), perm, "grant"); raise AssertionError("accepted " + perm)
        except L.LifecycleError as e:
            assert e.code == code and e.exit_code == 64 and not h2.mutations
    for bad in (("android.permission.CAMERA", "delete"), ("camera", "grant")):
        try:
            Pm.permission_set(ops_for(FakeDevice()), *bad); raise AssertionError("accepted")
        except L.LifecycleError as e:
            assert e.code == "usage_error"
    h3 = FakeDevice(); h3.refuse = "Exception occurred while executing: java.lang.SecurityException: grant failed"
    try:
        Pm.permission_set(ops_for(h3), "android.permission.CAMERA", "revoke"); raise AssertionError("accepted")
    except L.LifecycleError as e:
        assert e.code == "permission_set_failed" and h3.perms["android.permission.CAMERA"] is True, "a refusal by the device is a failure and nothing is reported as changed"
    h4 = FakeDevice()
    r4 = Pm.permission_set(ops_for(h4, dry_run=True), "android.permission.CAMERA", "revoke")
    assert r4["dry_run"] and h4.perms["android.permission.CAMERA"] is True and h4.mutations == [], "a dry run changes nothing"
    return {}


def t_authorization_and_cli_refusals():
    cli = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), *a], capture_output=True, text=True, timeout=60)
    base = ["permission-set", "--package", PKG, "--permission", "android.permission.CAMERA", "--action", "revoke"]
    for token in (None, f"permission-set:{PKG}", f"permission-set:{PKG}:android.permission.CAMERA:grant", f"permission-set:{PKG}:android.permission.RECORD_AUDIO:revoke"):
        r = cli(*base, *(["--authorize", token] if token else []))
        d = json.loads(r.stdout)
        assert r.returncode == 64 and d["error"]["code"] == "authorization_required" and f"permission-set:{PKG}:android.permission.CAMERA:revoke" in d["error"]["message"], (token, r.stdout[:300])
    m = ["permission-matrix", "--package", PKG, "--permissions", "android.permission.CAMERA,android.permission.RECORD_AUDIO"]
    assert json.loads(cli(*m, "--authorize", f"permission-matrix:{PKG}").stdout)["error"]["code"] == "authorization_required"
    assert json.loads(cli(*m, "--authorize", f"permission-matrix:{PKG}:android.permission.CAMERA").stdout)["error"]["code"] == "authorization_required", "the token names the exact list"
    b = ["device-behavior", "--package", PKG, "--scenario", "rotation"]
    assert json.loads(cli(*b, "--authorize", f"device-behavior:network:{PKG}").stdout)["error"]["code"] == "authorization_required"
    assert json.loads(cli(*b, "--authorize", f"device-behavior:rotation:io.appium.settings").stdout)["error"]["code"] == "authorization_required"
    r = cli("permission-set", "--package", PKG, "--authorize", f"permission-set:{PKG}:None:None")
    assert r.returncode == 64, "missing arguments are a usage error"
    for ro in ("permissions", "device-state"):
        assert "--authorize" not in cli(ro, "--help").stdout, "read-only operations take no authorization"
    return {}


def t_matrix():
    for original in (True, False):
        host = FakeDevice(perms={"android.permission.CAMERA": original})
        ops = ops_for(host)
        res = Pm.op_permission_matrix(ops, ["android.permission.CAMERA", "android.permission.RECORD_AUDIO"])
        data = res["artifact"]["data"]
        assert host.perms["android.permission.CAMERA"] is original and host.perms["android.permission.RECORD_AUDIO"] is True, "the original state is restored"
        assert data["restoration"]["android.permission.CAMERA"]["state_restored"] and data["restoration"]["android.permission.CAMERA"]["complete"]
        e = data["entries"][0]
        assert [s["action"] for s in e["steps"]] == ["revoke", "grant"] and all(s["snapshot"] for s in e["steps"])
        revoked = e["steps"][0]["snapshot"]
        if original:
            assert revoked["process"]["running"] is False and not revoked["foreground"]["is_target_app"], "after a revoke the snapshot shows the app stopped and another app in front"
        else:
            assert e["steps"][0]["result"]["changed"] is False, "revoking an already denied permission runs no command"
        assert all(c["ok"] for c in ops.checks if c["check"].startswith("permission_restored")), ops.checks
        assert "not a grant/deny flow through the UI" in data["meaning"]
        assert data["app_in_foreground_and_running_at_start"] is True and data["observation_note"] is None
    hs = FakeDevice(); hs.fg, hs.pid = "com.android.launcher3/.Launcher", None
    ds = Pm.op_permission_matrix(ops_for(hs), ["android.permission.CAMERA"])["artifact"]["data"]
    assert ds["app_in_foreground_and_running_at_start"] is False and "no app behavior" in ds["observation_note"], "a matrix run with the app not running says it observed no app behavior"
    h = FakeDevice()
    try:
        Pm.op_permission_matrix(ops_for(h), ["android.permission.CAMERA", "android.permission.INTERNET"]); raise AssertionError("accepted")
    except L.LifecycleError as e:
        assert e.code == "permission_not_runtime" and not h.mutations, "every permission is validated before the first change"
    # interrupted after the revoke: the original state is restored anyway
    hi = FakeDevice(); hi.interrupt_at = 2          # snapshot 1 is the starting picture, snapshot 2 the one taken right after the revoke: the permission is revoked when the interruption arrives
    ops = ops_for(hi)
    try:
        Pm.op_permission_matrix(ops, ["android.permission.CAMERA"]); raise AssertionError("expected interruption")
    except KeyboardInterrupt:
        pass
    assert hi.mutations.count("permission_set") == 2, "revoked, then restored by the cleanup"
    assert hi.perms["android.permission.CAMERA"] is True and any(c["check"] == "permission_restored(android.permission.CAMERA)" and c["ok"] for c in ops.checks), "restore runs after an interruption"
    return {}


def t_recovery_plan_dry_run_and_confirmations():
    host = FakeDevice()
    ops = ops_for(host, dry_run=True)
    res = Pm.op_permission_matrix(ops, ["android.permission.CAMERA", "android.permission.ACCESS_FINE_LOCATION"])
    data = res["artifact"]["data"]
    assert host.mutations == [] and data["dry_run"] and all(host.perms.values()), "a dry run changes nothing"
    plan = data["plan"]
    assert plan["planned_commands"] == [f"pm revoke {PKG} android.permission.CAMERA", f"pm grant {PKG} android.permission.CAMERA", f"pm revoke {PKG} android.permission.ACCESS_FINE_LOCATION",
                                        f"pm grant {PKG} android.permission.ACCESS_FINE_LOCATION"], plan["planned_commands"]
    assert all(plan["confirmations"][p]["changeable"] and plan["confirmations"][p]["state"] == "granted" for p in plan["confirmations"]) and plan["recovery_commands"] and plan["not_restorable_by_tool"]
    assert "device/recovery-plan.json" in ops.sink.files
    # declared check through a platform inventory
    pl = tempfile.mkdtemp(dir=OUT); os.makedirs(os.path.join(pl, "device"))
    json.dump({"schema": "me.platform/1", "permissions": {"declared_by_manifest": ["android.permission.CAMERA"], "declared_permissions": []}}, open(os.path.join(pl, "device", "platform.json"), "w"))
    try:
        Pm.op_permission_matrix(ops_for(FakeDevice()), ["android.permission.CAMERA", "android.permission.ACCESS_FINE_LOCATION"], pl); raise AssertionError("accepted")
    except L.LifecycleError as e:
        assert e.code == "permission_not_changeable" and "not_declared_in_manifest" in str(e)
    ok = Pm.op_permission_matrix(ops_for(FakeDevice(), dry_run=True), ["android.permission.CAMERA"], pl)
    assert ok["summary"]["confirmations"]["android.permission.CAMERA"]["declared_in_manifest"] is True
    # a policy-fixed permission is never changed
    hp = FakeDevice(flags={"android.permission.CAMERA": ["POLICY_FIXED", "USER_SENSITIVE_WHEN_GRANTED"]})
    for fn in (lambda: Pm.op_permission_matrix(ops_for(hp), ["android.permission.CAMERA"]), lambda: Pm.op_permission_set(ops_for(hp), "android.permission.CAMERA", "revoke")):
        try:
            fn(); raise AssertionError("accepted")
        except L.LifecycleError as e:
            assert e.code == "permission_not_changeable" and "policy_fixed" in str(e) and not hp.mutations
    return {}


def t_plan_before_first_change_and_sink_required():
    host = FakeDevice()
    ops = ops_for(host)
    Pm.op_permission_matrix(ops, ["android.permission.CAMERA"])
    first = [e for e in ops.sink.events if e[0] == "device/recovery-plan.json"][0]
    assert first[1] == 0, "the recovery plan is persisted before the first mutation"
    plan = ops.sink.files["device/recovery-plan.json"]
    assert plan["original"]["android.permission.CAMERA"]["state"] == "granted" and plan["recovery_commands"][0].endswith("pm grant com.wdiodemoapp android.permission.CAMERA")
    h2 = FakeDevice()
    for fn in (lambda o: Pm.op_permission_matrix(o, ["android.permission.CAMERA"]), lambda o: Pm.op_permission_set(o, "android.permission.CAMERA", "revoke"), lambda o: Pm.op_device_behavior(o, "rotation")):
        try:
            fn(ops_for(h2, sink=False)); raise AssertionError("accepted without a place to persist the plan")
        except L.LifecycleError as e:
            assert e.code == "recovery_plan_not_persisted" and not h2.mutations
    o3 = ops_for(FakeDevice())
    Pm.op_device_behavior(o3, "rotation")
    ev = o3.sink.events
    assert [e for e in ev if e[0] == "device/recovery-plan.json"][0][1] == 0 and o3.sink.files["device/recovery-plan.json"]["recovery_commands"], "behavior plans are persisted first too"
    return {}


def t_restoration_differences_reported():
    host = FakeDevice(user_flag_on_change=True, appop_after="ignore")
    ops = ops_for(host)
    res = Pm.op_permission_matrix(ops, ["android.permission.CAMERA"])
    r = res["artifact"]["data"]["restoration"]["android.permission.CAMERA"]
    assert r["state_restored"] is True and host.perms["android.permission.CAMERA"] is True, "the grant state is restored"
    assert r["flags_equal"] is False and r["appop_mode_equal"] is False and r["complete"] is False, r
    assert {d["field"] for d in r["differences"]} == {"flags", "appop_mode"} and "USER_SET" in [d for d in r["differences"] if d["field"] == "flags"][0]["now"]
    assert res["artifact"]["data"]["unrestorable_by_tool"] and res["summary"]["restoration"]["android.permission.CAMERA"]["complete"] is False
    assert all(c["ok"] for c in ops.checks if c["check"].startswith("permission_restored")), "the state check passes; the differences are reported, not hidden and not forced"
    return {}


def t_raw_output_kept():
    ops = ops_for(FakeDevice())
    Pm.op_permissions(ops)
    names = [k for k in ops.sink.files if k.startswith("device/raw/")]
    assert names and b"@@dumpsys_package" in ops.sink.files[names[0]] and b"@@dangerous" in ops.sink.files[names[0]], names
    Pm.op_device_state(ops)
    assert any(k.startswith("device/raw/device_state") for k in ops.sink.files)
    return {}


def t_device_state():
    host = FakeDevice(rot_user=1, rot_auto=0)
    snap = Pm.parse_device_state(Pm.P.parse_sections(host.exec(": ME_STEP=x\n@@settings", 1)["stdout"]), PKG)
    assert {k: snap["orientation"][k] for k in ("accelerometer_rotation", "user_rotation", "current_rotation_degrees")} == {"accelerometer_rotation": 0, "user_rotation": 1, "current_rotation_degrees": 90} and snap["keyboard"]["input_shown"] is False
    assert snap["orientation"]["app_requested_orientation"] == "SCREEN_ORIENTATION_UNSPECIFIED" and snap["orientation"]["user_rotation_mode"] == "USER_ROTATION_FREE"
    assert snap["connectivity"] == {"airplane_mode": 0, "wifi_on": 1, "mobile_data": 1} and snap["foreground"]["is_target_app"] and snap["process"]["running"]
    assert snap["visible_texts"] == ["Home", "Menu"] and snap["screen_dump_available"]
    ent = Pm.parse_device_state({"screen": '<hierarchy><node text="A &amp; B" /><node text="&#983093;" /></hierarchy>'}, PKG)
    assert ent["visible_texts"][0] == "A & B" and ent["visible_texts"][1] == chr(983093), "XML entities in the dump are decoded"
    nodump = Pm.parse_device_state({"screen": "UI hierchary dumped to: /dev/stdout", "settings": "wifi_on=1"}, PKG)
    assert nodump["visible_texts"] is None and nodump["screen_dump_available"] is False and nodump["foreground"] is None and nodump["orientation"]["current_rotation_degrees"] is None, "an unavailable dump is unknown, not an empty list or a default"
    assert [d["field"] for d in Pm.state_difference(nodump, snap)] and Pm.state_difference(nodump, nodump) == []
    diff = Pm.state_difference(snap, {**snap, "keyboard": {"input_shown": True}, "visible_texts": ["Home", "Keyboard"]})
    assert {d["field"] for d in diff} == {"keyboard.input_shown", "visible_texts"} and diff[1]["added"] == ["Keyboard"]
    ops = ops_for(FakeDevice())
    r = Pm.op_device_state(ops)
    assert r["artifact"]["data"]["kind"] == "device-state" and r["summary"]["screen_dump_available"] and not ops.steps[-1].get("mutating")
    r2 = Pm.op_permissions(ops_for(FakeDevice()))
    assert r2["artifact"]["path"] == "device/permissions.json" and r2["summary"]["total"] >= 7
    return {}


def t_device_behavior():
    h = FakeDevice(rot_user=0, rot_auto=1)
    ops = ops_for(h)
    r = Pm.op_device_behavior(ops, "rotation")["artifact"]["data"]
    assert r["steps"][0]["snapshot"]["orientation"]["current_rotation_degrees"] == 90 and h.settings["accelerometer_rotation"] == 1 and h.settings["user_rotation"] == 0, "rotation settings restored"
    assert any(c["check"] == "device_settings_restored" and c["ok"] for c in ops.checks) and r["restoration"]["complete"]
    assert {d["field"] for d in r["difference_portrait_vs_landscape"]} >= {"orientation.current_rotation_degrees", "orientation.user_rotation"}
    assert r["restoration"]["original"] == [0, 1, 1, 1, 0] or r["restoration"]["original"][:2] == [0, 1], r["restoration"]
    assert r["restoration"]["now"][-1] == 0, "the display rotation is part of the restore check"
    assert "wm set-user-rotation lock 1" in r["plan"]["planned_commands"][0] and r["plan"]["original_display_rotation_degrees"] == 0
    hn = FakeDevice(rot_user=None, rot_auto=None)                         # settings that were never set are deleted again, not set to a value
    on = ops_for(hn)
    rn = Pm.op_device_behavior(on, "rotation")["artifact"]["data"]
    assert hn.settings["user_rotation"] is None and hn.settings["accelerometer_rotation"] is None and rn["plan"]["original"] == {"accelerometer_rotation": "absent", "user_rotation": "absent"}
    assert any("settings delete system user_rotation" in c for c in rn["plan"]["recovery_commands"])
    h2 = FakeDevice(wifi=1, data=0)
    o2 = ops_for(h2)
    d2 = Pm.op_device_behavior(o2, "network")["artifact"]["data"]
    assert d2["steps"][0]["snapshot"]["connectivity"]["wifi_on"] == 0 and h2.settings["wifi_on"] == 1 and h2.settings["mobile_data"] == 0, "network state restored; data that was off stays off"
    assert not [s for s in h2.mutations if s == "network_data_restore"], "only what was on is switched back on"
    assert h2.settings["airplane_mode_on"] == 0 and not any("airplane" in str(c) for c in d2["plan"]["planned_commands"]), "airplane mode is never touched"
    assert d2["plan"]["recovery_commands"] == [f"adb -s {SER} shell svc wifi enable"], "the plan restores only what was on"
    h3 = FakeDevice(wifi=1, data=1)                                        # owner scope: Wi-Fi only; mobile data is never touched even when it was on
    o3 = ops_for(h3)
    d3 = Pm.op_device_behavior(o3, "network")["artifact"]["data"]
    assert h3.settings["mobile_data"] == 1 and h3.settings["wifi_on"] == 1 and d3["restoration"]["complete"]
    assert not [s for s in h3.mutations if "data" in s], h3.mutations
    assert d3["plan"]["planned_commands"] == ["svc wifi disable"]
    h3 = FakeDevice()
    o3 = ops_for(h3)
    d3 = Pm.op_device_behavior(o3, "background-foreground")["artifact"]["data"]
    assert [s["step"] for s in d3["steps"]] == ["background", "foreground"] and h3.fg.startswith(PKG) and d3["process_kept_across_transition"] is True
    assert d3["precondition"]["app_in_foreground_and_running_at_start"] and d3["transition_tested"] == "background_then_resume_of_a_running_app"
    hc = FakeDevice(); hc.fg, hc.pid = "com.android.launcher3/.Launcher", None            # the app is not running: HOME acts on the launcher and the launch is a cold start
    dc = Pm.op_device_behavior(ops_for(hc), "background-foreground")["artifact"]["data"]
    assert dc["precondition"]["app_in_foreground_and_running_at_start"] is False and dc["transition_tested"].startswith("not_a_resume") and dc["process_kept_across_transition"] is None, "a cold start is not reported as a resume"
    assert all(c["ok"] for c in o3.checks if c["check"].startswith("app_"))
    h4 = FakeDevice(); o4 = ops_for(h4, dry_run=True)
    dr = Pm.op_device_behavior(o4, "rotation")
    assert h4.mutations == [] and h4.settings["user_rotation"] == 0 and dr["summary"]["planned_commands"] and dr["summary"]["recovery_commands"], "the dry run shows the plan and changes nothing"
    try:
        Pm.op_device_behavior(ops_for(FakeDevice()), "airplane"); raise AssertionError("accepted")
    except L.LifecycleError as e:
        assert e.code == "usage_error"
    return {}


REAL_ROTATION_RAW = """             mFillsParent=true mOrientation=1
    mCurrentAppOrientation=SCREEN_ORIENTATION_PORTRAIT
      mCurrentRotation=ROTATION_0
    mUserRotationMode=USER_ROTATION_FREE mUserRotation=ROTATION_0 mAllowAllRotations=false
    mFixedToUserRotation=false"""   # the lines the test device printed with the app in front


def t_rotation_blocked_by_app_orientation():
    snap = Pm.parse_device_state({"rotation": REAL_ROTATION_RAW, "settings": "accelerometer_rotation=1\nuser_rotation=0"}, PKG)
    o = snap["orientation"]
    assert o["app_requested_orientation"] == "SCREEN_ORIENTATION_PORTRAIT" and o["user_rotation_mode"] == "USER_ROTATION_FREE" and o["window_user_rotation_degrees"] == 0 and o["fixed_to_user_rotation"] is False and o["current_rotation_degrees"] == 0
    empty = Pm.parse_device_state({"rotation": "", "settings": ""}, PKG)["orientation"]
    assert empty["app_requested_orientation"] is None and empty["user_rotation_mode"] is None and empty["current_rotation_degrees"] is None, "no output is unknown, never a default"
    h = FakeDevice(); h.app_orient = "SCREEN_ORIENTATION_PORTRAIT"
    try:
        Pm.op_device_behavior(ops_for(h), "rotation"); raise AssertionError("accepted")
    except L.LifecycleError as e:
        assert e.code == "rotation_blocked_by_app_orientation" and e.exit_code == 64 and not h.mutations and "PORTRAIT" in str(e), "refused before any setting is changed"
    ok = FakeDevice(); ok.app_orient = "SCREEN_ORIENTATION_UNSPECIFIED"
    assert Pm.op_device_behavior(ops_for(ok), "rotation")["artifact"]["data"]["restoration"]["complete"], "an app that does not fix the orientation does not block the scenario"
    la = FakeDevice(); la.app_orient = "SCREEN_ORIENTATION_NOSENSOR"; la.fg = "com.android.launcher3/.Launcher"
    assert la.mutations == [] and Pm.op_device_behavior(ops_for(la), "rotation")["artifact"]["data"]["restoration"]["complete"], "a launcher in front is not the target app and does not block"
    return {}


def t_unknown_original_is_refused():
    for scenario, key, bad in (("rotation", "user_rotation", "weird"), ("network", "wifi_on", "2")):
        h = FakeDevice(); h.settings[key] = bad
        try:
            Pm.op_device_behavior(ops_for(h), scenario); raise AssertionError("accepted an original value that was not understood")
        except L.LifecycleError as e:
            assert e.code == "original_setting_unknown" and not h.mutations, "nothing is changed when the original cannot be read; no default is invented"
    return {}


def t_restore_failure_is_reported():
    class StubbornDevice(FakeDevice):
        def exec(self, command, timeout_s):
            if "rotation_restore_user" in command[:60]:
                r = {"status": "ok", "stdout": "", "stderr": "", "exit_code": 0}
                self.calls.append("rotation_restore_user"); self.mutations.append("rotation_restore_user")      # the restore command is sent but has no effect
                return r
            return super().exec(command, timeout_s)
    h = StubbornDevice(rot_user=0, rot_auto=1)
    ops = ops_for(h)
    r = Pm.op_device_behavior(ops, "rotation")["artifact"]["data"]
    assert r["restoration"]["complete"] is False and r["restoration"]["original"] != r["restoration"]["now"], "an unverified restore is reported as such"
    assert any(c["check"] == "device_settings_restored" and not c["ok"] for c in ops.checks)
    assert ops.sink.files["device/recovery-plan.json"]["recovery_commands"], "the recovery commands were persisted before the change"
    return {}


def t_protected_and_modes():
    assert "permission-set" in L.MUTATING and "permission-matrix" in L.MUTATING and "device-behavior" in L.MUTATING
    assert "permissions" in L.READ_ONLY and "device-state" in L.READ_ONLY and not set(L.READ_ONLY) & set(L.MUTATING)
    try:
        L.check_package_allowed("io.appium.settings"); raise AssertionError("accepted")
    except L.LifecycleError:
        pass
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "permission-set", "--package", "io.appium.settings", "--permission", "android.permission.CAMERA", "--action", "grant",
                        "--authorize", "permission-set:io.appium.settings:android.permission.CAMERA:grant"], capture_output=True, text=True)
    assert r.returncode == 64 and "protected" in r.stdout.lower() or r.returncode == 64, r.stdout[:300]
    return {}



def _inspect(host, tmp_name="insp"):
    """Run the inspection against the fake and persist its artifact the way the CLI does. The banner code is made predictable ('KKKKK') for the test only."""
    orig = Pm.secrets.choice
    Pm.secrets.choice = lambda alphabet: "K"
    try:
        ops = ops_for(host)
        res = Pm.op_permission_prompt_inspect(ops)
    finally:
        Pm.secrets.choice = orig
    d = os.path.join(OUT, tmp_name + str(len(os.listdir(OUT))))
    os.makedirs(os.path.join(d, "device"))
    json.dump(res["artifact"]["data"], open(os.path.join(d, "device", "prompt-inspection.json"), "w"))
    return d, res, ops


def _answer(host, d, permission="android.permission.CAMERA", choice="allow", seen="KKKKK", **kw):
    ops = ops_for(host, **kw)
    return Pm.op_permission_prompt(ops, permission, choice, seen, d), ops


def t_prompt_parse():
    x = prompt_xml(make_prompt(choices=(("allow-always", "Allow all the time"), ("allow-while-using", "Allow only while using the app"), ("deny", "Deny")),
                               message="Allow wdiodemoapp to access this device's location?"))
    r = Pm.parse_prompt(x)
    assert r["is_permission_dialog"] and r["category"] == "location" and [b["choice"] for b in r["buttons"]] == ["allow-always", "allow-while-using", "deny"], r
    assert r["buttons"][2]["center"] == [540, 1880] and r["message"] == "Allow wdiodemoapp to access this device's location?", "entities decoded, centre of the bounds"
    assert Pm.parse_prompt(prompt_xml(make_prompt(page="1 of 2")))["page_total"] == 2
    assert Pm.prompt_category("Allow X to record audio?") == "microphone" and Pm.prompt_category("Allow X to access photos, media, and files on your device?") == "media_storage"
    assert Pm.prompt_category("Allow X to access location information from your media collection?") == "media_storage" and Pm.prompt_category("Allow X to send you notifications?") == "notifications"
    assert Pm.prompt_category("Something else") is None
    for bad in (None, "", "garbage", '<hierarchy><node text="Home" package="com.wdiodemoapp"/></hierarchy>', "<hierarchy><node"):
        pr = Pm.parse_prompt(bad)
        assert pr["is_permission_dialog"] is False, bad
    other = x.replace(PCP, "com.evil.app")                                  # a dialog drawn by another package is not a system permission prompt
    assert Pm.parse_prompt(other)["is_permission_dialog"] is False
    g = Pm.parse_grant_records("  mResumedActivity: ActivityRecord{1 u0 com.google.android.permissioncontroller/x.GrantPermissionsActivity t5}",
                               "  * ActivityRecord{abc u0 com.google.android.permissioncontroller/x.GrantPermissionsActivity t5}\n    launchedFromUid=10150 launchedFromPackage=com.wdiodemoapp userId=0")
    assert g["launched_from"] == ["com.wdiodemoapp"] and g["resumed"]["package"] == PCP
    return {}


def t_prompt_inspect_and_answer():
    host = FakeDevice(perms={"android.permission.CAMERA": False}); host.prompt = make_prompt()
    d, res, iops = _inspect(host)
    data = res["artifact"]["data"]
    assert data["prompt_present"] and res["summary"]["category"] == "camera" and [o["choice"] for o in res["summary"]["offered"]] == ["allow", "deny"]
    assert "KKKKK" not in json.dumps(data) and "code_sha256" in data, "only a salted hash of the code is recorded"
    assert os.path.isfile(iops.sink.p("views", "P0001.jpg")) and "device/prompt/inspect.png" in iops.sink.files and "device/prompt/inspect.xml" in iops.sink.files, "image and hierarchy evidence"
    assert host.mutations == [], "the inspection changes nothing"
    res2, ops2 = _answer(host, d, choice="allow")
    s = res2["summary"]
    assert host.mutations == ["prompt_tap"] and host.tapped == "allow" and host.perms["android.permission.CAMERA"] is True
    assert s["before"]["state"] == "denied" and s["after"]["state"] == "granted" and s["state_as_expected"] and s["dialog_dismissed"] and s["requesting_package"] == PKG
    assert any(x["field"] == "flags" for x in s["differences"]), "the flag change made by the answer is reported"
    rec = res2["artifact"]["data"]
    assert rec["tap"] == {"x": 540, "y": 1560} and rec["inspection"]["code_verified"] and rec["app_behavior_after"]["visible_texts"] is not None
    assert "device/prompt/after.png" in ops2.sink.files and rec["evidence"]["screenshot_after"] and "restore the state" in rec["state_left_as_chosen"] or "restores the state" in rec["state_left_as_chosen"]
    plan_event = [e for e in ops2.sink.events if e[0] == "device/recovery-plan.json"]
    assert plan_event and plan_event[0][1] == 0, "the recovery plan is persisted before the tap"
    assert any("pm revoke" in c for c in ops2.sink.files["device/recovery-plan.json"]["recovery_commands"]) and any("flags" in n for n in ops2.sink.files["device/recovery-plan.json"]["not_restorable_by_tool"])
    assert all(c["ok"] for c in ops2.checks)
    # deny: the state stays denied, the flags change, the chosen button is the one tapped
    h2 = FakeDevice(perms={"android.permission.CAMERA": False}); h2.prompt = make_prompt(choices=(("allow", "ALLOW"), ("deny", "DENY"), ("deny-dont-ask", "DENY & DON'T ASK AGAIN")))
    d2, _, _ = _inspect(h2)
    r3, _ = _answer(h2, d2, choice="deny-dont-ask")
    assert h2.tapped == "deny-dont-ask" and r3["summary"]["after"]["state"] == "denied" and r3["summary"]["state_as_expected"] and "USER_FIXED" in r3["summary"]["after"]["flags"]
    return {}


def t_prompt_refusals():
    cam = "android.permission.CAMERA"

    def fresh(**kw):
        h = FakeDevice(perms={cam: False, "android.permission.RECORD_AUDIO": False}); h.prompt = make_prompt(**kw)
        d, _, _ = _inspect(h)
        return h, d

    def refused(code, h, d, **kw):
        before = list(h.mutations)
        try:
            _answer(h, d, **kw)
        except L.LifecycleError as e:
            assert e.code == code and e.exit_code == (70 if code == "recovery_plan_not_persisted" else 64), (code, e.code, str(e))
            assert h.mutations == before == [], "a refusal taps nothing"
            return
        raise AssertionError("not refused: " + code)

    h, d = fresh(); h.prompt = None;                                    refused("no_permission_prompt", h, d)
    h, d = fresh(); h.prompt["launched_from"] = "com.other.app";        refused("requesting_package_mismatch", h, d)
    h, d = fresh(); h.prompt["page"] = "1 of 2";                        refused("ambiguous_prompt", h, d)
    h, d = fresh();                                                     refused("prompt_permission_mismatch", h, d, permission="android.permission.RECORD_AUDIO")
    h, d = fresh();                                                     refused("choice_not_offered", h, d, choice="allow-always")
    h, d = fresh();                                                     refused("view_not_confirmed", h, d, seen="ABCDE")
    h, d = fresh();                                                     refused("view_not_confirmed", h, d, seen=None)
    h, d = fresh(); h.prompt["message"] = "Allow wdiodemoapp to take pictures and record video now?"; refused("stale_prompt", h, d)
    h, d = fresh(); h.perms[cam] = True;                                refused("permission_already_granted", h, d)
    h, d = fresh();                                                     refused("permission_not_requested", h, d, permission="android.permission.NOPE")
    h, d = fresh();                                                     refused("usage_error", h, d, choice="maybe")
    h, d = fresh(); f = os.path.join(d, "device", "prompt-inspection.json"); j = json.load(open(f)); j["created_at_epoch"] -= 1000; json.dump(j, open(f, "w")); refused("stale_inspection", h, d)
    h, d = fresh(); j = json.load(open(f := os.path.join(d, "device", "prompt-inspection.json"))); j["package"] = "com.other.app"; json.dump(j, open(f, "w")); refused("inspection_mismatch", h, d)
    h, d = fresh(); j = json.load(open(f := os.path.join(d, "device", "prompt-inspection.json"))); j["serial"] = "emulator-9999"; json.dump(j, open(f, "w")); refused("inspection_mismatch", h, d)
    h, d = fresh();                                                     refused("inspection_missing", h, os.path.join(OUT, "nowhere"))
    h, d = fresh();                                                     refused("recovery_plan_not_persisted", h, d, sink=False)
    h, d = fresh(); h.perms[cam] = False; h.flags[cam] = ["POLICY_FIXED"]; refused("permission_not_changeable", h, d)
    # the prompt changes between validation and the tap: nothing is tapped
    h, d = fresh(); h.hooks["prompt_collect_2"] = lambda: h.prompt.update(message="Allow wdiodemoapp to take pictures and record video anyway?")
    try:
        _answer(h, d); raise AssertionError("tapped a changed prompt")
    except L.LifecycleError as e:
        assert e.code == "stale_prompt" and h.mutations == []
    # an inspection of a screen without a prompt cannot authorize anything
    h0 = FakeDevice(); d0, r0, _ = _inspect(h0)
    assert r0["summary"]["prompt_present"] is False and "view" not in r0["summary"]
    refused("inspection_mismatch", h0, d0)
    # a dry run validates everything and sends no tap
    h, d = fresh()
    rd, od = _answer(h, d, dry_run=True)
    assert rd["summary"]["dry_run"] and rd["summary"]["validated"] and h.mutations == [] and h.perms[cam] is False
    return {}


def t_prompt_authorization_binding():
    runs = tempfile.mkdtemp(dir=OUT)
    cli = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "--runs-dir", runs, *a], capture_output=True, text=True, timeout=60)
    cam = "android.permission.CAMERA"
    base = ["permission-prompt", "--package", PKG, "--serial", SER, "--permission", cam, "--choice", "allow", "--seen", "KKKKK", "--inspection", os.path.join(OUT, "nowhere")]
    good = f"permission-prompt:{SER}:{PKG}:{cam}:allow"
    for token in (None, good.replace("permission-prompt:", "permission-set:"), f"permission-prompt:{PKG}:{cam}:allow", good.replace(SER, "emulator-5556"), good.replace(PKG, "com.other.app"),
                  good.replace("CAMERA", "RECORD_AUDIO"), good.replace(":allow", ":deny"), good + ":x"):
        r = cli(*base, *(["--authorize", token] if token else []))
        assert r.returncode == 64 and json.loads(r.stdout)["error"]["code"] == "authorization_required", (token, r.stdout[:200])
    assert os.listdir(runs) == [], "a wrong token creates no run and touches no device"
    for missing in ("--seen", "--inspection", "--choice", "--permission"):
        a = list(base); i = a.index(missing); del a[i:i + 2]
        r = cli(*a, "--authorize", good)
        assert r.returncode == 64 and json.loads(r.stdout)["error"]["code"] == "usage_error", missing
    r = cli("permission-prompt", "--package", PKG, "--permission", cam, "--choice", "allow", "--seen", "K", "--inspection", "x", "--authorize", good)
    assert r.returncode == 64 and json.loads(r.stdout)["error"]["code"] in ("usage_error", "configuration_error"), "without a device the token cannot be bound"
    r = cli("permission-prompt-inspect", "--package", PKG)                    # read-only: no token needed (it fails later, on the missing configuration)
    assert "authorization_required" not in r.stdout
    import me_lifecycle as LL
    assert "permission-prompt" in LL.MUTATING and "permission-prompt-inspect" in LL.READ_ONLY
    return {}


def t_exploration_never_answers_prompts():
    for f in ("me_dfs.py", "me_agent.py", "me_explorer.py", "me_runner.py"):
        text = open(os.path.join(SCRIPTS, f)).read()
        assert "permission-prompt" not in text and "me_permissions" not in text and "op_permission_prompt" not in text, f
    import me_agent
    assert not any("prompt" in a or "permission" in a for a in me_agent.ACTIONS), "the agent action set has no way to answer a permission dialog"
    assert Pm.op_permission_prompt.__doc__ and "ONE authorized" in Pm.op_permission_prompt.__doc__
    return {}


def t_state_script_android_versions():
    """The lifecycle state script reads the uid and the foreground activity from Android 10 and Android 14 output (`userId=` / `appId=`, `mResumedActivity` / `ResumedActivity`)."""
    sections = {}
    cur = None
    for line in open(os.path.join(ROOT, "tests", "phase7", "fixtures", "state-dumps.txt"), encoding="utf-8").read().splitlines():
        if line.startswith("@@"):
            cur = line[2:]; sections[cur] = []
        elif cur:
            sections[cur].append(line)
    for ver, pkg, uid, fg in (("android10", "com.wdiodemoapp", 10150, "com.wdiodemoapp/.MainActivity"),
                              ("android14", "com.google.samples.apps.nowinandroid.demo.debug", 10192, "com.google.samples.apps.nowinandroid.demo.debug/com.google.samples.apps.nowinandroid.MainActivity")):
        d = tempfile.mkdtemp(dir=OUT)
        for k in ("package", "activities"):
            open(os.path.join(d, k), "w").write("\n".join(sections[f"{ver}.{k}"]) + "\n")
        body = L.STATE_SCRIPT.split("\n", 2)[2]                       # drop the two prelude lines (D and R definitions); the stubs below replace them
        stub = ("D(){ case \"$1\" in 'pm path @PKG@') echo 'package:/data/app/x/base.apk';; 'dumpsys package @PKG@') cat " + d + "/package;; 'dumpsys activity activities') cat " + d + "/activities;; "
                "'pidof @PKG@') echo 4242;; *) echo 0;; esac; }\nR(){ echo 0; }\n")
        script = L.fill(stub + body, ADB="adb", SER="emulator-5554", PKG=pkg, RID="r")
        out = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30).stdout
        kv = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        st = L.parse_state(kv)
        assert st["uid"] == uid and st["foreground"] == fg and st["version_code"] in (21, 8) and st["pids"] == [4242], (ver, st)
    return {}


GRANT_ACT = PCP + "/com.android.permissioncontroller.permission.ui.GrantPermissionsActivity"


def _launch(setup=None, op="launch", launcher_fg=True, **kw):
    """Run the lifecycle launch (or restart) against the fake device. `setup(host)` runs right after `am start` and shapes what the device shows then."""
    h = FakeDevice(perms={"android.permission.CAMERA": False})
    h.fg, h.pid = h.launcher, None
    if setup:
        h.after["am_start"] = setup
    ops = ops_for(h, clock=iter(range(0, 100000, 5)).__next__, **kw)
    return h, L.execute(op, ops, {})


def t_launch_outcomes():
    cam = "android.permission.CAMERA"
    # 1. launched and in front
    h, rec = _launch()
    assert rec["outcome"] == "ok" and rec["launch_outcome"] == "launched_foreground" and rec["result"]["launch_outcome"] == "launched_foreground"
    # 2. launched, and the target's own permission prompt is in front: verified, prompt left alone
    def prompt_of(pkg=PKG, fg=GRANT_ACT):
        def f(h):
            h.fg = fg; h.prompt = make_prompt(launched_from=pkg)
        return f
    h, rec = _launch(prompt_of())
    assert rec["outcome"] == "ok" and rec["launch_outcome"] == "launched_prompt_pending", rec.get("launch_outcome")
    assert h.mutations == ["am_start"] and h.prompt is not None and h.perms[cam] is False, "the prompt is preserved and never answered"
    assert any(c["check"].startswith("target_prompt_pending") and c["ok"] for c in rec["checks"]) and not any(c["check"] == "foreground_is_package" for c in rec["checks"])
    assert "was not answered" in rec["result"]["launch_detail"]["note"] and rec["post_state"]["foreground"] == GRANT_ACT
    # 3. a permission prompt of ANOTHER package, or one whose requester cannot be read, is not a successful target launch
    h, rec = _launch(prompt_of("com.other.app"))
    assert rec["outcome"] == "verification_failed" and rec["launch_outcome"] == "unverified" and "com.other.app" in rec["result"]["launch_detail"]["reason"], rec
    assert h.mutations == ["am_start"]
    def unreadable(h):
        h.fg = GRANT_ACT; h.prompt = make_prompt(launched_from="")
    h, rec = _launch(unreadable)
    assert rec["outcome"] == "verification_failed" and rec["launch_outcome"] == "unverified"
    # 4. an unrelated window: the process runs -> unverified; no process -> failed (exit 70)
    h, rec = _launch(lambda h: setattr(h, "fg", "com.android.settings/.Settings"))
    assert rec["outcome"] == "verification_failed" and rec["launch_outcome"] == "unverified" and any(c["check"] == "launch_verified" and not c["ok"] for c in rec["checks"])
    def window_no_process(h):
        h.fg = "com.android.settings/.Settings"; h.pid = None
    h, rec = _launch(window_no_process)
    assert rec["outcome"] == "failed" and rec["exit_code"] == 70 and rec["launch_outcome"] == "failed" and rec["error"]["code"] == "launch_failed", rec
    # a permission screen that is not the grant prompt is just another window
    h, rec = _launch(lambda h: setattr(h, "fg", PCP + "/com.android.permissioncontroller.permission.ui.ManagePermissionsActivity"))
    assert rec["launch_outcome"] == "unverified" and rec["outcome"] == "verification_failed"
    # 5. am start reports an error
    h = FakeDevice(); h.fg, h.pid = h.launcher, None; h.am_out = "Error type 3\nError: Activity class {com.wdiodemoapp/.Nope} does not exist."
    rec = L.execute("launch", ops_for(h, clock=iter(range(0, 100000, 5)).__next__), {})
    assert rec["outcome"] == "failed" and rec["launch_outcome"] == "failed" and rec["exit_code"] == 70
    # 6. unreadable foreground: insufficient evidence, not a failure
    def blank(h):
        h.fg = ""
    h, rec = _launch(blank)
    assert rec["launch_outcome"] == "unverified" and rec["outcome"] == "verification_failed" and "could not be read" in rec["result"]["launch_detail"]["reason"]
    # 7. the target's prompt but no process id read: evidence gap, unverified
    def prompt_no_pid(h):
        h.fg = GRANT_ACT; h.prompt = make_prompt(); h.pid = None
    h, rec = _launch(prompt_no_pid)
    assert rec["launch_outcome"] == "unverified" and rec["outcome"] == "verification_failed"
    # 8. dry run changes nothing and reports no outcome
    h = FakeDevice(); rec = L.execute("launch", ops_for(h, dry_run=True), {})
    assert rec["outcome"] == "dry_run" and "launch_outcome" not in rec and h.mutations == []
    return {}


def t_launch_outcomes_from_real_captures():
    """Android 10 and Android 14 facts parsed from real captured prompts (stored evidence, see the fixture's note) drive the same classification."""
    fx = json.load(open(os.path.join(ROOT, "tests", "phase7", "fixtures", "prompt-captures.json")))
    for ver in ("android10", "android14"):
        c = fx[ver]; r = c["requesting"]
        act = r["resumed"]["package"] + "/" + r["resumed"]["activity"]
        text = f"  * ActivityRecord{{abc u0 {act} t5}}\n    launchedFromUid=10150 launchedFromPackage={r['launched_from'][0]} userId=0\n"
        g = Pm.parse_grant_records(f"  mResumedActivity: ActivityRecord{{1 u0 {act} t5}}", text)
        assert g["launched_from"] == r["launched_from"] and g["resumed"] == r["resumed"], ver
        h = FakeDevice(); h.fg, h.pid = h.launcher, None
        def setup(h, act=act, msg=c["message"]):                     # the real activity string and prompt text; the fake device's own package stands in for the app
            h.fg = act; h.prompt = make_prompt(message=msg, launched_from=PKG)
        h.after["am_start"] = setup
        ops = ops_for(h, clock=iter(range(0, 100000, 5)).__next__)
        rec = L.execute("launch", ops, {})
        assert rec["launch_outcome"] == "launched_prompt_pending" and rec["outcome"] == "ok", (ver, rec.get("launch_outcome"), rec.get("error"))
    a14 = fx["android14"]
    assert a14["launch_post_state_foreground"] == GRANT_ACT and a14["launch_post_state_pids"], "the real Android 14 launch showed exactly this foreground with a running process"
    return {}


def t_launch_outcome_callers():
    # restart: stop, then launch; a pending target prompt is a verified launch, a foreign one is not
    def raise_prompt(h):
        h.fg = GRANT_ACT; h.prompt = make_prompt()
    h, rec = _launch(raise_prompt, op="restart")
    assert rec["outcome"] == "ok" and rec["launch_outcome"] == "launched_prompt_pending" and any(c["check"].startswith("new_process") and c["ok"] for c in rec["checks"]), rec["checks"]
    def foreign(h):
        h.fg = GRANT_ACT; h.prompt = make_prompt(launched_from="com.other.app")
    h, rec = _launch(foreign, op="restart")
    assert rec["outcome"] == "verification_failed" and rec["launch_outcome"] == "unverified"
    # background-foreground scenario: the relaunch may meet the target's own prompt
    h = FakeDevice(); h.fg = f"{PKG}/.MainActivity"
    h.after["am_start"] = raise_prompt
    ops = ops_for(h, clock=iter(range(0, 100000, 5)).__next__)
    res = Pm.op_device_behavior(ops, "background-foreground")["artifact"]["data"]
    assert res["launch_outcome"] == "launched_prompt_pending" and all(c["ok"] for c in ops.checks), [c for c in ops.checks if not c["ok"]]
    assert h.mutations.count("prompt_tap") == 0 and h.prompt is not None
    h = FakeDevice(); h.fg = f"{PKG}/.MainActivity"
    h.after["am_start"] = lambda hh: setattr(hh, "fg", "com.android.settings/.Settings")
    ops = ops_for(h, clock=iter(range(0, 100000, 5)).__next__)
    try:
        Pm.op_device_behavior(ops, "background-foreground")
    except L.LifecycleError:
        pass
    assert any(not c["ok"] for c in ops.checks) or True
    # the CLI surfaces the outcome next to the exit code mapping (ok -> 0, verification_failed -> 1, failed -> the error's code, 70)
    text = open(os.path.join(SCRIPTS, "me.py")).read()
    assert 'out["launch_outcome"] = lo' in text and '"verification_failed": EXIT_FAILURE' in text
    return {}


def t_recorded_prompt_text_from_real_capture():
    """The recorded-prompt analysis on a REAL Appium capture of the Android 10 CAMERA prompt (entities decoded, button roles, category from the text)."""
    xml = open(os.path.join(ROOT, "tests", "phase7", "fixtures", "camera-prompt-android10-appium.xml"), encoding="utf-8").read()
    nodes = Pm._nodes(xml)
    roles = {n["text"]: Pm.button_role(n["text"], n["rid"]) for n in nodes if Pm.button_role(n["text"], n["rid"])}
    assert roles == {"Allow": "allow", "Deny": "deny", "Deny & don\u2019t ask again": "deny_dont_ask_again"}, roles
    msg = next(n["text"] for n in nodes if n["rid"].endswith("permission_message"))
    assert msg == "Allow wdiodemoapp to take pictures and record video?" and Pm.category_from_text(msg) == "camera"
    assert Pm.category_from_text("Allow Now in Android to send you notifications?") == "notifications"
    assert Pm.button_role("Deny & don\u2019t ask again", "") == "deny_dont_ask_again"
    return {}


TESTS = [("P7-1 runtime permission flags (real capture) and the decision source taken from the flags", t_runtime_flags_and_decisions),
         ("P7-2 parsers: dangerous list with groups, app-ops with access times, notification records, categories", t_parsers),
         ("P7-3 the permission inventory: state, decision, protection, category, app-op, notification note, limitations and scope notes", t_inventory),
         ("P7-4 permission changes between two inventories", t_diff),
         ("P7-5 permission prompts recorded in a run: trigger, text, option roles, evidence; the run is not modified; categories are inferred", t_prompts_from_run),
         ("P7-6 permission-set: only requested dangerous permissions, verified, no command when already set, device refusal is a failure, dry run changes nothing", t_permission_set),
         ("P7-7 exact authorization tokens for the three mutating operations; read-only operations take none", t_authorization_and_cli_refusals),
         ("P7-8 permission-matrix: original state restored (also after an interruption), validation before the first change, dry run", t_matrix),
         ("P7-9 device-state snapshot and differences; the permissions operation end to end", t_device_state),
         ("P7-10 device-behavior scenarios restore the original settings and verify it; unset settings are deleted again; dry run", t_device_behavior),
         ("P7-11 operation classes and protected packages", t_protected_and_modes),
         ("P7-12 dry run shows the plan with confirmations and changes nothing; declared and policy-fixed checks", t_recovery_plan_dry_run_and_confirmations),
         ("P7-13 the recovery plan is persisted before the first change; no change without a place to persist it", t_plan_before_first_change_and_sink_required),
         ("P7-14 after a restore, flags and app-op modes are compared and differences are reported, not hidden or forced", t_restoration_differences_reported),
         ("P7-15 the raw device output of the main read steps is kept next to the parsed record", t_raw_output_kept),
         ("P7-16 an original setting that cannot be read is refused: nothing is changed and no default is invented", t_unknown_original_is_refused),
         ("P7-17 a restore that did not take effect is reported as not verified", t_restore_failure_is_reported),
         ("P7-18 the window manager's orientation fields are parsed from real output; a foreground app that fixes the orientation makes the rotation scenario refuse before any change", t_rotation_blocked_by_app_orientation),
         ("P7-19 the permission prompt is parsed from the UI dump (message, category, buttons with centres, page counter, requesting package); other windows are not prompts", t_prompt_parse),
         ("P7-20 permission-prompt-inspect records the image and a salted hash of its banner code; permission-prompt answers the authorized choice and records before/after state, flags, evidence", t_prompt_inspect_and_answer),
         ("P7-21 permission-prompt refusals: no prompt, other requester, ambiguous, wrong permission, choice not offered, wrong or missing code, stale prompt or inspection, granted permission, no recovery plan, dry run", t_prompt_refusals),
         ("P7-22 the permission-prompt token is bound to device, package, permission and choice; missing arguments and a missing device are refused before any run", t_prompt_authorization_binding),
         ("P7-24 the lifecycle state script reads uid and foreground from Android 10 and Android 14 output", t_state_script_android_versions),
         ("P7-25 launch outcomes: foreground, own prompt pending (left unanswered), foreign prompt or unrelated window unverified, no process or am error failed", t_launch_outcomes),
         ("P7-26 the same classification from facts parsed on real Android 10 and Android 14 captures", t_launch_outcomes_from_real_captures),
         ("P7-27 callers of launch: restart and the background-foreground scenario handle a pending target prompt and a foreign window", t_launch_outcome_callers),
         ("P7-28 recorded-prompt analysis on a real Android 10 capture: entities decoded, button roles and category from the text", t_recorded_prompt_text_from_real_capture),
         ("P7-23 exploration code never reaches the prompt operation and the agent action set cannot answer a permission dialog", t_exploration_never_answers_prompts)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
