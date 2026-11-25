# Graph exploration (Phase 4, `explore --strategy family`)

The default strategy of `explore`. It builds a state graph of **screen families** with the Phase 3 comparison model, scrolls containers to find off-screen controls and reports coverage honestly. The Phase 1 core stays available as `--strategy v1`. For running and reporting an exploration see [exploration.md](exploration.md); for comparison classes see [state-discovery.md](state-discovery.md); for files see [evidence-and-recovery.md](evidence-and-recovery.md).

## Options (`python3 -B "$SKILL_DIR/scripts/me.py" explore --package <pkg> --authorized ...`)
| Option | Meaning |
|---|---|
| `--strategy family\|v1` | family (default) or the Phase 1 core |
| `--no-auto-scroll` | do not scroll; off-screen controls are then not discovered and the run is partial |
| `--scroll-stall-k K` | stop a container after K effective gestures without a new element (default 3; a heuristic) |
| `--scroll-gesture-limit N` | optional cap on gestures per container; unset by default |
| `--variant-sample N` | representative content-variant examples kept per family (default 20) |
| `--variant-digest-limit N` | exact variant count limit per family (default 1000; a lower bound beyond it) |
| `--policy-file FILE` | target-specific exclusion policy (JSON with `deny_pattern`); added to the default policy, never weakens it |
| `--input-policy FILE` | opt-in text input: allow-list of identified fields with synthetic values; typing is off without it |
| `--max-retries N` | bounded retries of positioning failures (default 1); a sent action is never repeated |
| `--no-back-actions` | do not offer BACK as a candidate action in each non-root screen |
| `--resume RUN_DIR` | continue the pending frontier of an interrupted or failed run (new run directory) |
| `--engine appium\|maestro\|mobilemcp\|simulated` | UI engine; Maestro and Mobile MCP use the installed engines through the same exclusive device session (see Engines) |
Depth, action, state and total-time caps stay unset by default. `compare-graphs RUN RUN...` compares families, edges and coverage of runs; `compare-engines RUN RUN...` compares runs of different engines on one target (read-only; no device, host or configuration).

## Identity
- **Screen family** = package, activity, window kind, observed keyboard, element structure and the digit-masked labels of the controls outside scroll containers. Counters and clocks give content **variants** of one family, never new branches. A structural change or a new tappable label is a new family and is explored.
- **Action identity**: a control outside a scroll container is class + resource id + ordinal, so a label such as "Inbox (3)" is one action. A row inside a container is class + resource id + digit-masked label; rows sharing a label (or differing only by digits) fall back to their position in the viewport, so identical "Edit" rows are different actions. Rows that look identical and are never visible together are merged (limit).
- **Unknown or qualified comparisons** (missing window kind, activity or keyboard) are recorded in `qualified_merges` or `uncertain_families`, never merged silently; a family is keyed by a stable digest, so they cannot create endless branches.

## Scrolling and coverage
Each container is scrolled to its start, probed vertically then horizontally, and scanned forward. Every gesture is a line in `actions/scroll.jsonl`. Stop reasons per container (`coverage` in `traversal.json` and in each state):
| Stop | Meaning | Resolved |
|---|---|---|
| `engine_end` | the engine reported no more content | yes |
| `static` | no gesture changed the items on either axis | yes (recorded) |
| `repeated_viewport` | a gesture changed nothing and the engine did not confirm the end | **no** |
| `stalled_discovery` | K effective gestures revealed no new element (heuristic) | **no** |
| `gesture_limit` | the operator's cap was reached | **no** |
| `failure` | a gesture failed | **no** |
Unresolved coverage makes the run `partial` (exit 3, `completeness: partial`) even when the graph is exhausted. Nested containers are scanned only at the outer container's start position and recorded as unresolved. An off-screen tap first restores the recorded viewport (rewind, then the same number of gestures) and verifies the target key before tapping; if it is absent the action fails with `viewport_verify_failed` and nothing is tapped.

**Rows that share a label.** A row whose label occurs once in the whole scan is identified by its label. Rows that share a label across viewports are identified by position: when the scroll distance between viewports is known (anchors) rows at the same absolute position are the same row and rows at different positions are different rows, even if never visible together. When the distance is unknown the rows cannot be told apart reliably: every occurrence is kept as its own candidate and the coverage is `identity_ambiguous` (unresolved), so the run is partial instead of claiming all rows were explored.
**Scroll axis.** A gesture that moves the container's own bounds (a drawer, pager or header) is not a scroll of its content: stop `ambiguous_motion`, unresolved.

## Changing content
Per family the run keeps an exact set of content digests up to `--variant-digest-limit` (a disclosed lower bound beyond it), the first and last changed values and a reservoir sample of `--variant-sample` examples; `discarded_samples` is reported. A tap that only changes content is `no_change` with a `local content effect` reason.

## Action types
Per screen the action table lists every candidate: `tap` (controls, menu items, scroll-revealed rows), `input` (text, opt-in), `back` (BACK from each non-root screen; it records where BACK leads) and the scroll gestures of discovery. Each entry has a status: `pending`, `done`, `failed`, `skipped`, `blocked`, `in_flight`, `unknown_delivery`, with attempts, outcome and effect (`navigation`, `local_content`, `input`, `none`, `left_app`).

## Text input (opt-in)
Typing happens only with `--input-policy FILE` (JSON: `enabled`, `fields[]` with `resource_id` and/or `label` regex, a synthetic `value` matching `ME-...`, and a note). A field is typed into only when exactly one rule identifies it and neither its label nor its id looks sensitive (password, PIN, OTP, card, account, e-mail, phone, login, search, message...); password fields and rules that would override a sensitive label are refused. Nothing is submitted: no Enter, no newline, and submit-like controls stay skipped. Typing inside a dialog is refused. Each attempt records the field identity, the rule, the value, the observed field text (`typed_ok`) and whether BACK hid the keyboard (`inputs` in `traversal.json` and `memory.json`, `input` on the action line). Authentication, credentials, accounts, messages and purchases are never entered.

## Report classes
`result_class` in the summary, `traversal.json` and the CLI output: `complete_no_unresolved` (the eligible traversal finished and nothing is unresolved), `partial_unresolved_or_blocked` (it finished but scroll coverage is unresolved, a dialog or permission frontier is blocked or an action needs review: exit 3, status `partial`) and `incomplete_stopped` (the run stopped before finishing: budget, interruption, failure). `eligible_traversal_finished` says whether the traversal itself finished.

## Dialogs
A dialog or sheet is understood only when its text and buttons are clearly non-consequential and local: buttons such as OK, Cancel, Close or Dismiss are then operated. A dialog whose text suggests a consequential choice (delete, confirm, "cannot be undone", allow...), that contains a text field, or that offers no understood action is **blocked**: recorded in `blocked_frontiers` with its reason, its buttons skipped, left with BACK, and the run reported partial. System permission dialogs are never operated. A target-specific exception can allow one exact dismissal label through the policy file (`dialog_actions`: an anchored plain label such as `^Close sheet$`, optional `window_kinds`, and the policy's `target` must equal the package); broad or unanchored entries are refused and the generic list is unchanged.

## Recovery, overlays, permissions
BACK, activation and path replay (taps and recorded gestures) restore a family; verification compares families, not content. A dialog or sheet is a state of its own (window kind in the family). A window of another package (permission dialog, system UI) is never operated: outcome `left_app`, listed in `blocked_frontiers` (with `permission_dialog: true` for the permission controller); permissions are never granted or denied. Recovery that fails ends the run `recovery_failed` with all partial evidence; interruption keeps the in-flight record.

## Exploration memory and resumption
`memory.json` (`me.memory/1`, rewritten after every action) holds visited states, each state's action table, the DFS stack, edges, counters (attempts, backtracks, restores, retries, gestures), the frontier (pending, `unknown_delivery`, blocked), inputs, unresolved coverage and the termination. `traversal.json` adds dead ends, ineffective actions, repeated and parallel transitions, retries and stop reasons. A tap whose delivery is unknown (interrupted or failed after sending) is `unknown delivery` and is never repeated automatically.
`explore --resume RUN_DIR` starts a new run: it loads the memory, validates that the app is at the recorded root screen, replays the verified navigation path to the frontier (every step checked against the recorded family; a path containing typing is not replayed) and continues with the pending actions. Stops with the frontier preserved: `resume_context_mismatch` (root not reachable), `resume_failed` (path not replayable). Limits: only family-strategy runs can be resumed; app-internal state that navigation cannot restore (a typed value, an open form) is not reconstructed; the interrupted run is never modified.

## Recovery
Restores verify the screen family, not the content. From a screen on the recorded path to the target the explorer continues that path (`direct` in the recovery counters) instead of pressing BACK; otherwise it presses BACK and, last, returns to the root and replays. `recovery` in the summary counts restores, BACK presses, replays, app exits and activations; BACK candidate actions are separate (`type: back`).

## Engines
`--engine maestro` and `--engine mobilemcp` run the same reusable DFS through adapters (`engine_maestro.py`, `engine_mobilemcp.py`, MCP over stdio inside the run's device lock; the server is tagged with the run id and reaped by the runner; never two engines at once). Only an allow-list of tools can be called (no install, uninstall, cloud, location, clipboard, URL, log or recording tools). Unsupported or approximated capabilities are listed per run in `engine_capabilities` (for example no end-of-scroll signal, so scroll scans end as `repeated_viewport`, unresolved) and equivalence between engines is never claimed. Maestro sessions are re-opened by ME on a schedule (every 420 s) and once after a lost UiAutomation read: on the emulator image used so far, a zombie shell that Maestro's session leaves makes the emulator's livelock watchdog kill adbd after about 10 minutes, which ends the adb-started Maestro driver ("UiAutomation not connected"); only ME's own session is closed and re-opened (`engine_recycle` events).

## Limits (state them in reports)
A finished graph is not complete application coverage. Scrolling covers detected containers only; drag-and-drop and authentication are not performed and text input happens only under an input policy. A heuristic stop is not proof that nothing lies further. Identical rows never visible together are merged. Unbounded feeds end only through the stall rule or an operator cap. Network activity of the app is not observed or blocked by a deny pattern.

## Anti-Patterns
- Do not call an exhausted graph complete coverage, or a heuristic stop proof of a fully explored list.
- Do not hide unresolved coverage, qualified merges or blocked frontiers when summarizing a run.
- Do not rely on a deny pattern to prevent network traffic or to grant or answer permission dialogs.
- NEVER type outside an input policy, answer a permission dialog or tap a control the target policy excludes.
