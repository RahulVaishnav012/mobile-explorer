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
    engine, explorer = None, None
    try:
        if args.engine == "simulated":
            from me_sim import SimulatedEngine
            engine = SimulatedEngine(args.scenario, args.sim_back_mode, open_fails=args.sim_open_fails, tap_delay=args.sim_tap_delay)
            engine.open(args.package, args.activity or ".Home")
            explorer = Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log)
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
                    explorer = Explorer(engine, run, args.package, budget, args.allow_risky, args.deny_pattern, args.settle_seconds, log=log)
                    summary = explorer.explore()
                finally:
                    engine.close()
        reason = summary["termination"]["reason"]
        exit_code, status = exit_for_termination(reason)
        code = reason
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
    except L.LifecycleError as e:
        raise CliError(e.code, str(e), e.exit_code)
    cfg = load_cfg(args)
    scope = scope_for(cfg)
    run_id = scope.run_id
    run = RunDir(cfg["runs_dir"], run_id, subdirs=("device", "lifecycle", "logs", "errors"))
    intended = {"apk_set": getattr(args, "apk_set", None), "mode": getattr(args, "mode", None), "backup": getattr(args, "backup", None) or getattr(args, "verify", None),
                "from_installed": getattr(args, "from_installed", None) or None}
    run.update_manifest(engine="lifecycle", command=op + ("-verify" if verify_only else ""), authorized=args.authorize if not read_only else None,
                        target={"package": args.package}, dry_run=bool(args.dry_run), config=cfg.redacted(), device=None, counts={})
    log(f"run {run_id} -> {run.path} ({op} {args.package})")
    exit_code, status, rec = EXIT_FAILURE, "failed", None
    try:
        serial = choose_device(list_devices(scope, cfg), args.serial or cfg.get("device_serial"))["serial"]

        def go():
            ops = L.Ops(scope, serial, args.package, cfg["sdk_root"], cfg.get("java_home"), run_id=run_id, dry_run=bool(args.dry_run), locked=not read_only)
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
    except me_runner.Cancelled:
        status, exit_code = "interrupted", EXIT_INTERRUPTED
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
    e.add_argument("--scenario", default="demo", help="simulated engine only")
    e.add_argument("--sim-back-mode", choices=("stack", "ignore", "home"), default="stack", help="simulated engine only (recovery tests)")
    e.add_argument("--sim-open-fails", action="store_true", help="simulated engine only (failure tests)")
    e.add_argument("--sim-tap-delay", type=float, default=0.0, help="simulated engine only (interruption tests)")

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
        if name == "backup":
            lp.add_argument("--verify", metavar="BACKUP_JSON", help="read-only: re-verify an existing backup instead of creating one")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        handlers = {"doctor": cmd_doctor, "devices": cmd_devices, "select": cmd_select, "explore": cmd_explore}
        handlers.update({op: cmd_lifecycle for op in LIFECYCLE_OPS})
        return handlers[args.command](args)
    except CliError as e:
        return fail(e)


if __name__ == "__main__":
    sys.exit(main())
