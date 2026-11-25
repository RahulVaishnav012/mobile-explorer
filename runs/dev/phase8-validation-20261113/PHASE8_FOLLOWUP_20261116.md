# Phase 8 follow-up (2026-11-16). Phase 8 stays IN_PROGRESS until the owner reviews. Addendum to PHASE8_RESULTS.md (kept unchanged).

Readiness: one check (3 ping series clean, SSH ok); `emulator-5554`, same fingerprint; fixture present, data intact (5 files). The emulator's uptime was lower than at the 2026-11-13 final check (it was restarted by something other than these sessions). Appium daemon expired once mid-session (1800 s lifetime); nothing was lost.

## 1. Old-password rejection (fixture, private references, no credential printed)
- Run `me-20261116T020758-27012aa3` (policy `login`, pre-reset password): one login attempt -> "Login failed: invalid email or password", still "Signed out". Audit clean (3 navigation decisions, 3 images acknowledged).
- Run `me-20261116T021003-1047d147` (policy `login-new-password`): one login with the current password -> "Signed in / Welcome back / Login succeeded"; Logout -> "You have been logged out". Settings (read only): "Session timeout: 600 seconds" (default); left with its own Back button. Audit clean. Account not reset again; no other tests repeated.
- Both runs carry `sensitive_evidence`; raw views show the synthetic e-mail (the images I read to obtain the banner codes showed it; I did not copy it anywhere).

## 2. Redaction inspection of the final exports (existing images only)
All 30 images in the four final exports were opened (contact sheets of 3 at 50 %): login-failure 6 (captures C0002-C0005, screenshots S0001-S0002), login-success 7 (C0002-C0005, S0001-S0003), password-reset 9 (C0002-C0007, S0001-S0003), registration 8 (C0002-C0006, S0001-S0003). No typed e-mail, password, masked-password text or reset code is visible; each filled field is a black rectangle. The reset screen's instruction text (how the fixture derives its reset code from a published formula) is app text, not a value. Previously recorded string search: 0 hits for the known values. This session: all JSON/JSONL/XML parse; every evidence path referenced inside the exports resolves (login-failure 22, login-success 25, password-reset 33, registration 29). No exporter defect found, so no code change and no new export.
Residual limits (unchanged): the check covers known values only; unknown secrets, text outside hierarchy rectangles and anything not named as a secret are not proven hidden; rectangles are coarse (adjacent fields merge, an empty password field is hidden too); images were viewed at 50 %.

## 3. Now in Android save scenario
Evidence: the 2026-11-13 follow run (`me-20261113T070627-cffb37d4`) and today's runs.
- On the For you onboarding screen the feed card is a clickable node with no text or save node exposed (its content is cut by the bottom bar); a scroll of the outer container (the only scrollable region) produced no motion: pixel-identical captures, reproduced today in a second session (`me-20261116T021722-162bdd51`). ME reported it correctly (`scroll_no_motion`); no mis-targeting was found: the gesture used the container's own bounds. The cause of the missing motion is NOT established (not provable from the evidence); it is an unresolved constraint of the onboarding layout or of the synthetic gesture on that list, not a classified ME defect. No target-specific workaround was added.
- Another local route exists and needs neither Done nor scrolling: Interests tab -> topic row -> topic page. There the follow toggle and a "Bookmark" control are visible; Bookmark bounds bottom 1795 < bottom bar top 1808, so it was not obscured.
- Done was never tapped; its persisted effect was not investigated because it was not needed (unverified, not assumed irreversible).
- Workflow done (all inside the standing authorization), policies `...demo.debug.nav-topic*.json` (exact labels; v1 kept as `.v1-follow-save.json`): opened the Compose topic page (scoped exception for that one row), followed Compose (label NOT FOLLOWING -> FOLLOWING), saved ONE item (Bookmark -> label Unbookmark; Saved tab then listed it), removed that bookmark (Saved: "No saved updates"), unfollowed Compose. Runs `me-20261116T022123-dd953aa0` (navigation), `...T022257-94379497` (follow, save), `...T022519-cee087bc` (undo), `...T022858-13794723` (baseline check). The article card was never tapped (denied by the explorer's state-change rule).
- The baseline today differed from 2026-11-13: "UI" was already followed when I started (not by these sessions; first observation `me-20261116T021722-162bdd51` V0002). It was left exactly as found (Headlines and Compose "+", UI check mark, Done visible, Saved empty).
- Policy finding: my first copy of the 2026-11-13 deny pattern contained `follow` terms that also matched the merged Interests row label and shadowed the scoped exception (`skipped_destructive`); fixed in the policy only (explorer's own toggle rule still denies follow toggles). Note for any target: default screen classification treats the label "Done" as ordinary; a target deny pattern is what keeps it untouched.

## 4. Original Phase 8 acceptance table (updated)
| Original requirement | Status | Notes |
|---|---|---|
| Explore login and logout | Resolved (fixture) | W-64c832bb, W-9f3ad7e8; UI observation only |
| Registration and password reset | Resolved (fixture) | old password rejected live today; new password accepted live |
| Session expiration and authentication failures | Resolved (fixture) | W-12a2e002, W-575c0d89 |
| Representative business workflows | Resolved: fixture booking; Now in Android follow + save + undo done today via the Interests topic page | For you onboarding save was not reachable (no scroll motion); documented limit with an alternative route |
| Preconditions, actions, transitions, postconditions | Resolved | 8 of 8 records match; no Now in Android workflow record was built from today's runs (runs and audit exist) |
| Authentication gates | Resolved (fixture) | |
| Approved test accounts and controlled data | Resolved | synthetic account; historical disclosure kept: the e-mail was once printed in my own terminal before masking (fixture-local) |
| Redact credentials and sensitive tokens | Resolved for known values | 30 of 30 exported images inspected, 0 leaks; limits above are inherent, not observed leaks |
| Replay validation | Resolved for the requested representative workflow (login, reproduced) | replay of every workflow was not required |

Genuinely unmet / open: (a) no `me.workflow` record or replay for the Now in Android flow (not required; offered); (b) cause of the For you scroll no-motion unestablished; (c) Phase 8 owner review pending. Documented limits/history: inherent redaction limits; masked-password last character; fixture-only authentication; app baseline drift on the default target; emulator restart between days.
Code coverage: no ME code changed in this follow-up (only a policy file and records), so no test run was needed; the last code changes (2026-11-16 independence/capability work) passed lifecycle 26, platform 9, requirements 13, permissions 28, agent 33, dfs 15, followup 5, engines 9, workflow 18, report 10, state 15, skill 30.

---
# Addendum (2026-11-16, later): Now in Android workflow records and closure review

## A. Records (offline, from the existing runs; no live action)
Separate valid `me.workflow/1` records, linked by `live/workflows/nia-workflow-relationships.json` (no single sequence is claimed; the builder cannot join sessions, and it correctly refused the joined undo range: `steps_not_connected`, a message bar vanished between A0001 and A0002):
| # | Record | Run | Actions | Postcondition (capture right after the last action) |
|---|---|---|---|---|
| 1 | nia-open-topic W-269498e6 | ...T022123-dd953aa0 | A0001 | C0003: topic page (NOT FOLLOWING, Compose, Bookmark) |
| 2 | nia-follow-bookmark-saved W-16cf8317 | ...T022257-94379497 | A0001-A0003 | C0005: Saved lists the item with Unbookmark; "No saved updates" absent |
| 3 | nia-undo-bookmark W-f8208eab | ...T022519-cee087bc | A0001 | C0003: "No saved updates"; Unbookmark absent |
| 4 | nia-undo-unfollow W-f1b6315e | ...T022519-cee087bc | A0002-A0003 | C0006: NOT FOLLOWING, Compose, Bookmark; Unbookmark absent |
| 5 | nia-final-condition W-2bd0796d | ...T022858-13794723 | A0001 | C0003: For you with "What are you interested in?", Done; no empty-Saved text |
Starting conditions keep the pre-existing followed topic (UI) as declared preconditions with their evidence (observation run ...T021722-162bdd51, V0002/V0003). A first version of record 1's annotation used an absent-text that could never be present (vacuous); that record was rebuilt (kept in `workflows/superseded/`).

## B. Defect found by this validation and fixed
For an action with no screen change the recorder stores the AFTER-action capture as both `from_capture` and `to_capture`, so the builder read the record's precondition from the screen AFTER the action (the follow record first showed "FOLLOWING"; the earlier gated-navigation record showed the gate message in its precondition). `me_workflow.py` now takes the capture before it in the run's sequence (`pre_capture_id`) and records `preconditions.observed_capture`. Regression test W19; workflow suite 19 passed. The two affected records (nia follow-bookmark-saved, gated-navigation W-bec6a121) were rebuilt; the previous versions are kept in `workflows/superseded/`. The other earlier records start on an action with distinct before/after captures (checked), so they were not affected.

## C. Validation (`workflow validate` plus `nia-workflow-check.py`, offline, read only)
All 6 rebuilt/new records: validate ok, 0 problems. Preconditions match the capture before the first step (texts checked in the capture hierarchy). Actions are consecutive performed actions of one run; state chain checked. Postconditions are read from the capture right after the last action and re-checked independently (expected texts present, absent texts absent). Evidence links resolve (4 per record). No account is involved in these records; none of the five known synthetic values appears in any record (0 hits). Raw runs of the follow/undo sessions carry no typed values (`sensitive_evidence` false).

## D. For you scroll observation (classification)
Observed: two scroll gestures on the For you onboarding list, in two sessions, produced no motion (pixel-identical captures; ME reported `scroll_no_motion`); the feed card exposes no save node and was partly hidden behind the bottom bar. Cause unknown. The business workflow (follow, bookmark, Saved, undo) succeeded through another local route (Interests topic page). The For you area was NOT fully explored and no claim is made that it was; its frontier stays open in those runs. This observation does not prevent any original Phase 8 requirement from being demonstrated, so it is not an acceptance failure.

## E. Closure review: original Phase 8 requirements
| Original requirement | Evidence | Status |
|---|---|---|
| Explore login and logout | W-64c832bb, W-9f3ad7e8 (fixture) | demonstrated |
| Registration and password reset | W-3755ee89, W-c253e910; old password rejected and new accepted live (runs ...T020758, ...T021003) | demonstrated |
| Session expiration and authentication failures | W-12a2e002, W-575c0d89 | demonstrated |
| Representative business workflows | fixture booking W-cc5ab042; Now in Android records 1-5 above | demonstrated |
| Preconditions, actions, transitions, postconditions | `me.workflow/1`; 8 fixture records checked against the source-defined expectations; Now in Android records validated | demonstrated |
| Authentication gates | W-bec6a121 (rebuilt), gate detection on the fixture | demonstrated |
| Approved test accounts and controlled data | synthetic account by environment reference; no value in any record | demonstrated |
| Redact credentials and sensitive tokens | 4 exports; 30 of 30 images inspected, string search 0 hits, files parse, links resolve | demonstrated for known values |
| Replay validation | login success replay `reproduced` (one replay, as requested) | demonstrated |

Remaining actual blockers: none identified. Awaiting: owner review and approval.
Documented limitations: authentication evidence is fixture-only (the default target has no login); inherent redaction limits (known values only, coarse rectangles, 50% image view, masked-password last character in raw evidence); a record is one performed sequence, not app coverage; no Now in Android replay was requested or done.
Unexplained observations: For you scroll no-motion (cause unknown); the emulator restart between 2026-11-13 and 2026-11-16; the "UI" topic already followed at the start of today (not done by these sessions); the Appium daemon's 1800 s expiry mid-session.
Code coverage: the only code change in this deliverable is `me_workflow.py` (`pre_capture_id`, `observed_capture` in preconditions); workflow suite 19 passed.
