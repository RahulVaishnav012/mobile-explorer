# Architecture

Legend: **[CONFIRMED]** observed working · **[APPROVED]** decided (see [DECISIONS.md](DECISIONS.md)) but not necessarily built · **[PROPOSED]** not yet decided or built · **[UNVALIDATED]** believed/intended, no evidence yet.

## 1. Overview

```
DEVELOPMENT MACHINE (Kali VM)                    EXECUTION HOST (Linux)
 ├─ Claude Code / Codex                           ├─ Android SDK (platform-tools, emulator, cmdline-tools, build-tools)
 ├─ ME skill + local runner   [IMPLEMENTED, Phase 1 COMPLETE]  ├─ ADB server
 ├─ Orchestration (DFS, etc.) [PLANNED]    SSH    ├─ KVM-accelerated emulator and/or attached device
 └─ Evidence + reports (runs/) ─────────────────► ├─ Target APK
                                                  └─ Selected UI engine  [PLACEMENT UNDECIDED]
```

## 2. Responsibilities

| Component | Responsibility | Status |
|---|---|---|
| Dev machine | Run the agent, ME skill/runner, orchestration, store evidence and reports | Agent + SSH client + evidence dir **[CONFIRMED]**; skill/runner **[APPROVED design, not built]** |
| Execution host | Provide SDK, ADB, emulator/device, APK, UI engine | SDK/ADB/KVM/emulator **[CONFIRMED]**; UI engines installed on the host, Appium **[CONFIRMED]** working (EV-026) |
| Transport | SSH, public-key, `BatchMode`, key via ssh-agent | **[CONFIRMED]** (ADR-ME-004, ADR-ME-012) |
| MCP-based execution | Alternative to SSH | **[PROPOSED]** only if evidence shows benefit (ADR-ME-004) |

## 3. Transport and invocation

- **[CONFIRMED]** One-shot commands: `ssh -o BatchMode=yes <alias> '<absolute-path adb/emulator cmd>'` returns stdout, stderr (separate) and the remote exit status (EV-012). Binary output can be redirected to a local file: screenshots via `adb exec-out screencap -p` (EV-011).
- **[PROPOSED]** The skill calls a local runner script that wraps SSH, enforces timeouts, captures stdout/stderr/exit status/timing into a structured result, and writes artifacts under `runs/<run-id>/`. Result format is undefined (Phase 1).
- **[UNVALIDATED]** SSH connection multiplexing, retries, reconnect behavior, large-file transfer (`scp`/`rsync`).

## 4. Configuration loading and overrides

**[PROPOSED]** Precedence: CLI flag > `ME_*` environment variable > local override file (`setup/ENVIRONMENT_CONFIG.local.yaml`, uncommitted) > `ENVIRONMENT_CONFIG.yaml` > runtime discovery. No code implements this yet. Values that vary by machine (SSH alias, host, SDK root, serial) must come from this chain, never from core logic.

## 5. Device discovery and selection

- **[CONFIRMED]** `adb devices -l` lists devices; readiness via `getprop sys.boot_completed` (EV-009).
- **[APPROVED]** (ADR-ME-009) No hardcoded serial, AVD name, API level, ABI, model or host.
- **[PROPOSED]** Policy: use `ME_DEVICE_SERIAL` if set; otherwise auto-select only when exactly one device is in `device` state; otherwise stop and ask. Capability discovery via `getprop` (release, SDK, ABI, model, debuggable).
- **[APPROVED]** (ADR-ME-010) Initial development uses the existing `emulator-5554`, which is **protected** (the only emulator available).

## 6. UI automation engine

**[APPROVED]** ADR-ME-014 (owner-confirmed): Appium + UiAutomator2 is the primary engine. ADR-ME-015 (**[APPROVED]**, design only, **[NOT YET IMPLEMENTED]**): Mobile MCP and Maestro stay available, engine adapters stay separate from core exploration logic, and automation sessions are exclusive per device (session lock, daemon/forward cleanup). Comparison already executed: the comparison itself (ADR-ME-006) was executed: 3 engines × 8 scenarios × 3 repetitions, all 24/24 (Maestro after fixing a flow bug), on one app and one device (EV-026–EV-029).
- **[APPROVED] Placement** (ADR-ME-013): engines run on the execution host in `~/me-engines/`. **[CONFIRMED]** Appium is reached from the dev VM through an SSH local forward (server bound to 127.0.0.1); Mobile MCP via stdio over `ssh`; Maestro via `ssh` commands.
- **[CONFIRMED]** Only one UiAutomation client per device: engines must not run concurrently; a lingering `mobilecli` daemon blocked Appium (TS-012).
- **[CONFIRMED]** Latency: Appium 2.9 s session start then ≈0.1–1.8 s/command; Mobile MCP ≈0.04–1.05 s/call; Maestro ≈12 s fixed cost per invocation.

## 7. Timeouts, cancellation, remote cleanup

**[CONFIRMED, Phase 0 prototype — ADR-ME-016, EV-033–EV-038]** `phase0-tools/me_runner.py` (not the skill):
- Each remote command runs under `setsid timeout -k 3 <T+5> bash -c <cmd>` with `ME_RUN_ID` exported; the command travels base64-encoded.
- Runner timeout `T` is enforced locally; on expiry the runner **first** reaps the remote processes owning that `ME_RUN_ID` (TERM, then KILL; found by scanning `/proc/*/environ`, so it also catches processes that left the process group via `setsid`), **then** kills the ssh client. Nothing is matched by process name.
- If the runner itself dies (SIGKILL): a plain remote **command** is bounded by the dead-man limit `T+5 s` (+3 s kill grace), measured exactly 11.00 s for T=6 (EV-040), not instant. **Daemons (fixed 2026-10-14, OBS-015):** layer 1 — a watcher ends the daemon when the lock lease lapses (observed all run-owned processes gone 35.7 s after the kill, bound 41 s); layer 2 — max lifetime (runner default 1800 s; the Phase 1 skill sets 86400 s for Appium via ME_APPIUM_DAEMON_MAX_SECONDS); layer 3 — the next run that finds an expired lock reaps the stale run (by `ME_RUN_ID`, never by name) before taking over, and also removes its persisted forwards and runs its persisted device cleanup (allow-listed `am force-stop <pkg>`), then takes the lock only if it still names that run. **Fail closed:** malformed lock metadata, descriptors for another device, non-allow-listed descriptors or surviving processes ⇒ no takeover (`stale_owner_ambiguous`). Residual: a daemon's own `setsid` grandchildren are only reaped by layer 3; layer 3 needs a successor; an ssh outage longer than the lease can let a successor reap a still-live run (OBS-020).
- Statuses: ok, nonzero_exit, timeout, remote_timeout_ambiguous, ssh_disconnect, cancelled, device_busy, stale_owner_ambiguous, runner_error. A 124/137 exit before the remote limit is the command's own status (`nonzero_exit`); at/after the limit it is `remote_timeout_ambiguous` with `ambiguous: true` (EV-042). `exit_code` is `None` for timeout/disconnect (no remote status exists); the raw ssh status is kept as `ssh_exit_code`.
- Device lock: `~/.me-locks/<serial>`, all operations serialized with `flock`; lease 30 s renewed every 5 s by a heartbeat thread, so a live run is never mistaken for stale and a dead runner's lease lapses in ≤ 30 s (EV-046 T18, T6). Released in `finally` and on SIGINT/SIGTERM. **Advisory:** it stops two ME runs/engines on one device, not manual adb/Appium users or other tools (OBS-009).
- Cleanup order: local tunnels (own Popen handles) → reap run-owned remote processes → adapter hooks (Appium: force-stop its own UiAutomator2 server) → remove forwards (only if the exact line was created/declared by the run) → release lock.
- **[CONFIRMED 2026-10-14, OBS-016]** Engine adapters bind to the exact device their lock protects: no lock ⇒ no adapter; a mismatched target is rejected before any command; selected device identity and discovered Android/ABI metadata are recorded in logs and results (EV-046 T13).
- **[NOT VALIDATED]** real network drops, long-running sessions, non-Linux/other-user hosts, other engines' adapters; foreign-automation preflight does not exist (OBS-009–OBS-014).

Earlier history (kept):

- **[CONFIRMED]** A local `timeout N ssh ...` terminates the SSH client at about N s (exit 124, partial stdout preserved) (EV-013).
- **[CONFIRMED, limited]** The remote command (`sleep`) was **not** killed by the client timeout; it ended by itself later (TS-002).
- **[SUPERSEDED 2026-10-14]** The earlier proposal (remote `timeout`, unique markers, bounded cleanup of own processes) is implemented and validated in the Phase 0 prototype — see the CONFIRMED block above. Never kill emulator/adb processes.

## 8. Evidence and artifacts

Runtime output goes to `runs/<run-id>/{device,screenshots,logs,...}` on the dev machine (ADR-ME-003). Observed layout: `runs/phase0-2026-10-13/{device,logs,screenshots}`. Permanent knowledge (setup docs, tracker, skill) is kept separate. Screenshots are validated (signature, IEND, decode) and hashed. Redact secrets before storing.

## 9. Error reporting and recovery

**[PROPOSED]** Structured errors carrying: command id, exit status, timed_out flag, stderr excerpt, device serial, timestamp. Recovery policy is Phase 16 work. Currently errors are handled manually and recorded in the tracker and TROUBLESHOOTING.md.

## 10. Security boundaries

- No secrets in docs/config/tracker. Private keys stay on the dev machine; the public key goes on the host.
- Passphrase-protected key via ssh-agent (ADR-ME-012). Host-key checking stays on.
- ADB/emulator ports stay local to the host.
- Remote commands must be built from validated inputs (Phase 19 reviews remote command safety). No arbitrary user-supplied shell strings in the runner **[PROPOSED]**.
- The emulator is shared and is the only one available: ME must be a polite tenant (ADR-ME-010).

## 11. Not yet validated (summary)

SSH retries/multiplexing/reconnect, the runner inside the skill (only a Phase 0 prototype exists), engine adapters other than Appium, runner-driven APK lifecycle, physical devices, other ABIs/Android versions, real network drops and long sessions, clean-machine rebuild. Known gaps: no foreign-client preflight (OBS-009); residual cases of OBS-020. (OBS-015 and OBS-016 were fixed on 2026-10-14.)


## Consumers and interfaces (reworded 2026-11-26 after owner clarification; supersedes "Future UI direction", DEC-088)
- ME is a set of application-independent skill/runtime capabilities with documented interfaces (the CLI and its JSON outputs). Any consumer (a CLI session, a service, a later front end) may invoke them. No user interface, upload flow, device selector or screen design is approved or assumed; none is an architecture requirement.
- Optional features report one of four states: technically available and authorized; available, awaiting authorization; technically unavailable; capability or outcome unverified. The backend already returns these (`capability_report`, structured refusal reasons). Each capability states its additional coverage, prerequisites, effects and limitations in its output so any consumer can show them.
- Consent never creates root access or bypasses device restrictions, and enabling every option never implies complete app coverage. Basic exploration stays usable when an optional capability is unavailable.
- Language scope for the current implementation: English only; not expanded; Latin-script text is not assumed to be English.
