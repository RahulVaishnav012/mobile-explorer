# Phases 5 and 6: implementation and validation summary (2026-10-28). Status: IMPLEMENTED, validated as listed; NOT accepted, NOT closed (owner review pending). Phase 7 not started.

Traceability to the original roadmap: `setup/PHASE5_6_SCOPE.md`.

## Implemented
- Phase 5: `me_report.py` (report, integrity, log filter); `report.md`, `reports/report.json` and `integrity.json` written automatically when an `explore` or `agent` run ends (completed, partial, interrupted, failed); `report --run RUN --out NEWDIR [--platform P]` rebuilds a report from the evidence alone; `verify-run`; bounded read-only logcat capture (`logs/device-logcat.txt`, `logs/device-crash.txt`); references `reports.md`; layout guide inside the report; ADR-ME-018 test that an ordinary run creates only `runs/<run-id>/`.
- Phase 6: `me_platform.py` (manifest, dumpsys, runtime-context parsers, inventory, correlation); read-only `platform --package` (writes `device/platform.json`, sealed with `integrity.json`); `correlate --platform --run --out`; reference `platform-intelligence.md`; host helper `manifest` in `me_lifecycle.py`.
- Skill files: SKILL.md (two routing rows, description 1018 characters), `reference/INDEX.md`, `interfaces.md`, `evidence-and-recovery.md`. No testing or workflow instruction was written into the skill.

## Validation
- Offline: `run_offline.py --all` 172 tests in 12 suites pass (new: report 9, platform 8; Phase 1 skill suite updated for the two new scripts and two references); linter 0 violations; format audit 47/47 (`01-offline/format_audit.py` is a copy of the earlier audit whose command list was extended for the four new commands); no `__pycache__`; `engine_appium.py` unchanged. Parsers run on real captured output (`tests/phase6/fixtures/`).
- Live, `com.wdiodemoapp`, Appium (one combined validation):
  - `platform`: `me-20261028T081139-e0524d4c` (before integrity sealing was added to it) and `me-20261028T081835-7fde71ee` (sealed, `verify-run` ok): 14 components (3 activities, 4 providers, 5 services, 2 receivers), version 2.2.0 (21), min 24, target 36, Android 10 API 29 emulator with the deciding properties, resumed activity and process id, no limitations (device resolver, manifest and version code agree).
  - exploration `me-20261028T081210-a65e57ab`: FAILED at action 2 (the SSH tunnel to the host closed with return code 255, then Appium refused connections; host link 0% loss before and after, host logged correctable PCIe errors; no causation claimed). Kept. It showed that a failed run still gets its report, device logs and integrity record (`verify-run` ok).
  - exploration `me-20261028T081844-230fd9ec` (retry, once, after three clean link checks): capped on purpose (`--max-actions 14`, a validation of reporting, not a coverage run): 5 states, 14 actions, `budget_actions`; report, `report.json`, logs (380 matching lines) and integrity produced, `verify-run` ok.
  - `correlate` on that run: 1 of 3 declared activities observed (MainActivity in S0001-S0005), 2 declared and not observed (GoogleApiActivity, GmsBarcodeScanningDelegateActivity), no limitations; `report --platform` attached the version. Outputs in `02-live/`.
- Reused historical evidence: the report was also rebuilt, read-only, from `runs/dev/phase4b-continuation-20261027-084147/runs/me-20261028T073624-82206c28` into a temporary directory (not kept).

## Not validated / limits (stated, not accepted)
- The agent-led path (sealing and device logs at `agent end`) is covered offline (P5-6) but was not exercised live after the feature; the shared log function ran live in `explore`.
- Report quality was checked on a failed run, a capped run and a historical full run, not on a full run made with the new code.
- One live attempt failed for the environment reason above; no reproducibility is claimed from single runs.
- Device logs are filtered text for evidence, not an analysis; they may contain app data (test app on an emulator).
- `installer` is `null` for the test app (sideloaded); components are reported as declared, with no claim about reachability or vulnerability.

## Boundaries observed
No install, uninstall, restart, clear, permission change, emulator change or external destination. Two read-only host operations to identify separately: the manifest of a historical InjuredAndroid APK copy already on the host (`~/.me-runs/me-20261021T034650-b2671a39/lifecycle/apk/base.apk`) and of the fixture's APK copy were read with `aapt2` only to build parser fixtures (static files, no interaction with either app on the device); `platform` copies the installed wdiodemoapp APK into a run-owned host directory (`~/.me-runs/<run-id>/lifecycle/apk`), as `apk-info --from-installed` does.
