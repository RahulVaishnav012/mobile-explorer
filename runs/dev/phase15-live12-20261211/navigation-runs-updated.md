# Navigation-suite runs, updated after the sixteenth-step NIA attempt (authorized evidence only; sealed original table unchanged in runs/dev/phase15-final-review-20261211/)

| App | Run (label) | Run ID | Owner authorization basis | Case outcomes | Eligible for the acceptance comparison |
|---|---|---|---|---|---|
| NIA | nia-attempt0-binding-defect | `me-20261202T020228-52df78f1` | owner message of the first live step (backfilled ledger entry; same authorization file as nia-run1) | c07578 blocked:control_binding_disagrees, d25ebc blocked:start_state_not_reached, 0b8fd9 blocked:start_state_not_reached | no: blocked by runner binding defect D1 before any action; kept as a defect attempt |
| NIA | nia-run1 | `me-20261202T020702-8c17e061` | owner message of the first live step ('each navigation suite twice'); backfilled ledger entry | c07578 pass, d25ebc inconclusive:unknown_delivery, 0b8fd9 blocked:observation_failed_before_any_action | no as a successful repetition: authorized but incomplete (infrastructure); kept as evidence |
| NIA | nia-run1r (replacement) | `me-20261202T022204-59347e40` | NONE: assistant's own decision; ledger deviation entry; the file's 'authorized_by: owner' wording was misleading (DEC-148) | c07578 pass, d25ebc pass, 0b8fd9 pass | EXCLUDED from authorized validation evidence (not relabelled, not backfilled) |
| NIA | nia-run2 | `me-20261202T021105-f0fea897` | owner message of the first live step; backfilled ledger entry | c07578 pass, d25ebc pass, 0b8fd9 pass | yes: authorized, complete, 3 pass |
| NIA | nia-repeat (sixteenth step) | `me-20261211T065904-036854ea` | owner instruction of the sixteenth step: 'I authorize exactly ONE additional NIA navigation-suite attempt' (single-use ledger authorization quoting it; allowance 1 to 0) | c07578 pass, d25ebc pass, 0b8fd9 pass | yes: authorized, complete, 3 pass |
| wdiodemoapp | wdio-run1 (original W2) | `me-20261202T021457-be6c4def` | owner message of the first live step; backfilled ledger entry | f021a1 pass, d247df fail:assertion_not_held, 5d434a pass | yes for outcome reproducibility (same W2 failure, a test defect); superseded as a success by the corrected pair |
| wdiodemoapp | wdio-run2 (original W2) | `me-20261202T021655-0ecc9e77` | owner message of the first live step; backfilled ledger entry | f021a1 pass, d247df fail:assertion_not_held, 5d434a pass | yes for outcome reproducibility (identical to run 1) |
| wdiodemoapp | wdio2-run1 (corrected W2) | `me-20261202T041650-765bb665` | owner instruction, second live step item 2: corrected suite twice, run 1 of 2 (quoted in the file and ledger) | f021a1 pass, d247df pass, 5d434a pass | yes: authorized, complete, 3 pass |
| wdiodemoapp | wdio2-run2 (corrected W2) | `me-20261202T041842-907f5637` | owner instruction, second live step item 2: run 2 of 2 | f021a1 pass, d247df pass, 5d434a pass | yes: authorized, complete, 3 pass |
| AuthLab | authlab-run1 | `me-20261202T021822-66400545` | owner message of the first live step; backfilled ledger entry | 1599fe pass | yes: authorized, complete, 1 pass |
| AuthLab | authlab-run2 | `me-20261202T021925-1fd59e86` | owner message of the first live step; backfilled ledger entry | 1599fe pass | yes: authorized, complete, 1 pass |

## Starting conditions compared pair by pair (value-free structural digests)

- NIA run1 vs run2: equal except storage_keys_digest, storage_entries_digest (storage counts and every other item equal)
- NIA run1r vs run2 (run1r excluded): equal except storage_keys_digest, storage_entries_digest (storage counts and every other item equal)
- wdio original run1 vs run2: equal in every measured item (AVD, APK, version, process and foreground state, permission inventory digest, storage counts, storage key and entry identity digests, first-observation fingerprints)
- wdio corrected run1 vs run2: equal in every measured item (AVD, APK, version, process and foreground state, permission inventory digest, storage counts, storage key and entry identity digests, first-observation fingerprints)
- AuthLab run1 vs run2: equal in every measured item (AVD, APK, version, process and foreground state, permission inventory digest, storage counts, storage key and entry identity digests, first-observation fingerprints)
- nia-attempt0-binding-defect: its pre-run records are missing from the preserved evidence, so its start conditions cannot be re-derived (it delivered nothing).

Digests are structural and value-free; equal counts and equal digests are not proof that stored values are equal.

## Sixteenth-step addition: NIA nia-run2 vs nia-repeat
- Cases, case revisions (N1 `ccd46474...`, N2 amended `47e8a98e...`, N3 `24c9e8ac...`) and spec hashes are identical to those of nia-run2 (checked before device contact).
- Outcomes: 3 pass in both runs; `qa compare` reports each case consistent in 2 runs ("not proof of absence of flakiness"), equivalent identity true.
- Start conditions: equal in 22 of 26 measured items. Differences: storage entry count 73 vs 87 (the only structural difference is 14 more files in the app's internal cache class, 27 vs 41), the two storage identity digests that follow from it, and the run label. Databases (3), preference files (5) and preference keys (13) are equal; AVD, build, version, process, foreground, permission inventory digest equal. Relevance of the extra cache files to the navigation assertions is unknown (not shown to matter; not shown not to).
- Per-app: NIA now has two authorized complete 3-pass runs (run 2 and nia-repeat); wdiodemoapp and AuthLab as before. nia-run1r stays excluded.
