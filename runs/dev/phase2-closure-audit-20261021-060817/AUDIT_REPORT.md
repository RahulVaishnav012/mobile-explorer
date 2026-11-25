# Phase 2 final closure audit (2026-10-21)

Scope: read-only audit of the current code and of the raw Phase 2 and follow-up evidence. No Phase 3 work, no destructive test, no restore of the old encrypted file, no clear/reinstall, no emulator change. Phase 2 stays `IN_PROGRESS` until the owner approves closure.

Evidence used (raw): `runs/dev/phase2-20261021-033553/` (Phase 2), `runs/dev/phase2-followup-20261021-050020/` (follow-up), this directory (audit checks), Phase 0/1 evidence for the unchanged runtime.

## 1. Current code versus tested code
- Every skill, reference and test file matches the hashes recorded with the final offline runs of the follow-up (scripts 10/10, documents and tests 14/14); no file was modified after those runs except one documentation sentence in `reference/lifecycle.md` (recovery wording; format checks re-run, 35/35). `00-code-vs-tested/`.
- Runtime files Phase 1 validated live (explorer, engines, runner, config, simulated engine) are byte-identical to the Phase 1 closure; only `me.py` and `me_run.py` changed (lifecycle commands).
- The live destructive stages ran an earlier `me_lifecycle.py` (snapshot with hashes in the Phase 2 evidence). It differs from the final code by the follow-up changes: acknowledgment gate, restore reporting, keystore status, `status --backup`, backup manifest keystore fields, interruption recording. Those were verified offline (22/22, mutation checks) and, for the reporting function, live through `status --backup`. **They have not been exercised in a live destructive run**; none was run (instruction).

## 2. Requirement-by-requirement table
| # | Requirement | Implementation | Evidence | Result | Limitation |
|---|---|---|---|---|---|
| 1 | Installed (acceptance) | `install`, `reinstall` through the runner | stage A and B install steps with checks (installed APK sha256 == verified APK set); `install_after_uninstall` after a real uninstall | PASS | stand-alone `install --mode fresh` not run live (L6) |
| 2 | Launched | `launch` (foreground and pid checks) | 3 cycles plus later launches, all checks ok | PASS | |
| 3 | Stopped | `stop` (no pid, not foreground) | 3 cycles plus later stops | PASS | |
| 4 | Restarted | `restart` (new pid differs) | 3 restarts, 5 checks each | PASS | |
| 5 | Reset | `reset` needs a verified, current backup | stage B reset x2: original files gone (8 entries to 1) | PASS | ran before the acknowledgment gate existed (L9) |
| 6 | State transitions verified, not exit codes only | recorded checks in `operation.json` | 0 failed checks across all ok runs | PASS | |
| 7 | Reproducible / repeated runs | repeated sequences | launch/stop/restart x3, reset+restore x2 | PASS | |
| 8 | Exact package and operation authorization; protected packages refused | token `<command>:<package>`, protected prefixes and SYSTEM flag | offline P1-P3; live refusals (wrong token, other package, protected package, not installed) | PASS | token guards mistakes, it is not authentication |
| 9 | Acknowledgment gates refuse before mutation | `--acknowledge-recovery-limits <operation>:<package>` for reset and clean reinstall; CLI check plus library guard | real CLI with an unresolvable host: 6 missing/mismatched cases exit 64, 0 run directories; protected-package and authorization refusals come first; dry run needs none; a correct acknowledgment reaches the host layer (`02-gates/`); offline P18/P19; mutants caught | PASS | not exercised in a live destructive run (L9) |
| 10 | Backup verified, inventory and checksum recorded; covers and exclusions stated | `backup`, `backup.json`, `inventory.json`, re-verification | dev-VM copies equal their manifests (3/3); three inventory digests equal; host copies present (3 backups + 4 pre-restore snapshots) | PASS | a checksum proves the archive, not a restore |
| 11 | Old backup preserved | never touched | sha256 `741f33f5…` / 86528 bytes before, after Phase 2, after the follow-up and now | PASS | |
| 12 | File restoration verified | `restore` with inventory comparison | restore x3 with 0 differences; independent re-backup digests equal the original | PASS | the live file now differs by one file because the diagnostic probe made the app rewrite it (L2) |
| 13 | Restore results distinguish file restoration from application-state restoration | `file_restoration`, `application_state_restoration`, `known_exclusions`, `irreversible_losses`, `guarantee` | offline `restore` output sample (file_restoration verified, application_state_restoration unverified, loss observed:true); live `status --backup` output shows the same fields; no "state restored" claim anywhere | PASS | the `restore` command's new fields were not run live; in `status --backup` the label `file_restoration: failed` means "current files differ from the backup" (L8) |
| 14 | Application-state restoration | not performed by `restore` by design | the key was deleted by `pm clear` (1 to 0 entries, observed); decryption failure directly observed on 2026-10-21 | **FAIL for the encrypted preferences (observed, disclosed); other aspects UNVERIFIED** | with the available backups (L1) |
| 15 | Busy-device refusal; wrong package; command failures | session lock; package checks; recorded failures | busy device exit 75 with holder untouched; wrong-package APK and corrupt APK refused; real command failures: link drops at `force_stop`, `state`, lock acquisition (recorded, retried only when safe) | PASS | an installer error code was exercised only offline |
| 16 | Cleanup and protected resources | runner cleanup | locks 0, forwards 0, owned 0, 184 packages, emulator pid unchanged, engines, `~/.maestro/`, old backup, Phase 0 (474 files) | PASS | |
| 17 | Phase 1 regressions | unchanged runtime files | Phase 1 offline 30/30 (final); Phase 1 online 10/10 after the lifecycle sequence; scoped live `explore` on the final `me.py` | PASS | the full online suite was not rerun after the follow-up |
| 18 | Lifecycle separate from exploration; default uncapped DFS preserved | separate module, lazy import | AST test P14; `DEFAULT_BUDGET` all `None` | PASS | |
| 19 | CommunityTools format | frontmatter, 86-line navigator, routing table, references, Anti-Patterns | CommunityTools' own linter on a copy: 0 violations (baseline 4); independent audit 35/35; docs vs CLI 27/27 flags, 11/11 examples | PASS | differences kept on purpose (no blanket authorization, no output trees, minimal directory) |
| 20 | Reference links | Markdown links, INDEX.md | 6 link targets resolve, none leave the skill, no orphans, CommunityTools untouched (git status identical) | PASS | |
| 21 | Probe effects recorded | OBS-035 | the diagnostic probe made the app rewrite `encrypted.xml` (hash `5de5b011…` to `87661ed3…`, same size) and create `10155_USRPKEY__androidx_security_master_key_`; before 0 differences, after 1 | PASS (recorded) | |
| 22 | Original contents and flag progress | never read | the original encrypted contents and the original flag progress are **unknown**; no flag was submitted in any recorded run, which makes empty progress likely but unverified | UNVERIFIED | |
| 23 | Evidence and backups preserved | nothing moved or deleted | file counts and hashes unchanged; 3 dev-VM and 7 host backup directories present | PASS | |

## 3. The two missing live checks
Neither is a Phase 2 acceptance criterion (criteria: installed, launched, stopped, restarted, reset, verified, reproducible).
- Stand-alone `install --mode fresh`: **not a blocker.** The same command builder ran live after a real uninstall, with 11 passing checks; the wrapper's pre-checks are covered offline. A live run would need another uninstall.
- Lifecycle interruption with a real signal: **not a blocker.** Not a criterion; the shared runner cleanup is live-validated (Phase 0/1: T4, O8); the lifecycle recording is verified offline (P17). Read-only commands have no signal handler (they change nothing).

## 4. Limitations requiring the owner's acceptance (each separate)
- **L1 Keystore loss and application state.** `pm clear` and uninstall deleted the app's keystore key (observed 1 to 0). With the available backups (they hold the encrypted bytes, not the key) the original encrypted content cannot be read. ME has no method to recover the key; other recovery methods were not evaluated and no claim is made about them. Decryption failure was inferred first and is now observed.
- **L2 The diagnostic probe changed app state.** The app rewrote `encrypted.xml` and created a new keystore key. The old bytes remain in backups 1-3.
- **L3 Original encrypted contents and original flag progress are unknown.**
- **L4 Wi-Fi reliability.** The host link drops for tens of seconds (up to 100% loss). Handled by read-only retries, link-health gating in the test driver and a never-retry rule for mutating steps; six stage-A attempts were needed; one drop left a stale lock released by proven run id.
- **L5 Off-screen exploration.** ME cannot scroll: flags 11-18 and the Flags Overview button (and the code that reads the encrypted preferences) are never reached. A Phase 3/4 matter, not a Phase 2 defect.
- **L6 Stand-alone `install --mode fresh`** not run live (see above).
- **L7 Lifecycle interruption** not run live with a real signal (see above).
- **L8 Wording in `status --backup`:** the reused label `file_restoration: failed` means "current files differ from the backup".
- **L9 Live destructive path vs final code:** the acknowledgment gate and restore reporting were verified with the real CLI refusals, offline tests and the live `status --backup`, not in a live destructive run.
- **L10 Scope:** one app, one emulator, user 0, `/data/data` only, root-capable emulator; uid (10150 to 10155) and install timestamps differ from as-found; the token is a guard, not authentication.

## 5. Recommendation
All Phase 2 acceptance criteria are demonstrated with raw evidence, the current code is the tested code, the gates refuse before mutation, restore reporting separates file and application state, and the format checks pass. **No acceptance blocker was found.** Recommend closure, conditional on the owner accepting L1-L10. Phase 2 remains `IN_PROGRESS` until then.
