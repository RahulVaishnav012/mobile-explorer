# Phase 2 — Device + APK Lifecycle: scope, authorization and implementation status

> **Status: Phase 2 is `COMPLETE`** (started 2026-10-21; closed 2026-10-21 on the owner's approval within the documented scope, DEC-060; tracker Section N.1). This document began as a proposal (2026-10-20, DEC-051) and records the owner's authorization. It is guidance, not a standing permission: permanent commands still require an explicit `--authorize <command>:<package>` each time (and `--acknowledge-recovery-limits` for reset and clean reinstall).

## 1. Objective and acceptance (from the tracker)
- **Objective:** reliable device and APK lifecycle control through the runner.
- **Acceptance:** a designated test APK is installed, launched, stopped, restarted, reset and verified via the runner with reproducible results.
- **Validation:** repeated lifecycle runs via the runner; development evidence under `runs/dev/phase2-<timestamp>/`.

## 2. Owner authorization (2026-10-21) — recorded, not asked again
Designated test application: **InjuredAndroid (`b3nac.injuredandroid`)**. A disposable app is not required. Scope: that package only, on the existing selected test emulator (`emulator-5554` at the time of writing).

| Authorized | Notes |
|---|---|
| Obtain the APK from the installed app, or use a verified matching local APK | read-only on the device; copy goes to a run-owned host directory |
| Copy the designated APK to a run-owned directory on the execution host | `~/.me-runs/<run-id>/lifecycle/apk/` |
| Install, launch, force-stop and restart the app | "restart" = the application only |
| Clear its data; uninstall and reinstall it | **only after** the backup conditions below |

Not authorized (unchanged): restarting, wiping or reconfiguring the emulator; any other AVD; unrelated apps; automation engines, helper packages, MobSF, existing backups (including `~/me-engines/backup/injuredandroid-data-before-clear.tar`), `~/.maestro/`, historical evidence; disabling SSH host-key checking; storing credentials.

**Backup conditions before any destructive step** (owner): (1) record installed package, version, signing identity and APK paths, handling split APKs; (2) obtain and verify a reinstallable APK set before uninstalling anything; (3) take a fresh backup of the app's data and keep the old backup separate; (4) verify the backup is readable and record its inventory and checksum, and state what it covers, what it cannot preserve and how restoration works (a checksum alone does not prove restoration); (5) if either a usable backup or a reinstallable APK set is unavailable, continue non-destructive work and report the blocker before clearing data or uninstalling.

## 3. What exists after Phase 1 (reused, not rebuilt)
Device list/select, exclusive device lock with heartbeat, identity binding (`adb -s`), per-command timeouts, run-owned cleanup, activity resolution, run directory writer, JSON/exit-code conventions.

## 4. Phase 2 implementation (new code only; exploration unchanged)
Module `mobile-explorer/scripts/me_lifecycle.py` and subcommands of `me.py`; documentation in `mobile-explorer/reference/lifecycle.md`. Exploration code never imports the lifecycle module (tested).

| Command | Effect | Authorization token |
|---|---|---|
| `apk-info` | inspect an APK set (`--apk-set DIR`) or copy the installed APK(s) to a run-owned host directory and inspect them (`--from-installed`) | none (read-only) |
| `status` | package, version, signing, uid, paths, running/foreground, data inventory | none (read-only) |
| `install` | `--mode replace` (update in place, **keeps data**) or `fresh` (package must not be installed) | `install:<pkg>` |
| `launch` / `stop` / `restart` | start, `am force-stop`, stop-then-start; state transitions verified | `launch:`, `stop:`, `restart:<pkg>` |
| `backup` | stop the app, tar `/data/data/<pkg>` to a run-owned host directory, verify, write `backup.json`; `--verify FILE` re-verifies read-only | `backup:<pkg>` |
| `restore` | snapshot current data, replace data from a verified backup, re-apply owner/mode/SELinux context, verify against the backup inventory | `restore:<pkg>` |
| `reset` | `pm clear` — **removes app data**; needs a verified backup that still matches the current data | `reset:<pkg>` |
| `reinstall` | `--mode clean` (uninstall then install: **removes data**, needs backup + APK set) or `--mode replace` (**keeps data**) | `reinstall:<pkg>` |

Safety rules: the token must equal `<command>:<package>` exactly, so exploration authorization never authorizes a lifecycle command and one operation never authorizes another; system and engine-helper packages are refused before any device command; mutating commands run inside the runner's exclusive device session; every operation records intent, pre-state, steps, verified post-state and explicit checks in `runs/<run-id>/lifecycle/operation.json`; `--dry-run` records the plan without changing anything; failures are reported with the real resulting state and never retried blindly.

## 5. Output organization (ADR-ME-018)
Lifecycle commands write their own run directory (`device/`, `lifecycle/`, `logs/`, `errors/`, no exploration folders). Development evidence for Phase 2 is kept under `runs/dev/phase2-<timestamp>/` with a README; ordinary application results are separate. Earlier evidence is not moved.

## 6. Known limits of the backup (stated up front)
It covers `/data/data/<package>` (files, databases, shared_prefs, caches) with names, sizes, modes, numeric owners and sha256 per file; SELinux contexts are recorded in the manifest. It cannot preserve Android Keystore keys: this app stores an AndroidX EncryptedSharedPreferences file whose master key lives in the system keystore and is deleted when data is cleared or the app is uninstalled, so a restored encrypted file exists but is expected to be unreadable by the app (first inferred, then directly observed on 2026-10-21: AEADBadTagException; the app replaced the unreadable keyset). Runtime permission grants are recorded, not restored. The app's uid can change on reinstall (ownership is re-mapped on restore).

## 7. Progress
Implemented and validated on 2026-10-21; results in `runs/dev/phase2-20261021-033553/RESULTS_SUMMARY.md` and the tracker's Phase 2 record. The backup limit in section 6 was confirmed by measurement: the keystore entry for the uid went 1 -> 0 at the first `pm clear` (OBS-032). Status: IN_PROGRESS, awaiting the owner's closure review.

**Follow-up (2026-10-21, DEC-055..057):** `reset` and `reinstall --mode clean` now also require `--acknowledge-recovery-limits <operation>:<package>`; restore results separate file restoration from application-state restoration; evidence in `runs/dev/phase2-followup-20261021-050020/`.

**Closure (2026-10-21, DEC-059..060):** L8 fixed (`status --backup` reports `file_comparison`); Phase 2 closed with limitations L1-L7, L9, L10 accepted by the owner. Evidence in `runs/dev/phase2-closure-20261021-062453/`.
