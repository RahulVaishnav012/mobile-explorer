# Phase 2 development evidence (2026-10-21) — NOT ordinary application results

Everything created while building and validating Phase 2 (device + APK lifecycle) lives in this one directory. Ordinary exploration results (`runs/<run-id>/` from `me.py explore`) are separate. Nothing earlier was moved, deleted or rewritten.

| Folder / file | What it holds |
|---|---|
| `RESULTS_SUMMARY.md` | concise results, exactly what happened to InjuredAndroid and its data, limitations |
| `00-readonly-inspection/` | read-only inspection of the installed app and device tools before any design decision (`inspection.txt`, `inspection2.txt`, preflight) |
| `01-offline/` | Phase 2 offline test runs (run1 14/15 and run2..run5; `mutation-check.txt` shows five deliberately broken safety properties were all caught) |
| `02-phase1-offline/`, `06-phase1-regression/`, `07-final/` | Phase 1 offline and online regression runs after the Phase 2 changes (including the T1/T22 findings) |
| `03-live-readonly/` | first live read-only `status` and `apk-info --from-installed` runs (APK set copy, signature, integrity) |
| `04-live/` | the live lifecycle sequence: stage A (non-destructive) and stage B (destructive): per-step `stdout.json`/`stderr.txt`, `steps-stage*.json`, preflights, `stageB-analysis.txt`, lock investigation, link measurements, and the failed attempts kept as `attempt-*` folders |
| `05-postflight/` | final protected-resource check and the initial-vs-final app state comparison |
| `backups/` | dev-VM copies of every backup taken (tar, `backup.json`, `inventory.json`): `backup-1` (original data), `backup-2-after-restore-1`, `backup-3-final` |
| `lifecycle-runs/` | one run directory per lifecycle command (`manifest.json`, `lifecycle/operation.json` with intent, pre-state, steps, checks, post-state; `logs/events.jsonl`) |
| `code-used-for-live-stages/` | the exact `me_lifecycle.py`, `me.py`, `me_run.py`, driver and test used for the live stages, with `sha256.txt` |
| `env.sh` | the environment values used (alias, SDK, JDK, device serial, package); no credentials |

On the execution host (not copied here in full): backups and the APK set live under `~/.me-runs/<run-id>/lifecycle/` (run-owned). The pre-existing backup `~/me-engines/backup/injuredandroid-data-before-clear.tar` was never touched (sha256 `741f33f5…`, 86528 bytes, verified before and after).
