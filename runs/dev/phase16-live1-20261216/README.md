# Phase 16 first live stage (2026-12-16): L1 executed, L2/L3/L3b/T1 NOT executed

Owner instruction: first stage L1, L2, L3, L3b, T1 in that order, one attempt each. This directory holds every record of that stage (owner-only). Nothing here is edited after the fact.

- `code-sha256.txt`: hashes of all scripts, policies, SKILL.md and authorization files at the time of the stage (before the late-effect fix); `code-sha256-after-L1-fix.txt`: `me_recovery.py` after the offline fix.
- `specs-holdlab/`, `approval-holdlab-f.copy.json`: copy of the approved case and its approval (case `Q1-ea54e4b9752b70ab`, case sha256 5c6dde4e..17dd1, spec sha256 6357e981..8959; checked equal).
- `auth/`: run authorizations L1, L2, L3, L3b (only L1 was consumed), fault authorizations for L2 and L3 (never used), the fixture policy copy.
- `L1/`: preflight, launch, qa run, four stop attempts (three failed, kept), post checks. `pre0`, `pre0b`: earlier read-only preflights. `runs/`: every run directory the stage created (lifecycle commands and the L1 qa run).
- `unresolved-before-L2.json`: the cross-run scan that stopped the stage.
- `allowance.json`, `allowance-correction.txt`, `ledger.jsonl` (single-use ledger: only L1).
