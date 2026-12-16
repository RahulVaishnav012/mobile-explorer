# Recovery-related records of existing runs (retrospective, derived, read-only)

RETROSPECTIVE: these runs were made before the Phase 16 recovery code existed (unless a run lists recovery/delivery.jsonl). The counts come from their recorded results and actions; the Phase 16 ledger, budgets, late-effect observation and re-entry did NOT execute in them, so nothing here demonstrates those behaviours. They show what the old runs recorded about failures and uncertain delivery.

## com.wdiodemoapp
- QA runs 15 (34 cases), exploration runs 47; runs that contain a Phase 16 ledger: 0
- outcomes {"blocked": 8, "fail": 2, "inconclusive": 1, "pass": 23}; causes {"null": 26, "infrastructure": 3, "unclassified": 5}
- block reasons {"assertion_not_held": 2, "control_binding_not_found": 2, "guarded_operation_refused": 3, "observation_failed_before_any_action": 2, "start_state_not_reached": 1, "unknown_delivery": 1}
- step delivery {"delivered": 36, "not_attempted": 14, "unknown_delivery": 1}; retried cases 0; interrupted cases 0
- exploration action outcomes {"failed": 8, "input_done": 9, "input_unverified": 1, "interrupted_unknown": 1, "known_state": 367, "left_app": 2, "new_state": 110, "no_change": 100, "scroll_no_motion": 13, "skipped_budget": 16, "skipped_destructive": 319, "skipped_input": 68, "skipped_state_change": 3, "skipped_unrestorable": 22}; counters {"actions_attempted": 604, "backtracks": 64, "restores": 403, "retries": 6}

