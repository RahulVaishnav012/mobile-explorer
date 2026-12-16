# Recovery-related records of existing runs (retrospective, derived, read-only)

RETROSPECTIVE: these runs were made before the Phase 16 recovery code existed (unless a run lists recovery/delivery.jsonl). The counts come from their recorded results and actions; the Phase 16 ledger, budgets, late-effect observation and re-entry did NOT execute in them, so nothing here demonstrates those behaviours. They show what the old runs recorded about failures and uncertain delivery.

## com.google.samples.apps.nowinandroid.demo.debug
- QA runs 10 (20 cases), exploration runs 23; runs that contain a Phase 16 ledger: 0
- outcomes {"blocked": 5, "inconclusive": 2, "pass": 13}; causes {"null": 13, "infrastructure": 2, "test_defect": 1, "unclassified": 4}
- block reasons {"control_binding_disagrees": 1, "control_binding_not_found": 1, "observation_failed_before_any_action": 1, "scroll_target_not_found_exploratory": 1, "start_state_not_reached": 2, "unknown_delivery": 1}
- step delivery {"delivered": 21, "not_attempted": 6, "unknown_delivery": 1}; retried cases 0; interrupted cases 0
- exploration action outcomes {"known_state": 4, "new_state": 29, "no_change": 5, "scroll_no_motion": 3}; counters {"actions_attempted": 41, "backtracks": 0, "restores": 0, "retries": 0}

