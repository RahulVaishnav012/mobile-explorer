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
