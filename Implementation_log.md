# Implementation Log

Append-only implementation history. Never overwrite or delete earlier entries. Record every actual code, configuration, script, or documentation change, including failed experiments.

Scope of these entries: Mobile Explorer (ME) **Phase 0 — Runtime + UI Engine Validation** (2026-10-13 to 2026-10-14). All timestamps are local time (EDT, UTC-4). They were reconstructed on 2026-10-15 from file-creation times and tool logs; where only a window is known it is written as a range, and where no time was recorded that is stated. The canonical progress tracker is `MOBILE_EXPLORER_PROGRESS.md`; evidence IDs (EV-nnn), observations (OBS-nnn), blockers (BLK-nnn), troubleshooting entries (TS-nnn) and ADR numbers refer to it and to `setup/`.

Path shorthand: `RUN0` = `runs/phase0-2026-10-13`. The host is reached through the SSH alias `mobile-explorer-host`.

## IMP-001

Timestamp: 2026-10-13 03:18 EDT (approx., from the check's own `date` output)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
SSH connectivity check from the agent session (failed experiment)

Files Created/Modified:

- None (terminal output only; recorded as EV-001)

Implemented:
Ran a first read-only check from the Claude Code session: SSH to the host, then KVM, CPU virtualization flag, `emulator -accel-check`, AVD list and `adb devices`, in one batch.

How It Works:
`ssh -o BatchMode=yes -o ConnectTimeout=8 mobile-explorer-host '<commands>'` runs the whole batch remotely and returns stdout, stderr and an exit status. `BatchMode=yes` forbids any interactive prompt.

Test Performed:
The command above, from the agent session.

Result:
FAIL — `Permission denied (publickey,password)`, exit 255. No remote command ran.

Problems:
My first explanation (host or key/config fault) was wrong. The real cause was found later (IMP-003): the key is passphrase-protected and the agent session had no unlocked copy.

Next Action:
Create the progress tracker, then diagnose the login failure.

Commit/Version:
N/A

## IMP-002

Timestamp: 2026-10-13 03:19:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Project progress tracker

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (created)

Implemented:
Created the single canonical tracker: project overview, locked decisions ADR-ME-001…008, status legend, master roadmap of all 20 phases (0–19), a detailed record for every phase with acceptance criteria, cross-phase dependencies, evidence register, blocker register, change log and session handoff. Phase 0 set to `IN_PROGRESS`, Phases 1–19 to `NOT_STARTED`. The workspace was empty and the task-named path did not exist, so the working directory `/home/kali/Desktop/Mobile Exploration` was used as the project root and BLK-002 (root confirmation) was opened.

How It Works:
The tracker is the source of truth. Every later task updates it in place: task status, evidence rows, blockers, change log and handoff. A phase may be `COMPLETE` only when its acceptance criteria are verified with evidence and the owner approves.

Test Performed:
Counted phase headings (20), checked the numbering 0–19, checked that the evidence register only holds observed facts.

Result:
PASS

Problems:
SSH from the agent session was failing (IMP-001) and was recorded as BLK-001. Environment facts supplied by the owner were recorded as "user-reported, not verified".

Next Action:
Diagnose BLK-001.

Commit/Version:
N/A

## IMP-003

Timestamp: 2026-10-13 between 03:19 and 03:46 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
SSH authentication for the agent session

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (BLK-001 diagnosed and resolved; EV-003 to EV-007 recorded)

Implemented:
Diagnosed the login failure. The owner's own `ssh -v` showed the key was accepted. In the agent session, `ssh-add -l` reported no identities and the key could not be read without a passphrase. The owner ran `ssh-add ~/.ssh/mobile_explorer_key` in the terminal that launches Claude Code. No passphrase was stored anywhere.

How It Works:
The private key is passphrase-protected, so only an ssh-agent that holds the unlocked key can authenticate. The agent session inherits `SSH_AUTH_SOCK` from the shell that started it, so the key must be loaded in that same shell.

Test Performed:
`ssh-add -l` listed the ED25519 key; `ssh -o BatchMode=yes mobile-explorer-host 'echo ok; exit 3'` printed `ok` and returned exit status 3.

Result:
PASS

Problems:
The step must be repeated after every reboot or logout (see IMP-021). The earlier wrong hypothesis was corrected and kept on record.

Next Action:
Run the host inventory.

Commit/Version:
N/A

## IMP-004

Timestamp: 2026-10-13 03:46:27 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Host inventory (read-only)

Files Created/Modified:

- `RUN0/device/host-inventory.txt` (created)
- `MOBILE_EXPLORER_PROGRESS.md` (EV-006, tasks 0.1–0.4)

Implemented:
Ran the host inventory over SSH and archived the output: hostname, CPU count and memory, `/dev/kvm` and group membership, SDK tool paths, `emulator -accel-check`, AVD list, `adb devices`, and the running emulator process.

How It Works:
One SSH command collects all facts and writes them to a file on the dev VM, so the evidence is inspectable later. Absolute SDK paths are used because non-interactive SSH sessions have no Android environment variables.

Test Performed:
Read the archived file and compared it with the owner-reported environment.

Result:
PASS — KVM usable, 8 CPUs, `emulator-5554` listed as `device`, three AVDs listed.

Problems:
The running emulator's AVD name was not in the AVD list (resolved in IMP-005).

Next Action:
Identify the running emulator and test screenshot transfer.

Commit/Version:
N/A

## IMP-005

Timestamp: 2026-10-13 05:10:57 to 05:12:35 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Emulator identity and boot readiness, screenshot transfer, stderr separation, SSH-client timeout

Files Created/Modified:

- `RUN0/logs/02-remote-tools.txt`, `RUN0/logs/02b-avdmanager-version.txt`
- `RUN0/device/emulator-identity.txt`, `RUN0/device/avd-identity-search.txt`
- `RUN0/screenshots/emulator-5554-20261013T051111-0400.png`
- `RUN0/logs/04-screencap-stderr.txt`, `05-stderr-test.txt`, `05.stdout`, `05.stderr`, `06-timeout-test.txt`, `06*.stdout/stderr`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-008 to EV-013; OBS-001 resolved)

Implemented:
Collected tool versions; read device properties (`sys.boot_completed`, release, SDK, ABI); found why the running AVD was missing from the AVD list (the emulator process uses a different `ANDROID_AVD_HOME`); captured a screenshot with `adb exec-out screencap -p` redirected into a local timestamped PNG; ran a stderr test and a local timeout test.

How It Works:
The screenshot streams over SSH straight into a file on the dev VM, so no remote temp file is needed. The stderr test prints separate markers to stdout and stderr and checks that they land in separate files with the exit status preserved. The timeout test wraps `ssh` in a local `timeout`.

Test Performed:
PNG signature, IEND chunk and PIL decode; the image was viewed (Android 10 launcher). stderr test with unique markers and `exit 7`. `timeout 5 ssh … sleep 30` run twice plus a 3 s control.

Result:
PASS — `sys.boot_completed=1`; 1080×2160 PNG valid; markers stayed separate with exit 7; local timeout returned exit 124 at 5.0 s.

Problems:
`bc` is not installed, so the first timeout run lost its elapsed time (TS-004; the second run measured it). The remote `sleep` survived the client timeout (TS-002), which led to the runner work in IMP-018.

Next Action:
Write the setup documentation system.

Commit/Version:
N/A

## IMP-006

Timestamp: 2026-10-13 05:43:21 to 05:46:39 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Setup documentation system

Files Created/Modified:

- `setup/README.md`, `setup/ENVIRONMENT_CONFIG.yaml`, `setup/PREREQUISITES.md`, `setup/INSTALLATION_GUIDE.md`, `setup/ARCHITECTURE.md`, `setup/ENVIRONMENT_INVENTORY.md`, `setup/TROUBLESHOOTING.md`, `setup/CHANGELOG.md`, `setup/DECISIONS.md`, `setup/VALIDATION_CHECKLIST.md`, `setup/MIGRATION_GUIDE.md`, `setup/claude/REBUILD_AND_CONTINUE_PROMPT.md` (all created)
- `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-009…012, D-001 resolved)

Implemented:
Created 12 permanent files so a future session can rebuild, validate and migrate the environment without this conversation. Before writing them I inspected both machines read-only (OS, SDK packages, runtimes, disk, AVDs, installed tools).

How It Works:
`ENVIRONMENT_CONFIG.yaml` is a machine-readable template (values that vary per machine are env vars, `null` or `pending_verification`). The Markdown files separate verified facts from assumptions and mark untested commands. A maintenance policy in `setup/README.md` lists which files to update after each change.

Test Performed:
`yaml.safe_load` on the config; relative-link check; search for private-key patterns.

Result:
PASS — YAML valid, 0 broken links, no secrets.

Problems:
The installation guide is compiled from commands run once plus untested standard steps; it was not executed on a clean machine (stated in the files).

Next Action:
Record the portability and emulator-use decisions.

Commit/Version:
N/A

## IMP-007

Timestamp: 2026-10-13 between 05:46 and 05:50 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Decision records — environment independence and emulator use (documentation only)

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-009 expanded to ten requirements, ADR-ME-010 restated; portability notes added to Phases 0, 1, 2, 3, 4, 16, 19)
- `setup/DECISIONS.md`, `setup/CHANGELOG.md`

Implemented:
Recorded that the existing emulator is only the initial target, that no serial, AVD name, API level or ABI may be hardcoded, that no separate AVD is created, and that the emulator is protected from stopping, wiping or reconfiguration without approval.

How It Works:
These are requirements for later code: device selection is configurable and discovered at runtime, ADB targets the selected device, and every run records the device it used.

Test Performed:
Checked the 20 phases, ADR ID uniqueness and phase notes by search.

Result:
PASS

Problems:
None.

Next Action:
Find a test APK.

Commit/Version:
N/A

## IMP-008

Timestamp: 2026-10-13 05:50:41 to 05:54:04 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
APK candidate search and non-invasive inspection of `noor_academy.apk`

Files Created/Modified:

- `RUN0/apk/candidates-dev.txt`, `candidates-host.txt`, `candidates-dev-sha256.txt`, `candidates-host-sha256.txt`
- `RUN0/apk/noor_academy-inspection-raw.txt`, `noor_academy-checks-attempt1-device-section-INVALID.txt`, `noor_academy-device-readonly-checks.txt`, `noor_academy-installed-comparison.txt`, `other-candidates-package-ids.txt`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-014 to EV-018, OBS-002, D-002)

Implemented:
Searched likely folders on both machines for APKs, hashed them, then inspected the owner-authorized `noor_academy.apk` without installing it (`aapt dump badging`, `apksigner`), and compared package IDs with the emulator's installed packages (read-only).

How It Works:
`aapt dump badging` reads package name, version, launchable activity, permissions, SDK levels and ABIs from the APK file. `pm list packages` and `pm path` show what is already installed.

Test Performed:
Metadata extraction (exit 0); package-collision check; byte comparison of the installed APK with the candidate.

Result:
PASS — package `com.example.noor` 1.0.0; it is already installed and byte-identical.

Problems:
FAILED EXPERIMENT preserved: my first device-check script broke (the remote zsh did not split an unquoted `adb -s serial` variable) and printed a false "no collision" line (EV-016, TS-008). It was re-run correctly. Finding an APK was never treated as authorization.

Next Action:
Ask the owner which APK to use for the lifecycle test.

Commit/Version:
N/A

## IMP-009

Timestamp: 2026-10-13 06:02:13 to 06:05:41 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
APK lifecycle test on `com.intoxalock.servicecenterbeta`

Files Created/Modified:

- `RUN0/lifecycle/00-sca-droid-inspection.txt`, `10-lifecycle-log.txt`, `11-packages-before.txt`, `14-packages-after.txt`, `12-noor-before.txt`, `15-noor-after.txt`, `13-emulator-pids-before.txt`, `16-emulator-pids-after.txt` (the two pid files were renamed on 2026-10-14, IMP-022), five `shot-*.png`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-019 to EV-021, tasks 0.8–0.12)
- A temporary driver script in the session scratch directory (not part of the project)

Implemented:
After the owner chose option B and confirmed authorization, inspected the second APK, then ran: install, launch, force-stop, relaunch, force-stop plus `pm clear` (target package only), relaunch, `install -r`, two more launch/stop cycles. A package-list before/after diff and snapshots of an unrelated package and the emulator process were taken.

How It Works:
Each step is an `adb -s emulator-5554` command run over SSH, verified by pid presence, `dumpsys package` and screenshots. The diff proves that nothing but the new package changed.

Test Performed:
`Success` on install, clear and reinstall; five cold launches (about 2.1–2.4 s); pid gone after each stop; package list 180 → 181 (only the new package); the unrelated package unchanged.

Result:
PASS (limited) — the clear removed nothing provable because the app had no data.

Problems:
The script printed a false "pids CHANGED" line (`pgrep` matched its own wrapper) and had an unquoted-path error (TS-009). The package stays installed. The owner then asked to stop using this app.

Next Action:
Choose the test app for engine testing.

Commit/Version:
N/A

## IMP-010

Timestamp: 2026-10-13 06:09:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Test-app selection (read-only comparison)

Files Created/Modified:

- `RUN0/apk/injuredandroid-vs-noor-readonly-part1.txt`, `injuredandroid-vs-noor-readonly-part2.txt`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-022, selection note)

Implemented:
Compared the two APKs the owner offered and chose `InjuredAndroid.apk` (`b3nac.injuredandroid`, a public practice app with a known author) over an unknown sample.

How It Works:
Installed and candidate hashes were compared, signers and SDK levels read, and both packages checked against the emulator's package list.

Test Performed:
Metadata and hash comparison.

Result:
PASS

Problems:
`adb shell` inside a here-document swallowed the rest of my script (TS-010); the checks were re-run with the fix.

Next Action:
Install and configure the UI engines on the host.

Commit/Version:
N/A

## IMP-011

Timestamp: 2026-10-13 06:24:56 to 06:31:07 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Engine installation on the execution host

Files Created/Modified:

- Host (not in repo): `~/me-engines/` containing `appium/`, `appium-home/`, `mobile-mcp/`, `maestro/`, `downloads/`, `flows/`
- `RUN0/engines/00-preinstall-inspection.txt`, `01-engine-requirements.txt`, `02-device-baseline-before-engines.txt`, `03-injuredandroid-activity-check.txt`, `04-engine-install-log.txt`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-023 to EV-025, ADR-ME-013)

Implemented:
Inspected both machines (the dev VM disk was 99% full), checked for competing use of the emulator, then installed into an isolated, user-owned folder on the host: Appium 3.8.0 with the UiAutomator2 driver 8.7.0 (its own `APPIUM_HOME`), Mobile MCP 1.0.10 and Maestro cli-2.11.0.

How It Works:
Everything lives under `~/me-engines/`, so `rm -rf` undoes it. No sudo and no global installs. The Maestro zip was verified against its published SHA-256 before unpacking. Appium listens on 127.0.0.1 only and is reached from the dev VM through an SSH port forward.

Test Performed:
Version checks for all three; Appium `/status` returned ready locally and through the tunnel.

Result:
PASS

Problems:
None at install time. Device-side footprint noted: Appium adds three helper packages to the emulator.

Next Action:
Run the Appium baseline.

Commit/Version:
N/A

## IMP-012

Timestamp: 2026-10-13 06:31:58 to 06:35:00 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Evaluation harness and Appium baseline

Files Created/Modified:

- `RUN0/engines/harness/me_common.py`, `appium_client.py`, `appium_discover.py`, `appium_baseline.py`, `scenarios.md`
- `RUN0/engines/appium/` (`10-discovery-device.json`, `30-baseline-results.json`, screenshots in `shots/`, logs)
- `MOBILE_EXPLORER_PROGRESS.md` (EV-026)

Implemented:
Wrote an engine-neutral scenario matrix S1–S8 (foreground, find buttons, tap, type, Back, scroll, menu, terminate and relaunch) and an Appium client; ran it three times against InjuredAndroid.

How It Works:
The harness discovers the device and the app's package and launch activity at runtime (`adb devices`, `aapt dump badging`); nothing is hardcoded. Each scenario asserts an observable result, for example the typed text is read back.

Test Performed:
8 scenarios × 3 repetitions; screenshots viewed.

Result:
PASS — 24/24.

Problems:
The first session did not bring the app to the foreground because the app was already running and `noReset` was on (TS-011); fixed with `mobile: activateApp`.

Next Action:
Run Maestro on the same scenarios.

Commit/Version:
N/A

## IMP-013

Timestamp: 2026-10-13 06:35:34 to 06:54:18 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Maestro flows (including a failed attempt)

Files Created/Modified:

- `RUN0/engines/maestro/flows/*.yaml`, `30-attempt1-results.jsonl`, `attempt1-raw/`, `30-baseline-results.jsonl`, `attempt2-raw/`, `screens/`
- Host: `~/me-engines/maestro_runner_remote.sh`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-027)

Implemented:
Wrote the same eight scenarios as Maestro flows, ran them on the host (three repetitions), investigated the failures, fixed the flow and re-ran.

How It Works:
Each flow is one `maestro test` call. A neutral reset starts each flow from the main screen.

Test Performed:
8 scenarios × 3 repetitions per attempt; failure logs read.

Result:
Attempt 1 FAIL (15/24); attempt 2 PASS (24/24).

Problems:
Attempt 1 failed because of my flow, not Maestro: tapping the text field opened the keyboard, so `back` only closed it and the next flows started on the wrong screen (TS-013). Fixed with `hideKeyboard` plus the neutral reset. Attempt 1 is preserved.

Next Action:
Run Mobile MCP.

Commit/Version:
N/A

## IMP-014

Timestamp: 2026-10-13 06:55:16 to 06:57:37 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Mobile MCP baseline

Files Created/Modified:

- `RUN0/engines/harness/mcp_client.py`, `mcp_probe.py`, `mcp_probe2.py`, `mcp_baseline.py`
- `RUN0/engines/mobilemcp/` (`00-tools.json`, `30-baseline-results.json`, `shots/`)
- `MOBILE_EXPLORER_PROGRESS.md` (EV-028)

Implemented:
Wrote a small MCP client that starts the Mobile MCP server on the host over SSH (stdio) and runs the same eight scenarios three times.

How It Works:
The client speaks MCP JSON-RPC to the server. The server lists screen elements as text lines, which the harness parses.

Test Performed:
8 scenarios × 3 repetitions; the tool list was captured (30 tools, including install and uninstall).

Result:
PASS — 24/24.

Problems:
Mobile MCP leaves a background daemon and an adb forward behind after exit (see IMP-016).

Next Action:
Prove `pm clear` on the test app.

Commit/Version:
N/A

## IMP-015

Timestamp: 2026-10-13 06:58:05 to 06:59:10 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
`pm clear` proof on `b3nac.injuredandroid`

Files Created/Modified:

- `RUN0/reset/00-precheck.txt`, `10-pm-clear-proof.txt`, `11-after-clear-relaunch.png` (this screenshot was first saved to the wrong folder and moved on 2026-10-14, IMP-023)
- Host (outside the repo): `~/me-engines/backup/injuredandroid-data-before-clear.tar`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-030, task 0.11)

Implemented:
After checking that nothing else was using the app, backed up its data, force-stopped it, ran `pm clear` on that package only, and compared file listings before and after.

How It Works:
The file listing uses root on the userdebug emulator; the clear command itself needs no root. The backup tarball stays on the host, outside the repository.

Test Performed:
File listing before and after; package-still-installed check; relaunch through Appium.

Result:
PASS — 22 files before, 0 after; the package stayed installed; the app reopened to its main screen.

Problems:
My script saved the relaunch screenshot one folder too high (fixed in IMP-023).

Next Action:
Clean up and summarize the engine comparison.

Commit/Version:
N/A

## IMP-016

Timestamp: 2026-10-13 06:58:37 to 06:59:38 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
UiAutomation conflict, cleanup and comparison summary

Files Created/Modified:

- `RUN0/engines/06-uiautomation-conflict-diagnosis.txt`, `07-cleanup-mobilecli-and-retest-prep.txt`, `05-cleanup-and-footprint.txt`, `40-comparison-summary.txt`
- `MOBILE_EXPLORER_PROGRESS.md` (EV-029, EV-031, EV-032, OBS-003 to OBS-008)

Implemented:
After the Mobile MCP run an Appium session failed with "UiAutomation not connected". Diagnosed it, stopped Mobile MCP's leftover daemon (my own process), removed its forward, confirmed that Appium worked again, stopped the Appium server and tunnel, and compared the device footprint with the earlier baseline.

How It Works:
Android allows only one UiAutomation client per device, so a lingering daemon from one engine blocks another.

Test Performed:
Process, forward and package diffs; retest of an Appium session.

Result:
PASS (after fix). The device kept three Appium helper packages (181 → 184 packages); settings and every other package were unchanged.

Problems:
FAILED EXPERIMENT preserved (EV-031). My cleanup `pkill` pattern also matched my own shell and cut one command short (TS-014).

Next Action:
Document the comparison and ask for the engine decision.

Commit/Version:
N/A

## IMP-017

Timestamp: 2026-10-13 between 06:59 and 08:27 EDT (exact times not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Engine decisions and documentation (documentation only)

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-013, ADR-ME-014 proposed then locked, ADR-ME-015, phase notes, OBS entries)
- `setup/ENVIRONMENT_CONFIG.yaml`, `PREREQUISITES.md`, `INSTALLATION_GUIDE.md`, `ARCHITECTURE.md`, `ENVIRONMENT_INVENTORY.md`, `DECISIONS.md`, `TROUBLESHOOTING.md` (TS-011 to TS-014), `VALIDATION_CHECKLIST.md`, `CHANGELOG.md`

Implemented:
Recorded the comparison results, then, on the owner's decision, locked Appium + UiAutomator2 as the primary engine and recorded that Maestro and Mobile MCP stay installed, adapters stay separate from core logic, engine sessions are exclusive per device, and the backup, `~/.maestro/` and helper packages are protected from cleanup.

How It Works:
The ADRs constrain later phases: when the skill exists it must support swappable engine adapters and take an exclusive per-device session lock.

Test Performed:
YAML parse; link check; ID-uniqueness check.

Result:
PASS

Problems:
None.

Next Action:
Build and test the runner timeout and cleanup behavior.

Commit/Version:
N/A

## IMP-018

Timestamp: 2026-10-13 08:27:29 to 08:31:46 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Runner prototype v1 and first test run (failed)

Files Created/Modified:

- `phase0-tools/me_runner.py`, `phase0-tools/engine_appium.py`, `phase0-tools/test_runner_ac01.py` (created)
- `RUN0/runner/run1/`, `run1-console.txt`, `run1-leaked-forward-manual-removal.txt`

Implemented:
Built a standard-library Python runner outside the future skill: base64-transported commands, a remote `timeout` as a dead-man timer, run ownership through an `ME_RUN_ID` environment marker, reap-before-kill on timeout, a host-side device lock, exact-match forward cleanup, distinct result statuses, input validation, and an Appium adapter. Wrote a 13-test suite verified by independent SSH probes.

How It Works:
Each remote command runs as `setsid timeout -k 3 <limit> bash -c <cmd>` with `ME_RUN_ID` exported. On a local timeout the runner kills the remote processes that carry that marker (found through `/proc/*/environ`, never by name) and only then kills the SSH client.

Test Performed:
Suite run 1.

Result:
FAIL — 12/13. T11 failed: a UiAutomator2 forward (`tcp:8200` to `tcp:6790`) was left behind after an Appium crash, because the runner only tracked forwards it created itself.

Problems:
Preserved. The leaked forward was removed by exact spec as my own test residue.

Next Action:
Fix the forward tracking.

Commit/Version:
N/A

## IMP-019

Timestamp: 2026-10-13 08:32:13 to 08:37:42 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Runner fixes — declared forwards, cleanup order, stdout, exit code, device-side cleanup

Files Created/Modified:

- `phase0-tools/me_runner.py`, `phase0-tools/engine_appium.py`, `phase0-tools/test_runner_ac01.py` (modified)
- `RUN0/runner/run2/`, `run3/`, `extra/` (negative control, 5× repeat, UiAutomator2-after-crash probe, residue removal), `run2-console.txt`, `run3-console.txt`

Implemented:
Fix 1: engines declare the forwards they will create; cleanup order became reap, hooks, forwards, lock. Run 2 passed 13/13, but reading the raw results showed two flaws my assertions missed (timeout stdout doubled, and the exit code was the SSH client's 143). Fix 2: single partial stdout, `exit_code` is `None` on timeout or disconnect, and an Appium cleanup hook force-stops its own UiAutomator2 server (a probe showed that process survives an Appium crash).

How It Works:
Cleanup removes a forward only when the exact `serial local remote` line is still listed, so a foreign forward is never touched. The hook runs while the device lock is held.

Test Performed:
Run 2 and run 3; a negative control (plain `timeout ssh` leaves both remote processes alive, so the probe can see survivors); five consecutive timeout tests.

Result:
PASS — run 3: 13/13; repeat 5/5.

Problems:
Run 2's "green" result hid two bugs, so every assertion now needs to check exact values.

Next Action:
Document the runner design.

Commit/Version:
N/A

## IMP-020

Timestamp: 2026-10-13 between 08:37 and 08:45 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Runner documentation (documentation only)

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-016, EV-033 to EV-038, OBS-009 to OBS-014)
- `setup/ARCHITECTURE.md`, `DECISIONS.md`, `TROUBLESHOOTING.md` (TS-015 to TS-017), `VALIDATION_CHECKLIST.md`, `ENVIRONMENT_CONFIG.yaml` (`runner:` section), `INSTALLATION_GUIDE.md`, `CHANGELOG.md`
- `RUN0/runner/run3/code-sha256.txt`

Implemented:
Recorded the runner design, the evidence, the observations and the known limits. Stored the sha256 of the exact code that was tested.

How It Works:
The checksums let a later reader confirm which code produced which run.

Test Performed:
YAML parse; link check; secret-pattern search.

Result:
PASS

Problems:
None.

Next Action:
Owner decision on Phase 0 closure; later, post-restart access check.

Commit/Version:
N/A

## IMP-021

Timestamp: 2026-10-14 before 07:26 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Host access after a shutdown and restart

Files Created/Modified:

- `setup/TROUBLESHOOTING.md` (TS-001 recurrence and after-restart checklist)
- `setup/CHANGELOG.md`

Implemented:
Checked connectivity after the host had been shut down: ping and port 22 worked, but the login failed because the agent socket was new and empty. After the owner re-ran `ssh-add`, the login worked. Read-only host check followed.

How It Works:
After a reboot the ssh-agent starts empty and the key must be loaded again in the shell that launches Claude Code.

Test Performed:
`ssh-add -l`; `ssh -o BatchMode=yes … 'echo ok; exit 3'`; read-only emulator and engine checks.

Result:
PASS — emulator back with a new qemu pid, `sys.boot_completed=1`, 184 packages, three engines, backup and `~/.maestro` intact.

Problems:
The agent step must be repeated after every restart.

Next Action:
Remove an unrelated tool from the project documents (owner request).

Commit/Version:
N/A

## IMP-022

Timestamp: 2026-10-14 07:26:16 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Removal of an unrelated tool from the project (documentation and test code)

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md`, `setup/*` (all files that mentioned it), `phase0-tools/test_runner_ac01.py`
- Renamed (my own evidence files): `RUN0/lifecycle/13-…-pids-before.txt` → `13-emulator-pids-before.txt` and `16-…-pids-after.txt` → `16-emulator-pids-after.txt`
- A memory note outside the project

Implemented:
After the owner clarified that the host's emulator boot script and the tool it was configured alongside have no relation to ME, rewrote the affected text so the emulator is "protected because it is the only one available", withdrew an earlier inference, and removed that tool's checks from the test snapshot.

How It Works:
Raw captured tool output under `runs/` was deliberately not rewritten.

Test Performed:
Text search of the tracker, `setup/` and `phase0-tools/`; YAML parse; link check; syntax check of the test file.

Result:
PASS — no mentions left in project documents or code. The test file was syntax-checked but not re-run at that point.

Problems:
None.

Next Action:
Fix the misplaced screenshot when it was reported.

Commit/Version:
N/A

## IMP-023

Timestamp: 2026-10-14 07:31:06 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Evidence path correction

Files Created/Modified:

- `RUN0/reset/11-after-clear-relaunch.png` (moved from `runs/reset/`)
- `MOBILE_EXPLORER_PROGRESS.md` (change-log entry)

Implemented:
When the owner could not find the InjuredAndroid screenshots, found that this one screenshot had been saved one directory too high by a path error in my script, and moved it to the path the tracker already recorded.

How It Works:
The file was moved, not recreated, so its original creation time is kept.

Test Performed:
PIL decode (1080×2160) and viewed the image; confirmed no other evidence was missing.

Result:
PASS

Problems:
My script bug, now fixed in the record.

Next Action:
Phase 0 acceptance review.

Commit/Version:
N/A

## IMP-024

Timestamp: 2026-10-14 08:22:31 to 08:27 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Acceptance review: evidence audit and gap reproductions

Files Created/Modified:

- `RUN0/review/01-evidence-existence-audit.txt`, `02-…followup.txt`, `03-deadman-remote-ground-truth.txt`, `04-orphan-daemon-after-runner-sigkill.txt`, `06-lock-and-cleanup-raw-check.txt`, `07-preflight-feasibility-probe.txt`, `08-scope-claims-grep.txt`, `09-ac03-ac04-ac05-raw-recount.txt`, `10-state-snapshot-for-review.txt`, `11-code-sha256-current.txt`
- `MOBILE_EXPLORER_PROGRESS.md` (Section K, EV-039 to EV-043, OBS-015 to OBS-019)
- `setup/ARCHITECTURE.md`, `ENVIRONMENT_INVENTORY.md`, `ENVIRONMENT_CONFIG.yaml` (stale statements corrected)

Implemented:
Audited every evidence row against the files on disk; recomputed pass counts from raw JSON; took SIGKILL timing from the host's own file timestamps (the remote command lived exactly 11.00 s against an 11 s limit); reproduced a gap in which daemons survive a SIGKILLed runner; wrote the review section.

How It Works:
Host-side `pid` and `rc` file timestamps give timing independent of the dev VM's polling. The orphan-daemon test starts a harmless `sleep` daemon, kills the runner, and checks the daemon after the lease expires.

Test Performed:
Read-only audits plus one controlled reproduction using a harmless daemon.

Result:
PASS with findings — a daemon survived (OBS-015), the adapter was not bound to the locked device (OBS-016), the test file's hash differed from run 3's record, and stale documentation statements were found.

Problems:
The reproduction's test process was cleaned up by reaping only that test's run id.

Next Action:
Fix the exit-code classification.

Commit/Version:
N/A

## IMP-025

Timestamp: 2026-10-14 08:23:51 to 08:25:17 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Exit-code classification fix

Files Created/Modified:

- `phase0-tools/me_runner.py` (added `classify_exit`; status `remote_timeout_ambiguous`), `phase0-tools/test_runner_ac01.py` (added T12)
- `RUN0/review/05-exit124-before-fix.txt`, `me_runner.py.before-exitcode-fix`
- `RUN0/runner/run4-after-exitcode-fix/`, `run4-console.txt`
- `setup/TROUBLESHOOTING.md` (TS-018), `setup/CHANGELOG.md`

Implemented:
Reproduced that a command that itself exited 124 or 137 was reported as `remote_timeout`. Added a pure function: if the locally measured elapsed time is below the remote limit, the exit status is the command's own, so `nonzero_exit`; at or after the limit it is `remote_timeout_ambiguous` with an `ambiguous` flag. It is never reported as a timeout silently.

How It Works:
The remote `timeout` can only fire after the remote limit, and the local elapsed time always includes the remote lifetime. So an early 124 or 137 cannot be a timeout.

Test Performed:
Before and after live commands (`exit 124`, `exit 137`); a 9-case unit table; regression run 4.

Result:
PASS — run 4: 11/11 (the Appium tests T9 were skipped to avoid new Appium sessions).

Problems:
T9 had not been re-run on this code (done in IMP-028).

Next Action:
Fix OBS-015 and OBS-016.

Commit/Version:
N/A

## IMP-026

Timestamp: 2026-10-14 08:33:33 to 08:37 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Stale-run cleanup (OBS-015) and adapter/device binding (OBS-016) — code

Files Created/Modified:

- `phase0-tools/me_runner.py`, `phase0-tools/engine_appium.py`, `phase0-tools/test_runner_ac01.py` (modified); `phase0-tools/test_helper_orphan.py` (created)
- `RUN0/runner/code-before-obs015-016/` (previous versions with `sha256.txt`)

Implemented:
Fix 1: a heartbeat renews a 30 s lock lease every 5 s; all lock operations are serialized with `flock`; daemons run under a watcher that ends them when the lease lapses or after a maximum lifetime; an expired lock is no longer taken blindly, because the new run first reaps the stale run (ownership shown by the lock naming it, an expired lease and its `ME_RUN_ID` marker, never by process name) and then takes the lock only if it still names that run; forwards and device cleanup are persisted on the host for the successor; any ambiguity fails closed. Fix 2: the adapter takes its serial from the held lock and refuses to exist without one; any mismatched target is rejected before a command runs; device identity and discovered Android and ABI metadata are recorded in logs and results.

How It Works:
If a runner dies, its daemons end themselves within about the lease length; anything that escapes is reaped by the next run before it takes over. A device operation must name exactly the locked device.

Test Performed:
Syntax and `bash -n` checks of all remote scripts; escape-sequence check; smoke check (lock lifecycle, heartbeat renewal, daemon cleanup, mismatch rejection).

Result:
PASS — smoke check; the full regression follows in IMP-027 and IMP-028.

Problems:
The adapter's crash-simulation hook had to be changed to kill the Appium child of the daemon wrapper.

Next Action:
Run the full regression.

Commit/Version:
N/A

## IMP-027

Timestamp: 2026-10-14 08:37:39 to 08:42:53 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Regression run 5 (one failed test) and diagnosis

Files Created/Modified:

- `RUN0/runner/run5-obs015-016/` (`results.json`, `t14-diagnostic-rerun.txt`, `t14-owned-leftover-diagnosis.txt`, per-test folders), `run5-console.txt`

Implemented:
Ran the full suite against the new code.

How It Works:
The suite starts harmless run-owned daemons, simulates a runner crash with SIGKILL, and checks cleanup with independent SSH probes.

Test Performed:
Run 5, then two diagnostic reproductions of T14.

Result:
FAIL (preserved) — 18/19; T14 failed with an assertion that had no message.

Problems:
Diagnosis: the two run-owned processes still seen after the daemon's `sleep` ended were the daemon watcher in its 3 s kill grace. They exited on their own and nothing remained after takeover. It was a test timing error, not a leak (TS-021). The assertion was corrected to wait for all owned processes to be gone and to count the grace period.

Next Action:
Re-run the whole suite.

Commit/Version:
N/A

## IMP-028

Timestamp: 2026-10-14 08:45:08 to 08:50:38 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Regression run 6 (final)

Files Created/Modified:

- `RUN0/runner/run6-obs015-016-final/` (`results.json`, `00-critical-before.txt`, `99-critical-after.txt`, `code-sha256.txt`, `final-state-check.txt`, `t9c-reconnect.png`, per-test folders), `run6-console.txt`

Implemented:
Re-ran the complete suite, including T9 on the current runner.

How It Works:
After every test an ordinary `echo` control command confirms that the runner still works. Competing runs, decoys and a live second run test that only the stale run's resources are touched.

Test Performed:
19 tests: timeout, cancel, disconnect, runner SIGKILL, exclusive lock, owned-resource cleanup, input validation, exit-code classification, device identity (match and mismatch), lease-bound daemon self-termination, stale takeover with decoys, four fail-closed cases, heartbeat beyond the lease, Appium failure, crash and reconnect, protected-resource snapshot.

Result:
PASS — 19/19; control command OK after every test; protected snapshot identical.

Problems:
None in the run. Residual limits are recorded as OBS-020.

Next Action:
Document the fixes and record the observation statuses.

Commit/Version:
N/A

## IMP-029

Timestamp: 2026-10-14 between 08:51 and 08:56 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Documentation of the fixes; BLK-002 resolution (documentation only)

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-016 updated, EV-044 to EV-047, OBS-015/016 resolved, OBS-020/021, BLK-002 resolved, Section K.1)
- `setup/ARCHITECTURE.md`, `DECISIONS.md`, `TROUBLESHOOTING.md` (TS-019 resolved, TS-020, TS-021), `VALIDATION_CHECKLIST.md`, `ENVIRONMENT_CONFIG.yaml`, `ENVIRONMENT_INVENTORY.md`, `PREREQUISITES.md` (flock and related host tools), `INSTALLATION_GUIDE.md`, `CHANGELOG.md`

Implemented:
Recorded the code changes, the run 5 and run 6 results and the residual limits. Resolved BLK-002 because the owner's own task prompts state the canonical tracker path and the project root.

How It Works:
Each fix has an evidence reference, and the checklist rows 30–33 record what was demonstrated.

Test Performed:
YAML parse; link check; unrelated-tool text search; ID-uniqueness check.

Result:
PASS

Problems:
None.

Next Action:
Owner decision on Phase 0 closure.

Commit/Version:
N/A

## IMP-030

Timestamp: 2026-10-14 08:57:44 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Component:
Phase 0 closure record

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (Phase 0 set to `COMPLETE`; new Section L; Section K marked superseded; tasks 0.4 and 0.12 and the acceptance criteria updated)
- `setup/CHANGELOG.md`

Implemented:
On the owner's explicit instruction, set Phase 0 to `COMPLETE`, recorded the final dispositions for AC-0.1 to AC-0.6, the results of runs 1 to 6 (recomputed from each `results.json`), and the accepted limitations: escaped daemon children may persist until a later cleanup, an SSH outage longer than the lease may make a live run look stale, the lock does not coordinate with manual ADB users or other tools, real network drops, long sessions, other hosts, multiple devices and other adapters are untested, and the runner is a prototype outside the skill.

How It Works:
Section L is the final acceptance record. It lists what is not claimed so later phases do not inherit unproven assumptions.

Test Performed:
Diff of the tracker against the pre-closure copy (only the intended lines changed); phase statuses (Phase 0 `COMPLETE`, Phases 1–19 `NOT_STARTED`); code hashes compared with the run 6 record (identical); read-only check of the emulator, engines, backup and `~/.maestro`.

Result:
PASS

Problems:
The owner's list of limitations was narrower than the twelve recorded in Section K, so the remaining ones were carried forward as documented limitations of the closed phase. Phase 1 was not started.

Next Action:
Wait for the owner's instruction.

Commit/Version:
N/A

## IMP-031

Timestamp: 2026-10-15 01:37:48 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation (documentation, after closure)

Component:
Decision and implementation history files

Files Created/Modified:

- `Decision.md` (created)
- `Implementation_log.md` (created)

Implemented:
Created the two history files at the project root and wrote the Phase 0 history into them from the tracker, the evidence folders and file-creation times. The existing `setup/DECISIONS.md` (formal ADR-format records) was left unchanged.

How It Works:
`Decision.md` holds one entry per decision with reason, alternatives, tradeoff and reversibility. This log holds one entry per implementation step with the test and result. Both are append-only from here on.

Test Performed:
Cross-checked entry timestamps against file-creation times and the tracker; checked that no unrelated-tool name appears in either file.

Result:
PASS

Problems:
Several timestamps are ranges because the exact time was not recorded; this is stated per entry.

Next Action:
Append new entries as work continues. Wait for the owner's instruction before starting Phase 1.

Commit/Version:
N/A

## IMP-032

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Phase 1 start: tracker status and Phase 0 preservation manifests

Files Created/Modified:

- `MOBILE_EXPLORER_PROGRESS.md` (Phase 1 `IN_PROGRESS`, overview, handoff, change log session 18)
- `runs/phase1-2026-10-15/preservation/phase0-before.txt` (sha256 of 471 files under `phase0-tools/` and `runs/phase0-2026-10-13/`)
- `runs/phase1-2026-10-15/preservation/project-before-phase1.txt` (sha256 of 489 project files)
- `Decision.md` (DEC-029 to DEC-035)

Implemented:
Marked Phase 1 `IN_PROGRESS` (Phase 0 stays `COMPLETE`), fingerprinted all Phase 0 code and evidence plus the whole project, and recorded the first design decisions before writing code.

How It Works:
The fingerprints are SHA-256 lists taken before any Phase 1 file exists, so at the end the tests can prove Phase 0 code and evidence were not modified.

Test Performed:
Read the Phase 1 section, ADR-ME-007/009/010/013/014/015/016 and the runner/adapter source; checked host reachability (down); fingerprinted files.

Result:
PASS — fingerprints written; tracker updated; seven decisions logged. Host reachability: FAIL (ping down, `No route to host`), key loaded in the agent.

Problems:
The execution host is unreachable, so host-dependent validation is deferred (DEC-035).

Decision Reference:
DEC-029 to DEC-035

Evidence:
`runs/phase1-2026-10-15/preservation/`

Next Action:
Create the skill skeleton, then SKILL.md and reference files.

Commit/Version:
N/A

## IMP-033

Timestamp: 2026-10-15 03:17:26 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Skill skeleton, `SKILL.md` and reference files (interface contract drafted before the code)

Files Created/Modified:

- `mobile-explorer/SKILL.md` (created, 52 lines)
- `mobile-explorer/reference/interfaces.md`, `configuration.md`, `evidence-and-recovery.md` (created)
- `mobile-explorer/scripts/` (empty directory created)

Implemented:
Created the skill directory with exactly SKILL.md, scripts/ and reference/. SKILL.md holds concise instructions (what ME does and does not do, authorization rules, the five commands, the procedure, safety and failure handling); the three reference files hold the CLI/result/exit-code contract, the runner and engine-adapter interfaces, the configuration rules, the run-directory layout and schemas, the DFS rules, and recovery rules.

How It Works:
The documents are written first as the specification the code must satisfy. The agent runs `python3 -B mobile-explorer/scripts/me.py <command>`, reads the single JSON result on stdout, then reads the run directory under `runs/<run-id>/` (outside the skill).

Test Performed:
Counted entries in the skill root (SKILL.md, scripts, reference only); checked SKILL.md front matter (name, description) and length; no run output or `__pycache__` inside the skill.

Result:
PASS (structure only). The content is a contract: it describes code that does not exist yet and will be reconciled with the implementation after testing.

Problems:
The documents describe behaviour (commands, exit codes, schemas) that is not yet implemented or tested; nothing in them is a validation claim.

Decision Reference:
DEC-029, DEC-031, DEC-032, DEC-034

Evidence:
`mobile-explorer/`

Next Action:
Promote the Phase 0 runner and Appium adapter byte-identical into `scripts/`.

Commit/Version:
N/A

## IMP-034

Timestamp: 2026-10-15 03:17:44 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Promotion of the Phase 0 runner and Appium adapter into the skill

Files Created/Modified:

- `mobile-explorer/scripts/me_runner.py` (copied, unchanged)
- `mobile-explorer/scripts/engine_appium.py` (copied, unchanged)
- `phase0-tools/` (not modified)

Implemented:
After reviewing both files' interfaces and dependencies, copied `me_runner.py` and `engine_appium.py` into `scripts/` without any change. Review notes: the adapter imports only `RunnerError`, `DeviceMismatch` and `_adb` from the runner and reads `ME_ANDROID_SDK_ROOT`, `ME_ENGINES_DIR`, `ME_JAVA_HOME`; the runner reads `ME_SSH_ALIAS`, `ME_DEVICE_SERIAL`, `ME_ANDROID_SDK_ROOT`; both need the same directory on `sys.path`; the adapter raises a bare `KeyError` if the SDK variable is missing, so the new configuration loader must validate and export the values first; device-identity enforcement (`DeviceMismatch`, no lock means no adapter), the lock/heartbeat, stale-run reaping and cleanup order live in the runner and are not altered.

How It Works:
The new modules import these two files unchanged and add behaviour around them (config loader, CLI, explorer, a subclass of the adapter for UI operations). Because the copies are byte-identical, the Phase 0 evidence for this code (run 6: 19/19) still describes the code that ships in the skill, and a hash comparison detects drift.

Test Performed:
`cmp` of both files against `phase0-tools/`; SHA-256 compared with `runs/phase0-2026-10-13/runner/run6-obs015-016-final/code-sha256.txt` (me_runner `35c4735c55a3f680`, engine_appium `31120f130d975d73`).

Result:
PASS — byte-identical and equal to the run 6 record. Behavioural re-validation of the promoted code (Phase 0 suite against `scripts/`) still has to be run and needs the host; see DEC-035.

Problems:
None. The runner suite has not yet been run against the promoted copies.

Decision Reference:
DEC-030

Evidence:
`mobile-explorer/scripts/`; hashes in `runs/phase1-2026-10-13`-style bundle: `runs/phase1-2026-10-15/preservation/`

Next Action:
Write the configuration loader, run-directory writer and CLI core.

Commit/Version:
N/A

## IMP-035

Timestamp: 2026-10-15 03:17:56 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Errata for IMP-034 (Evidence field wording)

Files Created/Modified:

- `Implementation_log.md` (this appended entry only; IMP-034 is left as written)

Implemented:
IMP-034's Evidence field contains the phrase "hashes in `runs/phase1-2026-10-13`-style bundle", which does not name a real path. Correct evidence locations for IMP-034: the Phase 0 hash record `runs/phase0-2026-10-13/runner/run6-obs015-016-final/code-sha256.txt` and the Phase 1 preservation fingerprints `runs/phase1-2026-10-15/preservation/`. The rest of IMP-034 stands.

How It Works:
Corrections are appended as new entries; earlier entries are never rewritten.

Test Performed:
Compared the cited paths with the files on disk.

Result:
PASS — both corrected paths exist.

Problems:
None.

Decision Reference:
DEC-030

Evidence:
`runs/phase0-2026-10-13/runner/run6-obs015-016-final/code-sha256.txt`; `runs/phase1-2026-10-15/preservation/`

Next Action:
Continue with the configuration loader.

Commit/Version:
N/A

## IMP-036

Timestamp: 2026-10-15 03:23:56 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Configuration loader, run-directory writer and CLI entry point

Files Created/Modified:

- `mobile-explorer/scripts/me_config.py` (created)
- `mobile-explorer/scripts/me_run.py` (created)
- `mobile-explorer/scripts/me.py` (created: `doctor`, `devices`, `select`, `explore`)

Implemented:
Wrote the standard-library configuration loader (environment + optional JSON file; fail-closed validation; unknown and secret-like keys rejected; SSH alias may not start with `-`; runs directory must be outside the skill), the per-run directory writer (fresh directory per run, atomic JSON writes, `manifest.json`, `actions/actions.jsonl`, `logs/run.log`, `errors/`), and the CLI with one JSON result per command and the exit-code table from `reference/interfaces.md`. `explore` requires `--authorized` for a real device, takes the device through the same pure selection policy as `select`, verifies the package is installed (never installs), resolves the launcher activity read-only, and always finalizes `manifest.json` and runner events on every exit path.

How It Works:
`me_config.load()` collects every problem and raises `ConfigError`; `apply_env()` exports validated values for the promoted runner/adapter. `choose_device()` is a pure function: explicit serial (must be present and ready), else the only ready device; none or several is an error. `explore` runs inside `RunScope.session()` for real engines (exclusive device lock, heartbeat, cleanup) and installs SIGINT/SIGTERM handlers itself for the simulated engine.

Test Performed:
Smoke runs only (not the formal tests yet): `doctor` with no configuration; `doctor --skip-remote` with a minimal valid configuration; `explore --engine simulated` into a temp directory; checked that no `__pycache__` is created inside the skill.

Result:
PASS (smoke): missing config gave exit 64 with both problems listed; `doctor --skip-remote` exit 0; simulated `explore` exit 0 and a complete run directory. Formal tests follow.

Problems:
Real-device paths of `me.py` (`doctor`, `devices`, `select`, live `explore`) are written but not yet exercised: the host is unreachable.

Decision Reference:
DEC-032, DEC-033, DEC-034

Evidence:
`mobile-explorer/scripts/`; smoke output was written to a temporary directory outside the project

Next Action:
Write the engine interface, DFS core, simulated engine and Appium engine (done next, IMP-037).

Commit/Version:
N/A

## IMP-037

Timestamp: 2026-10-15 03:23:56 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Engine interface, DFS core, simulated engine and Appium UI engine

Files Created/Modified:

- `mobile-explorer/scripts/me_engine.py` (created)
- `mobile-explorer/scripts/me_explorer.py` (created)
- `mobile-explorer/scripts/me_sim.py` (created)
- `mobile-explorer/scripts/ui_appium.py` (created)

Implemented:
Defined the `UIEngine` interface and the engine-independent hierarchy parser and state fingerprint; wrote the minimal DFS core that imports only that interface; wrote a simulated engine (scripted app with cycles, a dead end, a destructive and a risky button, a text input, a flaky element, an external-app transition and selectable BACK behaviour); wrote `AppiumUI`, a subclass of the unchanged promoted `AppiumAdapter` that adds observe/tap/back/activate. Two defects were found and fixed during the smoke run: the simulator gave screens without interactive elements no app-owned node, so the parser classified them as having left the app (a real hierarchy always has such nodes); and the restore details were not written into the action records.

How It Works:
The explorer takes the first untried tap from the current state, descends into a new state, and when a state has no untried actions backtracks with BACK, verifying the state fingerprint; if BACK does not restore it, it re-activates the app and replays the recorded path (taps only); if that fails the run ends as `recovery_failed` with partial results. Budgets end the run as partial. Destructive, risky and text-input elements are recorded and skipped.

Test Performed:
Smoke run of the explorer on the simulated `demo` scenario, then reading `states/`, `actions/actions.jsonl` and `traversal.json`.

Result:
PASS (smoke): 9 states, depth 3 reached (S1→S2→S3→S4) before the sibling action, 8 backtracks, 1 left-app recovery (`back+activate`), 1 failed action recorded without a retry, 3 skipped actions with reasons. The Appium UI engine is NOT yet exercised against a device.

Problems:
The defects above were fixed before the formal tests. `mobile: clickGesture` and `mobile: getCurrentActivity` have not been exercised on a device; the activity falls back to `None` if unsupported.

Decision Reference:
DEC-031, DEC-034

Evidence:
`mobile-explorer/scripts/`

Next Action:
Write the formal offline test suite and the regression harness for the promoted runner.

Commit/Version:
N/A

## IMP-038

Timestamp: 2026-10-15 03:29:13 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Offline validation suite for the skill (`tests/phase1/test_skill_offline.py`) and real-host probe

Files Created/Modified:

- `tests/phase1/test_skill_offline.py` (created, 18 tests)
- `runs/phase1-2026-10-15/offline-tests-run1/` (18 tests: 17 passed, 1 failed — preserved)
- `runs/phase1-2026-10-15/offline-tests-run2-final/` (final: 18/18)
- `runs/phase1-2026-10-15/real-host-probe/` (host status and `doctor` against the real alias)

Implemented:
Wrote an 18-test offline suite outside the skill: skill structure and SKILL.md; syntax, imports and absence of hardcoded device/host values; byte-identity of the promoted runner/adapter with Phase 0 and with the run 6 hash record; configuration validation and precedence; CLI configuration and authorization errors; unavailable-runner behaviour; device parsing and selection policy; adapter identity enforcement with a stub scope; the promoted lock scripts run locally against a temporary HOME (acquire, busy, heartbeat, release, stale, takeover, ambiguous); the promoted reap script and both daemon layers run locally (owned processes killed, another run's process and a same-named decoy untouched); hierarchy parser and fingerprint; DFS on the simulated app (order differs from BFS, depth sequence 0,1,2,3 before the first backtrack, skipped and never-tapped actions, no blind retry, budgets and depth limits, replay recovery, `recovery_failed`); failure reporting and SIGTERM interruption with partial results; run output outside the skill with schemas and distinct runs; Phase 0 code and evidence fingerprints unchanged.

How It Works:
Each test records its result and key numbers in `results.json`. The lock, reap and daemon tests execute the exact script text from the promoted `me_runner.py` with `bash -s` and a temporary HOME, so lock semantics are exercised without the host. CLI tests run `me.py` as a subprocess with a cleaned environment and check exit codes and the JSON result. Run output goes to the evidence directory, never into the skill.

Test Performed:
Run 1, then run 2 after fixing the test defect (DEC-036). Additionally ran `me.py doctor` against the real alias while the host was down.

Result:
Run 1: 17 passed, 1 failed (T17: test defect, see DEC-036). Run 2: 18 passed, 0 failed (27.5 s). Real alias `doctor`: exit 69, `runner_unavailable`, SSH error 'No route to host' attached. Unavailable-runner tests returned exit 69 in about 0.4 s for `doctor`, `devices`, `select` and `explore`; the failed `explore` still produced a run directory with `status: failed`.

Problems:
These tests do not touch a device. Phase 0 runner behaviour against the real host, live device discovery/selection, adapter lock behaviour on the host and a real-app exploration are NOT yet tested because the host is unreachable (DEC-035).

Decision Reference:
DEC-035, DEC-036, DEC-030, DEC-031, DEC-032, DEC-033, DEC-034

Evidence:
`runs/phase1-2026-10-15/offline-tests-run1/`, `runs/phase1-2026-10-15/offline-tests-run2-final/`, `runs/phase1-2026-10-15/real-host-probe/`

Next Action:
Prepare the host-dependent tests and the Phase 0 regression harness for the promoted code; run them when the host returns.

Commit/Version:
N/A

## IMP-039

Timestamp: 2026-10-15 03:30:54 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Host-dependent tests prepared (NOT run): live skill tests and Phase 0 runner regression against the promoted code

Files Created/Modified:

- `tests/phase1/test_skill_online.py` (created: 8 tests O1–O8)
- `tests/phase1/test_runner_regression.py` (generated from `phase0-tools/test_runner_ac01.py`; only path lines differ)
- `tests/phase1/test_helper_orphan.py` (copy of the Phase 0 helper, import path changed)
- `tests/phase1/README-regression.txt`

Implemented:
Wrote the live tests: `doctor` against the real host, `devices` with runtime metadata, `select` (automatic, explicit, missing serial; no lock taken), a real exploration of an installed, authorized app with small budgets (device identity and metadata in the manifest, at least two states, valid screenshots, host state unchanged), refusal of a package that is not installed (lock released), refusal while another ME session holds the device lock (holder untouched), SIGTERM during a real run (partial results, full cleanup), and a final host-state comparison. Generated the Phase 0 runner suite against `mobile-explorer/scripts/` by changing only the import and helper path lines (verified with `diff`), so coverage is identical (19 tests).

How It Works:
Both suites probe the host read-only before and after, use only the skill's own commands (taps inside the target app, BACK, activate) and compare locks, forwards, UiAutomator2 server processes, Appium processes, run-owned processes, package count, qemu pid, engines, backup and `~/.maestro`. The online suite exits 2 and runs nothing if the host is unreachable.

Test Performed:
Syntax check only. The host was unreachable (`No route to host`) at 03:28 and 03:30 EDT on 2026-10-15.

Result:
NOT RUN — no host-dependent test result exists yet. Nothing in this entry is a validation claim.

Problems:
Phase 1 acceptance requires these tests (live interface invocation on a device, adapter/lock behaviour on the host, Phase 0 regression against the promoted code). They are pending the host.

Decision Reference:
DEC-035

Evidence:
`tests/phase1/`

Next Action:
Reconcile the skill documents with the implementation, update the tracker, setup records and logs, then retry the host.

Commit/Version:
N/A

## IMP-040

Timestamp: 2026-10-15 03:32:14 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Documentation reconciliation and formal records for Phase 1

Files Created/Modified:

- `mobile-explorer/reference/interfaces.md`, `mobile-explorer/reference/evidence-and-recovery.md` (reconciled with the code)
- `MOBILE_EXPLORER_PROGRESS.md` (Phase 1 record, ADR-ME-017 proposed, EV-048–EV-051, OBS-022–OBS-026, change log session 19, handoff)
- `setup/DECISIONS.md` (ADR-ME-017), `setup/CHANGELOG.md`, `setup/ENVIRONMENT_CONFIG.yaml` (`skill:` section)
- `Decision.md` (DEC-037 errata)

Implemented:
Brought the skill's contract documents into line with what was actually built (options, error codes, the `doctor --skip-remote` option, the test-only simulated options, trace events, restore methods, the invocation-by-path and activation note). Recorded the Phase 1 implementation and validation status, evidence, observations and a proposed ADR in the tracker and setup records, stating plainly that no host-dependent test has run.

How It Works:
The tracker states the validated and unvalidated parts separately: offline 18/18 with evidence paths; host-dependent tests prepared, not run; limitations (a)–(d) listed.

Test Performed:
YAML parse of `ENVIRONMENT_CONFIG.yaml`; checked phase counts and ID uniqueness in the tracker (no duplicate EV or ADR ids); SKILL.md and reference line counts.

Result:
PASS (documentation consistency); no new validation claims.

Problems:
None.

Decision Reference:
DEC-037, ADR-ME-017 (proposed)

Evidence:
`MOBILE_EXPLORER_PROGRESS.md`, `setup/`, `mobile-explorer/reference/`

Next Action:
Retry the host; run the host-dependent suites if it is reachable; final consistency audit of the new records.

Commit/Version:
N/A

## IMP-041

Timestamp: 2026-10-15 03:38:18 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Final verification pass for this session and bounded wait for the host

Files Created/Modified:

- `runs/phase1-2026-10-15/offline-tests-run3-post-docs/` (re-run of the full offline suite after the documentation edits)

Implemented:
Re-ran the whole offline suite after reconciling the documents; compared all 471 Phase 0 files and the project against the fingerprints taken at the start of Phase 1; audited the new IMP/DEC entries for sequence, fields, references and the unrelated-tool rule; waited up to five minutes (03:32–03:37 EDT) for the execution host.

How It Works:
The final suite checks the skill's structure and contents again, so documentation edits cannot silently break the contract; the fingerprint comparison proves that only intended files changed.

Test Performed:
Offline suite run 3; fingerprint comparison; log audit script; polling `ssh mobile-explorer-host echo ssh_ok` every 10 s for 290 s.

Result:
PASS — suite 18/18; Phase 0 files identical (471); only `Decision.md`, `Implementation_log.md`, the tracker and three `setup/` files were modified, and 18 files were added (skill and tests); no removals. Log audit: DEC-001–DEC-037 and IMP-001–IMP-041 sequential, new entries complete, one dangling forward reference (DEC-035 names IMP-044) already corrected by DEC-037. Host: STILL UNREACHABLE after the wait (`No route to host`).

Problems:
Host-dependent validation could not run (OBS-022). Phase 1 acceptance is therefore not met.

Decision Reference:
DEC-035, DEC-037

Evidence:
`runs/phase1-2026-10-15/offline-tests-run3-post-docs/`, `runs/phase1-2026-10-15/preservation/`

Next Action:
When the host answers, run `tests/phase1/test_skill_online.py` and `tests/phase1/test_runner_regression.py`, record the results, then ask the owner to review. Phase 2 is not started.

Commit/Version:
N/A

## IMP-042

Timestamp: 2026-10-15 06:40:28 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
First live run of the skill on the authorized app `b3nac.injuredandroid` (real emulator)

Files Created/Modified:

- `runs/phase1-2026-10-15/live-run-injuredandroid/` (host snapshots, `doctor`/`devices`/`select` results, explore result and log, run directory `runs/me-20261015T063513-24f8a40e/`)
- `runs/phase1-2026-10-15/live-run-injuredandroid/code-used-for-live-run/` (the two scripts changed afterwards, with hashes of all scripts)

Implemented:
Took a read-only host snapshot, ran `doctor`, `devices` and `select`, then `explore --package b3nac.injuredandroid --authorized --serial <selected> --max-depth 2 --max-actions 12 --max-states 10 --max-seconds 300`, then a second host snapshot.

How It Works:
The skill discovered the device and its metadata at runtime, took the exclusive device lock, started Appium on the host, opened the app, and explored depth-first: main screen, then the menu (Settings screen at depth 2), XSSTEXT, and Flag One to Flag Four screens, backing out each time. Text inputs and SUBMIT buttons were recorded and skipped. It stopped at the 12-tap limit, saved everything and released the lock.

Test Performed:
Real run, 06:35:13 to 06:37:07 EDT 2026-10-15. Checked all 8 screenshots (valid 1080x2160 PNGs, viewed), the states, actions and traversal files, and compared host state before and after.

Result:
PASS (live): `doctor` 7/7 checks passed; `devices` and `select` returned emulator-5554 with Android 10 / API 29 / x86_64 / model discovered at runtime; `explore` exit 3 `partial` (`budget_actions`): 8 states, 12 taps (7 new states, 5 no-change), 5 backtracks, max depth 2, 4 risky and 4 input elements skipped with reasons, 6 elements skipped for budget. Host state before and after identical (package count 184, no locks, forwards, Appium or UiAutomator2 server processes, emulator process unchanged); the only difference is that the app was left open on its Flag Four screen.

Problems:
Findings: (1) the Settings screen contains `CLEAR FLAGS`, not caught by the old pattern (fixed, IMP-043); (2) text-less menu items collapsed into one candidate and bypassed the safety check (fixed, IMP-043); (3) the run covered 8 screens only and never scrolls, so Flag Five and later items were not opened (budget) and later list items would need scrolling (not implemented); (4) the app was left on a flag screen, not on the launcher.

Decision Reference:
DEC-038, DEC-031, DEC-034

Evidence:
`runs/phase1-2026-10-15/live-run-injuredandroid/`

Next Action:
Fix the defects above, re-run the offline suite, then run the remaining host tests (lock refusal, package-not-installed, interruption, Phase 0 regression).

Commit/Version:
N/A

## IMP-043

Timestamp: 2026-10-15 06:40:28 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Fix of the two live-run findings: destructive `clear` pattern and element labels

Files Created/Modified:

- `mobile-explorer/scripts/me_engine.py` (label for text-less containers; label in key and fingerprint)
- `mobile-explorer/scripts/me_explorer.py` (pattern includes `clear`; label used by the policy and recorded)
- `mobile-explorer/SKILL.md`, `mobile-explorer/reference/evidence-and-recovery.md` (documented)
- `tests/phase1/test_skill_offline.py` (new T19)
- `runs/phase1-2026-10-15/offline-tests-run4-after-live-findings/`

Implemented:
Added a `label` to every interactive element (own text or description, else the text of its descendants), used it in the element key, the state fingerprint and the safety policy, and added `clear` to the destructive pattern. Added test T19 that reproduces both findings.

How It Works:
A menu item now shows as 'Settings' or 'Contact' and is a separate candidate; a button or container whose visible text contains delete, erase, reset, clear, log out and similar words is always skipped and recorded with the reason.

Test Performed:
Offline suite run 4 (now 19 tests); T19 checks descendant labels, distinct keys and fingerprints for different menus, the exact tapped and skipped sets for a mixed screen, and positive and negative examples of the pattern.

Result:
PASS — 19/19. The live run in IMP-042 used the code before this change (copies kept); no second live run has been done with the fixed code.

Problems:
The fixed code has not been re-run on the device. Fingerprints of the same screens differ from the first live run.

Decision Reference:
DEC-038

Evidence:
`tests/phase1/test_skill_offline.py`, `runs/phase1-2026-10-15/offline-tests-run4-after-live-findings/`

Next Action:
Run the remaining host tests: package-not-installed refusal, device-busy refusal, interruption, and the Phase 0 runner regression against the promoted code.

Commit/Version:
N/A

## IMP-044

Timestamp: 2026-10-19 03:51:48 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Skill-led runtime workflow, uncapped defaults and safety classifier correction

Files Created/Modified:
mobile-explorer/SKILL.md; reference/interfaces.md; reference/evidence-and-recovery.md; scripts/me.py; scripts/me_explorer.py; tests/phase1/test_skill_offline.py; runs/phase1-2026-10-19/skill-workflow-034647-78577b/

Implemented:
Read the supplied SE skill as reference only; clarified agent/runtime ownership, normal invocation without cap flags, monitoring and evidence review. CLI/library cap defaults now None, serialized as null; supplied caps are positive finite overrides. DFS continues until eligible observed actions are exhausted; retains visited-state handling, cancellation and command/recovery bounds. Corrected safety classification to inspect all three fields. Added T20 (uncapped CLI metadata and 75-level/76-state/75-action chain with simulated elapsed time beyond old 300s limit) and T21 (real DFS loop with tap spy, destructive text/description excluded even with allow_risky). Preserved baseline copies/hashes outside the skill. No live run; no SE, Phase 0 or promoted runner/adapter modifications.

How It Works:
Agent follows SKILL.md and calls existing Python runtime; deterministic DFS remains in code. Optional caps support controlled tests, never silently added for normal runs. The inherited 1800s daemon guard is explicitly documented as a long-session limitation.

Test Performed:
Full offline suite attempt 1; skill-creator quick_validate.py; synthetic pre/post classifier reproduction against saved baseline.

Result:
Attempt 1: 20/21; T20 test assertion failed because its fake clock advanced only when read, and uncapped traversal does not read the clock for budget checks. Actual chain reached depth 75 with 76 states and 75 actions. Corrected the test to advance time on observe; no runtime correction required for this failure. Skill validator passed. Baseline admits destructive content-description control; corrected code skips it.

Problems:
Failure evidence retained under offline-run1. No current real-device, Claude Code invocation, or long-session validation. Safety keyword heuristics and O7 Dark Mode toggle risk remain limitations.

Decision Reference:
DEC-039, DEC-040

Evidence:
EV-054; runs/phase1-2026-10-19/skill-workflow-034647-78577b/offline-run1/; safety-reproduction.json; skill-validation.txt; before/; before-sha256.json

Next Action:
Fresh full offline rerun after the test-clock correction (IMP-045).

Commit/Version:
N/A

## IMP-045

Timestamp: 2026-10-19 03:51:48 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Fresh full offline validation and project record reconciliation

Files Created/Modified:
runs/phase1-2026-10-19/skill-workflow-034647-78577b/offline-run2/; Decision.md; Implementation_log.md; MOBILE_EXPLORER_PROGRESS.md; setup/DECISIONS.md; setup/CHANGELOG.md

Implemented:
Reran the full suite in a fresh output directory after correcting the T20 fake clock. Updated current workflow/status and evidence records; retained all old evidence. Phase 1 remains IN_PROGRESS and Phase 2 not started.

How It Works:
Tests exercise uncapped defaults beyond old numeric caps, explicit scoped caps, simulated DFS/recovery/interruption, output schemas, safety tap exclusion and preservation of Phase 0.

Test Performed:
ME_TEST_OUT=/home/kali/Desktop/Mobile Exploration/runs/phase1-2026-10-19/skill-workflow-034647-78577b/offline-run2 python3 -B tests/phase1/test_skill_offline.py

Result:
PASS 21/21, suite exit 0. T20 depth 75 / 76 states / 75 actions, 75 backtracks; fake time advances on observations beyond old time cap. T21 zero destructive taps in two allow_risky variants. T18 all 471 Phase 0 baseline files match; T3 promoted runner/adapter byte-identical. Skill validator passed. No live suite or promoted-runner host regression executed.

Problems:
Remaining Phase 1 host validation/acceptance gates unchanged. Agent-driven skill invocation is documented but not independently exercised in Claude Code. Appium daemon lifetime 1800s, configurable port plumbing, unsupported scrolling/input/auth and unsafe setting-toggle candidates remain explicitly unresolved.

Decision Reference:
DEC-039, DEC-040; ADR-ME-017 (proposed)

Evidence:
EV-054; runs/phase1-2026-10-19/skill-workflow-034647-78577b/offline-run2/results.json; console.txt; exit-code.txt; preservation and source fingerprints in the same evidence group.

Next Action:
Prepare a safe focused live-validation scenario that cannot toggle settings; verify connectivity/device and run required live/refusal/interruption/runner checks when available. Obtain owner approval for Phase 1 closure only after evidence and acceptance agree.

Commit/Version:
N/A


Timestamp: 2026-10-19 05:33:17 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Appium plumbing, live-test safety, offline tests (host unreachable)

Files Created/Modified:
mobile-explorer/scripts/me_config.py; ui_appium.py; me.py; mobile-explorer/reference/configuration.md; tests/phase1/live_safety.py (new); tests/phase1/test_skill_online.py (rewritten, not yet run); tests/phase1/test_skill_offline.py (T22-T27); Decision.md; Implementation_log.md

Implemented:
make_appium_engine factory passes ports and daemon lifetime; ME_APPIUM_DAEMON_MAX_SECONDS added; live suite uses deny filter, evidence-based sync, ownership cleanup, preflight and before/after comparison; offline tests added for port/daemon plumbing, archived-hierarchy identity and replay-spy safety, hidden destructive descriptions, live-suite helpers.

How It Works:
Replay tests feed archived real hierarchies S0001-S0003 to the explorer with a spy engine; no device and no Contact/Settings navigation on a real device.

Test Performed:
ME_TEST_OUT=runs/phase1-2026-10-19/validation-052405-381fd4/offline-1-after-changes (26/27, T27 static check too strict: finally count) then offline-2-after-changes after relaxing it to >=2 (the suite has two finally blocks).

Result:
Offline attempt 1: 26 passed, 1 failed (retained). Attempt 2: 27/27 passed. T25 shows default policy never taps CLEAR FLAGS (also with allow_risky) but does tap the Dark Mode switch; the live filter keeps the Settings screen unreachable. T3 promoted files byte-identical. Host unreachable (ping 100% loss; ssh agent has no identities): online suite and 19 promoted-runner regressions NOT RUN.

Problems:
Host/emulator validation blocked; long-session operation unproven; default policy tap on setting toggles remains.

Decision Reference:
DEC-041

Evidence:
EV-055; runs/phase1-2026-10-19/validation-052405-381fd4/offline-1-after-changes; offline-2-after-changes; preflight/

Next Action:
When the host is up and the key loaded: run the online suite and regressions into fresh evidence directories.

Commit/Version:
N/A


Timestamp: 2026-10-19 06:25:36 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Host validation: online suite, promoted-runner regressions, T9a investigation

Files Created/Modified:
tests/phase1/test_skill_online.py (fresh_app_start added); evidence under runs/phase1-2026-10-19/validation-052405-381fd4/ (preflight/03-04, online-1, online-2, regression-1, regression-2-t9a-repro, offline-3-final); Decision.md; Implementation_log.md; MOBILE_EXPLORER_PROGRESS.md

Implemented:
Host connectivity restored by owner (Wi-Fi/bridge fix); read-only inspection confirmed alias, SDK, JDK, device emulator-5554, target installed, no locks, no automation. Ran online suite and 19 regressions on the promoted code.

How It Works:
Online suite uses the deny filter, evidence-based SIGTERM sync and ownership cleanup. Regressions run unmodified against mobile-explorer/scripts.

Test Performed:
online-1 (8/9, O8 failed: app left on a sub-screen by O5, test-sequence defect, retained); online-2 after fresh_app_start: 9/9. regression-1: 18/19, T9a failed (owned=1). regression-2 (accidental full re-run through my probe): 19/19. Isolated T9a loop: 10 runs, 3 showed owned=1 that cleared in 1.2-1.3 s. offline-3-final 27/27.

Result:
Online 9/9: default uncapped filtered run completed 12 states / 20 taps with no forbidden tap; cap exit 3; missing-app refusal exit 64; busy refusal exit 75 with holder untouched; SIGTERM exit 130 with 3 states / 8 actions partial evidence and full cleanup; before/after comparison no differences. Regressions: not a clean pass (first run 18/19). Protected resources intact afterwards (device, app installed, no locks/forwards/owned/appium/ui2, emulator process running, engines, backups, ~/.maestro present; promoted files byte-identical). My probe module import created a decoy sleep process (pid 204314), removed by exact pid+marker.

Problems:
Intermittent T9a (OBS-017). Explorer starts from whatever app screen is showing. Long-session operation unproven. Default policy may tap setting toggles. Claude-skill-led invocation not exercised in this turn.

Decision Reference:
DEC-042

Evidence:
EV-056; runs/phase1-2026-10-19/validation-052405-381fd4/online-2/out/results.json; regression-1/console.txt; regression-2-t9a-repro/t9a-isolated-loop.txt

Next Action:
Owner decision on T9a (bounded wait vs promoted-runner fix) and on Phase 1 closure.

Commit/Version:
N/A


## IMP-048

Timestamp: 2026-10-19 07:08:25 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Record identifier repair (errata for IMP-046/047, DEC-041/042 and the OBS-017 collision)

Files Created/Modified:
Decision.md; Implementation_log.md; MOBILE_EXPLORER_PROGRESS.md (current references only); setup/CHANGELOG.md

Implemented:
Inspected both logs before allocating: Decision.md has 40 numbered headings (DEC-001..DEC-040) and 42 Timestamp lines, Implementation_log.md has 45 numbered headings (IMP-001..IMP-045) and 47 Timestamp lines. The sections stamped 2026-10-19 05:33:17 EDT and 06:25:36 EDT are DEC-041/DEC-042 and IMP-046/IMP-047 respectively (written without headings). Appended DEC-043 with the mapping and the OBS-017 -> OBS-031 correction. Updated the tracker's current EV-056 row and observation line and the changelog line to OBS-031.

How It Works:
Mapping by timestamp and by the cross-references already inside the sections (DEC-041 cites IMP-046/EV-055; DEC-042 cites IMP-047/EV-056; IMP-046 cites DEC-041; IMP-047 cites DEC-042).

Test Performed:
Identifier uniqueness and cross-link check (see the later verification entry).

Result:
Mapping recorded; no earlier text edited; Phase 0 acceptance history untouched.

Problems:
Earlier sections remain without headings by design.

Decision Reference:
DEC-043

Evidence:
Decision.md; Implementation_log.md; grep output of headings/timestamps preserved in the validation evidence group (record-ids/).

Next Action:
Verify uniqueness and cross-links after all entries of this session are written.

Commit/Version:
N/A


## IMP-049

Timestamp: 2026-10-19 08:46:42 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
T9a diagnosis and REAP correction (promoted me_runner.py, REAP script only)

Files Created/Modified:
mobile-explorer/scripts/me_runner.py (REAP only); tests/phase1/baseline/me_runner.promoted-before-reap-fix.py (new baseline, sha256 35c4735c55a3f68041cb333d14eb0526ca24e491d61e40f052b44a7ce88d9f37); tests/phase1/test_skill_offline.py (T3 now: engine_appium identical, runner differs from Phase 0 only in REAP; T28 new); runs/phase1-2026-10-19/validation-064613-fe341e/diagnostics/t9a_probe.py and preflight.py (outside the skill, import-safe)

Implemented:
Host-side /proc sampler during the T9a sequence capturing pid, ppid, state, start time, comm, cmdline, socket count and lock owner for processes with this run's marker only. Diagnosis iteration 1 (6 runs): 1 reproduction, leftover sleep 2 pid 247052 ppid 1 state S sockets 0, alive after the lock showed FREE; REAP had reported found=3 survivors=0. Corrected REAP rescans (up to 5 passes). New sha256 of me_runner.py 23bf1ee1c3d01e0bfb4ede4e207d2c3a6ebebdc74605e14ffe3cb19d3f2f53ce; engine_appium.py 31120f130d975d73d648f7df62d3250a145c50d91d3c6a2d8cf7479a29d62543 unchanged.

How It Works:
REAP: scan, TERM, wait, KILL stragglers, rescan; processes forked by a stopping parent are caught by the next pass; survivors come from the last fresh scan.

Test Performed:
T28 offline (deterministic: TERM-handler parent forks a marked child): pre-change REAP reports survivors=0 with 1 orphan alive; corrected REAP passes=2 and removes it, other runs' and unmarked same-name processes untouched. Live after fix: 20 diagnostic iterations, owned=0 at the assertion probe in 20/20, 0 samples with a run-owned process after lock release (only the cleanup hook's own force-stop command, seen while the lock was held). Regression run 3: 19/19 with T9a-c, T14/T15 helpers, T11 protected-resources check.

Result:
Before: T9a failed in 1 of 2 full runs; owned=1 in 3/10 isolated runs and 1/6 diagnostic runs. After: 0/20 plus 19/19. Failed attempts retained: offline-A (NameError in T28 cleanup, my test bug; two test-owned sleeps removed by exact pid), regression-1/regression-2 earlier.

Problems:
Not proven for a process that ignores SIGKILL. 20/20 bounds the rate but is not a proof of zero.

Decision Reference:
DEC-044

Evidence:
EV-057; runs/phase1-2026-10-19/validation-064613-fe341e/t9a-diagnosis-1, t9a-diagnosis-2-after-fix, regression-3

Next Action:
Owner review of the promoted-file change.

Commit/Version:
N/A

## IMP-050

Timestamp: 2026-10-19 08:46:42 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Toggle policy, honest preference probe, interruption accounting, offline tests

Files Created/Modified:
mobile-explorer/scripts/me_engine.py (toggle flag); me_explorer.py (skipped_state_change, in-flight records, summary fields); me.py (summary kept on interruption); tests/phase1/test_skill_online.py (prefs statuses and verdict, fresh_app_start, O10, stronger O8); tests/phase1/test_skill_offline.py (T25 updated, T29, T30, T27 extended)

Implemented:
Items described in DEC-045, DEC-046, DEC-047.

How It Works:
Archived Settings XML: Dark Mode OFF (android.widget.Switch, checkable) is skipped_state_change, CLEAR FLAGS (destructive) skipped_destructive, Settings navigation still tapped; allow_risky changes neither. Interruption: in-flight record plus identical counts in CLI, manifest and traversal.

Test Performed:
Offline 30/30 (offline-F-final). Attempts retained: offline-A 27/28 (T28 NameError in my test cleanup), offline-B 28/28, offline-C 29/30 (T30: my test expected an in-flight action during a between-action backtrack), offline-D 30/30, offline-E 30/30.

Result:
T25: default policy never taps Dark Mode or CLEAR FLAGS (also with allow_risky) and still reaches the Settings screen; the Phase 1 gap recorded in DEC-041 is closed for metadata-detectable toggles. T30: counts agree after handled interruption in simulated runs and a real SIGTERM CLI run.

Problems:
Controls without toggle metadata cannot be recognised. The live suite keeps its extra filter as defence in depth; the new policy was NOT validated on the device by reaching Settings (not authorised).

Decision Reference:
DEC-045, DEC-046, DEC-047

Evidence:
EV-057; runs/phase1-2026-10-19/validation-064613-fe341e/offline-F-final

Next Action:
None beyond owner review.

Commit/Version:
N/A

## IMP-051

Timestamp: 2026-10-19 08:46:42 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Live validation on host: online suite, regressions, skill-led invocation, lifetime mechanics, interruption reconciliation

Files Created/Modified:
Evidence under runs/phase1-2026-10-19/validation-064613-fe341e/; docs: SKILL.md, reference/*.md, setup/ENVIRONMENT_CONFIG.yaml, setup/ARCHITECTURE.md; Decision.md; Implementation_log.md; MOBILE_EXPLORER_PROGRESS.md; setup/CHANGELOG.md; setup/TROUBLESHOOTING.md

Implemented:
Preflight (read-only) before every live session; online suite attempts online-3 (9/10), online-4 (9/10), online-5 (10/10); regression-3 19/19; three skill-led invocations; documentation reconciled (DEC-048).

How It Works:
online-3 O4 failed: Wi-Fi link dropped (SSH tunnel exit 255, reap command 'Connection timed out'); Appium was healthy and was ended by the lease_lost watcher; run failed closed with partial evidence, exit 70, cleanup completed. Link measured 1.7% and 25% loss, RTT up to 854 ms. online-4: O4 passed, O9 failed under the first preference-verdict definition (new app file created; see DEC-046). online-5 (final code, 0% loss): 10/10. O10: configured 20 s daemon lifetime ended Appium at 20.4 s, lock still held, lease 24 s remaining, cleanup complete. Interruption reconciliation: older run me-20261019T061053-1e34441e had 3 states, 8 lines, 2 numbered attempts, 6 skips, empty counts; final-code run me-20261019T083848-cd87ffd8 has 3 states, 9 lines = 3 attempted (the 3rd A0009 interrupted_unknown) + 6 skips, counts equal in CLI, manifest and traversal, exit 130, full cleanup. Skill-led (Claude read SKILL.md, doctor, devices, select, explore with the documented safe filter): run 1 and run 2 started on a leftover FLAG sub-screen (run 2 because my operator BACK step used an unquoted multi-word variable in the remote zsh and pressed nothing): 1 state each; run 3 after a verified BACK step: 12 states, 20 taps, completed, no forbidden tap, 12 valid 1080x2160 screenshots, reap passes=1 survivors=0.

Test Performed:
python3 -B tests/phase1/test_skill_online.py; python3 -B tests/phase1/test_runner_regression.py (ME_TARGET_ACTIVITY=.MainActivity); me.py explore by Claude per SKILL.md. Effective environment, hashes and consoles saved per attempt.

Result:
online-5 10/10; regression-3 19/19; protected resources intact (184 packages, same emulator pid 6817, engines, backup tarball, ~/.maestro, no locks/forwards/owned/appium/ui2). App preferences: 1 file (b3nac.injuredandroid.encrypted.xml) created by the app during online-4, hashes equal before/after online-5; contents never read; settings/package/protected-resource comparison: no differences.

Problems:
Link instability is an environmental risk for long runs. Long-session operation unproven. Coverage is the filtered scope only (menu, Settings, Contact, Dark Mode, fav excluded by the test filter).

Decision Reference:
DEC-048

Evidence:
EV-057; runs/phase1-2026-10-19/validation-064613-fe341e/online-3..online-5, regression-3, skill-led, skill-led-2, skill-led-3, postflight

Next Action:
Owner decisions listed in the final report.

Commit/Version:
N/A


## IMP-052

Timestamp: 2026-10-20 08:45:20 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Component:
Phase 1 closure verification and records

Files Created/Modified:
runs/phase1-2026-10-20/closure-verification-084313/verification.txt (new evidence); Decision.md; Implementation_log.md; MOBILE_EXPLORER_PROGRESS.md; setup/CHANGELOG.md; setup/DECISIONS.md; setup/README.md

Implemented:
Read-only verification, no live test rerun: (1) current source hashed against the hashes recorded with online-5 (test_skill_online.py and the 9 skill scripts) and regression-3 (me_runner.py, engine_appium.py, test_runner_regression.py): all OK; (2) no code/test/doc file under mobile-explorer, tests/phase1 or phase0-tools modified after offline-F-final; (3) 474 Phase 0 files identical to the start-of-task hashes; (4) engine_appium.py equals the Phase 0 original, the retained baseline equals the Phase 0 me_runner.py (sha256 35c4735c…), current me_runner.py 23bf1ee1…; no bytecode in the skill; (5) results re-derived from raw files: offline-F-final 30/30, online-5 10/10, regression-3 19/19 (console: 19 passed, 0 failed), T9a follow-up 20 iterations with 0 not clean and 0 samples with a run-owned process after lock release, interruption run me-20261019T083848-cd87ffd8 (interrupted; manifest and traversal counts equal; 3 attempted = 3 numbered lines, 6 skipped = 6 skip lines; A0009 interrupted_unknown), skill-led-3 (completed, 12 states, 20 taps, null budgets, counts equal, exit 0).

How It Works:
Hash lists written at test time were re-checked with sha256sum -c; results were recounted with a script reading results.json, consoles, iteration files, manifests, traversal and action files.

Test Performed:
runs/phase1-2026-10-20/closure-verification-084313/verification.txt (generated 2026-10-20 08:43 EDT).

Result:
No discrepancy; the recorded final results stand. Phase 1 recorded COMPLETE (DEC-049; tracker Section M).

Problems:
None found. Regression-3 results.json contains one fixture record beside the 19 test results; the console summary and the 19 test entries agree.

Decision Reference:
DEC-049

Evidence:
EV-058; runs/phase1-2026-10-20/closure-verification-084313/verification.txt; runs/phase1-2026-10-19/validation-064613-fe341e/

Next Action:
Owner decisions for Phase 2 (setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md).

Commit/Version:
N/A

## IMP-053

Timestamp: 2026-10-20 08:45:20 EDT

Phase:
Phase 1 closure follow-up; Phase 2 preparation (planning only)

Component:
Output-organization requirement and Phase 2 scope/authorization document

Files Created/Modified:
setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md (new); MOBILE_EXPLORER_PROGRESS.md (ADR-ME-018, Phase 2 and Phase 5 notes); setup/DECISIONS.md; setup/README.md

Implemented:
Recorded the owner's output-organization requirement (DEC-050/ADR-ME-018) and the Phase 5 user-facing report/layout requirement without implementing Phase 5. Wrote the Phase 2 scope: read-only operations first, mutating operations each behind an explicit authorization (A1–A10), safety rules, evidence separation and a stepwise sequence. Read-only checks only: local and host tool presence, APK file sizes in /home/kali/Downloads, a find for InjuredAndroid APKs (none found).

How It Works:
Planning documents only. No lifecycle command, copy, install, force-stop, data clearing or emulator action was run.

Test Performed:
None required (documentation). Existing evidence was not moved or modified (checked: Phase 0 474 files identical; runs/phase1-* untouched).

Result:
Phase 2 remains NOT_STARTED, awaiting the owner's answers.

Problems:
The original InjuredAndroid.apk could not be found, so the designated test APK must be named by the owner (A1).

Decision Reference:
DEC-050, DEC-051

Evidence:
setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md

Next Action:
Owner reviews and answers the authorization list.

Commit/Version:
N/A


## IMP-054

Timestamp: 2026-10-21 04:32:20 EDT

Phase:
Phase 2 — Device + APK Lifecycle

Component:
Lifecycle module, CLI commands, documentation and offline tests

Files Created/Modified:
mobile-explorer/scripts/me_lifecycle.py (new, sha256 7380f8dad04a32dc…); me.py (lifecycle subcommands, lazy import, last_update in compact state); me_run.py (RunDir subdirs parameter, default unchanged); reference/lifecycle.md (new); reference/interfaces.md; SKILL.md; tests/phase2/test_lifecycle_offline.py, tests/phase2/live_sequence.py (new); tests/phase1/test_skill_offline.py (T1 file set, T22 isolation); setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md (rewritten to record the authorization)

Implemented:
Commands apk-info, status, install, launch, stop, restart, backup, restore, reset, reinstall per DEC-052..054. Host-side stdlib helper for APK-set inspection (aapt2, apksigner) and tar inventory/verification; device-side scripts for state and inventory; restore re-applies owner/mode/SELinux context mapped to the current uid.

How It Works:
Authorization token and package checks happen before any run directory or device command; mutating steps run in scope.session with lock identity checks; every step and check is written to lifecycle/operation.json; read-only steps retry on link drops; interruptions are recorded as outcome unknown.

Test Performed:
Offline tests/phase2 (fake host/device with step-tag dispatch, bash -n on every script, host helper run for real on a local tar): run1 14/15 (my P14 test used a substring search instead of an import check; fixed), run2 15/15, run3 16/16, run4 16/16, run5 17/17. Mutation check: five broken safety properties (authorization, stale-backup check, backup verification, owner mapping, protected packages) were each caught. Phase 1 offline after the changes: T1 failed (expected: file set now includes me_lifecycle.py and lifecycle.md; test updated, other assertions unchanged), T2 failed once (a hardcoded example package in lifecycle.md; documentation changed, test left strict), T22 failed once when ME_DEVICE_SERIAL was exported (pre-existing test isolation weakness; test hardened to scrub ME_*); final 30/30 including with a polluted environment.

Result:
All offline suites green at the end; failed attempts retained under runs/dev/phase2-20261021-033553/01-offline, 02-phase1-offline, 06-phase1-regression and 07-final.

Problems:
None open in code. Live behaviour is in IMP-055.

Decision Reference:
DEC-052, DEC-053, DEC-054

Evidence:
EV-059; runs/dev/phase2-20261021-033553/01-offline; runs/dev/phase2-20261021-033553/code-used-for-live-stages

Next Action:
Live validation (IMP-055).

Commit/Version:
N/A

## IMP-055

Timestamp: 2026-10-21 04:32:20 EDT

Phase:
Phase 2 — Device + APK Lifecycle

Component:
Live lifecycle validation on InjuredAndroid (read-only inspection, stage A non-destructive, stage B destructive, restoration)

Files Created/Modified:
runs/dev/phase2-20261021-033553/ (all evidence, see its README.md); host: run-owned directories under ~/.me-runs/ (APK set, backups); no change to the emulator, other apps, engines or the old backup

Implemented:
Read-only inspection first; APK set obtained from the installed app and verified; replace-install of that set; launch/stop/restart x3; fresh backup (tar sha256 43e62aab…, 8 members, digest fee7f427…) verified and copied to the dev VM; refusals (wrong authorization, token for another package, protected package, not installed, wrong-package APK, corrupt APK, busy device) each changed nothing; stage B: reset+restore twice, independent re-backup, clean reinstall (uid 10150 -> 10155) + restore, final re-backup, replace reinstall, final launch/stop.

How It Works:
tests/phase2/live_sequence.py drives the permanent commands, checks state after every step and stops at the first unexpected result; stage B refuses to start without stage A's verified backup and APK set.

Test Performed:
Stage A took 6 attempts: 1 and 2 stopped by SSH loss during a dry run, 3 blocked by the preflight on a stale lock left by attempt 2 (its run id was in my own record; lease expired; no process; released by run id), 4 blocked by an empty preflight probe, 5 stopped by a timeout during lock acquisition, 6 passed (its last driver assertion hit a KeyError on last_update, a driver bug; the comparison was completed from the saved outputs). Stage B passed in one run: 14 steps, all checks ok; two steps were re-run automatically after a lock-acquire timeout and after an SSH drop during force-stop, both before any non-idempotent step.

Result:
Verified: reset removed the original data files (8 entries -> 1); each restore matched the backup with zero differences (paths, types, sizes, modes, mapped owners, mapped contexts, sha256); a fresh archive of the restored data has the same inventory digest as the original backup; clean reinstall removed the data, changed the uid (10155) and was followed by a verified restore with remapped categories c155; replace reinstall kept data. Measured limitation: the keystore entry for the uid went 1 -> 0 at the first pm clear (OBS-032), so restored encrypted preferences are byte-identical but cannot be decrypted by the app. Phase 1 online after the sequence: 10/10. Protected resources unchanged (184 packages, same emulator process 6500, engines, ~/.maestro, old backup 741f33f5…, Phase 0 474 files, runner/adapter/explorer hashes equal to Phase 1 closure).

Problems:
Unstable Wi-Fi link (OBS-034). Original data not restorable at application level (OBS-032). Differences from as-found: uid, first-install and last-update times, APK path suffix, keystore entry count.

Decision Reference:
DEC-053, DEC-054

Evidence:
EV-059; runs/dev/phase2-20261021-033553/RESULTS_SUMMARY.md; runs/dev/phase2-20261021-033553/04-live; runs/dev/phase2-20261021-033553/05-postflight

Next Action:
Owner closure review of Phase 2.

Commit/Version:
N/A


## IMP-056

Timestamp: 2026-10-21 04:32:37 EDT

Phase:
Phase 2 — Device + APK Lifecycle

Component:
Interruption handling added after the live stages; Phase 1 regression; final verification

Files Created/Modified:
mobile-explorer/scripts/me_lifecycle.py (interrupted steps recorded as outcome unknown; BaseException handling in execute; final sha256 7380f8dad04a32dc…); me.py (partial record kept on Cancelled); tests/phase2/test_lifecycle_offline.py (P17); tests/phase1/test_skill_offline.py (T22 isolation); runs/dev/phase2-20261021-033553/07-final, 06-phase1-regression

Implemented:
Per DEC-054: a cancellation during a step records that step as status interrupted / outcome unknown, no further device command runs, the CLI exits 130 and operation.json keeps the partial steps; ordinary errors keep their own handling. The live stages ran the earlier version of me_lifecycle.py (snapshot with hashes in runs/dev/phase2-20261021-033553/code-used-for-live-stages/, me_lifecycle.py sha256 a1f527e60f458d95…); this change is additive and was covered by offline tests only (not re-run live).

How It Works:
_exec catches BaseException around scope.exec, appends the interrupted step and re-raises; execute() attaches the record to the exception; cmd_lifecycle reads it for the Cancelled branch.

Test Performed:
Phase 2 offline run5: 17/17 including P17 (execute-level and CLI-level: exit 130, manifest interrupted, last step outcome unknown, nothing runs afterwards, ordinary errors not mislabelled). Phase 1 regression after the lifecycle sequence on the post-lifecycle app: offline first run 29/30 (T22 environment leak, see TS-026), online 10/10; final Phase 1 offline 30/30 run with a polluted ME_* environment; T3 (runner differs from Phase 0 only in REAP) and T18 (471 files) pass; Phase 0 474 files identical; no bytecode in the skill.

Result:
All suites green on the final code except that the interruption change was not exercised live (a real SIGTERM against a lifecycle command was not performed).

Problems:
The interruption path for lifecycle commands is validated offline only.

Decision Reference:
DEC-054

Evidence:
EV-059; runs/dev/phase2-20261021-033553/01-offline/run5; runs/dev/phase2-20261021-033553/07-final; runs/dev/phase2-20261021-033553/06-phase1-regression

Next Action:
Owner closure review of Phase 2.

Commit/Version:
N/A


## IMP-057

Timestamp: 2026-10-21 05:26:08 EDT

Phase:
Phase 2 — Device + APK Lifecycle (follow-up)

Component:
Recovery-limits acknowledgment, restoration reporting, keystore honesty, status --backup, tests

Files Created/Modified:
mobile-explorer/scripts/me_lifecycle.py (sha256 7840a12562d03aff…); mobile-explorer/scripts/me.py (flag, pre-mutation refusal keeping structured detail, status --backup, output fields); tests/phase2/test_lifecycle_offline.py (P18-P22 plus updated calls); tests/phase2/live_sequence.py (stage B passes the acknowledgment; not rerun); tests/phase1/test_skill_offline.py (T1 file set)

Implemented:
Per DEC-055. restoration_report(), keystore_status(), _keystore_loss(), check_recovery_acknowledgment(), Ops._require_ack(), Ops.compare_with_backup(); backup manifests record keystore_entries_for_uid and keystore_status.

How It Works:
CLI: authorization and acknowledgment are checked before any run directory, session or device command. Library: reset and clean reinstall call _require_ack first. Restore: after verification it builds file_restoration, application_state_restoration (unverified), known_exclusions, irreversible_losses and a guarantee; the same fields reach operation.json and the CLI JSON.

Test Performed:
Offline Phase 2: 16/17 after the API change (P12 needed the acknowledgment), 18/22 with the new tests (P18 exposed a real defect: the CLI dropped the structured refusal detail, fixed; P19/P22 harness issues; P21 fake-keystore issue), 22/22 final; mutation check of five new safeguards (acknowledgment never checked, library guard removed, restore claims app state verified, unknown keystore loss as no loss, unknown count as none observed) all caught. Phase 1 offline 30/30 with a polluted ME_* environment. Docs vs CLI: 27/27 flags, 12/12 examples.

Result:
All offline suites green on the final code. Live: scoped explore on the final me.py completed with consistent counts; stage B was not rerun (no destructive repeat).

Problems:
Application-state restoration cannot be verified by the restore command by design.

Decision Reference:
DEC-055

Evidence:
EV-060; runs/dev/phase2-followup-20261021-050020/02-offline; runs/dev/phase2-followup-20261021-050020/04-final

Next Action:
None beyond owner review.

Commit/Version:
N/A

## IMP-058

Timestamp: 2026-10-21 05:26:08 EDT

Phase:
Phase 2 — Device + APK Lifecycle (follow-up)

Component:
Skill format alignment with CommunityTools conventions

Files Created/Modified:
mobile-explorer/SKILL.md (rewritten, 86 lines); mobile-explorer/reference/exploration.md (new); mobile-explorer/reference/INDEX.md (new); mobile-explorer/reference/lifecycle.md (rewritten); mobile-explorer/reference/interfaces.md (rows); runs/dev/phase2-followup-20261021-050020/00-communitytools-review/ (CONVENTIONS.md, linter runner and outputs, conformance checks)

Implemented:
Per DEC-056. The validation-scope filter (--deny-pattern) and the start-from-current-screen limitation, previously only in interfaces.md, are now in exploration.md and routed from SKILL.md.

How It Works:
CommunityTools' skill_linter.py was imported read-only (-B, nothing written there) and its rule functions run against a copy of ME laid out as skills/mobile-explorer inside the evidence directory.

Test Performed:
Linter baseline before: 4 ORPHAN violations (references named in code formatting, not links); after: 0. Docs vs the real argument parser: 27/27 flags exist, 12/12 example invocations parse, every CLI command documented. Link independence: 0 links leaving the skill, 0 mentions of the CommunityTools path. CommunityTools git status identical before and after; no bytecode created there.

Result:
Format aligned; behaviour unchanged. Phase 1 T1 updated for the two new reference files (all other assertions kept).

Problems:
None.

Decision Reference:
DEC-056

Evidence:
EV-060; runs/dev/phase2-followup-20261021-050020/00-communitytools-review

Next Action:
None.

Commit/Version:
N/A

## IMP-059

Timestamp: 2026-10-21 05:26:08 EDT

Phase:
Phase 2 — Device + APK Lifecycle (follow-up)

Component:
Application-state investigation (observed vs inferred), scoped live probes, final integrity checks

Files Created/Modified:
runs/dev/phase2-followup-20261021-050020/01-state-investigation, 03-live, 04-final, 05-live-gap-analysis.md; app-side effects of the probe: shared_prefs/b3nac.injuredandroid.encrypted.xml rewritten by the app (hash 5de5b011… -> 87661ed3…, same size) and keystore entry 10155_USRPKEY__androidx_security_master_key_ created by the app; one transient device file /sdcard/me-probe-dump-20261021.xml created and removed

Implemented:
Read-only: evidence review, device log buffers (hold only seconds), old backup contents, static APK analysis on a host copy (which code reads the encrypted preferences; which control opens Flags Overview). Live, scoped and non-destructive: status --backup before and after; a scoped explore tapping only the fav control (no change: it restarts MainActivity); a manual probe (authorized launch, one scroll, UI dump, one tap on Flags Overview, log read, screenshot, authorized stop).

How It Works:
Log lines since a marker timestamp were filtered for exception class names and the app process only; keystore entry names and file hashes were read, never contents.

Test Performed:
Probe 2: FlagsOverview opened (foreground confirmed, process alive, no FATAL EXCEPTION); AndroidKeysetManager logged cannot decrypt keyset: AEADBadTagException and cannot read keyset: InvalidProtocolBufferException (twice each); file rewritten; new key created; screen shows all 18 flags red. status --backup: 0 differences before, 1 after.

Result:
Decryption failure directly observed; the app recovered by replacing the unreadable keyset; no key recovery possible. Final checks: explorer/engine/runner files byte-identical to Phase 1 closure; Phase 0 474 files identical; CommunityTools untouched; dev-VM backups equal their manifests; old backup 741f33f5… unchanged; protected resources unchanged (184 packages, emulator pid 6500, engines, ~/.maestro, no locks); app stopped.

Problems:
Original encrypted content unrecoverable at application level (OBS-035). ME cannot reach off-screen controls (OBS-036). Wi-Fi link instability continued.

Decision Reference:
DEC-057

Evidence:
EV-060; runs/dev/phase2-followup-20261021-050020/RESULTS_SUMMARY.md

Next Action:
Owner closure review of Phase 2.

Commit/Version:
N/A


## IMP-060

Timestamp: 2026-10-21 06:14:51 EDT

Phase:
Phase 2 — Device + APK Lifecycle (closure audit)

Component:
Final closure audit (read-only)

Files Created/Modified:
runs/dev/phase2-closure-audit-20261021-060817/ (AUDIT_REPORT.md, README.md, checks); MOBILE_EXPLORER_PROGRESS.md, Decision.md, Implementation_log.md, setup/CHANGELOG.md (records); mobile-explorer/reference/lifecycle.md (one sentence: recovery wording limited to what was evaluated)

Implemented:
Re-derived all counts from raw files; compared current files with the hashes of the final offline runs (scripts 10/10, documents and tests 14/14), with the Phase 1 closure (runtime files unchanged; me.py and me_run.py changed) and with the code that ran the live stages (differences = follow-up changes); proved the acknowledgment gates with the real CLI against an unresolvable host (six missing or mismatched cases exit 64, zero run directories; protected package and authorization refusals first; dry run needs no acknowledgment; a correct acknowledgment reaches the host layer); showed restore reporting samples (offline restore output and the live status --backup output); ran an independent format audit (35/35) and CommunityTools' linter (0 violations) and confirmed CommunityTools is untouched; read-only host check (status --backup: 1 difference, the app-rewritten file; protected resources and backups intact).

How It Works:
All checks read files or run offline; host contact was read-only (status --backup, hashes, listings).

Test Performed:
See runs/dev/phase2-closure-audit-20261021-060817/AUDIT_REPORT.md section 2 (23 requirements).

Result:
No acceptance blocker. Limitations L1-L10 recorded. One finding: the label file_restoration in status --backup output means 'current files differ from the backup' when no restore happened (OBS-038). Wording corrected in live documents: recovery limits apply to the available backups only.

Problems:
The follow-up changes to the destructive paths were not exercised in a live destructive run (instruction: no more destructive tests).

Decision Reference:
DEC-058

Evidence:
EV-061; runs/dev/phase2-closure-audit-20261021-060817/

Next Action:
Owner decision on closure.

Commit/Version:
N/A


## IMP-061

Timestamp: 2026-10-21 06:28:46 EDT

Phase:
Phase 2 — Device + APK Lifecycle (L8 correction)

Component:
status --backup comparison reporting

Files Created/Modified:
mobile-explorer/scripts/me_lifecycle.py (compare_with_backup; sha256 63bd10e3439dcc9e…); mobile-explorer/scripts/me.py (top-level file_comparison); mobile-explorer/reference/lifecycle.md; tests/phase2/test_lifecycle_offline.py (P22 updated, P23 new); runs/dev/phase2-closure-20261021-062453/

Implemented:
Per DEC-059.

How It Works:
compare_with_backup loads and verifies the backup, reads the state, then returns match (no differences), different (differences listed, absent directory included) or unverified (not installed; inventory empty; inventory unparseable) in file_comparison, with application_state.assessed false and observations_since_backup.

Test Performed:
Phase 2 offline 23/23 (first run after the change passed; mutation check then showed the tests bite: 4/4 mutants caught); Phase 1 offline 30/30 with a polluted ME_* environment; format audit 35/35 and CommunityTools linter 0 violations; read-only live status --backup on the real device (file_comparison different, 1 difference, no restoration wording, app untouched). No destructive test, no restore, no emulator change.

Result:
L8 fixed and verified. Explorer, engine and runner files unchanged since Phase 1; Phase 0 identical; old backup and dev-VM backups unchanged.

Problems:
None.

Decision Reference:
DEC-059

Evidence:
EV-062; runs/dev/phase2-closure-20261021-062453/

Next Action:
Record the closure.

Commit/Version:
N/A

## IMP-062

Timestamp: 2026-10-21 06:28:46 EDT

Phase:
Phase 2 closure; Phase 3 preparation (planning only)

Component:
Closure records and Phase 3 scope document

Files Created/Modified:
MOBILE_EXPLORER_PROGRESS.md; Decision.md; Implementation_log.md; setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md; setup/PHASE3_SCOPE.md (new); setup/DECISIONS.md; setup/CHANGELOG.md; setup/README.md

Implemented:
Phase 2 recorded COMPLETE within the documented scope (DEC-060) with the owner's accepted limitations; ADR-ME-019 and ADR-ME-020 accepted; Phase 3 scope proposal written from the finalized roadmap and the current state model (DEC-061).

How It Works:
Planning and records only; no code beyond the L8 correction, no live test beyond one read-only status.

Test Performed:
Identifier uniqueness and cross-link checks (see the verification after these entries).

Result:
Phase 2 COMPLETE; Phase 3 NOT_STARTED with scope prepared.

Problems:
None.

Decision Reference:
DEC-060, DEC-061

Evidence:
EV-062; runs/dev/phase2-closure-20261021-062453/RESULTS_SUMMARY.md; setup/PHASE3_SCOPE.md

Next Action:
Owner reviews setup/PHASE3_SCOPE.md and answers D1-D6.

Commit/Version:
N/A


## IMP-063

Timestamp: 2026-10-21

Phase:
Phase 3 — UI + Application State Discovery (IN_PROGRESS)

Component:
State model v2, capture/transition evidence, observe and compare-states commands

Files Created/Modified:
mobile-explorer/scripts/me_state.py, me_capture.py, me_observe.py (new); me_engine.py (window_info, scroll, device_info defaults); ui_appium.py (keyboard, scroll, device info); me_sim.py ("rich" scenario); me_explorer.py (optional recorder; DFS decisions unchanged); me.py (observe, compare-states, recorder in explore); mobile-explorer/SKILL.md, reference/state-discovery.md (new), INDEX.md, interfaces.md, evidence-and-recovery.md; tests/phase1/test_skill_offline.py (T1 file lists only); tests/phase3/test_state_offline.py (new); setup/PHASE3_SCOPE.md; MOBILE_EXPLORER_PROGRESS.md; Decision.md

Implemented:
me.state/2, me.capture/1, me.transition/1 and fingerprint scheme me.fp/2 (L1 structure, L2 content, L3 viewport; pair classes structural, content-only, viewport-only, equivalent, unknown); overlay and keyboard detection with observed/inferred/unknown marking; controlled observation steps (capture, scroll, tap under the safety policy, one focus without typing, back); read-only comparison of v2 and historical v1 records. DFS identity stays the Phase 1 fingerprint; exploration records captures and transitions through an optional recorder.

How It Works:
Each observation writes its own screenshot, hierarchy and record with sha256; transitions link before/after captures and a comparison class. Details in reference/state-discovery.md.

Test Performed:
Phase 3 offline 15/15 (labelled pairs, levels, overlays, records, observe, CLI, portability replay, adapter stub, 5 mutants); Phase 1 offline 30/30; Phase 2 offline 23/23; linter 0; audit 37/37; live observe stages L0-L6 and Phase 1 online regression 10/10 on the real device.

Result:
Evidence recorded in EV-063; one misclassification and offline-only items disclosed. No app-side storage change observed. Phase 3 stays IN_PROGRESS for the owner's review.

Problems:
A mistyped ME_TEST_OUT created a stray directory outside the project during a test; it contained only that test's output and was removed. The tests' ME_TEST_OUT is now always an absolute project path.

Decision Reference:
DEC-062

Evidence:
EV-063; runs/dev/phase3-20261021-063550/RESULTS_SUMMARY.md

Next Action:
Owner reviews the acceptance evidence.

Commit/Version:
N/A


## IMP-064

Timestamp: 2026-10-22

Phase:
Phase 3 follow-up (IN_PROGRESS)

Component:
State model corrections, tests and live validation

Files Created/Modified:
mobile-explorer/scripts/me_state.py, me_capture.py, me_observe.py, me_sim.py, ui_appium.py; mobile-explorer/reference/state-discovery.md; tests/phase3/test_state_offline.py (updated for the intended semantics), tests/phase3/test_followup_offline.py (new); setup/PHASE3_SCOPE.md; MOBILE_EXPLORER_PROGRESS.md; Decision.md

Implemented:
me.fp/3 with component parts and a qualified/unknown classifier, gesture history removed from fingerprints, window signals and confidence, two-source keyboard, stricter scroll approximation, ineffective-scroll marking, simulated options (counter, no metadata, keyboard check modes), Phase 4 consumption guidance.

How It Works:
See reference/state-discovery.md.

Test Performed:
Follow-up 10/10 (including reproduction of the three defects on the saved pre-correction code), Phase 3 15/15, Phase 1 offline 30/30, Phase 2 23/23, linter 0, audit 37/37; live observe stages; Phase 1 online rerun 10/10.

Result:
Limitations 1, 2, 5 resolved; 3 and 8 inherent; 4 and 6 keep a live-validation gap; 7 is Phase 4. No app-side change.

Problems:
First online regression interrupted by a host link drop with a stale test lock (released by exact run id after proving ownership); a stray __pycache__ in the skill directory (bytecode only) was removed; rerun passed.

Decision Reference:
DEC-063

Evidence:
EV-064; runs/dev/phase3-followup-20261021-084512/RESULTS_SUMMARY.md

Next Action:
Owner reviews; decides on the live fixture.

Commit/Version:
N/A


## IMP-065

Timestamp: 2026-10-22

Phase:
Phase 3 fixture validation (IN_PROGRESS)

Component:
Fixture app, live validation, classification and observe corrections

Files Created/Modified:
runs/dev/phase3-fixture-20261022-023106/ (fixture source, build, evidence); mobile-explorer/scripts/me_state.py (differs_in), me_observe.py (effectiveness and :end by viewport), reference/state-discovery.md; tests/phase3/test_followup_offline.py (R10); MOBILE_EXPLORER_PROGRESS.md; Decision.md; setup/CHANGELOG.md

Implemented:
Fixture me.fixture.statelab (APK sha256 2f14c35f…), fresh install through the lifecycle command with checks, observe stages for dialog, bottom sheet, counters, scroll sequences, keyboard and relaunch; analysis script with expected-versus-observed rows.

How It Works:
See runs/dev/phase3-fixture-20261022-023106/README.md and RESULTS_SUMMARY.md.

Test Performed:
Live: 23/23 expectations, Phase 1 online 10/10, evidence integrity (234 files, 0 mismatches). Offline: Phase 3 15/15, follow-up 11/11, Phase 2 23/23, Phase 1 30/30, linter 0, audit 37/37.

Result:
Real dialog strong, bottom sheet weak, counters content-only, scroll equivalence independent of history and counters. No change to InjuredAndroid. Fixture left installed.

Problems:
Four live stages interrupted by host link drops (repeated); build script refused by a safety check because it contained a removal (rewritten without any removal); javac was missing so the JDK compiler module was used with -source/-target 17.

Decision Reference:
DEC-064

Evidence:
EV-065; runs/dev/phase3-fixture-20261022-023106/RESULTS_SUMMARY.md

Next Action:
Owner reviews the fixture results.

Commit/Version:
N/A


## IMP-066

Timestamp: 2026-10-22

Phase:
Phase 3 closure; project test target; Phase 4 preparation (planning only)

Component:
Closure records, test target configuration, Phase 4 scope document

Files Created/Modified:
MOBILE_EXPLORER_PROGRESS.md; Decision.md; Implementation_log.md; setup/CHANGELOG.md; setup/PHASE3_SCOPE.md (status line); setup/TEST_TARGET.md (new); setup/test-target.env (new); setup/PHASE4_SCOPE.md (new); runs/dev/phase3-closure-20261022-wdio/

Implemented:
Phase 3 recorded COMPLETE with accepted limitations (Section O); wdiodemoapp discovered with package-manager queries and recorded as the project test target; Phase 4 scope proposal written. No code change, no live interaction with any app, no rerun.

How It Works:
Records and documents only. Closure integrity: the fixture evidence hashes verify (1210 files) and the skill and test code is identical to the code that produced the final fixture evidence.

Test Performed:
Read-only device queries for discovery; hash verification of the final Phase 3 evidence and code.

Result:
Phase 3 COMPLETE; Phase 4 NOT_STARTED with its scope awaiting the owner's decisions and authorizations.

Problems:
None.

Decision Reference:
DEC-065, DEC-066

Evidence:
EV-066; runs/dev/phase3-closure-20261022-wdio/; setup/PHASE4_SCOPE.md

Next Action:
Owner reviews setup/PHASE4_SCOPE.md.

Commit/Version:
N/A


## IMP-067

Timestamp: 2026-10-22

Phase:
Phase 4 — DFS Exploration (IN_PROGRESS)

Component:
Family DFS engine, opt-in text input, dialog handling, exploration memory and resumption, graph comparison, live validation

Files Created/Modified:
mobile-explorer/scripts/me_dfs.py, me_input.py, me_graph.py (new); me_state.py (scroll_motion), me_capture.py, me_observe.py (type step), me_engine.py (input_text, window_info deep), ui_appium.py (input_text, deep keyboard check), me_sim.py (graph simulator), me.py (explore options, compare-graphs); mobile-explorer/SKILL.md, reference/graph-exploration.md and other references; tests/phase4/ (new), tests/phase1/test_skill_offline.py (file lists; Phase 1 core tests pinned to --strategy v1), tests/phase3/test_state_offline.py (typing is opt-in); setup/PHASE4_SCOPE.md, PHASE4_TRACEABILITY.md, policies/; MOBILE_EXPLORER_PROGRESS.md; Decision.md

Implemented:
See runs/dev/phase4-20261022-053517/RESULTS_SUMMARY.md section 1. The original roadmap sections 4.1-4.5 were mapped requirement by requirement; opt-in basic text input, supported dialogs, complete exploration memory and practical resumption were added after the owner's scope correction.

How It Works:
reference/graph-exploration.md.

Test Performed:
Offline: Phase 4 15/15 and 12/12, Phase 3 15/15 and 11/11, Phase 2 23/23, Phase 1 30/30, linter 0, audit 39/39. Live: fixture x2 (identical graphs), SIGTERM interruption and resume, wdiodemoapp x2 (identical graphs), baseline backup and comparison.

Result:
All criteria have evidence except roadmap item 3b (UNMET). Phase 4 stays IN_PROGRESS.

Problems:
Earlier code let a dropdown picker open on wdiodemoapp (policy gap) and lost a typed field's identity; both fixed and the live runs repeated on the fixed code. A test-driver bug (loop variable reuse) produced mis-named stages; stopped and kept apart. The third wdiodemoapp run was skipped on the owner's request.

Decision Reference:
DEC-067, DEC-068, DEC-069

Evidence:
EV-067; runs/dev/phase4-20261022-053517/RESULTS_SUMMARY.md

Next Action:
Owner reviews; decision on roadmap item 3b (authorize the Maestro and Mobile MCP adapters and runs, or defer explicitly).

Commit/Version:
N/A


---

## IMP-068

Timestamp: 2026-10-23

Phase:
Phase 4 — DFS Exploration (IN_PROGRESS), follow-up

Component:
me_dfs.py (result classes, row identity, ambiguous motion, direct restore, dialog exceptions), me_state.py (scroll_motion), engine_mcp.py / engine_mobilemcp.py / engine_maestro.py (roadmap item 3b adapters), me.py (--engine, compare-graphs, compare-engines, --policy-file), me_graph.py, policies, tests/phase4, reference docs

Implemented:
See runs/dev/phase4-followup-20261023-022241/RESULTS_SUMMARY.md. Sections 1-6.

How It Works:
reference/graph-exploration.md (report classes, recovery, engines, rows that share a label, scroll axis, dialog_actions).

Test Performed:
Offline: Phase 1 30/30, Phase 2 23/23, Phase 3 15/15 and 11/11, Phase 4 15/15, 12/12, 5/5, 7/7; linter 0; audit 39/39. Live: fixture complete on Appium; wdiodemoapp x3 finished on Appium (identical graphs); Mobile MCP fixture and wdiodemoapp; Maestro fixture; Maestro wdiodemoapp incomplete.

Result:
Item 3b has live evidence for both engines with stated gaps; AC-4.6 has three finished runs (class partial); Phase 4 stays IN_PROGRESS for the owner's review.

Problems:
Appium connection drops (2 runs), three adapter defects found live and fixed, Maestro "UiAutomation not connected" (undiagnosed), the owner's stop order interrupted one Mobile MCP run (kept).

Decision Reference:
DEC-070, DEC-071

Evidence:
EV-068; runs/dev/phase4-followup-20261023-022241/RESULTS_SUMMARY.md

Next Action:
Owner review; decide on AC-4.6 wording, the Maestro wdiodemoapp gap and the optional improvements in setup/PHASE4_TRACEABILITY.md.

Commit/Version:
N/A


---

## IMP-069

Timestamp: 2026-10-23

Phase:
Phase 4 — DFS Exploration (IN_PROGRESS), substage 4b

Component:
scripts/me_agent.py (new), me.py (agent commands), ui_appium.py (link-error classification, tunnel re-open), me_sim.py (editable items in containers, g-form-list), SKILL.md, reference/agent-exploration.md, reference/agent-interfaces.md, INDEX.md, interfaces.md, tests/phase4/test_agent_offline.py, tests/phase1/test_skill_offline.py (file lists), setup/PHASE4_SCOPE.md section 11, PHASE4_TRACEABILITY.md

Implemented:
See runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md sections 1 and 5.

How It Works:
reference/agent-exploration.md (procedure) and reference/agent-interfaces.md (schemas).

Test Performed:
Offline: Phase 1 30/30, Phase 2 23/23, Phase 3 15/15 and 11/11, Phase 4 15/15, 12/12, 5/5, 7/7, agent 27/27; linter 0; audit 43/43. Live: Appium pilots on the fixture and wdiodemoapp (7 sessions, 2 real link interruptions, resume and memory reload, restore, typing, dialog and sheet), final-code confirmation, cold-start skill trial on the simulator.

Result:
Substage 4b implemented and piloted; audit ok in 5 of 6 deciding sessions; the full comparison campaign has not been run.

Problems:
Link drop ended a session (tunnel re-open added); an IncompleteRead crashed the service (classified, service hardened, finalize on any exception); a delivered action had no request record after a crash (started record added); typing result lost for fields inside containers (fixed, verified live); end/stop returned before cleanup (client waits); a regression test caught an edit of the promoted engine_appium.py (reverted, fixed in ui_appium.py).

Decision Reference:
DEC-072, DEC-073

Evidence:
EV-069; runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md

Next Action:
Owner reviews the pilot results, decides on AC-4.6, the Maestro gap and the comparison protocol; no campaign before that.

Commit/Version:
N/A


---

## IMP-070

Timestamp: 2026-10-27

Phase:
Phase 4 — DFS Exploration (IN_PROGRESS), substage 4b follow-up (offline part)

Component:
scripts/me_agent.py (restore planning), scripts/me_sim.py (g-tabs scenario), reference/agent-exploration.md, tests/run_offline.py (new), tests/README.md (new), tests/phase4/test_agent_offline.py (G26), comparison protocol v2 draft

Implemented:
See runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md section 3 (B1, B2, B3, F draft).

How It Works:
`restore` trusts a BACK hop only when nothing argues against it (no recorded BACK that led elsewhere; the child is not tab-like); otherwise the shortest recorded-tap route, then one inferred global control, then unavailable. `tests/run_offline.py` runs the offline suites with the right environment.

Test Performed:
Offline `run_offline.py --all`: 146 tests in 9 suites, all passed (agent 28); linter 0; audit 43/43; cold runs from another directory and with a clean environment.

Result:
B1, B2, B3 done offline; A, C, D, E blocked because the emulator is not running; F drafted.

Problems:
The execution host rebooted and the emulator is not running; starting it is not authorized.

Decision Reference:
DEC-074

Evidence:
EV-070; runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md

Next Action:
Owner starts the emulator or authorizes the exact start; then steps A, C, D, E.

Commit/Version:
N/A


---

## IMP-071

Timestamp: 2026-10-27

Phase:
Phase 4 — DFS Exploration (IN_PROGRESS), substage 4b follow-up (live part)

Component:
scripts/engine_mcp.py (session recycling, close waits), scripts/engine_maestro.py (420 s recycle, reopen), scripts/me_agent.py (engine maintenance between requests), scripts/me.py (`agent end`/`stop` wait for cleanup), reference/graph-exploration.md, reference/agent-interfaces.md, tests (E8, G17, G27, fake server hook), comparison protocol v4

Implemented:
See runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md sections 1, 3, 4, 5, 6.

How It Works:
The Maestro adapter closes and re-opens ME's own server before the emulator's livelock watchdog can kill adbd; the agent service does the same between requests; the client of `agent end` waits until the service process has exited and the manifest is finalized.

Test Performed:
Offline: `run_offline.py --all` 148 tests in 9 suites passed; linter 0; audit 43/43. Live: the Maestro root-cause experiments, the Maestro rerun, final-code confirmation, the 60 s idle timeout, the fixture completion run, the wdiodemoapp run.

Result:
Maestro 11-minute failure root-caused and mitigated; fixture completed agent-led; AC-4.10 open; campaign protocol v4 ready for review.

Problems:
`end` returned before cleanup finished (found live, fixed); Maestro DFS on wdiodemoapp stops with `recovery_failed` at the drawer (open).

Decision Reference:
DEC-074, DEC-075

Evidence:
EV-071; runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md

Next Action:
Owner decisions listed in the results summary (AC-4.10 path, protocol, Maestro driver install, finishing the wdiodemoapp frontier).

Commit/Version:
N/A

IMP-072
Phase: 4 — DFS Exploration (IN_PROGRESS)

Component:
scripts/me_dfs.py (screen-change handling, tap-route recovery, recovery trace, resume from an empty stack), scripts/me_agent.py, engine_mcp.py/engine_maestro.py diagnostics, me.py engine diagnostics file, me_sim.py scenarios, tests (recovery R1-R6, E8/E9, G26/G27), comparison protocol v5

Implemented:
See runs/dev/phase4b-continuation-20261027-084147/RESULTS_SUMMARY.md sections 2 and 4.

Test Performed:
Offline `run_offline.py --all` 155 tests in 10 suites passed; linter 0; format audit 43/43. Live: Maestro runtime-led rerun (completed, partial), agent-led continuation (frontier empty), Appium runtime-led regression FAILED (environment).

Result:
Drawer recovery corrected and exercised live; resume defect found live and fixed; AC-4.10 open for the owner.

Decision Reference:
DEC-076

Evidence:
EV-072

Next Action:
Owner review; rerun the Appium regression on a stable host if wanted.

IMP-073
Phase: 5 and 6 — IN_PROGRESS (implemented; validation as listed; not accepted)

Component:
scripts/me_report.py, scripts/me_platform.py (new); scripts/me.py (report, verify-run, platform, correlate, log capture, sealing of explore, agent and platform runs); scripts/me_lifecycle.py (platform collector, `manifest` host helper); references reports.md and platform-intelligence.md; SKILL.md routing; tests (phase5 report 9, phase6 platform 8, skill suite updated); setup/PHASE5_6_SCOPE.md

Implemented:
See runs/dev/phase5-6-20261028-batch/RESULTS_SUMMARY.md.

Test Performed:
Offline `run_offline.py --all` 172 tests in 12 suites; linter 0; audit 47/47. Live on com.wdiodemoapp as listed in the summary.

Result:
Report, integrity and platform inventory work offline and live; agent-led live sealing and a full-run report on new code are not exercised.

Decision Reference:
DEC-078

Evidence:
EV-073

Next Action:
Owner review of Phases 5 and 6.

IMP-074
Phase: 5 — IN_PROGRESS (reporting corrections; not accepted)

Component:
scripts/me_report.py (coverage section, accurate skip reasons, resolving links, device-log line, evidence links), reference/reports.md, tests/phase5 (P5-10)

Implemented:
See runs/dev/phase5-6-20261028-batch/PHASE5_CORRECTIONS.md.

Test Performed:
Focused offline: report suite 10 passed, platform suite 8 passed, linter 0. No live test.

Result:
Report now matches the roadmap's coverage-summary item and links resolve; validation of the agent-led path and a full-length run remains open.

Decision Reference:
DEC-078

Evidence:
EV-074

IMP-075
Phase: 6 — IN_PROGRESS (review corrections; not accepted)

Component:
scripts/me_platform.py (provider permissions, foreground activity of any app, two-way resolver cross-check, SDK cross-check, scope notes, correlation meaning and single-activity limitation), reference/platform-intelligence.md, tests/phase6 (P6-9)

Implemented:
See runs/dev/phase5-6-20261028-batch/PHASE6_REVIEW.md.

Test Performed:
Focused offline: platform suite 9 passed, report suite 10 passed, linter 0. The cross-check replayed on the stored live inventory. No live test.

Result:
Four concrete gaps against the original Phase 6 list corrected; live validation of the new fields pending.

Decision Reference:
DEC-078

Evidence:
EV-075

IMP-076
Phase: 7 — IN_PROGRESS (implemented; offline-checked; not validated live; not accepted)

Component:
scripts/me_permissions.py (new); scripts/me_lifecycle.py (operation classes, exact-token authorization, dispatch); scripts/me.py (commands, argument handling, artifacts, sealing); reference/permissions.md; SKILL.md routing and description; reference INDEX and interfaces; tests/phase7; tests/run_offline.py and the Phase 1 skill suite (new script and reference); setup/PHASE7_SCOPE.md

Implemented:
See setup/PHASE7_SCOPE.md and runs/dev/phase7-20261029-batch/.

Test Performed:
Focused offline: permissions suite 11 passed, skill suite 30 passed, linter 0, format audit 49/49 (extended copy); full `--all` run recorded in EV-076 when it completes. No live test.

Result:
Mechanisms implemented and tested against a fake host; live behavior unvalidated; parser formats for five device outputs not captured from the device.

Decision Reference:
DEC-079

Evidence:
EV-076

IMP-077
Phase: 5, 6, 7 — IN_PROGRESS (focused corrections found by the live validation; not accepted)

Component:
scripts/me_permissions.py (recovery plan before changes, flags/app-op comparison, policy-fixed and declared checks, raw output kept, parser fixes, rotation set step, precondition records), scripts/me_report.py (coverage wording), scripts/me_lifecycle.py and me.py (sink, `--platform` for permission operations), reference/permissions.md, tests/phase7 (17), tests/phase5 (P5-10)

Test Performed:
Focused offline suites (permissions 17, report 10, platform 9, lifecycle 23, skill 30); live validation as in runs/dev/phase7-20261029-batch/RESULTS_SUMMARY.md.

Result:
Corrections made; rotation scenario not achieved on the test emulator; open gaps listed in the summary.

Decision Reference:
DEC-080

Evidence:
EV-077

IMP-078
Phase: 7 — IN_PROGRESS (rotation diagnosis; not accepted)

Component:
scripts/me_permissions.py (window-manager orientation fields in the device-state snapshot, refusal of the rotation scenario before any change when the target app fixes the orientation, explanation of a non-rotating display), reference/permissions.md, tests/phase7 (P7-18)

Test Performed:
Focused offline: permissions suite 18 passed, platform 9, lifecycle 23; linter 0. Read-only live checks: rotation diagnosis, a navigation-only inspection of the app's Permissions screen (agent-led, 3 navigation actions, audit ok).

Result:
Rotation: the app declares portrait (demonstrated); the `user_rotation` read-back is unexplained. Permissions screen identified and recorded; permission-dependent behavior still untested.

Decision Reference:
DEC-081

Evidence:
EV-079

## IMP-079 (2026-11-04) Active test target changed to Now in Android demo
Owner instruction: sole active target is `com.google.samples.apps.nowinandroid.demo.debug` 0.1.2 (8). Read-only discovery, config/docs/policy and memory fact updated; skill unchanged; wdiodemoapp historical. Agent-led navigation-only inspection (For you, Settings dialog, Saved, Interests, Search); no permission, preference or setting changed. Phase 7 stays IN_PROGRESS. Evidence: `runs/dev/phase7-nia-20261104/` (PHASE7_NIA_MAPPING.md).

## IMP-080 (2026-11-05) Focused live tests on Now in Android; network scenario narrowed to Wi-Fi only
Fixed defect: `device-behavior network` also issued `svc data disable`; now Wi-Fi only (mobile data and airplane mode recorded, verified unchanged); P7-15 extended; permissions 18, lifecycle 23, skill 30 passed. One attempt each of background-foreground, network, rotation with exact tokens; all restored and verified. Static analysis of the APK found the POST_NOTIFICATIONS request logic (NotificationPermissionEffect). Same-app Android 13+ validation is a proposal only. Phase 7 stays IN_PROGRESS. Evidence: `runs/dev/phase7-nia-20261104/` (PHASE7_NIA_MAPPING.md).

## IMP-081 (2026-11-05) Guarded permission-prompt operation; wdiodemoapp permission controls analysed
Implemented `permission-prompt-inspect` (read-only) and `permission-prompt` (token bound to serial, package, permission, choice; image-code check; requester, category, single-prompt and staleness checks; before/after state, flags, app-op and evidence). Exploration cannot reach it. Offline tests P7-19..P7-23 (permissions 23, lifecycle 23, skill 30 passed). Read-only collector run once on the device (no prompt present). Static analysis of the wdiodemoapp APK: permission libraries bundled, screen behavior not established. One live scenario proposed, not run. Evidence: `runs/dev/phase7-wdio-switch-20261105/`. Phase 7 stays IN_PROGRESS.

## IMP-082 (2026-11-05) Scoped control exception; CAMERA permission-flow test on com.wdiodemoapp
Added policy `control_actions` (agent-led only): ONE control, exact content description and class, screen marker, package and device, max 1-2 taps, never in a resumed session or a restore replay, deny pattern still wins; `explore` and `observe` unchanged. Tests G28-G30 (agent suite 32 passed). Live: one CAMERA sequence (revoke, two switch taps, prompt Deny, prompt Allow) with exact tokens; switch reflected the OS state, prompt appeared twice and was answered through the guarded `permission-prompt` operation; final state equals the baseline; sensor access not observed (not proof of none). Evidence: `runs/dev/phase7-wdio-switch-20261105/` (RESULTS.md). Phase 7 stays IN_PROGRESS; Android 13+ notification validation open.

## IMP-083 (2026-11-06) POST_NOTIFICATIONS validation on a disposable API 34 AVD
Created AVD me-notif-api34-20261106 (installed image), booted it as emulator-5556 (identity verified), installed the verified Now in Android APK there, observed the notification prompt on first launch, answered Allow once and Deny once through `permission-prompt`, revoked once; no second prompt after the revoke, so the authorized app-data reset was run on the new device only (verified backup, dry run, token and acknowledgment); stopped the new emulator; original emulator intact. Fixed an Android 14 state-parsing defect (uid, foreground) with test P7-24 (permissions 24, lifecycle 23 passed). Evidence: `runs/dev/phase7-notif-20261106/` (RESULTS.md, PHASE7_CLOSURE_REVIEW.md). Phase 7 IN_PROGRESS, presented for closure review.

## IMP-084 (2026-11-12) Launch outcomes; overlay traceability corrected; closure package
`launch`/`restart` now report `launch_outcome` (launched_foreground, launched_prompt_pending, unverified, failed); a prompt counts as the target's only when the activity record's launching package is the target; the prompt is never answered; exits 0/0/1/70. Fixed `parse_grant_records` on an empty value, decoded entities and added camera/notification categories in the recorded-prompt analysis. Tests P7-25..P7-28 on stored real captures; final-code checks: permissions 28, lifecycle 23, agent 32, skill 30 passed; no new live run. Overlay requirement quoted and traced; SYSTEM_ALERT_WINDOW not claimed tested. Evidence: `runs/dev/phase7-notif-20261106/` (PHASE7_CLOSURE_PACKAGE.md, overlay-trace/). Phase 7 IN_PROGRESS, recommended for closure, owner approval pending.


## IMP-085 (2026-11-12) Phase 7 recorded COMPLETE; Phase 8 offline implementation
Phase 7 closure recorded (tracker Section S, DEC-082, host status as two facts). Phase 8: `me_redact.py`, `me_workflow.py`, scoped account policy `auth_flow` in `me_agent.py`/`me.py`, `workflow` command (gates, build, validate, plan, compare, export), report sensitivity handling, simulated scenario g-login, `reference/workflows.md`, traceability in `setup/PHASE8_SCOPE.md`. Tests: suite `workflow` 13 passed; report 10, agent 32, lifecycle 23, permissions 28, skill 30 re-checked once. Defects fixed: malformed redacted XML, skipped in-between actions, logout screen marker, report leaking a typed value; Phase 7 launch exit-code erratum. No live run. Phase 8 IN_PROGRESS.


## IMP-086 (2026-11-13) AuthLab fixture, named action control, offline redaction validation
Corrected the decision identifier (application independence is ADR-ME-021; erratum DEC-085). Built the local fixture `me.fixture.authlab` (pure-Java model plus a thin Activity, no permissions, no network; build.sh with the plain SDK tools; model test 32 checks on a JVM; manifest inspected; sha256 recorded; an earlier build the same day superseded before any install). Added the generic `action` control kind to the scoped account policy (a named business action on its own screen; test W15). External policies for login, wrong-password login, registration and reset; `gen-secrets.py` (values never printed). Offline stand-in redaction validation with inspected images. Suite `workflow` 16 passed. One readiness check: host unreachable; no live step run; the fixture is not installed. Phase 8 IN_PROGRESS.


## IMP-087 (2026-11-13) Phase 8 live validation on the AuthLab fixture and Now in Android
One readiness check (host reachable); identity, absence and checksum verified; fixture installed once (uid 10157). Seven agent-led fixture sessions (registration, wrong-password failure plus gated navigation, login success plus booking workflow plus logout plus loss of access, login replay, session expiry with a 30 s timeout restored to 600 s, password reset, login with the new password) and two Now in Android sessions (baseline, follow-one-topic and undo). Eight workflow records, all postconditions matching the source-defined expectations; login workflow replayed once: reproduced. Redaction validated on four real exports (0 hits for known values; images inspected). Corrections made during the work (each with a focused test): account typing boundary in the Appium engine, named `action` control, `control_actions` by label (up to three), redactor hash-field exemption and masked-password pattern, capture-based postconditions and export. Not done: saving a Now in Android item (control not reachable within the authorization). Phase 8 IN_PROGRESS; evidence `runs/dev/phase8-validation-20261113/` (PHASE8_RESULTS.md).


## IMP-088 (2026-11-16) Application-independence review corrections
me_lifecycle.py (root/user/sdk tri-state, require_data_access, launcher resolution, --activity), me.py (--activity), me_platform.py (appId), me_dfs.py (language coverage block), new me_constants.py (single permission-package list used by me_dfs and me_permissions). Tests: lifecycle P24-P25 (25 pass), platform (9), requirements Q4b (13), permissions (28), agent 33, dfs 15, followup 5, engines 9, workflow 18, report 10, state 15, skill 30. No live action. Matrix: setup/COMPATIBILITY_MATRIX.md.


## IMP-089 (2026-11-16) Language scope statement and structured capability states
`capability_report` in me_lifecycle.py (status result `capabilities`, refusal extras `capability_state`, `basic_exploration`), language-scope line in every report's limits (me_report.py), dialog reason wording, matrix and architecture record updated. Tests: lifecycle P26 (26 pass), report 10 pass.


## IMP-090 (2026-11-16) Phase 8 follow-up
Live: fixture old-password rejection and current-password success (one attempt each), logout, timeout 600 s; Now in Android Interests topic route: follow, save, undo, baseline check (4 audited sessions, 0 incidents). Offline: 30 export images inspected, structured files parse, references resolve. New policy files `com.google.samples.apps.nowinandroid.demo.debug.nav-topic*.json`. No ME code changed; no tests required.


## IMP-091 (2026-11-16) Now in Android workflow records; builder precondition fix
Five records built from existing runs plus a relationship note; independent check script nia-workflow-check.py; me_workflow.py pre_capture_id and preconditions.observed_capture; test W19; workflow suite 19 passed; gated-navigation and nia-follow-bookmark-saved rebuilt (old versions in workflows/superseded/). No live action.


## IMP-092 (2026-11-16) Phase 8 closure recorded; Phase 9 offline implementation
Tracker Section T, DEC-091, status and roadmap rows, PHASE8_SCOPE status line. Phase 9: scripts/me_network.py (new), me_lifecycle.py (NETWORK_SCRIPT, Ops.network_watch, operation network-watch), me.py (network command, network-watch options and sealing), reference/network.md, SKILL.md routing and one authorization-boundary sentence (still 100 lines, description 1019 of 1024 characters), INDEX, run_offline.py suite `network`, tests/phase9/test_network_offline.py (12 tests; mutation 4/4), guard lists in tests/phase1 (script and reference names) updated, compatibility matrix row 16. Existing evidence analysed offline (runs/dev/phase9-20261116/). All offline suites run once after the change; the two guard failures it caused (skill file lists, SKILL.md length) were fixed in the change, not by raising limits. Collector never run on a device.

## IMP-093 (2026-11-17) Android 11+ APK path fix
me_lifecycle.py INSTALLED_APK_RE accepts `~`, traversal still refused; test P27 in tests/phase2; no other code changed.

## IMP-094 (2026-11-17) Phase 9 Gate B: capture implementation
New scripts me_mitm_addon.py, me_netcap.py, me_netproxy.py; me_network.py (schema 2, flows, attribution, inventory, correlate_capture); me.py (--network-policy, network setup/provision/restore, _target_trust, _netcap_begin/_netcap_end); me_dfs.py and me_agent.py (t_start/t_end on action records); me_report.py (Network section); me_lifecycle.py (appId uid read in NETWORK_SCRIPT); references network.md, https-provisioning.md; SKILL.md row and sentence (100 lines); tests/phase9/test_capture_offline.py (suite capture, 15 tests), run_offline.py, guard lists in tests/phase1, one mutation anchor in tests/phase4/test_requirements_offline.py; fixture and server under runs/dev/phase9-network-20261117/fixture (offline only).

## IMP-095 (2026-11-18) Gate C support code
me_netproxy.py (system CA scripts, plan, status, apply, remove, system_ca_trust, probe fix), me_netcap.py (drop_hosts, allowed_upstream, map_remote, https.provisioning, system CA in the decision and capability record), me_mitm_addon.py (scope guards, client destination recorded, linear redaction), me_redact.py (skip option), me.py (network ca-system), references updated, tests C16 and C3 extended, fixture URLs.


## IMP-096 (2026-11-18) Gate C part 2 code
me_netcap.py (device_route adb_reverse, extra_reverse, route_upstream, start_order, lease_seconds, NonReapingHost, fallback.tls_failure_hosts, attribution-aware target TLS states), me_netproxy.py (reverse journal apply/restore), me_mitm_addon.py (server_connect routing, routed_to), me_network.py (padded logcat parse, request-id attribution, clock interpolation, before_run_start), me.py (restore handles reverse journals, lease-aware scope), me_dfs.py/me_agent.py (t_start/t_end), me_report.py, references; tests C16-C18 and network suite updated; full offline run recorded in EV-102.


## IMP-097 (2026-11-19) Gate D code
me_netproxy.py (host_internet_check, recover_abandoned), me_netcap.py (preflight, abandoned recovery in begin, labelled `_reprovision`, port owner in capabilities and plan, `declared_by_request` in the capability record, policy keys preflight / attribution_headers / preauthorized.system_ca_reprovision with validation), me_network.py (package_headers, attribute(package=)), references network.md and https-provisioning.md (persistence section); test C19; full offline run 261 passed.


## IMP-098 (2026-11-19) Gate E code
me_mitm_addon.py (FullStore, BodyWriter, decode_file, full-mode tee/close/write/finalize, name-pattern header and field redaction), me_netcap.py (`full_capture` policy and validation, storage pre-check with umask 077, config, summary block), me_network.py (canon_path, one-to-one app-log pairing, inventory counts and definitions), me_report.py (inventory counts line, full-capture section), reference/network.md (full-capture section). Tests C20 (full capture) and C21 (inventory reconciliation); C13 heading updated. Dev tools: fixture routes /api/binary and /api/upload, gate-e/fixture_check.py.

## IMP-099 (2026-11-20) Gate G code
me_netcap.py: `_reprovision` skips with a recorded reason when the system-CA state is unknown; forced-intercept note states trust is unknown and the attempt is authorized by the policy. Test C19 extended. Host changes (outside the skill): private mitmproxy python link, manual listener journal under `~/me-manual-listener`.

## IMP-100 (2026-11-20) Acceptance review code
me_netproxy.py `restored_proxy_usability`; me_netcap.py `_restore_proxy` records it under `proxy_restore.restored_value_usability`; test added to C5. Proposed (not applied) host start-script edit in `setup/proposed/`.

## IMP-101 (2026-11-23) Manual listener manager
`setup/manual_listener.sh` (new), `setup/MANUAL_LISTENER.md` (new). Host (outside the repo, backed up in `~/.me-emulator/backups/manual-listener-integration-20261123T071527Z/`): `~/start_me_emulator.sh` step 6 calls the manager; `~/.me-emulator/emulator.env` gained `ME_MANUAL_LISTENER=1` and `ME_MANUAL_CA_SHA256`. Checks: 13 live manager cases (disabled, missing and wrong fingerprint, non-loopback, start, repeat start, second manager conflict, foreign process, failed start, stop, unowned hand-started listener), 6 simulated start-script cases, one live read-only dry run.

## IMP-102 (2026-11-23) Gate H code
me_mitm_addon.py: `server_disconnected` close record (duration, messages seen), per-upstream message counter. me_network.py: `connection_seen` carries `t_end`, `duration_s`, `http_messages_seen`, `inspection`, `bytes: unavailable`; `capture_clock_offsets` and `correlate(..., clock=)` compare actions and capture-host events in one clock domain. me.py: `network correlate` reads the run's measured offsets by default (`--no-capture-clock`). reference/network.md: passthrough, clock domains, routing-aid stall limitation. Tests: C22 (passthrough metadata), N13 (clock offsets). Host (outside the repo; backup `~/.me-emulator/backups/manual-listener-integration-20261123T071527Z/`): `~/start_me_emulator.sh` bounded root-status check (`ME_ROOT_CHECK_TIMEOUT`). Dev evidence: `runs/dev/phase9-network-20261117/gate-h/`, `GATE_H_RESULTS.md`, `gate-g/RECOVERY_NOTE.md`.

## IMP-103 (2026-11-23) Gate I code
me_mitm_addon.py: `_route_request` (routing on the request's own destination in `requestheaders`, data fields set directly, Host header untouched), `client_route` and the TLS-name restore in `server_connect`. me_netproxy.py: `classify_root_probe`, `root_status`, `root_argv`, `root_script_command`; `device_ca_state`, `system_ca_status` and `_run_root_script` use them (the runner refuses without uid 0); `CAPRESENT_SNIPPET` (identity by fingerprint) and `system_ca_render(..., fingerprint=)`. me_netcap.py: root state recorded in `https-capability.json`. reference/network.md updated. setup/PHASE9_SCOPE.md: historical notes (insertions only). New: setup/NEXT_STARTUP_CHECK.md, tests/phase9/live_route_keepalive_check.py. Tests C23, C24, C25 (capture suite 25), test fake adb updated for the bounded probe and Magisk-style su. Dev evidence: runs/dev/phase9-network-20261117/gate-i/, GATE_I_RESULTS.md, PHASE9_ACCEPTANCE_REVIEW.md (previous versions kept).

## IMP-104 (2026-11-23) Gate J
Host script (outside the repository; backup `~/.me-emulator/backups/manual-listener-integration-20261123T071527Z/start_me_emulator.sh.before-reachability-wait`): `~/start_me_emulator.sh` step 6 gained `reach_wait` (`ME_PROXY_WAIT`, default 60 s, polling every 3 s, no waiting when the listener failed to start). No repository code changed. Documentation: `setup/NEXT_STARTUP_CHECK.md` marked OBSERVED; `runs/dev/phase9-network-20261117/GATE_J_RESULTS.md`, `gate-j/`, `PHASE9_ACCEPTANCE_REVIEW.md` (earlier versions kept).

## IMP-105 (2026-11-23) Gate K code
me.py: `network capture` (start, status, stop, serve; leased device lock, detached service, status and final records written before the seal), `_protect_device_logs`. me_redact.py: `redact_device_log`. me_mitm_addon.py: `SENSITIVE_KEY` and `KEYWORD_RE` widened (personal-data field names, signature parameters, `name`). me_netcap.py: correlation recorded as `not_run` for runs without action records. me_network.py: `tls_failure` events need no flow id. reference/network.md: manual capture. setup/policies: WTCrew network policy and README. Tests: C26, N14. Dev evidence: `gate-k/`, `GATE_K_RESULTS.md`.

## IMP-106 (2026-11-23) Metadata-only export and closure
New `mobile-explorer/scripts/me_export.py` (`build_export`, `sanitize_path`, `safe_name`, `error_class`, `leak_scan`; offline, standard library, read-only on the run, refuses existing or nested output, refuses on a secret-shaped finding, completeness from the capture's own `full_state` so omitted shareable text is not an incomplete capture) and CLI `network export-metadata` in me.py. Tests: new suite `tests/phase9/test_export_offline.py` (E1-E4, synthetic), registered in `tests/run_offline.py`; `tests/phase1/test_skill_offline.py` script list updated. A first export had a wrong completeness rule (found by reading its summary); it is kept and marked superseded, the final export is a new directory. A full run of all suites then found two guard failures caused by my own edits (script list in the skill test; a target package name in reference/network.md that the workflow independence test W14 rejects): fixed (generic wording), skill 30/30, workflow 19/19, network 14/14, capture 26/26, export 4/4 re-run on the final files. Other suites from the same full run (not re-run; later edits touched only docs and the test list): lifecycle 27, state 15, state-followup 11, dfs 15, requirements 13, followup 5, engines 9, recovery 6, agent 33, report 10, platform 9, permissions 28. Total 274 tests in 17 suites, all passing; this is a full run plus targeted re-runs, not one uninterrupted run on the final tree. SKILL.md 100 lines; no `__pycache__`. Docs: reference/network.md (export section; target name removed), SKILL.md command list, policy README status line. Records: `PRIVACY_REVIEW_STATUS.md`, `PHASE9_ACCEPTANCE_REVIEW.md`.

## IMP-107 (2026-11-23) Phase 9 closure bookkeeping
Documentation only, no code, tests or device actions. Tracker header, phase table, Phase 9 section status, new Section U and EV-113; `setup/PHASE9_SCOPE.md` and `setup/COMPATIBILITY_MATRIX.md` status lines; `PHASE9_ACCEPTANCE_REVIEW.md` closed (presented version copied to `PHASE9_ACCEPTANCE_REVIEW_20261123_presented_for_closure.md`; earlier versions untouched); `PRIVACY_REVIEW_STATUS.md` and `reference/network.md` carry the sharing and sanitizing statements. Historical text (items 8-9 of the Phase 9 section, scope sections 4-6) kept unchanged.

## IMP-108 (2026-11-24) Lifecycle root fix and storage intelligence
me_lifecycle.py: imports the shared probe (`me_netproxy.root_status`, `root_argv`, `root_script_command`); `Ops.root()`, `Ops._root_fill()` (fail closed, package re-validated); `RDEV` prelude with `R` (root command through a stdin-fed root `sh`); state, inventory, backup, restore extract, apply-fix and wipe (`WIPE_SCRIPT`, cd guard kept) use the verified form; backup tar uses `adb shell` for `su -c` (`ROOTTAR_MODE`); `state()` records `root_state`, `root_form`, `root_detail`; capability report maps probe outcomes to existing states; text no longer says `su 0` only. New `me_storage.py` (execution-host helper, snapshot builder, validation, diff, persistence, references, reports, counts-only summary) and CLI `storage-snapshot` (read-only lifecycle operation, sealed run with `storage/`) and `storage diff|persistence|report|validate`. Tests: lifecycle P28; new suite `tests/phase10/test_storage_offline.py` S1-S12 (local stand-in for adb with SQLite WAL, preferences, DataStore, the pty corruption, a simulated writer); fakes in the platform, permissions and network suites learned the read-only `root_probe` step (a full-suite check found them); skill test script list. Reference `reference/storage.md`, `lifecycle.md` note, SKILL.md row (still 100 lines), INDEX, COMPATIBILITY_MATRIX row. Live findings fixed on the way: run directory lacked a `storage/` folder; `adb exec-out su -c` corruption (databases malformed, DataStore unparsed); a preference file whose KEY is a data string (names masked). Dev evidence `runs/dev/phase10-storage-20261124/` (failed and superseded collections kept and labelled in `02-live-readonly/NOTE.md`).

## IMP-109 (2026-11-24) Phase 10 validation tooling
me_storage.py: change categories (`categorize`, `load_policy`, `diff_units`), `attribute_changes` and `render_attribution`, categories in diffs and persistence rows, `temp_copy` evidence (mode, file modes, removal) per database and a gap if a copy is not removed, privacy text names the protected temporary copies. me.py: `storage attribute` and `--policy`. me_lifecycle.py: backup script now `umask 077`. New `setup/policies/storage-change-classes.generic.json` (generic, no application name). New live tool `tests/phase10/live_scratch_roundtrip.py`. Tests: storage suite S13 (temporary copies on success, unreadable database and copy failure) and S14 (categories, policy, attribution, CLI), lifecycle P28 extended (backup owner-only). Defects found by the live use: a directory's own size/mtime was read as an app-state candidate (new `directory_metadata` category); my own shell scripts under zsh did not word-split a variable and one heredoc swallowed stdin, so two intended steps did not run (no device effect; repeated under bash with stdin closed). Dev evidence `runs/dev/phase10-storage-20261124/03..06`.

## IMP-110 (2026-11-24) C1 tooling
New dev tool `tests/phase10/live_fixture_marker.py` (create, verify, remove, rerecord, relabel; root verified by the shared probe; refuses unless the app is stopped and the target names are unused; uid and gid set in the tar; SELinux label read with `stat %C`, relabel with `restorecon`; removes only its own names and SQLite sidecars). me_storage helper: `integrity_check` recorded per database. me_lifecycle: `known_exclusions` names device-protected storage; reference/lifecycle.md updated. Tests: storage S15 (a second, differently shaped synthetic application), S2 asserts the integrity check. Defects: the first label parser returned an empty string so a label check passed vacuously (caught by reading the recorded value, fixed, first state file kept); root-created files lacked the app's MCS categories (relabelled); my screenshot command had a quoting slip (empty first file kept). Focused suites: storage 15/15, lifecycle 28/28, workflow 19/19. Dev evidence `runs/dev/phase10-storage-20261124/07-c1-fixture/`.

## IMP-111 (2026-11-24) Backup permissions and coverage reports
me_lifecycle.py: `umask 077;` prefix in `_write_host_text`; `os.umask(0o077)` in HOST_TOOL; `BACKUP_COVERAGE` and `STANDARD_EXCLUSIONS`; `restoration_report` returns a `coverage` block and a `known_exclusions` list that always names Keystore, device-protected storage, grants and system-side state; backup manifest, backup result, reset and reinstall records carry `coverage`. me_storage.py: `backup_coverage` in every snapshot, a report section and the counts-only summary. Tests: lifecycle P29 (real write command and real helper under umask 002 give mode 0600; coverage in backup, restore and reset; an old manifest still reports the exclusions; file-restoration failure stays apart from unverified recovery) and the P28 helper check; storage S7 asserts the coverage section. Host: permissions tightened on 52 files and 24 directories; evidence in `runs/dev/phase10-storage-20261124/08-backup-permissions/`. Focused suites: lifecycle 29/29, permissions 28/28, platform 9/9, storage 15/15; workflow rerun below.

## IMP-112 (2026-11-24) Phase 10 closure bookkeeping
Documentation only; no code, no tests, no device action. `setup/PHASE10_SCOPE.md` status line, two corrected statements and the closure record (section 9); tracker header, phase table, Phase 10 section status, EV-118 and Section V; DEC-114; changelog; memory. Historical records (EV-115, DEC-111, earlier gate texts) unchanged.

## IMP-113 (2026-11-24) Phase 11 static APK analysis
New `me_static_scan.py` (standalone scanner that runs locally or, sent as a script, on the execution host: zip inventory, aapt2 badge, manifest, resources and `res/xml`, baksmali strings and classes with dexdump cross-check, native strings, text assets, version files, masked classification of strings, source references, `resolve_refs`), `me_static.py` (inventory, manifest observations with line references, network-security config, library detection against an external signature file, reference collection, validation, identity-gated comparison, report, summary, the lifecycle operation `op_analyze`), `reference/static-analysis.md`, `setup/policies/static-library-signatures.generic.json`. me.py: read-only `static-analyze` operation and offline `static analyze|compare|report|validate|refs-check`; me_lifecycle.py: registration (no device state read for it). Tests: new suite `tests/phase11/test_static_offline.py` F1-F11 (real tools on synthetic APKs built from the netlab fixture, smali-assembled DEX, malformed and truncated DEX, secrets sentinels, comparison identity states, CLI); skill test lists updated. Defects found by real use and fixed: templated URL hosts; placeholder path matching; validator crash on a tampered inventory; an over-blunt "unused" validator that flagged the honest limitation text; unsigned APKs treated as scan failures; a mistaken sentinel key length in my test; a stray `__pycache__` in the skill directory from an inline check without -B (removed). Dev evidence `runs/dev/phase11-static-20261124/` (earlier analysis folders 03 to 05 kept as history; 06 to 08 are final).

## IMP-114 / EV-120 (2026-11-24): Phase 11 expanded run
Scanner: bundles, all-configuration resources via the resource table, binary asset strings, version files at the archive root, stricter path classification, attribution-aware comparison, refs-check --all. Suite 16/16 passed. Evidence: `runs/dev/phase11-static-20261124/13-real-final2`, `14-fixtures-final`, `15-comparisons-final`.

## IMP-115 / EV-121 (2026-11-26): split-APK validation
`me_static.py`: split_set roles and consistency, declared_in provenance, all_refs covers declared_in, summary/report/output expose split state. `me_static_scan.py`: manifest resolver accepts shared line numbers. Tests F4b. Evidence: `runs/dev/phase11-static-20261124/20-split-target/` (analysis7 final, derived inputs, independent checks, source-change.patch).

## IMP-116 / EV-122 (2026-11-26): installed split validation
`me_lifecycle.py`: apk-info separates aapt2 implied permissions. New evidence folder 30-installed-split (real device spec, install record, ME collection, comparison script and result, host-file inventory and cleanup proposal); `tools/task-sdk.sh` wrapper. Phase 11 suite 17 passed, 0 failed.

## IMP-117 / EV-123 (2026-11-26): Phase 11 follow-up
`me_static_scan.py`: Hermes header parse (`hermes_header`), long printable runs scanned for URLs, glued-scheme repair, array/plurals/style string items; `me_static.py`: report line, validator excludes XML resource names, resource locator forms; `me_lifecycle.py`: `badging_permissions`. Tests F16-F19 added. Evidence: 30-installed-split/05-host-files (cleanup), 40-hermes, 50-derived.

## IMP-118 / EV-124 (2026-11-26): gzip assets
`me_static_scan.py`: `inflate_bounded`, gzip handling in `scan_asset`, `gz:` locators and resolver support, distinct-finding caps with explicit truncation, long text lines scanned; `me_static.py`: locator forms, validator name exemption narrowed (`IDENT_LIKE`), report line. Tests F20, F21. Evidence: 60-gzip, 40-hermes (re-run, proposal-probe).

## IMP-119 (2026-11-26): closure checks
`me_static_scan.py`: `inflate_bounded` reports trailing data (`trailing_data`, `trailing_kind`; asset status `gzip_first_member_only`; zero padding noted only). `me.py`: `static validate` output carries a heuristic note. Docs: reference/static-analysis.md "Validation and privacy", MIGRATION_GUIDE section 1. Test F20 extended; F9, F11, F18, F20 pass.

## IMP-120 / EV-126 (2026-11-26): relationship model
New `me_model.py`; `me.py`: `model` command group; `reference/relationship-model.md`; `SKILL.md` row (still 100 lines); `tests/phase12/test_model_offline.py` registered in `tests/run_offline.py` as `model`; `setup/PHASE12_SCOPE.md`. Evidence: `runs/dev/phase12-model-20261126/` (inputs, builds, checks, comparison, examples, tamper demo; superseded first build and examples kept).

## IMP-121 / EV-127 (2026-11-27): Phase 12 follow-up
`me_model.py`: correlation import enriched, installation markers, R3 (static references), R4 (build chain), `static-compare` input, provenance for unsealed inputs, `claims_by_seal_basis`, `meaning_of_ok`, R1 package fix; `reference/relationship-model.md`; tests G11-G15. Evidence: `runs/dev/phase12-model-20261126/` (06-model-v3, 07 rebuild, check-06, compare-06, trace-new-06; superseded 05 kept).

## IMP-122 / EV-128 (2026-11-27): reconciliation and rule strength
`me_model.py`: static-reference summary with reconciled categories and `check` identities; R4 wording, `verification`, relative strength, unobserved gaps; R3 match strength, weak-class qualification, attribution state, build-link strength, incompatible build exclusion; `check` rejects overclaims. Tests G16-G18. Evidence: `runs/dev/phase12-model-20261126/08-model-v4`, `09-`, reconcile-08, trace-new-08, compare-08, check-08. v3 (`06-`, `07-`) kept as superseded.

## IMP-123 (2026-11-27): Phase 12 closure records
Documentation only: PHASE12_SCOPE.md section 8 (qualifications, backlog), tracker status and completion count (13 of 20; the Phase 11 closure had left it at 11), Decision, changelog, memory. No code change, no test rerun.

## IMP-124 / EV-130 (2026-11-27): attack surface layer
New `me_surface.py`; `me.py`: `surface` command group; `setup/policies/surface-rules.generic.json`; `reference/attack-surface.md`; `SKILL.md` row (two reference lines merged, still 100 lines); `tests/phase13/test_surface_offline.py` registered as `surface`; `setup/PHASE13_SCOPE.md`. Defects found and fixed while building: a resource-reference `enabled` value was read as true; two same-class facts shared one id and one was dropped; a generic identity qualification was added to every fact (now only for a version-only build); the scope line crashed on reproduced-behaviour records. Evidence: `runs/dev/phase13-surface-20261127/` (10-nia-surface, 11-fixtures-surface, 03-fixtures-model, verify-10, verify-11, check-10, check-11; superseded builds kept).

## IMP-125 / EV-131 (2026-11-27): S4 real evidence, reproduction and wording
`me_surface.py`: S4 per inventory observation (state, decision, flags, time, scope), `rule_permission_events` for existing permission-set, permission-prompt and permission-prompt-inspect records with next-inventory cross-check, reproduction record hardening and header statement, contextual wording check (`claim_violations`) over all text fields, S4 report ordering; `me.py`: `--permission-event`; tests H4c, H4d, H9b, H9c (suite 16/16). Defect fixed: S4 used only the first observation of a relationship. Evidence: `runs/dev/phase13-surface-20261127/` (14-19, verify-17, check-17..19; superseded builds kept).

## IMP-126 (2026-11-27): Phase 13 closure records
Documentation only: PHASE13_SCOPE.md section 8 (qualifications, backlog), `reference/attack-surface.md` (permission label note), tracker (status, completion count 14 of 20, Phase 13 section, EV-132), Decision, changelog, memory. No code change, no test rerun.

## IMP-127 / EV-133 (2026-11-27): QA planning layer
New `me_qa.py`; `me.py`: `qa` command group; `setup/policies/qa-rules.generic.json`; `reference/qa-planning.md`; `SKILL.md` row merged (still 100 lines); INDEX rows; `tests/phase14/test_qa_offline.py` (J1-J10) registered in `tests/run_offline.py`; `setup/PHASE14_SCOPE.md`. Real builds in runs/dev/phase14-qa-20261127 (NIA 96, fixtures 81, permissions 36 cases) with independent verify_qa.py (0 differences). Two defects found and fixed during the work (stale case key collapsing transitions; prompt-absent facts not reported); superseded outputs kept.

## IMP-128 / EV-134 (2026-11-27): Phase 14 follow-up
`me_qa.py`: `outcome_semantics` and `visible_change` (raw captures read-only, ambiguity guards), reconciliation by fingerprint layers, cleanup QC1/QC3 and bound QC2, `--cleanup-note`, expectation `provenance` verification, status semantics (ready_for_review needs a specification-supplied expectation; approval conditions and `execution_readiness`), Q4 scope fields, `also_covered_by` and separate counts, editable-field text never read; `qa-rules.generic.json` cleanup patterns; tests J11-J14 (14 of 14 pass); evidence `runs/dev/phase14-qa-followup-20261127/` with `derive_fixture_expectations.py` and the independent `verify_followup.py` (0 differences). No earlier phase modified.

## IMP-129 / EV-136 (2026-11-30): Phase 14 corrections
`me_qa.py`: preconditions with comparison and conflicts, `no_cleanup_required`, source-deduction expectations (inferred), form steps and submit control, `--links` importer (QC4), step plan with roles, non-performed outcomes as gaps, action type fallback, typed-value withholding, QC1 restricted (same starting family, never Back or scroll); `me.py qa --links`; rules file additions; tests J15-J20 (20 of 20 pass); `runs/dev/phase14-qa-corrected-20261130/` with `derive_authlab_inputs.py`, `inventory_evidence.py` and the independent `verify_corrected.py` (0 differences). No earlier phase modified.

## IMP-130 / EV-137 (2026-11-30): Phase 14 resolution round
`me_qa.py`: state_changing_operation kind and state_change signals, link tiers and conflicts, review authority model, recorded sequences (journeys), assertion/step contracts and `phase15_must_verify`, planning ledger, deterministic findings, `qa review` (agent review beside findings), key normalisation, blocked and unknown-delivery dispositions; `me.py qa review --review-file`; rules file additions; tests J21-J27 (27 of 27 pass); `setup/PHASE14_SITE_EXPLORER_COMPARISON.md`; evidence `runs/dev/phase14-qa-resolved-20261130/` incl. independent `verify_resolved.py` (0 differences), `scan_typed_values.py`; sensitive registry `runs/dev/SENSITIVE_OUTPUTS.md`. No earlier phase and no reference file modified.

## IMP-131 / EV-138 (2026-11-30): Phase 14 expanded AuthLab inputs
`me_qa.py`: dependencies, data-reference notes, cleanup effects (`exact_inverse`, `also_affects`, `differences`), execution blockers and separate authorization, workflow meaning, state-changing summary for workflows, declared state change for workflows, label withholding for editable classes and typed values in plans, ledger and links; `qa-rules.generic.json` pattern `add`; tests J28 and extended J19 (28 of 28 pass); evidence `runs/dev/phase14-qa-expanded-20261130/` (expanded model, plans, reviews, `derive_authlab_inputs.py`, `verify_expanded.py` 0 differences, `scan_typed_values_all_outputs.py`); superseded sensitive outputs marked and restricted (mode 700/600); registry addendum. No earlier phase modified.
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   
## IMP-132 / EV-139 (2026-11-30): Phase 14 gap resolution
`me_privacy.py` (new); `me_model.py` (label withholding, input sensitivity, owner-only creation, privacy scan in check); `me_surface.py`, `me_qa.py` (owner-only creation, privacy scan, review root check, Q7 specification-only rule, cleanup classes, grouped cleanup requests, contract-row ledger population); `me_explorer.py`, `me_capture.py`, `me_dfs.py`, `me_agent.py` (capture links, precise capture time, overhead); `me_report.py`, `me_workflow.py`, `me.py` (`seal_files`, seals for workflow and storage outputs, `--spec-only`); tests J29-J33 (35 of 35); touched-code suites (DFS 15, agent 33, workflow 19, storage 15, model 18, surface 16) pass; evidence `runs/dev/phase14-qa-final-20261130/` (`verify_final.py` 0 differences). No historical output rewritten.

## IMP-133 / EV-140 (2026-12-01): Phase 14 live recording import
`me_qa.py`: cleanup `measured_scope` (account-level, file-level, system-state, not-measured, evidence) with approval condition and check rule; `qa-rules.generic.json`: state-change patterns extended; scoped policy `setup/policies/me.fixture.authlab.register-cleanup.json`; test J34 (36 of 36 Phase 14 tests). Live evidence `runs/dev/phase14-qa-live-20261201/` (`verify_live.py` 0 differences; model/surface check ok; seals sealed_verified for all model evidence). No historical output rewritten.

## IMP-134 / EV-141 (2026-12-01): Phase 14 matrix round
`me_qa.py`: Q7 starting_condition/fields/control identity/residual_state/variant/review_and_execution, `scope.build_identity`, checks; `me_agent.py`: digest labels and texts mask known typed values (policy-typed and account-secret values); tests J35 (37 of 37 Phase 14), W20 (20 of 20), agent 33, requirements 13, permissions 28, model 18, surface 16, skill T1 updated (30 of 30); reference qa-planning.md updated. Evidence `runs/dev/phase14-qa-matrix-20261201/` (`verify_matrix.py` 0 differences; `verify_live.py` 0 differences). No historical output rewritten; no device operation.

## IMP-135 / EV-142 (2026-12-01): matrix round 2
`me_qa.py`: exclusive and overlapping count fields with machine checks, `by_package_kind` (rules `fixture_package_patterns`), visible-change classification `conflicting`/`not_determinable` for heuristic pairs; `me_agent.py` + `me.py`: `agent snapshot` (read-only, owning session, `agent/snapshots.jsonl`); tests J36, J37, G32 (Phase 14 39/39, agent 34/34; workflow 20, requirements 13, permissions 28, skill 30, model 18, surface 16, storage 15). Evidence `runs/dev/phase14-qa-nav-20261201/` (`verify_nav.py` 0 differences) and `runs/dev/phase14-qa-matrix2-20261201/` (`verify_matrix2.py` 0 differences). Reference docs updated (agent-interfaces, qa-planning). No historical output rewritten.

## IMP-136 / EV-143 (2026-12-01): stop verification, freshness, snapshot association
`me_lifecycle.py`: `parse_ps`, `uid_of_user`, `stop()` poll history and residual process classification, `stop_for_data_operation`; `me_explorer.py` `_link_captures`: `before_capture_age_s`, `pre_action_observation`; `me_agent.py`: fresh pre-action record, snapshot `association_meaning`; `me_qa.py`: `visible_change.freshness`. Tests: P24, P25 (lifecycle 31), G33 (agent 35), J38 (Phase 14 40). Evidence: `runs/dev/phase14-qa-final2-20261201/` (plans rebuilt, `PROPOSED_LIVE_CHECKS.md`). No device operation this round; no historical output rewritten.

## IMP-137 / EV-144 (2026-12-01): checks A and B
`me_explorer.py`/`me_agent.py`: pre_action_observation carries `fingerprint_layers_compared`, `fingerprint_scheme`, `fresh_fingerprints` and the not-value-by-value statement; `me_qa.py`: freshness statement caveat; tests G33, J38 extended (agent 35, Phase 14 40). Evidence `runs/dev/phase14-qa-diag-20261201/` (read-only diagnostic) and `runs/dev/phase14-qa-one-20261201/` (`verify_one.py` 0 differences). Documented-environment runs: followup 5, recovery 6, state-followup 11.

## IMP-138 / EV-145 (2026-12-01): final-code recording
`me_qa.py`: `freshness.after_capture_delay_s` and delayed-observation wording; J38 extended (Phase 14 40/40); `tests/README.md`: historical-baseline prerequisite. Evidence `runs/dev/phase14-qa-final3-20261201/` (`verify_final3.py` 0 differences). No timing limit changed.

## IMP-139 (2026-12-01): Phase 14 closure record
Records only (tracker, decisions, changelog, PHASE14_SCOPE section 20, PHASE15_PROPOSAL). No code, test or evidence changed; no test rerun.

## IMP-140 / EV-146 (2026-12-01): Phase 15 offline implementation
Added `me_testgen.py`, `me_testrun.py`, `reference/qa-execution.md`, policies (execution rules, authorization and approvals examples), `tests/phase15/test_exec_offline.py` (14 of 14); changed `me.py` (qa subcommands), `SKILL.md` (routing line, 100 lines), INDEX, test runner and README, T1 file lists. Focused regression: Phase 14 40, skill 30. No device contact; no case approved.

## IMP-141 / EV-147 (2026-12-01): Phase 15 corrections and extension
`me_testgen.py`: gesture/guarded vocabulary, owner-approved parameters and extra steps, runtime preconditions, structured cleanup verification, expected tokens; `me_testrun.py`: precondition classes, predicate cleanup verification, dependent safety, order and chain, gestures, guarded operations, acknowledgement protocol, storage summaries; `me_engine.py`/`ui_appium.py`/`me_sim.py`: `swipe`, `long_press`, `supports`, g-gestures scenario; `me.py`: order, probe, guarded wrapper. Tests E1-E20 (20 of 20); regression engines 9, dfs 15, agent 35, requirements 13, state 15, skill 30, Phase 14 40, follow-up 5 (documented environment). No device contact.

## IMP-142 / EV-148 (2026-12-02): Phase 15 target resolution and assertion semantics
`me_testgen.py`: explicit `match` mode, `--baseline-captures` self-check (`_baseline_filter`), `contains_text`, unique-identity compile check, assertion timing after the last plan step; `me_testrun.py`: exact-match enforcement, `bounds_shift`, permission rows with grant state, flags and app-op, per-case `permission_restoration`, assertion observation by step; `me.py`: `--baseline-captures`; reference `qa-execution.md` and INDEX updated. Tests E21-E25 added: 25 of 25 pass; skill offline suite 30 of 30. Read-only evidence checks in `runs/dev/phase15-assert-20261202/` (owner-only). No device contact.

## IMP-143 / EV-149 (2026-12-02): amendment rule, O1, HoldLab, permission trigger
`me_testgen.py`: baseline contradictions refuse and propose (`amendments.jsonl`, `propose_amendments`, `qa amend`), specification disagreements preserved, extra tap with recorded key and permission-request trigger, `permission_state` runtime precondition, `target_authority` for scroll-until; `me_testrun.py`: exploratory not-found result, permission-state precondition, trigger handling; reference updated. Tests E26-E28 (28 of 28), skill suite 30 of 30. O1 live session (navigation taps only) `me-20261202T010404-f42161d4`: verified, audited, app stopped. HoldLab APK sha256 2c515216…b57f built, signature verified, model 12 of 12, not installed.

## IMP-144 / EV-150 (2026-12-03): live groups A and B, HoldLab install
Ten qa runs plus one defect attempt under per-run authorizations bound to spec hashes (`runs/dev/phase15-live-20261203/`); all runs verified by `verify-run`; start-state comparison, `qa compare` pairs and negative-control pairs recorded. Code: `me_testrun.py` derived-label binding and editable-aware baseline observation, `me_testgen.py` editable-aware baseline texts; tests E29 and E30 (30 of 30), skill suite 30 of 30. HoldLab: host staging, hash and signature verification, dry run, fresh install token `install:me.fixture.holdlab`.

## IMP-145 / EV-151 (2026-12-04): second live step and its defects
Runs: wdio corrected suite x2 (pass), Group C, D, E (each blocked by a defect before its capability), HoldLab recording (`runs/dev/phase15-live2-20261204/`). Code: single-use authorization ledger (`consume_authorization`, `--authorization-ledger`), account-reference typing as account values and pre-delivery typing refusal as a block, compile-time refusal of capture element keys for gesture surfaces, extra `back` and `extra_assertions`. Tests E31-E34 added (34 of 34 pass), skill suite passes.

## IMP-146 / EV-152 (2026-12-05): Groups C, D, E, F and ScrollLab
Runs under single-use ledger authorizations aligned to the owner's message (`runs/dev/phase15-live2-20261204/`). Code: `me_testrun.py` `_bind_surface` uses the whole snapshot for non-interactive swipe surfaces and contained text; test E35; E23 adjusted. ScrollLab built offline (model 10 of 10, signature verified, hash recorded). Tests 35 of 35 pass.

## IMP-147 / EV-153 (2026-12-06): fourth live step
Runs: ScrollLab SV and LV, corrected swipe, H, I (`runs/dev/phase15-live3-20261206/`); ScrollLab installed (hash and signature verified). Code: scroll boundary needs two signals plus earlier movement, `record_visible_texts`, container description enrichment, `source_declared_in`, permission-request trigger tap by class and description, swipe final-position evidence, `release_session`/`resume_session` around dump-needing guarded operations. Tests E36 and E37; 37 of 37 pass.

## IMP-148 / EV-154 (2026-12-07): fifth step
Read-only inspection of the pending prompt (`runs/dev/phase15-live4-20261207/prompt/`), image viewed, answer blocked by the harness. Code: permission policy check and agent-acknowledgement rule in `me_testrun.py`, bounded `resume_session`, diagnostic screenshot and re-observation around dump-needing guarded operations, diagnostic image in the standalone prompt inspection (`me_permissions.py`). Tests: phase15 38 of 38, permissions suite 28 of 28, skill suite passes.

## IMP-149 / EV-155 (2026-12-03): sixth step
No device available. Code: scroll variants in `ui_appium.py`/`me_testgen.py`/`me_testrun.py` (E39), offline screenshot in the Wi-Fi scenario (`me_permissions.py`), attempt records with arguments sent and variant. Allowance reconciliation in `runs/dev/phase15-live5-20261208/`. Tests: phase 15 39 of 39, permissions 28 of 28.

## IMP-150 / EV-156 (2026-12-03): seventh step
Read-only state checks, Wi-Fi visible-response run (pass), G1 diagnostic run (blocked before delivery) in `runs/dev/phase15-live6-20261209/`. Code: swipe surface dedupe of a scrollable that is both an interactive row and a container entry (`me_testrun.py`, E40). Tests: phase 15 40 of 40.

## IMP-151 / EV-157 (2026-12-10): eighth step
Offline only (emulator not running). Code: attribute-aware surface deduplication with reported merges (`me_testrun.py`); test E41 on the saved ScrollLab hierarchy; `mk_auth3.py` accepts a permission policy. Records: `runs/dev/phase15-live7-20261210/`. Tests: phase 15 41 of 41.

## IMP-152 / EV-158 (2026-12-10): ninth step
Runs: diag-2 and diag-3, h-fresh (`runs/dev/phase15-live7-20261210/`). Code: element-origin default for the Appium scroll with a flagged area fallback and the form recorded (`ui_appium.py`, `me_testrun.py`); tests E42 (regression of the diagnosed defect) and E39 updated; 42 of 42 pass.


## IMP-153 / EV-159 (2026-12-10) Tenth step
Code: read-only retry (`_look`, `_verify_after_reconnect`, `reconnect_session`), element-origin scroll default, post-scroll assertion timing, runner passes the run directory as `--inspection`. Tests: E43, E44, E45; Phase 15 offline suite 45 of 45. Live: sv-run failed at engine open (allowance consumed); lv-run moved and found Row 020 but ended inconclusive (assertion timing defect); nia-interests pass; h-attempt blocked at the guarded answer, with an unexplained touch/grant before my acknowledgement, then authorized revoke. Evidence under `runs/dev/phase15-live8-20261211/`.


## IMP-154 / EV-160 (2026-12-10) Eleventh step
Code: single named-step assertion rule, guarded steps record observations, `_pre_answer_recheck`, `store_guarded_artifact` (me.py wrapper uses it), Q14 test corrected. Tests: E46, E47, E48; qa-exec 48 of 48; full registered set run once (22 of 23, `state` fixed and re-run 15 of 15). Live: ScrollView pass (5 gestures), ListView pass (5 gestures), H blocked at the answer (`inspection_missing`), one Back dismissal, no state change. Evidence under `runs/dev/phase15-live9-20261212/`.

## IMP-155 / EV-161 (2026-12-11) Twelfth step
Code: `inspection_record_path` (one reader), `store_guarded_artifact` (one writer) and `make_guarded` (shared by me.py and the tests), acknowledgement older than its request is never reused, cleanup `skipped_not_needed` and per-run permission-change tracking. Tests: E48 integration, E49 cleanup honesty; qa-exec 48 of 48, permissions 28, skill 30, agent 35. Live: H pass (answer delivered by ME); G 1 pass, 1 inconclusive (connection reset), 1 blocked. Evidence under `runs/dev/phase15-live10-20261213/`.

## IMP-156 / EV-162 (2026-12-11) Thirteenth step
Code: `operation_contract` kind (`me_testgen.py`: kind, `permission_state` extra assertion, `ui_free` marker only on this kind; `me_testrun.py`: `_attempt_ui_free`, pre-grant state recheck, `permission_row` in the inspect record; `me.py`: UI engine only when a spec needs it; rules file: one kind). Tests: E50; qa-exec 49 of 49, skill 30, permissions 28; no full historical rerun. Live: OP-CAMERA-CONTRACT-001 pass (one grant, one revoke, 0 captures, 0 gestures, 0 retries); independent final state equal to the baseline. Hashes recorded before device contact. Evidence under `runs/dev/phase15-live11-20261211/`.

## IMP-157 / EV-163 (2026-12-11) Fourteenth step
Code: `permission_cleanup_report`, `apply_permission_cleanup`, `execution_provenance`, `rederive_run` (`me_testrun.py`); `qa rederive`, `execution` block and `engine: none` for operation-only runs (`me.py`); decision dimension in `permission_differences`. Tests: E51; E38 and the legacy restoration-level expectations updated; qa-exec 50 of 50 (3 runs), skill 30, permissions 28, agent 35. Evidence: `runs/dev/phase15-live11-20261211/derived-corrected-op-run/`. No device contact.

## IMP-158 / EV-164 (2026-12-11) Fifteenth step
No code change. Read-only derivation of the navigation-run table and start-condition equality (`runs/dev/phase15-final-review-20261211/`), Wi-Fi evidence reconciliation (`i-wifi`, `i-wifi2`), corrected acceptance table and summaries, section 24 of `setup/PHASE15_SCOPE.md`. No device contact, no test run needed.

## IMP-159 / EV-165 (2026-12-11) Sixteenth step
No code change. One authorized live NIA navigation-suite attempt under `runs/dev/phase15-live12-20261211/` (run `me-20261211T065904-036854ea`, 3 pass, stop verified), `qa compare` against nia-run2, updated table `navigation-runs-updated.md`, section 25 of `setup/PHASE15_SCOPE.md`. No other tests run.

## IMP-160 / EV-166 (2026-12-11) Phase 15 closure
Documentation only: section 26 of `setup/PHASE15_SCOPE.md`, gesture-wording corrections in five lines, tracker and changelog updates, `setup/PHASE16_PROPOSAL.md` written (no code). No device contact, no test rerun.

## IMP-161 / EV-167 (2026-12-15) Phase 16 offline completion
Code: `me_recovery.py` (STEP_CATALOG with `activate_app`, file locking for ledger and budgets, torn-line-safe appends, interrupted re-entry record, scrub hook, `recovery.fault_window` validation), `me_selectors.py` (`retrospective_recovery`), `me_testrun.py` (interrupted re-entry handling, scrub hook, `_fault_pause`), `me_explorer.py` and `me_dfs.py` (`_rdecide`, restore wrapper on the v1 and graph paths), `me.py` (v1 gets the recovery context, `qa recovery-report --retrospective`), `ui_appium.py` (refused local connection raises `NotDispatched`). Tests: new suite `tests/phase16` (`recovery16`, 29 checks, worker processes in `_worker.py`), registered in `tests/run_offline.py` and `tests/README.md`; regressions fixed in `tests/phase1/test_skill_offline.py` (module and reference lists). Final regression (one run after the last code change): skill 30, dfs 15, requirements 13, followup 5, engines 9, recovery 6, agent 35, report 10, permissions 28, workflow 20, qa 40, qa-exec 50, recovery16 29: 290 of 290 passed. Earlier run: the two failures it found were mine and were fixed (a reworded note, module lists). Reports: `runs/dev/phase16-evidence-20261215/` (retrospective). Documents: `setup/PHASE16_SCOPE.md`, `PHASE16_ENGINE_COMPARISON.md`, `PHASE16_LIVE_VALIDATION_PACKAGE.md`, `mobile-explorer/reference/recovery.md`, `setup/policies/recovery-policy.generic.json`, `qa-run-authorization-recovery.example.json`. No device contact.


162 / EV-168 (2026-12-15) Phase 16 offline reconciliation round
Code: `me_recovery.py` (fault authorization schema and checks, `scan_unresolved`, `prior_unresolved` decisions, `fault_injection` and `selector_ranking` policy keys), `me_cleanup.py` (new: process identity, resource records, plan, cleanup, audited signals), `me_selectors.py` (identifier-kind ranking), `me_testrun.py` (`_prior_unresolved_gate`, rewritten `_fault_pause`), `me.py` (`qa unresolved`, `cleanup-plan`, `cleanup-run`, `fault-signal`, `--fault-authorization`, early validation before the single-use ledger is consumed, local tunnel recording from `me.py`), `ui_appium.py` (request-level non-dispatch proof, no retype fallback after a transport failure). Defects found by the new tests and fixed: the tests' own bad fixtures (two), an unrelated case blocked by another case's unresolved action, the promoted runner edited (reverted), missing module in the skill list. Tests: `recovery16` 33 (R15a/R15b on real local sockets, R16a/R16b, R17, R18), new `cleanup16` 9 (real remote scripts run locally with a fake adb). Full regression `--all`: 483 passed, then the two skill failures were fixed and the skill, recovery16, cleanup16 and qa-exec suites re-run green. Documents: `PHASE16_SCOPE.md` section 4 (reconciliation), live package rewritten with concrete items, `recovery.md`, example fault authorization and fixture policy under `setup/policies/`. No device contact, no authorization, no case approved.

163 / EV-169 (2026-12-15) Phase 16 second correction round
Code: `me_recovery.py` (`effect_class`, `prior_gate`, precondition families), `me_testrun.py` (gate uses `prior_gate`; gate-only identity handling), `me.py` (gate-only `qa run` path with no scope), `me_selectors.py` (`unknown` control kind never ranked). Tests: `recovery16` 35 (new R17b relevance, R17c no-session with a stubbed scope; R17 reworked with real ledger key names). Derived reports: `runs/dev/phase16-evidence-20261215b-ranking/` (new directory, sources unchanged). Regression: first full run of the previous round 483 passed, 2 failed (both mine, fixed, reruns green); this round one complete `--all` run after the last code edit: 25 of 25 suites, 487 of 487. Documents: `PHASE16_LIVE_VALIDATION_PACKAGE.md` rewritten, `PHASE16_SCOPE.md` section 2 and 4, `recovery.md`, example run authorization note. No device contact, no authorization, no case approved.

164 / EV-170 (2026-12-16) First Phase 16 live stage (evidence `runs/dev/phase16-live1-20261216/`, owner-only)
Executed: L1 only (single-use ledger shows one consumption). Not executed: L2, L3, L3b, T1 (the cross-run gate blocks every HoldLab case run after L1's unknown long-press; the stage stopped on that, not on a failure of the code). Findings: link-quality dominated the run (observation reads of 13, 21, 51 and 101 s, a reset on the long-press, ssh failures in four stop attempts); the delivery ledger, observation retry budget (one of two used), late-effect observation, decisions and resource records (runner plus two tunnels) behaved as designed; the late-effect result claimed an in-window observation for one that completed after 101 s: fixed offline (`observe_late_effect`, test R7a extended). The L1 run used the code recorded in `code-sha256.txt`. Final state after L1: app stopped, launcher in front, no lock, no forward, no run-marked process.

165 / EV-171 (2026-12-16) Post-L1 audit, deadline bounding, L3b local-only gate run
Code: `me_engine.ObservationDeadline`; `ui_appium` `set_call_deadline`/`_capped` (request and `dumpsys` timeouts capped to the remaining window; nothing started with under 0.25 s left; the deadline is never swallowed as "unsupported"); `me_recovery.observe_late_effect(bind_deadline=...)` (overruns, `calls_bounded_by_deadline`, `observation_timed_out`, a late effect is indeterminate); `me_testrun._late_effect` (binds, never retries via reconnect). Tests: R7c (unit, real sockets: hanging server cut at 0.6 s; no connection with no time left; trickling response not bounded; runner records). recovery16 36 of 36; full `--all` 25 of 25 suites, 488 of 488. Evidence: `stop-attempt-audit.md`; L3b run `me-20261216T071212-1ec4cf5a` (`L3b/RESULT.md`): blocked, 0 actions, no device contact. Promoted `me_runner.py`/`engine_appium.py` unchanged.

166 / EV-172 (2026-12-16) Lifecycle protection, grant identity, history linkage, readiness
Code: `me_lifecycle.LifecycleGuard` (+ `Ops._exec`, `stop` verification path, `execute` delivery summary), `me.py` (`--authorize-replay`, `unresolved_roots`, `_prior_unresolved_refusal`, `--prior-unresolved-decisions`), `me_recovery` (`run_dirs_with_ledger`, scan supersession by `replay_of`, `prior_for_case` relates by package and device, ledger `begin(extra=)`), `me_testrun.grant_identity`. Tests: new suite `lifecycle16` (6 checks, mutant check shown to fail with the gate disabled), recovery16 R17d and updated R17 (37 checks), E31 extended. Full `--all`: 26 of 26 suites, 495 of 495. Promoted runner files unchanged. Live evidence: readiness `runs/dev/phase16-live1-20261216/readiness/` (RESULT.md: not_ready), decisions `.../decisions/`, `ledger.before-backfill.jsonl` (copy), no mutating device action.
