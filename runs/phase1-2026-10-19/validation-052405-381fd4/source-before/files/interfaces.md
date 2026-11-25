# Interfaces

## CLI: `scripts/me.py`
Run as `python3 -B mobile-explorer/scripts/me.py <command> [options]`. One JSON object on stdout; human logs on stderr.

| Command | Purpose | Touches device? |
|---|---|---|
| `doctor [--skip-remote]` | Validate configuration, local tools, runner connectivity, SDK/ADB, engine install (read-only); `--skip-remote` checks only configuration and local tools | read-only |
| `devices` | List devices + runtime metadata | read-only |
| `select [--serial S]` | Resolve the target device (explicit, else the single ready device) | read-only |
| `explore --package PKG --authorized [...]` | DFS exploration with a real engine | taps in the target app only |
| `explore --engine simulated` | Same code on a built-in simulated app | no |

`explore` options: `--engine appium|simulated` (default `appium`), `--serial`, `--activity` (default: resolved read-only on the device), `--max-depth`, `--max-actions`, `--max-states`, `--max-seconds` (all optional operator/test overrides; unset by default, never required for normal exploration), `--settle-seconds` (1.0), `--allow-risky`, `--deny-pattern REGEX` (added to the default destructive pattern), `--scenario NAME` (simulated only: `demo`, `linear`), `--config FILE`, `--runs-dir DIR` (the last two are global options placed before the command). Test-only simulated options: `--sim-back-mode stack|ignore|home`, `--sim-open-fails`, `--sim-tap-delay SECONDS`.

### Result object (stdout)
`{"ok": bool, "command": str, "status": str, "exit_code": int, ...}`. On errors: `{"ok": false, "error": {"code": str, "message": str, "problems": [...]}}`. `explore` adds `run_id`, `run_dir`, `termination_reason`, `counts`, `device`.

### Exit codes
| Code | Meaning |
|---|---|
| 0 | success (`explore`: eligible observed traversal exhausted within any explicitly requested scope) |
| 3 | partial: stopped by a budget or recovery failure; partial results saved |
| 64 | usage/configuration error, or authorization/selection refused (`device_selection_ambiguous`, missing `--authorized`) |
| 69 | runner/host unavailable (SSH unreachable, SDK/ADB missing) |
| 70 | engine or internal failure (partial results saved when a run directory exists) |
| 75 | device busy (another ME session holds the device lock), or `stale_owner_ambiguous` (an expired lock could not be safely taken over) |
| 130 | interrupted (SIGINT/SIGTERM); partial results saved |

### Error codes (`error.code`)
`configuration_error`, `authorization_required`, `usage_error`, `package_not_installed`, `activity_unresolved`, `device_selection_ambiguous`, `invalid_serial` (exit 64); `runner_unavailable`, `runner_error`, `adb_unavailable`, `device_not_found`, `device_not_ready`, `no_device` (69); `engine_failure` (70); `device_busy`, `stale_owner_ambiguous` (75). A refused request (64) before any run starts creates no run directory; every later failure leaves a run directory whose `manifest.json` has `status: failed` and the error.

### Invocation and activation
The skill lives at `mobile-explorer/` in the project root (ADR-ME-007) and is invoked by path with `python3 -B mobile-explorer/scripts/me.py`. It is not copied into `.claude/skills/` or `~/.claude/skills/`; automatic discovery by Claude Code needs that to be done on the owner's decision.

## Runner (`scripts/me_runner.py`, promoted unchanged from Phase 0)
`RunScope(host, run_id, lease_s=30, heartbeat_s=5)`:
- `session(serial, engine)` — context manager: exclusive device lock + heartbeat; always cleans up (tunnels, run-owned processes, hooks, forwards, lock).
- `exec(command, timeout_s)` — bounded remote command: `status` in `ok | nonzero_exit | timeout | remote_timeout_ambiguous | ssh_disconnect | cancelled | spawn_error`; `exit_code`, `stdout`, `stderr`, `elapsed_s`. A runner timeout kills the remote process tree; a dead runner is bounded by remote limit = timeout + 5 s; daemons are lease-bound and reaped by the next run.
- `discover_serial(explicit)`, `device_shell(serial, cmd)` (locked serial only), `start_daemon`, `adb_forward`, `own_forward`, `local_tunnel`, `add_cleanup`.
- Errors: `RunnerError`, `DeviceBusy`, `DeviceMismatch`, `StaleOwnerAmbiguous`, `StaleCleanupFailed`; `Cancelled` (BaseException) on SIGINT/SIGTERM.
- Rules: only validated tokens reach remote shells; ownership is by `ME_RUN_ID`, never by process name; a lock held by someone else is never taken unless it is demonstrably stale.

## Engine adapter (`scripts/me_engine.py`)
The explorer imports only this interface (never an engine module):
- `open(package, activity)` — start the engine session on the locked device.
- `observe() -> Observation` — `package`, `activity` (or `null`), `elements` (interactive elements of the target package), `hierarchy_xml`.
- `tap(element)` — tap an element (center of its bounds).
- `back()` — press BACK. `activate(package)` — bring the target app to the foreground (no restart/clear).
- `screenshot() -> bytes` (PNG). `close()`.
- Errors: `EngineError` (session or command failed). Implementations: `ui_appium.AppiumUI` (device), `me_sim.SimulatedEngine` (no device). Maestro and Mobile MCP adapters are later work (ADR-ME-015); they must implement the same interface and use the same device lock.

## Device identity
An adapter is bound to the serial protected by the lock (`scope.lock`); any other target is rejected before a command runs (`DeviceMismatch`). The selected device and its discovered metadata are recorded in `manifest.json` and `device/device.json`.

## Skill and runtime ownership (owner update, 2026-10-19)
Claude Code/Codex reads SKILL.md, handles scope/preflight, invokes the existing runtime, monitors it, reads evidence and reports results. Like the inspected Site Explorer reference, the skill delegates deterministic operations to its runtime. It does not create a new explorer script for each target. The current DFS chooses taps; a per-action agent interface is not implemented. Skill discovery/installation is unchanged; loading instructions and installing a slash command are separate actions.

Unset exploration cap values are JSON `null` in manifests/traversal; null means no limit, not zero. Explicit positive finite caps remain for operator-requested scope and bounded tests. Individual command timeouts, recovery bounds, the device lease and daemon safeguards are independent of exploration budgets. The inherited Appium daemon lifetime is 1800 seconds; long-session operation beyond it is not claimed.
