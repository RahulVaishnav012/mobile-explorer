# QA execution report

Run me-20261210T045601-765c7fdc; spec set dc3010082635; authorized by owner

Suite cases: 3; outcomes: {"blocked": 2, "pass": 1}; causes of non-pass: {"infrastructure": 2}.
A pass means the verified steps ran and the assertions held at observation time; it is not a statement about correctness beyond the assertion's own authority (a regression baseline is not a specification). An observation-only case never passes or fails.

## X-Q1-f7579282d45dcf9c: pass
- case Q1-f7579282d45dcf9c revision 99985f5bac89; mode verdict
- steps attempted 1, completed 1, last completed 1; persistent changes may remain: unknown_no_signal
- assertions: 1=held [regression_baseline], 2=held [regression_baseline], 3=held [regression_baseline]
- cleanup: not_performed_no_executable_cleanup; scope: not_established
- final state verified: True

## X-Q1-e3546457c7ea80b4: blocked (cause: infrastructure)
- case Q1-e3546457c7ea80b4 revision 7c21ced43f39; mode verdict; observation_failed_before_any_action
- steps attempted 0, completed 0, last completed None; persistent changes may remain: no_action_delivered
- assertions: none
- cleanup: not_needed_no_action_delivered; scope: not_established
- final state verified: False

## X-Q1-de0b7369568d6952: blocked (cause: infrastructure)
- case Q1-de0b7369568d6952 revision 01983fb42365; mode verdict; observation_failed_before_any_action
- steps attempted 0, completed 0, last completed None; persistent changes may remain: no_action_delivered
- assertions: none
- cleanup: not_needed_no_action_delivered; scope: not_established
- final state verified: False

