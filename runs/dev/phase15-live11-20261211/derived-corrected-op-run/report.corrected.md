# QA execution report

Run me-20261211T062013-3627a37b (corrected derived report; the sealed original is unchanged)

Suite cases: 1; outcomes: {"pass": 1}; causes of non-pass: {}.
A pass means the verified steps ran and the assertions held at observation time; it is not a statement about correctness beyond the assertion's own authority (a regression baseline is not a specification). An observation-only case never passes or fails.

## X-OP-CAMERA-CONTRACT-001: pass
- case OP-CAMERA-CONTRACT-001 revision d2f920835c75; mode verdict
- steps attempted 2, completed 2, last completed 2; persistent changes may remain: possible
- assertions: OP-CAMERA-CONTRACT-001-E1=held [specification], OP-CAMERA-CONTRACT-001-E2=held [specification]
- cleanup: performed_permission_dimensions_equal_to_start; scope: permission dimensions measured at case start and case end: grant_state restored, flags unchanged_by_this_run, appop_mode restored, decision restored; application data, storage and system state are not established; full restoration is not established
- permission dimensions (measured at case start and end): grant_state restored, flags unchanged_by_this_run, appop_mode restored, decision restored; not established: application data and storage; system state beyond the measured permission dimensions
- final state verified: False

