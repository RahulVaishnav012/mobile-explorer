# L8 correction and Phase 2 closure (2026-10-21)

## L8: `status --backup` no longer calls a comparison a restoration
- **Before:** `status --backup` reported `file_restoration` and `application_state_restoration`, so a plain comparison could read as a failed restoration.
- **Now:** it reports `file_comparison.outcome` = `match`, `different` or `unverified` (with `basis`, `difference_count`, and a `reason` when unverified), a `differences` list, `observations_since_backup`, and `application_state.assessed: false`. The command output repeats `file_comparison`. No restoration wording appears in a comparison.
- **Unverified when:** the app is not installed; the data directory exists but its inventory comes back empty; the inventory cannot be parsed. **Different** also covers an absent data directory.
- **Unchanged:** the `restore` command still returns separate `file_restoration` and `application_state_restoration` results with exclusions, losses and the guarantee sentence.

## Checks
| Check | Result |
|---|---|
| New test P23 (match; different: content, missing, extra, mode, absent directory; unverified: not installed, empty inventory, unparseable inventory; no restoration wording; read-only; CLI summary; restore results unchanged) | pass |
| Phase 2 offline | 23/23 (`03-final/phase2-offline/`) |
| Mutation check (every comparison as match; old `file_restoration` label; unverified as different; restoration wording) | 4/4 caught (`01-offline/mutation-check-L8.txt`) |
| Phase 1 offline (polluted environment) | 30/30 (`03-final/phase1-offline/`) |
| Format: independent audit / CommunityTools linter | 35/35 / 0 violations (`02-format/`) |
| Read-only live `status --backup` | `file_comparison: different` (1 difference: the app-rewritten file); no restoration wording; app untouched (`04-live-readonly/`) |
| Integrity | explorer, engine and runner files unchanged since Phase 1; Phase 0 474 files identical; old backup `741f33f5…` and the three dev-VM backups unchanged |

## Closure
The owner accepted L1-L7, L9 and L10 and approved closing Phase 2 within the documented scope once L8 was fixed and no blocker remained. L8 is fixed and verified; no acceptance blocker remains. Phase 2 is recorded `COMPLETE` (tracker Section N.1, DEC-060). Phase 3 is not started; its scope proposal is `setup/PHASE3_SCOPE.md` (DEC-061).
