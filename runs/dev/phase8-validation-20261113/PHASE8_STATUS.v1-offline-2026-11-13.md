# Phase 8 validation status (2026-11-13)
Phase 8 stays IN_PROGRESS. **No live validation was possible: the execution host was unreachable at the single readiness check (2026-11-13 01:04 EST: 100% ping loss, SSH "No route to host"; last confirmed reachable 2026-11-06).** Nothing was installed, launched or changed on any device. Everything below marked "offline" ran on the development workstation.

## Original Phase 8 requirements
| Requirement (original roadmap) | Implementation | Offline evidence | Live evidence | Status |
|---|---|---|---|---|
| Explore login and logout | scoped account policy (`auth_flow`), fixture AuthLab (login, logout, loss of access) | model test 32 checks (fixture logic); suite `workflow` W2-W5 (simulated login, failure, logout, refusals) | none | implemented and offline-checked; **live validation pending** (blocker: host unreachable) |
| Registration and password reset (where relevant) | same mechanism; fixture registration and documented test reset | model test; W6, W10; policies for register and reset | none | implemented and offline-checked; **live pending** |
| Session expiration and authentication failures | fixture configurable timeout (30/120/600 s); failure and expiry signals; per-step elapsed seconds | model test (expiry with a fake clock); W5, W6 | none | implemented and offline-checked; **live pending** |
| Representative business workflows | fixture bookings workflow with a named action control; `business_flow` records; Now in Android follow-and-save plan | model test; W5, W11 (real run format), W15 (named action) | none | implemented; **live pending** for the fixture and for Now in Android |
| Preconditions, actions, transitions, postconditions | `me.workflow/1`, checked against the final screen; expected states defined from the fixture source | W5, W11; `expected-states.json` | none | implemented; **live pending** |
| Authentication gates | `workflow gates`, wording extendable from a file | W6, W13 (real recorded login form), W14 | none | implemented; the fixture's gate is **live pending** |
| Approved test accounts and controlled data | synthetic account generated locally, env references only | `gen-secrets.py` (mode 600, names only), policies hold references only (W16) | none | implemented; **live pending** |
| Redact credentials and sensitive tokens | `me_redact.py`, `workflow export` | W1, W8; stand-in validation `stand-in-run/` (below) | none on real fixture screenshots | implemented; **real-screenshot validation pending** |
| Acceptance: reproducible, evidence-backed sequences; validation: replay | `workflow plan`, `compare` | W7 (simulated replay: reproduced, wrong password, other order, fewer steps) | none | **replay on the fixture pending** |

## Redaction validation, offline stand-in
Run `redaction-offline.py`: a simulated login run (made-up constants), screenshots rendered in a copy so typed values are visible, exported through the real `workflow export`. Findings: no known value in any exported text file; every exported JSON, JSONL and XML file parses; the workflow record validates; the e-mail and password rectangles are black in the exported images (inspected: `S0002`), other text intact (`export-report.json`, `redaction-check.json`). This is not a fixture screenshot and does not replace the live check.
Limits: string search proves only the known values are absent from text files; it does not prove every image, every unknown secret, or secrets rendered outside a hierarchy rectangle (for example text drawn on a canvas, or a reset code shown in a message line that matches no pattern) are redacted. Pattern-based redaction misses secrets whose shape it does not know; hierarchy-based image redaction hides only rectangles that the hierarchy reports. The raw run copy is labelled RAW-SENSITIVE and is not to be shared.

## What the live run will do
`runs/dev/phase8-fixture-20261113/LIVE_RUNBOOK.md`: one readiness check, identity and absence checks, adoption and install of the fixture APK (checksum `6f354650...fc996`), seven agent-led sessions, workflow records and one replay each, the Now in Android follow-one-topic and save-one-item workflow with baseline and undo, and the redaction validation on real exports.
