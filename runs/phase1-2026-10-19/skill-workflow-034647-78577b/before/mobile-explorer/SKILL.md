---
name: mobile-explorer
description: Explore an authorized Android app on an emulator or device reachable over SSH, using depth-first search (DFS), and record evidence (states, actions, screenshots, logs) per run. Use to discover/select an Android device, check runner readiness, or map an app's screens. Not for web apps, and not a vulnerability scanner.
---

# Mobile Explorer (ME)

Separate project from Site Explorer: never import from or modify it.

## What it does
- Discovers Android devices on a remote execution host (reached over SSH), selects one at runtime, checks readiness.
- Drives the app through one UI engine adapter (Appium + UiAutomator2 is the first), exploring screens **depth-first**: go deep along one path, backtrack, then try the next action.
- Writes every run to its own directory outside this skill: metadata, device identity, states, actions, screenshots, logs, errors.

## What it does not do
Install, uninstall, clear data, force-stop, type text, change settings, or start/stop/wipe emulators. No static analysis, API/network capture, storage inspection, attack-surface or QA generation (later phases). It reports **observations**, never confirmed vulnerabilities.

## Requires explicit authorization
- Exploring any real app: pass `--authorized` only after the owner has authorized that app and these actions.
- Anything destructive or outside the list above: stop and ask. The emulator is shared and protected (no stop/restart/wipe/reconfigure).
- Never create another emulator/AVD or touch Appium/Mobile MCP/Maestro installs or helper packages.

## Commands (run from the project root; always `python3 -B`)
All commands print one JSON object on stdout (logs go to stderr). Exit codes: `reference/interfaces.md`.

1. `python3 -B mobile-explorer/scripts/me.py doctor` — validates configuration and runner connectivity (read-only).
2. `python3 -B mobile-explorer/scripts/me.py devices` — lists devices with runtime metadata (Android release, SDK, ABI, model).
3. `python3 -B mobile-explorer/scripts/me.py select [--serial S]` — picks the device: the explicit serial, else the only ready device; several ready devices means **stop and ask**.
4. `python3 -B mobile-explorer/scripts/me.py explore --package PKG --authorized [--serial S] [--max-depth N --max-actions N --max-states N --max-seconds N]`
5. `python3 -B mobile-explorer/scripts/me.py explore --engine simulated` — dry run on a built-in simulated app (no device, no host).

Configuration comes from the environment or a JSON file; nothing about a device or host is hardcoded. See `reference/configuration.md`.

## Procedure
1. Run `doctor`; fix configuration errors; if the runner is unavailable, report it and stop.
2. Run `devices` then `select`. Record the selected device identity; never assume a serial, AVD name, Android version or ABI.
3. Confirm the package is installed and authorized; run `explore` with small budgets first.
4. Read `status` and `termination_reason` in the result, then open `runs/<run-id>/manifest.json`, `traversal.json`, `actions/actions.jsonl`.
5. Report only what the evidence shows: observed screens, transitions, skipped actions and why, failures. Distinguish **observed** from **inferred**, and observations from findings. Cite the run id and file paths.

## Safety and failure handling
- One engine per device at a time: the runner takes an exclusive device lock; if `device_busy`, do not retry in a loop or bypass it.
- Every remote command has a timeout; a timeout, interruption (SIGINT/SIGTERM) or engine failure still saves partial results and releases the lock and run-owned processes.
- Recovery is limited to BACK presses and re-activating the app. If the position cannot be restored, the run ends as `recovery_failed` with partial results; do not improvise with destructive commands.
- Risky actions (delete/erase/reset/clear/logout... always skipped; submit/send/pay... skipped unless `--allow-risky` and authorized) are recorded with a reason.
- Keep run output out of this directory. Never edit or delete earlier run directories.
- Secrets: never write passwords, tokens or keys to configuration, logs or reports.

## Reference (read when needed)
- `reference/interfaces.md` — commands, result JSON, exit codes, runner and engine-adapter interfaces.
- `reference/configuration.md` — variables, JSON file, validation rules.
- `reference/evidence-and-recovery.md` — run directory layout, schemas, DFS rules, timeouts, recovery.
