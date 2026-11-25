#!/usr/bin/env python3
"""Mobile Explorer command line. One JSON object on stdout, logs on stderr. See reference/interfaces.md for exit codes."""
import sys
sys.dont_write_bytecode = True                                    # never create __pycache__ inside the skill directory
import argparse, json, math, os, re, shutil, signal, time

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


def scope_for(cfg):
    import me_runner
    return me_runner.RunScope(host=cfg["ssh_alias"])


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
            args.policy_loaded = {"file": args.policy_file, "target": pol.get("target"), "deny_pattern": pol.get("deny_pattern")}
        except CliError as e:
            problems.append(str(e))
    if args.engine == "appium" and not args.authorized:
        problems.append("--authorized is required for a real device: confirm the app and these actions are authorized")
    if problems:
        raise CliError("usage_error" if args.engine != "appium" or args.authorized else "authorization_required",
                       "invalid arguments", EXIT_USAGE, problems=problems)


def make_appium_engine(scope, serial, cfg):
    """Build the Appium UI engine with the CONFIGURED ports and daemon lifetime (they were validated but not passed before)."""
    from ui_appium import AppiumUI
    return AppiumUI(scope, serial, remote_port=cfg["appium_remote_port"], local_port=cfg["appium_local_port"],
                    system_port=cfg["appium_system_port"], daemon_max_s=cfg["appium_daemon_max_seconds"])


def make_explorer(args, engine, run, budget, recorder):
    """`family` (Phase 4, default) or `v1` (the Phase 1 core, kept for regression)."""
    from me_explorer import Explorer
    if args.strategy == "v1":
        return Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log, recorder=recorder)
    from me_dfs import GraphExplorer
    ex = GraphExplorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log, recorder=recorder,
                       scroll=not args.no_auto_scroll, scroll_k=args.scroll_stall_k, variant_sample=args.variant_sample,
                       variant_digest_limit=args.variant_digest_limit, gesture_limit=args.scroll_gesture_limit,
                       input_policy=getattr(args, "input_policy_obj", None), max_retries=args.max_retries, back_actions=not args.no_back_actions)
    if getattr(args, "resume", None):
        ex.resume_from(args.resume)
    return ex


def cmd_explore(args):
    import me_runner
    from me_explorer import Explorer
    from me_engine import EngineError
    from me_run import RunDir
    from me_capture import Recorder
    _validate_explore(args)
    cfg = load_cfg(args, require_remote=args.engine == "appium")
    scope = scope_for(cfg) if args.engine == "appium" else None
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
            with scope.session(serial, "appium"):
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
                engine = make_appium_engine(scope, serial, cfg)
                try:
                    engine.open(args.package, activity)
                    explorer = make_explorer(args, engine, run, budget, Recorder(run, engine, args.package, "device"))
                    summary = explorer.explore()
                finally:
                    engine.close()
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
    if args.engine == "appium" and not args.authorized:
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
        raise CliError("usage_error" if args.engine != "appium" or args.authorized else "authorization_required", "invalid arguments", EXIT_USAGE, problems=problems)
    cfg = load_cfg(args, require_remote=args.engine == "appium")
    scope = scope_for(cfg) if args.engine == "appium" else None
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
            with scope.session(serial, "appium"):
                run.write_json("device/device.json", scope.device)
                run.update_manifest(device=scope.device)
                activity = _activity_for(scope, cfg, serial, args)
                engine = make_appium_engine(scope, serial, cfg)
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


LIFECYCLE_OPS = ("apk-info", "status", "install", "launch", "stop", "restart", "backup", "restore", "reset", "reinstall")
LIFECYCLE_RO = ("apk-info", "status")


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
    need = {"install": ("apk_set", "mode"), "reinstall": ("apk_set", "mode"), "restore": ("backup",), "reset": ("backup",)}.get(op, ())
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
            L.check_authorization(op, args.package, args.authorize)
            L.check_package_allowed(args.package)
            ack_op = L.recovery_ack_op(op, getattr(args, "mode", None))
            if ack_op and not args.dry_run:                      # reset / clean reinstall: explicit, bound acknowledgment of the recovery limits
                L.check_recovery_acknowledgment(ack_op, args.package, getattr(args, "acknowledge_recovery_limits", None))
    except L.LifecycleError as e:
        raise CliError(e.code, str(e), e.exit_code, extra=e.extra)           # keep structured detail (for example the exact flag to pass)
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    run_id = scope.run_id
    run = RunDir(cfg["runs_dir"], run_id, subdirs=("device", "lifecycle", "logs", "errors"))
    intended = {"apk_set": getattr(args, "apk_set", None), "mode": getattr(args, "mode", None), "backup": getattr(args, "backup", None) or getattr(args, "verify", None),
                "from_installed": getattr(args, "from_installed", None) or None,
                "acknowledged_recovery_limits": getattr(args, "acknowledge_recovery_limits", None)}
    run.update_manifest(engine="lifecycle", command=op + ("-verify" if verify_only else ""), authorized=args.authorize if not read_only else None,
                        target={"package": args.package}, dry_run=bool(args.dry_run), config=cfg.redacted(), device=None, counts={})
    log(f"run {run_id} -> {run.path} ({op} {args.package})")
    exit_code, status, rec = EXIT_FAILURE, "failed", None
    try:
        serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]

        def go():
            ops = L.Ops(scope, serial, args.package, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, dry_run=bool(args.dry_run), locked=not read_only,
                        acknowledged_recovery_limits=getattr(args, "acknowledge_recovery_limits", None))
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
            run.write_json("lifecycle/operation.json", rec)
        failed = [c for c in (rec or {}).get("checks", []) if not c["ok"]]
        run.finish(status, status, counts={"steps": len((rec or {}).get("steps", [])), "checks": len((rec or {}).get("checks", [])), "checks_failed": len(failed)})
    out = {"ok": exit_code == EXIT_OK, "command": op + ("-verify" if verify_only else ""), "status": status, "run_id": run_id, "run_dir": run.path, "package": args.package,
           "dry_run": bool(args.dry_run), "operation_file": os.path.join(run.path, "lifecycle", "operation.json")}
    if rec:
        out["checks"] = {"total": len(rec.get("checks", [])), "failed": [c["check"] for c in rec.get("checks", []) if not c["ok"]]}
        out["result"] = rec.get("result")
        res = rec.get("result") or {}
        for k in ("file_restoration", "application_state_restoration", "known_exclusions", "irreversible_losses", "guarantee", "irreversible_losses_observed"):
            if k in res:
                out[k] = res[k]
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


def build_parser():
    ap = argparse.ArgumentParser(prog="me.py", description="Mobile Explorer")
    ap.add_argument("--config", help="JSON configuration file (or ME_CONFIG_FILE)")
    ap.add_argument("--runs-dir", help="run output root (or ME_RUNS_DIR); must be outside the skill directory")
    sub = ap.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor"); d.add_argument("--skip-remote", action="store_true", help="only validate configuration and local tools")
    sub.add_parser("devices")
    s = sub.add_parser("select"); s.add_argument("--serial")
    e = sub.add_parser("explore")
    e.add_argument("--engine", choices=("appium", "simulated"), default="appium")
    e.add_argument("--package", default="com.sim.app")
    e.add_argument("--activity"); e.add_argument("--serial")
    e.add_argument("--authorized", action="store_true", help="confirm the app and these actions are authorized (required for a real device)")
    e.add_argument("--allow-risky", action="store_true"); e.add_argument("--deny-pattern")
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
    o.add_argument("--engine", choices=("appium", "simulated"), default="appium")
    o.add_argument("--package", default="com.sim.app"); o.add_argument("--activity"); o.add_argument("--serial")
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

    for name in LIFECYCLE_OPS:
        lp = sub.add_parser(name, help=f"lifecycle: {name} (see reference/lifecycle.md)")
        lp.add_argument("--package", required=True, help="the application this operation applies to")
        lp.add_argument("--serial")
        lp.add_argument("--dry-run", action="store_true", help="run read-only checks and record the planned steps without changing anything")
        if name not in LIFECYCLE_RO:
            lp.add_argument("--authorize", help=f"explicit authorization '{name}:<package>' (must match this command and --package exactly)")
        if name in ("install", "reinstall", "apk-info"):
            lp.add_argument("--apk-set", help="run-owned host directory holding base.apk (and splits)")
        if name == "install":
            lp.add_argument("--mode", choices=("replace", "fresh"), help="replace = update in place, data kept; fresh = package must not be installed")
        if name == "reinstall":
            lp.add_argument("--mode", choices=("clean", "replace"), help="clean = uninstall then install (REMOVES app data); replace = in-place update (KEEPS data)")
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
    try:
        handlers = {"doctor": cmd_doctor, "devices": cmd_devices, "select": cmd_select, "explore": cmd_explore,
                    "observe": cmd_observe, "compare-states": cmd_compare, "compare-graphs": cmd_compare_graphs}
        handlers.update({op: cmd_lifecycle for op in LIFECYCLE_OPS})
        return handlers[args.command](args)
    except CliError as e:
        return fail(e)


if __name__ == "__main__":
    sys.exit(main())
