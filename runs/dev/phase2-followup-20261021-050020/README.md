# Phase 2 follow-up evidence (2026-10-21) — development evidence, not application results

Created for the Phase 2 follow-up (recovery reporting, destructive-operation gate, skill format, state investigation). Earlier evidence (`runs/dev/phase2-20261021-033553/`, `runs/dev/phase1-audit-20261021-032431/`, Phase 0/1 trees) was not moved, deleted or rewritten.

| Folder / file | What it holds |
|---|---|
| `RESULTS_SUMMARY.md` | concise results, InjuredAndroid's current state, backup/restore guarantees, closure recommendation |
| `00-communitytools-review/` | `CONVENTIONS.md` (conventions found, adopted, intentionally not copied), CommunityTools' linter applied to a copy of ME (`linter-baseline-before-changes.txt`: 4 orphan violations; `linter-after-changes.txt`: 0), `doc-cli-conformance.txt` (docs vs real CLI), `independence-check.txt` |
| `01-state-investigation/` | observed-vs-inferred review, read-only device checks, static APK analysis of which code reads the encrypted preferences |
| `02-offline/` | Phase 2 offline runs after the API change (one failing run kept) and the mutation check of the new safeguards |
| `03-live/` | `status --backup` before and after, the scoped explore probe, the manual Flags Overview probe (UI dump, tap, log excerpt, screenshot), `before-after-probe-summary.txt` |
| `04-final/` | final Phase 2 (22/22) and Phase 1 (30/30) offline runs, file hashes, integrity and protected-resource checks |
| `05-live-gap-analysis.md` | the two outstanding live gaps mapped to the acceptance criteria |
| `lifecycle-runs/`, `lifecycle-runs-explore/` | run directories of the lifecycle commands and the scoped explore run executed in this follow-up |
