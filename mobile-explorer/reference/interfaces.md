# Interfaces

## CLI: `scripts/me.py`
Run as `python3 -B mobile-explorer/scripts/me.py <command> [options]`. One JSON object on stdout; human logs on stderr.

| Command | Purpose | Touches device? |
|---|---|---|
| `doctor [--skip-remote]` | Validate configuration, local tools, runner connectivity, SDK/ADB, engine install (read-only); `--skip-remote` checks only configuration and local tools | read-only |
| `devices` | List devices + runtime metadata | read-only |
| `select [--serial S]` | Resolve the target device (explicit, else the single ready device) | read-only |
| `explore --package PKG --authorized [...]` | DFS exploration with a real engine | taps in the target app only |
| `agent start\|look\|act\|memory\|status\|renew\|switch-engine\|end\|resume\|audit` | Agent-led exploration through a local session service: one validated action per `act` (see [agent-interfaces.md](agent-interfaces.md)) | taps, scrolls, BACK, policy-bound typing in the target app, only as the agent requests |
| `compare-engines RUN RUN...` | Read-only comparison of runs of different engines on one target (screens matched by label signature, capabilities listed) | no (no device, no host, no configuration) |
| `report --run RUN --out NEWDIR` | Rebuild the plain-language report of a run from its evidence (see [reports.md](reports.md)) | no (no device; the run is not modified) |
| `verify-run --run RUN` | Check a run against its `integrity.json` | no (no device; read-only) |
| `platform --package PKG` | Read-only platform inventory of an installed app and its device (see [platform-intelligence.md](platform-intelligence.md)) | reads the device; copies the installed APK to the run-owned host directory; changes nothing |
| `correlate --platform RUN --run RUN --out NEWDIR` | Connect a platform inventory to the screens of an exploration run | no (no device; inputs not modified) |
| `permissions --package PKG [--platform RUN]` | Read-only permission inventory of an installed app (see [permissions.md](permissions.md)) | reads the device; changes nothing |
| `device-state --package PKG` | Read-only snapshot of orientation, keyboard, connectivity, foreground and process state, visible texts | reads the device; do not run it while an engine session is active |
| `permission-prompts --run RUN --out NEWDIR [--inventory I]` | Permission prompts recorded in an exploration run | no (no device; the run is not modified) |
| `permissions-diff A B` | What changed between two permission inventories | no (no device) |
| `workflow gates`, `build`, `validate`, `plan`, `compare`, `export` | Offline workflow records from finished runs; see workflows.md | no (no device, no host, no configuration) |
| `permission-prompt` (token bound to serial, package, permission, choice), `permission-prompt-inspect` (read-only) | Answers one authorized system permission prompt after an image inspection; see permissions.md | permission-prompt: exact token (serial:package:permission:choice); inspect: no |
| `permission-set`, `permission-matrix`, `device-behavior` | Guarded changes of one runtime permission, a revoke/grant matrix, or a device-behavior scenario, each restored and verified | changes device state; exact `--authorize` token per action (see [permissions.md](permissions.md)) |
| `compare-graphs RUN RUN...` | Read-only comparison of the graphs of `explore` runs (families, edges, coverage) | no (no device, no host, no configuration) |
| `explore --engine simulated` | Same code on a built-in simulated app | no |
| `observe --package PKG --authorized --step ...` | Controlled observation steps (capture, scroll, tap, focus, back, and `type:<label>` under an input policy) with every gesture recorded; options `--engine appium\|simulated`, `--serial`, `--activity`, `--allow-focus`, `--deny-pattern REGEX`, `--settle-seconds`, `--scenario` (see [state-discovery.md](state-discovery.md)) | scrolls and taps in the target app only; never types |
| `compare-states FILE FILE... [--package PKG]` | Read-only comparison of state/capture records or hierarchy XML | no (no device, no host, no configuration) |
| `apk-info`, `status [--backup FILE]` | Read-only APK inspection and app status, optionally comparing current files with a backup (see [lifecycle.md](lifecycle.md)) | read-only |
| `install`, `launch`, `stop`, `restart`, `backup`, `restore`, `reset`, `reinstall` | Lifecycle operations on one package; each needs `--package` and `--authorize <command>:<package>`; `reset` and `reinstall --mode clean` also need `--acknowledge-recovery-limits <operation>:<package>` (see [lifecycle.md](lifecycle.md)) | changes the target app; separate from `explore` |

`explore` options: `--engine appium|maestro|mobilemcp|simulated` (default `appium`), `--serial`, `--activity` (default: resolved read-only on the device), `--max-depth`, `--max-actions`, `--max-states`, `--max-seconds` (all optional operator/test overrides; unset by default, never required for normal exploration), `--settle-seconds` (1.0), `--allow-risky`, `--deny-pattern REGEX` (added to the default destructive pattern), `--strategy family|v1`, `--no-auto-scroll`, `--scroll-stall-k`, `--scroll-gesture-limit`, `--variant-sample`, `--variant-digest-limit`, `--policy-file` (see [graph-exploration.md](graph-exploration.md)), `--scenario NAME` (simulated only: `demo`, `linear`, `rich`, and the `g-*` graph scenarios), `--config FILE`, `--runs-dir DIR` (the last two are global options placed before the command). Test-only simulated options: `--sim-back-mode stack|ignore|home`, `--sim-open-fails`, `--sim-tap-delay SECONDS`.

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
- Phase 3 additions with safe defaults: `window_info() -> {keyboard: true|false|null}` (null = unsupported, recorded unknown), `scroll(container, direction, percent)` (one gesture inside the container's bounds; unsupported engines raise `EngineError`), `device_info()` (model, Android release, SDK, ABI; no serial).
- Errors: `EngineError` (session or command failed). Implementations: `ui_appium.AppiumUI`, `engine_mobilemcp.MobileMcpUI`, `engine_maestro.MaestroUI` (device, all inside the run's exclusive device lock), `me_sim.SimulatedEngine` and `GraphSimEngine` (no device). An engine may expose a `capabilities` dict listing what it cannot provide.

## Device identity
An adapter is bound to the serial protected by the lock (`scope.lock`); any other target is rejected before a command runs (`DeviceMismatch`). The selected device and its discovered metadata are recorded in `manifest.json` and `device/device.json`.

## Skill and runtime ownership (owner update, 2026-10-19)
Claude Code/Codex reads SKILL.md, handles scope/preflight, invokes the existing runtime, monitors it, reads evidence and reports results. Like the inspected Site Explorer reference, the skill delegates deterministic operations to its runtime. It does not create a new explorer script for each target. The current DFS chooses taps; a per-action agent interface is not implemented. Skill discovery/installation is unchanged; loading instructions and installing a slash command are separate actions.

Unset exploration cap values are JSON `null` in manifests/traversal; null means no limit, not zero. Explicit positive finite caps remain for operator-requested scope and bounded tests. Individual command timeouts, recovery bounds, the device lease and daemon safeguards are independent of exploration budgets. The Appium daemon has a finite backstop of `ME_APPIUM_DAEMON_MAX_SECONDS` (default 86400 s; the runner's own default of 1800 s is overridden by the skill's Appium integration, `make_appium_engine` / `AppiumUI.start_server`); multi-hour operation is not demonstrated and not claimed.
