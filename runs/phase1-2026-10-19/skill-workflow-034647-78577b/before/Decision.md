# Technical and Research Decisions

Append new decisions; preserve all previous entries. These entries capture the decisions made during Mobile Explorer (ME) **Phase 0 — Runtime + UI Engine Validation** (2026-10-13 to 2026-10-14).

Timestamps are local time (EDT, UTC-4), reconstructed on 2026-10-15 from the tracker, file-creation times and tool logs; where only a window is known it is shown as a range. "Owner" means the project owner (the user); "agent" means the Claude Code session. Where a decision also exists as a formal record, its number in `MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-nnn) or `setup/DECISIONS.md` is given; this file is a plain-language history and does not replace those records. Related implementation steps are in `Implementation_log.md` (IMP-nnn).

## DEC-001

Timestamp: 2026-10-13 03:19:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Use `/home/kali/Desktop/Mobile Exploration` as the project root and keep exactly one canonical progress tracker there, `MOBILE_EXPLORER_PROGRESS.md`. (Open item BLK-002 until confirmed; see DEC-027.)

Reason:
The workspace was empty and the path named in the first task (`…/Documents/Application Discovery`) did not exist. The working directory carries the project's name and was the only candidate. Competing progress files would let facts drift apart.

Alternatives:

- Stop and ask the owner before writing anything
- Create the tracker under the originally named Documents path
- Keep several smaller progress files

Risk/Tradeoff:
If the owner intended another location, the tracker would have to be moved. This was flagged as BLK-002 and resolved later.

Reversible:
Yes.

## DEC-002

Timestamp: 2026-10-13 03:19:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Adopt the owner-supplied foundation decisions as locked: ME stays separate from Site Explorer (ADR-ME-001); exploration uses DFS with state tracking and backtracking (ADR-ME-002); runtime outputs live outside the permanent skill folders (ADR-ME-003); Android execution runs on the external Linux host over SSH initially (ADR-ME-004); security findings require evidence (ADR-ME-005); the skill stays minimal, `mobile-explorer/{SKILL.md, scripts/, reference/}` (ADR-ME-007); the 20-phase roadmap (0–19) keeps its numbering and names (ADR-ME-008).

Reason:
These were stated by the owner as established project decisions that must not be changed silently.

Alternatives:

- Share a core with Site Explorer
- Store evidence inside the skill folder
- Use an MCP-based execution interface from the start

Risk/Tradeoff:
Separate projects duplicate some effort; SSH adds a network hop. A change needs the documented change-request procedure and owner approval.

Reversible:
Only through the change-request procedure with explicit owner approval.

## DEC-003

Timestamp: 2026-10-13 03:19:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Choose the UI automation engine only through a controlled comparison of Mobile MCP, Maestro and Appium + UiAutomator2 (ADR-ME-006), and never mark a phase `COMPLETE` unless its acceptance criteria are verified with recorded evidence and the owner approves.

Reason:
Owner rule: no assumed success, no claim that an engine was evaluated because it was installed, and no self-certified completion.

Alternatives:

- Pick the engine from documentation or experience
- Let the agent mark phases complete

Risk/Tradeoff:
Slower, but every claim traces to evidence.

Reversible:
Only with explicit owner approval.

## DEC-004

Timestamp: 2026-10-13 03:19:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Preserve failed experiments and raw evidence: record every failure, never rewrite raw captured tool output, keep failed runs next to passing runs, and record environment facts only when observed.

Reason:
Owner rule. Deleting failures would make later claims untrustworthy, and several real bugs were found only because failed runs were kept.

Alternatives:

- Overwrite earlier runs with the final result
- Keep only passing results

Risk/Tradeoff:
The evidence folders grow and contain noise, but the history stays honest.

Reversible:
Yes.

## DEC-005

Timestamp: 2026-10-13 between 03:19 and 03:46 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Authenticate SSH to the host with the passphrase-protected key held in ssh-agent (ADR-ME-012): the owner runs `ssh-add` in the shell that launches Claude Code; host-key checking stays on; the passphrase is never written to any file.

Reason:
The agent session failed to log in because it had no unlocked copy of the key. Unlocking the key in the launching shell fixes that without weakening security.

Alternatives:

- Store the passphrase in a file or script
- Create a passphrase-less key restricted to the host
- Disable host-key checking

Risk/Tradeoff:
The step must be repeated after every restart or logout. A restricted passphrase-less key remains a possible later option if unattended runs are needed.

Reversible:
Yes.

## DEC-006

Timestamp: 2026-10-13 05:43:21 to 05:46:39 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Maintain `setup/` as a permanent documentation system (ADR-ME-011): twelve files covering configuration, prerequisites, installation, architecture, inventory, troubleshooting, changelog, decisions, validation, migration and a rebuild prompt, kept in sync by a maintenance policy.

Reason:
Owner request. A future session or a new machine must be able to rebuild and validate the environment without this conversation.

Alternatives:

- A single README
- Rely on the tracker only

Risk/Tradeoff:
More files to keep current. Untested instructions are marked as untested.

Reversible:
Yes.

## DEC-007

Timestamp: 2026-10-13 between 05:46 and 05:50 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Environment independence (ADR-ME-009): the existing emulator is only the initial development target. Device serials, AVD names, API levels, ABIs, models, SDK paths and hostnames are never hardcoded in core logic; ADB targets the explicitly selected device; the selected device is discovered at runtime and recorded in every run; new devices count as supported only after validation.

Reason:
Owner requirement: the current emulator is a development convenience, not a permanent restriction.

Alternatives:

- Hardcode the current emulator's identity for speed

Risk/Tradeoff:
More configuration and discovery code, but the project can move to other devices and hosts.

Reversible:
Locked; changes need the change-request procedure.

## DEC-008

Timestamp: 2026-10-13 between 05:46 and 05:50 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Use the existing `emulator-5554` for Phase 0 and do not create, boot or switch to another AVD (ADR-ME-010). Treat it as a protected resource: do not stop, restart, wipe, reset, reconfigure, clear global state or uninstall packages without explicit approval. Install an APK only after its location, package identity and authorization are confirmed and its impact on the shared emulator's state is assessed.

Reason:
It is the only emulator available. Other work and state live on it.

Alternatives:

- Boot a dedicated `Pixel_7` or a new AVD
- Wipe and rebuild the emulator

Risk/Tradeoff:
Lifecycle tests change the shared device's state, so each destructive action needs its own authorization. App data is not preserved across emulator restarts.

Reversible:
Yes, with owner approval.

## DEC-009

Timestamp: 2026-10-13 05:50:41 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Finding an APK is never treated as authorization to test it. Candidates are only listed and hashed; inspection is read-only; only an APK the owner names and authorizes is used.

Reason:
File names and folders do not prove permission, and some candidates appeared to belong to other engagements.

Alternatives:

- Test the first APK found
- Test every candidate

Risk/Tradeoff:
Needs a question to the owner, but avoids testing unauthorized software.

Reversible:
Yes.

## DEC-010

Timestamp: 2026-10-13 05:53:50 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
When the authorized APK was already installed on the shared emulator, stop and ask before any install, launch, clear or uninstall (D-002). The owner chose option B: use a different, not-yet-installed authorized APK (`SCA_Droid_QA_(V1_16_0)_14_11_2025 2.apk`, package `com.intoxalock.servicecenterbeta`) for the full lifecycle, with existing packages untouched.

Reason:
Installing over an existing package, or clearing its data, would change state that already existed on the only emulator.

Alternatives:

- Option A: use the installed app as is, with no install or clear
- Option C: reinstall in place with `install -r`

Risk/Tradeoff:
The new test package remains on the shared emulator afterwards. A fresh install could only be shown for this one APK.

Reversible:
Partly; the package can be uninstalled with owner approval.

## DEC-011

Timestamp: 2026-10-13 06:09:22 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Use `InjuredAndroid.apk` (`b3nac.injuredandroid`) as the app for the engine comparison and for the `pm clear` test. The owner offered two APKs and left the choice to the agent; the agent chose InjuredAndroid and treated the offer as authorization of the APK only, not of specific device operations.

Reason:
It is a public, deliberately vulnerable practice app with a known author and a simple main screen of buttons, versus an unknown sample.

Alternatives:

- `noor_academy.apk`
- `SCA_Droid_QA…apk`

Risk/Tradeoff:
It was already installed, so a fresh-install test was not possible without an uninstall. No fresh-install claim is made for it.

Reversible:
Yes.

## DEC-012

Timestamp: 2026-10-13 06:24:56 to 06:26:19 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Install the three engines on the execution host in an isolated, user-owned folder `~/me-engines/` (ADR-ME-013): Appium 3.8.0 with the UiAutomator2 driver 8.7.0 in its own `APPIUM_HOME`, Mobile MCP 1.0.10, and Maestro cli-2.11.0 from the official zip verified against its published SHA-256. No sudo and no global installs. Appium listens only on 127.0.0.1 and is reached through an SSH port forward.

Reason:
The emulator and ADB are on the host; the dev VM's disk was 99% full; the npm global prefix is not user-writable. A single folder can be removed to undo everything.

Alternatives:

- Install on the dev VM
- Global npm installs
- Run Maestro through its installer script

Risk/Tradeoff:
The engines add helper packages to the emulator, and some host disk is used.

Reversible:
Yes (`rm -rf ~/me-engines`; the device keeps its helper packages).

## DEC-013

Timestamp: 2026-10-13 06:31:58 to 06:35:34 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Compare the engines with one engine-neutral scenario matrix (S1–S8: foreground, find buttons, tap, type, Back, scroll, menu, terminate and relaunch), three repetitions each, with the device and the app's package and activity discovered at runtime.

Reason:
Equal tasks make the results comparable and keep the harness free of hardcoded device or app values.

Alternatives:

- Different tasks per engine
- A single run per engine

Risk/Tradeoff:
The scenarios are simple and use one app and one device, so they do not prove behavior on other apps, system dialogs or other devices.

Reversible:
Yes.

## DEC-014

Timestamp: 2026-10-13 06:46:13 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
After Maestro's first attempt failed (15/24) because of a flaw in my flow, fix the flow (hide the keyboard before pressing Back, start each flow from a neutral state) and re-run. Report both attempts; do not count attempt 1 as a Maestro failure and do not delete it.

Reason:
Reading the logs showed the failure was caused by the test design, not the engine.

Alternatives:

- Report Maestro as 15/24
- Silently replace the first attempt

Risk/Tradeoff:
Maestro and Mobile MCP received a neutral reset between scenarios while Appium did not, so the harnesses are not identical. This is recorded as a limitation.

Reversible:
Yes.

## DEC-015

Timestamp: 2026-10-13 06:58:05 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Run `pm clear` only on `b3nac.injuredandroid`, after checking for competing use and after backing up its data to a tarball kept on the host outside the repository. The owner had authorized clearing this app's data; the tarball and the file listing before and after serve as the proof.

Reason:
`pm clear` erases the app's local data, so it must be limited to the confirmed package and be reversible.

Alternatives:

- Clear data for several apps
- Skip the backup

Risk/Tradeoff:
The app's earlier local data (including saved sign-in preferences) was erased; the backup tarball still holds it.

Reversible:
Partly; the data can be restored from the tarball.

## DEC-016

Timestamp: 2026-10-13 06:58:37 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Engines must never run at the same time on one device. After Mobile MCP's leftover background process blocked an Appium session ("UiAutomation not connected"), the rule became: one UI automation client per device, with the daemon and forwards stopped after each engine.

Reason:
Android allows one UiAutomation client per device; the conflict was observed, not assumed.

Alternatives:

- Allow concurrent engines
- Ignore leftover processes

Risk/Tradeoff:
Engine runs are sequential, and cleanup must be reliable (see DEC-018, DEC-019 and DEC-022).

Reversible:
Yes.

## DEC-017

Timestamp: 2026-10-13 between 06:59 and 08:27 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Owner decisions on engines: **Appium + UiAutomator2 is the selected primary engine** (ADR-ME-014); Mobile MCP and Maestro stay installed and available and are never removed by routine cleanup; when the skill exists it is tested with Claude Code on all three engines; engine-specific adapters stay separate from the core exploration logic; automation sessions are exclusive and device-scoped; the Phase 0 comparison evidence is preserved and skill-integration results are stored separately (ADR-ME-015); the InjuredAndroid backup tarball, `~/.maestro/` and Appium's helper packages are not deleted without approval.

Reason:
All three engines passed 24/24, so pass rate did not decide it. Appium gives structured screen data, element and app-state queries and predictable behavior at about 0.1–1.8 s per command; Maestro costs about 12 s per flow; Mobile MCP is fast but exposes install and uninstall tools and left a daemon behind.

Alternatives:

- Mobile MCP as primary
- Maestro as primary
- Keep all three equal

Risk/Tradeoff:
Needs a managed Appium server and tunnel, and helper packages remain on the shared emulator. One rationale clause about Maestro refers only to the flows that were written; its element listing (`maestro hierarchy`) was not evaluated.

Reversible:
Yes, through the change-request procedure with owner approval.

## DEC-018

Timestamp: 2026-10-13 08:27:29 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Build the runner as a standard-library prototype in `phase0-tools/` (ADR-ME-016), outside the future skill. A command is passed base64-encoded and runs under `setsid timeout` with an `ME_RUN_ID` marker; remote processes are owned and cleaned up by that marker, never by name; a remote dead-man limit of the runner timeout plus 5 s bounds any command; a timeout kills the remote tree before the SSH client; a host-side device lock keeps two engines apart; cleanup removes only forwards the run created or declared; results use distinct statuses.

Reason:
A plain `timeout ssh` leaves the remote command running, and name-based killing is unsafe on a shared host. The marker survives processes that detach, and the dead-man timer protects against a crashed runner.

Alternatives:

- `ssh -tt` hangup (not tested)
- Kill only the process group (misses detached processes, shown in T2)
- cgroups or systemd-run (not tried)
- `pkill` by name (rejected: unsafe)

Risk/Tradeoff:
Needs Linux `/proc` and the same user on the host; per-run folders accumulate on the host. Phase 1 must promote the prototype deliberately and re-test it.

Reversible:
Yes.

## DEC-019

Timestamp: 2026-10-13 08:32:13 to 08:36:04 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Engines declare the forwards they will create (for example Appium's UiAutomator2 `systemPort`), cleanup removes a forward only if its exact `serial local remote` line is still listed, and the Appium adapter registers a cleanup that force-stops its own UiAutomator2 server on the locked device. In tests, a result is only trusted after reading the raw numbers and checking exact values.

Reason:
Run 1 left an engine-created forward behind, a probe showed the UiAutomator2 server survives an Appium crash, and run 2's green result hid a doubled stdout and a misleading exit code.

Alternatives:

- Remove every forward on the device
- Ignore device-side leftovers

Risk/Tradeoff:
The hook stops the helper server for the whole device, not only this run's session; that is acceptable only while the exclusive lock is held.

Reversible:
Yes.

## DEC-020

Timestamp: 2026-10-14 07:26:16 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Per the owner's clarification, the host's emulator boot script and the tool the emulator was originally configured alongside have no relation to ME. Remove that tool from the plan, tracker, setup documents, configuration and test code; the emulator stays protected only because it is the only one available. Raw captured tool output under `runs/` is not rewritten, and the agent is told not to reintroduce the term.

Reason:
Owner instruction: it is only history of how the emulator was configured, and mentioning it implied a dependency and constraints that do not exist.

Alternatives:

- Keep the references as background
- Rewrite the raw evidence too

Risk/Tradeoff:
A few raw evidence files still contain real identifiers such as the original AVD name; they are verbatim tool output and were left as captured.

Reversible:
Yes.

## DEC-021

Timestamp: 2026-10-14 08:24:09 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Classify a command's exit status with a pure function. If the locally measured elapsed time is below the remote limit, an exit of 124 or 137 is the command's own status, so `nonzero_exit`; at or beyond the limit it is `remote_timeout_ambiguous` with an `ambiguous` flag. A timeout is never reported silently from the exit code alone.

Reason:
A command that exited 124 in 0.25 s was reported as a remote timeout. The remote timeout can only fire after the limit, and the local elapsed time always includes the remote lifetime, so an early 124 cannot be a timeout.

Alternatives:

- Have the remote launcher write a flag file when it kills a command (more exact, but a larger change)
- Leave the classification as it was

Risk/Tradeoff:
At or after the limit the answer stays ambiguous; the runner's own timeout normally fires first, so that case is rare. The flag-file approach remains open if exactness is ever needed.

Reversible:
Yes.

## DEC-022

Timestamp: 2026-10-14 08:33:33 to 08:35:42 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Control daemons in three layers, keeping the existing dead-man timer for plain commands: (1) a watcher ends a daemon when its device-lock lease lapses; (2) every daemon has a maximum lifetime (default 1800 s); (3) a run that finds an expired lock first reaps the stale run and only then takes the lock. The lock carries a 30 s lease renewed by a heartbeat every 5 s, and all lock operations are serialized with `flock`. Ownership of a stale run is shown by the lock naming it, an expired lease and its `ME_RUN_ID` marker, never by process name. Anything ambiguous (malformed lock data, a cleanup record for another device, a command not on the allow-list, survivors after the reap) fails closed with no takeover.

Reason:
The review showed that a SIGKILLed runner left its daemons running past the lease, and that a new run could take the lock while they were still alive. A heartbeat lets a live run be told apart from a dead one.

Alternatives:

- Reap only on takeover (needs a successor run)
- A long fixed lease with no heartbeat (a live long session could be mistaken for stale, or recovery would be slow)
- Reap by process name

Risk/Tradeoff:
Children that leave a daemon's process group are reaped only by layer 3; an SSH outage longer than the lease could make a live run look stale. Both are accepted limitations (DEC-026).

Reversible:
Yes.

## DEC-023

Timestamp: 2026-10-14 08:33:33 to 08:35:42 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Bind the Appium adapter to the exact device the lock protects: no lock means no adapter; a mismatched device is rejected before any command runs; scope-level device operations check the locked serial too; the selected device's identity and runtime metadata (release, SDK, ABI, model) are recorded in the run's logs and results and are discovered, not hardcoded.

Reason:
The review found that the adapter took its device from the first session request and never compared it with the locked device. This also follows ADR-ME-009.

Alternatives:

- Trust the caller to pass the right serial

Risk/Tradeoff:
Small extra checks on every device operation.

Reversible:
Yes.

## DEC-024

Timestamp: 2026-10-14 08:37:39 to 08:45:08 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Treat run 5's failed T14 as a test-timing error after diagnosis: fix the test (wait for all run-owned processes, count the 3 s kill grace in the bound) rather than the runner, keep run 5 and its diagnostics, and re-run the complete suite as run 6.

Reason:
Two diagnostics showed the two remaining run-owned processes were the daemon watcher in its kill grace; they exited on their own and nothing remained after takeover.

Alternatives:

- Change the runner to hide the grace period
- Delete run 5 and report only run 6

Risk/Tradeoff:
One more full run (about seven minutes), but the evidence set is coherent and honest.

Reversible:
Yes.

## DEC-025

Timestamp: 2026-10-14 07:31:06 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
When a screenshot was found in the wrong folder, move it to the path the tracker already recorded rather than editing the tracker to match the mistake.

Reason:
The tracker's path was correct; the file was misplaced by a script error.

Alternatives:

- Change the recorded path
- Regenerate the screenshot

Risk/Tradeoff:
None; the file's contents and creation time are unchanged.

Reversible:
Yes.

## DEC-026

Timestamp: 2026-10-14 08:57:44 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Close Phase 0 as `COMPLETE` on the owner's explicit decision, with these accepted limitations: escaped daemon child processes may persist until a later run performs stale-run cleanup; an SSH outage longer than the 30 s lease may cause a live run to be mistaken for stale; the lock does not coordinate with manual ADB users or unrelated tools; real network-drop recovery, long sessions, cross-host operation, multiple devices and additional engine adapters are untested; the runner is still a prototype outside the skill. The other documented limitations from the acceptance review (manual-adb lifecycle, harness differences, `ssh-add` after restarts and others) are carried forward, not dropped.

Reason:
The final regression (run 6) passed 19 of 19, run 5's failure was a diagnosed test error, the two observations were resolved within stated limits, and the owner approved closure. Nothing untested is claimed.

Alternatives:

- Leave Phase 0 open and add more tests (real network drop, long session)
- Close it without recording the limitations

Risk/Tradeoff:
Later phases inherit the recorded limitations; the status is a statement about this scope (one app, one device, one host, one adapter), not about general robustness.

Reversible:
Only by an explicit owner decision to reopen it.

## DEC-027

Timestamp: 2026-10-14 between 08:51 and 08:56 EDT (exact time not recorded)

Phase:
Phase 0 — Runtime + UI Engine Validation

Decision:
Resolve BLK-002 (project root confirmation) because the owner's own task prompts state `/home/kali/Desktop/Mobile Exploration/MOBILE_EXPLORER_PROGRESS.md` as the canonical tracker and direct that the setup documents be created in the existing project root; record that basis as EV-047.

Reason:
No other candidate root exists, every file already lives there, and the owner repeated the path in later instructions.

Alternatives:

- Keep the blocker open and ask again

Risk/Tradeoff:
The basis is the owner's statements, not a configuration file.

Reversible:
Yes.

## DEC-028

Timestamp: 2026-10-15 01:37:48 EDT

Phase:
Phase 0 — Runtime + UI Engine Validation (documentation, after closure)

Decision:
Keep two plain-language history files at the project root, `Decision.md` and `Implementation_log.md`, alongside the formal records: the tracker and `setup/DECISIONS.md` stay the formal ADR source, and the new files are append-only histories in the owner's template format. Do not start Phase 1 until the owner instructs.

Reason:
Owner request for a readable decision and implementation history with timestamps.

Alternatives:

- Put the history only inside the tracker
- Replace `setup/DECISIONS.md` with the new file

Risk/Tradeoff:
Three places now mention decisions, so new decisions should be written to all that apply.

Reversible:
Yes.

## DEC-029

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Place the skill at `/home/kali/Desktop/Mobile Exploration/mobile-explorer/` with exactly `SKILL.md`, `scripts/` and `reference/`, and nothing else. Tests and evidence live outside it (`tests/phase1/`, `runs/`). Do not copy it into `.claude/skills/`, `~/.claude/skills/` or create a symlink without the owner's approval.

Reason:
ADR-ME-007 fixes the structure and `setup/ENVIRONMENT_CONFIG.yaml` already names `mobile-explorer/` as the skill directory. A second root or a global install would create a duplicate skill root and change configuration outside the project.

Alternatives:

- Install under `.claude/skills/mobile-explorer/` (auto-discovery, but a second root)
- A symlink from `.claude/skills/` (a pointer, still a project-config change)
- Put tests inside the skill

Risk/Tradeoff:
The skill is not auto-discovered by Claude Code until the owner chooses an activation method; invocation by an explicit path works. Documented as a limitation.

Reversible:
Yes.

ADR Reference:
ADR-ME-007, ADR-ME-003

Implementation Reference:
IMP-033, IMP-034

## DEC-030

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Promote the validated Phase 0 runner and Appium adapter into `mobile-explorer/scripts/` byte-identical (same SHA-256 as `phase0-tools/`), and add new behaviour in new modules (subclass for UI operations, config loader, CLI, explorer). `phase0-tools/` and all Phase 0 evidence stay unchanged.

Reason:
The runner's timeout, cleanup, lock and device-binding behaviour was validated in run 6 (19/19). Any edit would invalidate that evidence and risks silently weakening a safeguard. Byte-identical copies can be proven identical.

Alternatives:

- Edit the runner while promoting it
- Import it from `phase0-tools/` (keeps the skill dependent on prototype tooling)
- Rewrite it

Risk/Tradeoff:
Two copies of the code exist until Phase 1 closes; a later change to one must be mirrored deliberately. A hash check in the tests detects drift.

Reversible:
Yes.

ADR Reference:
ADR-ME-016, ADR-ME-015

Implementation Reference:
IMP-034

## DEC-031

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Include a minimal, engine-agnostic DFS driver in Phase 1: an `UIEngine` interface, a DFS core that depends only on that interface, a simulated engine for controlled demonstration, and an Appium implementation. Scope is limited to tap actions, a simple state fingerprint, bounded budgets, back-navigation with bounded recovery and partial-result saving. Phase 3 (full state discovery) and Phase 4 (hardened DFS: loop handling, retries, reproducibility, interruption policy) stay `NOT_STARTED`.

Reason:
The owner's skill specification requires DFS instructions and a controlled exploration that records its traversal. Keeping the algorithm adapter-agnostic satisfies ADR-ME-015 (adapters separate from exploration logic) and lets it be tested without a device.

Alternatives:

- Instructions only, no driver (cannot demonstrate DFS)
- Implement the full Phase 3/4 feature set now (out of scope)

Risk/Tradeoff:
The Phase 1 driver is deliberately simple; Phase 3/4 will likely replace parts of it. Real-device DFS evidence depends on the host being reachable.

Reversible:
Yes.

ADR Reference:
ADR-ME-002, ADR-ME-015, ADR-ME-008

Implementation Reference:
IMP-035, IMP-036

## DEC-032

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Write run output to `runs/<run-id>/` under a configurable root (`ME_RUNS_DIR`, default `<current working directory>/runs`), using the runner's run id (`me-YYYYMMDDTHHMMSS-xxxxxxxx`); refuse any runs directory inside the skill directory; never reuse an existing run directory. Phase 1 test evidence is bundled under `runs/phase1-2026-10-15/`, with explorer runs created beneath it.

Reason:
ADR-ME-003 keeps runtime output outside the permanent skill. Using one id for the runner scope and the run directory lets logs, locks and evidence be correlated.

Alternatives:

- A permanent output folder next to the skill
- Timestamp-only run names

Risk/Tradeoff:
The default depends on the working directory; the config loader makes the location explicit and checkable.

Reversible:
Yes.

ADR Reference:
ADR-ME-003

Implementation Reference:
IMP-035

## DEC-033

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Configuration is standard-library only: environment variables plus an optional JSON file (`ME_CONFIG_FILE`), validated fail-closed with a list of problems; unknown keys and secret-like keys (password, token, passphrase, key) are rejected; the SSH alias may not start with `-`; precedence is CLI > environment > file > defaults. No serial, AVD name, Android version, ABI or host address appears in core logic.

Reason:
The environment file `setup/ENVIRONMENT_CONFIG.yaml` is YAML, but the standard library has no YAML parser and a new dependency is unnecessary. ADR-ME-009 forbids hardcoded device/host values. Validation prevents option injection into `ssh` and unsafe values reaching remote shells.

Alternatives:

- Parse YAML (adds a dependency)
- Environment variables only
- Read the YAML with a hand-written parser

Risk/Tradeoff:
JSON config is less readable than YAML; the YAML file stays the documentation template.

Reversible:
Yes.

ADR Reference:
ADR-ME-009, ADR-ME-012

Implementation Reference:
IMP-035

## DEC-034

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Exploration safety policy: tap actions only; the only key press is BACK and the only app control is activating the target app; no typing, install, uninstall, force-stop, data clearing, settings changes or emulator control. Elements whose labels match a destructive pattern (delete, remove, erase, wipe, reset, factory, uninstall, clear data, log out) are always skipped; labels that submit or spend (submit, send, pay, purchase, buy, confirm) are skipped unless `--allow-risky` is given. Real-device runs require `--authorized` as an explicit acknowledgement that the app and the actions are authorized. Leaving the app is recovered with BACK then activation.

Reason:
ADR-ME-010 protects the shared emulator and requires authorization before app operations. A visible, recorded acknowledgement and conservative defaults keep exploration from causing irreversible changes.

Alternatives:

- No denylist (relies on the operator)
- Block every button that is not clearly navigation

Risk/Tradeoff:
Some legitimate actions are skipped by default and recorded with a reason; an over-broad pattern could skip useful screens.

Reversible:
Yes.

ADR Reference:
ADR-ME-010, ADR-ME-005

Implementation Reference:
IMP-036

## DEC-035

Timestamp: 2026-10-15 03:15:50 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Validate offline first because the execution host is unreachable (no route to host at 2026-10-15 03:1x). Offline tests cover structure, syntax, configuration, unavailable-runner behaviour, device-selection logic, the adapter's identity checks with a stub scope, the promoted lock/reap scripts run locally against a temporary HOME, and DFS on a simulated app. Host-dependent tests (live doctor/devices/select, live exploration of InjuredAndroid, the Phase 0 runner regression suite against the promoted code) are run when the host returns, and are reported as not run if it does not.

Reason:
Waiting for the host would stall all progress, but claiming host-dependent results without running them would be unsupported. Splitting the tests keeps every claim tied to a test that actually ran.

Alternatives:

- Wait for the host before writing any code
- Mark host-dependent tests as passed from Phase 0 evidence (rejected: different code path)

Risk/Tradeoff:
Phase 1 cannot be fully accepted without the host-dependent tests; closure stays with the owner.

Reversible:
Yes.

ADR Reference:
ADR-ME-015 (adapters tested on real devices), ADR-ME-016

Implementation Reference:
IMP-032, IMP-044

## DEC-036

Timestamp: 2026-10-15 03:29:13 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Treat the first offline test failure (T17) as a test defect after diagnosis: my PNG-end check looked at `data[-12:-8]` instead of `data[-8:-4]`. Fix the assertion, give the neighbouring assertions failure messages, keep run 1 and its failure, and re-run the entire suite as run 2 rather than only the failed test.

Reason:
The generated PNG decodes with PIL and has `IEND` at the right position, so the skill output was correct and the check was wrong. The same offset mistake happened in Phase 0, and a message-less assertion hid the cause again, so messages are now required on every assertion in the new tests. Re-running everything gives a single coherent evidence set.

Alternatives:

- Edit the test and discard run 1
- Re-run only T17

Risk/Tradeoff:
One more run (about 30 s). The run 1 failure stays in the evidence as a record of a test defect.

Reversible:
Yes.

ADR Reference:
ADR-ME-005 (claims need evidence)

Implementation Reference:
IMP-038

## DEC-037

Timestamp: 2026-10-15 03:32:14 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
Errata: correct the forward implementation references written in DEC-029 to DEC-035. Actual implementing entries: DEC-029 (skill location/structure) -> IMP-033; DEC-030 (byte-identical promotion) -> IMP-034 (with errata IMP-035); DEC-031 (minimal DFS scope) -> IMP-037; DEC-032 (run directory convention) and DEC-033 (configuration) -> IMP-036; DEC-034 (exploration safety policy) -> IMP-036 (authorization gate) and IMP-037 (denylist, BACK/activate-only); DEC-035 (offline-first validation) -> IMP-038 (offline suite) and IMP-039 (host-dependent tests, not run). DEC-036 -> IMP-038 is correct as written. Also recorded: ADR-ME-017 (proposed) now collects DEC-029 to DEC-036 as a formal record.

Reason:
Those entries were written before the implementation entries existed, so their implementation numbers were forecasts; the logs are append-only, so the correction is appended instead of editing them.

Alternatives:

- Edit DEC-029 to DEC-035 in place (violates append-only)

Risk/Tradeoff:
None beyond a reader needing to consult this entry.

Reversible:
Yes.

ADR Reference:
ADR-ME-017 (proposed), ADR-ME-007, ADR-ME-016

Implementation Reference:
IMP-033, IMP-034, IMP-036, IMP-037, IMP-038, IMP-039

## DEC-038

Timestamp: 2026-10-15 06:40:28 EDT

Phase:
Phase 1 — Build Minimal Mobile Explorer Skill

Decision:
After the first live run, treat any label containing `clear` as destructive (destructive pattern is now `delete|remove|erase|wipe|reset|clear|factory|uninstall|log out|sign out`), and give every element a label: its text or description, or for a text-less clickable container the text of its descendants. The label is part of the element key and the state fingerprint and is what the safety policy checks. This supersedes the pattern wording in DEC-034 (which listed `clear data`).

Reason:
The live run on the authorized app reached the app's Settings screen, which has a `CLEAR FLAGS` button; only the depth limit prevented a tap that would have erased the app's saved progress, because `clear data` did not match. The menu's two items (Settings, Contact) are text-less containers with identical keys, so one of them was never a candidate and neither could be checked against the deny list. Both are safety and coverage defects in my skill code, not in the promoted runner.

Alternatives:

- Leave the pattern and rely on small depth limits (rejected: unsafe)
- Skip every unlabelled element (rejected: would skip menu items)

Risk/Tradeoff:
`clear` is broad: a harmless 'Clear search' would also be skipped; that is recorded as a skip with a reason and can be overridden only by the owner changing the pattern. Fingerprints change for the same screens compared with the first live run, so run directories from before and after this change are not directly comparable.

Reversible:
Yes.

ADR Reference:
ADR-ME-010 (no destructive operations without approval), ADR-ME-017 (proposed)

Implementation Reference:
IMP-042, IMP-043
