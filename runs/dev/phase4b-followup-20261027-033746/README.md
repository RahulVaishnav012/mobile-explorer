# Phase 4 follow-up of 2026-10-27 (development evidence)

Start with `RESULTS_SUMMARY.md`. Development and test evidence only (ADR-ME-018).

- `00-readiness/`: device readiness (read-only), baseline comparison, installed packages, code hashes (before the live steps, before and after C, final).
- `00-design/`: code hashes of the offline part.
- `01-maestro-diagnosis/`: the read-only diagnostic script and its outputs, the livelock events, logcat extracts (root cause).
- `02-maestro-rerun/`: attempt 1 (failed at 11 min with the root cause visible, in `attempt1-failed`), attempt 2 with the session recycle (`recovery_failed` in the drawer), the family-stability experiment.
- `02-offline/`: regression results and linter output.
- `03-maestro-idle-experiment/`: the idle Maestro session polled for zombies; experiment 2 (reaping on close).
- `03-live-confirmation/`: final-code confirmation: fixture (including the preflight that exposed the `end` defect), the 60 s idle-timeout session, wdiodemoapp.
- `04-fixture-completion/`: the source-derived expectation and the agent-led completion run (memory before the stop, stop result).
- `05-wdiodemoapp-completion/`: the agent-led wdiodemoapp run (memory before the stop, stop result, status before).
- `06-protocol/`: copies of the protocol drafts (maintained copy: `runs/dev/phase4b-agent-led-20261023-063900/04-analysis/comparison-protocol.md`).
- `runs/`: every run directory of today, including the failed Maestro attempts and sessions that ended on purpose.
- `env.sh`, `show.py`, `step.sh`: test-only helpers; every action in the agent-led runs was chosen and requested one call at a time.
