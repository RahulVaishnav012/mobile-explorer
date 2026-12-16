# Phase 16: live validation package, corrected (PROPOSAL, revised 2026-12-15, second correction round)

**Nothing here is authorized, scheduled or run.** No device was contacted for Phase 16. No case is approved by this document, no run authorization, fault authorization or policy copy exists, and no allowance is reserved. Phase 16 stays IN_PROGRESS; Phase 17 is not started. WTCrew is excluded. Appium is the only engine.

## 1. Corrections made in this round
1. **L3b is separate from takeover.** The cross-run gate blocks from local files alone when it blocks every selected case: no scope, lock, tunnel, engine, device call or remote cleanup (test R17c stubs the scope and proves it is never created). Ownership-checked takeover is a separate item, T1.
2. **L1 sequence** is verify stopped, authorized launch, verify the idle screen (by the case's own start-state precondition), run the case, authorized stop, post-check. All permitted operations are listed per item.
3. **L2 final state** is split by channel (screen, process, local, remote, lock), names the channel that survives the tunnel kill, and says what is NOT promised.
4. **Coverage** is mapped requirement by requirement (section 4); capabilities that stay offline-only are listed with a reason and a scope decision for you (section 6).
5. **ScrollLab**: my earlier remark about a no-movement defect was a stale reading (see section 7). ScrollLab is not part of this package.
6. **AuthLab** has a navigation-only case (A1, tap "Sign up"); no account creation, no cleanup.
7. **Regression totals and attempt totals** are restated (section 8).
8. **Prerequisite relevance**: a screen precondition no longer resolves an uncertain persistent operation (section 3, R17b).

## 2. Common rules
- Device `emulator-5556` (AVD `ME_Android14_API34`, asked of the device). Execution host and tunnel as in Phase 15.
- **Operation order for every item that uses an app** (the Phase 15 pattern, each step its own command and record):
  1. Read-only preflight (no lock): AVD name; `status` (installed, `pids` empty = **stopped**, foreground = launcher); `apk-info --from-installed` (installed APK sha256 equals the authorized hash); `platform`. A running app, wrong hash or dialog on screen stops the item before anything is launched.
  2. `launch --authorize launch:<package>` (guarded lifecycle operation; takes the device lock, starts the launcher activity, verifies `launched_foreground`, releases the lock). Only after it, and only now, is the app running.
  3. `qa run` (or `explore`): opens the Appium session under the device lock. The start screen is verified by the case's own start-state precondition (HoldLab `P-start`, screen family `13edc2812e5aeb74`). A failed precondition blocks the case before any step.
  4. The case steps listed in the item (the only actions sent).
  5. `stop --authorize stop:<package>` (guarded lifecycle operation; stop is verified when `pids` is empty).
  6. Read-only post-check: `status` (pids, foreground), no change.
- A stopped app has no idle screen. "Idle screen" is only claimed in step 3, after launch, and only as the case precondition's result.
- Budgets are always stated in separate columns: **runs** (a `qa run` or `explore`, each consuming one single-use authorization or its exploration equivalent), **fault activations** (the pause point), **signals** (`qa fault-signal` sends), **device actions** (gestures sent by the case or explorer), **lifecycle operations** (launch, stop), **re-entry steps**, **cleanup operations**. No replacement or retry run without a new owner instruction; a failed or partial attempt is preserved and reported.
- **Fault tooling** is only: a separate `me.fault-authorization/1` file passed with `--fault-authorization` (example `setup/policies/fault-authorization.holdlab-l2.example.json`, deliberately invalid until you set a real expiry), a recovery policy copy that lists the fixture package (`setup/policies/recovery-policy.fixtures-fault.example.json`; the generic policy lists none), and `qa fault-signal --run-dir RUN --fault-authorization FILE --role ROLE --signal SIG`, which signals a recorded resource only after verifying its current identity. Real apps never receive a fault.
- Stop at once on: identity change, lost lock, unexpected foreground or dialog, an action not listed, a second fault, an operator error, a host-link failure the run cannot classify.
- Privacy: structural records only.

## 3. What the gate and decisions now require (item 8)
`preconditions_reestablished` for an earlier unresolved action counts only when the case verifies a condition relevant to the earlier possible effect: a screen predicate for a navigation-only effect (tap, Back, scroll, swipe or long-press whose step declares `persistent_change` false); a stored-state predicate for a declared persistent effect (declared true, text input, cleanup). An effect that is not established is never resolved by a precondition. **Every Phase 15 spec declares `persistent_change: unknown` for every step**, so for these cases only `reviewed_accept` (named reviewer, reason; uncertainty kept in the result) can resolve an earlier action. Test R17b covers navigation, unknown, persistent, input, cleanup, unknown step, missing spec and dependency cases.

## 4. Requirement coverage map (original Phase 16 roadmap)
Each row: offline evidence, proposed live demonstration, or an explicit scope decision. "SD n" = scope decision n in section 6.

| Requirement | Offline evidence | Proposed live demonstration | State |
|---|---|---|---|
| Bounded retries; retry wording resolved | R1a, R4, R5a, R5c, R12b, R14 | none that is forced: an observation retry needs an induced read failure that no listed fault produces | SD 1 (offline-only) |
| Duplicate or unsafe retry prevention; ledger, intent before dispatch | R2a, R2b, R3a, R3b, R5, R6, R14 | L1 (bookkeeping), L2 (non-dispatch), L3 (crash), L4 (unknown) | live proposed |
| Crash during dispatch is never "not attempted"; state survives | R3a (real `os._exit`), R3b | L3 | live proposed |
| Failed vs delayed success; late effect 20 s / 2 s | R7a, R7b | L4 | live proposed (required; non-deterministic outcome) |
| Verified re-entry, only listed steps | R1b, R8a, R8b | L4 (`activate_app`) | `activate_app` live; `back` and `launch`: SD 2 |
| Stale and ambiguous selector detection; no healing | R9a | none: needs an app whose controls change | SD 3 (offline-only) |
| Selector reliability and "prefer stable IDs" | R11, R18; derived reports over existing runs (`runs/dev/phase16-evidence-20261215b-ranking/`) | not applicable: a report over runs, no device | complete offline |
| Crash, stall and disconnect detection; unexpected dialogs | R9b, R9c, R15 | stall: L4 (timing record); crash and dialogs: none | SD 3 (crash, dialogs offline-only) |
| Recovery decisions recorded | R8b, R9c, R12a | every item writes `recovery/decisions.jsonl`; L2/L3/L4 expect specific entries | live proposed |
| Exploration integration, graph explorer AND supported v1 path | R12a | E1 (family strategy), E2 (v1 strategy) | live proposed |
| Agent-led integration | R12b, agent suite | none | SD 4 |
| Multi-app (AuthLab, Now in Android, wdiodemoapp kept distinct) | R11b; retrospective reports | M1 NIA, M2 wdiodemoapp, M3 AuthLab (navigation only) | live proposed |
| Cross-run unresolved actions (owner clarification) | R17, R17b, R17c | L3b (no device contact) | live proposed |
| Verified cleanup of interrupted runs; ownership; 3b engine strategy | K1-K9 (real lock, reap and forward scripts run locally) | L3 (local cleanup plan and optional execute), T1 (remote takeover) | live proposed |
| Appium proof of non-dispatch | R15a, R15b on real local sockets | L2 | live proposed |
| `actions_by_kind` | R10 | L1 and every QA item | live proposed |
| Privacy of recovery records | R13 | every item (structural scan of derived files) | live proposed |

## 5. Items (required for coverage; order matters)
Fixture HoldLab: `me.fixture.holdlab` 1.0 (1), APK sha256 `2c51521606dd27b623ab48ea75f6a6273f8c423c4ed7d4170ce52cbe5b05b57f`. Case (the same one for L1-L4): `Q1-ea54e4b9752b70ab`, case sha256 `5c6dde4eb2771af8c48fac37c129a78f085086ec7566291a80e4ca352ca17dd1`, spec sha256 `6357e9812fd34aa79cddddf2df80c8144a3a96330e8eb878304edcd40d108959`, approved by you for verdict mode on 2026-12-05 (record `runs/dev/phase15-live2-20261204/approvals/holdlab-f.json`). Steps: 1 tap "Hold me"; 2 long-press 800 ms on "Hold me"; 3 system Back. Start precondition `P-start` screen family `13edc2812e5aeb74`. All three steps declare `persistent_change: unknown` (HoldLab keeps state in memory only; the spec does not claim more). Run authorization effects: `long_press_gestures: true`, nothing else; `operation_tokens: []` (launch and stop are separate guarded commands with their own tokens).

### L1 control run, no fault
- **Purpose:** the control against which the faulted runs are read: ledger, counters, report, decisions on the real engine. Not a repetition of a scenario already shown live under Phase 16 code (none was).
- **Order:** preflight (stopped verified) -> `launch:me.fixture.holdlab` -> `qa run` (P-start verifies idle screen) -> steps 1-3 -> `stop:me.fixture.holdlab` -> post `status`.
- **Permitted operations:** launch, stop, tap, long-press, Back. No re-entry route, no cleanup operation, no fault.
- **Budgets:** runs 1; faults 0; signals 0; device actions 3; lifecycle 2 (launch, stop); re-entry 0; cleanup 0.
- **Expected:** three intents each followed by `delivered`; `qa recovery-report` equals the results; `actions_by_kind` tap 1, long_press 1, back 1; no budget consumed; no unresolved intent; outcome as in the Phase 15 run (pass).
- **Final state:** app process stopped (`pids` empty after `stop`); screen: not applicable after stop; local resources: no tunnel process, no `me.py` process of the run; remote: no run-owned process or forward, lock released (the scope's cleanup records).
- **Abort:** any common stop. **Limit:** one fixture, one engine; bookkeeping, not reliability.

### L2 proven non-dispatch (refused connection)
- **Purpose:** the Appium rule: an effecting request whose connection to the local Appium port is refused, with no earlier effecting request sent, is `not_dispatched_proven`; kept apart from unknown delivery.
- **Fault `F-L2`:** kind `pause`, case `Q1-ea54e4b9752b70ab`, step 1, stage `before_intent`, `max_wait_s` 120, budget `{"max_activations": 1}`, binding package/serial/APK sha above, permitted signals exactly `[{"role":"tunnel","signal":"TERM"}]`, expiry set by you.
- **Order:** preflight -> launch -> `qa run --fault-authorization F-L2 --recovery-policy <fixture policy copy>` (idle screen verified by `P-start`) -> pause before the intent of step 1 -> `qa fault-signal --role tunnel --signal TERM` (the run's local ssh tunnel; identity verified first) -> create `recovery/continue` -> the tap request is attempted -> case ends -> the run's own cleanup -> independent checks below -> `stop` -> post `status`.
- **Permitted operations:** launch, stop, the single tap (expected not to arrive), the one TERM signal to the verified tunnel, read-only `status`. No re-entry, no cleanup command, no second signal.
- **Budgets:** runs 1; fault activations 1; signals 1; device actions attempted 1 (delivered expected 0); lifecycle 2; re-entry 0; cleanup 0.
- **Expected:** intent written, connection refused, `NotDispatched`, ledger `not_dispatched_proven`, case `blocked` with `action_not_dispatched`, no second attempt (no infrastructure retry authorized). Later steps and the end-of-run session close also need the tunnel and will fail: the run may end `failed` or `partial`, and that is reported as it is. If you never continue, the pause times out at 120 s: nothing is sent, same ledger state, case blocked.
- **Which channel remains after the tunnel is terminated:** the tunnel is one `ssh -N -L` process. Every other host command (the scope's cleanup, `status`, `stop`, `apk-info`) opens its own ssh connection (no connection sharing is configured) and talks to adb on the host; none of them uses the tunnel or Appium.
- **Final state, by channel (what is established, what is not):**
  - *App process state:* established by read-only `status` (pids, foreground) over the ssh/adb channel, then `stop` and `status` again. Established only if the host link answers; if it does not, "not verified" is recorded and nothing else is done.
  - *App screen:* **not established by default.** The only screen channel is Appium, which is unavailable after the tunnel kill. The case result says whether the tap arrived only by the ledger (not sent), not by the screen. An independent screen read would need a new read-only `observe` capture in a new engine session, which opens a new tunnel and Appium session under the device lock; it is NOT included and would need your explicit authorization as an optional item X1 (before `stop`); if not authorized, the screen is reported "not observed".
  - *Local resources:* `qa cleanup-plan --run-dir RUN` (read-only) shows no live runner and no live tunnel; the tunnel was signalled and its end verified by identity.
  - *Remote resources (Appium server, forward):* removed by the run's own scope cleanup over ssh (marker-based reap, exact forward line); confirmed from the scope's cleanup events and by `status`. If those events are missing, remote resources are reported "not verified"; they would then be removed only by T1's ownership-checked takeover.
  - *Lock release:* confirmed by the scope's release event; independently, the next lifecycle command's lock acquisition is reported as plain `ACQUIRED`, not `ACQUIRED_AFTER_STALE`.
- **Independent cleanup channel and authorization:** the same ssh/adb channel used for `stop`, under the authorized `stop:me.fixture.holdlab` token. No other cleanup channel is used and no process is killed by hand.
- **Abort:** the identity check refuses the signal (nothing is signalled; the pause times out), a second fault, an unlisted action. **Limit:** proves the refused-connection path on this topology only; resets, truncated replies and timeouts are tested offline against real local sockets, not live.

### L3 hard termination of the runner after the intent
- **Purpose:** a crash during dispatch is never "not attempted"; the unresolved intent is reported; local cleanup verifies identity.
- **Fault `F-L3`:** as F-L2 but stage `after_intent`, permitted signals exactly `[{"role":"runner","signal":"KILL"}]`.
- **Order:** preflight -> launch -> `qa run --fault-authorization F-L3 ...` -> pause after the intent is on disk -> `qa fault-signal --role runner --signal KILL` (the `qa run` process; identity verified) -> no `continue` file -> read-only `qa recovery-report` and `qa cleanup-plan` -> (only if you approve it) `qa cleanup-run --run-dir RUN --execute` (local resources only) -> read-only `status`. The app is NOT stopped here: the run did not end normally; the stop belongs to T1.
- **Permitted operations:** launch, the tap intent (expected unresolved), one KILL to the runner, read-only commands, optionally one `cleanup-run --execute` (local only).
- **Budgets:** runs 1; fault activations 1; signals 1; device actions attempted 1 (unknown); lifecycle 1 (launch); re-entry 0; cleanup 1 optional (local).
- **Expected:** ledger has the intent and no outcome; the report lists the key under unresolved intents; the manifest is unfinished. The orphaned local tunnel is listed as a verified resource by `cleanup-plan`. Nothing resends the tap.
- **Final state, by channel:** *process state:* read-only `status` (the app is expected to still be running); *screen:* not observed (the Appium session died with the runner); *local resources:* `cleanup-plan` before and after the optional execute; *remote resources and lock:* **left in place on purpose** (dead run's Appium server, forward, lock until the 30 s lease expires); they are handled only by T1. A tap that did arrive cannot be told from one that did not without a screen read; that stays unresolved.
- **Abort:** the runner is not killed within the wait (the pause times out and the item is reported not demonstrated). **Limit:** the unresolved key stays unresolved after this item; it feeds L3b and T1.

### L3b cross-run gate (no device contact)
- **Purpose:** an unresolved action of an earlier run is surfaced and blocks the related case under a new authorization; nothing is resumed or replayed.
- **Order:** show `qa unresolved --for-package me.fixture.holdlab --for-serial emulator-5556` -> `qa run` of case `Q1-ea54e4b9752b70ab` (same spec hash) with a NEW single-use authorization with **no** `prior_unresolved` decision, `--engine appium`.
- **Permitted operations:** local file reads and writes only. **No** launch, stop, lock, tunnel, Appium session, device call or remote cleanup; none is authorized in this item.
- **Budgets:** runs 1 (consumes the single-use authorization, a local ledger write); faults 0; signals 0; device actions 0; lifecycle 0; re-entry 0; cleanup 0.
- **Expected:** manifest `device_contact.made: false` and `prior_unresolved` listing the L3 key; case `blocked` with `prior_unresolved_action`; zero steps; no `device/` evidence. The item is not demonstrated if any lock, ssh or device record appears.
- **Final state:** nothing on the device was touched, so nothing is verified or claimed about it.
- **Limit:** shows the block only; the decision paths are offline-tested (R17, R17b).

### T1 ownership-checked takeover (separate authorization)
- **Purpose:** a dead run's leftovers are removed only by an ownership-checked stale takeover; nothing else is touched.
- **Precondition:** L3 was executed and at least 30 s (the lease) have passed; you have seen `cleanup-plan` for L3.
- **Order:** read-only `status` -> `stop --authorize stop:me.fixture.holdlab` (a guarded lifecycle operation that takes the device lock: the lock shows the dead run, the lease is expired, so the runner reaps the dead run's marked processes, removes only its exact forward lines, takes the lock, then stops the app) -> read-only `status`.
- **Permitted operations:** this one `stop`, which includes the takeover; read-only `status`. No kill by hand, no other command.
- **Budgets:** runs 0; faults 0; signals 0; device actions 0; lifecycle 1 (stop); re-entry 0; cleanup 1 (the takeover, by the stop command's own scope).
- **Expected:** the command's recorded scope events contain a `lock_takeover` event naming the L3 run as `stale_run` with result `ACQUIRED_AFTER_STALE`, the reap report, and later a normal release (the runner raises and takes over nothing if the reap is not complete); `pids` empty afterwards; no other process or forward changed (the read-only `status` and the forward list are compared before and after by the operator).
- **Final state, by channel:** process (status), remote resources (scope events), lock (released; the next acquisition is plain `ACQUIRED`); screen not applicable; local resources none. If the takeover is refused (ambiguous owner), nothing is touched and the item reports it.
- **Abort:** the lock names a different run than L3's. **Limit:** one takeover on one topology.

### L4 stall with unknown delivery, late effect and re-entry (`activate_app`)
- **Purpose:** unknown delivery stays unknown whether or not an effect appears; late-effect observation; one verified re-entry step.
- **Precondition:** T1 done (app stopped, lock free).
- **Fault `F-L4`:** as F-L2 but stage `after_intent`, permitted signals exactly `[{"role":"tunnel","signal":"STOP"},{"role":"tunnel","signal":"CONT"}]`.
- **Run authorization `recovery` block:** `reentry`: one route `{"route_id":"activate","case_id":"Q1-ea54e4b9752b70ab","steps":[{"action":"activate_app"}],"expected_family":"13edc2812e5aeb74","max_uses":1}`; `late_effect` default (20 s window, 2 s interval); `action_attempts_after_not_dispatched` 0.
- **Order:** preflight -> launch -> `qa run --fault-authorization F-L4 ...` -> pause after the intent -> `qa fault-signal --role tunnel --signal STOP` -> create `recovery/continue` -> the tap call stalls until the adapter timeout (60 s) -> as soon as the ledger shows `unknown_delivery`, `qa fault-signal --role tunnel --signal CONT` -> late-effect polling -> re-entry route -> end of run -> `stop` -> post `status`.
- **Permitted operations:** launch, stop, the single tap, STOP and CONT to the verified tunnel, read-only late-effect observation, one `activate_app` (application activation: brings the running app to the foreground, taps nothing).
- **Budgets:** runs 1; fault activations 1; signals 2; device actions attempted 1; lifecycle 2; re-entry steps 1 (route uses 1); cleanup 0.
- **Expected (not predictable, classified by the rules):** ledger `unknown_delivery`; late-effect result one of `effect_observed`, `effect_not_observed_in_window`, `indeterminate`, `stopped_invalid`; the tap is never resent; "Tap detected" recorded separately as the independent fact; re-entry outcome `reentry_verified` or its honest alternative (`reentry_not_reached`, `reentry_performed_target_unverified`); the case stays blocked. The held request may reach Appium after CONT: this is the late effect and is why the result is non-deterministic.
- **Final state, by channel:** screen from the run's observations only (if the link recovered; otherwise "not observed"); process state by `status`; local resources: tunnel resumed and then ended by the run; remote resources and lock by the scope's cleanup events; app stopped by `stop`.
- **Abort:** the tunnel is not recovered after CONT within the run's bounds (reported, not retried). **Limit:** a null late-effect result is reported, not repeated; one engine and one fixture.

### E1 family exploration, real app (wdiodemoapp)
- **Purpose:** the graph explorer path records intents, outcomes, decisions and counters (`actions_by_kind` equals the ledger).
- **App/build:** `com.wdiodemoapp` 2.2.0 (21), APK sha256 `fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d`.
- **Order:** preflight (stopped) -> `launch:com.wdiodemoapp` -> `explore --strategy family --max-actions 15` -> `stop:com.wdiodemoapp` -> post `status`.
- **Budgets:** runs 1; faults 0; signals 0; device actions at most 15; lifecycle 2; re-entry 0; cleanup 0. Exploration authorization: an owner instruction with this budget (the exact command is prepared and shown to you before use; exploration has no QA authorization file).
- **Expected:** every action has one intent and one outcome; no key has two intents; `position_lost` decisions appear for restores if they occur; counters equal ledger counts; no persistent change is authorized or expected beyond what Phase 4 exploration did.
- **Final state:** app stopped (verified); screen not applicable after stop. **Limit:** a real app, no fault; a stop of the app mid-run (the unresolved Phase 15 intermittent stop is not specific to wdiodemoapp) is reported, not retried.

### E2 v1 exploration, fixture (HoldLab)
- **Purpose:** the other supported exploration path (v1) does the same.
- **Order:** preflight (stopped; T1 or L4's stop done) -> launch -> `explore --strategy v1 --max-actions 6` -> stop -> post `status`.
- **Budgets:** runs 1; faults 0; signals 0; device actions at most 6; lifecycle 2; re-entry 0; cleanup 0.
- **Expected/final:** as E1; HoldLab has no persistent state. Long-press is not part of exploration, so no long-press is expected.

### M1 / M2 / M3 multi-app QA, one run per app, no fault, navigation only
Distinct apps, distinct results; no app is required to exercise every feature. Common: order preflight -> launch -> `qa run` -> stop -> post `status`; runs 1; faults 0; signals 0; device actions 1; lifecycle 2; re-entry 0; cleanup 0; effects none (`persistent_state_change` false); `recovery` block absent (defaults).
- **M1 Now in Android** (`com.google.samples.apps.nowinandroid.demo.debug` 0.1.2 (8), APK `5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004`): case `Q1-1733ca355ac07578` (N1, tap a bottom-bar tab), case sha256 `ccd464744a95997384dda1458035c354e7420080e45f7c62adb4ff8837f47ca7`, spec sha256 `54ed285311fbde069ad19d9147eb00fe946a94c6f17060d47689b4afc4d809ac` (the corrected revision of 2026-12-04; an earlier revision `de85df67db22f79a61e55cbba6148a261373499c7016e49465392e4e88524ea0` exists and is not used). Expected: pass as before; a stop of the app (D3, unresolved) is reported, not retried.
- **M2 wdiodemoapp** (build as in E1): case `Q1-ad3b52fea9f021a1` (W1, tap "Forms"), case sha256 `498bd92a42e4bcdcfa905e532314a7735f6fd94a89410147f479e287fbfd688f`, spec sha256 `9b834db80fbcccb68c7dc0396d5e5f6b5fa2d08e14dd7e14b6e5b05015bd5e28` (revision of 2026-12-04). Expected: pass as before.
- **M3 AuthLab** (`me.fixture.authlab` 1.0 (1), APK `6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996`): case `Q1-e44d627e091599fe` (A1, tap "Sign up" to open the registration screen; no typing, no account, no cleanup), case sha256 `90540fc4fdb83432a6db32f66c090362acfda99313875357b2dc13b57cf00c2e`, spec sha256 `5229016cc78f93f40b8315d8db3b5708bbe76c049ec4a75743ef17249c835f3d`. The registration screen is left open and the app is stopped; nothing is entered, so no state is created. Expected: pass as before.
- For all three, the approval records of 2026-12-03/04 are in `runs/dev/phase15-live-20261203/approvals/` and `runs/dev/phase15-live2-20261204/approvals/`; the authorization preparation checks that each approval names exactly the case sha256 above.
- **Final state, by channel:** process by `status`; screen not applicable after stop; local and remote resources by the scope's cleanup events.

## 6. Scope decisions requested (capabilities proposed to stay offline-only)
- **SD 1 Observation retries and read budgets:** offline-only (R1a, R4, R5a, R5c, R12b, R14). Reason: no listed fault makes a read fail; a new fault kind would be needed.
- **SD 2 Re-entry steps `back` and `launch`:** offline-only (R1b, R8a, R8b). Reason: `back` is only safe where a screen is known to stay inside the app, which needs a dedicated case; `launch` needs a new guarded token and a state where it matters. `activate_app` is demonstrated in L4.
- **SD 3 Stale selector detection, crash detection, unexpected dialogs:** offline-only (R9a-R9c, R15). Reason: each needs an app that changes its controls, crashes or shows a dialog; none of the three approved apps does so without a new case or a destructive step. See section 9 for what a cheaper live check would and would NOT establish.
- **SD 4 Agent-led integration:** offline-only (R12b, agent suite). Reason: a live session needs the model to choose actions; if you want it, one short session on HoldLab (look, one tap, stop; runs 1, actions 1, lifecycle 2) can be added.
Each is yours to decide: keep offline-only, or add the named live item. None is treated as demonstrated.

## 7. ScrollLab status (corrected)
Phase 15 records: `PHASE15_SCOPE.md` section 13.2 is the early result (area-origin `scrollGesture`: delivered, no movement); section 18.2 found the cause; the default became the element-origin form; section 20.3 records **pass** on ScrollLab ScrollView and ListView (movement and target found, 5 gestures each), and NIA Interests passed. My earlier sentence ("scrolling has the open no-movement defect") quoted section 13.2 and ignored the later sections: it was a stale reading of historical evidence, not a new defect and not a regression (no scroll was run under Phase 16 code). The historical text is preserved unchanged. ScrollLab is not used in this package; a Phase 16 scroll regression run is not proposed because no Phase 16 code changed the scroll path.

## 8. Totals (computed from the items above)
| Item | Runs | Fault activations | Signals | Device actions | Lifecycle ops | Re-entry steps | Cleanup ops | Device contact |
|---|---|---|---|---|---|---|---|---|
| L1 | 1 | 0 | 0 | 3 | 2 | 0 | 0 | yes |
| L2 | 1 | 1 | 1 | 1 attempted | 2 | 0 | 0 | yes |
| L3 | 1 | 1 | 1 | 1 attempted | 1 | 0 | 1 optional (local) | yes |
| L3b | 1 | 0 | 0 | 0 | 0 | 0 | 0 | **no** |
| T1 | 0 | 0 | 0 | 0 | 1 | 0 | 1 (takeover) | yes |
| L4 | 1 | 1 | 2 | 1 attempted | 2 | 1 | 0 | yes |
| E1 | 1 | 0 | 0 | up to 15 | 2 | 0 | 0 | yes |
| E2 | 1 | 0 | 0 | up to 6 | 2 | 0 | 0 | yes |
| M1 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | yes |
| M2 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | yes |
| M3 | 1 | 0 | 0 | 1 | 2 | 0 | 0 | yes |
| **Total** | **10** (9 with device contact) | **3** | **4** | **9 fixed + up to 21 explorer** | **18** | **1** | **2** (1 optional) | |

Optional items not counted above: X1 (read-only screen capture after L2, 1 run of `observe`, 1 engine session) and SD 4 (agent-led session: 1 run, 1 action, 2 lifecycle).
Order: L1, L2, L3, L3b, T1, L4, E2, E1, M1, M2, M3. Required for coverage: all of the above. You may approve a subset: the coverage map says which requirement then falls back to SD (offline-only).

## 9. Decisions needed
1. Approve, change or drop each item by its contents above. 2. Scope decisions SD 1-4. 3. For L3: allow the optional local `cleanup-run --execute`. 4. Optional X1. 5. After approval: real expiry times for fault authorizations, the fixture policy copy, single-use run authorizations (case approval records are checked against the hashes above, not re-created), and the exploration command lines.

## 10. Open items, kept apart
- *External inputs:* your approvals and authorizations; fixture and app installation state is re-read at the preflight, not assumed.
- *Implementation gaps:* no Phase 16 guarantee has been shown live; `app_state` is Appium-only and never run live; the early gate-only path was tested against a stubbed scope, not a live host.
- *Historical limitations (unchanged):* connection-reset cause unestablished; intermittent NIA stop unresolved.
- *Not defects:* `.lock` files in `recovery/`; the delivery ledger is per run by design.

## 9. Correction of validation descriptions (2026-12-16): each check and the exact capability it establishes
Two descriptions I used earlier were too strong. A check is named only for what it can show.

| Proposed check | Establishes | Does NOT establish |
|---|---|---|
| Absent-control test (a case whose step names a control that is not on the screen, the `missing_trigger` twin) | A binding with no matching control **blocks** the case; nothing is substituted; the step is never sent (`not attempted`) | Stale-selector detection. "Stale" means a control that **was bound earlier in this run and has since disappeared or changed**. An absent control was never seen, so it cannot be stale. Not ambiguity detection either |
| Stale-selector check (needs a NEW reviewed case on HoldLab: bind a control that exists, act so it disappears, e.g. the panel option after Back, then act on it again) | Stale detection, no healing | Not part of any approved item; needs a new case and your approval |
| Read-only app-state query (`app_state`: `queryAppState` running/stopped/background) | That the read-only query distinguishes those states on this engine, once, in a stated situation | Crash detection. A running or stopped answer does not say **why** the process is not running (stop, crash, kill) and does not detect a death that happens during a run |
| Crash detection | Needs the process to die **during** a run and ME to classify it (process death during an observation or after dispatch, with the delivery status of the action in flight). The L3 KILL fault kills the runner, not the app, so it does not test this | Would need a new fault kind (app-process kill by the fixture) and a new authorization; offline-only (R9b, R15) until you decide |
| Unexpected dialog classification | Needs a screen that shows a dialog the case did not expect | None of the three apps shows one without a new case; offline-only (R9c) |
| Stall (L4 timing record; the 13/21/51/101 s observations seen in L1 are a real example) | That a slow read is **recorded and classified as stalled** (`stall_suspected`) | Not a root cause, not a crash |
| Link-readiness check (section 10) | A read-only description of the host link now | Not a cause of any earlier failure |

SD 3 therefore stays offline-only; a live stale-selector check and a live crash check are separate proposals that each need a new case or fault kind.

## 10. Bounded link-readiness check (proposal only; nothing in this section has been run)
Why: the L1 run met a flaky link. Existing evidence (`runs/dev/phase16-live1-20261216/`): ping loss 20-100% and round trips up to about 3 s; one `Connection reset by peer` on the long-press; engine observations of 13.1, 21.0, 51.1 and 101.2 s; four stop attempts with ssh connect timeouts and mid-command disconnects; heartbeat errors. **These are observations of link health. The cause of the connection reset is NOT established** (link, tunnel, Appium server or device could each produce it); intermittent loss may explain slow reads but was not shown to cause the reset.

Proposed read-only probes, run only after you approve them, all against the one host and the one serial, no lock, no state change, each in a new evidence directory (owner-only):
1. `ping -c 20 -i 0.5 <host>`: loss and round-trip distribution (about 10 s). Healthy: 0% loss and p95 under 300 ms. This is the existing `waithealthy.sh` rule, but over 20 samples instead of 3.
2. Five `ssh ... true` round trips, 10 s limit each: all five succeed, each under 5 s.
3. One read-only `adb get-state` and one `status` through the usual route, each under 30 s.
Gate: all three healthy, **twice, 5 minutes apart**, before any batch. A healthy gate is evidence the link was healthy then; it does not predict the batch.
Abort criteria (during probes): any ssh failure, any ping loss above 5%, any round trip above 1 s at p95, any read above 30 s. Abort criteria (during a batch, per item): a stall_suspected observation, any ssh disconnect, a `Connection reset`, or any step ending `unknown_delivery`: stop the item, perform no retry, record it, report to you. No automatic wait-and-retry loop is part of the proposal (an unattended wait loop would itself be a retry policy).

## 11. Revised next-stage proposal (2026-12-16, after the lifecycle protection; proposal only, nothing authorized)
**What changed since sections 1-10.** (a) Mutating lifecycle steps now follow the same discipline as QA actions (durable intent, delivered / proven-not-dispatched / unknown, no automatic replay, an owner-only replay token). (b) The owner recorded a reviewed decision for L1's long-press (`runs/dev/phase16-live1-20261216/decisions/L1-reviewed-accept.json`, bound to that run and key only). (c) Earlier unresolved actions of a package and device now relate to every QA case, exploration and agent session of it, whatever the case id, revision, runs directory or mode; so a new case revision is NOT a way around history. (d) One allowance cannot be spent twice through an amended copy (grant identity); the original L3b file is refused.

**Readiness gate (first).** The owner-authorized assessment gave round 1 NOT healthy (ping loss 0 percent but round trips p50 1066 ms, p95 2661 ms; ssh, adb and status fine) and round 2 healthy (p50 25 ms, p95 74 ms). Overall **not_ready**. Nothing live is proposed until the owner authorizes a new assessment (no automatic repeat) and two rounds, five minutes apart, are both healthy.

**Stage 2a (one item): L2** (tunnel TERM fault). Needs a new run authorization whose `recovery.prior_unresolved` carries the L1 entry (the case is HoldLab's, effect class unknown, so only `reviewed_accept` resolves it) and a fault authorization. Lifecycle: launch 1, stop 1, replay tokens 0. Stop after L2 and report; if L2 itself leaves an `unknown_delivery`, L3 and T1 stay blocked until the owner decides (never silently accepted).
**Stage 2b: L3 (runner KILL) then T1** only after 2a is reported and the owner confirms; L3 intentionally leaves a dead run with an unresolved intent, T1 depends on its verified leftovers. L3b is consumed (its allowance and its grant are spent); it is not repeated.
**Stage 3: E2, E1, M1, M2, M3.** E2 (HoldLab exploration) is gated by L1's record: it needs `--prior-unresolved-decisions` with the owner's L1 entry (and any later one the owner decides). E1 and M1-M3 are other packages and are unaffected by HoldLab's history.
**Allowances (maximums, not requirements):** L2 run 1, fault 1, TERM 1; L3 run 1, fault 1, KILL 1, cleanup execute 1; T1 stop 1; lifecycle: one launch and one stop per item, replay tokens 0 (a replay needs its own owner instruction naming the earlier run).
**Abort rules (per item):** link health abort criteria of section 10; any unknown delivery, disconnect, reset or stall: stop the item, no retry, report. A stop whose delivery is unknown is never repeated by me; I read the state (read-only) and ask.
