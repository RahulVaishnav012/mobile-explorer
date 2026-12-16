# Phase 16 evidence from EXISTING runs (retrospective), 2026-12-15

Written by the Phase 16 derived-report commands, read-only, over run directories that already existed. Per application, never pooled:
`authlab/` (me.fixture.authlab), `nia/` (Now in Android demo, debug) and `wdiodemoapp/`. Each holds `reliability/` (`qa reliability`) and `recovery-retrospective/` (`qa recovery-report --retrospective`).

What this is: a retrospective analysis. The runs were made before the Phase 16 recovery code existed; the delivery ledger, budgets, late-effect observation and re-entry did NOT execute in them (every source run is listed with `phase16_ledger_present: false` in the retrospective files). The reliability report is the new Phase 16 code run over old evidence; its counts are what those old runs recorded, not a test of the recovery behaviour.

Exclusions: WTCrew (not listed); the unauthorized NIA replacement run `nia-run1r` (excluded from the NIA list). Source list: `source-run-list.json`. Sources were only read. Labels are hashed in the reliability reports (they can be sensitive).
Claim limit: counts describe only the listed runs; they do not establish reliability of any app, build or device.
