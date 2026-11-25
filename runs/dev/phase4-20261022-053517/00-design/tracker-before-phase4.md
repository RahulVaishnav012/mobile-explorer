# Mobile Explorer (ME) — Progress Tracker

> Single source of truth for the ME roadmap (Phases 0–19). Update in place; never create competing copies.
> Terminology: **User-reported** = stated by the project owner as observed in earlier sessions; no evidence file exists in the workspace. **Verified** = observed in a recorded session with evidence in the register.

---

## A. Project Overview

| Field | Value |
|---|---|
| Project | Mobile Explorer (ME) — RedOps Android exploration, runtime intelligence, attack-surface analysis, QA automation |
| Status | Phases 0, 1, 2 and 3 COMPLETE (Sections L, M, N, O). Phase 4 NOT_STARTED (scope proposal `setup/PHASE4_SCOPE.md`). Test target: wdiodemoapp (`setup/TEST_TARGET.md`) |
| Canonical project root | `/home/kali/Desktop/Mobile Exploration` (working directory of the initializing session; see Note 1) |
| Canonical tracker path | `/home/kali/Desktop/Mobile Exploration/MOBILE_EXPLORER_PROGRESS.md` |
| Current phase | None active. Phases 0, 1, 2 and 3 are `COMPLETE`; Phase 4 — DFS Exploration is `NOT_STARTED` (scope proposal prepared, pending the owner's decisions and authorizations). |
| Last updated | 2026-10-22 (Phase 3 closed; wdiodemoapp set as the project test target; Phase 4 scope prepared) |
| Overall completion | Phases COMPLETE: 4 of 20 (Phases 0, 1, 2 and 3). No numeric percentage is reported (no defined, verified formula) |
| Current blockers | None open |
| Immediate next action | Owner reviews `setup/PHASE4_SCOPE.md`, answers D-P4-1 to D-P4-8 and authorizes the live actions A1-A9 it lists; Phase 4 is not started |

**Note 1 (root ambiguity, resolved provisionally):** The workspace was empty at initialization. The path `/home/kali/Documents/Application Discovery/MOBILE_EXPLORER_PROGRESS.md` named in the task does not exist, and no prior tracker or ME files were found under `/home/kali` (depth 5). The working directory `/home/kali/Desktop/Mobile Exploration` was therefore used. **Owner to confirm** or relocate the tracker. **[Update 2026-10-14: root confirmed — BLK-002 RESOLVED, basis EV-047.]**

---

## B. Locked Architectural Decisions

| ID | Decision | Status |
|---|---|---|
| ADR-ME-001 | ME remains a separate project from Site Explorer (SE). No merging, no shared coupled core. Ideas may be reused; implementation, config, lifecycle and tracking are separate. | LOCKED |
| ADR-ME-002 | Exploration uses depth-first search (DFS) with state tracking and backtracking. | LOCKED |
| ADR-ME-003 | Runtime outputs (`runs/<run-id>/...`) are stored outside the permanent skill knowledge/reference directories. Folders are created only as functionality is implemented. | LOCKED |
| ADR-ME-004 | Remote Android execution uses the external Linux host over SSH initially (Kali VM orchestrates; host runs SDK/ADB/KVM emulator/APK/UI engine). MCP execution interface considered only if evidence shows benefit. | LOCKED |
| ADR-ME-005 | Security findings require evidence; observations are not classed as vulnerabilities without it. | LOCKED |
| ADR-ME-006 | UI automation engine is selected only via a controlled comparison (Mobile MCP, Maestro, Appium + UiAutomator2). | LOCKED |
| ADR-ME-007 | Minimal skill structure: `mobile-explorer/{SKILL.md, scripts/, reference/}`; add files only when required. | LOCKED |
| ADR-ME-008 | The 20-phase roadmap (0–19) keeps its numbering and names; no merge/rename/omit/reorder without approval. | LOCKED |
| ADR-ME-009 — Environment-Independent Android Device Support | Requirements: (1) The existing emulator (`emulator-5554`) is the initial development/validation target only (it is the only emulator available). (2) The target emulator/device is configurable and discoverable at runtime. (3) Device serial and AVD name are never hardcoded in general exploration logic. (4) ADB targets the explicitly selected device (`-s <serial>`) wherever the command supports it. (5) Device discovery and selection are separate from exploration logic. (6) Android version, API level, ABI, model and capabilities are discovered at runtime when accessible. (7) Device-specific behavior uses capability checks or explicit adapters, not single-environment assumptions. (8) Unsupported capabilities are reported clearly. (9) Each run records the selected device and relevant runtime metadata. (10) Additional emulators/physical devices are supported only after validation through an environment validation matrix; design goals are not support claims. Also covers SDK paths, hostnames and UI-engine assumptions. Accepted 2026-10-13; expanded 2026-10-13 (same ID, reconciles the earlier shorter ADR-ME-009 text; no duplicate). Detail: `setup/DECISIONS.md`. | LOCKED |
| ADR-ME-010 | Owner decision 2026-10-13: Phase 0 development and initial testing use the existing `emulator-5554` (Android 10, API 29, x86_64, host `mobile-explorer-host`). **No separate AVD will be created, booted or switched to for this development effort.** This is a development choice, not an architectural restriction (see ADR-ME-009). It is the only emulator available (started by a host-side boot script that is not part of ME), so ME must not stop, reboot, reconfigure, wipe/reset it, change launch parameters, clear global device state or uninstall existing packages without explicit approval. An APK may be installed only after its location, package identity and authorization are confirmed and its impact on the shared emulator's existing state is assessed; unclear impact → document the risk and ask first. Read-only discovery and screenshots may continue. | ACCEPTED |
| ADR-ME-011 | `setup/` is a permanent, continuously maintained deliverable (maintenance policy in `setup/README.md`). Accepted 2026-10-13. | ACCEPTED |
| ADR-ME-012 | SSH auth: passphrase-protected key via ssh-agent; host-key checking stays on; passphrase never stored. Accepted for the current environment 2026-10-13; a restricted passphrase-less key remains an unadopted alternative. | ACCEPTED |
| ADR-ME-013 | UI engines run on the execution host in an isolated, user-owned, reversible directory (`~/me-engines/`: appium + driver in own `APPIUM_HOME`, Maestro zip with checksum, Mobile MCP npm package, all version-pinned); no global/sudo installs; dev VM unchanged (its disk is 99% full). Appium is reached from the dev VM through an SSH local forward, Mobile MCP via stdio over SSH, Maestro via SSH commands. Owner architecture decision 2026-10-13. | ACCEPTED |
| ADR-ME-014 | Primary UI engine = **Appium + UiAutomator2**. Owner confirmed 2026-10-13 (originally proposed from the Phase 0 comparison, EV-026–EV-029). Rationale: structured page source, element and app-state queries, deterministic scripting, 2.9 s session start then ~0.1–1.8 s/command. Fulfils ADR-ME-006's comparison requirement. Applies to the Phase 0 baseline only; it does not remove the other candidates (see ADR-ME-015). Detail: `setup/DECISIONS.md`. | LOCKED |
| ADR-ME-015 | **Engine strategy.** (1) Appium + UiAutomator2 is primary; Mobile MCP 1.0.10 and Maestro cli-2.11.0 stay installed and available on the host (`~/me-engines/`) — no routine cleanup may uninstall, delete or disable any of the three. (2) When the ME skill exists (Phase 1+), it is tested with Claude Code using all three engine candidates, comparing exploration coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and execution time. (3) Engine-specific adapters are separate from core exploration logic so engines can be swapped without redesigning the skill. (4) Automation sessions are exclusive and device-scoped: at most one engine controls a given device at a time; a session lock must be acquired before use and engine daemons/forwards released after (OBS-004, TS-012). (5) Phase 0 comparison evidence (EV-023–EV-032) is preserved unchanged; skill-integration results are collected separately under `runs/<run-id>/engine-evaluation/`. (6) Protected from deletion without explicit owner approval: the three engines, the InjuredAndroid backup tar (`~/me-engines/backup/`), `~/.maestro/`, and Appium's 3 helper packages on the emulator. Accepted 2026-10-13 (owner). | LOCKED |
| ADR-ME-016 | **Runner execution scope and cleanup (Phase 0 prototype, validated).** (1) Every remote exec runs as `setsid timeout -k 3 <limit> bash -c <cmd>` with `ME_RUN_ID=<run-id>` exported; the command is passed base64-encoded and only validated tokens reach the remote shell. (2) Runner timeout `T` is enforced locally; on expiry the runner reaps the REMOTE processes by env marker (`/proc/*/environ`, TERM then KILL) and only then kills the ssh client. (3) Dead-man timer: the remote limit is `T+5 s` (+3 s kill grace), so a plain remote COMMAND is bounded even if the runner is SIGKILLed; it is not instant. Daemons (OBS-015, fixed 2026-10-14) are lease-bound (a watcher ends them when the lock lease lapses), have a max lifetime (default 1800 s) and are reaped by a successor before takeover; forwards and device-side cleanup hooks are persisted on the host for the successor. (4) Device lock: host-side `~/.me-locks/<serial>` serialized with `flock`, lease 30 s renewed every 5 s by a heartbeat thread (a live run is never mistaken for stale), released in `finally` and on SIGINT/SIGTERM. An expired lock is NOT taken blindly: the new run reaps the stale run first (ownership = lock names it + lease expired + its `ME_RUN_ID` marker + descriptors it wrote itself; never process names), then takes over only if the lock still names that run; malformed metadata, descriptors for another device, non-allow-listed descriptors or surviving processes ⇒ fail closed (no takeover). The lock is advisory among ME runs (it does not stop other tools or manual adb/Appium users). (5) Forwards are removed only if the exact `serial local remote` line was created or declared by the run; adapters declare engine-created forwards (Appium `systemPort`) and register device-side cleanup hooks. (6) Distinct result statuses: ok, nonzero_exit, timeout, remote_timeout_ambiguous (explicit `ambiguous` flag; a 124/137 exit before the remote limit is `nonzero_exit`), ssh_disconnect, cancelled, device_busy, stale_owner_ambiguous, runner_error. (7) Adapters bind to the exact device the lock protects (OBS-016, fixed): no lock ⇒ no adapter; a mismatched serial is rejected before any command; the selected device identity and discovered Android/ABI metadata are recorded in logs and results. (7) The prototype lives in `phase0-tools/` (not the skill); Phase 1 must promote/re-validate it. Accepted 2026-10-13. Detail: `setup/DECISIONS.md`. | ACCEPTED |
| ADR-ME-017 | **Phase 1 skill design (ACCEPTED/LOCKED 2026-10-20 by the owner at Phase 1 closure, DEC-049; amended by DEC-044).** (1) The skill is `mobile-explorer/` at the project root with exactly `SKILL.md`, `scripts/`, `reference/`; tests and evidence live outside it; it is not copied or linked into `.claude/skills/` without owner approval. (2) The Phase 0 runner and Appium adapter are promoted into `scripts/` (hash-checked): `engine_appium.py` byte-identical; `me_runner.py` differs from the Phase 0 original only in the REAP script (T9a fix, DEC-044; pre-change baseline retained in `tests/phase1/baseline/`); new behaviour is in new modules; `phase0-tools/` and Phase 0 evidence stay untouched. (3) A minimal engine-agnostic DFS core, a `UIEngine` interface and a simulated engine are part of Phase 1; Phase 3 (state discovery) and Phase 4 (hardened DFS) are not implemented. (4) Run output goes to `runs/<run-id>/` under `ME_RUNS_DIR` (default `<cwd>/runs`), never inside the skill, never reusing a run directory. (5) Configuration is standard-library only (environment + JSON), validated fail-closed. (6) Exploration policy: taps, BACK and app activation only; destructive labels always skipped, submit/spend labels skipped unless `--allow-risky`; `--authorized` required for a real device. Detail: `Decision.md` DEC-029–DEC-037, `setup/DECISIONS.md`. | PROPOSED |
| ADR-ME-019 | **Lifecycle operations (ACCEPTED with the closure of Phase 2, 2026-10-21, DEC-060; DEC-052..055, amended).** Lifecycle commands are permanent but separate from exploration; each mutating command needs an exact `<command>:<package>` authorization; system/engine-helper packages are refused; mutating commands run in the exclusive device session; `reinstall --mode clean` removes data and `--mode replace` keeps it; destructive commands need a verified backup that still matches the current data; the keystore is not backed up; read-only steps retry on link drops, mutating steps never do. | ACCEPTED (Phase 2 closure, DEC-060) |
| ADR-ME-020 | **Skill format aligned with CommunityTools conventions (OWNER-REQUESTED 2026-10-21, ACCEPTED with the closure of Phase 2; DEC-056, DEC-060).** Valid frontmatter, a short SKILL.md navigator, detail in linked reference files with a per-skill INDEX.md, Markdown links, negative rules under Anti-Patterns; blanket pre-authorization, OUTPUT_DIR trees, agent orchestration and extra directories are not copied; ME keeps its minimal skill directory. | ACCEPTED (Phase 2 closure, DEC-060) |
| ADR-ME-018 | **Output organization (OWNER REQUIREMENT 2026-10-20, DEC-050; implemented in Phase 5).** Ordinary application exploration must not create development-validation folder trees (it writes only `runs/<run-id>/`); development/test evidence is kept separate from ordinary application results; existing evidence is never moved, deleted or rewritten; Phase 5 delivers a simple user-facing report and a clear output layout. | LOCKED (requirement); not yet implemented |

**Change-request procedure:** to change a locked decision, record (1) existing decision, (2) proposed change, (3) reason, (4) impact on completed/pending work, (5) migration/retesting required, (6) approval status. A proposal is not approved without explicit confirmation.

Pending change requests: none.

---

## C. Phase Status Legend

| Status | Meaning |
|---|---|
| `NOT_STARTED` | No work performed on the phase. |
| `IN_PROGRESS` | Work under way; acceptance criteria not all verified. |
| `BLOCKED` | Cannot proceed due to a documented dependency/blocker. |
| `PARTIALLY_COMPLETE` | Some tasks implemented/verified; others remain. Includes working code lacking full validation. |
| `COMPLETE` | All acceptance criteria verified with recorded evidence; dependencies satisfied; completion summary recorded (Part 7 protocol). |
| `DEFERRED` | Intentionally postponed; requires a reason and decision reference. |

Status wording for tasks: `Not yet attempted`, `Implemented; not yet validated`, `Partially verified`, `Validated successfully`, `Validation failed`, `Blocked`.

---

## D. Master Roadmap

| Phase | Name | Status | Dependencies | Last verified | Evidence |
|---|---|---|---|---|---|
| 0 | Runtime + UI Engine Validation | COMPLETE | — | 2026-10-14 (closed by owner decision; final regression run6 19/19) | EV-001, EV-003–EV-047; Section L |
| 1 | Build Minimal Mobile Explorer Skill | COMPLETE | 0 | 2026-10-20 (closed by owner approval within demonstrated scope; offline 30/30, online 10/10, regressions 19/19, T9a follow-up 20 clean) | EV-048–EV-058; Section M |
| 2 | Device + APK Lifecycle | COMPLETE | 0, 1 | 2026-10-21 (closed by owner approval within the documented scope; L1-L7, L9, L10 accepted; L8 fixed and verified; offline 23/23) | EV-059–EV-062; Section N |
| 3 | UI + Application State Discovery | COMPLETE | 2 | 2026-10-22 (closed by owner approval within the demonstrated scope; limitations accepted; Section O) | EV-063–EV-065; Section O |
| 4 | DFS Exploration | NOT_STARTED | 3 | scope proposal prepared 2026-10-22 (`setup/PHASE4_SCOPE.md`); nothing implemented | — |
| 5 | Evidence + Basic Reporting | NOT_STARTED | 3, 4 | — | — |
| 6 | Android Platform Intelligence | NOT_STARTED | 2 | — | — |
| 7 | Permissions + Device Behavior | NOT_STARTED | 3, 6 | — | — |
| 8 | Authentication + Business Flow Discovery | NOT_STARTED | 2, 3 | — | — |
| 9 | API + Network Discovery | NOT_STARTED | 3, 4 | — | — |
| 10 | Storage Intelligence | NOT_STARTED | 2 | — | — |
| 11 | Static APK Analysis | NOT_STARTED | accessible APK + tooling | — | — |
| 12 | Unified Relationship Model | NOT_STARTED | 3–11 | — | — |
| 13 | Attack Surface Intelligence | NOT_STARTED | 6, 7, 8, 9, 10, 11 (12 recommended) | — | — |
| 14 | QA Test Planning | NOT_STARTED | 3, 8 | — | — |
| 15 | QA Test Generation + Execution | NOT_STARTED | 14, reliable execution, 0 (engine) | — | — |
| 16 | Retry + Recovery + Locator Intelligence | NOT_STARTED | 4, 15 (and earlier) | — | — |
| 17 | Advanced Runtime Intelligence | NOT_STARTED | 3–10 | — | — |
| 18 | Coverage + Advanced Reporting | NOT_STARTED | multiple (4, 5, 9, 14, 15, …) | — | — |
| 19 | Multi-App Validation + Hardening | NOT_STARTED | integrated system | — | — |

---

## E. Detailed Phase Records

Conventions: every phase's "Actual implementation status" and "Actual validation status" are `Not yet attempted` / `Not yet validated` unless stated otherwise. Evidence lives under `runs/<run-id>/...` (ADR-ME-003) once created.

### PHASE 0 — Runtime + UI Engine Validation
**Status: `COMPLETE`** — closed 2026-10-14 on the owner's explicit decision, with the limitations recorded in Section L. Not a claim of multi-device, long-session, real-network-drop, cross-host or multi-adapter validation.

1. **Objective:** Establish a reliable Android execution environment and select a UI automation engine based on evidence.
2. **Scope/requirements:** Host inventory; KVM; SDK/ADB/emulator/AVD tooling; SSH from Kali; remote exec (output, exit codes, timeouts); file/screenshot transfer; emulator boot readiness; test APK lifecycle; three-engine comparison; documented selection.
3. **Dependencies:** None.
3a. **Portability / boundary (ADR-ME-009, ADR-ME-010):** initial validation uses the existing emulator (`emulator-5554`). Phase 0 must establish a configurable device-selection approach and document the boundaries of this single-environment validation. Multi-device compatibility has **not** been demonstrated and must not be claimed.
4. **Implementation tasks and status:**

| # | Task | Implementation | Validation | Evidence |
|---|---|---|---|---|
| 0.1 | Inventory Android execution host | Implemented (one-off command) | Validated successfully 2026-10-13 (hostname, 8 CPUs, ~14 GiB RAM) | EV-006 |
| 0.2 | Verify CPU virtualization, `/dev/kvm`, KVM acceleration | Observed | Validated successfully: 8 vmx/svm flags, `/dev/kvm` present (kali is in `kvm` group), `emulator -accel-check`: "KVM (version 12) is installed and usable" | EV-006 |
| 0.3 | Verify SDK, ADB, emulator, AVD tooling | Observed | Validated successfully: adb 1.0.41 (37.0.0), emulator 36.4.9.0, cmdline-tools package revision 12.0 (`avdmanager` has no `--version` flag; `list avd` works), 3 AVDs listed | EV-006, EV-008 |
| 0.4 | SSH connectivity from Kali VM | Working; alias `mobile-explorer-host` in `~/.ssh/config` | Validated: key auth from the user's terminal (EV-003/004) and from the agent session after `ssh-add` (EV-007), plus every later runner test (EV-033–EV-046); needs `ssh-add` after each restart (L-4) | EV-001, EV-003–EV-007 |
| 0.5 | Remote command exec: stdout/stderr, exit codes, timeouts | Implemented as Phase 0 prototype `phase0-tools/me_runner.py` + `engine_appium.py` (stdlib only; not the ME skill) | **Validated** within scope: stdout/stderr/exit status separation; runner-level timeout kills the remote tree incl. a `setsid` escapee; cancel (SIGTERM/SIGINT); ssh disconnect; runner SIGKILL (dead-man + lease); exclusive device lock; owned forward/daemon/tunnel cleanup; engine failure/crash + Appium reconnect; input validation; 5× repeat. Final run 13/13 (run3) | EV-033–EV-038 |
| 0.6 | Screenshot and file transfer to Kali | Implemented (one-off `adb exec-out screencap -p` over SSH redirected to a local file) | Validated successfully for one PNG (1080x2160, signature/IEND/PIL decode OK, viewed: Android 10 home screen). Other file types and `scp`/large-file transfer not tested | EV-011 |
| 0.7 | Emulator boot readiness | Observed | Validated successfully for `emulator-5554`: `sys.boot_completed`=1, `dev.bootcomplete`=1, `init.svc.bootanim`=stopped, screenshot shows launcher. Polling-with-timeout procedure not yet written | EV-009, EV-011 |
| 0.8 | Install test APK | Implemented (one-off `adb -s emulator-5554 install`) | Validated successfully for `com.intoxalock.servicecenterbeta` 1.16.0 (code 17): `Success`, `pm path` + `dumpsys package` confirm. One APK, one device; not via a runner | EV-019, EV-020 |
| 0.9 | Launch app, capture initial screen | Implemented (`am start -W -n`) | Validated successfully: Status ok, COLD start ~2.1–2.4 s, resumed activity `.MainActivity`, screenshot (valid PNG) shows Intoxalock login screen | EV-020, EV-021 |
| 0.10 | Force-stop and relaunch | Implemented (`am force-stop`, relaunch) | Validated successfully: pid gone after stop, `stopped=true`, relaunch COLD, new pid, login screen again | EV-020, EV-021 |
| 0.11 | Clear app data and relaunch | Implemented (`pm clear` on `b3nac.injuredandroid` only, after force-stop; backup tar kept on host) | **Validated successfully** for `b3nac.injuredandroid`: 22 files before (incl. Firebase auth prefs, WebView data) → 0 after (root listing via `su 0`), package still installed, app relaunched to main screen via Appium. Erased the app's local data (authorized). Not validated for the earlier `com.intoxalock…` clear (no data created then) | EV-030 |
| 0.12 | Repeatable lifecycle verification | Implemented (3 engine runs + earlier harness) | Accepted with limitations (L-8, L-9): terminate/relaunch repeated by 3 engines + 4 cycles + reinstall, consistent; one app/device; no fresh-install of InjuredAndroid (pre-installed); fresh install shown for `com.intoxalock.servicecenterbeta` only | EV-020, EV-026–EV-028 |
| 0.13 | Compare Mobile MCP, Maestro, Appium+UiAutomator2 on one test matrix | Implemented: engines installed isolated on host (`~/me-engines/`); 8 engine-neutral scenarios S1–S8 × 3 repetitions each, same app/device (discovered at runtime) | **Validated** within scope: Appium 24/24, Mobile MCP 24/24, Maestro 24/24 on attempt 2 (attempt 1 15/24 due to my S4 flow bug, preserved). Scope limits: one app, one device (Android 10/x86_64), no system permission dialogs, no stress/timeouts per engine, no physical device | EV-023–EV-029 |
| 0.14 | Select engine; document rationale | Implemented (decision recorded) | **Validated**: owner confirmed Appium + UiAutomator2 as primary engine (ADR-ME-014, LOCKED); rationale from EV-029; strategy for the other engines in ADR-ME-015 | EV-029 |

5. **Acceptance criteria** (each tracked separately):
   - AC-0.1 Remote execution path works reliably — **PASS WITH ACCEPTED LIMITATIONS (closed 2026-10-14)**: runner-level timeout with verified REMOTE termination, cancellation, ssh disconnect, runner SIGKILL (command bounded at 11.00 s, daemons now lease-bound/reaped), exclusive device lock, stale-run cleanup (fail closed), device binding, exit-code classification, Appium crash + reconnect. Evidence EV-033–EV-046; final run6 19/19. Limits: Section L (L-A…L-E).
   - AC-0.2 Emulator boot readiness verified — **PASS WITH ACCEPTED LIMITATIONS**: `sys.boot_completed=1` on `emulator-5554`, re-checked after a host restart (EV-009, EV-011, EV-043); no boot procedure/cold boot validated (we never booted an emulator).
   - AC-0.3 Valid screenshot captured and inspected from Kali VM — **PASS**: 66 PNGs decode, samples viewed (EV-011, EV-021, EV-026–EV-028, EV-030, EV-037, EV-039).
   - AC-0.4 APK install, launch, force-stop, restart, reset tested — **PASS WITH ACCEPTED LIMITATIONS**: via manual adb on two apps (EV-019–EV-021, EV-030); `pm clear` data removal proven on `b3nac.injuredandroid` (22→0 files); not runner-driven (Phase 2), no fresh install of InjuredAndroid.
   - AC-0.5 Engine candidates compared with repeatable tests — **PASS WITH ACCEPTED LIMITATIONS**: 3 engines × 8 scenarios × 3 reps, 24/24 each (Maestro after a flow fix, attempt 1 15/24 preserved), EV-026–EV-029, EV-039; harness asymmetry, no system permission dialogs, no agent-integration test (L-10, L-11).
   - AC-0.6 Selected engine and rationale documented — **PASS**: ADR-ME-014 (LOCKED, owner-confirmed): Appium + UiAutomator2 primary; ADR-ME-015: Maestro and Mobile MCP retained, adapters separate, exclusive device sessions.
6. **Validation procedures (to be run; none executed yet beyond the SSH check):**
   - `ssh -o BatchMode=yes mobile-explorer-host 'echo ok; echo err >&2; exit 3'; echo $?` (stdout/stderr/exit code)
   - `ssh mobile-explorer-host 'ls -l /dev/kvm; grep -c -E "vmx|svm" /proc/cpuinfo; <SDK>/emulator/emulator -accel-check'`
   - Boot readiness: `adb -s emulator-5554 shell getprop sys.boot_completed` == `1` (poll with timeout)
   - Screenshot: `adb exec-out screencap -p > shot.png` on host, `scp` to Kali, verify PNG header/dimensions and visually inspect.
   - Lifecycle: `adb install`, `monkey`/`am start`, `am force-stop`, `pm clear`, `pidof`/`dumpsys` verification; repeat N times.
7. **Expected evidence/locations:** `runs/phase0-<date>/` (to be created when tests run): `device/`, `screenshots/`, `logs/`, plus engine comparison matrix results.
8. **Actual implementation status:** No ME skill exists (Phase 1 not started). Phase 0 validation tooling exists in `phase0-tools/` (`me_runner.py`, `engine_appium.py`, `test_runner_ac01.py`) — a prototype, not the skill. Engines are installed on the host in `~/me-engines/`.
9. **Actual validation status:** See Section K (acceptance review, 2026-10-14) and the evidence register. Environment, boot readiness, screenshots, lifecycle (via manual adb), engine comparison, `pm clear` proof and the runner prototype were validated within the stated limits. Closure awaits the owner's disposition.
10. **Known limitations:** Single app/device/host/Android version/Appium adapter; see Section K, accepted-limitations list L-1…L-12. (Environment facts in the early parts of this section were originally user-reported; later evidence EV-006…EV-038 supersedes them.)
11. **Blockers:** None open (BLK-001 resolved). See OBS-001.
12. **Decisions/deviations:** ADR-ME-004, ADR-ME-006 apply. No deviations.
13. **Next action:** None. Phase 0 is closed (Section L). Phase 1 awaits the owner's instruction.

**User-reported environment facts (unverified in evidence register; preserve, re-verify):**
- Kali VM → Linux host SSH works; key auth and `mobile-explorer-host` alias configured/tested.
- Host CPU virtualization extensions visible; `/dev/kvm` exists; emulator reports KVM acceleration usable.
- Configured AVDs: three listed by `emulator -list-avds` (names in `runs/phase0-2026-10-13/device/host-inventory.txt`).
- Remote ADB listed device `emulator-5554`.
- SDK paths (to verify): `/home/kali/Android/Sdk/emulator/emulator`, `/home/kali/Android/Sdk/platform-tools/adb`.

**Observation OBS-001 — RESOLVED 2026-10-13 (EV-009, EV-010):** the running emulator is an AVD whose name is recorded in the raw evidence (Android 10, API 29, x86_64 userdebug, serial `emulator-5554`). Identity confirmed by `adb emu avd name` and `ro.kernel.qemu.avd_name`. It was not in `emulator -list-avds` because its process runs with `ANDROID_AVD_HOME=/home/kali/.config/.android/avd` (definition under that directory), whereas the default listing reads `~/.android/avd`. The emulator was started by a host-side boot script (owner clarified 2026-10-14: the script only boots the emulator and is unrelated to ME). It is the only emulator available, so ME must not stop, reset or modify it without user approval. Policy for APK tests is an open user decision (D-001).

**Constraints for the upcoming APK test (ADR-ME-010):** no emulator stop/restart/wipe/launch-parameter change; no global device-state clearing; no uninstalling existing packages; no install until APK location, package identity and authorization are confirmed and its impact on the shared emulator's existing state is assessed (unclear → ask). Read-only discovery and screenshots may continue. `pm clear` is limited to the authorized test package. As of 2026-10-13 no APK has been identified, inspected, installed or launched, and no separate AVD was created or booted.

**Observation OBS-002 (2026-10-13, EV-015–EV-018) — OPEN, decision D-002 needed:** the authorized APK `noor_academy.apk` (`com.example.noor`) is already installed on `emulator-5554` as a byte-identical build (installed 2026-03-13), has been launched before, (an earlier inference linking it to another tool was withdrawn on 2026-10-14: the owner clarified there is no such relation). Consequences: (a) a fresh-install test is not possible without uninstalling (forbidden without approval); `adb install -r` would replace the package in place (same signer, so allowed, but changes `lastUpdateTime` and could disturb a running session on that package); (b) `pm clear` would erase whatever app data has accumulated; (c) force-stop kills the app process, which would interrupt another user of that app, if any. Impact on the emulator's existing state was unclear at the time → asked before any device operation.

**Decision D-002 — RESOLVED 2026-10-13: owner chose option B and confirmed authorization of `SCA_Droid_QA…apk`:** choose one — (A) use `com.example.noor` as is: launch + screenshot + force-stop + relaunch only (no install, no `pm clear`, no uninstall), after owner confirms nothing else is using that app; (B) use the only non-installed candidate `SCA_Droid_QA…apk` (`com.intoxalock.servicecenterbeta`, needs authorization confirmation) for the full install → launch → force-stop → `pm clear` → reinstall lifecycle, leaving existing packages untouched; (C) reinstall `noor` in place with `adb install -r` (not recommended: modifies a package already installed on the shared emulator). Recommended: B for the full lifecycle (task 0.8–0.11), optionally A for launch/relaunch.

**Side effect on the shared emulator (2026-10-13):** package `com.intoxalock.servicecenterbeta` is now installed on `emulator-5554` (test package; first install 15:32:59 host time). It was left installed. **Owner stopped further work on this app (mid-run message) and will supply another APK.** Uninstalling it was not requested and requires approval. No other package or the emulator process was changed.

**Observations from engine work (2026-10-13):** OBS-003 — Appium's 3 helper packages remain installed on `emulator-5554` (removal needs approval). OBS-004 — only one UiAutomation client per device: Mobile MCP's lingering `mobilecli` daemon blocked Appium (EV-031); engines must not run concurrently and a runner must clean up daemons/forwards. OBS-005 — a backup tar of InjuredAndroid's pre-clear data (incl. Firebase auth prefs) sits on the host at `~/me-engines/backup/` (outside the repo; delete when no longer needed). OBS-006 — Maestro created `~/.maestro/` (27 MB test output) on the host. OBS-007 — InjuredAndroid was last launched manually at 15:40 (host time) before testing; its prior local data is now erased by the authorized `pm clear`. OBS-008 — `su 0` works on this userdebug image (used read-only plus one tar backup); a portable runner must not rely on root.

**Observations from runner work (2026-10-13):** OBS-009 — the device lock is advisory: it prevents two ME runs/engines from sharing a device but cannot stop a manual `adb`/Appium user or another tool; a foreign-automation preflight is not implemented. OBS-010 — RESOLVED 2026-10-14 (EV-042): `remote_timeout` was inferred from exit 124/137, so a command that itself exited 124 was misreported; now classified by `classify_exit` (elapsed < remote limit ⇒ the exit status is the command's own; otherwise explicit `remote_timeout_ambiguous`). OBS-011 — ownership scan needs Linux `/proc` and the same user on the host; untested on other hosts. OBS-012 — real network drops were simulated only by killing the local ssh client; ServerAlive options are set (3 s × 2) but not exercised. OBS-013 — run directories under `~/.me-runs/` on the host are not pruned. OBS-014 — Appium's `io.appium.settings` process remained running on the device from earlier sessions and is not touched by the runner (engine residue, protected).

**Observations from the acceptance review (2026-10-14):** OBS-015 — RESOLVED 2026-10-14 (EV-044–EV-046): a SIGKILLed runner leaves run-owned DAEMONS running (demonstrated: harmless `sleep` daemon alive 15 s later, past the lease, while a new run acquired the lock with `ACQUIRED_AFTER_STALE <old run id>`; EV-041). Remote COMMANDS are bounded (dead-man), daemons are not. Suggested fix (not implemented): reap the previous owner's run id on stale takeover (the old id is already returned), wrap daemons in a remote limit, persist declared forwards remotely. OBS-016 — RESOLVED 2026-10-14 (EV-044–EV-046): the Appium adapter is not bound to the locked serial (no equality check) and registers its cleanup hook/forward from the FIRST `create_session(udid=…)` (in T9a that was the fake `emulator-9999`; harmless there). The hook (`am force-stop io.appium.uiautomator2.server`) is device- and package-scoped under the lock, NOT run-owned: it would also stop another client's UiAutomator2 server on that device. OBS-017 — `test_runner_ac01.py` was edited after run3 (hash changed when the unrelated-tool lines were removed) and `me_runner.py` changed for the exit-code fix; run4 (11/11, T9 skipped) validates the current code; T9 (Appium) was last run on the previous `me_runner.py` (adapter unchanged). OBS-018 — EV-001…EV-005 and EV-007 are terminal/pasted-only (not archived as files); superseded by archived EV-006/012/013/037. OBS-019 — engine comparison caveats: harness asymmetry (Appium ran S1–S8 in one session without neutral reset; Maestro and Mobile MCP got a neutral reset between scenarios; Mobile MCP S4 tolerates up to 3 BACK presses), latency not like-for-like (Maestro measured per process, others per call), system permission dialogs and agent (Claude Code) integration not tested, and the ADR-ME-014 statement that Maestro lacks element enumeration/app-state query refers only to the flows written (`maestro hierarchy` was not evaluated).

**Observations from the OBS-015/016 fixes (2026-10-14):** OBS-020 — fix details: layer 1 (lease-bound watcher), layer 2 (max lifetime), layer 3 (successor reaps by `ME_RUN_ID` before takeover) plus the existing dead-man timer for plain commands; adapter bound to the locked serial. Residual limits: (a) a daemon's own grandchildren that leave its process group via `setsid` are not ended by layer 1/2, only by layer 3 when a successor acquires the lock; (b) layer 3 needs a successor run — nothing reaps if none ever comes; (c) the lease is a heartbeat (30 s lease, 5 s beat): an ssh outage longer than the lease lets a successor reap a still-live run (trade-off chosen to fail toward cleanup after a crash; fail-closed rules above apply to ambiguity, not to a silent live runner); (d) `~/.me-locks/.<serial>.flock` files are intentional zero-byte `flock` targets; (e) the stale-takeover path acts on the same device only (descriptors for another device ⇒ refuse). OBS-021 — T14 first failed in run5 because my test asserted zero run-owned processes while the daemon watcher was still in its 3 s TERM→KILL grace (diagnosed, not a leak; EV-045).

**Observations from Phase 1 (2026-10-15):** OBS-022 — the execution host was unreachable throughout the Phase 1 build; host-dependent validation is pending (EV-051). OBS-023 — the skill is invoked by path; it is not placed in `.claude/skills/` (activation is an owner decision, DEC-029). OBS-024 — the Appium UI operations added in `ui_appium.py` (`mobile: clickGesture`, `mobile: getCurrentActivity`, `/back`) are unverified on a device; the activity falls back to unknown if unsupported. OBS-025 — all DFS evidence is from the simulated engine; the Phase 1 DFS is minimal and not the Phase 4 design. OBS-026 — two log entries needed corrections (IMP-034 evidence wording, errata IMP-035; forward IMP references in DEC-029–DEC-035, errata DEC-037).

**Live-run observations (2026-10-15):** OBS-027 — the exploration never scrolls and stops at your limits, so the first live run saw 8 screens (the main list has more items than one screen). OBS-028 — the skill leaves the app on whatever screen it ended on. OBS-029 — tapping an unlabelled element (menu item) opened the app's Settings screen; no setting was changed (no toggle was tapped), but the screen has `CLEAR FLAGS`; fixed by DEC-038. OBS-030 — host-dependent tests still pending after the live run: refusal tests (not installed, device busy), SIGTERM during a real run, and the Phase 0 runner regression against the promoted code.

**Engine strategy confirmed (2026-10-13, ADR-ME-014/015):** all three engines, the backup tar, `~/.maestro/` and Appium's helper packages are explicitly retained. Not deleted or modified during this update.

**Test-app selection (2026-10-13, owner offered `noor_academy.apk` or `InjuredAndroid.apk`, left the choice to the agent):** selected **`b3nac.injuredandroid`** — a public, deliberately vulnerable training app whose provenance is clear, versus `com.example.noor`, an unknown sample. Both are already installed (EV-022), so neither permits a fresh-install test without an uninstall. Operations allowed on it without further approval: read-only inspection and screenshots. **Not yet approved for it:** install `-r`, `pm clear` (would wipe any CTF progress/data), uninstall, force-stop/launch while another user of the emulator may be using it. Owner's offer is treated as APK authorization only, not approval of specific device operations.

**Confirmed 2026-10-13 (user terminal, EV-003):** server accepts `mobile_explorer_key` (ED25519) via ssh-agent; host key matches known_hosts; host `authorized_keys` entry exists.

**Locally confirmed 2026-10-13:** `~/.ssh/config` has `Host mobile-explorer-host` → `192.168.4.136`, user `kali`, `IdentitiesOnly yes`; key files `~/.ssh/mobile_explorer_key` (mode 600) and `.pub` exist. Key is passphrase-protected.

### PHASE 1 — Build Minimal Mobile Explorer Skill
**Status: `COMPLETE`** — started 2026-10-15; closed 2026-10-20 on the owner's explicit approval within the demonstrated scope (DEC-049; Section M holds the acceptance record and accepted limitations). Phase 0 remains COMPLETE; Phase 2 is not started.
1. **Objective:** Create the independent minimal skill and define its execution contract.
2. **Scope:** Create/validate `mobile-explorer/SKILL.md`; `scripts/` and `reference/` as needed; define inputs, outputs, orchestration; local runner interface; structured result formats; runtime artifact locations; failure/timeout handling; independence from SE; confirm Claude Code/Codex can invoke the runner.
3. **Dependencies:** Phase 0 (validated execution architecture).
3a. **Portability requirement (ADR-ME-009):** the skill must use configurable runtime and device settings; no hardcoded AVD names, device serials, SDK paths or UI-engine assumptions.
3b. **Engine strategy (ADR-ME-015):** define an engine-adapter interface and an exclusive per-device session lock in the execution contract; core logic must not import engine-specific code; Appium+UiAutomator2 is the first adapter, Maestro and Mobile MCP adapters are added later without redesigning the skill.
3c. **Runner input (ADR-ME-016):** the Phase 0 prototype `phase0-tools/me_runner.py` (+ `engine_appium.py`) defines the tested timeout/cleanup/lock semantics; Phase 1 must promote it into `mobile-explorer/scripts/` deliberately and re-run `phase0-tools/test_runner_ac01.py` (or equivalent) against the promoted code.
4. **Tasks:** minimal skill and invocation/runtime contract implemented; host validation completed 2026-10-19 and recorded in Section M.
5. **Acceptance:** Minimal skill exists, responsibilities documented, execution interface invocable and returns inspectable results; required safety/refusal/interruption/cleanup and promoted-runner regressions; explicit owner closure approval.
6. **Validation:** offline and suitable live invocation with preserved structured results, failure evidence and cleanup checks.
7. **Evidence:** EV-048–EV-058; skill tree and separate run evidence; acceptance record in Section M.
8. **Actual implementation status:** minimal skill, promoted runner/adapter (`engine_appium.py` byte-identical; `me_runner.py` differs from Phase 0 only in the REAP script, DEC-044), CLI, engine-independent DFS and simulated/Appium implementations exist. Owner confirmed skill-led/runtime-DFS workflow (DEC-039), like the supplied SE reference. No default depth/action/state/time caps; optional operator/test overrides retained. Combined text/description/label safety correction DEC-040 implemented. No installation or slash-command activation change.
9. **Actual validation status (2026-10-19):** offline 30/30 (offline-F-final); online suite 10/10 on the final code (online-5; online-3 and online-4 retained: network drop and a preference-verdict definition change); promoted-runner regressions 19/19 on the corrected REAP (regression-3; earlier 18/19 retained); T9a root cause found and fixed (DEC-044/OBS-031); Claude-led skill invocation run 3: 12 states, 20 taps (runs 1-2 shallow, retained). Evidence group `runs/phase1-2026-10-19/validation-064613-fe341e/`. Not demonstrated: multi-hour operation; default-policy behaviour on the Settings screen of the device (proved offline only); coverage beyond the filtered scope.
10. **Limitations:** visible taps only; no scrolling/input/auth; simple fingerprints; no exhaustive coverage claim; controls without Android toggle metadata (spinners, seek bars, custom views) cannot be recognised as state-changing; Appium daemon has a finite 24 h backstop and multi-hour operation is unproven; the explorer starts from whatever app screen is showing; the Wi-Fi link to the host is unstable (1.7-25% loss measured) and a drop fails the run closed with partial evidence; the skill is invoked by path (no automatic discovery validated); Maestro/Mobile MCP adapters later; promoted me_runner.py now differs from Phase 0 in the REAP script only (baseline retained).
11. **Blockers:** none. Host verified reachable 2026-10-19; re-verify read-only before any later live work (the Wi-Fi link was unstable).
12. **Decisions:** ADR-ME-001/003/007/009/010/014/015/016/017 (accepted 2026-10-20); ADR-ME-018 (output organization, owner requirement); DEC-029–DEC-051 (DEC-041/042 are the unnumbered sections, see DEC-043; DEC-049 records closure).
13. **Next action:** none for Phase 1. Phase 2 scope and authorizations are prepared in `setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md`; the owner decides.

### PHASE 2 — Device + APK Lifecycle
**Status: `COMPLETE`** — started 2026-10-21; closed 2026-10-21 on the owner's explicit approval within the documented scope (DEC-060; Section N.1 holds the closure record and the accepted limitations). Phases 0 and 1 remain COMPLETE; Phase 3 is not started.
1. **Objective:** Reliable device and APK lifecycle control.
2. **Scope:** List/select devices; readiness; Android version/properties; APK input validation; install; package name and launchable activity; launch/foreground; force-stop/restart; clear data; reinstall; disconnect/lifecycle error handling; lifecycle evidence. "Restart" = the application only.
3. **Dependencies:** Phase 0; Phase 1 execution contract.
3a. **Portability requirement (ADR-ME-009):** runtime device discovery, explicit device selection, readiness checks, and targeting of the selected device (`adb -s <serial>`) for every supported operation. (Met: serial from selection/config; no hardcoded values in the skill.)
4. **Tasks:** done: lifecycle module and commands, documentation, offline tests, live validation. Not done by design: Phase 3+ features, Phase 5 reporting.
5. **Acceptance:** Designated test APK installed, launched, stopped, restarted, reset and verified via the runner with reproducible results.
6. **Validation:** Repeated lifecycle runs via the runner.
7. **Evidence:** EV-059, EV-060; `runs/dev/phase2-20261021-033553/` and `runs/dev/phase2-followup-20261021-050020/` (README.md, RESULTS_SUMMARY.md in each); skill: `mobile-explorer/scripts/me_lifecycle.py`, `reference/lifecycle.md`; proposal/authorization record `setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md`.
8. **Actual implementation status:** commands apk-info, status [--backup], install, launch, stop, restart, backup, restore, reset, reinstall (separate module, exact authorization token, exclusive session, recorded checks, dry-run, interruption handling, read-only retries). Follow-up (DEC-055): `reset` and `reinstall --mode clean` also require `--acknowledge-recovery-limits <operation>:<package>`; restore reports `file_restoration` and `application_state_restoration` separately with exclusions and irreversible losses; keystore state is present / none_observed / unknown. Exploration code unchanged. Skill format aligned with CommunityTools conventions (DEC-056).
9. **Actual validation status (2026-10-21):** offline 22/22 (mutation checks 5/5 and 5/5); Phase 1 offline 30/30; live stage A and B passed (EV-059: install replace, launch/stop/restart x3, backup + verify, refusals, reset+restore x2, independent re-backup digest equal, clean reinstall with uid change and verified restore, replace reinstall keeps data, final launch). Follow-up (EV-060): the inability to decrypt was INFERRED in the first summary and is now directly observed (AEADBadTagException; the app replaced the unreadable keyset; file differs from backup-1 by 1 file; new keystore entry for uid 10155); files restored verified, application-state restoration unverified. Criteria: installed PASS, launched PASS, stopped PASS, restarted PASS, reset PASS, verified PASS (file level), reproducible PASS. Two live gaps (stand-alone install --mode fresh; lifecycle interruption with a real signal) are disclosed limitations, not blockers (`runs/dev/phase2-followup-20261021-050020/05-live-gap-analysis.md`).
10. **Limitations (separate, for the owner's acceptance; details in Section N):** L1 keystore loss and application state (available backups hold the encrypted bytes, not the key; other recovery methods not evaluated); L2 the diagnostic probe changed `encrypted.xml` and created a new keystore key; L3 original encrypted contents and original flag progress unknown; L4 Wi-Fi reliability; L5 off-screen exploration (ME cannot scroll); L6 stand-alone `install --mode fresh` not run live; L7 lifecycle interruption not run live with a real signal; L8 `status --backup` label wording; L9 follow-up destructive-path changes (acknowledgment gate, restore reporting) not exercised in a live destructive run; L10 scope (one app/emulator/user, `/data/data`, root emulator, uid and timestamps differ, token is a guard).
11. **Blockers:** none. L8 was fixed (DEC-059); L1-L7, L9, L10 are accepted by the owner (Section N.1).
12. **Decisions:** DEC-051 (scope), DEC-052..054, DEC-055 (acknowledgment and restore reporting), DEC-056 (skill format), DEC-057 (errata and findings); ADR-ME-019 proposed (amended), ADR-ME-020 proposed.
13. **Next action:** none for Phase 2. Phase 3 scope proposal: `setup/PHASE3_SCOPE.md`; the owner decides D1-D6.

### PHASE 3 — UI + Application State Discovery
**Status: `COMPLETE`** — started 2026-10-21; closed 2026-10-22 on the owner's explicit approval within the demonstrated scope (DEC-065; Section O holds the closure record and the accepted limitations). Implemented: state model (`me.state/2`, `me.capture/1`, `me.transition/1`, fingerprint scheme `me.fp/3`), `observe` and `compare-states`, explorer recorder (DFS decisions unchanged), reference `state-discovery.md`. Not implemented by design: automatic DFS scrolling and changing-content handling (required Phase 4 work).
1. **Objective:** Discover and represent screens, elements, activities, dialogs, navigation states.
2. **Scope:** Screenshots; hierarchy; visible elements (text, resource IDs, content-desc, bounds); dialogs/menus/overlays/keyboard/activity changes; state records and fingerprints; transitions; equivalent-state detection; state-evidence links.
3. **Dependencies:** Phase 2.
3a. **Portability requirement (ADR-ME-009):** state collection is device-independent and records relevant device/Android metadata with each state/run.
4. **Tasks:** as scope.
5. **Acceptance:** Test app yields distinguishable state records, screenshots, element data and transition records.
6. **Validation:** Run on a test app; compare fingerprints for distinct vs equivalent states.
7. **Evidence:** `states/`, `screenshots/`, `hierarchy/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. None; Phase 3 is closed.

### PHASE 4 — DFS Exploration
**Status: `NOT_STARTED`**
**Preparation (2026-10-22, DEC-066):** scope, requirements, measurable acceptance criteria (AC-4.1 to AC-4.9), the live actions needing authorization (A1-A9) and open decisions (D-P4-1 to D-P4-8) are in `setup/PHASE4_SCOPE.md`; planned live target: `com.wdiodemoapp` (`setup/TEST_TARGET.md`). Nothing has been implemented and no live action has been taken.
1. **Objective:** DFS exploration, visited-state tracking, action management, backtracking.
2. **Scope:** Candidate actions; state graph; visited/pending; attempted/failed actions; execute and capture; backtrack; loop and ineffective-action detection; timeouts/depth/retry limits; safe interruption preserving partial results; skip/termination reasons.
3. **Dependencies:** Phase 3.
3a. **Portability requirement (ADR-ME-009):** DFS logic is independent of any particular emulator model, device serial or AVD.
3b. **Engine strategy (ADR-ME-015):** after DFS works with the primary engine, run the same DFS exploration with Claude Code through each of the three engine adapters and compare coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and time; results stored separately from Phase 0 evidence.
4. **Tasks:** as scope.
5. **Acceptance:** Controlled test app explored via DFS with reproducible transitions, visited tracking, backtracking, no infinite loops.
6. **Validation:** Repeat runs on controlled app; compare graphs.
7. **Evidence:** `actions/`, `states/`, graph output.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phase 3.

### PHASE 5 — Evidence + Basic Reporting
**Status: `NOT_STARTED`**
**Owner requirement recorded 2026-10-20 (DEC-050, ADR-ME-018) — not implemented early:** produce a simple user-facing report and a clear output layout; ordinary app exploration must not create development-validation folder trees; development/test evidence stays separate from application results; existing evidence is preserved in place.
1. **Objective:** Auditable, reproducible runs.
2. **Scope:** Run metadata; screenshots/hierarchy storage; action/transition logs; errors and logs; stable run/state/action IDs; timestamps/environment; basic report; preserve incomplete-run evidence; path/integrity validation.
3. **Dependencies:** Observable actions and states (Phases 3–4).
4. **Tasks:** as scope.
5. **Acceptance:** A run produces a report and evidence set sufficient to reconstruct key actions and inspect results.
6. **Validation:** Reconstruct a run from evidence alone.
7. **Evidence:** `manifest.json`, `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phases 3–4.

### PHASE 6 — Android Platform Intelligence
**Status: `NOT_STARTED`**
1. **Objective:** Collect package, component, device, runtime metadata.
2. **Scope:** Package identity/version; SDK metadata; activities/services/receivers/providers; exported components and intent filters; device model/ABI/OS; foreground activity; correlate with runtime states; record access limitations/provenance.
3. **Dependencies:** Device and package access (Phase 2).
4. **Tasks:** as scope.
5. **Acceptance:** Traceable platform inventory correlated with runtime observations.
6. **Validation:** Cross-check against `dumpsys`/`pm` and runtime states.
7. **Evidence:** `device/`, `apk/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phase 2.

### PHASE 7 — Permissions + Device Behavior
**Status: `NOT_STARTED`**
1. **Objective:** Permission requirements, permission-dependent flows, device-dependent behavior.
2. **Scope:** Declared permissions; granted/denied states; runtime prompts; behavior after grant/deny; notification/camera/mic/location/media flows; rotation, keyboard, lifecycle, connectivity; system dialogs/overlays; controlled devices and safe policies.
3. **Dependencies:** Phases 3 and 6.
4. **Tasks:** as scope.
5. **Acceptance:** Representative permission and device-dependent states documented with reproducible evidence.
6. **Validation:** Grant/deny matrix on a test app.
7. **Evidence:** `states/`, `screenshots/`, `logs/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phases 3, 6.

### PHASE 8 — Authentication + Business Flow Discovery
**Status: `NOT_STARTED`**
1. **Objective:** Multi-step workflows and authentication-dependent behavior.
2. **Scope:** Login/logout; authorized registration/password reset; session expiry and auth failures; business workflows; preconditions/actions/transitions/postconditions; auth gates; approved test accounts; redact credentials/tokens.
3. **Dependencies:** Phases 3 and 2.
4. **Tasks:** as scope.
5. **Acceptance:** Representative workflows recorded as reproducible, evidence-backed sequences.
6. **Validation:** Replay recorded workflows.
7. **Evidence:** `actions/`, `states/` (redacted).
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phase 3.

### PHASE 9 — API + Network Discovery
**Status: `NOT_STARTED`**
1. **Objective:** Discover network interactions and correlate with behavior.
2. **Scope:** Destinations/methods/paths/status; request/response metadata where authorized; timing/failures; UI-action ↔ network correlation; background/repeated requests; document encryption/instrumentation limits; redact secrets; separate observed from inferred.
3. **Dependencies:** Observable UI actions (Phases 3–4); network collection capability (to be chosen).
4. **Tasks:** as scope.
5. **Acceptance:** Representative UI actions linked to observed network events with explicit evidence and limitations.
6. **Validation:** Trigger known action; confirm matching event.
7. **Evidence:** `network/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phases 3–4.

### PHASE 10 — Storage Intelligence
**Status: `NOT_STARTED`**
1. **Objective:** Discover storage and persistence behavior.
2. **Scope:** Inventory prefs/databases/files/caches/shared storage; metadata and schemas; before/after diffs; persistence across restart/force-stop; behavior after data clear; link to workflows/states; sensitive-data concerns; record access limits.
3. **Dependencies:** App access and storage visibility (Phase 2; debuggable app or root as available).
4. **Tasks:** as scope.
5. **Acceptance:** Accessible storage artifacts and persistence behavior documented and correlated with activity.
6. **Validation:** Before/after snapshots around a known action.
7. **Evidence:** `storage/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phase 2.

### PHASE 11 — Static APK Analysis
**Status: `NOT_STARTED`**
1. **Objective:** Static metadata correlated with runtime discovery.
2. **Scope:** Package/version; manifest; permissions/components/intent filters; resources/assets; libraries/dependencies; config and endpoint references; static-vs-runtime comparison; source reference per observation.
3. **Dependencies:** Accessible APK and static-analysis tooling (to be selected).
4. **Tasks:** as scope.
5. **Acceptance:** Static inventory generated and correlated with runtime findings where applicable.
6. **Validation:** Compare manifest inventory with Phase 6 runtime inventory.
7. **Evidence:** `static-analysis/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. Select tooling when reached.

### PHASE 12 — Unified Relationship Model
**Status: `NOT_STARTED`**
1. **Objective:** Connected application model.
2. **Scope:** Entities (app, device, state, action, activity, workflow, endpoint, permission, storage, evidence); relationships; stable IDs; provenance/timestamps; observed/inferred/unverified distinction; link security observations and QA tests to evidence; consistency validation.
3. **Dependencies:** Consolidates Phases 3–11.
4. **Tasks:** as scope.
5. **Acceptance:** A representative app is a connected, traceable model of behavior, platform metadata and evidence.
6. **Validation:** Model consistency checks; trace sample entities to evidence.
7. **Evidence:** model output under `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After earlier discovery phases.

### PHASE 13 — Attack Surface Intelligence
**Status: `NOT_STARTED`**
1. **Objective:** Evidence-backed attack surface inventory and potential concerns.
2. **Scope:** Exported components/entry points; deep links/intent filters/auth boundaries/permission behavior; API ↔ workflow; storage ↔ sensitive data; unexplored areas; evaluate with evidence and preconditions; separate confirmed/hypothesis/informational; reproducibility, impact, confidence, limitations.
3. **Dependencies:** Phases 6, 7, 8, 9, 10, 11.
4. **Tasks:** as scope.
5. **Acceptance:** Traceable attack surface report; no vulnerability classification without adequate evidence (ADR-ME-005).
6. **Validation:** Review each finding's evidence chain.
7. **Evidence:** `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After dependencies.

### PHASE 14 — QA Test Planning
**Status: `NOT_STARTED`**
1. **Objective:** Structured QA plans from discovered states/workflows.
2. **Scope:** Testable screens/transitions; forms/validation; auth/session; permission-dependent; error/empty/network-failure; preconditions/data/actions/expected/cleanup; risk prioritization; source-state/evidence links.
3. **Dependencies:** Phases 3 and 8.
4. **Tasks:** as scope.
5. **Acceptance:** Reviewable, traceable QA plans from the application model.
6. **Validation:** Reviewer traces each test to source state/evidence.
7. **Evidence:** `qa/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phases 3, 8.

### PHASE 15 — QA Test Generation + Execution
**Status: `NOT_STARTED`**
1. **Objective:** Generate and execute automated QA tests; report outcomes.
2. **Scope:** Tests using selected engine; stable selectors; setup/teardown/assertions; execute on designated device; pass/fail/blocked/inconclusive; failure screenshots/logs; flaky/environment failure identification; link to plans/states; controlled data and cleanup.
3. **Dependencies:** Phase 14; reliable execution; Phase 0 engine selection.
4. **Tasks:** as scope.
5. **Acceptance:** Representative generated suite executes with reproducible results and evidence.
6. **Validation:** Repeated suite runs; compare results.
7. **Evidence:** `qa/`, `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phase 14.

### PHASE 16 — Retry + Recovery + Locator Intelligence
**Status: `NOT_STARTED`**
1. **Objective:** Resilience in exploration and testing.
2. **Scope:** Bounded retries; stale/ambiguous selector detection; selector reliability tracking; prefer stable IDs; crash/stall/disconnect detection; unexpected dialogs; recovery to known states; distinguish failed from delayed-success actions; prevent duplicate/unsafe retries; record recovery decisions.
3. **Dependencies:** Improves Phases 4 and 15 (and earlier).
3a. **Portability requirement (ADR-ME-009):** recovery behavior must distinguish device-specific limitations from general exploration failures.
3b. **Engine strategy (ADR-ME-015):** recovery must include releasing the device-scoped session lock and cleaning engine daemons/forwards (e.g. `mobilecli`), and must be compared across engines.
4. **Tasks:** as scope.
5. **Acceptance:** Controlled failure tests show improved recovery and selector reliability without uncontrolled retries or duplicate actions.
6. **Validation:** Fault-injection tests.
7. **Evidence:** `actions/`, `logs/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After Phases 4, 15.

### PHASE 17 — Advanced Runtime Intelligence
**Status: `NOT_STARTED`**
1. **Objective:** Extend runtime discovery to advanced behaviors.
2. **Scope:** Foreground/background; process restart/state restoration; deep-link/intent flows; notification-driven behavior; network loss/recovery; configuration changes; correlate events with actions/states; record conditions and limitations.
3. **Dependencies:** Extends runtime analysis (Phases 3–10).
4. **Tasks:** as scope.
5. **Acceptance:** Selected experiments produce reproducible, evidence-backed observations.
6. **Validation:** Repeat each experiment; compare.
7. **Evidence:** `logs/`, `states/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After earlier runtime phases.

### PHASE 18 — Coverage + Advanced Reporting
**Status: `NOT_STARTED`**
1. **Objective:** Measure coverage; produce comprehensive reports.
2. **Scope:** Unique states/transitions; actions attempted/skipped/completed; activities/workflows; API and permission coverage; generated/executed QA tests; unexplored areas and blockers; measured vs estimated coverage; reports with evidence refs and limitations; reproducibility information.
3. **Dependencies:** Aggregates data from multiple phases.
3b. **Engine strategy (ADR-ME-015):** advanced reports include the per-engine comparison (coverage, DFS behavior, state discovery, evidence quality, reliability, recovery, execution time) from skill-integration runs.
4. **Tasks:** as scope.
5. **Acceptance:** Reports include traceable evidence, meaningful coverage metrics, limitations, reproducible results.
6. **Validation:** Recompute metrics from raw evidence.
7. **Evidence:** `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After data sources exist.

### PHASE 19 — Multi-App Validation + Hardening
**Status: `NOT_STARTED`**
1. **Objective:** Validate across applications; harden.
2. **Scope:** Multiple authorized apps; repeat runs for consistency; disconnected devices/failed installs; crashes/interruptions/recovery; timeouts/incomplete artifacts; remote command safety and input validation; credential/evidence protection; performance/resource measurement; logging/error-handling review; verify ME independent from SE; document limitations and deployment.
3. **Dependencies:** Integrated system.
3a. **Portability requirement (ADR-ME-009):** a documented validation matrix covering multiple Android environments (emulators/API levels/ABIs/physical devices) when suitable devices exist. If only one environment is available, record that limitation; do not claim cross-device validation.
3b. **Engine strategy (ADR-ME-015):** validation matrix includes engine × device combinations; unsupported combinations are reported, not assumed.
4. **Tasks:** as scope.
5. **Acceptance:** Representative apps explored, defined failures handled, evidence preserved, reproducible reports with documented limitations.
6. **Validation:** Multi-app, repeated, fault-injected runs.
7. **Evidence:** `runs/`, `reports/`.
8–9. Not yet attempted / Not yet validated. 10–12. None. 13. After integrated system exists.

---

## F. Cross-Phase Dependencies

- P1 ← validated execution architecture (P0).
- P2 ← P0 and P1 execution contract.
- P3 ← reliable device/APK lifecycle (P2).
- P4 ← UI state discovery (P3).
- P5 ← observable exploration actions and states (P3, P4).
- P6 ← device and package access (P2).
- P7 ← state discovery (P3) and platform metadata (P6).
- P8 ← UI state discovery (P3) and lifecycle control (P2).
- P9 ← observable UI actions (P3–P4) and a network collection capability.
- P10 ← application access and storage visibility (P2).
- P11 ← accessible APK and static-analysis tooling.
- P12 ← consolidates outputs of earlier discovery phases (P3–P11).
- P13 ← platform (P6), permission (P7), workflow (P8), network (P9), storage (P10), static (P11) observations.
- P14 ← discovered states and workflows (P3, P8).
- P15 ← QA plans (P14) and reliable execution; uses P0 engine.
- P16 ← improves P4 and P15 and earlier capabilities.
- P17 ← extends runtime analysis.
- P18 ← aggregates data from multiple phases.
- P19 ← validates the integrated system.

Rule: early design/prototyping of downstream work is permitted only when authorized, and never advances official status past unmet dependencies. These dependencies do not reorder the roadmap.

---

## G. Evidence Register

| Evidence ID | Date | Phase | Description | Path | Result | Verification status |
|---|---|---|---|---|---|---|
| EV-001 | 2026-10-13 | 0 | `ssh -o BatchMode=yes -o ConnectTimeout=8 mobile-explorer-host '<echo/hostname/kvm/cpuinfo/accel-check/avd list/adb devices>'` from Kali VM (192.168.4.136, user kali) | Not saved as a file (terminal output only): `kali@192.168.4.136: Permission denied (publickey,password).` exit 255 | FAILED in agent session — no remote commands ran; cause in EV-005 (not a host/config fault) | Observed directly; raw output not archived |
| EV-002 | 2026-10-13 | 0 | Local SSH config and key files inspected: alias `mobile-explorer-host` present; `~/.ssh/mobile_explorer_key` (600) and `.pub` exist | `~/.ssh/config`, `~/.ssh/mobile_explorer_key*` (outside project; contents not recorded) | Config/keys present | Observed directly |
| EV-003 | 2026-10-13 | 0 | User ran `ssh -v mobile-explorer-host true`: publickey auth succeeded with the ED25519 key via ssh-agent; exit status 0 | Pasted into conversation; not archived | PASS (user terminal) | User-reported output |
| EV-004 | 2026-10-13 | 0 | User ran `ssh -o BatchMode=yes mobile-explorer-host 'echo ok; exit 3'`: printed `ok`, exit status 3 | Pasted into conversation; not archived | PASS (user terminal) | User-reported output |
| EV-005 | 2026-10-13 | 0 | Agent session: `SSH_AUTH_SOCK` set but `ssh-add -l` reports no identities; `ssh-keygen -y -P ""` fails, so the key is passphrase-protected. Explains EV-001 | Terminal output only | Cause of EV-001 identified | Observed directly |
| EV-006 | 2026-10-13 | 0 | Host inventory over SSH from agent session: host, KVM, SDK paths, accel-check, AVD list, adb devices, emulator process | `runs/phase0-2026-10-13/device/host-inventory.txt` | PASS: KVM usable; three AVDs listed (names in the raw file); `emulator-5554` = `device`; running AVD name in the raw file (OBS-001) | Observed directly; file archived |
| EV-007 | 2026-10-13 | 0 | Agent session after user loaded key: `ssh -o BatchMode=yes mobile-explorer-host 'echo ok; exit 3'` printed `ok`, exit 3; `ssh-add -l` listed the ED25519 key | Terminal output only | PASS | Observed directly |
| EV-008 | 2026-10-13 | 0 | Remote tool versions/paths, `avdmanager list avd`, AVD list, adb devices, AVD env, emulator process | `runs/phase0-2026-10-13/logs/02-remote-tools.txt`, `runs/phase0-2026-10-13/logs/02b-avdmanager-version.txt` | PASS: emulator 36.4.9.0, adb 37.0.0, cmdline-tools 12.0; three AVDs under `~/.android/avd` (names in the raw file) | Observed directly; archived |
| EV-009 | 2026-10-13 | 0 | Running emulator identity and boot properties via ADB | `runs/phase0-2026-10-13/device/emulator-identity.txt` | PASS: serial emulator-5554; `adb emu avd name` = the running AVD's name (see raw file); Android 10 / API 29; `sys.boot_completed`=1 | Observed directly; archived |
| EV-010 | 2026-10-13 | 0 | Search for the running AVD's definition and process environment | `runs/phase0-2026-10-13/device/avd-identity-search.txt` | PASS: AVD found at `/home/kali/.config/.android/avd/`; process uses that `ANDROID_AVD_HOME`; started by a host-side emulator boot script | Observed directly; archived |
| EV-011 | 2026-10-13T05:11-04:00 | 0 | Screenshot of `emulator-5554` via `ssh ... adb exec-out screencap -p` redirected locally; sha256 `d0e2dcea5dae...9aca`; ssh exit 0, empty stderr (`runs/phase0-2026-10-13/logs/04-screencap-stderr.txt`) | `runs/phase0-2026-10-13/screenshots/emulator-5554-20261013T051111-0400.png` (604,257 bytes) | PASS: PNG 1080x2160 RGBA; signature, IEND and PIL decode OK; visually inspected = Android 10 launcher (wallpaper, Messages/Chrome icons, search bar, clock 2:41) | Verified (decoded and viewed) |
| EV-012 | 2026-10-13 | 0 | stderr test: remote `echo OUT_MARK_<ts>; echo ERR_MARK_<ts> >&2; exit 7` | `runs/phase0-2026-10-13/logs/05-stderr-test.txt`, `05.stdout`, `05.stderr` | PASS: stdout and stderr captured separately (no cross-contamination), exit status 7 preserved | Verified |
| EV-013 | 2026-10-13 | 0 | Timeout test: `timeout --foreground 5 ssh ... 'sleep 30/31'` (two runs) plus 3 s control | `runs/phase0-2026-10-13/logs/06-timeout-test.txt`, `06*.stdout/stderr` | PASS (local client timeout): exit 124 after ~5.0 s (run 2: 5006 ms), partial stdout `START_<ts>` kept, no stderr; control exit 0 in 3.5 s; no local ssh left; remote `sleep` was still running right after the timeout and had exited by itself 35 s later; emulator and ADB device unaffected. Run 1 elapsed time was not recorded (`bc` missing) | Verified; limited scope (see 0.5) |
| EV-014 | 2026-10-13 | 0 | Read-only search for APK candidates (dev VM: `~`, depth 4; host: Desktop/Downloads/Documents) with file sizes and truncated sha256. No APK opened, parsed, installed or launched. Authorization NOT established for any candidate | `runs/phase0-2026-10-13/apk/candidates-dev.txt`, `runs/phase0-2026-10-13/apk/candidates-host.txt`, `runs/phase0-2026-10-13/apk/candidates-dev-sha256.txt`, `runs/phase0-2026-10-13/apk/candidates-host-sha256.txt` | 6 candidate files on dev VM, 6 on host (several duplicates by hash) | Observed directly; no authorization or metadata yet |
| EV-015 | 2026-10-13 | 0 | Non-invasive metadata inspection of user-authorized `/home/kali/Downloads/noor_academy.apk` on the host: size 26,423,268 B, sha256 `44a4c1903be7056360150c628e6bcc68ca05c51d4b37d76bfd1fdb491a8868fb`; `aapt` v0.2-14042983 `dump badging`/`dump xmltree` and `apksigner verify --print-certs`, all exit 0. Package `com.example.noor`, versionCode 1, versionName 1.0.0, minSdk 24, targetSdk 36 (compileSdk 36), launchable `com.example.noor.MainActivity`, permissions INTERNET, CAMERA, ACCESS_NETWORK_STATE + app-defined `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, native ABIs arm64-v8a/armeabi-v7a/x86_64, debug-signed (Android Debug cert, SHA-256 `821eb173…7973`), Flutter app with Huawei Ethiopia Pay SDK (exported `PayService`) | `runs/phase0-2026-10-13/apk/noor_academy-inspection-raw.txt`, `runs/phase0-2026-10-13/apk/noor_academy-device-and-manifest-checks`-section content preserved in `runs/phase0-2026-10-13/apk/noor_academy-checks-attempt1-device-section-INVALID.txt` (manifest/signing part valid) | PASS: metadata extracted; ABI x86_64 and minSdk are compatible with the emulator (x86_64, API 29) | Observed directly
| EV-016 | 2026-10-13 | 0 | **Failed attempt preserved:** first device-inventory section of the manifest/device script failed (`$D` variable not word-split by remote zsh; `adb` calls errored). Its "NO match for noor" line is a **false negative and must not be used** | `runs/phase0-2026-10-13/apk/noor_academy-checks-attempt1-device-section-INVALID.txt` | FAILED (script bug, not device fault) | Invalid for device data; see EV-017 | 
| EV-017 | 2026-10-13 | 0 | Read-only device checks on `emulator-5554` (no modification; one `adb pull` of the installed APK to a temp dir on the host, later removed): **`com.example.noor` is ALREADY INSTALLED**, versionCode 1/1.0.0, firstInstall 2026-03-13 11:33:22 (host clock), installed APK sha256 == candidate sha256, same debug signer; app is not 'stopped' and has been launched before; CAMERA not granted; 180 packages, third-party: `b3nac.injuredandroid`, `com.crewhubapp`, `com.example.noor`, `com.inclusionservices.whitingturner`; single user 0; /data 4.7G free; global http_proxy `:0`; no frida/proxy process visible inside the guest | `runs/phase0-2026-10-13/apk/noor_academy-device-readonly-checks.txt`, `runs/phase0-2026-10-13/apk/noor_academy-installed-comparison.txt` | PASS (data collected); package collision = YES, identical build | Observed directly
| EV-018 | 2026-10-13 | 0 | Package IDs of all host-side candidate APKs vs emulator installed list | `runs/phase0-2026-10-13/apk/other-candidates-package-ids.txt` | Only `SCA_Droid_QA_(V1_16_0)_14_11_2025 2.apk` (`com.intoxalock.servicecenterbeta` 1.16.0, minSdk 29) is NOT installed; all others are installed (whitingturner, injuredandroid, noor, crewhubapp) | Observed directly; authorization of SCA_Droid not established |
| EV-019 | 2026-10-13 | 0 | Pre-install inspection of authorized `SCA_Droid_QA_(V1_16_0)_14_11_2025 2.apk` on host (owner confirmed authorization): sha256 `30913da44abdf5cb8849f186492290044d05036bab1055d5c4dc231b1b26c0ab`, 49,467,099 B; package `com.intoxalock.servicecenterbeta` 1.16.0 (code 17), minSdk 29, targetSdk 35, launchable `.MainActivity`, ABIs arm64-v8a/armeabi-v7a/x86/x86_64, vendor-signed (CN=Intoxalock), notable permission SYSTEM_ALERT_WINDOW, CAMERA, USE_BIOMETRIC | `runs/phase0-2026-10-13/lifecycle/00-sca-droid-inspection.txt` | PASS | Observed directly |
| EV-020 | 2026-10-13T06:02–06:05-04:00 | 0 | Approved lifecycle (option B) on `emulator-5554` for the target package only: pre-snapshot; install (`Success`); launch; force-stop; relaunch; force-stop + `pm clear` (`Success`); relaunch; `install -r` (`Success`); 2 more launch/stop cycles; post-snapshot. Package list before 180 / after 181 (diff = only the new package). `com.example.noor` unchanged (lastUpdateTime/stopped identical). emulator process (pid 6328) unchanged; emulator still `device`. Script flagged "pids CHANGED" falsely (pgrep matched its own ssh wrapper; see TS-009) | `runs/phase0-2026-10-13/lifecycle/10-lifecycle-log.txt`, `11-packages-before.txt`, `14-packages-after.txt`, `12-noor-before.txt`, `15-noor-after.txt`, `13-emulator-pids-before.txt`, `16-emulator-pids-after.txt` (renamed 2026-10-14) | PASS (with script caveats TS-009) | Observed directly; log archived |
| EV-021 | 2026-10-13 | 0 | 5 screenshots from the lifecycle (before install, launch, relaunch, post-clear launch, final), each validated by PNG signature/IEND; launch/relaunch/post-clear images viewed: Intoxalock login screen | `runs/phase0-2026-10-13/lifecycle/shot-00-…png` to `shot-04-…png` | PASS | Verified (3 viewed, all 5 signature-checked) |
| EV-022 | 2026-10-13 | 0 | Read-only comparison of the two owner-offered APKs (`noor_academy.apk`, `InjuredAndroid.apk`) with the emulator. Both are installed on `emulator-5554` as byte-identical builds (noor: installed 2026-03-13; InjuredAndroid `b3nac.injuredandroid` 1.0.9 code 17, installed 2026-03-18, both launched before). InjuredAndroid: minSdk 21, targetSdk 29, MainActivity `b3nac.injuredandroid.MainActivity`, ABIs incl. x86_64, signer CN=Kyle Benac/B3nac Sec (public project). First part of the run was cut short by `adb shell` consuming the heredoc (TS-010); part 2 completed it | `runs/phase0-2026-10-13/apk/injuredandroid-vs-noor-readonly-part1.txt`, `runs/phase0-2026-10-13/apk/injuredandroid-vs-noor-readonly-part2.txt` | PASS (read-only) | Observed directly |
| EV-023 | 2026-10-13 | 0 | Pre-install inspection (dev VM and host versions, disk, network) and active-use check: dev root disk 99% full (≈1 GB free) → engines placed on host; host 348 GB free, npm/GitHub reachable, no Appium/Maestro; no Frida/proxy/instrumentation seen; InjuredAndroid was launched from the launcher at 15:40 host time by someone (usage stats), background since; no automation process using the device | `runs/phase0-2026-10-13/engines/00-preinstall-inspection.txt`, `runs/phase0-2026-10-13/engines/03-injuredandroid-activity-check.txt`, `runs/phase0-2026-10-13/engines/02-device-baseline-before-engines.txt` | PASS (read-only) | Observed directly |
| EV-024 | 2026-10-13 | 0 | Engine requirements from registries/README: Mobile MCP 1.0.10 (Node ≥20, needs adb; stdio default, optional `--listen` Streamable HTTP with `MOBILEMCP_AUTH` token; exposes install/uninstall/cloud tools), Appium 3.8.0 + uiautomator2 8.7.0 (Node ^20.19/^22.12), Maestro cli-2.11.0 (zip, needs JDK; checksum-verified) | `runs/phase0-2026-10-13/engines/01-engine-requirements.txt`, `runs/phase0-2026-10-13/engines/04-engine-install-log.txt` | PASS; README read in Chinese translation by registry | Observed directly |
| EV-025 | 2026-10-13 | 0 | Isolated installs on host `~/me-engines/` (appium 80 MB, appium-home 74 MB, maestro 346 MB, mobile-mcp 117 MB, downloads 301 MB); Maestro sha256 matched published checksum; Appium server on 127.0.0.1:4723 | `runs/phase0-2026-10-13/engines/04-engine-install-log.txt`, `runs/phase0-2026-10-13/engines/appium/00-server-start.txt` | PASS | Observed directly |
| EV-026 | 2026-10-13 | 0 | Appium+UiAutomator2 baseline S1–S8 × 3 reps, driven from the dev VM via SSH forward; device and app discovered at runtime; results JSON, per-step timings, screenshots viewed (Flag One screen, typed text read back, scrolled list, menu Settings/Contact). First session: app already running + `noReset` → not foregrounded; fixed with `mobile: activateApp` (TS-011) | `runs/phase0-2026-10-13/engines/appium/30-baseline-results.json`, `runs/phase0-2026-10-13/engines/appium/shots/`, `runs/phase0-2026-10-13/engines/appium/10-…14-…`, harness in `runs/phase0-2026-10-13/engines/harness/` | PASS 24/24 | Verified (screenshots inspected) |
| EV-027 | 2026-10-13 | 0 | Maestro baseline, same scenarios as YAML flows run on the host. Attempt 1: 15/24 — my S4 flow bug (soft keyboard consumed `back`) plus cascade; preserved. Attempt 2 (added `hideKeyboard` + neutral harness reset): 24/24. 33 screenshots valid PNG 1080×2160 | `runs/phase0-2026-10-13/engines/maestro/30-attempt1-results.jsonl`, `runs/phase0-2026-10-13/engines/maestro/attempt1-raw/`, `runs/phase0-2026-10-13/engines/maestro/30-baseline-results.jsonl`, `runs/phase0-2026-10-13/engines/maestro/attempt2-raw/`, `runs/phase0-2026-10-13/engines/maestro/screens/`, flows in `runs/phase0-2026-10-13/engines/maestro/flows/` | PASS 24/24 after fix (attempt 1 FAIL, cause confirmed) | Verified |
| EV-028 | 2026-10-13 | 0 | Mobile MCP baseline, same scenarios via MCP JSON-RPC over `ssh … node mcp-server-mobile`; 30 tools listed; device auto-discovered; same neutral reset as Maestro; S8 process-absence checked by adb | `runs/phase0-2026-10-13/engines/mobilemcp/30-baseline-results.json`, `runs/phase0-2026-10-13/engines/mobilemcp/00-tools.json`, `runs/phase0-2026-10-13/engines/mobilemcp/shots/`, `runs/phase0-2026-10-13/engines/mobilemcp/31-server-stderr.txt` | PASS 24/24 | Verified (screenshots saved; not all viewed) |
| EV-029 | 2026-10-13 | 0 | Comparison summary: pass counts; per-step latency (Appium median 0.09–1.8 s, session 2.9 s; Mobile MCP 0.04–1.05 s, list_elements 0.34 s; Maestro 12–24 s per flow, ≈12 s fixed overhead, matrix 7.5 min); notes on residue/conflicts | `runs/phase0-2026-10-13/engines/40-comparison-summary.txt` | PASS (data) | Computed from raw results |
| EV-030 | 2026-10-13T16:28+05:30 | 0 | `pm clear` proof on `b3nac.injuredandroid` only: file listing before (22 files) / after (0) via `su 0`; backup tar (86,528 B, contains the app's local data incl. Firebase auth prefs; kept on host at `~/me-engines/backup/`, NOT in repo); package remained installed; relaunch OK (`runs/phase0-2026-10-13/reset/11-after-clear-relaunch.png`) | `runs/phase0-2026-10-13/reset/00-precheck.txt`, `runs/phase0-2026-10-13/reset/10-pm-clear-proof.txt`, `runs/phase0-2026-10-13/reset/11-after-clear-relaunch.png` | PASS | Verified |
| EV-031 | 2026-10-13 | 0 | **Failure preserved:** after the Mobile MCP run, Appium session creation failed `UiAutomation not connected!` (HTTP 500). Diagnosis found Mobile MCP's `mobilecli daemon` still running on the host with an adb forward to a device-side server. After killing that daemon (my own process) and removing the forward, Appium sessions worked again. Likely cause (not isolated by re-introducing it): only one UiAutomation client per device | `runs/phase0-2026-10-13/engines/06-uiautomation-conflict-diagnosis.txt`, `runs/phase0-2026-10-13/engines/07-cleanup-mobilecli-and-retest-prep.txt` | RESOLVED, cause probable | Observed; hypothesis |
| EV-032 | 2026-10-13 | 0 | Cleanup + footprint: Appium server and SSH tunnel stopped; no engine processes left; device packages 181 → 184 (only `io.appium.settings`, `io.appium.uiautomator2.server`, `…server.test` added; no Maestro/Mobile MCP packages remain); IME, accessibility, hidden-API, animation, proxy settings unchanged; no adb forwards; `com.example.noor` and `com.intoxalock…` lastUpdateTime unchanged; emulator process 6328 unchanged; device `device` | `runs/phase0-2026-10-13/engines/05-cleanup-and-footprint.txt` | PASS | Observed directly |
| EV-033 | 2026-10-13 | 0 | Runner prototype implemented (`phase0-tools/me_runner.py`, `engine_appium.py`, `test_runner_ac01.py`; sha256 of final versions in `runs/phase0-2026-10-13/runner/run3/code-sha256.txt`) and first full test run **run1: 12/13**. **FAILED T11:** after the Appium-crash test, forward `emulator-5554 tcp:8200→tcp:6790` (UiAutomator2 systemPort) was left behind — the runner only knew forwards it created itself (cause confirmed) | `runs/phase0-2026-10-13/runner/run1/`, `runs/phase0-2026-10-13/runner/run1-console.txt` | FAIL preserved; led to fix | Observed directly |
| EV-034 | 2026-10-13 | 0 | Manual removal of MY OWN test residue (exact specs only): leaked forward `tcp:8200→tcp:6790` from run1, and a still-running device-side `io.appium.uiautomator2.server` process left by my probe (`am force-stop` of that helper package; package stays installed) | `runs/phase0-2026-10-13/runner/run1-leaked-forward-manual-removal.txt`, `runs/phase0-2026-10-13/runner/extra/manual-removal-of-probe-residue.txt` | Done | Observed directly |
| EV-035 | 2026-10-13 | 0 | **run2: 13/13 after fix 1** (declared engine forwards; cleanup order reap→forwards→lock). Review of the raw results found two flaws my assertions missed: timeout stdout was DOUBLED (`START SPAWNED START SPAWNED`) and `exit_code` showed the ssh client's 143 on a runner timeout. Also `device_uiautomator_server_procs` was ambiguous (device-side grep self-match). Preserved | `runs/phase0-2026-10-13/runner/run2/`, `runs/phase0-2026-10-13/runner/run2-console.txt` | PASS with known flaws | Observed; flaws fixed in run3 |
| EV-036 | 2026-10-13 | 0 | Extra checks: **negative control** (plain `timeout 3 ssh host 'sleep M'` leaves both remote `sleep` processes alive → probe can detect survivors; I removed those two with one anchored marker-specific `pkill`); **repeat ×5** of runner timeout T=3 with process tree + setsid escapee: 5/5 timeout in 3.9–4.1 s, no survivors, control command OK; **probe**: after killing Appium mid-session the device-side UiAutomator2 server stays running (0 → 1 → 1 after 5 s) | `runs/phase0-2026-10-13/runner/extra/negative-control-and-repeat.txt`, `runs/phase0-2026-10-13/runner/extra/uiautomator-after-crash-probe.txt` | PASS (as controls) | Observed directly |
| EV-037 | 2026-10-13 | 0 | **run3 (final): 13/13** with fixes 2 (single partial stdout; `exit_code`=None on timeout/disconnect, raw `ssh_exit_code` kept; Appium adapter registers an `am force-stop io.appium.uiautomator2.server` cleanup hook). Key numbers: T2 runner timeout T=4 → returned in 4.85 s, remote tree incl. setsid escapee killed (reap found 7 owned processes, 0 survivors), decoy process (not owned) survived; T4 cancel→exit 2.3 s (SIGTERM) / 1.8 s (SIGINT); T5 ssh client killed → status ssh_disconnect, remote tree reaped; T6 runner SIGKILLed → remote command survived (TS-002 reproduced) and was ended by dead-man at 12.6 s (limit 11 s + 3 s kill grace), lock refused others while leased and was taken over at 18.2 s (lease 16 s); T7 maestro/mobile_mcp/appium all refused in ≈1 s with exit 75 and their command never ran, acquired after release; T8 owned forward+daemon+tunnel removed, foreign forward and decoy survived; T9a engine error (unknown device) → full cleanup; T9b server crash mid-session → forward `tcp:8211` removed, device-side server 1→0, foreign forward survived; T9c new session after crash OK (page source 16,713 chars, valid 1080×2160 PNG); T10 9 invalid inputs rejected incl. injection-style serial; T11 protected resources identical before/after (qemu 6328, adb server, 184 packages, 3 engines, backup tar hash, `~/.maestro`, 0 forwards, 0 UiAutomator2 server procs) | `runs/phase0-2026-10-13/runner/run3/` (`results.json`, `00-critical-before.txt`, `99-critical-after.txt`, per-test dirs, `t9c-reconnect.png`), `runs/phase0-2026-10-13/runner/run3-console.txt` | PASS 13/13 | Verified by independent ssh probes, not the runner's own reports |
| EV-038 | 2026-10-13 | 0 | Final state after all runs: no locks, no forwards, no engine/test processes (host and dev VM), no listeners on test ports, qemu pid unchanged, 184 packages (same as before), 3 engines + backup tar + `~/.maestro` present; 33 small run directories remain under `~/.me-runs/` on the host (640 KB) | terminal check recorded in this row; `runs/phase0-2026-10-13/runner/run3/99-critical-after.txt` | PASS | Observed directly |
| EV-039 | 2026-10-14 | 0 | Acceptance-review evidence audit: all 38 EV rows present; 64 cited files found; 12 flagged "missing" were bare filenames (verified present in the follow-up: lifecycle files, run3 files, `phase0-tools/*.py`); 66 PNG files all decode (sizes 1080×2160 and 512×1024); 6 rows are terminal/pasted-only (EV-001–005, 007; OBS-018) | `runs/phase0-2026-10-13/review/01-evidence-existence-audit.txt`, `runs/phase0-2026-10-13/review/02-evidence-existence-followup.txt`, `runs/phase0-2026-10-13/review/09-ac03-ac04-ac05-raw-recount.txt` | PASS with noted gaps | Observed directly |
| EV-040 | 2026-10-14 | 0 | Runner SIGKILL ground truth from host-side `pid`/`rc` file timestamps: the remote command lived exactly 11.00 s in all three T6 runs (limit T+5 = 11 s; rc 124 from remote `timeout`); locally observed 12.6/12.7/12.9 s (includes Python+ssh start and 1 s polling); worst-case bound 11 s + 3 s kill grace = 14 s; lock refused others while leased (3/3) and was taken over at 16.9/18.2/18.2 s (lease 16 s) | `runs/phase0-2026-10-13/review/03-deadman-remote-ground-truth.txt`, `runs/phase0-2026-10-13/runner/run1|run2|run3/results.json` | PASS: within bound, NOT immediate | Verified from host timestamps |
| EV-041 | 2026-10-14 | 0 | **Gap demonstrated:** runner SIGKILLed while owning a harmless `sleep` daemon (lease 10 s): daemon still alive at +15 s; new run acquired the lock (`ACQUIRED_AFTER_STALE <old id>`) with the orphan still running; I reaped only that test run id afterwards | `runs/phase0-2026-10-13/review/04-orphan-daemon-after-runner-sigkill.txt` | CONFIRMED LIMITATION (OBS-015) | Observed directly |
| EV-042 | 2026-10-14 | 0 | Exit-code classification: BEFORE fix `exit 124`, `exit 137`, `echo hi; exit 124` were reported `remote_timeout` (0.23–0.31 s elapsed); fix = pure function `classify_exit` + `ambiguous` flag; AFTER: unit table (9 cases) and the same live commands → `nonzero_exit`; regression **run4: 11/11** (T1–T8, T10, T12, T11; T9 skipped to avoid new Appium sessions); previous `me_runner.py` kept | `runs/phase0-2026-10-13/review/05-exit124-before-fix.txt`, `runs/phase0-2026-10-13/review/me_runner.py.before-exitcode-fix`, `runs/phase0-2026-10-13/runner/run4-after-exitcode-fix/`, `runs/phase0-2026-10-13/runner/run4-console.txt`, `runs/phase0-2026-10-13/review/11-code-sha256-current.txt` | PASS | Observed directly |
| EV-043 | 2026-10-14 | 0 | Review checks: competing-run raw results (3 engines refused with `device_busy`, holder cancelled and released, next run OK); cleanup-hook code inspection (no serial-binding check, hook from first udid); T9a/b/c raw numbers; read-only preflight feasibility probe (host foreign-process scan, device-side server count, forwards, locks all clean/possible; momentary manual adb clients NOT detectable); scope-claim grep (no unsupported claims; stale statements found and fixed); read-only state snapshot after host restart (boot_completed=1, Android 10/API 29/x86_64, 184 packages, 3 engines, backup, `~/.maestro`, no locks/forwards) | `runs/phase0-2026-10-13/review/06-lock-and-cleanup-raw-check.txt`, `runs/phase0-2026-10-13/review/07-preflight-feasibility-probe.txt`, `runs/phase0-2026-10-13/review/08-scope-claims-grep.txt`, `runs/phase0-2026-10-13/review/10-state-snapshot-for-review.txt` | PASS (as review checks) | Observed directly |
| EV-044 | 2026-10-14 | 0 | Code changes for OBS-015/OBS-016: `me_runner.py` (flock-serialized lock scripts; heartbeat-renewed 30 s lease; `STALE`/`AMBIGUOUS` acquire results; `reap_stale` + `LOCK_TAKEOVER`; daemon watcher wrapper with lease/max-lifetime limits; persisted cleanup descriptors; `_require_locked`/`DeviceMismatch`; `discover_serial`; device metadata in logs/results; statuses incl. `stale_owner_ambiguous`), `engine_appium.py` (adapter bound to the locked serial, rejects mismatches before any command, persisted device cleanup descriptor; crash hook kills the Appium child), `test_helper_orphan.py` (new), `test_runner_ac01.py` (T13–T16, T18, control-after-every-test). Previous versions preserved; smoke check run before the suite | `runs/phase0-2026-10-13/runner/code-before-obs015-016/` (+`sha256.txt`), `runs/phase0-2026-10-13/runner/run6-obs015-016-final/code-sha256.txt` | Implemented; validated by EV-046 | Observed directly |
| EV-045 | 2026-10-14 | 0 | **run5: 18/19, T14 FAILED** (assertion without message). Diagnosis: after the lease-bound daemon was ended, two run-owned processes were the daemon watcher in its `sleep 3` grace; they vanished by themselves 8 s later and nothing remained after takeover ⇒ test-timing error, not a leak. Preserved with both diagnostics | `runs/phase0-2026-10-13/runner/run5-obs015-016/`, `runs/phase0-2026-10-13/runner/run5-console.txt`, `runs/phase0-2026-10-13/runner/run5-obs015-016/t14-diagnostic-rerun.txt`, `runs/phase0-2026-10-13/runner/run5-obs015-016/t14-owned-leftover-diagnosis.txt` | FAIL preserved; cause confirmed (test) | Observed directly |
| EV-046 | 2026-10-14 | 0 | **run6 (final): 19/19**, ordinary `echo` control command OK after every test. Key results: T6 command bounded (remote gone 12.8 s; limit 11 s), lock refused others while leased, takeover at 37.2 s (lease 30 s); T13 six mismatching targets rejected with 0 remote commands issued, adapter without lock rejected, matching targets accepted, device identity + Android 10/API 29/x86_64 recorded in events and CLI result; T14 daemon alive after runner SIGKILL, daemon process ended 33.0 s and all run-owned processes gone 35.7 s after the kill (bound 41 s), stale lock left then taken over; T15 stale run `…650e9b31`: daemon without layer 1 still alive at takeover time, reaped (found=3, survivors=0), persisted forward REMOVED, device cleanup DONE; unrelated forward, decoy process and a live run B (own lock, own daemon) survived; T16 garbage metadata, foreign-device descriptor, non-allow-listed descriptor (canary file intact) refused, failed reap ⇒ `StaleCleanupFailed` without takeover, retry after clean state succeeded, fresh lock stayed busy; T18 live holder still busy at 44 s (> 30 s lease; heartbeat works); T12 `exit 124`/`exit 137` ⇒ `nonzero_exit`; T7 maestro/mobile_mcp/appium refused; T9a (bad driver) / T9b (Appium killed mid-session: forward removed, UiAutomator2 server 1→0, foreign forward survived) / T9c (fresh session after crash: 16,688-char source, valid PNG) all passed on the current runner; T11 protected snapshot identical (qemu, adb server, 184 packages, 3 engines, backup hash, `~/.maestro`, 0 forwards, 0 UiAutomator2 server procs) | `runs/phase0-2026-10-13/runner/run6-obs015-016-final/` (`results.json`, per-test dirs, `t9c-reconnect.png`, snapshots), `runs/phase0-2026-10-13/runner/run6-console.txt`, `runs/phase0-2026-10-13/runner/run6-obs015-016-final/final-state-check.txt` | PASS 19/19 | Verified by independent ssh probes |
| EV-047 | 2026-10-14 | 0 | BLK-002 resolution basis: the canonical tracker path `/home/kali/Desktop/Mobile Exploration/MOBILE_EXPLORER_PROGRESS.md` and "the existing project root" were stated by the owner in the setup-documentation task and repeated in later task prompts; every file (tracker, `setup/`, `runs/`, `phase0-tools/`) lives under that root and `setup/ENVIRONMENT_CONFIG.yaml` takes the root from configuration/env (no other candidate exists) | owner prompts (this conversation); tracker path | Basis recorded | Owner statements, not a file |
| EV-048 | 2026-10-15 | 1 | Phase 1 start preservation fingerprints: sha256 of 471 files under `phase0-tools/` and `runs/phase0-2026-10-13/`, and of 489 project files, taken before any Phase 1 file existed; compared again by offline test T18 | `runs/phase1-2026-10-15/preservation/phase0-before.txt`, `runs/phase1-2026-10-15/preservation/project-before-phase1.txt` | PASS (T18: identical) | Observed directly |
| EV-049 | 2026-10-15 | 1 | **Offline suite run 1: 17/18, T17 FAILED** (assertion without message). Cause confirmed: test defect (PNG `IEND` offset `[-12:-8]` instead of `[-8:-4]`; the PNG is valid and decodes). Preserved | `runs/phase1-2026-10-15/offline-tests-run1/` | FAIL preserved; cause confirmed (test) | Observed directly (DEC-036) |
| EV-050 | 2026-10-15 | 1 | **Offline suite run 2 (final): 18/18** — structure/SKILL.md; syntax/imports/no hardcoded device or host values; promoted runner+adapter byte-identical to Phase 0 and to the run 6 hash record; configuration validation and precedence; CLI errors and authorization; unavailable runner (exit 69 in ≈0.4 s); device selection logic; adapter identity with a stub scope; promoted lock scripts run locally (acquire/busy/heartbeat/release/stale/takeover/ambiguous); promoted reap + daemon layers run locally (decoys untouched); parser/fingerprint; DFS demo (order differs from BFS, depth 0,1,2,3 before first backtrack, 8 backtracks, skipped destructive/risky/input, no blind retry); budgets/depth; replay recovery and `recovery_failed`; failure reporting and SIGTERM interruption with partial results; run output outside the skill with schemas; Phase 0 fingerprints identical | `runs/phase1-2026-10-15/offline-tests-run2-final/` (`results.json`, `console.txt`, `test-runs/`) | PASS 18/18 | Verified (no device, no host) |
| EV-051 | 2026-10-15 | 1 | Real-host probe while the host was down: ping DOWN, SSH `No route to host` (03:28 and 03:30 EDT); `me.py doctor` against the real alias returned exit 69 `runner_unavailable` with the SSH error attached | `runs/phase1-2026-10-15/real-host-probe/00-host-status.txt`, `runs/phase1-2026-10-15/real-host-probe/01-doctor-real-alias.json` | Behaviour as designed; no host test possible | Observed directly |
| EV-052 | 2026-10-15 | 1 | **First live run** of the skill on `b3nac.injuredandroid` (06:35–06:37 EDT): `doctor` 7/7 pass, `devices`/`select` discovered emulator-5554 (Android 10, API 29, x86_64) at runtime; `explore` depth 2 / 12 taps → exit 3 `partial` (`budget_actions`), 8 states, 7 new states, 5 no-change, 5 backtracks, 4 risky + 4 input skipped, 6 skipped for budget; 8 valid screenshots viewed; host before/after identical except the app left on its Flag Four screen. Findings: `CLEAR FLAGS` on the reached Settings screen not covered by the old pattern; text-less menu items collapsed into one candidate | `runs/phase1-2026-10-15/live-run-injuredandroid/` (run dir `runs/me-20261015T063513-24f8a40e/`) | PASS with findings (fixed, see EV-053) | Observed directly; code used preserved in `code-used-for-live-run/` |
| EV-053 | 2026-10-15 | 1 | Offline suite run 4 after the live-run fixes: **19/19** (new T19 reproduces both findings) | `runs/phase1-2026-10-15/offline-tests-run4-after-live-findings/` | PASS | Verified; fixed code NOT re-run on the device |

| EV-054 | 2026-10-19 | 1 | Owner-confirmed skill-led/runtime DFS; no default exploration caps; combined-field safety correction. Offline attempt 1 20/21 (T20 fake-clock test defect retained); corrected attempt 2 **21/21**; depth 75, states 76, actions 75; zero destructive tap-spy calls; skill validation passed; Phase 0 preservation passes | `runs/phase1-2026-10-19/skill-workflow-034647-78577b/` | Offline PASS; live/Claude invocation/long-session NOT validated | DEC-039/040; IMP-044/045 |
| EV-055 | 2026-10-19 | 1 | C1 port plumbing, C2 daemon lifetime, live-test safety, archived-hierarchy safety tests. Offline attempt 1 26/27 (static check too strict, retained); attempt 2 **27/27**. Host unreachable: online suite and 19 regressions NOT RUN | `runs/phase1-2026-10-19/validation-052405-381fd4/` | Offline PASS; live/regression NOT RUN | DEC-041; IMP-046 |
| EV-056 | 2026-10-19 | 1 | Host validation: online-1 8/9 (O8 test-sequence defect, retained), online-2 **9/9**; regression-1 18/19 (T9a), regression-2 19/19, isolated T9a 3/10 transient owned process cleared in ~1.3 s; offline-3 27/27; protected resources intact | `runs/phase1-2026-10-19/validation-052405-381fd4/` | Emulator suite PASS; regressions NOT clean (T9a; OBS-031, first written as OBS-017 in error, see DEC-043) | DEC-042; IMP-047 |
| EV-057 | 2026-10-19 | 1 | T9a diagnosis and fix, toggle policy, preference probe, interruption accounting, lifetime docs; offline 30/30 (offline-F-final); online-3 9/10 (O4 network drop), online-4 9/10 (O9 verdict definition), **online-5 10/10**; regression-3 **19/19**; diagnostic after fix 20/20 clean; skill-led run 3: 12 states/20 taps; protected resources intact | `runs/phase1-2026-10-19/validation-064613-fe341e/` | Emulator suite PASS on final code; regressions PASS; long-session NOT validated | DEC-043–DEC-048; IMP-048–IMP-051 |
| EV-058 | 2026-10-20 | 1 | Phase 1 closure verification (read-only, no live rerun): current source hashes match those recorded with online-5 and regression-3; nothing modified after the last offline run; Phase 0 474 files identical; recorded results re-derived (offline 30/30, online 10/10, regressions 19/19, T9a follow-up 20/20 clean, interruption counts consistent, skill-led 12 states/20 taps); no discrepancy | `runs/phase1-2026-10-20/closure-verification-084313/verification.txt` | PASS | DEC-049; IMP-052 |
| EV-059 | 2026-10-21 | 2 | Phase 2 development evidence: offline 17/17, mutation check 5/5, live stage A and B (reset/restore x2, clean reinstall with uid change 10150->10155 and verified restore, independent digest equal to the original backup), Phase 1 regression (offline 30/30, online 10/10), protected resources unchanged; keystore master key lost at pm clear (decryption failure of the restored file was then INFERRED; observed in the follow-up, EV-060) | `runs/dev/phase2-20261021-033553/` | Live PASS; app-level keystore-bound data NOT restorable | DEC-052..054; IMP-054..056 |
| EV-060 | 2026-10-21 | 2 | Phase 2 follow-up: acknowledgment gate and restore reporting (offline 22/22, 5/5 mutants caught), skill format aligned (CommunityTools linter 0 violations vs baseline 4; 27/27 flags, 12/12 examples), observed-vs-inferred review, static APK analysis, scoped live probes: AEADBadTagException observed on FlagsOverview, encrypted.xml rewritten by the app, new keystore entry; Phase 1 offline 30/30; protected resources unchanged | `runs/dev/phase2-followup-20261021-050020/` | PASS (offline); decryption failure OBSERVED; application-level recovery not possible with the available backups (no other method evaluated) | DEC-055..057; IMP-057..059 |
| EV-061 | 2026-10-21 | 2 | Phase 2 closure audit (read-only): code vs tested hashes (10/10 and 14/14), 23-row requirement table, real-CLI proof that the acknowledgment gates refuse before mutation (6 cases exit 64, 0 run directories), restore-report samples, format audit 35/35 and CommunityTools linter 0, read-only host state, limitations L1-L10 | `runs/dev/phase2-closure-audit-20261021-060817/` | PASS; no acceptance blocker | DEC-058; IMP-060 |
| EV-062 | 2026-10-21 | 2 | L8 correction (`status --backup` reports `file_comparison` match/different/unverified, never a restoration) and Phase 2 closure: Phase 2 offline 23/23 (new P23, 4/4 mutants caught), Phase 1 offline 30/30, format audit 35/35 and CommunityTools linter 0, read-only live status shows `file_comparison: different` with no restoration wording; integrity checks clean | `runs/dev/phase2-closure-20261021-062453/` | PASS | DEC-059..061; IMP-061, IMP-062 |
| EV-063 | 2026-10-21 | 3 | Phase 3 state discovery (IN_PROGRESS): offline 15/15 (labelled pairs 29, 0 false merges/splits, 1 reported misclassification; mutants 5/5), Phase 1 offline 30/30, Phase 2 offline 23/23, linter 0, audit 37/37; live observe stages L0–L6 on InjuredAndroid (recaptures, controlled scroll, menu overlay, Settings/Flags Overview viewing, keyboard focus, 3× transition repeat, relaunch/restart equivalence); Phase 1 online regression 10/10 with the recorder active; 144 live evidence files, 0 hash mismatches; no app-side storage change observed | `runs/dev/phase3-20261021-063550/` (`RESULTS_SUMMARY.md`) | PASS (owner review pending) | DEC-062; IMP-063 |
| EV-064 | 2026-10-22 | 3 | Phase 3 follow-up correction (still IN_PROGRESS): `me.fp/3` (missing metadata compared on available fields with qualified/unknown results; gesture history excluded; overlay signals/confidence; two-source keyboard; stricter scroll approximation). Offline: follow-up 10/10, Phase 3 15/15, Phase 1 30/30, Phase 2 23/23, linter 0, audit 37/37; labelled pairs 29+29, 0 false merges/splits; live observe stages and Phase 1 online rerun 10/10 (first run interrupted by a link drop, stale lock of the test run released by exact run id, evidence kept); no app-side change; 132 live evidence files 0 mismatches | `runs/dev/phase3-followup-20261021-084512/` (`RESULTS_SUMMARY.md`) | PASS with disclosed gaps (owner review pending) | DEC-063; IMP-064 |
| EV-065 | 2026-10-22 | 3 | Phase 3 fixture validation (still IN_PROGRESS): minimal fixture `me.fixture.statelab` built, manifest inspected, installed fresh (4/4 checks, owner-approved) and left installed; live `observe` on real dialog (strong), bottom sheet (weak, framework dialog), counters (content-only, values kept), scroll equivalence independent of gesture history and counters, keyboard two sources; 23/23 expectations met; `differs_in` and effectiveness fix; Phase 1 online 10/10, offline 15+11+23+30, linter 0, audit 37/37; 234 live evidence files 0 mismatches; InjuredAndroid unchanged | `runs/dev/phase3-fixture-20261022-023106/` (`RESULTS_SUMMARY.md`) | PASS with disclosed gaps (owner review pending) | DEC-064; IMP-065 |
| EV-066 | 2026-10-22 | 3 / 4 prep | Phase 3 closure integrity (fixture evidence hashes and code identical to the final tested code; no rerun, by instruction) and read-only discovery of the new test target `com.wdiodemoapp` (single candidate, 2.2.0 (21), launcher `.MainActivity`, uid 10150; not launched or touched) | `runs/dev/phase3-closure-20261022-wdio/` | PASS | DEC-065, DEC-066; IMP-066 |

Earlier user-reported observations (SSH works, KVM usable, 3 AVDs, `emulator-5554`) have **no evidence files** and are intentionally not registered as evidence.

---

## H. Blocker Register

| Blocker ID | Description | Affected phase | Impact | Required resolution | Status |
|---|---|---|---|---|---|
| BLK-001 | Agent session could not authenticate: key passphrase-protected, agent had no identities (EV-001, EV-005). | 0 | Blocked agent remote checks | User ran `ssh-add`; agent session verified (EV-007). Note: must be repeated after reboot/logout. | RESOLVED 2026-10-13 |
| BLK-002 | Project root/tracker location not confirmed by owner (task-named path did not exist) | All | Low | Confirmed by the owner's own task prompts (EV-047): root = `/home/kali/Desktop/Mobile Exploration`, tracker = `MOBILE_EXPLORER_PROGRESS.md` there. RESOLVED 2026-10-14 | RESOLVED |


---

## I. Change Log

| Timestamp | Phase | Change | Files changed | Validation performed | Result | Remaining work |
|---|---|---|---|---|---|---|
| 2026-10-13T03:18-04:00 | 0 (tracker init) | Created tracker with all 20 phases, ADRs, registers, handoff. No prior tracker or ME files found; nothing to preserve beyond user-reported facts. | `MOBILE_EXPLORER_PROGRESS.md` (new) | Workspace inspection; one SSH check (EV-001) and local SSH config check (EV-002) | SSH check failed (BLK-001); tracker content is plan only | All of Phase 0 acceptance criteria |
| 2026-10-13 (later) | 0 | Corrected SSH status after user diagnostics: SSH works from user terminal; initial failure was agent-session auth (passphrase-protected key, empty agent). Added EV-003–005; rewrote BLK-001. | `MOBILE_EXPLORER_PROGRESS.md` | User-run `ssh -v` and exit-status test; agent-side `ssh-add -l` and passphrase check | SSH verified for user, not for agent | Agent auth, then rest of Phase 0 |
| 2026-10-13 (later) | 0 | BLK-001 resolved; host inventory run and archived; OBS-001 (AVD name mismatch) recorded; tasks 0.1–0.4 updated | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/device/host-inventory.txt` | Agent-session SSH test; inventory command | Passed; boot readiness still unverified | Tasks 0.5–0.14 |
| 2026-10-13 (session 3) | 0 | Validated tools/versions, emulator identity and boot readiness, screenshot transfer, stderr separation, SSH-client timeout; resolved OBS-001; added D-001. No APK installed, no emulator touched. | `MOBILE_EXPLORER_PROGRESS.md`; evidence under `runs/phase0-2026-10-13/` | Commands listed in EV-008–EV-013; image decoded and viewed | Passed within stated limits | Tasks 0.8–0.14; AC-0.1 runner-level timeout and repeatability |
| 2026-10-13 (session 4) | 0 (documentation) | Created `setup/` documentation system (12 files); added ADR-ME-009…012; resolved D-001 via ADR-ME-010. No Phase 0 status change. | `setup/**` (new), `MOBILE_EXPLORER_PROGRESS.md` | Read-only inspection of dev VM and host; `ENVIRONMENT_CONFIG.yaml` parsed with PyYAML 6.0.3; relative links checked (0 broken); secret-pattern grep (none); emulator and adb device confirmed still up after inspection | Documentation validated only as stated; installation guide untested on a clean machine | Tasks 0.8–0.14, AC-0.1 runner-level items |
| 2026-10-13 (session 5) | 0 (decisions/roadmap) | Reconciled ADR-ME-009 into its final form ("Environment-Independent Android Device Support", 10 requirements; LOCKED) and restated ADR-ME-010; added portability requirements (3a) to Phases 0, 1, 2, 3, 4, 16, 19; added APK-test safety constraints; updated handoff. No status changes. | `MOBILE_EXPLORER_PROGRESS.md`, `setup/DECISIONS.md`, `setup/CHANGELOG.md` | Documentation edit only; re-read tracker for 20 phases and ID uniqueness | Done as stated; nothing executed on devices | Obtain authorized APK; tasks 0.8–0.14 |
| 2026-10-13 (session 6) | 0 | Searched for candidate APKs (read-only), recorded EV-014. No metadata inspection, no device changes. | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/apk/*` | `find`, `sha256sum` over listed dirs | 12 candidate entries, none confirmed authorized | Owner to identify the authorized APK |
| 2026-10-13 (session 7) | 0 | Non-invasive inspection of `noor_academy.apk` and read-only emulator package inventory; discovered the package is already installed (identical build) ; recorded EV-015–EV-018, OBS-002, D-002. Preserved one invalid script attempt (EV-016). No install/launch/stop/clear/uninstall, no emulator change. | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/apk/*`, `setup/*` | `aapt`, `apksigner`, `sha256sum`, `adb get-state/getprop/pm list/pm path/dumpsys package/settings get/df/pull`, `ps`, `ss` — all read-only | Metadata PASS; collision FOUND; interference unclear | Owner decision D-002 |
| 2026-10-13 (session 8) | 0 | Owner approved option B. Inspected `SCA_Droid` APK and ran install → launch → force-stop → relaunch → pm clear → relaunch → reinstall → 2 repeat cycles on `com.intoxalock.servicecenterbeta` only; verified no change to other packages; updated tasks 0.8–0.12, AC-0.4; recorded EV-019–EV-021, TS-009. Owner then asked to stop using this app and supply another APK. | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/lifecycle/*`, `setup/*` | adb install/launch/stop/clear/reinstall with verification, screenshots, snapshots | Lifecycle PASS for one APK; clear effect unproven; repeatability limited | UI engine comparison (0.13–0.14); another APK as owner indicated; AC-0.1 runner-level items |
| 2026-10-13 (session 9) | 0 | Compared the two offered APKs read-only; selected `InjuredAndroid.apk`; recorded EV-022 and the selection note. No device operation. | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/apk/*`, `setup/TROUBLESHOOTING.md` | read-only adb/aapt/apksigner/sha256sum | Both already installed; selection made | Owner direction on next Phase 0 step |
| 2026-10-13 (session 10) | 0 | Owner authorized InjuredAndroid testing and engine work. Inspected both machines and checked active use; installed Appium 3.8.0 + uiautomator2 8.7.0, Maestro 2.11.0 and Mobile MCP 1.0.10 into isolated `~/me-engines/` on the host; ran S1–S8×3 for each engine (24/24 each; Maestro attempt 1 15/24 due to my flow bug); `pm clear` on `b3nac.injuredandroid` only, proven by file listing; resolved a UiAutomation conflict; cleaned up; documented footprint; proposed ADR-ME-014. | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/engines/**`, `runs/phase0-2026-10-13/reset/**`, `setup/**` | See EV-023–EV-032 | Comparison data complete; engine not yet selected by owner | Owner decision on ADR-ME-014; runner-level timeout/cleanup; decide on residue removal |
| 2026-10-13 (session 11) | 0 (documentation) | Recorded owner's engine strategy: ADR-ME-014 → LOCKED (Appium + UiAutomator2 primary); added ADR-ME-015 (retain all engines, adapter separation, exclusive device-scoped sessions, later 3-engine skill-integration comparison, separate evidence, protected residue); added engine-strategy notes (3b) to Phases 1, 4, 16, 18, 19; AC-0.6 now met. Phase 0 stays IN_PROGRESS. | `MOBILE_EXPLORER_PROGRESS.md`, `setup/*` | Documentation edits only; YAML parsed; links checked; read-only host/device state check | Done; no engine/package/backup/emulator change | Phase 0 AC-0.1 runner-level timeout/cleanup; remaining acceptance review |
| 2026-10-13 (session 12) | 0 | AC-0.1: inspected (no runner existed), proposed smallest change, implemented `phase0-tools/me_runner.py` + `engine_appium.py` + `test_runner_ac01.py`; run1 12/13 (leaked UiAutomator2 forward), fixed; run2 13/13 with two flaws found on review (doubled stdout, misleading exit_code), fixed; device-side server residue found by probe, hook added; run3 13/13; negative control and 5× repeat. Recorded ADR-ME-016, EV-033–EV-038, TS-015–TS-018, OBS-009–OBS-014. | `phase0-tools/*`, `MOBILE_EXPLORER_PROGRESS.md`, `setup/*`, `runs/phase0-2026-10-13/runner/**` | See EV-033–EV-038 | AC-0.1 met within stated scope | Owner's Phase 0 final acceptance review |
| 2026-10-14 (session 13) | 0 (documentation) | Owner clarification: the host-side script that boots the emulator has no relation to ME, and an earlier tool association was only history of how the emulator was configured. Removed that tool from the plan, tracker, setup docs, config and test code; the emulator remains protected simply because it is the only one available (ADR-ME-010 reworded). Withdrew the earlier inference in OBS-002. Renamed two of my own evidence files in `runs/phase0-2026-10-13/lifecycle/` (pid snapshots). Raw captured tool output under `runs/` was NOT rewritten. No status changes. | `MOBILE_EXPLORER_PROGRESS.md`, `setup/*`, `phase0-tools/test_runner_ac01.py` | Search of tracker, `setup/`, `phase0-tools/` for the old term (none left); YAML parsed; links checked; test file syntax checked (not re-run) | Done as stated | Phase 0 final acceptance review |
| 2026-10-14 (session 14) | 0 (evidence fix) | Owner could not find InjuredAndroid screenshots/results. Found that EV-030's screenshot `11-after-clear-relaunch.png` had been saved to `runs/reset/` (my script's path error) instead of `runs/phase0-2026-10-13/reset/`; moved it to the path the tracker already records, verified valid PNG 1080×2160 showing the app's main screen. No other evidence missing: engine screenshots, results JSON, `pm clear` listings and runner results were all present. | `runs/phase0-2026-10-13/reset/11-after-clear-relaunch.png` | file listing, PNG decode, image viewed | Fixed | Phase 0 final acceptance review |
| 2026-10-14 (session 15) | 0 (acceptance review) | Final acceptance review of AC-0.1…AC-0.6 (Section K): evidence audit (EV-039), SIGKILL ground truth (EV-040), orphan-daemon gap reproduced (EV-041), exit-124 misclassification reproduced and fixed with `classify_exit` + run4 11/11 (EV-042), lock/cleanup/preflight/scope checks (EV-043); corrected stale statements; added OBS-015…019, L-1…L-12. No status change. | `phase0-tools/me_runner.py`, `phase0-tools/test_runner_ac01.py` (T12 added), `MOBILE_EXPLORER_PROGRESS.md`, `setup/*`, `runs/phase0-2026-10-13/review/*`, `runs/phase0-2026-10-13/runner/run4-*` | see EV-039–EV-043 | Recommendations recorded; one isolated code fix | Owner disposition of Phase 0 |
| 2026-10-14 (session 16) | 0 | Implemented OBS-015 (three-layer daemon control, heartbeat lease, reap-before-takeover, persisted descriptors, fail closed) and OBS-016 (adapter bound to locked serial, mismatch rejection, device metadata); regression run5 18/19 (T14 test-timing failure, diagnosed) then run6 19/19; resolved BLK-002; recorded EV-044–EV-047, OBS-020/021, K.1. No status change. | `phase0-tools/*` (+ new `test_helper_orphan.py`), `MOBILE_EXPLORER_PROGRESS.md`, `setup/*`, `runs/phase0-2026-10-13/runner/run5*`, `runs/phase0-2026-10-13/runner/run6*`, `runs/phase0-2026-10-13/runner/code-before-obs015-016/` | See EV-044–EV-046 | Both observations resolved within OBS-020 limits | Owner disposition of Phase 0 |
| 2026-10-14 (session 17) | 0 | **Phase 0 closed: status COMPLETE** on the owner's explicit decision. Recorded final dispositions (AC-0.1…0.6), run1–run6 results (run5 18/19 failure preserved; run6 19/19), OBS-015/OBS-016 resolved within limits, BLK-002 resolved (EV-047), accepted limitations L-A…L-E plus carried-forward limitations (Section L). Updated overview, roadmap row, Phase 0 section, K header. No code, engines, helper packages, backups, `~/.maestro`, emulator or evidence modified. Phase 1 NOT started. | `MOBILE_EXPLORER_PROGRESS.md`, `setup/CHANGELOG.md` | Read-only: results recomputed from each run's `results.json`; evidence directories confirmed present | Closure recorded | Awaiting owner instruction |
| 2026-10-15 (session 18) | 1 | Phase 1 started on the owner's instruction: Phase 1 set `IN_PROGRESS`; Phase 0 evidence/code fingerprinted for preservation (`runs/phase1-2026-10-15/preservation/`). | `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase1-2026-10-15/preservation/*` | read-only fingerprinting (471 Phase 0 files; 489 project files) | Done | Implement the skill |
| 2026-10-15 (session 19) | 1 | Implemented the minimal skill (`mobile-explorer/`: SKILL.md, 3 reference files, 9 scripts incl. promoted runner/adapter byte-identical), offline suite 18/18 (run 1 17/18 preserved), prepared host-dependent tests, recorded DEC-029–DEC-037, IMP-032–IMP-039+, ADR-ME-017 (proposed). Host unreachable; no device test run. Phase 1 stays IN_PROGRESS. | `mobile-explorer/**`, `tests/phase1/**`, `runs/phase1-2026-10-15/**`, `MOBILE_EXPLORER_PROGRESS.md`, `setup/*` | see EV-048–EV-051 | Offline PASS; host-dependent NOT RUN | Run host tests; owner review |
| 2026-10-15 (session 20) | 1 | Host reachable again; ran the skill live on `b3nac.injuredandroid` (EV-052), found and fixed two defects (clear-pattern, text-less labels; DEC-038, IMP-043), offline suite 19/19 (EV-053). Phase 1 stays IN_PROGRESS. | `mobile-explorer/scripts/me_engine.py`, `me_explorer.py`, `SKILL.md`, reference, `tests/phase1/test_skill_offline.py`, tracker, logs, `runs/phase1-2026-10-15/live-run-injuredandroid/`, `runs/phase1-2026-10-15/offline-tests-run4-after-live-findings/` | live run + offline suite | live PASS with findings; remaining host tests pending | Remaining host tests; owner review |
| 2026-10-20 | 1 / 2 (prep) | Phase 1 closed on the owner's approval after read-only verification of source against evidence; ADR-ME-017 accepted (amended: REAP), ADR-ME-018 recorded; Phase 2 scope and authorizations prepared (nothing executed) | `MOBILE_EXPLORER_PROGRESS.md`, `Decision.md`, `Implementation_log.md`, `setup/*`, `runs/phase1-2026-10-20/closure-verification-084313/verification.txt` | hash/result verification (EV-058); no live rerun | Phase 1 COMPLETE | Owner authorizations for Phase 2 |
| 2026-10-21 | 2 | Phase 2 started on the owner's authorization; lifecycle commands implemented, tested offline and validated live on InjuredAndroid (backup, reset, restore, clean reinstall, restore); Phase 1 regression checked; records and setup docs updated | `mobile-explorer/` (me_lifecycle.py, me.py, me_run.py, SKILL.md, reference/lifecycle.md, interfaces.md), `tests/phase2/`, `tests/phase1/test_skill_offline.py`, `setup/*`, `Decision.md`, `Implementation_log.md`, `runs/dev/phase2-20261021-033553/` | EV-059 | Phase 2 IN_PROGRESS, acceptance demonstrated | Owner closure review |
| 2026-10-21 (follow-up) | 2 | Recovery-limits acknowledgment, restore reporting, keystore honesty, skill format alignment, observed-vs-inferred investigation with scoped live probes, errata (DEC-057) | `mobile-explorer/` (me_lifecycle.py, me.py, SKILL.md, reference/*), `tests/phase2/`, `tests/phase1/test_skill_offline.py`, `setup/*`, `Decision.md`, `Implementation_log.md`, `runs/dev/phase2-followup-20261021-050020/` | EV-060 | Phase 2 IN_PROGRESS; no acceptance blocker | Owner closure review |
| 2026-10-21 (closure audit) | 2 | Final closure audit (read-only): requirement table, gate and report verification, format checks, limitations L1-L10, wording errata (DEC-058) | `runs/dev/phase2-closure-audit-20261021-060817/`, `MOBILE_EXPLORER_PROGRESS.md`, `Decision.md`, `Implementation_log.md`, `setup/CHANGELOG.md`, `mobile-explorer/reference/lifecycle.md` (one sentence) | EV-061 | Phase 2 IN_PROGRESS; no acceptance blocker | Owner closure decision |
| 2026-10-21 (closure) | 2 / 3 (prep) | L8 fixed (`status --backup` reports a file comparison); Phase 2 closed COMPLETE on the owner's approval (L1-L7, L9, L10 accepted); ADR-ME-019/020 accepted; Phase 3 scope proposal prepared (nothing implemented) | `mobile-explorer/scripts/me_lifecycle.py`, `me.py`, `reference/lifecycle.md`, `tests/phase2/`, `setup/*`, `Decision.md`, `Implementation_log.md`, `runs/dev/phase2-closure-20261021-062453/` | EV-062 | Phase 2 COMPLETE | Owner decisions D1-D6 for Phase 3 |
| 2026-10-21 (Phase 3) | 3 | Phase 3 started (DEC-062): state model v2 (`me_state.py`, `me_capture.py`, `me_observe.py`), engine additions, `observe` and `compare-states`, explorer recorder hook, `reference/state-discovery.md`, `tests/phase3/`; live checks D1–D4 | `mobile-explorer/scripts/{me_state,me_capture,me_observe,me_engine,me_explorer,me_sim,ui_appium,me}.py`, `mobile-explorer/SKILL.md`, `reference/*`, `tests/phase1/test_skill_offline.py` (file lists), `tests/phase3/`, `setup/PHASE3_SCOPE.md`, `runs/dev/phase3-20261021-063550/` | EV-063 | Phase 3 IN_PROGRESS | Owner reviews the acceptance evidence |
| 2026-10-22 (Phase 3 follow-up) | 3 | Follow-up correction of the state-discovery limitations (DEC-063): `me.fp/3`, qualified/unknown classification, gesture history excluded, overlay confidence, two-source keyboard, Phase 4 consumption guidance | `mobile-explorer/scripts/{me_state,me_capture,me_observe,me_sim,ui_appium}.py`, `reference/state-discovery.md`, `tests/phase3/`, `setup/PHASE3_SCOPE.md`, `runs/dev/phase3-followup-20261021-084512/` | EV-064 | Phase 3 IN_PROGRESS | Owner reviews; decision on the live fixture |
| 2026-10-22 (fixture) | 3 | Fixture app built, inspected, installed and observed; classification output gains `differs_in`; observe effectiveness follows the viewport (DEC-064) | `mobile-explorer/scripts/{me_state,me_observe}.py`, `reference/state-discovery.md`, `tests/phase3/test_followup_offline.py`, `runs/dev/phase3-fixture-20261022-023106/` | EV-065 | Phase 3 IN_PROGRESS | Owner reviews the fixture results |
| 2026-10-22 (Phase 3 closure) | 3 / 4 prep | Phase 3 closed COMPLETE on the owner's approval (DEC-065); wdiodemoapp recorded as the project test target (`setup/TEST_TARGET.md`, `setup/test-target.env`); Phase 4 scope proposal prepared (DEC-066, `setup/PHASE4_SCOPE.md`, nothing implemented) | `MOBILE_EXPLORER_PROGRESS.md`, `setup/{TEST_TARGET.md,test-target.env,PHASE4_SCOPE.md,CHANGELOG.md}`, `Decision.md`, `Implementation_log.md`, `runs/dev/phase3-closure-20261022-wdio/` | EV-066 | Phase 3 COMPLETE | Owner reviews the Phase 4 scope |

---

## J. Next Session / Next Agent Handoff

- Current phase: none active. Phases 0, 1, 2 and 3 COMPLETE (Section O for Phase 3). Phase 4 NOT_STARTED: do not implement it before the owner answers `setup/PHASE4_SCOPE.md` section 8 and authorizes section 6. Test target: `com.wdiodemoapp` 2.2.0 (`setup/TEST_TARGET.md`; UI not yet inspected; existing live suites must not be run against it before adaptation; no clear data/install/uninstall/reinstall). InjuredAndroid and `me.fixture.statelab` stay installed and untouched.
- Phase 2 closure: Section N.1; accepted limitations L1-L7, L9, L10; L8 fixed. Evidence: `runs/dev/phase2-20261021-033553/`, `runs/dev/phase2-followup-20261021-050020/`, `runs/dev/phase2-closure-audit-20261021-060817/`, `runs/dev/phase2-closure-20261021-062453/`.
- InjuredAndroid now: installed 1.0.9 (17), uid 10155, stopped; all original data files match backup-1 except `encrypted.xml`, which the app rewrote after the old keystore key was lost; a new keystore entry exists. Original encrypted contents and flag progress are unknown. The available backups hold the encrypted bytes, not the key; other recovery methods were not evaluated.
- Lifecycle: reset and clean reinstall need `--authorize <command>:<package>` and `--acknowledge-recovery-limits <operation>:<package>`; `status --backup` reports a `file_comparison`, a restore reports file and application-state restoration separately; the host Wi-Fi link is unstable; ME cannot scroll (OBS-036).
- Preserve engines, backups (including `~/me-engines/backup/injuredandroid-data-before-clear.tar`), emulator, Phase 0/1/2 evidence.

---

## K. Phase 0 Acceptance Review (2026-10-14) — recommendations; SUPERSEDED BY SECTION L (Phase 0 closed 2026-10-14)

Method: read the tracker; audited every EV row's files (EV-039); recomputed pass counts from raw JSON; re-timed SIGKILL behaviour from host-side timestamps; reproduced two gaps; fixed one isolated classification bug; re-ran the non-Appium regression (run4). Directly demonstrated = observed in archived raw output; documented = decision/assumption only.

### Criterion-by-criterion
| AC | Requirement | Tracker status before review | Evidence | Directly demonstrated | Documented/assumed only | Recommendation |
|---|---|---|---|---|---|---|
| AC-0.1 | Remote execution path works reliably | "Met within Phase 0 scope" | EV-006, 012, 013, 033–038, 040–043 | SSH + stdout/stderr/exit separation; runner timeout kills REMOTE tree incl. `setsid` escapee (T2, 5× repeat, negative control); cancel; ssh-client kill; SIGKILL: command bounded at exactly 11.00 s remote, lock lease takeover; exclusive lock; owned-resource cleanup; engine crash + Appium reconnect; input validation; exit-124 fix (run4) | ssh reliability over long periods; lock beyond ME runs | **PASS WITH ACCEPTED LIMITATIONS** (L-1…L-6) |
| AC-0.2 | Emulator boot readiness verified | "Verified for emulator-5554" | EV-009, 011, 043 (snapshot) | `sys.boot_completed=1`, `bootanim=stopped`, launcher screenshot; re-checked after a host restart (2026-10-14) | a boot-wait/polling procedure; any boot (we never booted an emulator, by decision) | **PASS WITH ACCEPTED LIMITATIONS** (L-7) |
| AC-0.3 | Valid screenshot captured and inspected from Kali VM | "Verified for one capture" | EV-011, 021, 026–028, 030, 037, 039 | 66 PNGs decode; viewed samples show real app/launcher screens; capture via `adb exec-out screencap -p` over SSH | large-file/other transfer methods | **PASS** |
| AC-0.4 | APK install, launch, force-stop, restart, reset tested | "Verified for one APK … manual adb" | EV-019–EV-021, EV-030 | `com.intoxalock…`: install `Success` (+1 package, nothing else changed), 5 cold launches, force-stop (pid gone), `pm clear` `Success`, `install -r` `Success`; `b3nac.injuredandroid`: `pm clear` 22 files → 0, package stays, relaunch OK | runner-driven lifecycle (Phase 2) | **PASS WITH ACCEPTED LIMITATIONS** (L-8, L-9) |
| AC-0.5 | Engine candidates compared with repeatable tests | "Verified within scope" | EV-026–029, 031, 039 | Recount from raw: Appium 24/24, Mobile MCP 24/24, Maestro 24/24 (attempt 1: 15/24, bug preserved); 3 repetitions each; screenshots | equivalence of the three harnesses; latency comparability | **PASS WITH ACCEPTED LIMITATIONS** (L-10, L-11) |
| AC-0.6 | Selected engine and rationale documented | "Met" | ADR-ME-014 (LOCKED, owner-confirmed), `setup/DECISIONS.md`, EV-029 | n/a (decision record) | One rationale clause about Maestro is not evidence-backed (OBS-019) | **PASS** (recommend rewording that clause when the owner next amends ADR-ME-014) |

### Particular issues
- **A. SIGKILL:** ground truth (EV-040): remote command ended exactly at the T+5 dead-man limit (11.00 s, rc 124) in 3/3 runs; local observations 12.6–12.9 s; worst-case documented bound 14 s ⇒ within bound. **Not immediate**: the command keeps running until the limit. Lock lease T+10 = 16 s: others refused while leased (3/3), takeover at 16.9–18.2 s. **New gap (EV-041, OBS-015):** run-owned DAEMONS are not bounded and are not reaped on stale takeover.
- **B. Device lock:** competing-run test verified from raw results (EV-043): maestro, mobile_mcp and a second appium run are each refused (`device_busy`, exit 75, command never ran), the refused runs never release the holder's lock, holder released on SIGTERM, next run acquired. Cleanup paths covered: normal, timeout, SIGTERM/SIGINT, ssh disconnect, engine failure/crash (T2–T5, T9). **The lock is advisory: it does not coordinate with manual ADB/Appium clients or any non-ME tool.** **Recommendation: yes — add a read-only preflight before every session** (feasibility shown in `07-…`): refuse or warn on foreign (non-`ME_RUN_ID`) `appium`/`mobilecli`/`maestro`/`uiautomator` host processes, device-side `io.appium.uiautomator2.server` already running, unexpected forwards, and unreaped previous ME runs; manual one-off adb clients cannot be detected and remain a documented risk.
- **C. UiAutomator2 cleanup:** verified: 1 server process during the session → 0 after cleanup, system-port forward removed, foreign forward survived (T9b), and a fresh session after the crash returned a 16,713-char page source and a valid PNG (T9c). **Scope is device- and package-scoped under the lock, not run-owned**, and the adapter is not bound to the locked serial (OBS-016). Acceptable only while the lock is held and exclusive; fix before Phase 1 reuses it.
- **D. Exit-code classification:** reproduced (EV-042): a command exiting 124/137 within 0.3 s was reported `remote_timeout`. Fix implemented (isolated, pure function, no launcher change): exit 124/137 **before the remote limit is provably the command's own status** ⇒ `nonzero_exit`; at/after the limit ⇒ explicit `remote_timeout_ambiguous` with `ambiguous: true`, never silently a timeout. Because the runner's own timeout fires before the remote limit, the ambiguous branch is reachable only if local enforcement fails. If an unambiguous answer is ever needed: have the launcher write a flag file when it kills on timeout (not implemented).
- **E. Scope (grep `08-…`):** every positive claim is limited to **one app (InjuredAndroid; lifecycle also on one other APK), one device (`emulator-5554`, Android 10/API 29/x86_64), one host, one adapter (Appium)**. No fresh-install claim for InjuredAndroid (pre-installed); fresh install demonstrated only for `com.intoxalock.servicecenterbeta`. No real network-drop, long-session, cross-host, physical-device or clean-machine claims — all recorded as not validated. Stale contradicting statements found and corrected (ARCHITECTURE §§2/7/11, INVENTORY, CONFIG, Phase 0 items 8–10).

### Evidence gaps and contradictions found
1. EV-001…005, 007: terminal/pasted-only (OBS-018). 2. `test_runner_ac01.py` hash differs from run3's record (OBS-017); run4 re-validates the current runner (T9 not re-run). 3. Raw lifecycle log contains a false "pids CHANGED" line (TS-009; explained, not rewritten). 4. T9a registered its hook/forward for a fake serial (OBS-016). 5. Dead-man timing in earlier text (12.6 s vs 11 s) was a local measurement; host ground truth is 11.00 s (EV-040). 6. The ADR-ME-014 Maestro clause (OBS-019). 7. Stale docs (fixed).

### Accepted limitations proposed for the owner (L-n) and deferred tests
- L-1 SIGKILL bounds remote COMMANDS (not instantly); L-2 daemons orphaned after runner SIGKILL (OBS-015); L-3 advisory lock, no foreign-client detection (OBS-009); L-4 `ssh-add` passphrase step after every restart (TS-001); L-5 only an ssh-client kill simulated a disconnect, no real network drop/long session; L-6 Linux `/proc` + same-user host assumed; L-7 no boot procedure/cold boot validated; L-8 lifecycle via manual adb, one fresh install (other APK), `pm clear` data-removal proven on InjuredAndroid only; L-9 no uninstall/fresh-install test for InjuredAndroid; L-10 comparison harness asymmetry and non-like-for-like latency (OBS-019); L-11 no system permission dialogs, no agent (Claude Code) integration test; L-12 prototype outside the skill, one adapter, helper packages remain on the shared emulator.
- Deferred (owner to confirm): re-run T9 on the current runner; reap-on-takeover + daemon dead-man; adapter/lock serial binding; preflight; real network-drop and long-session tests; Maestro/Mobile MCP adapters and the three-engine skill comparison (ADR-ME-015); runner-driven lifecycle (Phase 2); clean-machine rebuild; physical device/other Android versions; pruning `~/.me-runs`.

### Blockers and disposition
No open blockers. BLK-002 (project root confirmation) is still open — please confirm. **Closure recommendation:** Phase 0 is ready for your disposition: accept L-1…L-12 (or direct work on OBS-015/016 first, both small). **Phase 0 stays `IN_PROGRESS` until you approve explicitly.** **[Update 2026-10-14: BLK-002 resolved (EV-047); owner approved closure — Section L.]**



### K.1 Addendum — OBS-015 / OBS-016 fixes and regression (2026-10-14) — still RECOMMENDATIONS ONLY
| Requested check | Result | Evidence |
|---|---|---|
| FIX 1 stale daemon cleanup (SIGKILL of owner, harmless daemon) | PASS: lease-bound daemon ended itself 33.0 s after the kill (all owned processes gone 35.7 s; bound 41 s); non-lease daemon reaped by the successor before takeover (found=3, survivors=0) | EV-046 T14, T15 |
| Unrelated processes preserved | PASS: decoy process, unrelated forward, a live second run with its own lock/daemon, emulator/adb processes all survived | EV-046 T15, T11 |
| Fail closed when ownership unclear | PASS: garbage metadata, other-device descriptor, non-allow-listed descriptor (canary intact), failed reap ⇒ no takeover | EV-046 T16 |
| FIX 2 adapter/device binding: matching and mismatching | PASS: 6 mismatching targets rejected with 0 remote commands; matching accepted; adapter without lock rejected | EV-046 T13 |
| Device identity in metadata/logs | PASS: `device_selected` event and result JSON carry serial + discovered release/SDK/ABI/model (runtime discovery, nothing hardcoded) | EV-046 T13, T9c |
| T9 on current runner | PASS: 9a, 9b, 9c | EV-046 |
| Exit-code classification 124/137 | PASS (T12) | EV-046 |
| Cleanup after Appium failure + successful next session | PASS (T9a→T9b→T9c) | EV-046 |
| Competing ME sessions exclusive; live run not mistaken for stale | PASS: T7 three engines refused; T18 live holder still busy after the 30 s lease | EV-046 |
| Ordinary commands after every failure scenario | PASS: control `echo` OK after all 19 tests | EV-046 |
| Previous runs preserved | run1–run4, run5 (18/19, T14 test-timing failure) retained | EV-033–EV-045 |

**Status of the two observations:** OBS-015 and OBS-016 are resolved (limits in OBS-020). **Limitation changes:** L-2 (orphaned daemons) is closed except the residual cases in OBS-020(a)(b); new L-13 = heartbeat lease trade-off (OBS-020(c)); L-1, L-3…L-12 unchanged. **BLK-002 resolved.** Phase 0 stays `IN_PROGRESS`; whether this evidence supports final acceptance is the owner's call after reviewing EV-044–EV-046.



---

## L. Phase 0 Final Acceptance Record (2026-10-14)

**Decision:** Phase 0 — Runtime + UI Engine Validation is `COMPLETE`. The owner gave the closure instruction on 2026-10-14 after reviewing Sections K and K.1 and the run 6 regression evidence; this record is based on that decision. The status was changed by the owner's explicit approval, not self-certified. **Phase 1 has not been started** (no skill created, no runner moved into the skill).

### Final acceptance-criteria dispositions
| AC | Final disposition | Supporting evidence |
|---|---|---|
| AC-0.1 | PASS WITH ACCEPTED LIMITATIONS | EV-033–EV-046 (runs 1–6), EV-040 (SIGKILL ground truth), EV-044–EV-046 |
| AC-0.2 | PASS WITH ACCEPTED LIMITATIONS | EV-009, EV-011, EV-043 |
| AC-0.3 | PASS | EV-011, EV-021, EV-039 (66 PNGs decode) |
| AC-0.4 | PASS WITH ACCEPTED LIMITATIONS | EV-019–EV-021, EV-030 |
| AC-0.5 | PASS WITH ACCEPTED LIMITATIONS | EV-026–EV-029, EV-039 |
| AC-0.6 | PASS | ADR-ME-014 (LOCKED), ADR-ME-015, EV-029 |

### Regression evidence (all runs retained; none deleted or modified)
| Run | Result (from `results.json`) | Notes | Path |
|---|---|---|---|
| run1 | 12/13 — T11 FAILED | leaked UiAutomator2 forward found (EV-033) | `runs/phase0-2026-10-13/runner/run1/` |
| run2 | 13/13 | two result flaws found on review (EV-035) | `runs/phase0-2026-10-13/runner/run2/` |
| run3 | 13/13 | after fix 1 and 2 (EV-037) | `runs/phase0-2026-10-13/runner/run3/` |
| run4 | 11/11 (T9 skipped) | after exit-code classification fix (EV-042) | `runs/phase0-2026-10-13/runner/run4-after-exitcode-fix/` |
| run5 | **18/19 — T14 FAILED** (assertion without message) | test-timing error, diagnosed twice, not a leak (EV-045, TS-021); preserved with `t14-diagnostic-rerun.txt`, `t14-owned-leftover-diagnosis.txt` | `runs/phase0-2026-10-13/runner/run5-obs015-016/` |
| **run6 (final)** | **19/19 passed** (T1–T16, T18, T9a–c, T11; ordinary control command OK after every test; protected snapshot identical) | EV-046 | `runs/phase0-2026-10-13/runner/run6-obs015-016-final/` |
Also retained: `runs/phase0-2026-10-13/runner/extra/`, `runs/phase0-2026-10-13/runner/code-before-obs015-016/`, `runs/phase0-2026-10-13/review/` (review evidence EV-039–EV-043).

### Observation and blocker statuses
- **OBS-015** (stale-run daemons): RESOLVED 2026-10-14 within the limits below (EV-044–EV-046). **OBS-016** (adapter/device identity): RESOLVED 2026-10-14 (EV-044–EV-046). **OBS-010** resolved (EV-042). **BLK-001** resolved. **BLK-002** RESOLVED 2026-10-14, evidence EV-047. No open blockers.

### Accepted limitations (owner-stated; not defects to be hidden)
- **L-A** Escaped daemon child processes (a daemon's own `setsid` grandchildren) may persist until a subsequent run performs stale-run cleanup; nothing reaps them if no later run takes the lock (OBS-020 a, b).
- **L-B** An SSH outage longer than the 30 s lease may cause a live run to be mistaken for stale and cleaned up by a successor (OBS-020 c).
- **L-C** The device lock does not coordinate with manual ADB users or unrelated tools (OBS-009 / L-3).
- **L-D** Untested, and therefore NOT claimed: real network-drop recovery, long sessions, cross-host operation, multiple devices (and physical devices, other Android versions/ABIs), additional engine adapters (Maestro and Mobile MCP adapters), clean-machine rebuild.
- **L-E** The runner is a prototype in `phase0-tools/`, outside the skill; Phase 1 must promote and re-validate it deliberately (3c).
- **Carried forward from Section K (documented, not enumerated in the owner's closure instruction):** L-1 SIGKILL bounds remote commands but is not instant (11.00 s for T=6); L-4 `ssh-add` after every restart; L-6 Linux `/proc` + same-user host assumed; L-7 no boot procedure validated; L-8/L-9 lifecycle by manual adb, one fresh install (other APK), none for InjuredAndroid; L-10/L-11 comparison harness asymmetry, no system permission dialogs, no agent (Claude Code) integration test; L-12 helper packages remain on the shared emulator. These remain limitations of the closed phase.

### Not claimed by this closure
Fresh-install validation of InjuredAndroid; robustness across devices/hosts/Android versions/engines other than Appium; network-failure recovery; long-running stability; an ME skill of any kind.

### Protected resources at closure (unchanged by closure)
Three engines in `~/me-engines/`, the InjuredAndroid backup tarball, `~/.maestro/`, Appium helper packages on the emulator, and the emulator itself (`emulator-5554`, 184 packages).

- **OBS-031 (2026-10-19; first written as OBS-017 in error: OBS-017 is a Phase 0 observation, see DEC-043):** regression T9a intermittent (owned=1 immediately after session exit, clears in about 1.3 s; 3/10 isolated, 1/2 full runs). Promoted runner may return before an owned process has fully exited. Open; owner decision needed. Explorer starts from the current app screen (limitation).

- **Session 2026-10-19 (continuation):** T9a root cause (REAP single scan) fixed in the promoted runner with a retained baseline; toggle policy, honest preference probe, interruption accounting, lifetime documentation, identifier errata (DEC-043); live validation EV-057. Phase 1 remains IN_PROGRESS pending owner review (closed 2026-10-20, Section M).

---

## M. Phase 1 Final Acceptance Record (2026-10-20)

**Decision:** Phase 1 — Build Minimal Mobile Explorer Skill is `COMPLETE` within its demonstrated scope. The owner approved closure on 2026-10-20, explicitly including the corrected promoted runner's REAP implementation (DEC-044, DEC-049). Before recording, the current source was verified against the reviewed evidence `runs/phase1-2026-10-19/validation-064613-fe341e/`; no discrepancy was found (`runs/phase1-2026-10-20/closure-verification-084313/verification.txt`, EV-058). Phase 2 is not started.

### Acceptance-criteria dispositions
The Phase 1 acceptance text (Section E, item 5) is split into numbered criteria for this record.
| AC | Criterion | Disposition | Evidence |
|---|---|---|---|
| AC-1.1 | Minimal skill exists; responsibilities documented; independent of Site Explorer; portable (no hardcoded device/host values) | PASS | offline T1, T2 (`runs/phase1-2026-10-19/validation-064613-fe341e/offline-F-final/results.json`); `mobile-explorer/SKILL.md` |
| AC-1.2 | Execution interface invocable and returns inspectable structured results | PASS | online O1–O5 (`runs/phase1-2026-10-19/validation-064613-fe341e/online-5/out/results.json`); skill-led run 3 `runs/phase1-2026-10-19/validation-064613-fe341e/skill-led-3/runs/me-20261019T084221-9f22751f/` (manifest, traversal, actions, states, hierarchy, 12 real 1080×2160 screenshots) |
| AC-1.3 | Safety: destructive, risky and state-changing controls never tapped; combined text/description/label check | PASS WITH ACCEPTED LIMITATIONS | offline T19, T21, T24–T26, T29 (archived hierarchies + spy engine); live O4/O5/skill-led: no forbidden tap; limitation: toggle detection relies on Android metadata; live scope filtered |
| AC-1.4 | Refusals: missing app, busy device (lock holder untouched) | PASS | online O6 (exit 64), O7 (exit 75) |
| AC-1.5 | Controlled interruption: exit 130, partial evidence readable, consistent counts | PASS | online O8 run `runs/phase1-2026-10-19/validation-064613-fe341e/online-5/out/test-runs/me-20261019T083848-cd87ffd8/`; offline T16, T30 |
| AC-1.6 | Cleanup after normal, refusal, failure and interruption; protected resources intact | PASS WITH ACCEPTED LIMITATIONS | online O5–O8, O10, O9; `runs/phase1-2026-10-19/validation-064613-fe341e/postflight/protected-resources-final.txt`; limitation: network-drop recovery not established (online-3 O4 failed closed, cleanup via lease watcher) |
| AC-1.7 | Promoted-runner regressions (19, T9 not skipped) | PASS | `runs/phase1-2026-10-19/validation-064613-fe341e/regression-3/` 19/19; T9a root cause fixed and followed up by 20 clean diagnostic iterations (`runs/phase1-2026-10-19/validation-064613-fe341e/t9a-diagnosis-2-after-fix/`); earlier 18/19 retained |
| AC-1.8 | Skill-led workflow (Claude reads SKILL.md, invokes the runtime, monitors, reads artifacts) | PASS WITH ACCEPTED LIMITATIONS | `runs/phase1-2026-10-19/validation-064613-fe341e/skill-led-3/`; skill-led runs 1–2 retained (shallow start); limitation: automatic skill installation/discovery not validated |
| AC-1.9 | No default exploration caps; configuration plumbing (ports, daemon lifetime) | PASS WITH ACCEPTED LIMITATIONS | offline T20, T22, T23; online O10 (20 s lifetime ended Appium at 20.4 s, lock held); limitation: finite 24 h backstop, multi-hour operation untested |
| AC-1.10 | Explicit owner closure approval | PASS | owner instruction 2026-10-20 (DEC-049) |

### Accepted limitations (owner, 2026-10-20)
1. Live exploration was validated in a filtered, authorized scope, not as exhaustive application coverage.
2. Multi-hour operation remains untested; the finite 24-hour Appium daemon backstop remains.
3. Network-drop recovery is not established.
4. Toggle detection relies on available Android metadata.
5. Scrolling, text entry and authenticated workflows remain later-phase work.
6. Exploration starts from the current app screen.
7. Automatic skill installation/discovery was not validated.

### Final results (re-derived from raw files at closure)
| Suite | Result | Path |
|---|---|---|
| Offline | 30/30 | `runs/phase1-2026-10-19/validation-064613-fe341e/offline-F-final/` |
| Online (final code) | 10/10 | `runs/phase1-2026-10-19/validation-064613-fe341e/online-5/` |
| Promoted-runner regressions | 19/19 | `runs/phase1-2026-10-19/validation-064613-fe341e/regression-3/` |
| T9a follow-up | 20 iterations clean, 0 samples with a run-owned process after lock release | `runs/phase1-2026-10-19/validation-064613-fe341e/t9a-diagnosis-2-after-fix/` |
| Skill-led invocation | completed, 12 states, 20 taps, no forbidden tap | `runs/phase1-2026-10-19/validation-064613-fe341e/skill-led-3/` |
| Interruption consistency | interrupted, exit 130, counts equal in CLI/manifest/traversal (3 attempted incl. 1 `interrupted_unknown`, 6 skipped) | `runs/phase1-2026-10-19/validation-064613-fe341e/online-5/out/test-runs/me-20261019T083848-cd87ffd8/` |

### Retained failed or shallow attempts (none deleted or modified)
offline-A (test cleanup NameError), offline-C (T30 expectation), online-1/online-2 (earlier validation group `runs/phase1-2026-10-19/validation-052405-381fd4/`), online-3 (network drop during O4), online-4 (first preference-verdict definition), regression-1 (T9a failure), skill-led and skill-led-2 (shallow start), earlier groups `runs/phase1-2026-10-15/`, `runs/phase1-2026-10-19/skill-workflow-034647-78577b/`.

### Promoted-runner change (owner approved)
`mobile-explorer/scripts/me_runner.py` REAP script now rescans up to 5 passes and reports survivors from the last scan (sha256 23bf1ee1…); baseline `tests/phase1/baseline/me_runner.promoted-before-reap-fix.py` equals the Phase 0 original (35c4735c…); `engine_appium.py` unchanged (31120f13…). Offline T3 checks exactly this relationship; T28 reproduces the old defect.

### Protected resources at closure (unchanged by closure)
Three engines in `~/me-engines/`, the InjuredAndroid backup tarball, `~/.maestro/`, Appium helper packages on the emulator, and the emulator (`emulator-5554`, 184 packages, process unchanged during the Phase 1 validation). Closure made no change to the emulator, applications or engines.

### Output organization (owner requirement, ADR-ME-018)
Ordinary exploration writes only `runs/<run-id>/`; development/test evidence must be kept separate; existing evidence stays in place; the simple user-facing report and clear layout are Phase 5 work (not implemented).

### Not claimed by this closure
Exhaustive application coverage; operation beyond the tested durations; recovery from network loss; coverage of controls that need scrolling, text entry or authentication; behaviour of the default policy on the device's Settings screen (proved offline with archived XML only); automatic skill discovery.

- **OBS-032 (2026-10-21, Phase 2):** `pm clear` deleted the app's Android Keystore master key (keystore entries for the uid 1 -> 0). The AndroidX EncryptedSharedPreferences file was restored byte-for-byte; decryption failure was INFERRED at the time and is directly observed in the follow-up (OBS-035, DEC-057 erratum); the key was not backed up (outside the authorization). Accepted limitation pending owner review.
- **OBS-033 (2026-10-21, Phase 2):** a clean reinstall changed the app uid (10150 -> 10155); restore re-mapped owners and SELinux categories and verified with zero differences.
- **OBS-034 (2026-10-21, Phase 2):** the Wi-Fi link to the execution host drops for tens of seconds (95–100% loss measured); six stage-A attempts were needed; handled by read-only retries, link-health gating and a never-retry rule for mutating steps.
- **OBS-035 (2026-10-21, Phase 2 follow-up):** DIRECTLY OBSERVED on `FlagsOverview` (tap on the Flags Overview button): `AndroidKeysetManager: cannot decrypt keyset: AEADBadTagException` and `cannot read keyset: InvalidProtocolBufferException` (twice each). The app did not crash; it replaced the unreadable keyset, rewriting `encrypted.xml` (hash 5de5b011… -> 87661ed3…) and creating `10155_USRPKEY__androidx_security_master_key_`. Corrects the inference-as-fact wording in OBS-032 and the first Phase 2 summary (DEC-057). The original encrypted content cannot be read with the available backups (they hold the encrypted bytes but not the key; no other recovery method was evaluated). The old bytes remain in the backups.
- **OBS-036 (2026-10-21, Phase 2 follow-up):** the main screen continues below the visible list (FLAG ELEVEN to FLAG EIGHTEEN and a FLAGS OVERVIEW button); ME's explorer does not scroll, so these controls, `FlagsOverview` and the code that reads the encrypted preferences were never reached by any exploration run. A coverage gap to carry into Phase 3/4, not a Phase 2 defect.
- **OBS-037 (2026-10-21, closure audit):** the original contents of `encrypted.xml` were never read and the original flag progress is unknown. No flag was submitted in any recorded run, so empty progress is likely but unverified.
- **OBS-038 (2026-10-21, closure audit):** in `status --backup` the reused field `file_restoration.status: failed` means 'current files differ from the backup' although no restore happened (wording only; behaviour correct).
- **OBS-039 (2026-10-21, Phase 3 live):** the main list of InjuredAndroid reveals FLAG ELEVEN–EIGHTEEN and FLAGS OVERVIEW after 2 controlled scroll gestures (`observe`); scrolling back up gives a capture equivalent to the first. Normal DFS still does not scroll (Phase 4).
- **OBS-040 (2026-10-21, Phase 3 live):** no app-side file change was observed across the controlled checks including viewing Flags Overview: data inventory digest `f4105b6c…` identical before, after and at the end (one known difference, OBS-035, unchanged); keystore entries 1 before and after.
- **OBS-041 (2026-10-21, Phase 3 offline):** a real scrolled `uiautomator dump` (no display size, no window ids) is classified structural (window kind unknown) instead of viewport-only; reported, not hidden.
- **OBS-042 (2026-10-22, follow-up):** archived real hierarchies (525 of the app) contain no dialog or bottom sheet (440 main, 85 popup menu): false positives measured 0, detection of real dialogs/sheets not verifiable without a fixture.
- **OBS-043 (2026-10-22, follow-up):** a host link drop interrupted the Phase 1 online regression and left a stale test lock (ownership proven by run id, expired lease, no process; released by exact run id); the rerun passed 10/10.
- **OBS-044 (2026-10-22, fixture):** real framework dialog detected strong (alert panel ids); framework bottom sheet detected weak (no sheet id; width 992/1080 px against a 90% rule, thin margin); the strong sheet-id path is untested live.
- **OBS-045 (2026-10-22, fixture):** a changing counter outside a list hid scroll differences in the class (priority order) and made every gesture look effective; fixed with `differs_in` and viewport-based effectiveness.
- **OBS-046 (2026-10-22):** the host rebooted three times on 2026-10-22 (orderly `systemd-reboot` for the last); cause undetermined and not from ME commands; link drops caused 4 interrupted live stages (recorded, repeated).
- **OBS-047 (2026-10-22):** new package `me.fixture.statelab` (uid 10153) installed on the emulator with the owner's authorization and left installed; uninstall is not authorized.
- **OBS-048 (2026-10-22):** `com.wdiodemoapp` 2.2.0 (versionCode 21, targetSdk 36, launcher `.MainActivity`, uid 10150) is the only installed candidate; it requests location, camera, microphone, storage, media, biometric, `SYSTEM_ALERT_WINDOW` and INTERNET permissions (none granted at discovery); its screens are not yet inspected. Permission dialogs and network content are safety concerns recorded for Phase 4.

---

## N. Phase 2 Final Acceptance Record (2026-10-21) — CLOSED (owner approval 2026-10-21; see N.1)

**Audit result:** no acceptance blocker. Full table (23 requirements with requirement, implementation, evidence, PASS/FAIL/UNVERIFIED, limitation): `runs/dev/phase2-closure-audit-20261021-060817/AUDIT_REPORT.md`. Evidence: `runs/dev/phase2-closure-audit-20261021-060817/`, `runs/dev/phase2-20261021-033553/`, `runs/dev/phase2-followup-20261021-050020/`.

### Acceptance criteria (tracker Phase 2): installed, launched, stopped, restarted, reset, verified, reproducible
All PASS with raw evidence (EV-059). Gates and reporting verified: the acknowledgment gates refuse before mutation (real CLI against an unresolvable host: 6 cases exit 64 with 0 run directories); restore results separate `file_restoration` from `application_state_restoration`; the current code equals the tested code (hash comparison); format checks pass (independent audit 35/35, CommunityTools linter 0 violations, links resolve, no orphans).

### The two missing live checks: not acceptance blockers
- Stand-alone `install --mode fresh`: not a criterion ("installed" is met); the same install command builder ran live after a real uninstall.
- Lifecycle interruption with a real signal: not a criterion; shared runner cleanup is live-validated (Phase 0/1), lifecycle recording verified offline.

### Limitations the owner is asked to accept (each separate)
| ID | Limitation |
|---|---|
| L1 | `pm clear`/uninstall deleted the app's keystore key (observed 1 to 0); decryption failure was inferred and is now directly observed. The available backups hold the encrypted bytes but not the key, and ME has no method to recover it; other recovery methods were not evaluated and no claim is made about them. |
| L2 | The diagnostic probe made the app rewrite `encrypted.xml` (hash `5de5b011…` to `87661ed3…`, same size) and create a new keystore key for uid 10155. The old bytes remain in backups 1-3. |
| L3 | The original encrypted contents and the original flag progress are unknown. |
| L4 | Wi-Fi reliability: the host link drops for tens of seconds; mitigated, not eliminated. |
| L5 | Off-screen exploration: ME cannot scroll, so flags 11-18, the Flags Overview button and the code reading the encrypted preferences were never reached (Phase 3/4). |
| L6 | Stand-alone `install --mode fresh` not run live. |
| L7 | Lifecycle interruption not run live with a real signal; read-only commands have no signal handler. |
| L8 | `status --backup` label wording (OBS-038). |
| L9 | Acknowledgment gate and restore reporting were verified by real-CLI refusals, offline tests and the live `status --backup`, not in a live destructive run. |
| L10 | One app, one emulator, user 0, `/data/data` only, root-capable emulator; uid and install timestamps differ from as-found; the authorization token guards against mistakes, it is not authentication. |

### Recommendation
Closure was supported by the evidence, conditional on the owner accepting L1-L10 (superseded by N.1: accepted, L8 fixed, Phase 2 closed).
- **OBS-038 resolved (2026-10-21, DEC-059):** `status --backup` now reports `file_comparison` (match / different / unverified); the old label is gone from comparisons. The restore command's separate results are unchanged. The earlier entries that used the old label are preserved as history.

### N.1 Closure record (2026-10-21)
**Decision:** Phase 2 — Device + APK Lifecycle is `COMPLETE` within the documented scope. The owner gave the closure approval on 2026-10-21 after accepting the limitations below and requiring L8 to be fixed first. L8 was fixed and verified (DEC-059, EV-062); no acceptance blocker remains (EV-061). Recorded by DEC-060.

| Acceptance criterion | Disposition | Evidence |
|---|---|---|
| Installed, launched, stopped, restarted, reset, verified, reproducible via the runner | PASS | EV-059 (stages A and B), EV-060, EV-061 |
| Backup verified; restoration attempted and verified at file level; differences disclosed | PASS WITH ACCEPTED LIMITATIONS | EV-059, EV-060; L1-L3 |
| Acknowledgment gates refuse before mutation; restore results separate file and application state | PASS | EV-061 (real CLI), EV-060, EV-062 |
| Refusals, busy device, command failures; cleanup and protected resources | PASS WITH ACCEPTED LIMITATIONS | EV-059, EV-061; L4, L6, L7 |
| Phase 1 regressions; skill format and links | PASS | EV-059, EV-060, EV-062 |

| Limitation | Owner disposition |
|---|---|
| L1 keystore loss and application state (recovery limits of the available backups; other methods not evaluated) | accepted |
| L2 probe changed `encrypted.xml` and created a new keystore key | accepted |
| L3 original encrypted contents and flag progress unknown | accepted |
| L4 Wi-Fi reliability | accepted |
| L5 off-screen exploration (ME cannot scroll) | accepted; carried to Phase 3/4 |
| L6 stand-alone `install --mode fresh` not run live | accepted |
| L7 lifecycle interruption not run live with a real signal | accepted |
| L8 `status --backup` label wording | **fixed** (DEC-059) |
| L9 gate and reporting changes not exercised in a live destructive run | accepted |
| L10 scope; uid and timestamps differ from as-found; token is a guard | accepted |

Final checks after the fix: Phase 2 offline 23/23, Phase 1 offline 30/30, format 35/35 and linter 0, mutation check 4/4, integrity clean (explorer, engine and runner files unchanged since Phase 1; Phase 0 474 files identical; old backup and dev-VM backups unchanged). Protected resources unchanged. No destructive test, no restore of the old encrypted file, no emulator change in the closure work.

## O. Phase 3 Final Acceptance Record (2026-10-22) — CLOSED (owner approval 2026-10-22)

**Decision:** Phase 3 — UI + Application State Discovery is `COMPLETE` within its demonstrated scope (DEC-065), on the final fixture evidence (`runs/dev/phase3-fixture-20261022-023106/RESULTS_SUMMARY.md`) with the earlier results preserved (`runs/dev/phase3-20261021-063550/`, `runs/dev/phase3-followup-20261021-084512/`). No rerun was done for closure documentation.

| Acceptance criterion (setup/PHASE3_SCOPE.md) | Disposition | Evidence |
|---|---|---|
| AC-3.1 records with own evidence, source and device metadata | PASS | EV-063, EV-065 (234 live evidence files, 0 hash mismatches) |
| AC-3.2 fingerprint levels, documented exclusions | PASS | EV-063, EV-064 (`me.fp/3`) |
| AC-3.3 labelled pairs, false merges/splits reported | PASS (0 false merges, 0 false splits on 29+29 curated pairs and 6000 sampled archived pairs; labels from construction/provenance) | EV-063, EV-064 |
| AC-3.4 overlay, keyboard, activity changes | PASS WITH ACCEPTED LIMITATIONS | EV-064, EV-065 (real dialog strong; real bottom sheet weak) |
| AC-3.5 scroll observations, position unknown or approximate | PASS WITH ACCEPTED LIMITATIONS (`observe` only) | EV-063, EV-064, EV-065 |
| AC-3.6 transitions, repeated actions | PASS | EV-063, EV-065 |
| AC-3.7 recaptures keep own evidence | PASS | EV-063, EV-065 |
| AC-3.8 read-only comparison, v1 and v2 records | PASS | EV-063, EV-064 |
| AC-3.9 portability (offline) | PASS as offline validation (D6) | EV-063 |
| AC-3.10 safety and regressions | PASS | EV-063–EV-065 (Phase 1 online 10/10 three times; offline 15/11/23/30) |
| AC-3.11 evidence layout and format | PASS | linter 0, audit 37/37 |

| Limitation | Owner disposition |
|---|---|
| Untested live: Material bottom sheet (strong sheet-id path) and a dialog-themed full-screen activity (would look like a normal screen); overlay detection is inferred and not universal | accepted; documented, no claim of universal overlay detection |
| Exact scroll offsets can remain unknown (relative anchor shift only; gesture history is evidence, not identity) | accepted |
| Live validation covers one Android environment (Android 10 emulator, one device, one app family plus the fixture); portability validated offline | accepted |
| Host connectivity and reboot issues (Wi-Fi drops, three reboots on 2026-10-22, interrupted live stages) | accepted as separate environment concerns |
| Automatic DFS scrolling and changing-content handling in DFS (the DFS identity is still the Phase 1 fingerprint) | **required Phase 4 work**, not Phase 3 capabilities |
| `me.fixture.statelab` left installed; uninstall not authorized | stands |
