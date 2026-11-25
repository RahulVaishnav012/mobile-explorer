# Phase 2 results summary (2026-10-21) — Phase 2 stays IN_PROGRESS pending owner closure review

## What was built
Permanent lifecycle commands (`me.py apk-info | status | install | launch | stop | restart | backup | restore | reset | reinstall`) in `mobile-explorer/scripts/me_lifecycle.py`, documented in `reference/lifecycle.md` and `SKILL.md`. Each mutating command needs `--package` and `--authorize <command>:<package>` (exact match). They run in the runner's exclusive device session and record intent, pre-state, steps, verified post-state and explicit checks in `lifecycle/operation.json`. Exploration never imports them.

## Tests and results
| Suite | Result | Evidence |
|---|---|---|
| Phase 2 offline (17 tests; fake device/host, real `bash -n`, real tar helper) | 17/17 (earlier run1: 14/15, a faulty test assertion; kept) | `01-offline/run5/` |
| Mutation check (5 broken safety properties) | all 5 caught | `01-offline/mutation-check.txt` |
| Live stage A (non-destructive) | passed (attempt 6 of 6; attempts 1–5 stopped by Wi-Fi outages or their consequences before any destructive step, kept) | `04-live/` |
| Live stage B (destructive) | passed, 14 steps, all checks ok | `04-live/stageB.console.txt`, `stageB-analysis.txt` |
| Phase 1 offline after changes | 30/30 (also with a polluted `ME_*` environment) | `07-final/phase1-offline/` |
| Phase 1 online after the lifecycle sequence | 10/10 | `06-phase1-regression/online/` |
| Runner regressions (19) | not rerun: `me_runner.py`, `engine_appium.py`, `me_explorer.py`, `ui_appium.py` are byte-identical to the Phase 1 closure hashes | `05-postflight/` |

## Exactly what happened to InjuredAndroid (b3nac.injuredandroid) and its data
As found: version 1.0.9 (code 17), one APK (no splits), signer SHA-256 `df392dad…`, uid 10150, first installed 2026-03-18, data directory of 8 entries (7 folders and `shared_prefs/b3nac.injuredandroid.encrypted.xml`, 1282 bytes, sha256 `5de5b011…`), one keystore entry for the uid.
1. The APK set was copied from the installed app to a run-owned host directory and verified (zip integrity, signature, version, device sha256 == host sha256) and proven installable by an in-place replace-install (data kept).
2. A fresh backup was taken (tar, 8 members, sha256 `43e62aab…`, inventory digest `fee7f427…`), verified, and copied to the dev VM (`backups/backup-1/`). The old backup (`741f33f5…`, 86528 bytes) was never touched.
3. Launch, stop, restart ×3: every transition verified (foreground, pids, new pid after restart).
4. `reset` (pm clear) then `restore`, twice: the original files were really gone after each reset (8 entries → 1), and each restore reproduced the backup exactly.
5. A new archive of the restored data has the same inventory digest as the original backup (independent proof).
6. `reinstall --mode clean` (uninstall, then install of the verified APK set): the data was removed; the uid changed from 10150 to 10155 and first-install time changed; same version and signing identity; installed APK sha256 equals the set. `restore` then re-mapped owner ids and SELinux categories (`c155…`) and verified with zero differences. A final archive again matched the original digest.
7. `reinstall --mode replace` kept the data (inventory digest unchanged, permission grants unchanged). The app launched and stopped normally at the end.

## Was the original data restored, and how was that verified?
At the file level: yes. Paths, types, sizes, modes, mapped owner ids, mapped SELinux contexts and sha256 of every file match the original backup, checked three ways: against the backup inventory after each restore, by a fresh archive of the restored data whose inventory digest equals the original, and by an independent inspection of the dev-VM copy of the backup.
At the application level: not fully, and this was measured. `pm clear` deleted the app's Android Keystore master key (keystore entries for the uid: 1 → 0). `encrypted.xml` is an AndroidX EncryptedSharedPreferences file, so the restored file is byte-identical but the app cannot decrypt it. The key is outside `/data/data`, was not backed up (outside the authorization), and cannot be recreated. Whether the app copes with that was not tested beyond a normal launch; the Phase 1 online suite (which explores the flag screens) passed 10/10 afterwards.
Also differing from "as found": uid 10150 → 10155, first-install and last-update times, the APK path suffix (replace-installs update the last-update time).

## Remaining blockers and limitations
- The Wi-Fi link to the host drops for tens of seconds at a time (95–100% loss measured). Read-only steps retry; mutating steps are never retried automatically; an interruption mid-step is recorded as "outcome unknown". One drop left a stale lock (`me-20261021T035113-290aca1a`, my own dry run) that was released by proven run id.
- Live validation covered one app, one emulator, user 0, `/data/data` only, root-capable emulator. `install --mode fresh` was proven offline and through the clean reinstall's install step, not as a stand-alone live command. An installer failure code was exercised offline (a real device command failure live was a link failure during force-stop, handled and recorded).
- Keystore-bound data cannot be preserved (above). External storage is not handled.
- Phase 2 acceptance is demonstrated here but not closed; closure needs the owner's review.
