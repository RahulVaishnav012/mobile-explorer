# Validation Checklist

Run after initial install, after a migration, and after any major dependency change. Retain the evidence under `runs/<run-id>/` and register it in the tracker.

**Rules:** mark `PASS` only if the command was run in *this* environment and the expected result was observed. Otherwise leave `NOT RUN` / `FAIL`. The "Original env" column records what happened on the 2026-10-13 original environment only — it does **not** transfer to a new environment.
Need: **M0** mandatory now (Phase 0) · **LATER** deferred. `<alias>`, `<sdk>`, `<adb>` per your config. Where: D = dev machine, H = host.

| # | Check | Procedure | Expected | Evidence to keep | Need | Original env (2026-10-13) | This env |
|---|---|---|---|---|---|---|---|
| 1 | Project structure | `ls setup runs; test -f MOBILE_EXPLORER_PROGRESS.md` (D) | files/dirs exist | listing | M0 | PASS (inspection) | NOT RUN |
| 2 | Config parses | `python3 -c "import yaml,sys;yaml.safe_load(open(sys.argv[1]))" setup/ENVIRONMENT_CONFIG.yaml` (D) | no error | command output | M0 | PASS | NOT RUN |
| 3 | Required tools/versions | dev: `python3 --version; ssh -V`; host: `<adb> version; <sdk>/emulator/emulator -version` | versions print | tool output file | M0 | PASS (EV-008) | NOT RUN |
| 4 | SSH auth | `ssh -o BatchMode=yes <alias> 'echo ok'` | `ok`, no prompt | output | M0 | PASS (EV-007) | NOT RUN |
| 5 | stdout/stderr/exit separation | `ssh <alias> 'echo OUT_$$; echo ERR_$$ >&2; exit 7'` with separate redirects | markers in correct stream, exit 7 | both files | M0 | PASS (EV-012) | NOT RUN |
| 6 | Timeout behavior (runner) | run `phase0-tools/test_runner_ac01.py` T2, or `me_runner.py run --timeout 4 -- 'sleep 600.1'` | status `timeout`, returns ≈T+1 s, `exit_code` None, partial stdout once | result JSON | M0 | PASS 13/13 (EV-037); plain `timeout ssh` alone is NOT sufficient (EV-036) | NOT RUN |
| 7 | Remote-process termination/cleanup | independent probe: no process with the run's `ME_RUN_ID` and no test `sleep` markers; decoy (non-owned) survives | zero owned processes, incl. `setsid` escapee | probe output | M0 | PASS (EV-037); runner SIGKILL case is bounded by dead-man T+5 s, not instant | NOT RUN |
| 8 | SDK and ADB | `<adb> version; ls <sdk>` (H) | adb version, SDK dirs | output | M0 | PASS (EV-006/008) | NOT RUN |
| 9 | Hardware acceleration | `ls -l /dev/kvm; id; <emulator> -accel-check` (H) | KVM usable | output | M0 (emulator) | PASS (EV-006) | NOT RUN |
| 10 | Device discovery | `<adb> devices -l` | ≥1 device in `device` state | output | M0 | PASS (`emulator-5554`) | NOT RUN |
| 11 | Device selection | explicit serial and single-device auto-select; multiple devices must stop and ask | correct device chosen / refusal | log | LATER (needs runner) | NOT RUN | NOT RUN |
| 12 | Emulator readiness | `<adb> -s <serial> shell getprop sys.boot_completed` | `1` | output | M0 (emulator) | PASS (EV-009) | NOT RUN |
| 13 | Physical device readiness | `<adb> devices -l`; same props | `device`, boot ok | output | LATER/OPT | NOT RUN (unverified platform) | NOT RUN |
| 14 | Screenshot + integrity | `ssh <alias> '<adb> -s <serial> exec-out screencap -p' > <timestamped>.png`; verify PNG signature, IEND, decode, view | valid image of device screen | PNG + hash | M0 | PASS (EV-011) | NOT RUN |
| 15 | APK metadata inspection | `<sdk>/build-tools/<v>/aapt dump badging <apk>` | package/launchable activity | output | M0 (task 0.8, needs authorized APK) | PASS (EV-015, EV-019) | NOT RUN |
| 16 | APK install / launch / force-stop / relaunch | `adb install`, `am start`/`monkey`, `am force-stop`, relaunch | each step succeeds and is verified | logs, screenshots | M0 (tasks 0.8–0.10) **only with explicit authorization of the APK and actions** | PASS for one APK (EV-019–EV-021) | NOT RUN |
| 17 | App-data reset | `pm clear <test pkg>` (test app only) | data cleared, app relaunches | logs | M0 (task 0.11) **needs authorization; never on non-test apps** | PASS for `b3nac.injuredandroid`: 22 files → 0 (EV-030) | NOT RUN |
| 18 | UI engine smoke test | per selected engine (scenario matrix S1–S8 in `runs/…/engines/harness/scenarios.md`) | engine launches/finds/taps/types/scrolls/back/terminate on the target | logs, screenshots | M0 for the comparison; per-engine smoke LATER after selection | PASS 24/24 for each of 3 engines (EV-026–EV-028) on one app/device; selection unconfirmed | NOT RUN |
| 19 | Evidence recording | evidence in `runs/<run-id>/`, registered in tracker with unique ID | files + register rows match | tracker | M0 | PASS (EV-006…013) | NOT RUN |
| 20 | Artifact separation | no runtime output under `mobile-explorer/` or `setup/` | none found | `find` output | M0 | PASS (skill dir not yet created) | NOT RUN |
| 21 | Error handling/recovery | induce a safe failure (e.g., wrong alias) and check clear error | non-zero exit, clear message | output | LATER (runner, Phase 1/16) | NOT RUN | NOT RUN |
| 22 | Configuration portability | change SSH alias/SDK root/serial only in config/env and re-run #4, #8, #10 | works with no source edits | before/after config | LATER (needs code) | NOT RUN | NOT RUN |
| 23 | Shared-emulator safety | confirm the protected emulator is still up and unchanged after tests: `<adb> devices -l`, process still running | unchanged | output | M0 | PASS at inspection time | NOT RUN |
| 24 | No secrets in docs | `grep -rIl -E 'BEGIN .*PRIVATE KEY' setup ../MOBILE_EXPLORER_PROGRESS.md` | no matches | output | M0 | NOT RUN as a formal check | NOT RUN |
| 25 | Cancellation and SSH disconnect | SIGTERM/SIGINT the runner; kill -9 its ssh client | status cancelled / ssh_disconnect; remote tree gone; lock free | result JSON + probes | M0 | PASS (EV-037) | NOT RUN |
| 26 | Exclusive device lock | hold a run with engine A; start engines B, C on the same serial | B, C refused (`device_busy`, exit 75) without running their command; acquire after release; stale lease taken over | result JSON | M0 | PASS (EV-037) | NOT RUN |
| 27 | Run-owned forward/daemon/tunnel cleanup | session creates all three plus a foreign forward | only run-owned removed; foreign survives; no UiAutomator2 server left on device | forward list, process probes | M0 | PASS (EV-037) | NOT RUN |
| 28 | Engine failure and reconnect | Appium: bad device; server killed mid-session; then a fresh session | cleanup after each; new session returns source + valid PNG | results + PNG | M0 | PASS (EV-037) | NOT RUN |
| 29 | Exit-code classification | `me_runner` T12 or run `exit 124` / `exit 137` through the runner | `nonzero_exit` with the command's own code; `remote_timeout_ambiguous` only at/after the remote limit | result JSON | M0 | PASS (EV-042) | NOT RUN |
| 30 | Daemons after runner SIGKILL | `test_runner_ac01.py` T14 (lease-bound daemon) and T15 (successor reaps before takeover) | daemon ends itself ≤ lease+2+3+slack s after the kill; successor reaps only the stale run | result JSON, probes | M0 | PASS (EV-046); residuals OBS-020 | NOT RUN |
| 31 | Device identity binding | T13: mismatching serials for adapter/forward/shell/cleanup descriptor; adapter without lock | rejected with 0 remote commands; matching accepted; identity + Android/ABI metadata in logs/result | result JSON | M0 | PASS (EV-046) | NOT RUN |
| 32 | Stale takeover fails closed | T16: garbage metadata, other-device descriptor, non-allow-listed descriptor, failed reap | no takeover, nothing killed, canary intact | result JSON | M0 | PASS (EV-046) | NOT RUN |
| 33 | Live run not mistaken for stale | T18: holder alive longer than the lease | competing run stays `busy` | result JSON | M0 | PASS (EV-046) | NOT RUN |

Everything else in the checklist beyond rows marked PASS is **not yet validated** in any environment.
