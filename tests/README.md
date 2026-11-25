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
- prints one line per suite and exits 0 only when every selected suite ran and passed. A suite whose reference code is missing is reported as `NOT RUN` (non-zero exit), never as a failure of the code and never as a pass.

Expected result on the current code: see `python3 -B tests/run_offline.py --list` and the latest results file; at the time of writing the Phase 4 suites are dfs 15, requirements 12, followup 5, engines 8, recovery 5 and agent 29, `--all` adds skill 30, lifecycle 23, state 15, state-followup 11, report 8 (Phase 5) and platform 8 (Phase 6). The Phase 6 parsers run on real captured output in `tests/phase6/fixtures/`.

Running a suite directly (what the runner does): `ME_TEST_OUT=/fresh/absolute/dir python3 -B tests/phase4/test_agent_offline.py`; the follow-up suites also need their reference variable, which is why the runner is the documented way.

Not covered here: the live suites (`tests/phase1/test_skill_online.py`, `tests/phase2/live_*.py`, `tests/phase1/live_safety.py`) need the execution host, the emulator and explicit authorization; they are never started by the runner. Other tools used for format checks (CommunityTools linter, the format audit) are described in the Phase 4 evidence directories.
