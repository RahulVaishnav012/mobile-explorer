# Recovery-related records of existing runs (retrospective, derived, read-only)

RETROSPECTIVE: these runs were made before the Phase 16 recovery code existed (unless a run lists recovery/delivery.jsonl). The counts come from their recorded results and actions; the Phase 16 ledger, budgets, late-effect observation and re-entry did NOT execute in them, so nothing here demonstrates those behaviours. They show what the old runs recorded about failures and uncertain delivery.

## me.fixture.authlab
- QA runs 5 (4 cases), exploration runs 13; runs that contain a Phase 16 ledger: 0
- outcomes {"inconclusive": 1, "pass": 3}; causes {"null": 3, "unclassified": 1}
- block reasons {"unknown_delivery": 1}
- step delivery {"delivered": 7, "not_attempted": 2, "unknown_delivery": 1}; retried cases 0; interrupted cases 0
- exploration action outcomes {"failed": 1, "input_done": 1, "input_unverified": 10, "known_state": 15, "new_state": 25, "no_change": 6}; counters {"actions_attempted": 58, "backtracks": 0, "restores": 0, "retries": 0}

