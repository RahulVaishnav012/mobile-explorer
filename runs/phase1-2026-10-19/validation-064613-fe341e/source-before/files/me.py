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


def cmd_explore(args):
    import me_runner
    from me_explorer import Explorer
    from me_engine import EngineError
    from me_run import RunDir
    _validate_explore(args)
    cfg = load_cfg(args, require_remote=args.engine == "appium")
    scope = scope_for(cfg) if args.engine == "appium" else None
    run_id = scope.run_id if scope else me_runner.new_run_id()
    run = RunDir(cfg["runs_dir"], run_id)
    budget = {"max_depth": args.max_depth, "max_actions": args.max_actions, "max_states": args.max_states, "max_seconds": args.max_seconds}
    policy = {"allow_risky": args.allow_risky, "deny_pattern": args.deny_pattern, "settle_seconds": args.settle_seconds,
              "default_destructive_pattern": "see reference/evidence-and-recovery.md"}
    run.update_manifest(engine=args.engine, authorized=bool(args.authorized), target={"package": args.package, "activity": args.activity},
                        budget=budget, policy=policy, config=cfg.redacted(), device=None, counts={})
    log(f"run {run_id} -> {run.path}")
    summary, status, code, exit_code = None, "failed", None, EXIT_FAILURE
    prev_handlers = {}

    def on_signal(signum, frame):
        raise me_runner.Cancelled(f"signal {signum}")
    if scope is None:                                            # real engines get handlers from RunScope.session()
        for s in (signal.SIGINT, signal.SIGTERM):
            prev_handlers[s] = signal.signal(s, on_signal)
    engine = None
    try:
        if args.engine == "simulated":
            from me_sim import SimulatedEngine
            engine = SimulatedEngine(args.scenario, args.sim_back_mode, open_fails=args.sim_open_fails, tap_delay=args.sim_tap_delay)
            engine.open(args.package, args.activity or ".Home")
            summary = Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log).explore()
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
                    summary = Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log).explore()
                finally:
                    engine.close()
        reason = summary["termination"]["reason"]
        exit_code, status = exit_for_termination(reason)
        code = reason
    except me_runner.Cancelled:
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
        run.add_error("interrupted", "interrupted by signal")
    except KeyboardInterrupt:
        exit_code, status, code = EXIT_INTERRUPTED, "interrupted", "interrupted"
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
    e.add_argument("--scenario", default="demo", help="simulated engine only")
    e.add_argument("--sim-back-mode", choices=("stack", "ignore", "home"), default="stack", help="simulated engine only (recovery tests)")
    e.add_argument("--sim-open-fails", action="store_true", help="simulated engine only (failure tests)")
    e.add_argument("--sim-tap-delay", type=float, default=0.0, help="simulated engine only (interruption tests)")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {"doctor": cmd_doctor, "devices": cmd_devices, "select": cmd_select, "explore": cmd_explore}[args.command](args)
    except CliError as e:
        return fail(e)


if __name__ == "__main__":
    sys.exit(main())
