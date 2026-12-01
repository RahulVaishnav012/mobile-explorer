# Agent-led interfaces

Exact commands, fields and files for agent-led exploration. Procedure: [agent-exploration.md](agent-exploration.md). All commands print one JSON object; global options (`--runs-dir`, `--config`) go before `agent`.

## Commands

| Command | Purpose | Device action |
|---|---|---|
| `agent start --package P --authorized [--engine appium\|mobilemcp\|maestro (simulated + --scenario NAME: tests only)] [--serial S] [--policy-file F] [--input-policy F] [--deny-pattern R] [--idle-minutes N\|off] [--allow-engines a,b] [--allow-text-only] [--settle-seconds X]` | start the local session service, take the device lock, capture the first screen | none requested |
| `agent look [--run DIR]` | capture now; returns `digest` and writes a viewing image | none |
| `agent capabilities` | actions, parameters, authorization, engine capabilities, other engines | none |
| `agent act --action A [params] --reason R --version V --seen CODE` | validate and perform exactly one action | the one action |
| `agent memory [--brief]` | reload exploration memory | none |
| `agent status` | pid, state, version, idle time left | none |
| `agent renew --idle-minutes N\|off` | renew or disable the idle timeout | none |
| `agent switch-engine --to E --reason R` | switch to an engine authorized with `--allow-engines`; one at a time | closes and opens engine sessions |
| `agent end [--reason R]` | write final evidence, release the device; returns after the service process has exited and the run is finalized (`service_ended`, `manifest_finalized`, `lock_release`) | none |
| `agent resume --run DIR [options of start]` | new session from the saved memory of a previous run | none (observes) |
| `agent audit [--run DIR]` | read-only check of the request and device-call traces | none |

`--run DIR` defaults to the most recent session (`<runs-dir>/agent-current.json`); after `stop` or `end` the service has exited, so pass `--run <run dir>` to `audit` and `memory`-type reads of the files. `agent serve` is internal.

## Actions (`agent act --action ...`)

| Action | Parameters | Notes |
|---|---|---|
| `tap` | `--element E<n>` | one tap; element, screen and safety are re-checked right before it |
| `type` | `--element E<n>` | value from the input-policy rule; nothing submitted |
| `scroll` | `--container C<n> --direction up\|down\|left\|right` | exactly one gesture |
| `back` | | one BACK press; refused while a permission dialog is shown |
| `activate` | | bring the target app to the foreground |
| `restore` | `--to S<nnnn> [--plan-only]` | compound recovery, see below |
| `mark` | `--kind unsupported_action\|out_of_scope\|note [--element E<n>] [--action-name N]` | no device action |
| `stop` | `--evidence S0001,C0007` | ends the exploration; no device action |

Every `act` needs `--reason` (at most 200 characters). Only navigation actions (`tap`, `type`, `scroll`, `back`, `activate`, `restore`) also need `--version` equal to the latest digest and `--seen` with the code read from the banner of that version's image (or `--text-only-reason` when the session allows text-only); `mark` and `stop` need neither. The banner code is 5 characters from `ACDEFGHJKLMNPQRSTUVWXYZ2345679`; the `evidence.view` path is relative to the run directory; `view_note` is `<viewing size> (original <screenshot size>)`.

Not offered: raw coordinates, shell commands, arbitrary engine calls, `--allow-risky`, typing a value the agent chooses, automatic scroll-until-end, answering permission dialogs.

## Digest (`look`, and inside every successful `act`)

`version`, `state_ref` (`S0004` or `none`), `new_state`, `family`, `capture`, `package`, `activity`, `window` {kind, marking, confidence}, `keyboard`, `permission_dialog`, `dialog` {supported, reason, texts}, `elements` [{id `E<n>`, label, class, resource_id, bounds, container, editable, toggle, `verdict`, `scoped_exception` (id or null; only with a policy `control_actions`), `scoped_auth` (flow and field or control, or null; only with a policy `auth_flow`), `tried`}], `texts`, `containers` [{id `C<n>`, bounds, `coverage` {gestures, viewports, resolved, stop, end_reported}}], `frontier_here`, `evidence` {capture, screenshot, hierarchy, view, view_note}, `visited_states`, `idle_remaining_s`. `verdict` is `ok`, `type: rule <id>` or `denied: <reason>`. The code is never in the JSON.

## Result of `act`

`ok`, `verdict` (`performed`, `refused`, `stopped`, `plan_only`, `unsupported`, `unknown_delivery`, `error`), `refusal` {rule, detail}, `outcome` (`new_state`, `known_state`, `no_change`, `left_app`, `input_done`, `input_unverified`, `scrolled`, `no_motion`, `activated`), `effect`, `action_id`, `from_state`, `to_state`, `new_state`, `evidence` {capture, transition}, `frontier`, `digest`. Exit code 0 when `ok`, 3 for refusals and other operational non-successes, 70 for errors, 69 when no session is reachable.

Refusal rules: `reason_required`, `reason_too_long`, `stale_version`, `view_required`, `view_not_confirmed`, `text_only_not_enabled`, `stale_screen`, `stale_target`, `unknown_element`, `unknown_container`, `permission_dialog`, `not_editable`, `use_type`, `input_not_allowed`, `no_candidate`, `bad_direction`, `no_state`, `restore_unavailable`, `evidence_required`, `switch_not_authorized`, plus the safety outcome names of the runtime policy (`skipped_destructive`, `skipped_risky`, `skipped_state_change`, `skipped_input`, `skipped_dialog_unsupported`).

## Restore

A plan-only request leaves the digest version unchanged (reuse `--version` and `--seen` for the executed request); an executed restore returns a new digest. `restore --to S<nnnn> --plan-only` returns `plan` [{kind back|tap, from_state, expect_state, describe}] and does nothing. Without `--plan-only` the steps run one at a time; before each step the screen must be the expected one, the target is found again and the safety policy re-applied, and after it the screen must be the expected one; each step is written to `agent/recovery.jsonl`. It stops on `unexpected_state`, `left_app`, `target_not_found`, `refused` or `unknown_delivery` and returns `executed`, `stopped`, `reached`. Typing is never replayed and a step that needs a scrolled viewport makes the plan unavailable.

## Files of a session (`runs/<run-id>/`)

`agent/session.json`, `agent/requests.jsonl` (every request: client pid, verdict, device calls), `agent/device-calls.jsonl` (every device-affecting engine call with its request id; a call outside a request is refused and logged as a violation), `agent/decisions.jsonl` (step, action, concise reason, validation, outcome, image acknowledgement, evidence), `agent/recovery.jsonl`, `agent/summary.json`, `agent-memory.json` (`me.agent-memory/1`: current state, version, refusals, unsupported frontiers, scroll offsets), `memory.json` (`me.memory/1`, the runtime memory format), `traversal.json`, `states/`, `captures/` (original screenshots and hierarchies), `views/` (viewing JPEGs), `actions/`.

## Memory and result classes

`agent memory` returns current state, counters, visited states with pending counts, frontier (known candidates only), unsupported and blocked frontiers, unresolved coverage, recent decisions. Result classes: `complete_no_unresolved` only when nothing is pending, unresolved, blocked or unsupported; `partial_unresolved_or_blocked` after an agent stop with anything open; `incomplete_stopped` after an idle timeout, client end, interruption, lock loss or failure (resumable).

## agent snapshot (read-only storage snapshot by the owning session)
`me.py agent snapshot [--run DIR] [--label L] [--series S]` asks the session that owns the device lock to take one read-only storage snapshot (the same collector and access paths as `storage-snapshot`: run-as, root, shell; partial or unavailable access is reported in the snapshot) between requested actions. It is not an action: no engine call, no version change, no choice of the next action. The result is written into the session run (`storage/snapshot-<label>.json`, `agent/snapshots.jsonl` with the last completed action, the number of completed actions, times, access used, completeness and the file hash). Verdicts: `performed` (complete), `partial`, `unavailable` (the collector failed; the session stays healthy), `unsupported` (no device scope, for example the simulated engine). Refused while an action is in flight, after the session ended, for a reused label or a malformed label/series. A snapshot of a running application can be inconsistent: the collector's own consistency checks and the reported completeness apply.

Pre-action freshness: before every action the service re-observes the screen (in memory, not stored as a capture) and refuses if the family or the target changed. The action's `capture_check` records `before_capture_age_s` (how old the stored before-capture was when the action started: ordering is not freshness) and `pre_action_observation` (time, whether its fingerprints equal the before-capture's). A snapshot's `association_meaning` states that its position after an action is not causation.

