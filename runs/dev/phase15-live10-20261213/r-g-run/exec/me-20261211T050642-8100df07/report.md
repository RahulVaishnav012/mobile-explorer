# QA execution report

Run me-20261211T050642-8100df07; spec set dc3010082635; authorized by owner

Suite cases: 3; outcomes: {"blocked": 1, "inconclusive": 1, "pass": 1}; causes of non-pass: {"infrastructure": 1, "unclassified": 1}.
A pass means the verified steps ran and the assertions held at observation time; it is not a statement about correctness beyond the assertion's own authority (a regression baseline is not a specification). An observation-only case never passes or fails.

## X-Q1-f7579282d45dcf9c: pass
- case Q1-f7579282d45dcf9c revision 99985f5bac89; mode verdict
- steps attempted 1, completed 1, last completed 1; persistent changes may remain: unknown_no_signal
- assertions: 1=held [regression_baseline], 2=held [regression_baseline], 3=held [regression_baseline]
- cleanup: not_performed_no_executable_cleanup; scope: not_established
- final state verified: True

## X-Q1-e3546457c7ea80b4: inconclusive (cause: infrastructure)
- case Q1-e3546457c7ea80b4 revision 7c21ced43f39; mode verdict; unknown_delivery
- steps attempted 1, completed 0, last completed None; persistent changes may remain: unknown_delivery
- assertions: none
- cleanup: not_performed_no_executable_cleanup; scope: not_established
- final state verified: True

## X-Q1-de0b7369568d6952: blocked (cause: unclassified)
- case Q1-de0b7369568d6952 revision 01983fb42365; mode verdict; start_state_not_reached
- steps attempted 0, completed 0, last completed None; persistent changes may remain: no_action_delivered
- assertions: none
- cleanup: not_needed_no_action_delivered; scope: not_established
- final state verified: True

