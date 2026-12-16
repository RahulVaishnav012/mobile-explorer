#!/usr/bin/env python3
"""Mobile Explorer command line. One JSON object on stdout, logs on stderr. See reference/interfaces.md for exit codes."""
import sys
sys.dont_write_bytecode = True                                    # never create __pycache__ inside the skill directory
import argparse, hashlib, json, math, os, re, shutil, signal, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import me_config
from me_config import ConfigError, PACKAGE_RE, ACTIVITY_RE, SERIAL_RE

EXIT_OK, EXIT_PARTIAL, EXIT_USAGE, EXIT_UNAVAILABLE, EXIT_FAILURE, EXIT_BUSY, EXIT_INTERRUPTED = 0, 3, 64, 69, 70, 75, 130


class CliError(Exception):
    def __init__(self, code, message, exit_code=EXIT_USAGE, problems=None, extra=None):
        super().__init__(message)
        self.code, self.exit_code, self.problems, self.extra = code, exit_code, problems or [], extra or {}


class SelectionError(CliError):
    pass


def log(msg):
    print(f"[me {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def emit(obj, exit_code):
    obj["exit_code"] = exit_code
    print(json.dumps(obj))
    return exit_code


def fail(e):
    body = {"ok": False, "error": {"code": e.code, "message": str(e), "problems": e.problems}}
    body["error"].update(e.extra)
    return emit(body, e.exit_code)


# ---- pure helpers (unit-tested without a device) -------------------------------------------------------------------------
def parse_adb_devices(text):
    """Parse `adb devices -l` output into [{serial, state, detail}]; ignores daemon chatter and blank lines."""
    out = []
    for line in text.replace("\r", "").splitlines():
        line = line.strip()
        if not line or line.startswith(("List of devices", "*", "adb server")):
            continue
        parts = line.split(None, 2)
        if len(parts) >= 2 and SERIAL_RE.match(parts[0]):
            out.append({"serial": parts[0], "state": parts[1], "detail": parts[2] if len(parts) > 2 else ""})
    return out


def choose_device(devices, explicit=None):
    """Device selection policy: the explicit serial (must be present and ready), else the only ready device.

    Several ready devices is an error (never guess); none is an error. Nothing about any particular device is assumed.
    """
    ready = [d for d in devices if d["state"] == "device"]
    if explicit:
        if not SERIAL_RE.match(explicit):
            raise SelectionError("invalid_serial", f"invalid device serial {explicit!r}")
        match = [d for d in devices if d["serial"] == explicit]
        if not match:
            raise SelectionError("device_not_found", f"device {explicit!r} is not listed by adb", EXIT_UNAVAILABLE,
                                 extra={"devices": devices})
        if match[0]["state"] != "device":
            raise SelectionError("device_not_ready", f"device {explicit!r} is {match[0]['state']!r}, not ready", EXIT_UNAVAILABLE,
                                 extra={"devices": devices})
        return match[0]
    if len(ready) == 1:
        return ready[0]
    if not ready:
        raise SelectionError("no_device", "no ready Android device found", EXIT_UNAVAILABLE, extra={"devices": devices})
    raise SelectionError("device_selection_ambiguous", "several ready devices; choose one with --serial (not guessing)",
                         EXIT_USAGE, extra={"devices": ready})


def exit_for_termination(reason):
    return {"completed": (EXIT_OK, "completed"), "interrupted": (EXIT_INTERRUPTED, "interrupted"),
            "engine_failure": (EXIT_FAILURE, "failed")}.get(reason, (EXIT_PARTIAL, "partial"))


# ---- configuration / runner helpers ---------------------------------------------------------------------------------------
def load_cfg(args, require_remote=True):
    try:
        cfg = me_config.load(config_file=getattr(args, "config", None), require_remote=require_remote,
                             overrides={"runs_dir": getattr(args, "runs_dir", None), "device_serial": getattr(args, "serial", None)})
    except ConfigError as e:
        raise CliError("configuration_error", "invalid or missing configuration", EXIT_USAGE, problems=e.problems)
    me_config.apply_env(cfg)
    return cfg


def _lease_for(args):
    """Device-lock lease from the network policy (`lease_seconds`), when one is given: a longer lease keeps a run's daemons alive through a longer host-link stall or host clock adjustment. None: the runner default."""
    path = getattr(args, "network_policy", None)
    if not path:
        return None
    import me_netcap as NC
    try:
        return NC.load_policy(path).get("lease_seconds")
    except NC.CaptureError as e:
        raise CliError(e.code, str(e), EXIT_USAGE)


def scope_for(cfg, lease_s=None, run_id=None):
    import me_runner
    kw = {} if lease_s is None else {"lease_s": int(lease_s), "heartbeat_s": 5}
    if run_id:
        kw["run_id"] = run_id
    return me_runner.RunScope(host=cfg["ssh_alias"], **kw)


def remote(scope, command, timeout=30):
    """Run a bounded read-only remote command; unavailable runner/host becomes exit 69 with the runner's own status."""
    try:
        r = scope.exec(command, timeout)
    except Exception as e:
        raise CliError("runner_error", f"runner failure: {type(e).__name__}: {e}", EXIT_UNAVAILABLE)
    if r["status"] in ("ssh_disconnect", "timeout", "spawn_error", "cancelled"):
        raise CliError("runner_unavailable", f"execution host not reachable or command timed out (status {r['status']})",
                       EXIT_UNAVAILABLE, extra={"runner_status": r["status"], "stderr": r["stderr"][-300:]})
    return r


def list_devices(scope, cfg):
    adb = f"{cfg['sdk_root']}/platform-tools/adb"
    r = remote(scope, f"{adb} devices -l </dev/null", 30)
    if r["status"] != "ok":
        raise CliError("adb_unavailable", f"adb failed on the host (exit {r['exit_code']})", EXIT_UNAVAILABLE,
                       extra={"stderr": r["stderr"][-300:]})
    return parse_adb_devices(r["stdout"])


def device_props(scope, cfg, serial):
    adb = f"{cfg['sdk_root']}/platform-tools/adb -s {serial}"
    script = " ; ".join(f'echo "{k}=$({adb} shell getprop {k} </dev/null | tr -d \'\\r\')"' for k in
                        ("ro.build.version.release", "ro.build.version.sdk", "ro.product.cpu.abi", "ro.product.model"))
    r = remote(scope, script, 30)
    props = {}
    for line in r["stdout"].splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            props[k] = v
    return props


# ---- commands -------------------------------------------------------------------------------------------------------------
def cmd_doctor(args):
    checks = []

    def add(name, status, detail=""):
        checks.append({"name": name, "status": status, "detail": detail})
    cfg = load_cfg(args, require_remote=not args.skip_remote)
    add("configuration", "pass", f"runs_dir={cfg['runs_dir']}")
    add("python", "pass" if sys.version_info >= (3, 8) else "fail", sys.version.split()[0])
    add("ssh client", "pass" if shutil.which("ssh") else "fail", shutil.which("ssh") or "ssh not found")
    if args.skip_remote:
        add("remote checks", "skip", "--skip-remote")
        ok = all(c["status"] != "fail" for c in checks)
        return emit({"ok": ok, "command": "doctor", "checks": checks}, EXIT_OK if ok else EXIT_UNAVAILABLE)
    scope = scope_for(cfg)
    try:
        r = remote(scope, "echo me_ok", 20)
        add("runner connectivity", "pass" if r["status"] == "ok" and r["stdout"].strip() == "me_ok" else "fail", f"status={r['status']}")
        adb = f"{cfg['sdk_root']}/platform-tools/adb"
        r = remote(scope, f"test -x {adb} && {adb} version </dev/null | head -1", 30)
        add("android sdk / adb", "pass" if r["status"] == "ok" else "fail", r["stdout"].strip()[:80] or r["stderr"][-80:])
        eng = cfg["engines_dir"]
        r = remote(scope, f"test -x {eng}/appium/node_modules/.bin/appium && test -d {eng}/appium-home && echo present", 20)
        add("appium engine install", "pass" if "present" in r["stdout"] else "fail", "present" if "present" in r["stdout"] else "not found (read-only check)")
        devs = list_devices(scope, cfg)
        add("devices", "pass" if any(d["state"] == "device" for d in devs) else "fail", f"{len(devs)} listed, {sum(d['state'] == 'device' for d in devs)} ready")
    except CliError as e:
        add("runner connectivity", "fail", str(e))
        return emit({"ok": False, "command": "doctor", "checks": checks, "error": {"code": e.code, "message": str(e), **e.extra}}, e.exit_code)
    ok = all(c["status"] != "fail" for c in checks)
    return emit({"ok": ok, "command": "doctor", "checks": checks}, EXIT_OK if ok else EXIT_UNAVAILABLE)


def cmd_devices(args):
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    devs = list_devices(scope, cfg)
    for d in devs:
        if d["state"] == "device":
            d["props"] = device_props(scope, cfg, d["serial"])
    return emit({"ok": True, "command": "devices", "devices": devs}, EXIT_OK)


def cmd_select(args):
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    chosen = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))
    chosen["props"] = device_props(scope, cfg, chosen["serial"])
    return emit({"ok": True, "command": "select", "device": chosen}, EXIT_OK)


DIALOG_ACTION_RE = re.compile(r"\^[A-Za-z0-9 ]{1,40}\$")


def parse_dialog_actions(pol, package):
    """Explicit, target-specific dialog action exceptions: each names one exact label (an anchored plain-text pattern, never a broad one), optionally the
    window kinds it applies to, and is only valid when the policy's target equals the package being explored."""
    acts = pol.get("dialog_actions") or []
    if not acts:
        return []
    if pol.get("target") != package:
        raise CliError("policy_invalid", f"dialog_actions need the policy's target to equal --package ({pol.get('target')!r} != {package!r})", EXIT_USAGE)
    out = []
    for i, a in enumerate(acts):
        pat = a.get("label", "") if isinstance(a, dict) else ""
        if not DIALOG_ACTION_RE.fullmatch(pat):
            raise CliError("policy_invalid", f"dialog_actions[{i}].label must be an anchored plain label such as ^Close sheet$ (letters, digits, spaces)", EXIT_USAGE)
        kinds = a.get("window_kinds") or []
        if kinds and not set(kinds) <= {"dialog", "bottom_sheet", "partial_window"}:
            raise CliError("policy_invalid", f"dialog_actions[{i}].window_kinds: unknown kind", EXIT_USAGE)
        out.append({"label": re.compile(pat), "kinds": list(kinds), "note": a.get("note"), "src": pat})
    return out


CONTROL_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
CONTROL_CLASS_RE = re.compile(r"^[A-Za-z]{1,32}$")
CONTROL_LABEL_RE = re.compile(r"^[A-Za-z0-9 ._-]{1,60}$")
CONTROL_SERIAL_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,40}$")
CONTROL_TEXT_RE = re.compile(r"^[A-Za-z0-9 ]{1,40}$")


def parse_control_actions(pol, package):
    """Up to three scoped control exceptions for agent-led sessions (never for explore or observe): each lifts only the toggle exclusion for ONE control, identified by its exact
    content description and/or its exact computed label (for apps whose controls have no description), on the screen identified by a marker element (and optional visible
    texts), of this package, on this device, for at most two taps. Not a pattern, not a bypass of any other rule."""
    acts = pol.get("control_actions") or []
    if not acts:
        return []
    if pol.get("target") != package:
        raise CliError("policy_invalid", f"control_actions need the policy's target to equal --package ({pol.get('target')!r} != {package!r})", EXIT_USAGE)
    if not isinstance(acts, list) or not 1 <= len(acts) <= 3 or not all(isinstance(a, dict) for a in acts):
        raise CliError("policy_invalid", "control_actions: one to three scoped exceptions, each a single named control (not a pattern)", EXIT_USAGE)
    out, seen_ids = [], set()
    for i, a in enumerate(acts):
        texts = a.get("screen_texts") or []
        bad = lambda m: CliError("policy_invalid", f"control_actions[{i}].{m}", EXIT_USAGE)
        for k, rx in (("id", CONTROL_NAME_RE), ("serial", CONTROL_SERIAL_RE)):
            if not isinstance(a.get(k), str) or not rx.fullmatch(a[k]):
                raise bad(f"{k}: required, exact plain text (letters, digits, - and _), no pattern")
        if a["id"] in seen_ids:
            raise bad("id: must be unique within the policy")
        seen_ids.add(a["id"])
        if not (a.get("control_desc") or a.get("control_label")):
            raise bad("control_desc and/or control_label: one is required (the control's exact content description and/or exact label)")
        if a.get("control_desc") and (not isinstance(a["control_desc"], str) or not CONTROL_NAME_RE.fullmatch(a["control_desc"])):
            raise bad("control_desc: exact plain text (letters, digits, - and _), no pattern")
        if a.get("control_label") and (not isinstance(a["control_label"], str) or not CONTROL_LABEL_RE.fullmatch(a["control_label"])):
            raise bad("control_label: exact plain text (letters, digits, spaces, . _ -), no pattern")
        if not isinstance(a.get("screen_desc"), str) and not texts:
            raise bad("screen_desc and/or screen_texts: a screen marker is required")
        if a.get("screen_desc") and not CONTROL_NAME_RE.fullmatch(a["screen_desc"]):
            raise bad("screen_desc: exact plain text (letters, digits, - and _), no pattern")
        if not isinstance(a.get("control_class", "Switch"), str) or not CONTROL_CLASS_RE.fullmatch(a.get("control_class", "Switch")):
            raise bad("control_class: letters only")
        if not isinstance(texts, list) or len(texts) > 3 or not all(isinstance(t, str) and CONTROL_TEXT_RE.fullmatch(t) for t in texts):
            raise bad("screen_texts: at most three plain texts")
        mt = a.get("max_taps", 1)
        if not isinstance(mt, int) or isinstance(mt, bool) or not 1 <= mt <= 2:
            raise bad("max_taps: 1 or 2")
        out.append({"id": a["id"], "package": package, "serial": a["serial"], "control_desc": a.get("control_desc") or "", "control_label": a.get("control_label") or "", "control_class": a.get("control_class", "Switch"),
                    "screen_desc": a.get("screen_desc") or "", "screen_texts": list(texts), "max_taps": mt, "note": a.get("note")})
    return out


AUTH_SECRET_RE = re.compile(r"^env:[A-Z][A-Z0-9_]{2,60}$")
AUTH_LABEL_RE = re.compile(r"^[A-Za-z0-9 ._-]{1,40}$")


def parse_auth_flow(pol, package):
    """One scoped account policy for an agent-led session (never for explore or observe): the credential fields of one login form (identified exactly, secrets given as
    environment references, never as values), the submit and logout controls it may use, the screen it applies to, the package and the device. The account is a
    reference to an approved test account. Not a pattern, not a list of accounts, not a bypass of any other rule."""
    a = pol.get("auth_flow")
    if not a:
        return []
    if pol.get("target") != package:
        raise CliError("policy_invalid", f"auth_flow needs the policy's target to equal --package ({pol.get('target')!r} != {package!r})", EXIT_USAGE)
    if not isinstance(a, dict):
        raise CliError("policy_invalid", "auth_flow: one object (one account, one form), not a list", EXIT_USAGE)
    bad = lambda m: CliError("policy_invalid", f"auth_flow: {m}", EXIT_USAGE)
    for k, rx in (("id", CONTROL_NAME_RE), ("account", CONTROL_NAME_RE), ("serial", CONTROL_SERIAL_RE)):
        if not isinstance(a.get(k), str) or not rx.fullmatch(a[k]):
            raise bad(f"{k}: required, exact plain text")
    texts = a.get("screen_texts") or []
    if not (a.get("screen_desc") or texts):
        raise bad("a screen marker is required: screen_desc and/or screen_texts")
    if a.get("screen_desc") and (not isinstance(a["screen_desc"], str) or not CONTROL_NAME_RE.fullmatch(a["screen_desc"])):
        raise bad("screen_desc: exact plain text")
    if not isinstance(texts, list) or len(texts) > 3 or not all(isinstance(t, str) and CONTROL_TEXT_RE.fullmatch(t) for t in texts):
        raise bad("screen_texts: at most three plain texts")
    fields = a.get("fields")
    if not isinstance(fields, list) or not 1 <= len(fields) <= 3:
        raise bad("fields: one to three credential fields")
    out_f = []
    for i, f in enumerate(fields):
        if not isinstance(f, dict) or not isinstance(f.get("id"), str) or not CONTROL_NAME_RE.fullmatch(f["id"]):
            raise bad(f"fields[{i}].id: exact plain text")
        if not (f.get("resource_id") or f.get("desc")):
            raise bad(f"fields[{i}]: resource_id and/or desc is required (exact)")
        for k in ("resource_id", "desc"):
            if f.get(k) and (not isinstance(f[k], str) or not CONTROL_NAME_RE.fullmatch(f[k])):
                raise bad(f"fields[{i}].{k}: exact plain text, no pattern")
        if not isinstance(f.get("secret"), str) or not AUTH_SECRET_RE.fullmatch(f["secret"]):
            raise bad(f"fields[{i}].secret: an environment reference such as env:ME_ACCT_TEST1_PASSWORD, never a value")
        out_f.append({"id": f["id"], "resource_id": f.get("resource_id"), "desc": f.get("desc"), "secret": f["secret"]})
    controls = a.get("controls")
    if not isinstance(controls, list) or not 1 <= len(controls) <= 3:
        raise bad("controls: one to three named controls (submit, logout or action)")
    out_c = []
    for i, c in enumerate(controls):
        if not isinstance(c, dict) or c.get("kind") not in ("submit", "logout", "action") or not isinstance(c.get("label"), str) or not AUTH_LABEL_RE.fullmatch(c["label"]):
            raise bad(f"controls[{i}]: kind submit|logout|action and an exact plain label")
        mt = c.get("max_taps", 1)
        if not isinstance(mt, int) or isinstance(mt, bool) or not 1 <= mt <= 2:
            raise bad(f"controls[{i}].max_taps: 1 or 2")
        ct = c.get("screen_texts") or []
        if c.get("screen_desc") and (not isinstance(c["screen_desc"], str) or not CONTROL_NAME_RE.fullmatch(c["screen_desc"])):
            raise bad(f"controls[{i}].screen_desc: exact plain text")
        if not isinstance(ct, list) or len(ct) > 3 or not all(isinstance(t, str) and CONTROL_TEXT_RE.fullmatch(t) for t in ct):
            raise bad(f"controls[{i}].screen_texts: at most three plain texts")
        if c["kind"] == "action" and not (c.get("screen_desc") or ct):
            raise bad(f"controls[{i}]: an action control needs its own screen marker (screen_desc and/or screen_texts)")
        out_c.append({"kind": c["kind"], "label": c["label"], "max_taps": mt, "screen_desc": c.get("screen_desc"), "screen_texts": list(ct)})
    mi = a.get("max_inputs", 1)
    if not isinstance(mi, int) or isinstance(mi, bool) or not 1 <= mi <= 2:
        raise bad("max_inputs: 1 or 2")
    return [{"id": a["id"], "account": a["account"], "package": package, "serial": a["serial"], "screen_desc": a.get("screen_desc"), "screen_texts": list(texts), "fields": out_f,
             "controls": out_c, "max_inputs": mi, "note": a.get("note")}]


def load_policy(path):
    """Target-specific exclusion policy (JSON): {"target": pkg, "deny_pattern": regex, ...notes}. Only deny_pattern is applied (added to the default
    destructive pattern); the reusable safety policy is never weakened by a policy file."""
    try:
        with open(path, encoding="utf-8") as fh:
            pol = json.load(fh)
        if not isinstance(pol, dict):
            raise ValueError("not an object")
        if pol.get("deny_pattern"):
            re.compile(pol["deny_pattern"])
        return pol
    except (OSError, ValueError, re.error) as e:
        raise CliError("policy_invalid", f"--policy-file {path}: {type(e).__name__}: {e}"[:300], EXIT_USAGE)


def _validate_explore(args):
    problems = []
    if not PACKAGE_RE.match(args.package or ""):
        problems.append("--package: not a valid Android package name")
    if args.activity and not ACTIVITY_RE.match(args.activity):
        problems.append("--activity: invalid activity name")
    for k in ("max_depth", "max_actions", "max_states", "max_seconds"):
        value = getattr(args, k)
        if value is not None and (value <= 0 or not math.isfinite(value)):
            problems.append(f"--{k.replace('_', '-')}: must be finite and > 0 when explicitly supplied")
    if args.deny_pattern:
        try:
            re.compile(args.deny_pattern)
        except re.error:
            problems.append("--deny-pattern: not a valid regular expression")
    for k, lo in (("scroll_stall_k", 1), ("variant_sample", 0), ("variant_digest_limit", 1), ("scroll_gesture_limit", 1), ("max_retries", 0)):
        v = getattr(args, k, None)
        if v is not None and v < lo:
            problems.append(f"--{k.replace('_', '-')}: must be >= {lo}")
    if getattr(args, "input_policy", None):
        try:
            import me_input
            args.input_policy_obj = me_input.InputPolicy.load(args.input_policy)
            if args.strategy == "v1":
                problems.append("--input-policy needs the family strategy")
        except Exception as e:
            problems.append(f"--input-policy: {e}"[:300])
    if getattr(args, "resume", None):
        if args.strategy == "v1":
            problems.append("--resume needs the family strategy")
        elif not os.path.isfile(os.path.join(args.resume, "memory.json")):
            problems.append("--resume: the directory has no memory.json (only runs of the family strategy can be resumed)")
    if getattr(args, "policy_file", None):
        try:
            pol = load_policy(args.policy_file)
            args.deny_pattern = "|".join(x for x in (args.deny_pattern, pol.get("deny_pattern")) if x) or None
            args.policy_loaded = {"file": args.policy_file, "target": pol.get("target"), "deny_pattern": pol.get("deny_pattern"), "dialog_actions": pol.get("dialog_actions")}
            args.dialog_exceptions = parse_dialog_actions(pol, args.package)
        except CliError as e:
            problems.append(str(e))
    if args.engine != "simulated" and not args.authorized:
        problems.append("--authorized is required for a real device: confirm the app and these actions are authorized")
    if problems:
        raise CliError("usage_error" if args.engine == "simulated" or args.authorized else "authorization_required",
                       "invalid arguments", EXIT_USAGE, problems=problems)


def make_engine(scope, serial, cfg, which):
    """The UI engine of a real-device run. All of them run inside the run's exclusive device session; never two engines at once."""
    if which == "appium":
        return make_appium_engine(scope, serial, cfg)
    if which == "mobilemcp":
        from engine_mobilemcp import MobileMcpUI
        return MobileMcpUI(scope, serial, sdk=cfg["sdk_root"])
    from engine_maestro import MaestroUI
    return MaestroUI(scope, serial, sdk=cfg["sdk_root"], java=cfg.get("java_home"))


def make_appium_engine(scope, serial, cfg):
    """Build the Appium UI engine with the CONFIGURED ports and daemon lifetime (they were validated but not passed before)."""
    from ui_appium import AppiumUI
    return AppiumUI(scope, serial, remote_port=cfg["appium_remote_port"], local_port=cfg["appium_local_port"],
                    system_port=cfg["appium_system_port"], daemon_max_s=cfg["appium_daemon_max_seconds"])


def make_explorer(args, engine, run, budget, recorder):
    """`family` (Phase 4, default) or `v1` (the Phase 1 core, kept for regression)."""
    from me_explorer import Explorer
    import me_recovery
    rcv = me_recovery.ExplorationRecovery(run.path)
    engine = me_recovery.RecordingEngine(engine, rcv)                                  # delivery ledger and timing for every device action of the exploration
    if args.strategy == "v1":
        ex1 = Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log, recorder=recorder)
        ex1.recovery_ctx = rcv                                                       # v1 records the same recovery decisions as the graph explorer
        return ex1
    from me_dfs import GraphExplorer
    ex = GraphExplorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log, recorder=recorder,
                       scroll=not args.no_auto_scroll, scroll_k=args.scroll_stall_k, variant_sample=args.variant_sample,
                       variant_digest_limit=args.variant_digest_limit, gesture_limit=args.scroll_gesture_limit,
                       input_policy=getattr(args, "input_policy_obj", None), max_retries=args.max_retries, back_actions=not args.no_back_actions,
                       dialog_exceptions=getattr(args, "dialog_exceptions", None))
    ex.recovery_ctx = rcv
    if getattr(args, "resume", None):
        ex.resume_from(args.resume)
    return ex


def _save_engine_diagnostics(run, engine):
    """When an engine fails, keep what its server reported (stderr tail, exit status) with the run: the error message alone is cut short."""
    try:
        d = engine.diagnostics() if engine is not None and hasattr(engine, "diagnostics") else None
        if d:
            run.write_json("logs/engine-diagnostics.json", d)
    except Exception:
        pass


def _collect_device_logs(scope, serial, run, package):
    """Best effort, read-only: bounded logcat of the app (and its crash buffer) into logs/. A failure is recorded in the run log, never raised."""
    import me_report
    try:
        pids = [int(x) for x in scope.device_shell(serial, f"pidof {package}", 15)["stdout"].split() if x.isdigit()]
        r = scope.device_shell(serial, "logcat -d -v threadtime -t 6000", 90)
        if r["status"] != "ok":
            raise RuntimeError(f"logcat: {r['status']}")
        kept, total = me_report.filter_logcat(r["stdout"], package, pids)
        head = f"# logcat (main, system, crash buffers as dumped), last 6000 lines, filtered to lines that mention {package} or its process ids {pids or 'none running'}, plus FATAL EXCEPTION and ANR lines; {len(kept)} of {total} matching lines kept\n"
        run.write_bytes("logs/device-logcat.txt", (head + "\n".join(kept) + "\n").encode("utf-8", "replace"))
        c = scope.device_shell(serial, "logcat -b crash -d -t 300", 60)
        if c["status"] == "ok":
            run.write_bytes("logs/device-crash.txt", ("# logcat crash buffer, last 300 lines\n" + c["stdout"]).encode("utf-8", "replace"))
    except Exception as e:
        run.log(f"device logs not collected: {type(e).__name__}: {str(e)[:160]}")


def _seal_run(run):
    """Write the report and the integrity record of a finished exploration run. Never changes the result of the run; a failure is recorded as an error."""
    import me_report
    try:
        run.update_manifest(report="report.md", report_json="reports/report.json", integrity="integrity.json")
        me_report.write_report(run.path)
    except Exception as e:
        run.add_error("report_failed", e)
        run.update_manifest()


def _target_trust(scope, cfg, run_id, serial, package):
    """Does the target accept a user-installed CA? Read from its declared network security configuration when it has one (read-only: the installed APK is copied to a run-owned host directory)."""
    import me_platform as PL, me_netproxy as NP, me_netcap as NC, me_lifecycle as L
    ops = L.Ops(scope, serial, package, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, locked=False)
    info = ops.apk_info(None, True)
    mf = ops._helper("manifest", ["manifest", info["apk_set_dir"]])
    man = PL.parse_manifest(mf["xmltree"])
    apk = os.path.join(info["apk_set_dir"], mf.get("name") or "base.apk")
    r = scope.exec(NP.NSC_SCRIPT.replace("@APK@", NC._q(apk)).replace("@SDK@", NC._q(cfg["sdk_root"])), 90)
    out = NP.parse_nsc_output(r["stdout"])
    nsc, err = None, out.get("error")
    if out.get("xml"):
        try:
            nsc = NP.parse_nsc(out["xml"])
        except ValueError as e:
            err = str(e)
    return NP.assess_trust(man["application"], nsc, man.get("target_sdk"), man["application"].get("debuggable"), err)


def _netcap_after_engine(args):
    """True when the policy asks for the capture to start after the engine session is open (the engine's own start-up is then not competing with the collector's; the app's very first requests are not captured)."""
    path = getattr(args, "network_policy", None)
    if not path:
        return False
    import me_netcap as NC
    try:
        return NC.load_policy(path)["start_order"] == "after_engine"
    except NC.CaptureError as e:
        raise CliError(e.code, str(e), EXIT_USAGE)


def _netcap_begin(args, cfg, scope, run, serial):
    """Start the capture observer for this run when an approved network policy is supplied. It only observes: it never issues a device input. Without a policy nothing changes."""
    path = getattr(args, "network_policy", None)
    if not path:
        return None
    import me_netcap as NC, me_netproxy as NP, me_lifecycle as L
    try:
        pol = NC.load_policy(path)
    except NC.CaptureError as e:
        raise CliError(e.code, str(e), EXIT_USAGE)
    if pol["mode"] == "off":
        return None
    adb = f"{cfg['sdk_root']}/platform-tools/adb"

    trust_probe = lambda: _target_trust(scope, cfg, run.run_id, serial, args.package)
    cache = NC.ProvisioningCache(pol["cache_file"]) if pol.get("cache_file") else None
    host = NC.NonReapingHost(scope) if pol["capture_host"] == "execution" else NC.LocalHost(os.path.expanduser("~"), run.run_id)
    cap = NC.CaptureManager(host, run, pol, serial, args.package, adb, trust_probe=trust_probe, cache=cache)
    res = cap.begin()
    run.update_manifest(network={"requested_mode": pol["mode"], "active_mode": res.get("active_mode"), "https_mode": res.get("https_mode"), "setup_required": [n["id"] for n in res.get("setup_required", [])], "directory": "network/"})
    log(f"network capture: requested {pol['mode']}, active {res.get('active_mode')} (https {res.get('https_mode')}); setup_required {[n['id'] for n in res.get('setup_required', [])]}")
    return cap


def _netcap_end(cap, run):
    if cap is None:
        return
    try:
        res = cap.end()
        run.update_manifest(network={**(run.manifest.get("network") or {}), "active_mode_at_end": (res or {}).get("active_mode"), "proxy_restore": (res or {}).get("proxy_restore"), "degraded": (res or {}).get("degraded")})
    except Exception as e:                                                                  # noqa: BLE001   capture trouble must never hide the exploration result
        run.add_error("network_capture_end", f"{type(e).__name__}: {e}")


def _prior_unresolved_refusal(args, cfg, package):
    """Exploration and agent sessions are not exempt from earlier unresolved actions of the same package and device (a QA action with unknown delivery, an exploration action, ...). Refused from local files,
    before any scope, lock, tunnel or device call, unless every such action has a `reviewed_accept` decision (reviewer and reason) in --prior-unresolved-decisions."""
    import me_recovery as RC
    if args.engine == "simulated" or not package:
        return
    serial = args.serial or cfg.get("device_serial")
    prior = [u for u in RC.scan_unresolved(unresolved_roots(cfg["runs_dir"]), package, serial) if not u["key"].startswith("lc|")]
    if not prior:
        return
    decs = []
    f = getattr(args, "prior_unresolved_decisions", None)
    if f:
        try:
            decs = json.load(open(f))
        except (OSError, ValueError):
            raise CliError("usage_error", "--prior-unresolved-decisions is not readable JSON", EXIT_USAGE)
        bad = RC.validate_recovery_authorization({"recovery": {"schema": RC.AUTH_SCHEMA, "prior_unresolved": decs}}, RC.load_policy(None))
        if bad or any(d.get("decision") != "reviewed_accept" for d in decs):
            raise CliError("usage_error", "invalid decisions: each must be reviewed_accept with reviewed_by and reason (exploration has no case precondition that could resolve an earlier effect)", EXIT_USAGE, problems=bad)
    undecided = [u for u in prior if RC.prior_decision({"prior_unresolved": decs}, u) is None]
    if undecided:
        raise CliError("prior_unresolved_action", f"{len(undecided)} earlier action(s) of {package} have unknown delivery or an unresolved intent (for example run {undecided[0]['run_id']}, key {undecided[0]['key']}): "
                       "no device was contacted; a new case, revision, runs directory or mode does not hide them; decide each with a reviewed_accept in --prior-unresolved-decisions", EXIT_USAGE,
                       problems=[f"{u['run_id']} {u['key']} {u['status']}" for u in undecided[:20]])


def cmd_explore(args):
    import me_runner
    from me_explorer import Explorer
    from me_engine import EngineError
    from me_run import RunDir
    from me_capture import Recorder
    _validate_explore(args)
    if getattr(args, "network_policy", None) and args.engine == "simulated":
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--network-policy needs a device engine: the simulated engine has no network"])
    cfg = load_cfg(args, require_remote=args.engine != "simulated")
    _prior_unresolved_refusal(args, cfg, args.package)
    lease = _lease_for(args) if args.engine != "simulated" else None
    scope = (scope_for(cfg) if lease is None else scope_for(cfg, lease)) if args.engine != "simulated" else None
    run_id = scope.run_id if scope else me_runner.new_run_id()
    run = RunDir(cfg["runs_dir"], run_id)
    budget = {"max_depth": args.max_depth, "max_actions": args.max_actions, "max_states": args.max_states, "max_seconds": args.max_seconds}
    policy = {"allow_risky": args.allow_risky, "deny_pattern": args.deny_pattern, "settle_seconds": args.settle_seconds,
              "default_destructive_pattern": "see reference/evidence-and-recovery.md"}
    run.update_manifest(engine=args.engine, authorized=bool(args.authorized), target={"package": args.package, "activity": args.activity},
                        budget=budget, policy=policy, config=cfg.redacted(), device=None, counts={},
                        state_model={"state": "me.state/2", "capture": "me.capture/1", "transition": "me.transition/1", "fingerprint": "me.fp/3"},
                        strategy=args.strategy, exploration_settings={"auto_scroll": not args.no_auto_scroll, "scroll_stall_k": args.scroll_stall_k,
                        "variant_sample": args.variant_sample, "variant_digest_limit": args.variant_digest_limit, "scroll_gesture_limit": args.scroll_gesture_limit,
                        "policy": getattr(args, "policy_loaded", None), "max_retries": args.max_retries, "back_actions": not args.no_back_actions,
                        "input_policy": args.input_policy_obj.public() if getattr(args, "input_policy_obj", None) else None,
                        "resume_from": getattr(args, "resume", None)})
    log(f"run {run_id} -> {run.path}")
    summary, status, code, exit_code = None, "failed", None, EXIT_FAILURE
    prev_handlers = {}

    def on_signal(signum, frame):
        raise me_runner.Cancelled(f"signal {signum}")
    if scope is None:                                            # real engines get handlers from RunScope.session()
        for s in (signal.SIGINT, signal.SIGTERM):
            prev_handlers[s] = signal.signal(s, on_signal)
    engine, explorer = None, None
    try:
        if args.engine == "simulated":
            from me_sim import SimulatedEngine
            if args.scenario.startswith("g-"):
                from me_sim import GraphSimEngine
                engine = GraphSimEngine(args.scenario)
            else:
                engine = SimulatedEngine(args.scenario, args.sim_back_mode, open_fails=args.sim_open_fails, tap_delay=args.sim_tap_delay)
            engine.open(args.package, args.activity or ".Home")
            explorer = make_explorer(args, engine, run, budget, Recorder(run, engine, args.package, "simulated"))
            summary = explorer.explore()
        else:
            serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]
            with scope.session(serial, args.engine):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                log(f"device {serial} locked; metadata {scope.device.get('props')}")
                r = remote(scope, f"{cfg['sdk_root']}/platform-tools/adb -s {serial} shell pm list packages {args.package} </dev/null", 30)
                if f"package:{args.package}" not in r["stdout"].split():
                    raise CliError("package_not_installed", f"{args.package} is not installed on {serial}; Phase 1 never installs apps", EXIT_USAGE)
                activity = args.activity
                if not activity:
                    r = scope.device_shell(serial, f"cmd package resolve-activity --brief -c android.intent.category.LAUNCHER {args.package}")
                    lines = [l.strip() for l in r["stdout"].splitlines() if "/" in l]
                    if r["status"] != "ok" or not lines:
                        raise CliError("activity_unresolved", "could not resolve the launcher activity; pass --activity", EXIT_USAGE)
                    activity = lines[-1].split("/", 1)[1]
                    activity = args.package + activity if activity.startswith(".") else activity
                run.update_manifest(target={"package": args.package, "activity": activity})
                after = _netcap_after_engine(args)
                cap = None if after else _netcap_begin(args, cfg, scope, run, serial)
                engine = make_engine(scope, serial, cfg, args.engine)
                try:
                    engine.open(args.package, activity)
                    if after:
                        cap = _netcap_begin(args, cfg, scope, run, serial)
                    explorer = make_explorer(args, engine, run, budget, Recorder(run, engine, args.package, "device"))
                    summary = explorer.explore()
                finally:
                    engine.close()
                    _netcap_end(cap, run)
                    _collect_device_logs(scope, serial, run, args.package)
        reason = summary["termination"]["reason"]
        exit_code, status = exit_for_termination(reason)
        code = reason
        if reason == "completed" and summary.get("exploration_complete") is False:
            exit_code, status = EXIT_PARTIAL, "partial"          # unresolved scroll coverage, blocked frontier (dialog/permission) or open frontier: partial, reported as such
    except me_runner.Cancelled:
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
        run.add_error("interrupted", "interrupted by signal")
        summary = explorer.summary() if explorer else None      # what was really recorded before the interruption
    except KeyboardInterrupt:
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
        summary = explorer.summary() if explorer else None
    except me_runner.DeviceBusy as e:
        exit_code, status, code = EXIT_BUSY, "failed", "device_busy"
        run.add_error("device_busy", e)
    except (me_runner.StaleOwnerAmbiguous, me_runner.StaleCleanupFailed) as e:
        exit_code, status, code = EXIT_BUSY, "failed", "stale_owner_ambiguous"
        run.add_error("stale_owner_ambiguous", e)
    except CliError as e:
        exit_code, status, code = e.exit_code, "failed", e.code
        run.add_error(e.code, e)
    except EngineError as e:
        exit_code, status, code = EXIT_FAILURE, "failed", "engine_failure"
        run.add_error("engine_failure", e)
        _save_engine_diagnostics(run, engine)
    except me_runner.RunnerError as e:
        exit_code, status, code = EXIT_UNAVAILABLE, "failed", "runner_error"
        run.add_error("runner_error", e)
    finally:
        for s, h in prev_handlers.items():
            signal.signal(s, h)
        if scope is not None:
            for ev in scope.events:
                run.append_jsonl("logs/events.jsonl", ev)
            if scope.stale_cleanup:
                run.write_json("logs/stale-cleanup.json", scope.stale_cleanup)
        run.finish(status, code, counts=summary or {})
        _seal_run(run)
    out = {"ok": exit_code in (EXIT_OK, EXIT_PARTIAL), "command": "explore", "status": status, "termination_reason": code,
           "run_id": run_id, "run_dir": run.path, "counts": summary or {}, "device": run.manifest.get("device")}
    if exit_code not in (EXIT_OK, EXIT_PARTIAL):
        out["error"] = {"code": code, "message": (run.manifest["errors"][-1]["message"] if run.manifest["errors"] else code)}
    return emit(out, exit_code)


def _activity_for(scope, cfg, serial, args):
    """Package must be installed (never installed here); activity from --activity or the resolved launcher activity."""
    r = remote(scope, f"{cfg['sdk_root']}/platform-tools/adb -s {serial} shell pm list packages {args.package} </dev/null", 30)
    if f"package:{args.package}" not in r["stdout"].split():
        raise CliError("package_not_installed", f"{args.package} is not installed on {serial}; observe never installs apps", EXIT_USAGE)
    if args.activity:
        return args.activity
    r = scope.device_shell(serial, f"cmd package resolve-activity --brief -c android.intent.category.LAUNCHER {args.package}")
    lines = [l.strip() for l in r["stdout"].splitlines() if "/" in l]
    if r["status"] != "ok" or not lines:
        raise CliError("activity_unresolved", "could not resolve the launcher activity; pass --activity", EXIT_USAGE)
    activity = lines[-1].split("/", 1)[1]
    return args.package + activity if activity.startswith(".") else activity


def cmd_observe(args):
    """Controlled observation (Phase 3): a short explicit list of steps (capture, scroll, tap, focus, back), every gesture recorded.
    Not exploration. Real device needs --authorized; taps follow the exploration safety policy; focus needs --allow-focus; nothing is typed."""
    import me_runner, me_observe
    from me_engine import EngineError
    from me_run import RunDir
    from me_capture import Recorder
    problems = []
    if not PACKAGE_RE.match(args.package or ""):
        problems.append("--package: not a valid Android package name")
    if args.engine != "simulated" and not args.authorized:
        problems.append("--authorized is required for a real device: confirm the app and these steps are authorized")
    ipol = None
    if getattr(args, "input_policy", None):
        try:
            import me_input
            ipol = me_input.InputPolicy.load(args.input_policy)
        except Exception as e:
            problems.append(f"--input-policy: {e}"[:300])
    try:
        steps = me_observe.parse_steps(args.step or [])
    except ValueError as e:
        problems.append(str(e)); steps = []
    if problems:
        raise CliError("usage_error" if args.engine == "simulated" or args.authorized else "authorization_required", "invalid arguments", EXIT_USAGE, problems=problems)
    cfg = load_cfg(args, require_remote=args.engine != "simulated")
    scope = scope_for(cfg) if args.engine != "simulated" else None
    run_id = scope.run_id if scope else me_runner.new_run_id()
    run = RunDir(cfg["runs_dir"], run_id, subdirs=("device", "logs", "errors"))
    run.update_manifest(engine=args.engine, command="observe", authorized=bool(args.authorized), target={"package": args.package}, steps=steps,
                        policy={"allow_focus": args.allow_focus, "deny_pattern": args.deny_pattern, "typing": "opt-in input policy only" if ipol else "never", "input_policy": ipol.public() if ipol else None}, config=cfg.redacted(), device=None, counts={},
                        state_model={"capture": "me.capture/1", "transition": "me.transition/1", "fingerprint": "me.fp/2"})
    log(f"run {run_id} -> {run.path}")
    result, status, code, exit_code, rec = None, "failed", None, EXIT_FAILURE, None
    prev = {}

    def on_signal(signum, frame):
        raise me_runner.Cancelled(f"signal {signum}")
    if scope is None:
        for sg in (signal.SIGINT, signal.SIGTERM):
            prev[sg] = signal.signal(sg, on_signal)
    try:
        if args.engine == "simulated":
            from me_sim import SimulatedEngine
            engine = SimulatedEngine(args.scenario)
            engine.open(args.package, args.activity or ".Home")
            rec = Recorder(run, engine, args.package, "simulated")
            result = me_observe.run_steps(engine, rec, args.package, steps, args.deny_pattern, args.allow_focus, args.settle_seconds, log=log, input_policy=ipol)
        else:
            serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]
            with scope.session(serial, args.engine):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                activity = _activity_for(scope, cfg, serial, args)
                engine = make_engine(scope, serial, cfg, args.engine)
                try:
                    engine.open(args.package, activity)
                    rec = Recorder(run, engine, args.package, "device")
                    result = me_observe.run_steps(engine, rec, args.package, steps, args.deny_pattern, args.allow_focus, args.settle_seconds, log=log, input_policy=ipol)
                finally:
                    engine.close()
        code = result["stopped"] or "completed"
        exit_code, status = (EXIT_OK, "completed") if not result["stopped"] else (EXIT_PARTIAL, "partial")
        if result["stopped"] == "engine_failure":
            exit_code, status = EXIT_FAILURE, "failed"
    except me_runner.Cancelled:
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
        run.add_error("interrupted", "interrupted by signal")
    except me_runner.DeviceBusy as e:
        exit_code, status, code = EXIT_BUSY, "failed", "device_busy"; run.add_error("device_busy", e)
    except (me_runner.StaleOwnerAmbiguous, me_runner.StaleCleanupFailed) as e:
        exit_code, status, code = EXIT_BUSY, "failed", "stale_owner_ambiguous"; run.add_error("stale_owner_ambiguous", e)
    except CliError as e:
        exit_code, status, code = e.exit_code, "failed", e.code; run.add_error(e.code, e)
    except EngineError as e:
        exit_code, status, code = EXIT_FAILURE, "failed", "engine_failure"; run.add_error("engine_failure", e)
    except me_runner.RunnerError as e:
        exit_code, status, code = EXIT_UNAVAILABLE, "failed", "runner_error"; run.add_error("runner_error", e)
    finally:
        for sg, h in prev.items():
            signal.signal(sg, h)
        if scope is not None:
            for ev in scope.events:
                run.append_jsonl("logs/events.jsonl", ev)
            if scope.stale_cleanup:
                run.write_json("logs/stale-cleanup.json", scope.stale_cleanup)
        counts = {"captures": rec.n_cap if rec else 0, "transitions": rec.n_tr if rec else 0}
        if result:
            run.write_json("observation.json", {"schema": "me.observation/1", "steps": result["steps"], "stopped": result["stopped"]})
        run.finish(status, code, counts=counts)
    out = {"ok": exit_code in (EXIT_OK, EXIT_PARTIAL), "command": "observe", "status": status, "termination_reason": code, "run_id": run_id,
           "run_dir": run.path, "counts": counts, "steps": (result or {}).get("steps"), "device": run.manifest.get("device")}
    if exit_code not in (EXIT_OK, EXIT_PARTIAL):
        out["error"] = {"code": code, "message": (run.manifest["errors"][-1]["message"] if run.manifest["errors"] else code)}
    return emit(out, exit_code)


def cmd_compare(args):
    """Read-only comparison of recorded states (v2 or historical v1 through their preserved hierarchy files) or hierarchy XML files.
    Never reads configuration and never contacts a device or host."""
    import me_state as S
    from me_engine import EngineError
    if len(args.files) < 2:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["give at least two files"])
    try:
        snaps = [S.load_snapshot(f, args.package) for f in args.files]
    except (EngineError, OSError, ValueError, KeyError) as e:
        raise CliError("unreadable_record", f"could not read a record: {type(e).__name__}: {e}"[:400], EXIT_FAILURE)
    names = [os.path.basename(f) for f in args.files]
    out = {"ok": True, "command": "compare-states", "scheme": S.FP_SCHEME, "read_only": True, "files": args.files,
           "fingerprints": {n: sn["fingerprints"] for n, sn in zip(names, snaps)},
           "marking": "classes are inferred from fingerprints; scroll position is unknown unless a gesture index was recorded"}
    if len(snaps) == 2:
        c = S.classify(snaps[0], snaps[1])
        out["comparison"] = {**c, "difference": S.diff_summary(snaps[0], snaps[1])}
    else:
        out["matrix"] = [[S.classify(a, b)["class"] for b in snaps] for a in snaps]
        out["order"] = names
    return emit(out, EXIT_OK)


def cmd_compare_graphs(args):
    """Read-only comparison of the exploration graphs of two or more runs (families, edges, coverage). No device, no host, no configuration."""
    import me_graph
    if len(args.runs) < 2:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["give at least two run directories"])
    try:
        out = {"ok": True, "command": "compare-graphs", "read_only": True, **me_graph.compare(args.runs)}
    except (OSError, ValueError, KeyError) as e:
        raise CliError("unreadable_run", f"could not read a run: {type(e).__name__}: {e}"[:400], EXIT_FAILURE)
    return emit(out, EXIT_OK)


def cmd_compare_engines(args):
    """Read-only comparison of `explore` runs made with different engines on the same target (coverage, DFS order, identity, evidence quality, reliability, time)."""
    import me_graph
    if len(args.runs) < 2:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["give at least two run directories"])
    try:
        out = {"ok": True, "command": "compare-engines", "read_only": True, **me_graph.engine_compare(args.runs)}
    except (OSError, ValueError, KeyError) as e:
        raise CliError("unreadable_run", f"could not read a run: {type(e).__name__}: {e}"[:400], EXIT_FAILURE)
    return emit(out, EXIT_OK)


def _inside(path, parent):
    path, parent = os.path.realpath(path), os.path.realpath(parent)
    return path == parent or path.startswith(parent + os.sep)


def _need_run(path):
    if not os.path.isfile(os.path.join(path or "", "manifest.json")) and not os.path.isdir(os.path.join(path or "", "states")):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"{path}: not a run directory (no manifest.json or states/)"])


def cmd_report(args):
    """Rebuild the report of any run from its evidence alone (read-only on the run; the new report goes to a fresh --out directory)."""
    import me_report
    _need_run(args.run)
    if os.path.exists(args.out) or _inside(args.out, args.run):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory outside the run (existing evidence is never modified)"])
    w = me_report.write_report(args.run, args.out, platform=args.platform)
    f = me_report.collect_facts(args.run, args.platform)
    return emit({"ok": True, "command": "report", "read_only_on_run": True, "run_id": f["run_id"], "status": f["status"], "report": w["report"], "report_json": w["report_json"],
                 "numbers": f["numbers"], "limitations": len(f["limitations"])}, EXIT_OK)


def cmd_verify_run(args):
    import me_report
    _need_run(args.run)
    v = me_report.verify_run(args.run)
    return emit({"ok": v["ok"], "command": "verify-run", "read_only": True, "run_dir": os.path.abspath(args.run), **v}, EXIT_OK if v["ok"] else (EXIT_FAILURE if v["verified"] else EXIT_USAGE))


def cmd_permissions_diff(args):
    """Offline: what changed between two permission inventories of one package."""
    import me_permissions as Pm
    from me_report import read_json
    ins = []
    for path in (args.first, args.second):
        pth = os.path.join(path, "device", "permissions.json") if os.path.isdir(path) else path
        inv, prob = read_json(pth)
        if inv is None or inv.get("schema") != Pm.SCHEMA:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"{path}: not a me.permissions/1 inventory ({prob or pth})"])
        ins.append(inv)
    return emit({"ok": True, "command": "permissions-diff", "read_only": True, **Pm.diff_inventories(*ins)}, EXIT_OK)


def cmd_permission_prompts(args):
    """Offline: the permission prompts recorded in an exploration run (the run is not modified; the result goes to a new --out directory)."""
    import me_permissions as Pm
    from me_report import read_json
    _need_run(args.run)
    if os.path.exists(args.out) or _inside(args.out, args.run):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory outside the run (existing evidence is never modified)"])
    inv = None
    if args.inventory:
        pth = os.path.join(args.inventory, "device", "permissions.json") if os.path.isdir(args.inventory) else args.inventory
        inv, prob = read_json(pth)
        if inv is None or inv.get("schema") != Pm.SCHEMA:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"--inventory: not a me.permissions/1 inventory ({prob or pth})"])
    res = Pm.prompts_from_run(args.run, inv)
    os.makedirs(args.out)
    json.dump(res, open(os.path.join(args.out, "permission-prompts.json"), "w"), indent=1)
    return emit({"ok": True, "command": "permission-prompts", "read_only_on_run": True, "out": args.out, "count": res["count"], "limitations": res["limitations"],
                 "prompts": [{k: p[k] for k in ("action", "trigger_label", "trigger_state", "prompt_text", "category_inferred_from_text", "operated")} for p in res["prompts"]]}, EXIT_OK)


def _load_signals(path):
    """Optional external wording for the authentication signals (another language, an app's own labels): a JSON file, never code."""
    import me_workflow as W
    if not path:
        return None
    try:
        return W.compile_extra(json.load(open(path, encoding="utf-8")))
    except (OSError, ValueError) as e:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"--signals: {type(e).__name__}: {e}"[:200]])


def cmd_workflow(args):
    """Phase 8, offline: record, check, compare, plan and export evidence-backed workflows from finished runs. Never touches a device; never modifies a run."""
    import me_workflow as W
    sc = args.workflow_command
    try:
        if sc == "gates":
            _need_run(args.run)
            res = W.find_gates(args.run, _load_signals(args.signals))
            if args.out:
                if os.path.exists(args.out) or _inside(args.out, args.run):
                    raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory outside the run"])
                os.makedirs(args.out)
                json.dump(res, open(os.path.join(args.out, "auth-gates.json"), "w"), indent=1)
            return emit({"ok": True, "command": "workflow gates", "read_only_on_run": True, "out": args.out, "states": res["states"], "gates": res["gates"], "coverage": res["coverage"], "meaning": res["meaning"]}, EXIT_OK)
        if sc == "build":
            _need_run(args.run)
            if os.path.exists(args.out) or _inside(args.out, args.run):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory outside the run"])
            ann = None
            if args.annotations:
                try:
                    ann = json.load(open(args.annotations, encoding="utf-8"))
                except (OSError, ValueError) as e:
                    raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"--annotations: {type(e).__name__}: {e}"[:200]])
            rec = W.build(args.run, args.name, args.kind, [x for x in args.actions.split(",") if x], ann, extra=_load_signals(args.signals))
            problems = W.validate(rec)
            if problems:
                raise CliError("workflow_invalid", "the built record is inconsistent: " + "; ".join(problems), EXIT_FAILURE)
            os.makedirs(args.out)
            json.dump(rec, open(os.path.join(args.out, "workflow.json"), "w"), indent=1)
            seal = __import__("me_report").seal_files(args.out, ["workflow.json"])
            return emit({"ok": True, "command": "workflow build", "out": args.out, "seal": seal, "id": rec["id"], "kind": rec["kind"], "steps": len(rec["steps"]),
                         "auth_state_before": rec["preconditions"]["auth_state"], "auth_state_after": rec["postconditions"]["auth_state"], "gates": len(rec["auth_gates"]),
                         "redaction": rec["redaction"]["replacements"], "limitations": rec["limitations"]}, EXIT_OK)
        rec = json.load(open(args.workflow, encoding="utf-8")) if getattr(args, "workflow", None) else None
        if sc == "validate":
            problems = W.validate(rec)
            return emit({"ok": not problems, "command": "workflow validate", "id": rec.get("id"), "problems": problems}, EXIT_OK if not problems else EXIT_FAILURE)
        if sc == "plan":
            return emit({"ok": True, "command": "workflow plan", "id": rec["id"], "plan": W.plan(rec).splitlines()}, EXIT_OK)
        if sc == "compare":
            _need_run(args.run)
            res = W.compare(rec, args.run, args.from_action)
            if args.out:
                if os.path.exists(args.out):
                    raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
                os.makedirs(args.out)
                json.dump(res, open(os.path.join(args.out, "workflow-compare.json"), "w"), indent=1)
            return emit({"ok": res["verdict"] == "reproduced", "command": "workflow compare", "verdict": res["verdict"], "first_divergence": res["first_divergence"],
                         "steps": [{"n": x["n"], "match": x["match"], "differences": x["differences"]} for x in res["steps"]], "postconditions": res["postconditions"], "meaning": res["meaning"]},
                        EXIT_OK if res["verdict"] == "reproduced" else EXIT_FAILURE)
        if sc == "export":
            _need_run(args.run)
            rep = W.export(rec, args.run, args.out, secret_refs=[x for x in (args.secret_env or "").split(",") if x])
            return emit({"ok": True, "command": "workflow export", "out": args.out, "replacements": rep["replacements"], "files": len(rep["files"]), "screenshots": rep["screenshots"],
                         "screenshots_not_exported": rep["screenshots_not_exported"], "secret_refs_missing": rep["secret_refs_missing"], "limits": rep["limits"]}, EXIT_OK)
    except W.WorkflowError as e:
        raise CliError(e.code, str(e), EXIT_USAGE if e.code in ("usage_error", "unknown_action", "steps_out_of_order", "steps_not_connected", "steps_not_contiguous", "step_type_unsupported", "step_not_performed",
                                                                  "postcondition_not_observed", "postcondition_required", "account_reference_required", "output_exists", "state_missing") else EXIT_FAILURE)
    except (OSError, ValueError, KeyError) as e:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"{type(e).__name__}: {e}"[:200]])


def cmd_network(args):
    """Phase 9, offline: build a network record from existing evidence files (a logcat, an owner-supplied HAR export), check it, correlate it with the actions of a run.
    Never touches a device or a destination; never modifies a run or an input file. The device collector is `network-watch`."""
    import me_network as Nw
    sc = args.network_command

    def new_dir(path):
        if os.path.exists(path):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
        os.makedirs(path)

    def secrets():
        vals, missing = me_redact_load(args.secret_env)
        if missing:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--secret-env names variables that are not set: " + ", ".join(missing)])
        return vals
    try:
        if sc == "capture":
            return _manual_capture(args)
        if sc == "export-metadata":
            import me_export
            try:
                res = me_export.build_export(args.run, args.out, args.protected_location, args.protected_manifest_sha256)
            except ValueError as e:
                raise CliError("usage_error", "export refused: " + str(e), EXIT_USAGE)
            return emit(dict({"ok": True, "command": "network export-metadata"}, **res), EXIT_OK)
        if sc == "build":
            if not PACKAGE_RE.match(args.package or ""):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--package: not a valid Android package name"])
            rec = Nw.build_from_files(args.label, args.package, args.logcat, args.har, args.year, args.clock_offset, args.clock_uncertainty, secrets(), time.strftime("%Y-%m-%dT%H:%M:%S%z"))
            problems = Nw.validate(rec)
            if problems:
                raise CliError("network_invalid", "the built record is inconsistent: " + "; ".join(problems), EXIT_FAILURE)
            new_dir(args.out)
            json.dump(rec, open(os.path.join(args.out, "network.json"), "w"), indent=1)
            open(os.path.join(args.out, "network.md"), "w").write(Nw.render_summary(rec))
            return emit({"ok": True, "command": "network build", "out": args.out, "id": rec["id"], "events": rec["summary"]["events"], "by_kind": rec["summary"]["by_kind"],
                         "destinations": sorted(rec["summary"]["destinations"]), "capabilities": rec["capabilities"], "limitations": rec["limitations"][len(Nw.BASE_LIMITATIONS):]}, EXIT_OK)
        if sc in ("setup", "restore", "provision", "ca-system"):
            return _network_device_command(args, sc)
        rec = json.load(open(args.record, encoding="utf-8"))
        if sc == "validate":
            problems = Nw.validate(rec, secrets() if args.secret_env else ())
            return emit({"ok": not problems, "command": "network validate", "id": rec.get("id"), "problems": problems}, EXIT_OK if not problems else EXIT_FAILURE)
        if sc == "summary":
            return emit({"ok": True, "command": "network summary", "id": rec.get("id"), "summary": rec["summary"], "capabilities": rec["capabilities"], "source_status": rec.get("source_status"),
                         "clock": rec.get("clock"), "limitations": rec["limitations"]}, EXIT_OK)
        if sc == "correlate":
            _need_run(args.run)
            expect = json.load(open(args.expect, encoding="utf-8")) if args.expect else None
            clock = None if args.no_capture_clock else Nw.capture_clock_offsets(args.run)             # the run's own measured host-minus-ME offsets, when it has them
            corr = Nw.correlate(rec, args.run, args.lookback, args.settle, args.device_clock_offset, expect, clock=clock)
            if args.out:
                new_dir(args.out)
                json.dump(corr, open(os.path.join(args.out, "network-correlation.json"), "w"), indent=1)
                open(os.path.join(args.out, "network.md"), "w").write(Nw.render_summary(rec, corr))
            return emit({"ok": True, "command": "network correlate", "out": args.out, "counts": corr["counts"], "actions": [{k: a[k] for k in ("action", "label", "events")} for a in corr["actions"]],
                         "repeated_or_background": corr["repeated_or_background"], "expectations": corr.get("expectations"), "meaning": corr["meaning"], "limitations": corr["limitations"]}, EXIT_OK)
    except Nw.NetworkError as e:
        raise CliError(e.code, str(e), EXIT_USAGE)
    except (OSError, ValueError, KeyError) as e:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"{type(e).__name__}: {e}"[:200]])


def _network_device_command(args, sc):
    """network setup (read-only checks and the setup_required result), network restore (conflict-aware, verified restoration from a journal), network provision (the one approved step)."""
    import me_netcap as NC, me_netproxy as NP
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    adb = f"{cfg['sdk_root']}/platform-tools/adb"
    serial = args.serial or cfg.get("device_serial")
    if not serial:
        raise CliError("usage_error", "an explicit device is required: pass --serial or set ME_DEVICE_SERIAL", EXIT_USAGE)
    dev = NP.DeviceShell(scope, adb, serial)
    if sc == "restore":
        j = NP.Journal.load(args.journal)
        if j.d.get("serial") != serial:
            raise CliError("device_mismatch", f"the journal belongs to {j.d.get('serial')}, not {serial}; nothing was changed", EXIT_USAGE)
        if j.d.get("schema") == NP.REVERSE_SCHEMA:
            NP.restore_reverse(dev, j)                                   # the route journal: only mappings ME created and that still point where ME put them
        else:
            NP.restore_proxy(dev, j)
        ok = j.d["status"] in ("restored", "not_owned", "nothing_to_restore")
        return emit({"ok": ok, "command": "network restore", "status": j.d["status"], "note": j.d.get("note"), "current": j.d.get("current"), "journal": args.journal}, EXIT_OK if ok else EXIT_FAILURE)
    pol = NC.load_policy(args.policy)
    if sc == "ca-system":
        return _ca_system(args, cfg, scope, adb, serial, dev, pol)
    if not args.package or not PACKAGE_RE.match(args.package):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--package: not a valid Android package name"])
    host = scope if pol["capture_host"] == "execution" else NC.LocalHost(os.path.expanduser("~"), scope.run_id)
    eng = NC.MitmproxyEngine(host, pol, scope.run_id)
    caps = eng.check_capabilities()
    facts = {"serial": serial, "android_release": dev.sh("getprop ro.build.version.release")[1], "sdk": dev.sh("getprop ro.build.version.sdk")[1]}
    ca_state = NP.device_ca_state(dev, caps["ca"])
    trust = _target_trust(scope, cfg, scope.run_id, serial, args.package)
    plan = NP.provisioning_plan(serial, caps["ca"], pol["proxy"]["device_endpoint"], caps["ca"]["origin"])
    if sc == "setup":
        res = NP.setup_required("https_inspection_unavailable" if ca_state.get("state") != "installed_verified" else "check_only", facts, caps["ca"], trust, "passive observation continues", [plan])
        res.update(ok=True, command="network setup", capabilities=caps, device_ca=ca_state, status="setup_required" if ca_state.get("state") != "installed_verified" or trust["user_ca_trust"] not in ("trusted", "domain_specific") else "ready_to_verify")
        if args.out:
            if os.path.exists(args.out):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
            os.makedirs(args.out)
            open(os.path.join(args.out, "https-setup-guide.md"), "w").write(NP.setup_guide(facts, caps["ca"], pol["proxy"]["device_endpoint"], trust, caps["ca"]["origin"]))
            res["guide"] = os.path.join(args.out, "https-setup-guide.md")
        return emit(res, EXIT_OK)
    # provision: exactly the planned step, exactly the planned token
    if not caps["ca"]["public_cert_present"]:
        raise CliError("ca_missing", "no public CA certificate in the configured directory; nothing was copied", EXIT_USAGE)
    if args.plan_only:
        return emit({"ok": True, "command": "network provision", "plan": plan, "performed": False}, EXIT_OK)
    if args.authorize != plan["authorize_token"]:
        raise CliError("authorization_required", f"provision needs --authorize {plan['authorize_token']} (this device and this CA fingerprint)", EXIT_USAGE)
    target = f"/sdcard/Download/me-ca-{caps['ca']['sha256'][:8]}.cer"
    r = scope.exec(f"{adb} -s {NC._q(serial)} push {NC._path(pol['proxy']['confdir'])}/mitmproxy-ca-cert.cer {NC._q(target)} </dev/null 2>&1", 60)
    ok = r["exit_code"] == 0
    return emit({"ok": ok, "command": "network provision", "performed": ok, "copied_to": target if ok else None, "output": r["stdout"][-200:], "next": plan["your_steps"], "removal": plan["removal"]}, EXIT_OK if ok else EXIT_FAILURE)


def _ca_system(args, cfg, scope, adb, serial, dev, pol):
    """network ca-system plan|status|apply|remove: the system-CA lifecycle, separate from any run. apply and remove need their own exact tokens; nothing is removed automatically."""
    import me_netcap as NC, me_netproxy as NP
    apps = [x for x in [args.package] + [y for y in (args.apps or "").split(",") if y]]
    for a_ in apps:
        if not PACKAGE_RE.match(a_ or ""):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"not a valid Android package name: {a_}"])
    host = scope if pol["capture_host"] == "execution" else NC.LocalHost(os.path.expanduser("~"), scope.run_id)
    eng = NC.MitmproxyEngine(host, pol, scope.run_id)
    ca = eng.check_capabilities()["ca"]
    if not ca["public_cert_present"]:
        raise CliError("ca_missing", "no public CA certificate in the configured directory", EXIT_USAGE)
    ident = {"subject": ca["subject"], "sha256": ca["sha256"], "not_after": ca["not_after"], "subject_hash_old": ca["subject_hash_old"]}
    act = args.action
    if act == "plan":
        return emit({"ok": True, "command": "network ca-system plan", "ca": ident, "plan": NP.system_ca_plan(serial, ca, apps), "remove_token": NP.system_ca_token(serial, ca).replace("system-ca:", "system-ca-remove:", 1)}, EXIT_OK)
    if act == "status":
        st = NP.system_ca_status(dev, ca, apps)
        return emit({"ok": True, "command": "network ca-system status", "ca": ident, "status": st}, EXIT_OK)
    token = NP.system_ca_token(serial, ca)
    if act == "apply":
        if args.authorize != token:
            raise CliError("authorization_required", f"apply needs --authorize {token} (this device and this CA fingerprint)", EXIT_USAGE)
        pem = scope.exec(f"cat {NC._path(pol['proxy']['confdir'])}/mitmproxy-ca-cert.pem", 30)["stdout"] if pol["capture_host"] == "execution" else open(os.path.expanduser(pol["proxy"]["confdir"].replace("$HOME", "~")) + "/mitmproxy-ca-cert.pem").read()
        before = NP.system_ca_status(dev, ca, apps)
        res = NP.system_ca_apply(dev, ca, pem, apps)
        after = NP.system_ca_status(dev, ca, apps)
        ok = after["state"] == "applied_verified" and not res["failed"]
        return emit({"ok": ok, "command": "network ca-system apply", "ca": ident, "before": {"state": before["state"]}, "result": res, "after": after, "lifetime": NP.SYSTEM_CA_LIFETIME,
                     "restart_needed": "restart apps that were running when this was applied"}, EXIT_OK if ok else EXIT_FAILURE)
    rtoken = token.replace("system-ca:", "system-ca-remove:", 1)
    if args.authorize != rtoken:
        raise CliError("authorization_required", f"remove needs --authorize {rtoken}", EXIT_USAGE)
    res = NP.system_ca_remove(dev, ca)
    after = NP.system_ca_status(dev, ca, apps)
    return emit({"ok": True, "command": "network ca-system remove", "result": res, "after": {"state": after["state"], "originals_missing_in_init": after["originals_missing_in_init"]}}, EXIT_OK)


def me_redact_load(refs):
    import me_redact
    return me_redact.load_secrets([x for x in (refs or "").split(",") if x], os.environ)


def cmd_correlate(args):
    """Offline: connect a platform inventory to the screens of an exploration run (declared versus observed activities, with the source of each row)."""
    import me_platform
    from me_report import read_json
    plat_path = os.path.join(args.platform, "device", "platform.json") if os.path.isdir(args.platform) else args.platform
    inv, prob = read_json(plat_path)
    if inv is None or inv.get("schema") != me_platform.SCHEMA:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"--platform: not a me.platform/1 inventory ({prob or plat_path})"])
    _need_run(args.run)
    if os.path.exists(args.out) or _inside(args.out, args.run) or _inside(args.out, os.path.dirname(plat_path)):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory outside both inputs"])
    co = me_platform.correlate(inv, args.run)
    os.makedirs(args.out)
    json.dump(co, open(os.path.join(args.out, "correlation.json"), "w"), indent=1)
    open(os.path.join(args.out, "correlation.md"), "w").write(me_platform.render_correlation(co))
    return emit({"ok": True, "command": "correlate", "read_only_on_inputs": True, "out": args.out, "counts": co["counts"], "limitations": co["limitations"],
                 "discrepancies": [{k: d[k] for k in ("kind", "activity")} for d in co["discrepancies"]]}, EXIT_OK)


def cmd_qa(args):
    """Phase 14, offline: tool-neutral QA plans over a Phase 12 model (me_qa.py). Nothing is executed; derived output goes to a NEW directory only."""
    import me_qa as QA
    sc = args.qa_command
    try:
        if sc == "build":
            probs = []
            if not args.model or not os.path.isdir(args.model): probs.append("--model must be an existing model directory")
            if not args.out or os.path.exists(args.out): probs.append("--out must be a new directory")
            if probs:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
            counts = QA.build(args.model, args.root or os.getcwd(), args.out, args.rules, args.surface, args.expectations, args.approvals, args.label, time.strftime("%Y-%m-%dT%H:%M:%S%z"), args.cleanup_note, args.links, args.spec_only, args.control_effects)
            return emit({"ok": True, "command": "qa build", "out": args.out, "counts": counts, "read_only": True,
                         "meaning": "plans, not results: no case was executed, none is passed, failed or covered; expectations are kept by source; plans can be sensitive and are not claimed safe to share"}, EXIT_OK)
        if sc in ("generate", "spec-check", "case-hash", "amend", "compare", "rederive", "reliability", "recovery-report", "unresolved", "cleanup-plan", "cleanup-run", "fault-signal", "run"):
            return _qa_exec(args, sc)
        if not args.qa:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--qa DIR is required"])
        if sc == "review":
            if not args.review_file or not args.out:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--review-file FILE and --out NEWDIR are required"])
            r = QA.review(args.qa, args.review_file, args.out, args.root)
            return emit({"ok": True, "command": "qa review", "out": args.out, "result": r, "meaning": "an agent-authored review attached beside the deterministic findings; no finding was removed or downgraded"}, EXIT_OK)
        if sc == "check":
            r = QA.check(args.qa, args.root, evidence=not args.no_evidence, model_dir=args.model)
            return emit(dict(r, command="qa check"), EXIT_OK if r["ok"] else EXIT_FAILURE)
        if sc == "trace":
            if not args.id or not args.root:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--id and --root are required"])
            r = QA.trace(args.qa, args.id, args.root)
            return emit(dict(r, command="qa trace"), EXIT_OK if r.get("ok") else EXIT_FAILURE)
        if sc == "query":
            r = QA.query(args.qa, args.rule, args.status, args.expectation, args.tier, args.kind, True if args.review == "yes" else (False if args.review == "no" else None), args.confidence, args.risk, args.package, args.limit)
            return emit(dict(r, command="qa query", read_only=True), EXIT_OK)
    except (OSError, ValueError, KeyError) as e:
        raise CliError("usage_error", f"qa {sc}: {e}", EXIT_USAGE)
    raise CliError("usage_error", "unknown qa command", EXIT_USAGE)


def _qa_exec(args, sc):
    """Phase 15: declarative executable specifications (me_testgen) and their interpreter (me_testrun). generate, spec-check, case-hash and compare are offline; run needs an explicit authorization file."""
    import me_testgen as G, me_testrun as T
    if sc == "case-hash":
        if not args.qa:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--qa DIR is required"])
        rows = [r for r in G.case_hashes(args.qa) if not args.id or r["case_id"] == args.id]
        return emit({"ok": True, "command": "qa case-hash", "cases": rows, "read_only": True, "meaning": "the revision hash of each plan case, for an approval record to bind to; this lists hashes, it approves nothing"}, EXIT_OK)
    if sc == "generate":
        probs = [m for c, m in ((args.qa, "--qa PLAN_DIR"), (args.approvals, "--approvals FILE (me.qa-exec-approvals/1)"), (args.out and not os.path.exists(args.out), "--out must be a NEW directory")) if not c]
        if probs:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
        counts = G.generate(args.qa, args.root or os.getcwd(), args.approvals, args.out, args.rules, time.strftime("%Y-%m-%dT%H:%M:%S%z"), negatives=tuple(args.negative_control or ()), cleanup_path=args.cleanup_records, baseline_path=args.baseline_captures)
        return emit({"ok": True, "command": "qa generate", "out": args.out, "counts": counts, "read_only": True,
                     "meaning": "executable specifications for approved cases only; nothing was run; a run needs its own authorization bound to the spec hashes"}, EXIT_OK)
    if sc == "amend":
        probs = [m for c, m in ((args.qa, "--qa PLAN_DIR"), (args.baseline_captures, "--baseline-captures FILE"), (args.amend_case, "--amend-case ID (repeat)"), (args.out and not os.path.exists(args.out), "--out must be a NEW directory")) if not c]
        if probs:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
        doc = G.propose_amendments(args.qa, args.root or os.getcwd(), set(args.amend_case), args.baseline_captures, args.out)
        return emit({"ok": True, "command": "qa amend", "out": args.out, "cases": doc["cases"], "read_only": True, "meaning": doc["meaning"]}, EXIT_OK)
    if sc == "spec-check":
        if not args.specs:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--specs DIR is required"])
        r = G.check(args.specs, args.qa)
        return emit(dict(r, command="qa spec-check"), EXIT_OK if r["ok"] else EXIT_FAILURE)
    if sc == "rederive":
        if not args.run_dir or len(args.run_dir) != 1 or not args.out or os.path.exists(args.out):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["exactly one --run-dir DIR (a sealed qa run) and a NEW --out DIR are required"])
        try:
            r = T.rederive_run(args.run_dir[0], args.out)
        except ValueError as e:
            raise CliError("usage_error", str(e), EXIT_USAGE)
        return emit(dict(r, ok=True, command="qa rederive", read_only=True, meaning="corrected derived reports in a new directory; the sealed original run is only read and is unchanged"), EXIT_OK)
    if sc == "reliability":
        import me_selectors as SEL
        if not args.run_dir or not args.out or os.path.exists(args.out):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["one or more --run-dir DIR (qa execution or exploration runs, or a folder holding them) and a NEW --out DIR are required"])
        import me_recovery as RC_
        try:
            mina = RC_.load_policy(args.recovery_policy)["selector_ranking"]["min_attempts"]
        except (ValueError, OSError) as e:
            raise CliError("usage_error", f"recovery policy refused: {e}", EXIT_USAGE)
        rep_ = SEL.derive(args.run_dir, args.out, specs_dirs=[args.specs] if args.specs else (), include_labels=bool(args.include_labels), min_attempts=mina)
        return emit({"ok": True, "command": "qa reliability", "out": args.out, "apps": {a: {k: v[k] for k in ("attempts", "runs", "binding_attempts", "locator_failures", "layers")} for a, v in rep_["apps"].items()}, "identifier_ranking": {a: v["identifier_ranking"]["order_best_first"] for a, v in rep_["apps"].items()}, "amendment_proposals": len(rep_["amendment_proposals"]),
                     "read_only": True, "meaning": "a derived report over the given runs only: counts and sample sizes, locator failures kept apart from transport failures, unavailable observations and uncertain delivery; no case was changed and no database exists"}, EXIT_OK)
    if sc == "unresolved":
        import me_recovery as RC
        rd = getattr(args, "runs_dir", None) or os.environ.get("ME_RUNS_DIR")
        if not rd or not os.path.isdir(rd):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--runs-dir DIR (the directory that holds the runs) is required"])
        rows = RC.scan_unresolved(unresolved_roots(rd), args.for_package, args.for_serial)
        return emit({"ok": True, "command": "qa unresolved", "read_only": True, "runs_dir": rd, "unresolved": rows,
                     "meaning": "actions of earlier runs whose delivery is unknown or whose intent has no outcome; nothing was reclassified, written or replayed; a new run that includes a related case is blocked until its authorization decides each one (recovery.prior_unresolved)"}, EXIT_OK)
    if sc in ("cleanup-plan", "cleanup-run"):
        import me_cleanup as CL
        if not args.run_dir or len(args.run_dir) != 1:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["exactly one --run-dir DIR is required"])
        r = CL.plan(args.run_dir[0]) if sc == "cleanup-plan" else CL.cleanup(args.run_dir[0], execute=bool(args.execute))
        return emit(dict(r, ok=True, command=f"qa {sc}", read_only=(sc == "cleanup-plan" or not args.execute)), EXIT_OK)
    if sc == "fault-signal":
        import me_cleanup as CL, me_recovery as RC
        if not (args.run_dir and len(args.run_dir) == 1 and args.fault_authorization and args.role and args.signal):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--run-dir DIR, --fault-authorization FILE, --role and --signal are required"])
        try:
            fa = json.load(open(args.fault_authorization))
        except (OSError, ValueError) as e:
            raise CliError("usage_error", f"unreadable fault authorization: {e}", EXIT_USAGE)
        if fa.get("schema") != RC.FAULT_SCHEMA or not isinstance(fa.get("fault_id"), str):
            raise CliError("usage_error", "not a fault authorization", EXIT_USAGE)
        try:
            recorded = json.load(open(os.path.join(args.run_dir[0], "manifest.json"))).get("fault_injection") or {}
        except (OSError, ValueError):
            recorded = {}
        if recorded.get("fault_id") != fa["fault_id"] or recorded.get("sha256") != hashlib.sha256(open(args.fault_authorization, "rb").read()).hexdigest():
            raise CliError("authorization_refused", "this run was not started under this fault authorization (the manifest records its id and hash)", EXIT_USAGE)
        r = CL.signal_resource(args.run_dir[0], args.role, args.signal, fa.get("permitted_signals"))
        return emit(dict(r, ok=bool(r.get("sent")), command="qa fault-signal"), EXIT_OK if r.get("sent") else EXIT_FAILURE)
    if sc == "recovery-report" and getattr(args, "retrospective", False):
        import me_selectors as SEL
        if not args.run_dir or not args.out or os.path.exists(args.out):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--retrospective needs one or more --run-dir DIR and a NEW --out DIR"])
        rep_ = SEL.retrospective_recovery(args.run_dir, args.out)
        return emit({"ok": True, "command": "qa recovery-report --retrospective", "out": args.out, "analysis": "retrospective", "read_only": True, "note": rep_["note"], "apps": {a: {k: v[k] for k in ("qa_runs", "explore_runs", "cases", "runs_with_phase16_ledger")} for a, v in rep_["apps"].items()}}, EXIT_OK)
    if sc == "recovery-report":
        import me_recovery as RC
        if not args.run_dir or len(args.run_dir) != 1:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["exactly one --run-dir DIR (a qa run) is required"])
        return emit(dict(RC.recovery_report(args.run_dir[0]), ok=True, command="qa recovery-report", read_only=True), EXIT_OK)
    if sc == "compare":
        if not args.run_dir or len(args.run_dir) < 2:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["two or more --run-dir DIR are required"])
        return emit(dict(T.compare_runs(args.run_dir), ok=True, command="qa compare"), EXIT_OK)
    return _qa_run(args, G, T)


def _qa_run(args, G, T):
    import me_runner
    from me_run import RunDir
    probs = [m for c, m in ((args.specs, "--specs DIR"), (args.authorization, "--authorization FILE")) if not c]
    if probs:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
    chk = G.check(args.specs)
    if not chk["ok"]:
        raise CliError("spec_invalid", "the specification set failed its check; nothing was run", EXIT_USAGE, problems=chk["problems"][:10])
    hdr, specs = G.load_specs(args.specs)
    sel = args.select or "suite"
    specs = [s_ for s_ in specs if (sel == "all") or (sel == "negative-controls") == bool(s_.get("negative_control"))]
    if not specs:
        raise CliError("usage_error", f"no specification matches --select {sel}", EXIT_USAGE)
    auth = T.load_auth(args.authorization)
    import me_recovery as RC
    try:
        rpol = RC.load_policy(args.recovery_policy)
    except (ValueError, OSError) as e:
        raise CliError("usage_error", f"recovery policy refused: {e}", EXIT_USAGE)
    fault = None
    if args.fault_authorization:
        try:
            fault = json.load(open(args.fault_authorization))
        except (OSError, ValueError) as e:
            raise CliError("usage_error", f"unreadable fault authorization: {e}", EXIT_USAGE)
        ident0 = {"serial": (auth.get("device") or {}).get("serial"), "package": auth["package"], "apk_sha256": (auth.get("build") or {}).get("apk_sha256")}
        fprob = RC.fault_problems(fault, rpol, auth, ident0)                           # refused BEFORE the run directory exists and before any device contact; re-checked against the verified identity below
        if fprob:
            raise CliError("authorization_refused", "fault authorization refused", EXIT_USAGE, problems=fprob)
    if args.engine != "simulated":
        if not args.authorization_ledger:
            raise CliError("usage_error", "a live run needs --authorization-ledger FILE (single-use accounting of run authorizations)", EXIT_USAGE)
        try:
            T.consume_authorization(args.authorization, args.authorization_ledger, "pending")
        except ValueError as e:
            raise CliError("authorization_refused", str(e), EXIT_USAGE)
    specs = T.order_specs(specs, auth)                         # run order = the authorization's explicit case order; specs it does not list are not run
    if not specs:
        raise CliError("usage_error", "the authorization lists none of the selected specifications (case id and spec hash)", EXIT_USAGE)
    rules = hdr.get("rules") or G.DEFAULT_RULES
    simulated = args.engine == "simulated"
    cfg = load_cfg(args, require_remote=not simulated)
    pkg = auth["package"]
    gate_only = False
    if not simulated:                                                                 # an unresolved action of an earlier run that blocks EVERY selected case is decided from local files alone: no scope, lock, tunnel, engine, device call or remote cleanup
        prior0 = RC.scan_unresolved(unresolved_roots(cfg["runs_dir"]), pkg, (auth.get("device") or {}).get("serial"))
        bymap0, blk0 = {x["plan"]["case_id"]: x for x in specs}, RC.recovery_block(auth)
        gate_only = bool(prior0) and all((lambda g: bool(g["missing"] or g["insufficient"]))(RC.prior_gate(prior0, x["plan"]["case_id"], x, bymap0, blk0)) for x in specs)
    scope = None if (simulated or gate_only) else scope_for(cfg)
    run_id = scope.run_id if scope else me_runner.new_run_id()
    run = RunDir(cfg["runs_dir"], run_id, subdirs=("device", "logs", "errors", "actions", "exec"))
    needs_ui = any(not s_.get("ui_free") for s_ in specs) and not gate_only
    opened, runner_ref = [], []                                                     # engines actually opened (provenance), and the runner for the final record
    run.update_manifest(engine=args.engine if needs_ui else "none", execution=T.execution_provenance(args.engine, specs, []), command="qa run", mode="qa_execution", authorized=True, target={"package": pkg}, config=cfg.redacted(), device=None, counts={},
                        qa_execution={"spec_set": hdr["plan"]["test_cases_sha256"], "authorized_by": auth.get("authorized_by"), "run_label": auth.get("run_label"),
                                      "note": "every step comes from an approved spec under an explicit authorization; the interpreter chooses nothing"})
    run.update_manifest(recovery_policy={"schema": rpol["schema"], "source": args.recovery_policy or "built-in defaults", "sha256": hashlib.sha256(open(args.recovery_policy, "rb").read()).hexdigest() if args.recovery_policy else None,
                                         "observation_retry": rpol["observation_retry"], "late_effect": rpol["late_effect"], "reentry": rpol["reentry"]})
    log(f"run {run_id} -> {run.path} (qa run, {len(specs)} specs)")
    prior = RC.scan_unresolved(unresolved_roots(cfg["runs_dir"]), pkg, (auth.get("device") or {}).get("serial"), exclude=(run_id,))                   # local file reads only, before any device contact
    run.update_manifest(prior_unresolved={"count": len(prior), "runs": sorted({u["run_id"] for u in prior}), "items": prior[:200],
                                          "note": "actions of earlier runs with unknown delivery or an unresolved intent; related cases are blocked unless this run's authorization decides each one"})
    for u in prior:
        log(f"earlier run {u['run_id']} ({u['run_state']}): action {u['key']} is {u['status']}")
    if fault:
        run.update_manifest(fault_injection={"fault_id": fault["fault_id"], "sha256": hashlib.sha256(open(args.fault_authorization, "rb").read()).hexdigest(), "case_id": fault["case_id"], "step": fault["step"], "stage": fault["stage"],
                                             "note": "test facility; a pause at an exact point, activated once"})
    import me_cleanup as CL
    CL.record_process(run.path, "runner", os.getpid(), run_id)
    if gate_only:
        run.update_manifest(device_contact={"made": False, "reason": "every selected case is blocked by an unresolved action of an earlier run: no scope, lock, tunnel, engine, device call or remote cleanup was started"})
    if scope is not None:
        _orig_tunnel = scope.local_tunnel                       # the promoted runner stays unchanged: the local ssh tunnel is recorded (pid, start time, command line, user) by this wrapper
        def _recorded_tunnel(*a, _o=_orig_tunnel, _rd=run.path, _id=run_id, **k):
            before = {t.pid for t in scope.tunnels}
            out = _o(*a, **k)
            for t in scope.tunnels:
                if t.pid not in before:
                    try: CL.record_process(_rd, "tunnel", t.pid, _id, marker=False)
                    except Exception: pass
            return out
        scope.local_tunnel = _recorded_tunnel
    status, exit_code, summary = "failed", EXIT_FAILURE, None
    try:
        if simulated:
            from me_sim import GraphSimEngine
            engine = GraphSimEngine(args.scenario)
            if needs_ui:
                engine.open(pkg, ".Home"); opened.append("simulated")
            ident = {"serial": args.serial or (auth.get("device") or {}).get("serial"), "package": pkg, "installed": True, "apk_sha256": (auth.get("build") or {}).get("apk_sha256"),
                     "version_name": (auth.get("build") or {}).get("version_name"), "version_code": (auth.get("build") or {}).get("version_code"), "simulated": True}
            runner = T.ExecRunner(engine, run, pkg, specs, auth, ident, os.environ, rules, settle_s=args.settle_seconds, policy=rpol, fault=fault, prior_unresolved=prior)
            runner_ref.append(runner)
            runner.run_all()
        elif gate_only:
            from me_engine import UIEngine
            ident = {"serial": (auth.get("device") or {}).get("serial"), "package": pkg, "installed": None, "apk_sha256": (auth.get("build") or {}).get("apk_sha256"), "version_name": None, "version_code": None, "verified": False, "no_device_contact": True, "note": "no device contact: nothing was verified"}
            runner = T.ExecRunner(UIEngine(), run, pkg, specs, auth, ident, os.environ, rules, settle_s=0, policy=rpol, prior_unresolved=prior)
            runner_ref.append(runner)
            runner.run_all()
        else:
            import me_lifecycle as L
            serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]
            with scope.session(serial, args.engine if needs_ui else "operation_only"):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                ops = L.Ops(scope, serial, pkg, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, locked=False)       # read-only identity steps under the session's lock
                st = ops.state()
                info = ops.apk_info(None, True) if st.get("installed") else {}
                f0 = ((info.get("apk_set") or {}).get("files") or [{}])[0]
                ident = {"serial": serial, "package": pkg, "installed": bool(st.get("installed")), "apk_sha256": f0.get("sha256"), "version_name": st.get("version_name"), "version_code": st.get("version_code")}
                run.write_json("exec/identity.json", ident)
                os.makedirs(run.p("storage"), exist_ok=True)

                probe_n = [0]

                def collector(label, _serial=serial):
                    """Read-only storage snapshot through the session's own scope (the same collector as `storage-snapshot`); the file stays in the run and its data is summarised without values."""
                    import me_storage
                    probe_n[0] += 1
                    o2 = L.Ops(scope, _serial, pkg, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, locked=False)
                    o2.sink = run
                    res_ = me_storage.op_snapshot(o2, {"label": f"{label}-{probe_n[0]}", "series": "qa-run", "pre": o2.state()})
                    run.write_json(res_["artifact"]["path"], res_["artifact"]["data"])
                    return res_["artifact"]["data"]
                probe = lambda label: T.snapshot_probe(collector, label)

                guarded = T.make_guarded(L.execute, lambda _s=serial: L.Ops(scope, _s, pkg, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, locked=True), run)   # the EXISTING guarded operations run through lifecycle.execute under the session's lock; their own tokens were already validated by the runner
                bad = T.identity_problems(auth, ident)
                if fault:
                    fprob2 = RC.fault_problems(fault, rpol, auth, ident)
                    if fprob2:
                        raise CliError("authorization_refused", "the fault authorization does not match the verified device and build", EXIT_USAGE, problems=fprob2)
                args.package, args.activity = pkg, None
                from me_engine import UIEngine
                engine = None
                try:
                    if not bad and needs_ui:                                           # an operation-only run opens no UI-automation session at all
                        activity = _activity_for(scope, cfg, serial, args)
                        engine = make_engine(scope, serial, cfg, args.engine)
                        engine.open(pkg, activity); opened.append(args.engine)
                    runner = T.ExecRunner(engine or UIEngine(), run, pkg, specs, auth, ident, os.environ, rules, settle_s=args.settle_seconds, storage_probe=probe, guarded_exec=guarded, policy=rpol, fault=fault, prior_unresolved=prior, ownership_check=(lambda _sc=scope: not _sc.lock_lost), ack_provider=T.file_ack_provider(run, timeout_s=args.ack_timeout, agent_ack_allowed=bool((auth.get("permission_policy") or {}).get("agent_acknowledgement"))))
                    runner_ref.append(runner)
                    runner.run_all()
                finally:
                    try:
                        engine and engine._e.close()
                    except Exception:
                        pass
        summary = T.finish_run(runner, run, auth, hdr)
        status = "interrupted" if summary["interrupted"] else "completed"
        exit_code = EXIT_OK if not summary["privacy"]["derived_files_with_private_values"] and not summary["interrupted"] else EXIT_PARTIAL
    except me_runner.DeviceBusy as e:
        status, exit_code = "device_busy", EXIT_BUSY; run.add_error("device_busy", e)
    except CliError:
        raise
    except Exception as e:
        run.add_error("qa_run_failed", f"{type(e).__name__}: {str(e)[:200]}")
        status = "failed"
    finally:
        try:
            import me_report
            run.update_manifest(execution=T.execution_provenance(args.engine, specs, opened, runner_ref[0].results if runner_ref else []))
            run.finish(status, status, counts={"specs": len(specs)})
            run.update_manifest(integrity="integrity.json")
            me_report.build_integrity(run.path)
            import me_privacy
            me_privacy.restrict(run.path)
        except Exception:
            pass
    return emit({"ok": exit_code == EXIT_OK, "command": "qa run", "status": status, "run_id": run_id, "run_dir": run.path, "summary": summary and {"suite": summary["suite"], "negative_controls": summary["negative_controls"], "privacy": summary["privacy"]},
                 "meaning": "results with outcome and cause kept apart; a negative control's deliberate failure is not an application failure; raw captures are sensitive source evidence"}, exit_code)


def cmd_surface(args):
    """Phase 13, offline and read-only on every input: the attack-surface layer over a Phase 12 model (me_surface.py). Derived output goes to a NEW directory only."""
    import me_surface as SF
    sc = args.surface_command
    try:
        if sc == "build":
            probs = []
            if not args.model or not os.path.isdir(args.model): probs.append("--model must be an existing model directory")
            if not args.out or os.path.exists(args.out): probs.append("--out must be a new directory")
            if probs:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
            counts = SF.build(args.model, args.root or os.getcwd(), args.out, args.rules, args.reproduction, args.label, time.strftime("%Y-%m-%dT%H:%M:%S%z"), args.permission_event)
            return emit({"ok": True, "command": "surface build", "out": args.out, "counts": counts, "read_only": True,
                         "meaning": "an inventory of surface facts and indicators plus labelled concern hypotheses; nothing is classified as a vulnerability; not claimed safe to share"}, EXIT_OK)
        if not args.surface:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--surface DIR is required"])
        if sc == "check":
            r = SF.check(args.surface, args.root, evidence=not args.no_evidence, model_dir=args.model)
            return emit(dict(r, command="surface check"), EXIT_OK if r["ok"] else EXIT_FAILURE)
        if sc == "trace":
            if not args.id or not args.root:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["trace needs --id and --root"])
            r = SF.trace(args.surface, args.id, args.root)
            return emit(dict(r, command="surface trace"), EXIT_OK if r.get("ok") else EXIT_FAILURE)
        if sc == "query":
            r = SF.query(args.surface, args.rule, args.classification, args.category, True if args.qualified == "yes" else (False if args.qualified == "no" else None), args.seal_basis, args.limit)
            return emit(dict(r, command="surface query", read_only=True), EXIT_OK)
    except (OSError, ValueError) as e:
        raise CliError("usage_error", f"surface {sc}: {e}", EXIT_USAGE)
    raise CliError("usage_error", "unknown surface command", EXIT_USAGE)


def cmd_model(args):
    """Phase 12, offline and read-only on every input: build, check, trace and query the relationship model (me_model.py). Derived output goes to a NEW directory only."""
    import me_model as M
    mc = args.model_command
    try:
        if mc == "build":
            probs = []
            if not args.out or os.path.exists(args.out):
                probs.append("--out must be a new directory")
            if not args.input:
                probs.append("at least one --input KIND=PATH is needed (kinds: " + ", ".join(M.LOADERS) + ")")
            ins = []
            for x in args.input or []:
                k, _, pth = x.partition("=")
                if k not in M.LOADERS or not pth:
                    probs.append(f"invalid --input {x!r}")
                else:
                    ins.append((k, pth))
            if probs:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=probs)
            counts = M.build(args.root or os.getcwd(), ins, args.out, args.label, time.strftime("%Y-%m-%dT%H:%M:%S%z"))
            return emit({"ok": True, "command": "model build", "out": args.out, "counts": counts, "next": "run `model check --model OUT --root ROOT`",
                         "privacy": "identifiers, names, counts and evidence references only; not claimed safe to share; review before sharing"}, EXIT_OK)
        if not args.model:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--model DIR is required"])
        if mc == "check":
            r = M.check(args.model, args.root, evidence=not args.no_evidence)
            return emit(dict(r, command="model check"), EXIT_OK if r["ok"] else EXIT_FAILURE)
        if mc == "trace":
            if not args.id or not args.root:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["trace needs --id and --root"])
            r = M.trace(args.model, args.id, args.root)
            return emit(dict(r, command="model trace"), EXIT_OK if r.get("ok") else EXIT_FAILURE)
        if mc == "query":
            r = M.query(args.model, args.root, args.entity_type, args.id, args.relationship_type, args.state, args.evidence_state, args.value_state, True if args.qualified == "yes" else (False if args.qualified == "no" else None), args.from_id, args.to_id, args.limit)
            return emit(dict(r, command="model query", read_only=True), EXIT_OK if r.get("ok") else EXIT_USAGE)
    except (OSError, ValueError) as e:
        raise CliError("usage_error", f"model {mc}: {e}", EXIT_USAGE)
    raise CliError("usage_error", "unknown model command", EXIT_USAGE)


def cmd_static(args):
    """Phase 11, offline: static analysis of a local APK directory and comparison with existing runtime records. Read-only on every input; writes only into a NEW --out directory. Never touches a device and never runs the app."""
    import me_static as St, me_static_scan as Sc
    sc = args.static_command

    def load(path):
        try:
            return St.load_json(path)
        except (OSError, ValueError) as e:
            raise CliError("usage_error", f"cannot read {path}: {type(e).__name__}", EXIT_USAGE)
    try:
        if sc == "analyze":
            if not args.apk_dir or not args.out:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["analyze needs --apk-dir and --out"])
            if os.path.exists(args.out):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
            if not os.path.isdir(args.apk_dir):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--apk-dir is not a directory"])
            sig = St.load_signatures(args.signatures) if args.signatures else None
            scan = St.scan_local(args.apk_dir, os.environ.get("ME_ANDROID_SDK_ROOT"), None, not args.no_cross_check)
            inv = St.build_inventory(scan, {"label": args.label or "static", "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, sig)
            probs = St.validate_inventory(inv)
            if probs:
                inv["validation_problems"] = probs
            files = St.write_outputs(args.out, inv)
            return emit({"ok": not probs and inv["counts"]["complete_scan"], "command": "static analyze", "out": args.out, "files": files, "counts": inv["counts"], "scan_problems": inv["scan_problems"], "validation_problems": probs, "split_set": {"state": inv["split_set"]["state"], "issues": [x["code"] for x in inv["split_set"]["issues"]]}},
                        EXIT_OK if not probs and inv["counts"]["complete_scan"] else EXIT_PARTIAL)
        if sc in ("compare", "report", "validate", "refs-check") and not args.inventory:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=[f"{sc} needs --inventory"])
        inv = load(args.inventory) if args.inventory else None
        if sc == "validate":
            probs = St.validate_inventory(inv)
            cprobs = St.validate_comparison(load(args.comparison)) if args.comparison else []
            return emit({"ok": not probs and not cprobs, "command": "static validate", "inventory_problems": probs, "comparison_problems": cprobs, "note": "a heuristic structure and secret-shape check: passing it is not proof that the output holds no sensitive information; review before sharing"}, EXIT_OK if not probs and not cprobs else EXIT_FAILURE)
        if sc == "refs-check":
            if not args.apk_dir:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["refs-check needs --apk-dir"])
            every = St.all_refs(inv)
            refs = list(every) if args.all else St.select_refs(every, args.sample)
            res = Sc.resolve_refs(args.apk_dir, refs, os.environ.get("ME_ANDROID_SDK_ROOT"))
            bad = [{"kind": r["kind"], "locator": r["locator"], "reason": x["reason"]} for r, x in zip(refs, res) if not x["resolved"]]
            resolved = len(refs) - len(bad)
            return emit({"ok": not bad, "command": "static refs-check", "total_references": len(every), "checked": len(refs), "resolved": resolved, "unresolved": len(bad), "not_checked": len(every) - len(refs),
                         "sampling": "every reference was looked up again" if args.all else "a spread sample covering every kind (the first of each kind, then evenly spaced); the references not checked are NOT verified",
                         "checked_by_kind": {k: sum(1 for r in refs if r["kind"] == k) for k in sorted({r["kind"] for r in refs})}, "total_by_kind": {k: sum(1 for r in every if r["kind"] == k) for k in sorted({r["kind"] for r in every})}, "unresolved_samples": bad[:20]},
                        EXIT_OK if not bad else EXIT_FAILURE)
        if sc == "report":
            comp = load(args.comparison) if args.comparison else None
            txt = St.render_report(inv, comp)
            if args.out:
                if os.path.exists(args.out):
                    raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
                os.makedirs(args.out); open(os.path.join(args.out, "report.md"), "w").write(txt); json.dump(St.shareable_summary(inv), open(os.path.join(args.out, "summary.json"), "w"), indent=1)
            return emit({"ok": True, "command": "static report", "out": args.out, "summary": St.shareable_summary(inv)}, EXIT_OK)
        runtime = {}
        if args.platform:
            runtime["platform"] = load(args.platform)
        if args.permissions:
            runtime["permissions"] = load(args.permissions)
        if args.network:
            runtime["network"] = St.load_network(args.network)
        if args.storage:
            runtime["storage"] = load(args.storage)
        if args.exploration:
            import me_platform as Pl
            obs, _ = Pl.observed_activities(args.exploration)
            runtime["activities"] = {"names": sorted({Pl._canon(inv["identity"]["package"], n) for n in obs}), "source": "exploration run " + os.path.basename(args.exploration.rstrip("/"))}
        if not runtime.get("platform"):
            pkg = args.runtime_package or (runtime.get("permissions") or {}).get("package") or (runtime.get("network") or {}).get("package") or (runtime.get("storage") or {}).get("package")
            runtime["identity"] = {"package": pkg, "basis": "package name recorded by a runtime record that carries no build identity"}
        if args.background_policy:
            pol = load(args.background_policy)
            pats = pol.get("background_host_patterns") or []
            if not isinstance(pats, list) or not all(isinstance(x, str) and len(x) <= 200 for x in pats):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--background-policy: background_host_patterns must be a list of short regular expressions"])
            import re as _re
            [_re.compile(x) for x in pats]
            runtime["background_patterns"] = pats
        if not any(k in runtime for k in ("platform", "permissions", "network", "storage", "activities")):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["compare needs at least one runtime input (--platform, --permissions, --network, --storage, --exploration)"])
        comp = St.compare(inv, runtime)
        cprobs = St.validate_comparison(comp)
        if cprobs:
            comp["validation_problems"] = cprobs
        if args.out:
            if os.path.exists(args.out):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
            os.makedirs(args.out); json.dump(comp, open(os.path.join(args.out, "comparison.json"), "w"), indent=1, sort_keys=True); open(os.path.join(args.out, "comparison.md"), "w").write(St.render_report(inv, comp))
        return emit({"ok": not cprobs, "command": "static compare", "out": args.out, "identity": comp["identity"], "overall_state": comp["overall_state"], "qualified": comp["qualified"], "coverage": comp["coverage"], "counts_by_state": comp.get("counts_by_state"), "problems": cprobs},
                    EXIT_OK if not cprobs else EXIT_FAILURE)
    except ValueError as e:
        raise CliError("usage_error", str(e), EXIT_USAGE)


def cmd_storage(args):
    """Phase 10, offline: diff, persistence record, report and validation of storage snapshots. Read-only on every input; writes only into a NEW --out directory. Never touches a device."""
    import me_storage as Sx
    sc = args.storage_command

    def load(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise CliError("usage_error", f"cannot read {path}: {type(e).__name__}", EXIT_USAGE)

    def out_dir():
        if not args.out:
            return None
        if os.path.exists(args.out):
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--out must be a new directory"])
        os.makedirs(args.out)
        return args.out
    try:
        refs = Sx.resolved_refs([Sx.parse_ref(r) for r in (args.ref or [])])
        policy = Sx.load_policy(args.policy) if args.policy else None
        if sc == "attribute":
            need = [k for k in ("control_from", "control_to", "action_from", "action_to", "reverse_to") if not getattr(args, k)]
            if need:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["attribute needs --" + ", --".join(n.replace("_", "-") for n in need)])
            sn = {k: load(getattr(args, k)) for k in ("control_from", "control_to", "action_from", "action_to", "reverse_to")}
            mk = lambda x, y: Sx.diff_snapshots(sn[x], sn[y], None, policy)
            att = Sx.attribute_changes(mk("control_from", "control_to"), mk("action_from", "action_to"), mk("action_to", "reverse_to"), mk("action_from", "reverse_to"), policy)
            att["references"] = refs; o = out_dir()
            if o:
                json.dump(att, open(os.path.join(o, "storage-attribution.json"), "w"), indent=1); open(os.path.join(o, "storage-attribution.md"), "w").write(Sx.render_attribution(att))
            return emit({"ok": True, "command": "storage attribute", "out": o, "counts": att["counts"]}, EXIT_OK)
        if sc in ("report", "validate"):
            if not args.snapshot or len(args.snapshot) != 1:
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["exactly one --snapshot is required"])
            snap = load(args.snapshot[0]); probs = Sx.validate_snapshot(snap)
            if sc == "validate":
                return emit({"ok": not probs, "command": "storage validate", "problems": probs, "evidence_completeness": (snap.get("evidence_completeness") or {}).get("state")}, EXIT_OK if not probs else EXIT_FAILURE)
            if probs:
                raise CliError("storage_invalid", "; ".join(probs), EXIT_FAILURE)
            o = out_dir()
            if o:
                open(os.path.join(o, "storage-report.md"), "w").write(Sx.render_snapshot(snap)); json.dump(Sx.shareable_summary(snap), open(os.path.join(o, "storage-summary.json"), "w"), indent=1)
            return emit({"ok": True, "command": "storage report", "out": o, "summary": Sx.shareable_summary(snap)}, EXIT_OK)
        if sc == "diff":
            if not (args.before and args.after):
                raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--before and --after are required"])
            d = Sx.diff_snapshots(load(args.before), load(args.after), refs or None, policy); o = out_dir()
            if o:
                json.dump(d, open(os.path.join(o, "storage-diff.json"), "w"), indent=1); open(os.path.join(o, "storage-diff.md"), "w").write(Sx.render_diff(d)); __import__("me_report").seal_files(o, ["storage-diff.json", "storage-diff.md"])
            return emit({"ok": True, "command": "storage diff", "out": o, "counts": d["counts"], "counts_by_category": d["counts_by_category"], "evidence_completeness": d["evidence_completeness"]}, EXIT_OK)
        if not args.snapshot or len(args.snapshot) < 2 or len(args.transition or []) != len(args.snapshot) - 1:
            raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["persistence needs two or more --snapshot and exactly one --transition between each pair"])
        p = Sx.persistence_record([load(x) for x in args.snapshot], args.transition, refs or None, policy); o = out_dir()
        if o:
            json.dump(p, open(os.path.join(o, "storage-persistence.json"), "w"), indent=1); open(os.path.join(o, "storage-persistence.md"), "w").write(Sx.render_persistence(p)); __import__("me_report").seal_files(o, ["storage-persistence.json", "storage-persistence.md"])
        return emit({"ok": True, "command": "storage persistence", "out": o, "summary_by_transition": p["summary_by_transition"], "evidence_completeness": p["evidence_completeness"]}, EXIT_OK)
    except ValueError as e:
        raise CliError("usage_error", str(e), EXIT_USAGE)


LIFECYCLE_OPS = ("apk-info", "status", "platform", "network-watch", "permissions", "device-state", "install", "launch", "stop", "restart", "backup", "restore", "reset", "reinstall", "permission-set", "permission-matrix", "device-behavior", "permission-prompt-inspect", "permission-prompt", "storage-snapshot", "static-analyze")
LIFECYCLE_RO = ("apk-info", "status", "platform", "network-watch", "permissions", "device-state", "permission-prompt-inspect", "storage-snapshot", "static-analyze")


def unresolved_roots(runs_dir):
    """Where earlier unresolved actions are looked for: this runs directory AND the whole runs tree it lives in (the nearest ancestor directory named `runs`) AND ME_EXTRA_RUN_ROOTS (colon-separated).
    A different runs directory must not hide an earlier possible effect."""
    roots, p = [runs_dir], os.path.dirname(os.path.abspath(runs_dir))
    while p and p != os.path.dirname(p):
        if os.path.basename(p) == "runs":
            roots.append(p); break
        p = os.path.dirname(p)
    roots += [x for x in os.environ.get("ME_EXTRA_RUN_ROOTS", "").split(":") if x]
    return roots


def cmd_lifecycle(args):
    """Phase 2 lifecycle command. Separate from exploration: `explore` never calls this. Authorization and argument checks
    happen before any run directory, device session or device command exists."""
    import me_lifecycle as L, me_runner
    from me_run import RunDir
    op = args.command
    verify_only = op == "backup" and bool(getattr(args, "verify", None))
    read_only = op in LIFECYCLE_RO or verify_only
    problems = []
    if not PACKAGE_RE.match(args.package or ""):
        problems.append("--package: not a valid Android package name")
    need = {"install": ("apk_set", "mode"), "reinstall": ("apk_set", "mode"), "restore": ("backup",), "reset": ("backup",), "permission-set": ("permission", "action"),
            "permission-matrix": ("permissions",), "static-analyze": ("apk_set",), "device-behavior": ("scenario",), "permission-prompt": ("permission", "choice", "seen", "inspection")}.get(op, ())
    for k in need:
        if not getattr(args, k, None):
            problems.append(f"--{k.replace('_', '-')} is required for {op}")
    if op == "apk-info" and not (args.apk_set or args.from_installed):
        problems.append("apk-info needs --apk-set DIR or --from-installed")
    if op == "reinstall" and getattr(args, "mode", None) == "clean" and not args.backup:
        problems.append("--backup is required for a clean reinstall (it removes the app data)")
    if problems:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=problems)
    try:
        if op in L.MUTATING and not verify_only:
            exact = {"permission-set": f"permission-set:{args.package}:{getattr(args, 'permission', None)}:{getattr(args, 'action', None)}",
                     "permission-matrix": f"permission-matrix:{args.package}:{getattr(args, 'permissions', None)}",
                     "device-behavior": f"device-behavior:{getattr(args, 'scenario', None)}:{args.package}"}.get(op)
            if op == "permission-prompt":                          # bound to the device too: the serial must be explicit (--serial or ME_DEVICE_SERIAL)
                serial_ = args.serial or load_cfg(args).get("device_serial")
                if not serial_:
                    raise L.LifecycleError("usage_error", "permission-prompt needs an explicit device: pass --serial (the authorization token is bound to it)", 64)
                args.serial = serial_
                exact = f"permission-prompt:{serial_}:{args.package}:{args.permission}:{args.choice}"
            L.check_authorization(op, args.package, args.authorize, exact)
            L.check_package_allowed(args.package)
            ack_op = L.recovery_ack_op(op, getattr(args, "mode", None))
            if ack_op and not args.dry_run:                      # reset / clean reinstall: explicit, bound acknowledgment of the recovery limits
                L.check_recovery_acknowledgment(ack_op, args.package, getattr(args, "acknowledge_recovery_limits", None))
    except L.LifecycleError as e:
        raise CliError(e.code, str(e), e.exit_code, extra=e.extra)           # keep structured detail (for example the exact flag to pass)
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    run_id = scope.run_id
    run = RunDir(cfg["runs_dir"], run_id, subdirs=("device", "lifecycle", "logs", "errors") + (("network",) if op == "network-watch" else ()) + (("storage",) if op == "storage-snapshot" else ()) + (("static-analysis",) if op == "static-analyze" else ()))
    intended = {"apk_set": getattr(args, "apk_set", None), "mode": getattr(args, "mode", None), "backup": getattr(args, "backup", None) or getattr(args, "verify", None),
                "from_installed": getattr(args, "from_installed", None) or None,
                "acknowledged_recovery_limits": getattr(args, "acknowledge_recovery_limits", None),
                "permission": getattr(args, "permission", None), "action": getattr(args, "action", None), "scenario": getattr(args, "scenario", None),
                "permissions": [x for x in (getattr(args, "permissions", None) or "").split(",") if x] or None, "platform": getattr(args, "platform", None),
                "choice": getattr(args, "choice", None), "seen": getattr(args, "seen", None), "inspection": getattr(args, "inspection", None),
                "duration": getattr(args, "duration", None), "interval": getattr(args, "interval", None), "label": getattr(args, "label", None), "year": getattr(args, "year", None),
                "signatures": getattr(args, "signatures", None), "no_cross_check": getattr(args, "no_cross_check", False), "series": getattr(args, "series", None), "access": getattr(args, "access", None), "references": [__import__("me_storage").parse_ref(r) for r in (getattr(args, "ref", None) or [])] or None,
                "db_schema": not getattr(args, "no_db_schema", False)}
    run.update_manifest(engine="lifecycle", command=op + ("-verify" if verify_only else ""), authorized=args.authorize if not read_only else None,
                        target={"package": args.package}, dry_run=bool(args.dry_run), config=cfg.redacted(), device=None, counts={})
    log(f"run {run_id} -> {run.path} ({op} {args.package})")
    exit_code, status, rec = EXIT_FAILURE, "failed", None
    try:
        serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]

        guard = None if (read_only or args.dry_run) else L.LifecycleGuard(run.path, unresolved_roots(cfg["runs_dir"]), op, args.package, serial, replay=getattr(args, "authorize_replay", None))      # before the lock: a refusal sends nothing

        def go():
            ops = L.Ops(scope, serial, args.package, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, dry_run=bool(args.dry_run), locked=not read_only,
                        acknowledged_recovery_limits=getattr(args, "acknowledge_recovery_limits", None))
            ops.guard = guard
            ops.activity = getattr(args, "activity", None)            # optional explicit activity (see _resolve_component); None = resolve the launcher activity
            ops.sink = run                                        # lets a Phase 7 operation persist its recovery plan and the raw device output in this run
            if verify_only:
                m, inv = ops.load_backup(args.verify)
                return {"schema": "me.lifecycle/1", "operation": "backup-verify", "package": args.package, "serial": serial, "outcome": "ok", "steps": ops.steps, "checks": [],
                        "result": {"manifest": args.verify, "tar_sha256": m["tar_sha256"], "tar_bytes": m["tar_bytes"], "members": m["members"], "inventory_digest": m["inventory_digest"]},
                        "intended": intended}
            return L.execute(op, ops, intended)
        if read_only:
            rec = go()
        else:
            with scope.session(serial, "lifecycle"):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                rec = go()
        outcome = rec["outcome"]
        status = outcome
        exit_code = {"ok": EXIT_OK, "dry_run": EXIT_OK, "refused": EXIT_USAGE, "verification_failed": EXIT_FAILURE}.get(outcome, rec.get("exit_code", EXIT_FAILURE))
        if outcome in ("refused", "failed"):
            run.add_error(rec["error"]["code"], rec["error"]["message"])
    except L.LifecycleError as e:                         # refusal raised outside execute() (for example while loading a backup)
        rec = {"schema": "me.lifecycle/1", "operation": op, "package": args.package, "outcome": "refused" if e.exit_code == 64 else "failed",
               "error": {"code": e.code, "message": str(e), "extra": e.extra}, "steps": [], "checks": [], "intended": intended}
        status, exit_code = rec["outcome"], e.exit_code
        run.add_error(e.code, e)
    except me_runner.DeviceBusy as e:
        status, exit_code = "device_busy", EXIT_BUSY
        run.add_error("device_busy", e)
    except (me_runner.StaleOwnerAmbiguous, me_runner.StaleCleanupFailed) as e:
        status, exit_code = "stale_owner_ambiguous", EXIT_BUSY
        run.add_error("stale_owner_ambiguous", e)
    except CliError as e:
        status, exit_code = e.code, e.exit_code
        run.add_error(e.code, e)
    except me_runner.Cancelled as e:
        status, exit_code = "interrupted", EXIT_INTERRUPTED
        rec = getattr(e, "lifecycle_record", rec)                  # partial steps; a step cut short is recorded as outcome unknown
        run.add_error("interrupted", "interrupted by signal")
    except me_runner.RunnerError as e:
        status, exit_code = "runner_error", EXIT_UNAVAILABLE
        run.add_error("runner_error", e)
    finally:
        for ev in scope.events:
            run.append_jsonl("logs/events.jsonl", ev)
        if rec is not None:
            res_ = rec.get("result") or {}
            if op == "platform" and isinstance(res_, dict) and res_.get("inventory"):
                run.write_json("device/platform.json", res_.pop("inventory"))        # the full inventory is its own file; the operation record keeps the summary
            if isinstance(res_, dict) and res_.get("artifact"):                      # Phase 7 operations: the full record is its own file, the operation record keeps the summary
                a_ = res_.pop("artifact")
                run.write_json(a_["path"], a_["data"])
                rec["result"] = {**(res_.get("summary") or {}), "artifact_file": a_["path"]}
            run.write_json("lifecycle/operation.json", rec)
        failed = [c for c in (rec or {}).get("checks", []) if not c["ok"]]
        run.finish(status, status, counts={"steps": len((rec or {}).get("steps", [])), "checks": len((rec or {}).get("checks", [])), "checks_failed": len(failed)})
        if op in ("platform", "network-watch", "storage-snapshot", "static-analyze", "permissions", "device-state", "permission-set", "permission-matrix", "device-behavior", "permission-prompt", "permission-prompt-inspect"):   # the record is evidence: seal it (no exploration report for a non-exploration run)
            import me_report
            run.update_manifest(integrity="integrity.json")
            me_report.build_integrity(run.path)
    out = {"ok": exit_code == EXIT_OK, "command": op + ("-verify" if verify_only else ""), "status": status, "run_id": run_id, "run_dir": run.path, "package": args.package,
           "dry_run": bool(args.dry_run), "operation_file": os.path.join(run.path, "lifecycle", "operation.json")}
    if rec:
        out["checks"] = {"total": len(rec.get("checks", [])), "failed": [c["check"] for c in rec.get("checks", []) if not c["ok"]]}
        out["result"] = rec.get("result")
        res = rec.get("result") or {}
        for k in ("file_restoration", "application_state_restoration", "known_exclusions", "irreversible_losses", "guarantee", "irreversible_losses_observed"):
            if k in res:
                out[k] = res[k]
        lo = rec.get("launch_outcome")
        if lo:
            out["launch_outcome"] = lo                                              # launched_foreground | launched_prompt_pending | unverified | failed
        bc = res.get("backup_comparison")
        if bc:
            out["file_comparison"] = bc["file_comparison"]                          # a comparison, never a restoration
        if rec.get("intended", {}).get("acknowledged_recovery_limits"):
            out["recovery_limits_acknowledged"] = rec["intended"]["acknowledged_recovery_limits"]
        for k in ("pre_state", "post_state"):
            if rec.get(k):
                out[k] = {x: rec[k].get(x) for x in ("installed", "version_code", "uid", "foreground", "pids", "data_dir_present", "first_install", "last_update", "keystore_entries_for_uid")}
        if rec.get("error"):
            out["error"] = rec["error"]
    return emit(out, exit_code)


# ---- agent-led exploration (Phase 4, substage 4b): local session service + short client commands ------------------------------------------
AGENT_ENGINES = ("appium", "mobilemcp", "maestro", "simulated")


def _agent_policy(args):
    """Same policy inputs as `explore`: deny pattern, dialog exceptions and the opt-in input policy."""
    problems, ipol, dx, info = [], None, [], None
    if not PACKAGE_RE.match(args.package or ""):
        problems.append("--package: not a valid Android package name")
    if args.deny_pattern:
        try:
            re.compile(args.deny_pattern)
        except re.error:
            problems.append("--deny-pattern: not a valid regular expression")
    if args.input_policy:
        try:
            import me_input
            ipol = me_input.InputPolicy.load(args.input_policy)
        except Exception as e:
            problems.append(f"--input-policy: {e}"[:300])
    if args.policy_file:
        try:
            pol = load_policy(args.policy_file)
            args.deny_pattern = "|".join(x for x in (args.deny_pattern, pol.get("deny_pattern")) if x) or None
            dx = parse_dialog_actions(pol, args.package)
            args.control_exceptions = parse_control_actions(pol, args.package)
            args.auth_flow = parse_auth_flow(pol, args.package)
            info = {"file": args.policy_file, "target": pol.get("target"), "deny_pattern": pol.get("deny_pattern"), "dialog_actions": pol.get("dialog_actions"),
                    "control_actions": args.control_exceptions or None,
                    "auth_flow": [{"id": x["id"], "account": x["account"], "serial": x["serial"], "fields": [f["id"] for f in x["fields"]], "controls": x["controls"]} for x in args.auth_flow] or None}
        except CliError as e:
            problems.append(str(e))
    allow = [x for x in (args.allow_engines or "").split(",") if x]
    for x in allow:
        if x not in AGENT_ENGINES or x == "simulated":
            problems.append(f"--allow-engines: unknown engine {x!r}")
    idle = args.idle_minutes
    idle_s = None
    if str(idle).lower() not in ("off", "0", "none"):
        try:
            idle_s = float(idle) * 60.0
            if idle_s <= 0:
                raise ValueError
        except ValueError:
            problems.append("--idle-minutes: a positive number of minutes, or 'off'")
    if args.engine != "simulated" and not args.authorized:
        problems.append("--authorized is required for a real device: confirm the app and these actions are authorized")
    if problems:
        raise CliError("usage_error" if args.engine == "simulated" or args.authorized else "authorization_required", "invalid arguments", EXIT_USAGE, problems=problems)
    return ipol, dx, info, allow, idle_s


def _agent_session_file(args, cfg=None):
    """The session descriptor: --run DIR, else the pointer of the most recent session in the runs directory."""
    run = getattr(args, "run", None)
    if not run:
        runs = getattr(args, "runs_dir", None) or os.environ.get("ME_RUNS_DIR")
        ptr = os.path.join(runs, "agent-current.json") if runs else None
        if not ptr or not os.path.isfile(ptr):
            raise CliError("no_session", "no agent session found: pass --run <run dir> (or start one with `agent start`)", EXIT_UNAVAILABLE)
        run = json.load(open(ptr))["run_dir"]
    f = os.path.join(run, "agent", "session.json")
    if not os.path.isfile(f):
        raise CliError("no_session", f"{run} has no agent session descriptor", EXIT_UNAVAILABLE)
    return run, json.load(open(f))


def _agent_call(args, req, timeout=900):
    import me_agent
    run, sess = _agent_session_file(args)
    try:
        return me_agent.client_request(sess["socket"], req, timeout)
    except (OSError, me_agent.AgentError) as e:
        raise CliError("no_session", f"the session service is not reachable ({type(e).__name__}); it may have ended: use `agent resume --run {run}`", EXIT_UNAVAILABLE)


def _agent_wait_ended(run_dir, sess, timeout=240):
    """Return only when the service has finished its cleanup: its process is gone (the engine session closed, the device lock released and the engine
    helpers reaped happen before it exits) and the run manifest is finalized. The socket disappearing earlier proves nothing about the lock."""
    pid, t0 = sess.get("pid"), time.time()

    def alive():
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    def finished():
        try:
            return json.load(open(os.path.join(run_dir, "manifest.json"))).get("finished_at") is not None
        except (OSError, ValueError):
            return False
    while time.time() - t0 < timeout and (alive() or not finished()):
        time.sleep(0.5)
    ev = []
    try:
        ev = [json.loads(l) for l in open(os.path.join(run_dir, "logs", "events.jsonl")) if l.strip()]
    except OSError:
        pass
    rel = [e.get("result") for e in ev if e.get("kind") == "lock_release"]
    return {"service_ended": not alive(), "manifest_finalized": finished(), "lock_release": (rel[-1] if rel else None),
            "waited_s": round(time.time() - t0, 1)}


def cmd_agent(args):
    sub = args.agent_command
    if sub == "start" or sub == "resume":
        return _agent_start(args)
    if sub == "serve":
        return _agent_serve(args)
    if sub == "audit":
        import me_agent
        run = args.run or _agent_session_file(args)[0]
        out = me_agent.audit(run)
        out.update(command="agent audit", run_dir=run)
        return emit(out, EXIT_OK if out["ok"] else EXIT_PARTIAL)
    req = {"cmd": {"look": "look", "capabilities": "capabilities", "memory": "memory", "status": "status", "end": "end", "renew": "renew",
                   "switch-engine": "switch_engine", "act": "act", "snapshot": "snapshot"}[sub]}
    if sub == "snapshot":
        req.update(label=args.label, series=args.series)
    if sub == "memory":
        req["brief"] = bool(args.brief)
    if sub == "end":
        req["reason"] = args.reason
    if sub == "renew":
        req.update(idle=args.idle_minutes)
    if sub == "switch-engine":
        req.update(to=args.to, reason=args.reason)
    if sub == "act":
        for k in ("action", "element", "container", "direction", "to", "reason", "version", "seen", "text_only_reason", "kind", "evidence", "action_name"):
            v = getattr(args, k, None)
            if v is not None:
                req[k] = v
        if args.plan_only:
            req["plan_only"] = True
    run_dir, sess = _agent_session_file(args)
    out = _agent_call(args, req)
    if out.get("ok") and (sub == "end" or (sub == "act" and args.action == "stop")):
        out.update(_agent_wait_ended(run_dir, sess))
    verdict = out.get("verdict")
    code = EXIT_OK if out.get("ok") else (EXIT_PARTIAL if verdict in ("refused", "unsupported", "stopped", "unknown_delivery") else EXIT_FAILURE)
    out["command"] = f"agent {sub}"
    return emit(out, code)


def _agent_start(args):
    import me_runner, me_agent, subprocess
    resume = None
    if args.agent_command == "resume":
        resume = os.path.abspath(args.run)
        mem = os.path.join(resume, "memory.json")
        if not os.path.isfile(mem):
            raise CliError("usage_error", f"{resume} has no memory.json to resume from", EXIT_USAGE)
        if not args.package:
            args.package = json.load(open(mem)).get("package")
    orig_deny = args.deny_pattern
    args.control_exceptions, args.auth_flow = [], []
    ipol, dx, info, allow, idle_s = _agent_policy(args)
    cfg = load_cfg(args, require_remote=args.engine != "simulated")
    _prior_unresolved_refusal(args, cfg, args.package)
    cx, serial_ = _control_scope(args, cfg)
    _auth_scope(args, cfg)
    run_id = me_runner.new_run_id()
    run_dir = os.path.join(cfg["runs_dir"], run_id)
    argv = [sys.executable, "-B", os.path.abspath(__file__), "--runs-dir", cfg["runs_dir"]]
    if getattr(args, "config", None):
        argv += ["--config", args.config]
    argv += ["agent", "serve", "--run-id", run_id, "--engine", args.engine, "--package", args.package, "--settle-seconds", str(args.settle_seconds),
             "--idle-minutes", str(args.idle_minutes), "--scenario", args.scenario]
    for flag, val in (("--serial", args.serial), ("--activity", args.activity), ("--policy-file", args.policy_file), ("--input-policy", args.input_policy), ("--network-policy", getattr(args, "network_policy", None)),
                      ("--deny-pattern", orig_deny), ("--allow-engines", args.allow_engines), ("--resume-from", resume)):
        if val:
            argv += [flag, val]
    if args.authorized:
        argv.append("--authorized")
    if args.allow_text_only:
        argv.append("--allow-text-only")
    logp = os.path.join(me_agent.socket_dir(), f"{run_id}.start.log")
    with open(logp, "w") as lf:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=lf, stderr=lf, start_new_session=True)
    ready, failed = os.path.join(run_dir, "agent", "ready.json"), os.path.join(run_dir, "agent", "failed.json")
    t0 = time.time()
    while time.time() - t0 < 300:
        if os.path.isfile(ready):
            r = json.load(open(ready))
            return emit({"ok": True, "command": f"agent {args.agent_command}", "run_id": run_id, "run_dir": run_dir, "service_pid": proc.pid, "socket": r["socket"],
                         "engine": args.engine, "idle_minutes": None if idle_s is None else idle_s / 60.0, "resumed_from": resume, "first_digest_version": r.get("version"),
                         "next": "agent look, open evidence.view, then agent act ..."}, EXIT_OK)
        if os.path.isfile(failed):
            f = json.load(open(failed))
            return emit({"ok": False, "command": f"agent {args.agent_command}", "error": f}, EXIT_FAILURE)
        if proc.poll() is not None:
            tail = open(logp).read()[-600:]
            return emit({"ok": False, "command": f"agent {args.agent_command}", "error": {"code": "service_exited", "message": tail}}, EXIT_FAILURE)
        time.sleep(0.5)
    return emit({"ok": False, "command": f"agent {args.agent_command}", "error": {"code": "start_timeout", "message": "the session service did not become ready in 300 s"}}, EXIT_FAILURE)


def _control_scope(args, cfg):
    """The scoped control exceptions of the policy and the device they are bound to; refuses a missing or different device and a resumed session."""
    cx = list(getattr(args, "control_exceptions", None) or [])
    serial_ = args.serial or cfg.get("device_serial")
    if cx:
        if getattr(args, "resume_from", None):
            raise CliError("policy_invalid", "control_actions are not applied to a resumed session: start a new session", EXIT_USAGE)
        if not serial_ or any(x["serial"] != serial_ for x in cx):
            raise CliError("policy_invalid", f"control_actions are bound to the device {cx[0]['serial']!r}: pass that --serial (or ME_DEVICE_SERIAL); selected: {serial_!r}", EXIT_USAGE)
    return cx, serial_


def _auth_scope(args, cfg):
    """The scoped account policy and the device it is bound to; refuses a missing or different device and a resumed session."""
    af = list(getattr(args, "auth_flow", None) or [])
    serial_ = args.serial or cfg.get("device_serial")
    if af:
        if getattr(args, "resume_from", None):
            raise CliError("policy_invalid", "auth_flow is not applied to a resumed session: start a new session", EXIT_USAGE)
        if not serial_ or any(x["serial"] != serial_ for x in af):
            raise CliError("policy_invalid", f"auth_flow is bound to the device {af[0]['serial']!r}: pass that --serial (or ME_DEVICE_SERIAL); selected: {serial_!r}", EXIT_USAGE)
    return af


def _agent_serve(args):
    """The session service process (started by `agent start`; not meant to be run by hand). Holds the run, the device lock, the engine session and the memory
    while the agent decides; contains no exploration logic."""
    import me_runner, me_agent
    from me_engine import EngineError
    from me_run import RunDir
    from me_capture import Recorder
    ipol, dx, info, allow, idle_s = _agent_policy(args)
    cfg = load_cfg(args, require_remote=args.engine != "simulated")
    cx, serial_ = _control_scope(args, cfg)
    af = _auth_scope(args, cfg)
    lease = _lease_for(args) if args.engine != "simulated" else None
    scope = (me_runner.RunScope(host=cfg["ssh_alias"], run_id=args.run_id) if lease is None else scope_for(cfg, lease, args.run_id)) if args.engine != "simulated" else None
    run = RunDir(cfg["runs_dir"], args.run_id)
    os.makedirs(run.p("agent"), exist_ok=True)
    run.update_manifest(mode="agent_led", engine=args.engine, authorized=bool(args.authorized), target={"package": args.package, "activity": args.activity}, config=cfg.redacted(),
                        device=None, counts={}, state_model={"state": "me.state/2", "capture": "me.capture/1", "transition": "me.transition/1", "fingerprint": "me.fp/3",
                                                             "agent_memory": "me.agent-memory/1"},
                        agent={"idle_minutes": None if idle_s is None else idle_s / 60.0, "allow_text_only": bool(args.allow_text_only), "allow_engines": allow,
                               "policy": info, "input_policy": ipol.public() if ipol else None, "resume_from": args.resume_from,
                               "note": "every action in this run was requested by the agent; the service chooses nothing (see agent/requests.jsonl and agent/device-calls.jsonl)"})
    state = {"session": None}
    status, code, exit_code = "failed", None, EXIT_FAILURE

    def prev_handlers_install():
        h = {}
        def on_signal(signum, frame):
            raise me_runner.Cancelled(f"signal {signum}")
        for sg in (signal.SIGINT, signal.SIGTERM):
            h[sg] = signal.signal(sg, on_signal)
        return h
    handlers = prev_handlers_install() if scope is None else {}

    def run_service(engine, factory):
        name = args.engine
        session = me_agent.AgentSession(engine, run, args.package, lambda eng: Recorder(run, eng, args.package, "simulated" if name == "simulated" else "device"),
                                        activity=args.activity, deny_pattern=args.deny_pattern, input_policy=ipol, dialog_exceptions=dx, settle_s=args.settle_seconds,
                                        allow_text_only=args.allow_text_only, allow_engines=allow, engine_name=name, engine_factory=factory, scope=scope, idle_s=idle_s,
                                        log=log, policy_info=info, resume_from=args.resume_from, control_exceptions=cx, device_serial=serial_, auth_flow=af, snapshot_fn=state.get("snapshot_fn"))
        state["session"] = session
        first = session.start()
        sock_path = os.path.join(me_agent.socket_dir(), f"{args.run_id}.sock")
        srv = me_agent.make_server(sock_path)
        desc = {"socket": sock_path, "pid": os.getpid(), "run_id": args.run_id, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engine": name}
        run.write_json("agent/session.json", desc)
        run.write_json("agent/ready.json", {**desc, "version": first["version"]})
        ptr = os.path.join(cfg["runs_dir"], "agent-current.json")
        with open(ptr, "w") as fh:
            json.dump({"run_dir": run.path, "socket": sock_path}, fh)
        log(f"agent session {args.run_id} ready on {sock_path}")
        try:
            me_agent.serve_forever(session, srv)
        finally:
            srv.close()
            with contextlib.suppress(OSError):
                os.unlink(sock_path)
            with contextlib.suppress(OSError, ValueError, KeyError):
                if json.load(open(ptr))["run_dir"] == run.path:
                    os.unlink(ptr)
        return session

    import contextlib
    try:
        if args.engine == "simulated":
            from me_sim import GraphSimEngine
            def sim_factory(name):
                e = GraphSimEngine(args.scenario); return e
            engine = GraphSimEngine(args.scenario)
            engine.open(args.package, args.activity or ".Home")
            session = run_service(engine, sim_factory)
        else:
            serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]
            with scope.session(serial, args.engine):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                log(f"device {serial} locked; metadata {scope.device.get('props')}")
                def _snap(label, series, _serial=serial):
                    import me_storage, me_lifecycle as L
                    ops = L.Ops(scope, _serial, args.package, cfg["sdk_root"], cfg.get("java_home"), run_id=args.run_id, locked=False)      # read-only steps only: the session keeps the lock
                    ops.sink = run
                    return me_storage.op_snapshot(ops, {"label": label, "series": series, "pre": ops.state()})
                state["snapshot_fn"] = _snap
                activity = _activity_for(scope, cfg, serial, args)
                run.update_manifest(target={"package": args.package, "activity": activity})
                args.activity = activity
                after = _netcap_after_engine(args)
                cap = None if after else _netcap_begin(args, cfg, scope, run, serial)
                engine = make_engine(scope, serial, cfg, args.engine)
                try:
                    engine.open(args.package, activity)
                    if after:
                        cap = _netcap_begin(args, cfg, scope, run, serial)
                    session = run_service(engine, lambda name: make_engine(scope, serial, cfg, name))
                finally:
                    try:
                        state["session"] and state["session"].engine._e.close()
                    except Exception:
                        pass
                    _netcap_end(cap, run)
                    _collect_device_logs(scope, serial, run, args.package)
        fin = session.finalize()
        reason = fin["termination"]["reason"]
        exit_code, status = {"agent_stop": (EXIT_OK, "completed"), "interrupted": (EXIT_INTERRUPTED, "interrupted")}.get(reason, (EXIT_PARTIAL, "partial"))
        code = reason
    except me_runner.Cancelled:
        sess = state["session"]
        if sess is not None:
            sess.finalize("interrupted", "signal")
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
        run.add_error("interrupted", "interrupted by signal")
    except me_runner.DeviceBusy as e:
        exit_code, status, code = EXIT_BUSY, "failed", "device_busy"; run.add_error("device_busy", e)
        run.write_json("agent/failed.json", {"code": "device_busy", "message": str(e)[:300]})
    except (me_runner.StaleOwnerAmbiguous, me_runner.StaleCleanupFailed) as e:
        exit_code, status, code = EXIT_BUSY, "failed", "stale_owner_ambiguous"; run.add_error("stale_owner_ambiguous", e)
        run.write_json("agent/failed.json", {"code": "stale_owner_ambiguous", "message": str(e)[:300]})
    except CliError as e:
        exit_code, status, code = e.exit_code, "failed", e.code; run.add_error(e.code, e)
        run.write_json("agent/failed.json", {"code": e.code, "message": str(e)[:300], "problems": e.problems})
    except EngineError as e:
        sess = state["session"]
        if sess is not None:
            sess.finalize("engine_failure", str(e)[:200])
        exit_code, status, code = EXIT_FAILURE, "failed", "engine_failure"; run.add_error("engine_failure", e)
        if sess is None:
            run.write_json("agent/failed.json", {"code": "engine_failure", "message": str(e)[:300]})
    except me_runner.RunnerError as e:
        exit_code, status, code = EXIT_UNAVAILABLE, "failed", "runner_error"; run.add_error("runner_error", e)
        run.write_json("agent/failed.json", {"code": "runner_error", "message": str(e)[:300]})
    except Exception as e:                                           # never leave a session without its final evidence
        import traceback
        sess = state["session"]
        if sess is not None:
            sess.finalize("internal_error", f"{type(e).__name__}: {e}"[:200])
        exit_code, status, code = EXIT_FAILURE, "failed", "internal_error"; run.add_error("internal_error", f"{type(e).__name__}: {e}")
        run.write_json("agent/failed.json", {"code": "internal_error", "message": f"{type(e).__name__}: {e}"[:300], "trace": traceback.format_exc()[-1500:]})
    finally:
        for sg, h in handlers.items():
            signal.signal(sg, h)
        if scope is not None:
            for ev in scope.events:
                run.append_jsonl("logs/events.jsonl", ev)
            if scope.stale_cleanup:
                run.write_json("logs/stale-cleanup.json", scope.stale_cleanup)
        sess = state["session"]
        counts = {}
        if sess is not None:
            with contextlib.suppress(Exception):
                counts = sess.m.summary()
        run.finish(status, code, counts=counts)
        _seal_run(run)
    return exit_code


# ---- manual-interaction capture (observation only) ---------------------------------------------------------------------------
def _manual_pointer(cfg):
    return os.path.join(cfg["runs_dir"], "manual-capture-current.json")


def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def _manual_capture(args):
    """`network capture start|status|stop`: the managed capture for a session in which a PERSON operates the app. A detached service holds the run, the leased device lock and the capture manager; it has no UI
    engine and never sends input, chooses an action, retries or replays anything. `serve` is the service itself (started by `start`; not meant to be run by hand)."""
    cc = args.capture_command
    if cc == "serve":
        return _manual_serve(args)
    if cc == "start":
        return _manual_start(args)
    return _manual_status_stop(args, cc)


def _manual_start(args):
    import me_runner, me_agent, subprocess
    import me_netcap as NC
    if not args.policy or not args.package:
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["capture start needs --policy and --package"])
    if not PACKAGE_RE.match(args.package):
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--package: not a valid Android package name"])
    try:
        pol = NC.load_policy(args.policy)
    except NC.CaptureError as e:
        raise CliError(e.code, str(e), EXIT_USAGE)
    if pol["mode"] != "proxy":
        raise CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["manual capture needs a policy with mode proxy"])
    cfg = load_cfg(args, require_remote=True)
    ptr = _manual_pointer(cfg)
    if os.path.isfile(ptr):
        try:
            cur = json.load(open(ptr))
            if _pid_alive(cur.get("pid")):
                raise CliError("capture_running", f"a manual capture is already running (run {cur.get('run_id')}); stop it first: network capture stop", EXIT_BUSY)
        except (OSError, ValueError):
            pass
    run_id = me_runner.new_run_id()
    run_dir = os.path.join(cfg["runs_dir"], run_id)
    argv = [sys.executable, "-B", os.path.abspath(__file__), "--runs-dir", cfg["runs_dir"]]
    if getattr(args, "config", None):
        argv += ["--config", args.config]
    argv += ["network", "capture", "serve", "--run-id", run_id, "--package", args.package, "--policy", os.path.abspath(args.policy), "--max-minutes", str(args.max_minutes)]
    if args.serial:
        argv += ["--serial", args.serial]
    logp = os.path.join(me_agent.socket_dir(), f"{run_id}.manual.start.log")
    with open(logp, "w") as lf:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=lf, stderr=lf, start_new_session=True)
    ready, failed = os.path.join(run_dir, "manual", "ready.json"), os.path.join(run_dir, "manual", "failed.json")
    t0 = time.time()
    while time.time() - t0 < 300:
        if os.path.isfile(ready):
            r = json.load(open(ready))
            return emit({"ok": True, "command": "network capture start", "run_id": run_id, "run_dir": run_dir, "service_pid": proc.pid, **{k: r[k] for k in r if k not in ("run_id", "pid")},
                         "next": "operate the application; then `network capture stop --run <run_dir>`"}, EXIT_OK)
        if os.path.isfile(failed):
            return emit({"ok": False, "command": "network capture start", "error": json.load(open(failed))}, EXIT_FAILURE)
        if proc.poll() is not None:
            return emit({"ok": False, "command": "network capture start", "error": {"code": "service_exited", "message": open(logp).read()[-600:]}}, EXIT_FAILURE)
        time.sleep(0.5)
    return emit({"ok": False, "command": "network capture start", "error": {"code": "start_timeout", "message": "the capture service did not become ready in 300 s"}}, EXIT_FAILURE)


def _manual_run_dir(args, cfg):
    if args.run:
        return os.path.abspath(args.run)
    ptr = _manual_pointer(cfg)
    if not os.path.isfile(ptr):
        raise CliError("usage_error", "no manual capture is current: pass --run RUN_DIR", EXIT_USAGE)
    return json.load(open(ptr))["run_dir"]


def _manual_status_stop(args, cc):
    cfg = load_cfg(args, require_remote=False)
    run_dir = _manual_run_dir(args, cfg)
    md = os.path.join(run_dir, "manual")
    try:
        ready = json.load(open(os.path.join(md, "ready.json")))
    except (OSError, ValueError):
        raise CliError("usage_error", f"{run_dir} is not a manual capture run (no manual/ready.json)", EXIT_USAGE)
    alive = _pid_alive(ready.get("pid"))
    def rd(name):
        try:
            return json.load(open(os.path.join(md, name)))
        except (OSError, ValueError):
            return None
    if cc == "status":
        return emit({"ok": True, "command": "network capture status", "run_dir": run_dir, "service_alive": alive, "status": rd("status.json"), "final": rd("final.json")}, EXIT_OK)
    if alive:
        with open(os.path.join(md, "stop.request"), "w") as fh:
            fh.write(time.strftime("%Y-%m-%dT%H:%M:%S%z") + "\n")
        t0 = time.time()
        while time.time() - t0 < args.wait and _pid_alive(ready.get("pid")):
            time.sleep(1)
        alive = _pid_alive(ready.get("pid"))
    fin = rd("final.json")
    if alive:
        return emit({"ok": False, "command": "network capture stop", "run_dir": run_dir, "error": {"code": "stop_pending", "message": f"stop was requested; the service is still ending the capture after {args.wait:.0f} s. It was not killed: run `network capture status` again."}}, EXIT_FAILURE)
    return emit({"ok": True, "command": "network capture stop", "run_dir": run_dir, "service_alive": False, "final": fin}, EXIT_OK if fin else EXIT_PARTIAL)


def _manual_status_doc(cap, args, started, deadline, serial):
    flows, conns = list(getattr(cap, "flows", [])), list(getattr(cap, "conns", []))
    st = dict(getattr(cap, "state", {}) or {})
    return {"updated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "elapsed_s": round(time.time() - started), "max_minutes": args.max_minutes, "deadline_in_s": round(deadline - time.time()),
            "serial": serial, "package": args.package, "active_mode": st.get("active_mode"), "https_mode": st.get("https_mode"), "degraded": st.get("degraded"), "passive_fallback": st.get("passive_fallback"),
            "proxy_flows": len(flows), "responses_completed": sum(1 for f in flows if f.get("response")), "decrypted_https": sum(1 for f in flows if f.get("decryption") == "decrypted"),
            "plain_http": sum(1 for f in flows if f.get("decryption") == "plain_http"), "tls_failures": sum(1 for c in conns if c.get("event") == "tls_failed_client"),
            "connections_seen": sum(1 for c in conns if c.get("event") == "server_connected"), "stop_requested": os.path.isfile(os.path.join(args.run_dir_, "manual", "stop.request"))}


def _protect_device_logs(alias, run_dir, protected_dir, run_id, pids):
    """Manual capture: the device log of an app that logs payloads can hold credentials, tokens and personal data. The raw files go to the protected store on the execution host (owner-only, checksum verified after
    the upload); only then is the copy in the run folder replaced by its shareable form (the message of the target's own lines withheld, other lines token-redacted). Without a protected directory the raw
    log is not kept at all. -> a record of what was done."""
    import me_redact, subprocess, hashlib, shlex
    rec = {"files": [], "app_pids": sorted({int(x) for x in pids})}
    for name in ("device-logcat.txt", "device-crash.txt"):
        path = os.path.join(run_dir, "logs", name)
        if not os.path.isfile(path):
            continue
        raw = open(path, "rb").read()
        item = {"file": name, "raw_bytes": len(raw), "raw_sha256": hashlib.sha256(raw).hexdigest()}
        if protected_dir:
            d = f"{protected_dir.rstrip('/')}/{run_id}/device-logs"
            cmd = f"umask 077 && mkdir -p {shlex.quote(d)} && chmod 700 {shlex.quote(d)} && cat > {shlex.quote(d + '/' + name)} && chmod 600 {shlex.quote(d + '/' + name)} && sha256sum {shlex.quote(d + '/' + name)}"
            r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", alias, cmd], input=raw, capture_output=True, timeout=120)
            ok = r.returncode == 0 and r.stdout.decode().split()[:1] == [item["raw_sha256"]]
            item.update(protected_copy=(d + "/" + name) if ok else None, protected_copy_verified=ok)
            if not ok:
                item["error"] = "upload not verified: the raw file was left in the run folder and must be treated as sensitive"
                rec["files"].append(item)
                continue
        else:
            item.update(protected_copy=None, note="no protected directory: the raw log is not kept")
        text, withheld = me_redact.redact_device_log(raw.decode("utf-8", "replace"), pids)
        head = "# SHAREABLE FORM: the message of every line written by the target app's own processes is withheld; the original is in protected evidence on the execution host.\n"
        open(path, "wb").write((head + text).encode("utf-8", "replace"))
        item["messages_withheld"] = withheld
        rec["files"].append(item)
    return rec


def _manual_serve(args):
    import me_runner, contextlib
    from me_run import RunDir
    cfg = load_cfg(args, require_remote=True)
    args.network_policy = args.policy
    lease = _lease_for(args)
    scope = scope_for(cfg, lease, args.run_id)
    run = RunDir(cfg["runs_dir"], args.run_id)
    args.run_dir_ = run.path
    md = run.p("manual")
    os.makedirs(md, exist_ok=True)
    run.update_manifest(mode="manual_capture", engine=None, authorized=True, target={"package": args.package, "activity": None}, config=cfg.redacted(), device=None, counts={},
                        manual={"max_minutes": args.max_minutes, "note": "observation only: a person operated the application; this run contains no UI actions, no inputs, no retries and no replays"})
    status, code, exit_code, reason, cap, serial = "failed", None, EXIT_FAILURE, "starting", None, None
    started = time.time()
    deadline = started + args.max_minutes * 60
    try:
        serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]
        with scope.session(serial, "manual_capture"):
            run.write_json("device/device.json", scope.device)
            run.update_manifest(device=scope.device)
            log(f"device {serial} locked; metadata {scope.device.get('props')}")
            r = remote(scope, f"{cfg['sdk_root']}/platform-tools/adb -s {serial} shell pm list packages {args.package} </dev/null", 30)
            if f"package:{args.package}" not in r["stdout"].split():
                raise CliError("package_not_installed", f"{args.package} is not installed on {serial}", EXIT_USAGE)
            try:
                cap = _netcap_begin(args, cfg, scope, run, serial)
                if cap is None:
                    raise CliError("usage_error", "the policy mode is off: nothing to capture", EXIT_USAGE)
                snap = cap.snapshot()
                desc = {"pid": os.getpid(), "run_id": args.run_id, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "serial": serial, "package": args.package, "max_minutes": args.max_minutes,
                        "active_mode": snap.get("active_mode"), "https_mode": snap.get("https_mode"), "degraded": snap.get("degraded"), "setup_required": [n["id"] for n in snap.get("setup_required", [])],
                        "device_to_proxy": snap.get("device_to_proxy"), "route": snap.get("route"), "proxy_apply": snap.get("proxy_apply"), "protected_dir": ((cap.pol.get("full_capture") or {}).get("dir"))}
                run.write_json("manual/ready.json", desc)
                with open(_manual_pointer(cfg), "w") as fh:
                    json.dump({"run_dir": run.path, "pid": os.getpid(), "run_id": args.run_id}, fh)
                log(f"manual capture {args.run_id} ready (stop: network capture stop --run {run.path})")
                while True:
                    with contextlib.suppress(Exception):
                        run.write_json("manual/status.json", _manual_status_doc(cap, args, started, deadline, serial))
                    if os.path.isfile(os.path.join(md, "stop.request")):
                        reason = "stop_requested"
                        break
                    if time.time() > deadline:
                        reason = "max_duration_reached"
                        break
                    time.sleep(2)
            finally:
                _netcap_end(cap, run)
                _collect_device_logs(scope, serial, run, args.package)
                with contextlib.suppress(Exception):                       # never let log protection hide the capture result; a failure is recorded in the run log
                    import me_netcap as _NC
                    pol_ = _NC.load_policy(args.policy)
                    pids_ = set()
                    with contextlib.suppress(Exception):
                        pids_ |= {int(x) for x in (json.load(open(run.p("network", "network.json"))).get("observation") or {}).get("app_pids", [])}
                    with contextlib.suppress(Exception):
                        pids_ |= {int(x) for x in re.findall(r"process ids \[([0-9, ]+)\]", open(run.p("logs", "device-logcat.txt"), errors="replace").readline())[0].split(",") if x.strip()}
                    prot = _protect_device_logs(cfg["ssh_alias"], run.path, ((pol_.get("full_capture") or {}).get("dir") if (pol_.get("full_capture") or {}).get("enabled") else None), args.run_id, pids_)
                    run.write_json("manual/device-logs-protection.json", prot)
        status, exit_code = ("completed", EXIT_OK) if reason == "stop_requested" else ("partial", EXIT_PARTIAL)
        code = reason
    except me_runner.Cancelled:
        status, exit_code, code, reason = "interrupted", EXIT_INTERRUPTED, "interrupted", "interrupted"
        run.add_error("interrupted", "interrupted by signal (the capture was ended cleanly)")
    except me_runner.DeviceBusy as e:
        status, exit_code, code, reason = "failed", EXIT_BUSY, "device_busy", "device_busy"; run.add_error("device_busy", e)
        run.write_json("manual/failed.json", {"code": "device_busy", "message": str(e)[:300]})
    except CliError as e:
        status, exit_code, code, reason = "failed", e.exit_code, e.code, e.code; run.add_error(e.code, e)
        run.write_json("manual/failed.json", {"code": e.code, "message": str(e)[:300], "problems": e.problems})
    except (me_runner.StaleOwnerAmbiguous, me_runner.StaleCleanupFailed) as e:
        status, exit_code, code, reason = "failed", EXIT_BUSY, "stale_owner_ambiguous", "stale_owner_ambiguous"; run.add_error("stale_owner_ambiguous", e)
        run.write_json("manual/failed.json", {"code": "stale_owner_ambiguous", "message": str(e)[:300]})
    except me_runner.RunnerError as e:
        status, exit_code, code, reason = "failed", EXIT_UNAVAILABLE, "runner_error", "runner_error"; run.add_error("runner_error", e)
        run.write_json("manual/failed.json", {"code": "runner_error", "message": str(e)[:300]})
    except Exception as e:                                             # never leave a capture without its final evidence
        import traceback
        status, exit_code, code, reason = "failed", EXIT_FAILURE, "internal_error", "internal_error"; run.add_error("internal_error", f"{type(e).__name__}: {e}")
        run.write_json("manual/failed.json", {"code": "internal_error", "message": f"{type(e).__name__}: {e}"[:300], "trace": traceback.format_exc()[-1500:]})
    finally:
        if scope is not None:
            for ev in scope.events:
                run.append_jsonl("logs/events.jsonl", ev)
            if scope.stale_cleanup:
                run.write_json("logs/stale-cleanup.json", scope.stale_cleanup)
        net = {}
        with contextlib.suppress(Exception):
            net = json.load(open(run.p("network", "capture-summary.json")))
        run.write_json("manual/final.json", {"run_id": args.run_id, "ended": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "status": status, "reason": reason, "duration_s": round(time.time() - started),
                                             "counts": net.get("counts"), "proxy_restore": net.get("proxy_restore"), "route_restore": net.get("route_restore"), "full_capture": net.get("full_capture"),
                                             "evidence": {"run_dir": run.path, "network": run.p("network")}})
        run.finish(status, code, counts={})
        _seal_run(run)                                                  # the seal covers final.json
        with contextlib.suppress(OSError, ValueError, KeyError):
            ptr = _manual_pointer(cfg)
            if json.load(open(ptr))["run_id"] == args.run_id:
                os.unlink(ptr)
    return exit_code



def build_parser():
    ap = argparse.ArgumentParser(prog="me.py", description="Mobile Explorer")
    ap.add_argument("--config", help="JSON configuration file (or ME_CONFIG_FILE)")
    ap.add_argument("--runs-dir", help="run output root (or ME_RUNS_DIR); must be outside the skill directory")
    sub = ap.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor"); d.add_argument("--skip-remote", action="store_true", help="only validate configuration and local tools")
    sub.add_parser("devices")
    s = sub.add_parser("select"); s.add_argument("--serial")
    e = sub.add_parser("explore")
    e.add_argument("--engine", choices=("appium", "simulated", "maestro", "mobilemcp"), default="appium", help="UI engine; maestro and mobilemcp use the installed engines through the same exclusive device session")
    e.add_argument("--package", help="the application to explore (required: ME has no default target; only the simulated engine falls back to its own simulated app)")
    e.add_argument("--activity"); e.add_argument("--serial")
    e.add_argument("--authorized", action="store_true", help="confirm the app and these actions are authorized (required for a real device)")
    e.add_argument("--prior-unresolved-decisions", help="JSON list of reviewed_accept decisions ({run_id, key, decision, reviewed_by, reason}) for earlier unresolved actions of this package and device; without one, such actions refuse the session before any device contact")
    e.add_argument("--allow-risky", action="store_true"); e.add_argument("--deny-pattern")
    e.add_argument("--network-policy", help="JSON network capture policy (mode off|passive|proxy, proxy profile, body limits, authorizations): capture is started and stopped with this run; see reference/network.md")
    e.add_argument("--max-depth", type=int, default=None, help="optional operator/test depth cap; unset by default")
    e.add_argument("--max-actions", type=int, default=None, help="optional operator/test action cap; unset by default")
    e.add_argument("--max-states", type=int, default=None, help="optional operator/test state cap; unset by default")
    e.add_argument("--max-seconds", type=float, default=None, help="optional operator/test time cap; unset by default")
    e.add_argument("--settle-seconds", type=float, default=1.0)
    e.add_argument("--strategy", choices=("family", "v1"), default="family", help="family = Phase 4 graph exploration (default); v1 = Phase 1 core")
    e.add_argument("--no-auto-scroll", action="store_true", help="family strategy: do not scroll containers (off-screen controls are then not discovered)")
    e.add_argument("--scroll-stall-k", type=int, default=3, help="family strategy: stop scrolling a container after K effective gestures with no new element (a heuristic, not proof)")
    e.add_argument("--variant-sample", type=int, default=20, help="family strategy: representative content-variant examples kept per screen family")
    e.add_argument("--variant-digest-limit", type=int, default=1000, help="family strategy: exact variant count limit per family (a lower bound beyond it)")
    e.add_argument("--scroll-gesture-limit", type=int, default=None, help="optional operator cap on gestures per container; unset by default")
    e.add_argument("--policy-file", help="target-specific exclusion policy (JSON with deny_pattern); never weakens the default safety policy")
    e.add_argument("--input-policy", help="opt-in text input: JSON allow-list of identified local demonstration fields with synthetic values (see reference/graph-exploration.md); typing is off without it")
    e.add_argument("--max-retries", type=int, default=1, help="family strategy: bounded retries of positioning failures (nothing was sent); a sent action is never repeated")
    e.add_argument("--no-back-actions", action="store_true", help="family strategy: do not offer BACK as a candidate action in each non-root screen")
    e.add_argument("--resume", metavar="RUN_DIR", help="family strategy: continue the pending frontier of an interrupted or failed run (a new run directory is written; the current device/app state is validated first)")
    e.add_argument("--scenario", default="demo", help="simulated engine only")
    e.add_argument("--sim-back-mode", choices=("stack", "ignore", "home"), default="stack", help="simulated engine only (recovery tests)")
    e.add_argument("--sim-open-fails", action="store_true", help="simulated engine only (failure tests)")
    e.add_argument("--sim-tap-delay", type=float, default=0.0, help="simulated engine only (interruption tests)")

    o = sub.add_parser("observe", help="controlled observation steps (capture, scroll, tap, focus, back); not exploration")
    o.add_argument("--engine", choices=("appium", "simulated", "maestro", "mobilemcp"), default="appium", help="UI engine; maestro and mobilemcp use the installed engines through the same exclusive device session")
    o.add_argument("--package", help="the application to observe (required: ME has no default target; only the simulated engine falls back to its own simulated app)"); o.add_argument("--activity"); o.add_argument("--serial")
    o.add_argument("--authorized", action="store_true", help="confirm the app and these steps are authorized (required for a real device)")
    o.add_argument("--step", action="append", metavar="STEP", help="repeatable: capture | scroll-down[:N|:end] | scroll-up[:N] | tap:<label> | focus:<label> | type:<label> | back")
    o.add_argument("--allow-focus", action="store_true", help="allow one focus tap on a text field (nothing is typed)")
    o.add_argument("--input-policy", help="opt-in text input policy (JSON allow-list); enables the type:<label> step for allow-listed synthetic values only")
    o.add_argument("--deny-pattern", help="regex of labels that must never be tapped (added to the default safety policy)")
    o.add_argument("--settle-seconds", type=float, default=1.0)
    o.add_argument("--scenario", default="rich", help="simulated engine only")
    c = sub.add_parser("compare-states", help="read-only: compare recorded states or hierarchy files (no device, no host)")
    c.add_argument("files", nargs="+", help="state/capture JSON records or hierarchy XML files")
    c.add_argument("--package", help="target package (required for bare hierarchy XML files)")

    g = sub.add_parser("compare-graphs", help="read-only: compare the exploration graphs of runs (no device, no host)")
    g.add_argument("runs", nargs="+", help="run directories written by `explore --strategy family`")

    ce = sub.add_parser("compare-engines", help="read-only: compare family runs made with different engines on one target (no device, no host)")
    ce.add_argument("runs", nargs="+", help="run directories written by `explore` (family strategy) with --engine appium|maestro|mobilemcp")

    rp = sub.add_parser("report", help="read-only on the run: rebuild the plain-language report (report.md, reports/report.json) from the evidence into a new --out directory")
    rp.add_argument("--run", required=True, help="the run directory"); rp.add_argument("--out", required=True, help="a new directory outside the run")
    rp.add_argument("--platform", help="attach the package identity of a platform inventory (a `platform` run directory or its device/platform.json)")
    vr = sub.add_parser("verify-run", help="read-only: check every file of a finished run against its integrity.json (accidental modification)")
    vr.add_argument("--run", required=True, help="the run directory")
    co = sub.add_parser("correlate", help="offline: connect a platform inventory (`platform`) to the screens of an exploration run; writes a new --out directory")
    co.add_argument("--platform", required=True, help="the platform run directory or its device/platform.json"); co.add_argument("--run", required=True, help="the exploration run directory")
    co.add_argument("--out", required=True, help="a new directory outside both inputs")

    pd = sub.add_parser("permissions-diff", help="offline: what changed between two permission inventories (`permissions`) of one package")
    pd.add_argument("first", help="a permissions run directory or its device/permissions.json"); pd.add_argument("second")
    pp = sub.add_parser("permission-prompts", help="offline: the permission prompts recorded in an exploration run (trigger, text, options, evidence); never modifies the run")
    pp.add_argument("--run", required=True, help="the exploration run directory"); pp.add_argument("--out", required=True, help="a new directory outside the run")
    pp.add_argument("--inventory", help="optional permissions inventory to check the inferred category against")

    wf = sub.add_parser("workflow", help="offline: record, check, compare, plan and export evidence-backed workflows (login, logout, auth gates, business flows) from finished runs")
    wsub = wf.add_subparsers(dest="workflow_command", required=True)
    w = wsub.add_parser("gates", help="authentication-related screens and gated navigations of a run (inferred from visible text and fields)")
    w.add_argument("--run", required=True); w.add_argument("--out"); w.add_argument("--signals", help="JSON with extra wording per signal (another language or an app's own labels)")
    w = wsub.add_parser("build", help="record a workflow from performed actions of a run; checks the evidence; writes a new directory")
    w.add_argument("--run", required=True); w.add_argument("--name", required=True); w.add_argument("--kind", required=True)
    w.add_argument("--actions", required=True, help="comma separated action ids, in performed order"); w.add_argument("--annotations", help="JSON written by Claude after inspecting the screens"); w.add_argument("--signals", help="JSON with extra wording per signal"); w.add_argument("--out", required=True)
    w = wsub.add_parser("validate", help="structural and consistency check of a workflow record"); w.add_argument("--workflow", required=True)
    w = wsub.add_parser("plan", help="a replay checklist for Claude (controls and expected effects, no values)"); w.add_argument("--workflow", required=True)
    w = wsub.add_parser("compare", help="judge a new run against a recorded workflow (replay verification)")
    w.add_argument("--workflow", required=True); w.add_argument("--run", required=True); w.add_argument("--from-action"); w.add_argument("--out")
    w = wsub.add_parser("export", help="a redacted copy of the evidence a workflow rests on")
    w.add_argument("--workflow", required=True); w.add_argument("--run", required=True); w.add_argument("--out", required=True)
    w.add_argument("--secret-env", help="comma separated environment variable names whose values must be redacted (values are never stored)")

    nw = sub.add_parser("network", help="offline: build, check, summarize and correlate network records (logcat, owner-supplied HAR) with the actions of a run; the device collector is network-watch")
    nsub = nw.add_subparsers(dest="network_command", required=True)
    w = nsub.add_parser("build", help="record network events from existing evidence files; writes a new directory")
    w.add_argument("--package", required=True); w.add_argument("--label", default="network"); w.add_argument("--logcat"); w.add_argument("--har", help="an owner-supplied HAR export (bodies, header values and cookies are dropped)")
    w.add_argument("--year", type=int, help="device year for log lines without an epoch timestamp"); w.add_argument("--clock-offset", type=float, help="device clock minus host clock, seconds (log events need it to be linked to actions)")
    w.add_argument("--clock-uncertainty", type=float); w.add_argument("--secret-env", help="comma separated environment variable names holding known secret values to redact"); w.add_argument("--out", required=True)
    w = nsub.add_parser("setup", help="read-only: capture host tools, proxy CA identity, device CA state, target trust assessment; returns setup_required with choices; writes a setup guide to a new --out directory")
    w.add_argument("--policy", required=True); w.add_argument("--package", required=True); w.add_argument("--serial"); w.add_argument("--out")
    w = nsub.add_parser("ca-system", help="system-CA lifecycle on one explicit device (plan and status are read-only; apply and remove need their own exact tokens); separate from any run")
    w.add_argument("action", choices=("plan", "status", "apply", "remove")); w.add_argument("--policy", required=True); w.add_argument("--package", required=True, help="an app that must see the CA (its namespace is patched if it is running)")
    w.add_argument("--serial"); w.add_argument("--apps", help="more packages, comma separated"); w.add_argument("--authorize")
    w = nsub.add_parser("restore", help="conflict-aware, verified restoration of the device proxy from a recovery journal (only ME's own change)")
    w.add_argument("--journal", required=True); w.add_argument("--serial")
    w = nsub.add_parser("provision", help="the one approved provisioning step: copy the PUBLIC CA certificate to the device's shared storage (needs the exact token; --plan-only shows the plan)")
    w.add_argument("--policy", required=True); w.add_argument("--package", required=True); w.add_argument("--serial"); w.add_argument("--authorize"); w.add_argument("--plan-only", action="store_true")
    w = nsub.add_parser("validate", help="structural, consistency and redaction check of a record"); w.add_argument("--record", required=True); w.add_argument("--secret-env")
    w = nsub.add_parser("summary", help="destinations, source capabilities and limitations of a record"); w.add_argument("--record", required=True)
    w = nsub.add_parser("capture", help="manual-interaction capture: start, status, stop. Observation only: no UI engine, no input, no exploration, no retries; uses the managed capture subsystem and a leased device lock")
    w.add_argument("capture_command", choices=("start", "status", "stop", "serve"))
    w.add_argument("--policy", help="network capture policy (mode proxy)"); w.add_argument("--package", help="the application whose traffic is attributed"); w.add_argument("--serial")
    w.add_argument("--run", help="status and stop: the capture's run directory (default: the current manual capture)"); w.add_argument("--run-id", help="serve only (internal)")
    w.add_argument("--max-minutes", type=float, default=240.0, help="safety limit for the capture's length (default 240); the capture ends cleanly when it is reached")
    w.add_argument("--wait", type=float, default=240.0, help="stop: seconds to wait for the service to finish ending the capture")
    w = nsub.add_parser("export-metadata", help="offline: metadata-only shareable export of a finished capture run (no body text, no header or query values, no raw app log messages); writes a NEW directory, never touches the run or protected evidence")
    w.add_argument("--run", required=True); w.add_argument("--out", required=True); w.add_argument("--protected-location"); w.add_argument("--protected-manifest-sha256")
    w = nsub.add_parser("correlate", help="link events to the actions of a run by timing (inferred), find repeated and background traffic, judge expectations")
    w.add_argument("--record", required=True); w.add_argument("--run", required=True); w.add_argument("--out"); w.add_argument("--lookback", type=float, default=10.0); w.add_argument("--settle", type=float, default=3.0)
    w.add_argument("--device-clock-offset", type=float, help="device clock minus host clock, seconds, when the record has no measured clock"); w.add_argument("--no-capture-clock", action="store_true", help="do not read the run's measured capture-host clock offsets from network/capture-summary.json (they are used by default)"); w.add_argument("--expect", help="JSON list of expectations: action or label_regex, destination_regex, method, status, kind, min_events")

    ag = sub.add_parser("agent", help="agent-led exploration: Claude chooses every action; a local session service validates and performs one action per request")
    asub = ag.add_subparsers(dest="agent_command", required=True)

    def _start_opts(x, serve=False):
        x.add_argument("--engine", choices=AGENT_ENGINES, default="appium")
        x.add_argument("--package", default=None if not serve else "com.sim.app")
        x.add_argument("--activity"); x.add_argument("--serial")
        x.add_argument("--authorized", action="store_true", help="confirm the app and these actions are authorized (required for a real device)")
        x.add_argument("--prior-unresolved-decisions", help="JSON list of reviewed_accept decisions for earlier unresolved actions of this package and device (see explore)")
        x.add_argument("--deny-pattern"); x.add_argument("--policy-file"); x.add_argument("--input-policy")
        x.add_argument("--network-policy", help="JSON network capture policy: capture is started and stopped with this session (it never chooses an action); see reference/network.md")
        x.add_argument("--settle-seconds", type=float, default=1.0)
        x.add_argument("--idle-minutes", default="20", help="session cleanup: save memory and release the device after this many idle minutes ('off' disables; `agent renew` changes it); never an exploration cap")
        x.add_argument("--allow-engines", default="", help="comma separated engines this session may switch to (one at a time); default none")
        x.add_argument("--allow-text-only", action="store_true", help="accept decisions made without viewing the image, recorded as an explicit limitation (default: image inspection required)")
        x.add_argument("--scenario", default="g-basic", help="simulated engine only")
    st = asub.add_parser("start", help="start a session service, take the device lock, capture the first screen"); _start_opts(st)
    sv = asub.add_parser("serve", help=argparse.SUPPRESS); _start_opts(sv, True)
    sv.add_argument("--run-id", required=True); sv.add_argument("--resume-from")
    rs = asub.add_parser("resume", help="start a new session from the memory of a previous agent run (the device is observed, nothing is replayed)")
    _start_opts(rs); rs.add_argument("--run", required=True, help="the previous run directory")
    for nm, hp in (("look", "capture now and return the digest and viewing image"), ("capabilities", "actions, parameters, authorization and unsupported items of the engine"),
                   ("status", "service status"), ("memory", "reload exploration memory"), ("end", "end the session, write final evidence, release the device"),
                   ("renew", "renew or disable the idle timeout"), ("audit", "read-only: check the request and device-call traces of a session")):
        px = asub.add_parser(nm, help=hp); px.add_argument("--run", help="run directory of the session (default: the most recent session)")
        if nm == "memory":
            px.add_argument("--brief", action="store_true")
        if nm == "end":
            px.add_argument("--reason", default="ended by the client")
        if nm == "renew":
            px.add_argument("--idle-minutes", required=True, help="minutes from now, or 'off'")
    sn = asub.add_parser("snapshot", help="read-only storage snapshot taken by the owning session between actions (same collector as storage-snapshot; not an action)")
    sn.add_argument("--run"); sn.add_argument("--label"); sn.add_argument("--series")
    sw = asub.add_parser("switch-engine", help="switch to another engine named in --allow-engines at start (one at a time)")
    sw.add_argument("--run"); sw.add_argument("--to", required=True); sw.add_argument("--reason", required=True)
    ac = asub.add_parser("act", help="validate and perform exactly one action")
    ac.add_argument("--run"); ac.add_argument("--action", required=True, choices=("tap", "type", "scroll", "back", "activate", "restore", "mark", "stop"))
    ac.add_argument("--element"); ac.add_argument("--container"); ac.add_argument("--direction", choices=("up", "down", "left", "right")); ac.add_argument("--to")
    ac.add_argument("--plan-only", action="store_true"); ac.add_argument("--reason", required=True, help="a concise reason (at most 200 characters); never chain-of-thought")
    ac.add_argument("--version", type=int, help="the digest version being acted on"); ac.add_argument("--seen", help="the code read from the banner of the viewing image")
    ac.add_argument("--text-only-reason", help="only with --allow-text-only at start: why the image could not be inspected")
    ac.add_argument("--kind", help="mark: unsupported_action | out_of_scope | note"); ac.add_argument("--evidence", help="stop: comma separated state ids / capture ids")
    ac.add_argument("--action-name", help="mark unsupported_action: the action that is unsupported")

    st_ = sub.add_parser("storage", help="offline: compare, report and validate storage snapshots (`storage-snapshot` collects them); never touches a device")
    st_.add_argument("storage_command", choices=("diff", "persistence", "report", "validate", "attribute"))
    st_.add_argument("--snapshot", action="append", help="a snapshot JSON (report, validate: one; diff: --before/--after; persistence: repeat in time order)")
    st_.add_argument("--before"); st_.add_argument("--after")
    st_.add_argument("--transition", action="append", help="persistence: what happened between consecutive snapshots: none, force_stop, restart, action[:label], data_clear, reinstall, reboot (one per gap)")
    st_.add_argument("--ref", action="append", metavar="KIND:ID@PATH"); st_.add_argument("--out", help="a NEW directory for the written record")
    st_.add_argument("--policy", help="a generic change-class policy file (background_patterns) used to separate background and telemetry storage from app-state candidates")
    for k_ in ("control-from", "control-to", "action-from", "action-to", "reverse-to"):
        st_.add_argument("--" + k_, help="attribute: snapshot JSON (control window: control-from -> control-to with no action; action window: action-from -> action-to; reverse window: action-to -> reverse-to)")
    qa_ = sub.add_parser("qa", help="offline tool-neutral QA plans over a relationship model (Phase 14): build into a new directory, check, trace to evidence, query; nothing is executed")
    qa_.add_argument("qa_command", choices=("build", "check", "trace", "query", "review", "generate", "spec-check", "case-hash", "amend", "compare", "rederive", "reliability", "recovery-report", "unresolved", "cleanup-plan", "cleanup-run", "fault-signal", "run"))
    qa_.add_argument("--recovery-policy", help="run: an external recovery policy (me.recovery-policy/1: observation retry limits, late-effect window, re-entry limits); default: the built-in values")
    qa_.add_argument("--retrospective", action="store_true", help="recovery-report: analyse EXISTING runs from their recorded results (Phase 16 code did not execute in them); needs --out NEWDIR")
    qa_.add_argument("--fault-authorization", help="run, fault-signal: a me.fault-authorization/1 file (test facility: only for fixture packages the external recovery policy lists; fixture-bound, single activation)")
    qa_.add_argument("--for-package", help="unresolved: only runs of this package"); qa_.add_argument("--for-serial", help="unresolved: only runs on this device")
    qa_.add_argument("--execute", action="store_true", help="cleanup-run: really signal the VERIFIED local resources (without it nothing is signalled)")
    qa_.add_argument("--role", choices=("tunnel", "runner"), help="fault-signal: the recorded local resource"); qa_.add_argument("--signal", choices=("TERM", "STOP", "CONT", "KILL"), help="fault-signal: one signal")
    qa_.add_argument("--include-labels", action="store_true", help="reliability: print control labels instead of hashed tags (labels can be sensitive)")
    qa_.add_argument("--specs", help="spec-check, run: a me.qa-exec-set/1 directory made by `qa generate`")
    qa_.add_argument("--authorization", help="run: a per-run authorization (me.qa-run-authorization/1) bound to the device, package, build, case ids and spec hashes")
    qa_.add_argument("--negative-control", action="append", choices=("wrong_expected_text", "wrong_family", "missing_trigger"), help="generate: also compile deliberately faulty twins of the verdict specs (kept apart in results)")
    qa_.add_argument("--baseline-captures", help="generate: me.qa-baseline-captures/1 mapping case id to the recorded capture the case was derived from (path under --root); text assertions that capture contradicts are removed and named in the spec")
    qa_.add_argument("--amend-case", action="append", help="amend: a case id whose observed-regression text assertions its recorded capture contradicts (repeat); writes a proposed amended plan with new revision hashes, approves nothing")
    qa_.add_argument("--authorization-ledger", help="run (live): an append-only ledger file; the authorization file is consumed once (its sha256 is recorded before any device contact) and must carry owner_instruction")
    qa_.add_argument("--cleanup-records", help="generate: owner-approved cleanup steps for named cases (me.qa-exec-cleanup/1); every step names a recorded action whose file hash and action line are verified")
    qa_.add_argument("--run-dir", action="append", help="compare: a qa run directory (repeat; two or more)")
    qa_.add_argument("--engine", choices=("appium", "simulated"), default="appium", help="run: the engine (simulated: no device, for offline checks)")
    qa_.add_argument("--scenario", default="g-basic", help="run with the simulated engine only")
    qa_.add_argument("--serial", help="run: the device serial (must equal the authorization's)")
    qa_.add_argument("--ack-timeout", type=float, default=300.0, help="run: seconds to wait for a permission-prompt image acknowledgement file (exec/ack-N.json) before giving no answer")
    qa_.add_argument("--select", choices=("suite", "negative-controls", "all"), help="run: which specs to run (default: suite, without the deliberately faulty twins; run those separately, after repositioning the device)")
    qa_.add_argument("--settle-seconds", type=float, default=1.0, help="run: settle time before each observation (default 1.0; not shortened to hide delay)")
    qa_.add_argument("--model", help="build: the Phase 12 model directory; check: optional cross-check")
    qa_.add_argument("--root", help="build, check, trace: the directory the evidence paths are relative to")
    qa_.add_argument("--out", help="build: a NEW output directory"); qa_.add_argument("--label")
    qa_.add_argument("--rules", help="build: external parameters (me.qa-rules/1)")
    qa_.add_argument("--surface", help="build: a Phase 13 surface directory (qualified review input only)")
    qa_.add_argument("--expectations", help="build: owner/specification expectations (me.qa-expectations/1)")
    qa_.add_argument("--approvals", help="build: explicit approval records (me.qa-approvals/1)")
    qa_.add_argument("--control-effects", help="build: a source table of what each control writes (me.qa-control-effects/1); controls that write nothing get 'no cleanup required' with conditions, writers get the exact missing information")
    qa_.add_argument("--spec-only", help="build: authoritative contract rows that no recorded run exercised, to be planned as specification-only PROPOSALS (me.qa-spec-only/1)")
    qa_.add_argument("--links", help="build: explicit setup/cleanup/sibling links of recorded actions to a workflow (me.qa-links/1); a position in a run is never a link")
    qa_.add_argument("--cleanup-note", action="append", help="build: an EXISTING workflow relationship note (me.workflow-relationship-note/1) whose recorded undo sequences may serve as bound, observed cleanup (repeatable; read directly)")
    qa_.add_argument("--review-file", help="review: an agent-authored me.qa-review/1 file written for this plan")
    qa_.add_argument("--qa", help="check, trace, query, review: a QA output directory"); qa_.add_argument("--no-evidence", action="store_true")
    qa_.add_argument("--id"); qa_.add_argument("--rule", choices=("Q1", "Q2", "Q3", "Q4", "Q5"))
    qa_.add_argument("--status", choices=("candidate", "planned", "ready_for_review", "approved")); qa_.add_argument("--expectation", choices=("specification_supplied", "observed", "inferred", "unknown"))
    qa_.add_argument("--tier", choices=("P1", "P2", "P3")); qa_.add_argument("--kind"); qa_.add_argument("--review", choices=("yes", "no"))
    qa_.add_argument("--confidence", choices=("high", "medium", "low", "none")); qa_.add_argument("--risk", choices=("low", "medium", "high")); qa_.add_argument("--package")
    qa_.add_argument("--limit", type=int, default=50)
    su_ = sub.add_parser("surface", help="offline attack-surface layer over a relationship model (Phase 13): build into a new directory, check, trace to evidence, query; read-only; nothing is classified as a vulnerability")
    su_.add_argument("surface_command", choices=("build", "check", "trace", "query"))
    su_.add_argument("--model", help="build: the Phase 12 model directory; check: optional, cross-checks the model references")
    su_.add_argument("--root", help="build, check, trace: the directory the evidence paths are relative to")
    su_.add_argument("--out", help="build: a NEW output directory"); su_.add_argument("--label")
    su_.add_argument("--rules", help="build: a generic external parameter file (me.surface-rules/1): sensitive-name patterns, sensitive permission categories")
    su_.add_argument("--reproduction", help="build: an existing, authorized reproduction record (me.reproduction/1); none is created by this layer")
    su_.add_argument("--permission-event", action="append", help="build: an existing operation.json of permission-set, permission-prompt or permission-prompt-inspect (repeatable); read directly, not linked to the model")
    su_.add_argument("--surface", help="check, trace, query: a surface output directory"); su_.add_argument("--no-evidence", action="store_true")
    su_.add_argument("--id"); su_.add_argument("--rule", choices=("S1", "S2", "S3", "S4", "S5", "S6")); su_.add_argument("--classification", choices=("observed_fact", "inferred_indicator", "concern_hypothesis", "reproduced_behaviour"))
    su_.add_argument("--category"); su_.add_argument("--qualified", choices=("yes", "no")); su_.add_argument("--seal-basis", choices=("sealed_only", "includes_unsealed_or_unverified_seal")); su_.add_argument("--limit", type=int, default=50)
    mo_ = sub.add_parser("model", help="offline relationship model over existing evidence (Phase 12): build into a new directory, check, trace to evidence, query with predefined filters; read-only on every input")
    mo_.add_argument("model_command", choices=("build", "check", "trace", "query"))
    mo_.add_argument("--input", action="append", help="build: KIND=PATH (repeatable); kinds run, platform, static, permissions, lifecycle, storage-snapshot, storage-diff, workflow")
    mo_.add_argument("--root", help="build, check, trace, query: the directory the input paths are relative to (evidence paths are recorded relative to it)")
    mo_.add_argument("--out", help="build: a NEW output directory"); mo_.add_argument("--label")
    mo_.add_argument("--model", help="check, trace, query: a model directory")
    mo_.add_argument("--no-evidence", action="store_true", help="check: skip re-resolving the evidence references")
    mo_.add_argument("--id", help="trace, query: an entity, relationship or observation id")
    mo_.add_argument("--entity-type"); mo_.add_argument("--relationship-type"); mo_.add_argument("--state", choices=("observed", "inferred", "unverified"))
    mo_.add_argument("--evidence-state", choices=("resolved", "unresolved", "no_evidence"), help="query: whether the evidence references still resolve (not whether a claim is true); needs --root")
    mo_.add_argument("--value-state", choices=("present", "absent", "not_observed", "unknown", "unsupported"))
    mo_.add_argument("--qualified", choices=("yes", "no")); mo_.add_argument("--from-id"); mo_.add_argument("--to-id"); mo_.add_argument("--limit", type=int, default=50)
    sa_ = sub.add_parser("static", help="offline static APK analysis: analyze a local APK directory with the installed tools, compare an inventory with runtime evidence, report, validate, check source references; never runs the app")
    sa_.add_argument("static_command", choices=("analyze", "compare", "report", "validate", "refs-check"))
    sa_.add_argument("--apk-dir", help="analyze, refs-check: a local directory holding base.apk (and splits); it is only read")
    sa_.add_argument("--inventory", help="compare, report, validate, refs-check: an inventory.json from `analyze` or `static-analyze`")
    sa_.add_argument("--comparison", help="report, validate: a comparison.json")
    sa_.add_argument("--label"); sa_.add_argument("--signatures", help="an external generic library-signature file"); sa_.add_argument("--no-cross-check", action="store_true", help="skip the independent dexdump check")
    sa_.add_argument("--platform", help="compare: a platform inventory (device/platform.json, me.platform/1)"); sa_.add_argument("--permissions", help="compare: a permission inventory (device/permissions.json)")
    sa_.add_argument("--network", help="compare: a network run directory or network.json"); sa_.add_argument("--storage", help="compare: a storage snapshot JSON")
    sa_.add_argument("--exploration", help="compare: an exploration run directory (observed activities)"); sa_.add_argument("--runtime-package", help="compare: the package name recorded by a runtime record that has no build identity")
    sa_.add_argument("--sample", type=int, default=60, help="refs-check: how many source references to look up again (a spread sample covering every kind)"); sa_.add_argument("--all", action="store_true", help="refs-check: look up EVERY source reference again (no sampling)")
    sa_.add_argument("--background-policy", help="compare: an external generic file of well-known background host patterns (see setup/policies/network-background-hosts.generic.json)"); sa_.add_argument("--out", help="a NEW directory for the written files")
    for name in LIFECYCLE_OPS:
        lp = sub.add_parser(name, help=f"lifecycle: {name} (see reference/lifecycle.md)")
        lp.add_argument("--package", required=True, help="the application this operation applies to")
        lp.add_argument("--serial")
        lp.add_argument("--dry-run", action="store_true", help="run read-only checks and record the planned steps without changing anything")
        if name not in LIFECYCLE_RO:
            lp.add_argument("--authorize-replay", action="append", help="the owner's exception: replay-after-unknown:<operation>:<package>:<earlier run id>. Needed to repeat a mutating step whose earlier delivery is unknown; names one earlier run; never automatic; not needed when the desired state is already observed")
            lp.add_argument("--authorize", help=f"explicit authorization '{name}:<package>' (must match this command and --package exactly; permission-prompt: permission-prompt:<serial>:<package>:<permission>:<choice>)")
        if name == "static-analyze":
            lp.add_argument("--label", help="a short name for this analysis (default: static)")
            lp.add_argument("--signatures", help="an external generic library-signature file (for example setup/policies/static-library-signatures.generic.json)")
            lp.add_argument("--no-cross-check", action="store_true", help="skip the independent dexdump check of the DEX string table")
        if name in ("install", "reinstall", "apk-info", "static-analyze"):
            lp.add_argument("--apk-set", help="run-owned host directory holding base.apk (and splits)")
        if name == "install":
            lp.add_argument("--mode", choices=("replace", "fresh"), help="replace = update in place, data kept; fresh = package must not be installed")
        if name == "reinstall":
            lp.add_argument("--mode", choices=("clean", "replace"), help="clean = uninstall then install (REMOVES app data); replace = in-place update (KEEPS data)")
        if name in ("launch", "restart"):
            lp.add_argument("--activity", help="start this activity (class name or <package>/<class>) instead of the resolved launcher activity; use it when the app has several or no launcher activity")
        if name == "permissions":
            lp.add_argument("--platform", help="a platform run directory (or its device/platform.json): records which permissions the manifest declares")
        if name == "permission-set":
            lp.add_argument("--permission", help="one runtime permission the app requested, for example android.permission.CAMERA")
            lp.add_argument("--action", choices=("grant", "revoke"))
            lp.add_argument("--platform", help="a platform run directory (or its device/platform.json): the permission must be declared by the manifest")
        if name == "permission-matrix":
            lp.add_argument("--permissions", help="comma separated runtime permissions (1 to 8); each is revoked, then granted, then restored to its original state")
            lp.add_argument("--platform", help="a platform run directory (or its device/platform.json): every permission must be declared by the manifest")
        if name == "device-behavior":
            lp.add_argument("--scenario", choices=("background-foreground", "rotation", "network"))
        if name == "permission-prompt":
            lp.add_argument("--permission", help="the runtime permission the prompt asks for, for example android.permission.CAMERA")
            lp.add_argument("--choice", choices=("allow", "allow-while-using", "allow-always", "deny", "deny-dont-ask"), help="the one button to tap")
            lp.add_argument("--seen", help="the code printed in the banner of the image made by permission-prompt-inspect")
            lp.add_argument("--inspection", help="the run directory of the permission-prompt-inspect that produced the image")
        if name == "storage-snapshot":
            lp.add_argument("--label", help="a short name for this snapshot (default: snapshot)")
            lp.add_argument("--series", help="snapshots that will be compared must share a series (same keyed-digest key, kept on the execution host); default: default")
            lp.add_argument("--access", choices=("auto", "run-as", "root"), default="auto", help="how to read the app's private storage: run-as (debuggable app), root (verified su form) or auto (run-as first)")
            lp.add_argument("--ref", action="append", metavar="KIND:ID@PATH", help="link this snapshot to a workflow, state or action (kind: workflow, state, action; PATH: the run directory or workflow record); repeatable")
            lp.add_argument("--no-db-schema", action="store_true", help="skip copying databases for schema inspection (inventory and preference structure only)")
        if name == "network-watch":
            lp.add_argument("--duration", type=int, default=30, help="observation window in seconds (5 to 300); the app is used by Claude through its own authorized session meanwhile")
            lp.add_argument("--interval", type=int, default=2, help="sampling interval in seconds (1 to 30)")
            lp.add_argument("--label", help="a short name for the record")
            lp.add_argument("--year", type=int, help="device year for log lines without an epoch timestamp (normally unnecessary)")
        if name == "apk-info":
            lp.add_argument("--from-installed", action="store_true", help="copy the installed APK(s) to a run-owned host directory and inspect them")
        if name in ("restore", "reset", "reinstall"):
            lp.add_argument("--backup", help="backup.json of a verified backup")
        if name == "status":
            lp.add_argument("--backup", help="read-only: also compare the current data files with this verified backup")
        if name == "reset" or name == "reinstall":
            lp.add_argument("--acknowledge-recovery-limits", metavar="OPERATION:PACKAGE",
                            help="required for reset (reset:<package>) and reinstall --mode clean (reinstall-clean:<package>): acknowledges that a /data/data backup does not preserve "
                                 "Android Keystore keys or all app state")
        if name == "backup":
            lp.add_argument("--verify", metavar="BACKUP_JSON", help="read-only: re-verify an existing backup instead of creating one")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command in ("explore", "observe") and getattr(args, "package", None) is None:        # no default target: a package is always named, except for the simulated engine's own app
        if getattr(args, "engine", None) == "simulated":
            args.package = "com.sim.app"
        else:
            return fail(CliError("usage_error", "invalid arguments", EXIT_USAGE, problems=["--package is required: ME has no default target application"]))
    try:
        handlers = {"doctor": cmd_doctor, "devices": cmd_devices, "select": cmd_select, "explore": cmd_explore,
                    "observe": cmd_observe, "compare-states": cmd_compare, "compare-graphs": cmd_compare_graphs, "compare-engines": cmd_compare_engines, "agent": cmd_agent,
                    "report": cmd_report, "verify-run": cmd_verify_run, "correlate": cmd_correlate,
                    "permissions-diff": cmd_permissions_diff, "permission-prompts": cmd_permission_prompts, "workflow": cmd_workflow, "network": cmd_network, "storage": cmd_storage, "static": cmd_static, "model": cmd_model, "surface": cmd_surface, "qa": cmd_qa}
        handlers.update({op: cmd_lifecycle for op in LIFECYCLE_OPS})
        return handlers[args.command](args)
    except CliError as e:
        return fail(e)


if __name__ == "__main__":
    sys.exit(main())
