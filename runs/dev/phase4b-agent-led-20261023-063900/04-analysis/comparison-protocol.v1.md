# Proposed protocol: agent-led versus runtime-led comparison (not run; waits for the owner's review of the pilot)

The pilots in this directory are small and are NOT a comparison. This protocol is what the full repeated campaign would follow once the owner approves it.

## Comparable starting state
`restart` alone does not guarantee an equal starting state. For every run of either mode, record before it starts:
1. the app was stopped and started with the authorized `restart` command, and the first capture's screen family (`S0001` family key) equals the reference family;
2. app data inventory difference against the verified baseline backup (`status --backup`): only the known runtime-written file(s) may differ (`files/profileInstalled`); anything else voids the run for comparison;
3. persisted in-app values that the app keeps across restarts (for wdiodemoapp: the Forms input field must be empty; for the fixture: the tick counter) read from the first digest;
4. the same engine (Appium first), the same policy files, `--settle-seconds 1`, the same device and no other tool on it (preflight with no lock and no owned processes).

## What is compared (reported side by side, never merged into one score)
States and transitions found (`compare-graphs`; label-signature matching as in `compare-engines`, no equivalence claim); actions attempted and refused; frontier left open and why; unresolved scroll coverage; blocked and unsupported frontiers; recovery counts; result class and stop reason; wall-clock time; number of decisions; image views; model usage only where it is observable (it is not observable from the traces, so it stays an estimate).

## Runs
At least three runs per mode on `com.wdiodemoapp` and one to three on the fixture (known ground truth: 3 states). Agent-led runs are not deterministic: report the spread, not a single run. Agent-led runs have no depth, action or time cap (the idle timeout is session cleanup, not a cap); the same holds for runtime-led runs.

## Reading the result
The union of both modes is a reference set, not ground truth. A branch that the agent skipped on purpose is listed as a decision, not as a miss; a branch the runtime explored that the policy denies in both modes is not a difference. Neither mode is claimed to give full coverage.
