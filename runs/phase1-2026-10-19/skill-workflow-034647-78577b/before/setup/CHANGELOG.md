# Setup Changelog

Newest first. Only record validation that was actually performed.

## 2026-10-15 — First live run of the skill; two safety/coverage defects fixed
- **Change:** `me_engine.py` (element label for text-less containers, in key and fingerprint) and `me_explorer.py` (destructive pattern includes `clear`); SKILL.md and reference updated; offline test T19 added.
- **Reason:** the first live run on `b3nac.injuredandroid` reached a Settings screen containing `CLEAR FLAGS`, and two menu items collapsed into one candidate.
- **Validation performed:** live `doctor`/`devices`/`select`/`explore` (exit 3 partial, 8 screens, host state unchanged apart from the app being left open); offline suite 19/19. **Not validated:** the fixed code on the device; refusal and interruption tests on the host; the Phase 0 runner suite against the promoted code.
- **Related:** DEC-038, IMP-042, IMP-043, EV-052, EV-053.

## 2026-10-15 — Phase 1 skill built and validated offline (host tests pending)
- **Change:** created `mobile-explorer/` (SKILL.md, 3 reference files, 9 scripts: promoted `me_runner.py` and `engine_appium.py` byte-identical, plus config loader, run-directory writer, CLI, engine interface, minimal DFS core, simulated engine, Appium UI engine) and `tests/phase1/` (offline suite, host-dependent suite, runner regression harness). ADR-ME-017 proposed. No setup procedure, dependency or configuration of the environment changed; no file in `phase0-tools/` or Phase 0 evidence changed.
- **Reason:** Phase 1 (owner instruction 2026-10-15).
- **Validation performed:** offline suite run 2 = 18/18 (run 1 = 17/18, test defect, preserved); Phase 0 code and evidence fingerprints identical. **Not validated:** anything needing the execution host or a device — live `doctor`/`devices`/`select`, real-app exploration, lock behaviour on the host, the Phase 0 runner suite against the promoted code (host unreachable, OBS-022).
- **Related:** ADR-ME-017, DEC-029–DEC-037, IMP-032–IMP-040, EV-048–EV-051.

## 2026-10-14 — Phase 0 closed
- **Change:** tracker status for Phase 0 set to COMPLETE (owner decision); final regression run6 19/19, run5 18/19 preserved; accepted limitations recorded in tracker Section L. No setup procedure, dependency or configuration changed.
- **Validation:** none performed for this entry beyond recomputing run results from `results.json` files. **Not claimed:** multi-device, real network drop, long-session, cross-host or additional-adapter operation.

## 2026-10-14 — OBS-015 and OBS-016 fixed (stale-run cleanup, adapter/device binding)
- **Change:** `me_runner.py`: `flock`-serialized lock scripts, heartbeat-renewed 30 s lease, `STALE`/`AMBIGUOUS` acquire results, `reap_stale` + `LOCK_TAKEOVER` (reap before takeover, fail closed), daemon watcher (lease-bound + max lifetime), persisted cleanup descriptors, device-lock guards (`DeviceMismatch`), `discover_serial`, device metadata in logs/results, new status `stale_owner_ambiguous`. `engine_appium.py`: adapter bound to the locked serial. New `test_helper_orphan.py`; `test_runner_ac01.py` gained T13–T16, T18 and a control command after every test. Docs: ARCHITECTURE §7, DECISIONS (ADR-ME-016), TROUBLESHOOTING (TS-019 resolved, TS-020, TS-021), VALIDATION_CHECKLIST, CONFIG `runner:`, PREREQUISITES (`flock`), INSTALLATION_GUIDE §15, INVENTORY (BLK-002 resolved).
- **Reason:** acceptance review findings OBS-015/OBS-016; owner request.
- **Validation performed:** run5 18/19 (T14 test-timing failure, diagnosed, preserved); run6 19/19 including T9 on the current runner, SIGKILL daemon cleanup, stale takeover with decoys and a live second run, four fail-closed cases, matching/mismatching device identity, exit 124/137, exclusivity, heartbeat beyond the lease, control command after every test; protected-resource snapshot identical. **Not validated:** real network drops, long sessions, other hosts/OS/users, other adapters, heartbeat behavior during an ssh outage longer than the lease.
- **Related:** ADR-ME-016, OBS-015/016 (resolved), OBS-020/021, EV-044–EV-047.

## 2026-10-14 — Phase 0 acceptance review; exit-code classification fix
- **Change:** `me_runner.py`: added `classify_exit` (status `remote_timeout_ambiguous` replaces `remote_timeout`); `test_runner_ac01.py`: added T12. Docs: stale statements corrected (ARCHITECTURE, INVENTORY, CONFIG), TS-018, TS-019 (open), ADR-ME-016 limits, statuses.
- **Reason:** acceptance review found a misclassification (exit 124/137 reported as timeout) and an orphaned-daemon gap.
- **Validation performed:** before/after live commands, 9-case unit table, run4 11/11 (T9 Appium tests skipped, so not re-run on the current runner), SIGKILL timing from host timestamps, orphan-daemon reproduction, evidence audit. **Not validated:** a fix for the orphan-daemon gap (not implemented).
- **Related:** EV-039–EV-043, OBS-010 (resolved), OBS-015–OBS-019.

## 2026-10-14 — Removed an unrelated tool from the project documentation
- **Change:** per owner clarification, the emulator boot script is unrelated to ME; removed the association from setup docs, config and the protected-resource wording (ADR-ME-010: protected because it is the only emulator). Test snapshot no longer checks that script's processes.
- **Validation:** text search of `setup/`, tracker and `phase0-tools/` (none left), YAML parsed, links checked. `test_runner_ac01.py` syntax checked only, **not re-run**. Raw evidence under `runs/` is unchanged except two renamed pid-snapshot files.

## 2026-10-14 — Post-restart access verified; after-restart checklist added
- **Change:** TS-001 extended with the recurrence and an after-restart checklist. **Validation:** ping, port 22, `ssh-add -l`, BatchMode login (`ok`, exit 3) and read-only host/emulator check performed; no changes made to host or emulator.

## 2026-10-13 — Runner timeout/cleanup/lock prototype validated (AC-0.1)
- **Change:** Added `phase0-tools/` (`me_runner.py`, `engine_appium.py`, `test_runner_ac01.py`; Phase 0 validation tooling, not the skill). Docs updated: ARCHITECTURE §7, DECISIONS (ADR-ME-016), TROUBLESHOOTING (TS-002 mitigated; TS-015–TS-017), VALIDATION_CHECKLIST (rows 6, 7, 25–28), ENVIRONMENT_CONFIG (`runner:` section, runner timing values), INSTALLATION_GUIDE §15.
- **Reason:** Phase 0 AC-0.1 (runner-level timeout and remote cleanup; exclusive device sessions per ADR-ME-015).
- **Validation performed:** test suite run 3 = 13/13 with independent ssh probes; run 1 (12/13, leaked forward) and run 2 (13/13 with two result flaws) preserved; negative control; 5× repeat; protected resources identical before/after; YAML parsed; links checked; no private-key patterns. **Not validated:** real network drops, long sessions, other hosts/OS/users, other engine adapters, foreign-automation detection.
- **Side effects:** per-run dirs under `~/.me-runs/` on the host (640 KB, not pruned). Two pieces of my own test residue were removed manually (forward `tcp:8200`, one UiAutomator2 server process).
- **Related:** ADR-ME-016, TS-015–TS-017, EV-033–EV-038.

## 2026-10-13 — Engine strategy confirmed (ADR-ME-014 locked, ADR-ME-015 added)
- **Change:** Appium + UiAutomator2 recorded as selected primary; Mobile MCP and Maestro retained; adapter separation, exclusive device-scoped sessions and a later three-engine skill comparison required; residue (backup tar, `~/.maestro/`, helper packages) protected. Updated config, prerequisites, installation guide, architecture, inventory, decisions.
- **Reason:** owner decision. **Validation:** documentation only; YAML parsed; links checked; no engine/package/backup/emulator change. The ADR-ME-015 design is not yet implemented or tested.

## 2026-10-13 — Engines installed on the host and compared; `pm clear` proven (Phase 0)
- **Change:** Installed Appium 3.8.0 + uiautomator2 8.7.0, Maestro cli-2.11.0, Mobile MCP 1.0.10 in `~/me-engines/` on the host (ADR-ME-013); config/prereqs/install/architecture/inventory/troubleshooting/decisions updated (ADR-ME-013, ADR-ME-014 proposed; TS-011–TS-014).
- **Reason:** owner-authorized engine comparison and InjuredAndroid testing. **Affected device state:** +3 Appium helper packages; InjuredAndroid local data erased by authorized `pm clear` (backup tar on host).
- **Validation performed:** 3 engines × 8 scenarios × 3 reps (24/24 each); `pm clear` before/after listing 22→0 files; post-run footprint diff (settings unchanged, no forwards, qemu pid unchanged). **Not validated:** engine selection by owner, other apps/devices/Android versions, runner-level timeouts.
- **Related:** ADR-ME-013, ADR-ME-014, TS-011–TS-014, EV-023–EV-032.

## 2026-10-13 — APK lifecycle validated once (Phase 0 tasks 0.8–0.12)
- **Change:** Checklist rows 15–17 updated; TS-009 added. **Reason:** owner-approved lifecycle test on `emulator-5554` for `com.intoxalock.servicecenterbeta` (EV-019–EV-021). **Side effect:** that test package remains installed on the shared emulator. **Validation:** executed with verification; data-removal effect of `pm clear` not proven; no clean-environment or multi-device test.

## 2026-10-13 — Test-APK inspection findings recorded
- **Change:** Inventory gained emulator package state; TS-008 added. **Reason:** Phase 0 task 0.8 preparation (EV-015–EV-018). **Affected files:** `ENVIRONMENT_INVENTORY.md`, `TROUBLESHOOTING.md`, tracker. **Validation:** read-only commands only; no device changes.

## 2026-10-13 — ADR-ME-009 expanded; portability requirements added to phases
- **Change:** ADR-ME-009 retitled "Environment-Independent Android Device Support" with 10 requirements (same ID, no duplicate); ADR-ME-010 restated (no separate AVD; APK safety gate). Portability requirements added to tracker Phases 0, 1, 2, 3, 4, 16, 19.
- **Reason:** Owner decision. **Affected files:** `DECISIONS.md`, tracker. **Validation:** documentation edit only; no device operation performed. **Related:** ADR-ME-009, ADR-ME-010.

## 2026-10-13 — Setup documentation system created
- **Change:** Created `setup/` (README, ENVIRONMENT_CONFIG.yaml, PREREQUISITES, INSTALLATION_GUIDE, ARCHITECTURE, ENVIRONMENT_INVENTORY, TROUBLESHOOTING, CHANGELOG, DECISIONS, VALIDATION_CHECKLIST, MIGRATION_GUIDE, claude/REBUILD_AND_CONTINUE_PROMPT).
- **Reason:** Permanent, history-independent record for rebuild, validation and migration (ADR-ME-011).
- **Affected files:** all files under `setup/`; `../MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-009…012 added, D-001 resolved, change log, handoff).
- **Validation performed:** `ENVIRONMENT_CONFIG.yaml` parsed successfully with PyYAML 6.0.3 (`yaml.safe_load`). Read-only inspection of dev machine and host (versions, SDK packages, env). Not validated: installation guide on a clean machine; every ◻ command in the guide; migration procedure.
- **Related:** ADR-ME-009, -010, -011, -012; TS-001…TS-007.

## 2026-10-13 — Decisions recorded
- **Change:** ADR-ME-009 (environment independence), ADR-ME-010 (use existing `emulator-5554` as protected resource), ADR-ME-012 (ssh-agent key handling).
- **Reason:** Owner instructions and Phase 0 findings. **Validation:** documentation only; EV-007, EV-009, EV-010 support facts.

## 2026-10-13 — Phase 0 environment findings (history imported from the tracker)
- **SSH:** agent session auth fixed by loading the key into ssh-agent (TS-001; EV-001, -005, -007). Validated: `echo ok; exit 3` → `ok`, 3.
- **Host inventory:** KVM usable, SDK tools, 3 AVDs, `emulator-5554` listed (EV-006, EV-008).
- **Emulator identity:** running AVD missing from the default listing, explained by `ANDROID_AVD_HOME` (TS-003; EV-009, EV-010).
- **Screenshot, stderr, timeout:** EV-011, EV-012, EV-013 (TS-002 remote process not killed by client timeout).
- **Dependency versions observed** (not changed): adb 37.0.0, emulator 36.4.9.0, cmdline-tools 12.0, Java 25.0.3, Python 3.13.12, Node 22.22.2, Appium 3.8.0 + uiautomator2 8.7.0 (dev VM only).
- **No environment changes were made by ME work to date** (no installs, no emulator operations, no APKs).
