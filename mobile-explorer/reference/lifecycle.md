# Lifecycle commands

Separate from exploration: `explore` does not install, stop, clear or uninstall anything, and the lifecycle code is not imported by the exploration path. Authorization to explore does not authorize any lifecycle operation. For exploration instructions see [exploration.md](exploration.md); for CLI conventions and exit codes see [interfaces.md](interfaces.md).

## Commands (`python3 -B "$SKILL_DIR/scripts/me.py" <command> --package <pkg> ...`)
| Command | What it does | Needs |
|---|---|---|
| `apk-info --apk-set DIR` or `--from-installed` | validate an APK set (zip integrity, one base, one signer, signatures verify, package/version/launcher). `--from-installed` first copies the installed APK(s) to a run-owned host directory and checks device sha256 == host sha256 | nothing (read-only) |
| `status [--backup FILE]` | installed?, version, signatures, uid, APK paths, running pids, foreground, data inventory, keystore status. With `--backup`: compares the current files with that verified backup and reports a `file_comparison` (`match`, `different` or `unverified`) | nothing (read-only) |
| `install --apk-set DIR --mode replace\|fresh` | `replace` updates in place and **keeps data**; `fresh` requires the package not to be installed. Downgrades are refused | `--authorize install:<pkg>` |
| `launch`, `stop`, `restart` | start the launcher activity, `am force-stop`, stop then start; transitions are verified (foreground/pids). `launch` and `restart` report `launch_outcome` (below) | `--authorize launch:<pkg>` etc. |
| `backup` | force-stop, copy `/data/data/<pkg>` into a tar in a run-owned host directory, verify, write `backup.json` + `inventory.json`. `backup --verify FILE` re-verifies read-only | `--authorize backup:<pkg>` |
| `restore --backup FILE` | snapshot the current data, replace it from the verified backup, re-apply owner/mode/SELinux context (mapped to the current uid), verify against the inventory | `--authorize restore:<pkg>` |
| `reset --backup FILE` | `pm clear`: **removes the app data and its keystore keys**. Needs a verified backup that still matches the current data | `--authorize reset:<pkg>` and `--acknowledge-recovery-limits reset:<pkg>` |
| `reinstall --mode clean\|replace --apk-set DIR [--backup FILE]` | `clean` = uninstall then install: **removes the data and its keystore keys** (needs `--backup`); `replace` = in-place update: **keeps the data**. A clean reinstall uses the same version as installed | `--authorize reinstall:<pkg>`; clean also `--acknowledge-recovery-limits reinstall-clean:<pkg>` |

`launch_outcome` (also in `operation.json` and the command output): `launched_foreground` (the target's activity is in front and its process runs; exit 0); `launched_prompt_pending` (the process runs and a system permission prompt that the target itself launched is in front; checked through the prompt activity's launching package; exit 0; the prompt is left unanswered for `permission-prompt-inspect`); `unverified` (the evidence does not establish a launch: unreadable foreground, an unrelated window or another package's prompt in front, a prompt whose requester or process cannot be read; status `verification_failed`, exit 70); `failed` (`am start` reported an error, or an unrelated window is in front and no process exists; error `launch_failed`, exit 70). Both non-success outcomes exit 70 (the project's failure code); `launch_outcome` and the status tell them apart.

Common options: `--serial`, `--dry-run` (read-only checks and a recorded plan; nothing is changed, no acknowledgment needed). Host paths (`--apk-set`, `--backup`) must be run-owned (`~/.me-runs/me-*/lifecycle/...`).

## Authorization and refusals
- The token is exactly `<command>:<package>` and must equal the command and `--package` (for example `--authorize reset:com.example.app`). Anything else is refused before any run directory, session or device command exists (exit 64).
- Refused before any device command: invalid package names, system packages (`android.`, `com.android.`, `com.google.android.`, anything flagged SYSTEM) and automation helpers (`io.appium.`).
- Mutating commands run inside the runner's exclusive device session (lock, heartbeat, identity binding, command timeouts, run-owned cleanup). A busy or ambiguous device is a refusal (exit 75).
- Wrong package for an APK set, a downgrade, an invalid APK set, a missing, unverifiable or stale backup, an uninstalled package: refused with nothing changed.

## Recovery limits and the acknowledgment (reset and clean reinstall)
`reset` and `reinstall --mode clean` delete the app's Android Keystore keys. A `/data/data` backup does not contain them, so data encrypted with those keys (for example an AndroidX EncryptedSharedPreferences file) is expected to be unreadable after a restore, and a `/data/data` backup cannot undo that. ME does not copy or extract keys; recovery by other means was not evaluated and is not claimed.

Before either operation the caller states that it understands this, in addition to the operation authorization:
- Pass `--acknowledge-recovery-limits reset:<pkg>` or `--acknowledge-recovery-limits reinstall-clean:<pkg>`. The value must match the operation and package exactly; it is a flag value, so automation needs no prompt.
- Without a matching value the command is refused before any run directory or device command exists (exit 64, code `recovery_acknowledgment_required`, with the disclosure and the exact flag to pass). The library applies the same guard if it is called directly.
- The acknowledgment is recorded in `operation.json` (`intended.acknowledged_recovery_limits`) and in the command output; the backup, current-data match and package checks still apply.
- Keystore state is reported as `present`, `none_observed` or `unknown`. The count covers legacy keystore file names for the app uid only: a present entry does not prove it is the key that encrypted the data, and an unknown or zero count does not prove that no keys exist.

## What is recorded and verified
Each run writes `runs/<run-id>/lifecycle/operation.json`: intended operation, pre-state, steps, result, post-state and explicit checks (`check`, `expected`, `observed`, `ok`). The outcome is `ok` only if every check passed; otherwise `verification_failed` (exit 70). A step interrupted by SIGINT/SIGTERM is recorded as `outcome: unknown`, nothing more runs and the exit code is 130. Read-only steps retry on link drops; mutating steps do not.

## Reinstall semantics
`reinstall --mode clean` **removes app data** (uninstall + install); `--mode replace` **keeps app data**. The record states `mode_requested`, `mode_performed` and what was observed (`data_preserved`, uid and first-install time before and after, keystore status before and after, `irreversible_losses_observed`).

## Backup: what it covers and what it cannot preserve
- Covers everything under `/data/data/<package>` (databases, shared_prefs, files, caches) with names, types, sizes, modes, numeric owner ids and sha256 per file. SELinux contexts and the keystore status at backup time are recorded in `backup.json`.
- Cannot preserve: Android Keystore keys; runtime permission grants (recorded, not restored); device-protected storage (`/data/user_de/0/<package>`, outside the `/data/data` backup; observed removed by a clear and recreated by the app); the uid after a reinstall (ownership is re-mapped); process state, notifications, accounts, external storage.
- Verification: the archive is re-read, its sha256 and size are checked, its inventory is re-derived and compared with `inventory.json` and with the live data. A checksum proves the archive is unchanged and readable, not that a restore works.

## What was inspected, what is in the backup, what was restored, what recovered
Backup, restore and reset records carry a `coverage` block that keeps four things apart: (1) storage areas inspected (internal storage `/data/data/<package>`, inventoried before and after); (2) storage areas included in the backup (the same internal storage only); (3) file restoration (`verified`, `failed` or `unverified`, internal storage only); (4) functional application-state recovery (`unverified` unless a functional check was made). `not_included_in_backup` always names device-protected storage (`/data/user_de/<user>/<package>`), external storage, Keystore keys, runtime grants and app-ops, system-side state (jobs, channels, standby bucket, accounts, default handlers) and process state; `known_exclusions` repeats the Keystore, device-protected, grants and system-side items even for a backup made before they were listed. A verified restore never means the application recovered.
Backup metadata (`backup.json`, `inventory.json`, `tar.stderr`, the restore fix script) and the tar are owner-only on the execution host from creation (umask 077 in the backup script, in every host-text write and in the host helper); the commands set the umask themselves, so a permissive caller umask does not weaken them.

## What a successful restore guarantees
`restore` reports two separate results, in `operation.json` and in the command output:
- `file_restoration` (`verified`, `failed` or `unverified`): the files under `/data/data/<package>` match the verified backup inventory (paths, types, sizes, modes, mapped owner ids, mapped SELinux contexts, sha256). That is all it guarantees.
- `application_state_restoration` (`verified`, `failed` or `unverified`): `unverified` unless a functional check of the app reading its restored state was performed; the restore command does not perform one. `checked` and `not_checked` list what was and was not examined.
- `known_exclusions` (what a backup cannot preserve), `irreversible_losses` (for example a keystore entry that existed at backup time and is absent now, status `lost`, `observed: true`; `unknown` when the backup or the device did not report it; `unverified` when an entry exists but is not proven to be the right key) and a `guarantee` sentence.

Restoration is never reported as "original application state restored".

## File comparison (`status --backup FILE`)
This is a read-only comparison, not a restore, and it is never described as one. It reports `file_comparison.outcome`: `match` (the files equal the verified backup inventory), `different` (with the `differences`, at most 20 listed, and a `difference_count`) or `unverified` (the files could not be read: app not installed, or the data directory's inventory could not be read or parsed; a `reason` is given). It also lists `observations_since_backup` (keystore and similar facts) and states `application_state.assessed: false`: a file comparison does not test whether the app works with the files. The command output repeats the outcome as `file_comparison`.

## Limits
Single user (user 0), `/data/data` only, requires a root shell on user 0. The su form is VERIFIED on every state probe by the shared bounded probe (`su -c id`, then `su 0 id`; states ok, denied, unavailable, timeout, unknown) and every root command then uses that form (stdin-fed root `sh`, no nested quoting); with no verified form no root command is rendered and the operation refuses as `root_unavailable` (denied or inconclusive roots are reported as `unavailable` or `unverified`). Binary streams (backup tar) use `adb shell` for the `su -c` form because `adb exec-out su -c ...` corrupts binary data on Magisk devices (measured); `su 0` keeps `exec-out`. The restore upload (`adb shell su -c 'tar -xf -' < tar`) is covered offline only; its byte-exactness on a Magisk device is not yet shown live. External storage and other users are not handled. File names containing `'`, newline or `|` are refused by the restore script. Keystore-bound data cannot be recreated by restore.

## Stop verification (2026-12-01)
`stop` force-stops, then polls for 15 s and checks that no process of the target remains and that it is not in front. `pidof` matches by process name only, so when a process remains the operation reads its owner (read-only `ps`) and compares it with the package uid: `residual_process.classification` is `target_uid_process_present_after_force_stop`, `other_uid_name_match_only` (not counted against the stop), `mixed` or `identity_unavailable` (a failure, never a pass). The result keeps the `poll_history` (time, pids, stopped flag, foreground). A process that appears after a confirmed force-stop is reported as that; the tool cannot say why it started (background work, a bound service or another component are all possible) and does not kill it or repeat the force-stop to obtain a pass. `backup`, `restore`, `reset` and `reinstall` refuse with `stop_not_verified` before any data step when the stop is not verified; `restart` records the failed check and reports its own launch outcome.

