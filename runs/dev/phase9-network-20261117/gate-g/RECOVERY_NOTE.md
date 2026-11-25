# Gate G: deleted failed-attempt run folder, disclosure and recovery (2026-11-23)

## What happened
On 2026-11-20, before starting the second Gate G session, I ran `rm -rf` on `gate-g/runs/` to clear the output folder. That removed the local run folder of the FIRST (failed, passive-only) attempt, `me-20261120T045134-d99c6af1`. I had not inspected it or listed it first, and the folder was cited as evidence in `GATE_G_RESULTS.md`. That was my mistake: development evidence is never to be deleted to make room. The results file was corrected on 2026-11-20 to say the folder no longer existed; this note records the full assessment.

## What the attempt was
`agent start` with `policy-nia-full-intercept.json` on 2026-11-20. Outcome: `active_mode: passive_only`, `https_mode: none`, 0 exchanges. Two reasons were recorded: the private mitmdump could not start (`No module named 'mitmproxy'`, after the system Python moved to 3.14) and no root shell was available for CA inspection. Both were later fixed and are described in `GATE_G_RESULTS.md`.

## What survives (recovered or kept)
| Item | Where | Status |
|---|---|---|
| `start.json`, `end.json` of the attempt (run id, service pid, termination `client_end`) | `gate-g/start.json`, `gate-g/end.json` | original, never deleted |
| Capture-side working directory on the execution host (mitmdump startup log, Appium log, lifecycle records, pid and rc files), 42 files, with sha256 list | `gate-g/recovered-failed-attempt/` (copied 2026-11-23 from `~/.me-runs/me-20261120T045134-d99c6af1` on the host; the 36 MB APK pulled by the lifecycle step was left out) | original files, byte copies |
| The mitmdump startup output | `recovered-failed-attempt/netcap-s5141eba703.log`: `ModuleNotFoundError: No module named 'mitmproxy'` | original: confirms the cause from primary evidence |
| The content of `network/capture-state.json` and `network/https-capability.json` as printed during the work on 2026-11-20 (`passive_only`, `setup_required` entries `https_inspection_unavailable` and `proxy_start_failed`, `device_ca` and `device_system_ca` `unknown` with basis `no root shell`, CA sha256 `6306a076…19665c`, route and proxy_apply null) | the session transcript (`~/.claude/projects/-home-kali-Desktop-Mobile-Exploration/1b65b1ba-156e-4c0c-8101-00f9bb500eba.jsonl`) | secondary: a record of what I read, not the files |

## What is not recoverable
The local run folder itself: its `manifest.json` and integrity seal, `network/*.json` records, captures (screenshots, hierarchy), logs and transitions. They cannot be regenerated and are not reconstructed here.

## Impact
- No traffic evidence was lost: the attempt had 0 exchanges, no protected store (none exists under `~/me-protected-evidence` for that run) and no redacted flows.
- The conclusions drawn from it (mitmdump failed to start; root inspection unavailable) rest on the recovered host log and the transcript. They were separately confirmed by the later repair (mitmdump version check, root state `ok` through `su -c id`).
- All other Gate G evidence is intact: run `me-20261120T053337-b478cdf0` verifies (`verify-run`: 51 files, 0 changed) and its protected store matches its manifest.

## Prevention
Evidence folders are not deleted or overwritten. New work goes into a new directory (this step used `gate-h/`). Recorded in the project memory.
