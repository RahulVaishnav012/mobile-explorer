# Tests

Offline suites need no device, no host and no network. Run them with one command from any directory:

```
python3 -B tests/run_offline.py              # the Phase 4 suites (default)
python3 -B tests/run_offline.py --all        # every offline suite, Phase 1 to Phase 6
python3 -B tests/run_offline.py --only agent # one suite by name
python3 -B tests/run_offline.py --list       # names and what each guards
python3 -B tests/run_offline.py --out DIR    # keep the evidence in DIR (must not exist)
```

What the runner does for you:
- sets `ME_TEST_OUT` to a fresh directory per suite (a suite refuses to reuse an existing evidence directory);
- sets `ME_BEFORE_SCRIPTS` (Phase 4 follow-up suite: the pre-correction scripts under `runs/dev/phase4-followup-20261023-022241/00-design/scripts-before-followup`) and `ME_BEFORE_CODE` (Phase 3 follow-up suite: `runs/dev/phase3-followup-20261021-084512/00-design/code-before`) and `ME_BEFORE_RECOVERY` (recovery suite: the pre-fix scripts under `runs/dev/phase4b-continuation-20261027-084147/02-recovery-fix/scripts-before/scripts`), which those suites need to reproduce the old defects;
- drops every other `ME_*` variable from the environment, so live-run settings in your shell cannot change the result;
- Historical-baseline prerequisite: the follow-up (`ME_BEFORE_SCRIPTS`), state-followup (`ME_BEFORE_CODE`) and recovery (`ME_BEFORE_RECOVERY`) suites reproduce old defects on saved pre-correction code, so they need the documented baseline directory. Run directly without the variable (for example `python3 -B tests/phase4/test_followup_offline.py`), they fail with an assertion such as "ME_BEFORE_SCRIPTS must hold the pre-follow-up me_dfs.py": that is a missing prerequisite, not a code defect, and the current scripts must never be substituted for the baseline. Use `tests/run_offline.py`, or set the variable to the directory named above. (2026-12-01: run directly without the variable F2 and F3 failed that way; with the documented variables followup 5/5, recovery 6/6 and state-followup 11/11 passed. Both outputs are kept.)
- prints one line per suite and exits 0 only when every selected suite ran and passed. A suite whose reference code is missing is reported as `NOT RUN` (non-zero exit), never as a failure of the code and never as a pass.

Expected result on the current code: see `python3 -B tests/run_offline.py --list` and the latest results file; at the time of writing the Phase 4 suites are dfs 15, requirements 12, followup 5, engines 8, recovery 5 and agent 29, `--all` adds skill 30, lifecycle 23, state 15, state-followup 11, report 8 (Phase 5) and platform 8 (Phase 6). The Phase 6 parsers run on real captured output in `tests/phase6/fixtures/`.

Running a suite directly (what the runner does): `ME_TEST_OUT=/fresh/absolute/dir python3 -B tests/phase4/test_agent_offline.py`; the follow-up suites also need their reference variable, which is why the runner is the documented way.

Not covered here: the live suites (`tests/phase1/test_skill_online.py`, `tests/phase2/live_*.py`, `tests/phase1/live_safety.py`) need the execution host, the emulator and explicit authorization; they are never started by the runner. Other tools used for format checks (CommunityTools linter, the format audit) are described in the Phase 4 evidence directories.

Phase 15 (offline): `tests/phase15/test_exec_offline.py` (suite `qa-exec`, 50 checks) compiles approved Phase 14 plan cases into declarative executable specifications and interprets them against the SIMULATED engine only (no device, no host); recorded evidence is used read-only and no approval is ever created for a real case.

Phase 16 (offline): `tests/phase16/test_recovery_offline.py` (suite `recovery16`, 37 checks; `_worker.py` holds the local worker processes) exercises the delivery ledger, hard termination of a local worker during simulated dispatch and the restart classification, replay refusal, persistent and concurrent budgets, incomplete records, late-effect observation, verified re-entry (unit and runner), both exploration paths (graph and v1), the agent-led engine wrapper, derived reliability reports, privacy canaries and mutants that prove the safeguards can fail. Simulated engine and local processes only; no device. Run: `python3 -B tests/run_offline.py --only recovery16`.

Phase 16 cleanup (offline): `tests/phase16/test_cleanup_offline.py` (suite `cleanup16`, 9 checks) verifies the process-identity rules of `me_cleanup.py` with real local child processes (pid reuse, other runs' markers, zombies, forged records, TERM then re-verified KILL, audited signals) and runs the REAL device-lock, marker-based reap and forward-removal scripts of `me_runner.py` locally under a temporary HOME with a fake adb. No device, host or network. Run: `python3 -B tests/run_offline.py --only cleanup16`.

Phase 16 lifecycle protection (offline): `tests/phase16/test_lifecycle_offline.py` (suite `lifecycle16`, 6 checks) drives the whole `stop` CLI on a scripted fake host: failure before dispatch, interruption and lost response during `force-stop`, restart of the process, single-use owner replay token, exhausted budget, and read-only verification of the desired state. Fake host only; no device. Run: `python3 -B tests/run_offline.py --only lifecycle16`.
