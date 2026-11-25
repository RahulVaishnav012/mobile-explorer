# Phase 2 follow-up results (2026-10-21) — Phase 2 stays IN_PROGRESS

## Correction to the Phase 2 summary
`runs/dev/phase2-20261021-033553/RESULTS_SUMMARY.md` (kept unchanged) said the restored encrypted file "cannot be decrypted by the app" as if measured. At that time it was **inferred** (keystore entry count 1 → 0 plus the EncryptedSharedPreferences marker); no decryption attempt had been observed. This follow-up observed it directly (below) and corrected the wording in the live documents; the records carry an erratum.

## What changed
- **Destructive-operation gate:** `reset` and `reinstall --mode clean` now also require `--acknowledge-recovery-limits <operation>:<package>` (`reset:<pkg>`, `reinstall-clean:<pkg>`), bound to the operation and package, recorded in `operation.json`, refused before any run directory or device command (exit 64, code `recovery_acknowledgment_required`, disclosure plus the exact flag) and guarded again in the library. Scriptable, no prompt; dry runs need none; backup verification, current-data matching, package authorization and protected-package refusals are unchanged.
- **Restore reporting:** results and CLI summaries now separate `file_restoration` (verified/failed/unverified) from `application_state_restoration` (unverified unless a functional check is performed; the command performs none) and list `known_exclusions`, `irreversible_losses` (lost / unknown / unverified) and a precise `guarantee`. Keystore state is `present`, `none_observed` or `unknown`; unknown is never read as "no keys". Backup manifests record the keystore state at backup time. `status --backup FILE` compares current files with a backup read-only.
- **Skill format:** `mobile-explorer` now follows the CommunityTools conventions (see `00-communitytools-review/CONVENTIONS.md`): valid frontmatter, an 86-line `SKILL.md` with purpose, When to use, Prerequisites, a routing table, flows, authorization boundaries, outputs, linked references and an Anti-Patterns section; detail in `reference/exploration.md` (new), `lifecycle.md`, `INDEX.md` (new navigator) and the existing references. CommunityTools' linter rules applied to a copy of ME: 0 violations (baseline 4). All 27 documented flags exist and all 12 example commands parse.

## Tests
| Suite | Result |
|---|---|
| Phase 2 offline (22 tests) | 22/22 (`04-final/phase2-offline/`); first run after the API change 16/17, then 18/22 while the new tests were being fixed (a real defect found: the refusal dropped its structured detail; plus test-harness issues); all kept |
| Mutation check of the new safeguards (5 mutants) | all caught |
| Phase 1 offline | 30/30, run with a polluted `ME_*` environment |
| Docs vs CLI | 27/27 flags, 12/12 examples |
| Runtime files Phase 1 validated live (explorer, engines, runner, config) | byte-identical to the Phase 1 closure hashes; `me.py` and `me_run.py` changed (lifecycle only) and a live scoped `explore` ran on the final `me.py` (completed, counts consistent) |
| Phase 1 online suite / runner regressions | not rerun (unchanged code; scoped live explore as smoke) |

## InjuredAndroid now (read-only check at the end)
Installed, version 1.0.9 (17), signing identity `4b5abae7`, **uid 10155**, **stopped**. Data files: all original files are restored except `shared_prefs/b3nac.injuredandroid.encrypted.xml`, which the **app itself rewrote** during my probe (hash `5de5b011…` → `87661ed3…`, same size). A new keystore entry `10155_USRPKEY__androidx_security_master_key_` exists (created by the app). `status --backup`: before the probe 0 differences, after the probe 1 difference.

## What the live checks established
- Read-only history review: the device log buffers keep only seconds, so no earlier decryption outcome could be recovered; the older Phase 0 backup contains no encrypted preferences.
- Static analysis: the encrypted preferences are opened by `FlagsOverview` (and `SettingsActivity`), using the legacy `MasterKeys.getOrCreate` (creates a new key if missing). The "Flags Overview" button sits below the visible list; ME's explorer cannot scroll, so no exploration run could reach it. `fav` is not that control (its tap restarts `MainActivity`; scoped probe 1: `no_change`, no keystore or prefs change).
- Manual probe 2 (scroll once, tap the button once): `FlagsOverview` opened (foreground confirmed, process stayed alive, no crash); the log shows **`AndroidKeysetManager: cannot decrypt keyset: AEADBadTagException`** and **`cannot read keyset: InvalidProtocolBufferException`** (twice each). The app then replaced the unreadable keyset (file rewritten, new key created). The screen shows all 18 flags red (consistent with a fresh keyset; it also is what a never-solved app shows, so it does not show what was lost).
- Not observed or unverified: what the original encrypted file contained (never read), whether any flag progress was lost (no flag was ever submitted in a recorded run), behaviour of other screens that touch the same file.

## Recovery with the existing backups
The old encrypted bytes exist in backups 1–3 (byte-identical, dev-VM and host copies), and `restore` can put those bytes back at file level. No backup contains the old keystore key and ME cannot recover it, so the restored file would again be undecryptable and the app would again replace it. The older Phase 0 backup has no encrypted preferences. No recovery of the lost key is possible or promised.

## Backup and restore: exact guarantees
Backup: a verified archive of `/data/data/<pkg>` (sizes, modes, owners, sha256), recorded SELinux contexts and keystore state at backup time. Restore guarantees only that the files match the verified backup inventory. It does not guarantee decryption of keystore-bound data, permission grants or app behaviour. `reset` and clean `reinstall` delete the app's keystore keys and the backup cannot undo that.

## The two live gaps (`05-live-gap-analysis.md`)
Standalone `install --mode fresh`: disclosed limitation, not a blocker (the same install code path ran live after a real uninstall). Lifecycle interruption with a real signal: disclosed limitation, not a blocker (shared runner cleanup is live-validated; lifecycle recording is offline-verified). Neither is a Phase 2 acceptance criterion; optional live checks are described with exact scope and impact and were not run.

## Recommendation
Phase 2's acceptance criteria are demonstrated and no acceptance blocker remains. Closure is the owner's decision and should explicitly accept: the keystore loss and its now-observed application-level effect (old encrypted content unrecoverable; file-level restore only), the two live gaps, the unstable Wi-Fi link, and the new coverage finding that ME cannot reach off-screen controls (a Phase 3/4 matter). Phase 2 is not marked complete.
