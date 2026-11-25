# Troubleshooting

Add an entry whenever a setup issue is diagnosed or resolved. Fields: ID, date, symptoms, messages/logs, root cause (only if confirmed), diagnosis, resolution, validation, permanence, affected env, related items. Do not invent causes.

---

## TS-001 — SSH key authentication fails from the agent session, works from the user's terminal
- **Date:** 2026-10-13
- **Symptoms:** From the Claude Code session, `ssh -o BatchMode=yes mobile-explorer-host ...` failed immediately. The user's own terminal worked.
- **Message:** `kali@<host>: Permission denied (publickey,password).` exit 255 (EV-001).
- **Root cause (confirmed):** The private key is passphrase-protected. The user's terminal had it loaded in ssh-agent; the agent session's agent held no identities (`ssh-add -l` → "The agent has no identities"; `ssh-keygen -y -P ""` failed) (EV-005). `BatchMode=yes` cannot prompt.
- **Wrong initial hypotheses (ruled out):** key missing from host `authorized_keys`, host/IP change, SSH config fault — the user's `ssh -v` showed the server accepted the key (EV-003).
- **Diagnosis:** `ssh -v <alias> true` on the user's terminal; `echo $SSH_AUTH_SOCK; ssh-add -l` and passphrase check in the agent session.
- **Resolution:** User ran `ssh-add ~/.ssh/<key>` in the shell that launches Claude Code, then the session was started from it. Passphrase was **not** stored anywhere.
- **Validation:** `ssh-add -l` listed the key; `ssh -o BatchMode=yes <alias> 'echo ok; exit 3'` → `ok`, exit 3 (EV-007).
- **Permanence:** Temporary per login — repeat after reboot/logout or if the agent restarts. Optional `AddKeysToAgent yes` in `~/.ssh/config` (suggested, **not confirmed applied**). Alternative (restricted passphrase-less key) not adopted.
- **Affected:** Any process that does not inherit the user's `SSH_AUTH_SOCK` with the key loaded.
- **Recurrence (2026-10-14):** after the host/VM was shut down and restarted the same error returned (agent socket changed, no identities). Same fix worked (verified: `ssh-add -l` lists the key; `ssh -o BatchMode=yes <alias> 'echo ok; exit 3'` → `ok`, exit 3). The host came back with the emulator running (new qemu pid, `sys.boot_completed=1`, 184 packages), emulator boot script's process up, 3 engines/backup/`~/.maestro` intact, no stale locks or forwards.
- **After-restart checklist:** (1) in the terminal that launches Claude Code run `ssh-add ~/.ssh/<key>` and enter the passphrase; (2) `ssh-add -l` must list the key; (3) `ssh -o BatchMode=yes <alias> 'echo ok; exit 3'` → `ok`, exit 3; (4) start Claude Code from that same terminal; (5) read-only host check: `adb devices -l`, `sys.boot_completed`, qemu process, `ls ~/.me-locks` (stale locks), `adb forward --list`. Never start/restart the emulator without approval. If the host is unreachable: `ping`, then `bash -c '</dev/tcp/<host>/22'`.
- **Related:** BLK-001 (resolved), ADR-ME-012, CHANGELOG 2026-10-13.

## TS-002 — Local SSH client timeout does not terminate the remote process
- **Date:** 2026-10-13
- **Symptoms:** `timeout 5 ssh <alias> 'echo START; sleep 30; echo END'` returned in ~5 s with exit 124 and stdout `START`; but `pgrep` on the host immediately afterwards still showed the remote `sleep 30`.
- **Evidence:** EV-013 (`logs/06-timeout-test.txt`): local exit 124 at 5006 ms; remote `sleep` present right after; gone 35 s later; emulator and adb device unaffected.
- **Root cause:** **Not confirmed.** Hypothesis (untested): without a pseudo-terminal, closing the client connection does not send a hangup to the remote command, so it runs to completion.
- **What it proves:** A local `timeout` bounds the *client*, and exit 124 is distinguishable from a remote exit status. It does **not** prove the remote work is cancelled.
- **Resolution (2026-10-13, ADR-ME-016):** implemented in the Phase 0 runner prototype: remote `timeout` dead-man limit, env-marker ownership, reap-before-kill. The underlying behavior (survival after client death) was **reproduced again** by the negative control and by the SIGKILLed-runner test (EV-036, EV-037); the exact mechanism (no hangup without a pty) is still a hypothesis.
- **Validation:** runner-level timeout and remote termination validated, EV-037 (13/13, 5× repeat).
- **Permanence:** Mitigated by the runner; any plain `ssh` use outside the runner still leaks. **Related:** ARCHITECTURE §7, VALIDATION_CHECKLIST (remote cleanup).

## TS-003 — A running emulator's AVD is missing from `emulator -list-avds`
- **Date:** 2026-10-13
- **Symptoms:** Process args showed `-avd <name>`, but `-list-avds` and `avdmanager list avd` did not list that name (they listed three other AVDs).
- **Root cause (confirmed):** The emulator process runs with `ANDROID_AVD_HOME=/home/kali/.config/.android/avd`; the listing commands read the default `~/.android/avd`. The AVD exists at the former location (EV-010).
- **Resolution:** Understanding only; no change made. To list those AVDs: run the listing with `ANDROID_AVD_HOME=<that dir>` (not executed).
- **Validation:** `adb -s <serial> emu avd name` → the running AVD's name; `ro.kernel.qemu.avd_name` matched (EV-009).
- **Permanence:** Permanent explanation. **Related:** OBS-001 (resolved), ADR-ME-010.

## TS-004 — `bc: command not found`
- **Date:** 2026-10-13. First timeout run lost its elapsed time. **Cause (confirmed):** `bc` not installed on dev VM. **Fix:** use bash arithmetic, e.g. `$(( (end-start)/1000000 ))` ms; second run recorded 5006 ms (EV-013). Permanent.

## TS-005 — `sdkmanager`: "SDK XML version 4 vs 3" warning
- **Date:** 2026-10-13. **Symptom:** warning printed by `sdkmanager --list_installed` while the package table still printed. **Root cause:** Not investigated (the message suggests a tools/Android Studio version mismatch — hypothesis only). **Impact:** none observed. **Status:** open/monitor.

## TS-006 — Android environment variables missing in non-interactive SSH
- **Date:** 2026-10-13. **Symptom:** `env | grep ANDROID` over `ssh <alias> '...'` printed nothing. **Cause:** not investigated; non-interactive shells do not necessarily read profile files (hypothesis). The running emulator process does have `ANDROID_*` set (EV-010). **Practice adopted:** use absolute SDK paths in every remote command. **Status:** workaround in place.

## TS-007 — `aapt --version` rejected
- **Date:** 2026-10-13. **Symptom:** `ERROR: Unknown command '--version'`. **Fix:** `aapt version` works (`v0.2-14042983`). Permanent.

## TS-008 — Remote script produced a false "no match" because an `adb` command string was not word-split
- **Date:** 2026-10-13. **Symptom:** `zsh: no such file or directory: .../adb -s emulator-5554`; the script still printed "NO match for noor". **Root cause (confirmed):** the remote login shell is zsh, which does not split an unquoted `$D="adb -s serial"` variable into words; every device command failed and `grep` on empty output looked like "no collision". **Fix:** use a function or write the full command (`$A -s $S ...`). **Validation:** re-run produced real data (EV-017); the failed run is kept as invalid evidence (EV-016). **Lesson:** never infer "absent" from empty output without checking that the command succeeded. Permanent.

## TS-009 — Lifecycle harness false alarms (unquoted path; `pgrep -f` self-match)
- **Date:** 2026-10-13. **Symptoms:** (a) `ambiguous redirect` and an empty package count; (b) a false "pids CHANGED" alarm. **Root causes (confirmed):** (a) the evidence path contains a space and was used unquoted in `wc -l < $R/...`; (b) `pgrep -f` matched the transient `zsh -c` wrapper of the SSH command, whose pid differs per run, while the real qemu pid (6328) was identical before and after. **Impact:** no effect on the device; the package diff and noor comparison were still valid. **Fix:** quote paths; compare specific known pids/`ps -p` instead of `pgrep -f` self-matches. Permanent (harness was temporary and is not part of the ME skill). Evidence: EV-020.

## TS-010 — `adb shell` inside `ssh ... bash -s <<EOF` swallows the rest of the script
- **Date:** 2026-10-13. **Symptom:** remote script output ended midway with no error. **Root cause (confirmed by the fix):** `adb shell` reads stdin, consuming the remaining heredoc lines. **Fix:** give every `adb shell` `</dev/null` (or use `adb shell -n`/`ssh -n`); re-run produced the full output (EV-022 part 2). Permanent.

## TS-011 — Appium session starts but the app is not in the foreground
- **Date:** 2026-10-13. **Symptom:** session created, screenshot showed the launcher. **Root cause (confirmed from server log):** the app process already existed and `noReset` was true; Appium logs "already running… Set forceAppLaunch to true". **Fix:** `mobile: activateApp` after session start (no restart), or `forceAppLaunch` when a restart is acceptable. Evidence: `engines/appium/14-first-session-log-excerpt.txt`. Permanent.

## TS-012 — Appium "UiAutomation not connected!" after a Mobile MCP run
- **Date:** 2026-10-13. **Symptom:** HTTP 500 `session not created … UiAutomation not connected!` (EV-031). **Diagnosis:** Mobile MCP's `mobilecli daemon` was still running on the host, with an adb forward to `localabstract:mobilecli-server`. **Resolution:** killed that daemon (my own process by PID) and the forward vanished; Appium then worked. **Cause status:** probable (consistent with Android allowing one UiAutomation client), not isolated by reintroducing it. **Prevention:** stop engine daemons/forwards after each engine; never run two engines at once. Related: OBS-004, ARCHITECTURE §6.

## TS-013 — Maestro flow S4 fails: soft keyboard swallows `back`
- **Date:** 2026-10-13. **Symptom:** S4 failed in all reps and S5–S7 failed in reps 2–3 (attempt 1: 15/24). **Root cause (confirmed from logs):** after `tapOn` the field the keyboard is open, so `back` closes it and leaves the screen; later flows started on the wrong screen (cascade). **Fix:** `hideKeyboard` before `back`, plus a neutral reset between flows; attempt 2 passed 24/24. Evidence preserved in `engines/maestro/attempt1-raw/`. Permanent (flow design).

## TS-014 — `pkill -f` killed my own shell; `pgrep -f` self-matches
- **Date:** 2026-10-13. **Symptom:** a cleanup command exited 144 before finishing; earlier "pids CHANGED" false alarm (TS-009). **Cause (confirmed):** the pattern text also appears in the command line of the shell running it. **Fix:** use a bracket trick (`pgrep -f '[-]L 14723…'`) or kill by recorded PID. Permanent.

## TS-015 — Engine-created port forward left behind after an Appium crash (`tcp:8200 → tcp:6790`)
- **Date:** 2026-10-13. **Symptom:** protected-resource snapshot differed (`forwards` 1→2) after test T9b (run1, EV-033). **Root cause (confirmed):** UiAutomator2's system-port forward is created by Appium; the server was SIGKILLed mid-session so it could not remove it, and the runner only tracked forwards it created itself. **Fix:** adapter sets an explicit `appium:systemPort` and declares the exact forward; cleanup removes it only if the exact `serial local remote` line is listed. **Validation:** T9b run3 asserts removal and survival of a foreign forward (EV-037). The leaked forward from run1 was removed manually (EV-034). Permanent.

## TS-016 — Device-side UiAutomator2 server stays running after an engine crash
- **Date:** 2026-10-13. **Symptom:** after killing Appium mid-session the process `io.appium.uiautomator2.server` remained (0 → 1 → 1 after 5 s, EV-036); this class of residue is what blocked Appium earlier (TS-012). **Root cause:** the instrumentation is owned by the device, not by the host process that died (confirmed by the probe). **Fix:** Appium adapter registers a cleanup hook `am force-stop io.appium.uiautomator2.server` run under the device lock; `io.appium.settings` and the app under test are not touched. **Validation:** T9b asserts 1 during / 0 after; T11 snapshot has 0 (EV-037). Permanent. **Lesson:** a device-side `grep` inside `adb shell '…'` can match itself — count on the host side.

## TS-017 — Runner result bugs found only by reading raw results: doubled stdout and misleading exit code on timeout
- **Date:** 2026-10-13. **Symptom:** run2 passed 13/13 but T2 partial stdout read `START SPAWNED START SPAWNED` and `exit_code` was 143. **Root cause (confirmed):** after a timeout the second `communicate()` already returns the earlier partial data and I concatenated both; 143 is the ssh client's status after its remote launcher was terminated, not a remote status. **Fix:** use the final read only; set `exit_code=None` for timeout/ssh_disconnect and keep `ssh_exit_code`; T2 now asserts exact stdout and `exit_code is None`. **Lesson:** a green run proves only what its assertions check.

## TS-018 — A command that exits 124 or 137 was reported as `remote_timeout`
- **Date:** 2026-10-14. **Symptom:** `exit 124`, `exit 137`, `echo hi; exit 124` returned status `remote_timeout` after ≈0.25 s (EV-042, before the fix). **Root cause (confirmed):** classification used the exit status alone; GNU `timeout` also exits 124 when the command itself does. **Fix:** `classify_exit(rc, elapsed, remote_limit)`: elapsed below the remote limit proves the status is the command's own (`nonzero_exit`); otherwise `remote_timeout_ambiguous` + `ambiguous: true`. **Validation:** 9-case unit table and the same live commands → `nonzero_exit`; run4 11/11. Permanent. If an unambiguous answer is needed, record a flag file when the launcher kills on timeout (not implemented).

## TS-019 — Run-owned daemons survive a SIGKILLed runner and a stale lock takeover (RESOLVED 2026-10-14)
- **Date:** 2026-10-14. **Symptom:** a harmless daemon started through the runner was still alive 15 s after the runner was SIGKILLed, past the 10 s lease; a new run then got `ACQUIRED_AFTER_STALE <old run id>` while the orphan ran (EV-041). **Root cause (confirmed by code and test):** daemons run under their own `setsid`, outside the remote `timeout`, and the takeover path does not reap the previous owner. **Impact:** an orphaned Appium server/forward/UiAutomator2 server could conflict with the next run. **Proposed fix (not implemented):** on `ACQUIRED_AFTER_STALE` reap the returned old run id; give daemons a remote limit; persist declared forwards remotely. **Workaround (before the fix):** reap that run id manually. **Resolution (2026-10-14):** lease-bound daemon watcher + max lifetime + reap-before-takeover with persisted descriptors, fail-closed rules (ADR-ME-016, EV-044–EV-046): daemon ended 33.0 s after the runner kill, successor reaped the rest, decoy/unrelated/live-run resources survived. Related: OBS-015, OBS-020 (residuals).

## TS-020 — Adapter not bound to the locked device (RESOLVED 2026-10-14)
- **Date:** 2026-10-14. **Symptom (code review, OBS-016):** the Appium adapter took its device from the first `create_session(udid=…)` and never compared it with the serial the lock protects; in T9a the cleanup hook/forward were registered for a fake serial. **Fix:** the adapter reads its serial from the held lock, refuses to exist without one, rejects any other target before a command is issued; scope-level device operations (`adb_forward`, `own_forward`, `device_shell`, `add_cleanup`) check the locked serial too. **Validation:** T13 — six mismatching targets rejected, 0 remote commands issued, matching targets accepted, device identity recorded. Permanent.

## TS-021 — Test failure that was a test-timing error: daemon watcher grace period (T14, run5)
- **Date:** 2026-10-14. **Symptom:** T14 failed with an empty assertion message while the daemon's `sleep` had already ended; two run-owned processes were still visible (EV-045). **Root cause (confirmed by two diagnostics):** they were the daemon watcher in its 3 s TERM→KILL grace; they exited by themselves and nothing remained after takeover. **Fix:** the test now waits for all run-owned processes to be gone and counts the grace period in the documented bound (lease + 2 s poll + 3 s grace + slack = 41 s). **Lesson:** give every assertion a message, and diagnose before concluding "leak" or "flaky".

---

### Template
```
## TS-022 — Run-owned process alive after the lock was released (T9a, RESOLVED 2026-10-19)
- **Date:** 2026-10-19. **Symptom:** regression T9a intermittently saw owned=1 right after session exit (about 1 in 4). **Root cause (confirmed, EV-057):** the daemon wrapper forks `sleep 2` repeatedly; REAP took one scan, so a `sleep` forked after the scan was orphaned (ppid 1, state S, 0 sockets) and outlived the lock release for up to 2 s; REAP still reported survivors=0. **Fix:** REAP rescans (up to 5 passes); T28 reproduces the old defect deterministically. **Check:** 20/20 clean diagnostic iterations and 19/19 regressions. Evidence `runs/phase1-2026-10-19/validation-064613-fe341e/t9a-diagnosis-1`, `t9a-diagnosis-2-after-fix`.

## TS-023 — Run failed with 'appium unreachable' while Appium was healthy (Wi-Fi drop, 2026-10-19)
- **Symptom:** online-3 O4 ended `engine_failure` (exit 70) after 3 taps. **Diagnosis:** SSH tunnel exit 255 and the reap command timed out on connect; the host log shows Appium answering HTTP 200 until the lease was lost, then `daemon watcher: lease_lost`. Link measured 1.7% to 25% packet loss, RTT up to 854 ms (host on Wi-Fi). **Outcome:** failed closed with partial evidence; cleanup completed via the lease-bound watcher. **Action:** re-run only after a stable link check; network-failure recovery is not a Phase 1 claim.

## TS-024 — Operator step did nothing: unquoted multi-word variable in the remote zsh (2026-10-19)
- **Symptom:** a BACK-press loop reported 0 presses and the next exploration started on a leftover FLAG sub-screen (1 state). **Cause:** `A="adb -s serial"; $A shell ...` is not word-split by zsh. **Fix:** run helper scripts with `bash -s`. The explorer always starts from the current screen (documented).

## TS-025 — Stale device lock after a dropped link during a lifecycle run (2026-10-21)
- **Symptom:** the next preflight refused: `device lock(s) present, ownership unproven`. **Cause:** a dry-run lifecycle session lost the SSH link; its cleanup could not reach the host, so the lock stayed (lease expired). **Proof of ownership before acting:** the lock's run id was in my own step record, engine `lifecycle`, lease expired, no process carried the id. **Fix:** released by exact run id (`live_safety.emergency_cleanup`: reap by id, then release by id). Never delete a lock whose owner is unproven.

## TS-026 — Offline test failed only in my shell: `ME_DEVICE_SERIAL` leaked into T22 (2026-10-21)
- **Symptom:** Phase 1 T22 returned `(69, {})` when `env.sh` had exported `ME_DEVICE_SERIAL`; passed in a clean shell. **Cause:** the test used the caller's environment. **Fix:** the test now removes every `ME_*` variable it did not set and restores them afterwards.

## TS-027 — adb argument splitting and `uiautomator dump /dev/stdout` (2026-10-21)
- **Symptoms:** `adb shell date '+%m-%d %H:%M:%S.000'` returned only `10-21` (adb joins the arguments and the inner quotes are lost); `uiautomator dump /dev/stdout` printed its status line but no XML. **Fixes:** pass the whole command as one quoted string (`adb shell "date '+%m-%d %H:%M:%S.000'"`); dump to one small file, `cat` it and remove exactly that file.

## TS-NNN — title
- Date / Symptoms / Messages (+ evidence refs) / Root cause (confirmed? or "not confirmed") /
  Diagnosis / Resolution / Validation after fix / Temporary or permanent / Affected env+versions / Related decision+changelog
```
