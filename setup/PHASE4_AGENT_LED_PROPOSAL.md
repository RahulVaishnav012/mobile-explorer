# Proposal: agent-led exploration mode (for owner review)

Status: **APPROVED WITH CORRECTIONS (2026-10-23, DEC-073) and implemented as substage 4b of Phase 4.** This document is the original proposal and is kept unchanged below; the implementation, the owner's corrections, the differences from this proposal and the pilot results are in `runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md` and `setup/PHASE4_SCOPE.md` section 11. Original status line: PROPOSAL ONLY. The existing DFS runtime, its evidence and Phase 4 `IN_PROGRESS` are untouched. Answers the owner's architecture change request of 2026-10-23.

Agent-led exploration does **not** guarantee full application coverage. It changes who chooses the next action (Claude, not the runtime); the reasons a run stops and the coverage it reports stay as honest as in runtime-led mode.

## 1. What exists today (inspected)

- `me.py` is a local process. It reaches the execution host over SSH. Each command is **one process**: `explore` and `observe` open `RunScope.session(serial, engine)` (device lock, 30 s lease renewed by a 5 s heartbeat, cleanup, signal handlers), open the engine, work, then release everything on exit.
- `observe` (Phase 3) runs a short fixed list of steps (capture, scroll, tap, focus, back) in that one process. It is not a decision loop.
- `explore` (`me_dfs.GraphExplorer`, 1126 lines) mixes two things: **mechanisms** (observe, family identity, safety policy `_policy`, dialog assessment, scrolling `_scroll/_scan`, executing and verifying an action `_act`, restore `_restore/_replay/_follow`, memory `_persist/_load_memory`, results `summary/_result_class`) and **choice** (`explore()` picks the next pending action depth-first, decides when to scroll, descend, backtrack and stop).
- Engines implement `UIEngine` (`open, observe, tap, back, activate, screenshot, scroll, window_info, input_text, device_info, close`). Appium, Mobile MCP and Maestro adapters exist; `engine.capabilities` is recorded for the two MCP engines only.
- Consequence: **the current CLI cannot hold a device session between two separate commands.** Calling `observe` once per decision would take the lock, start an engine session and release it every time (slow, and transient screen state would be lost). A persistent session service is the one genuinely new piece of architecture.

## 2. Smallest design

### 2.1 Parts

1. **Session service** `me.py agent start` (new module `me_agent.py`): a local background process that owns the run directory, the device lock and heartbeat, the engine session and the memory. It listens on a Unix socket inside the run directory (mode 0600, no network port). It contains **no selection logic**: it executes exactly one request per call.
2. **Thin client commands** (same `me.py`, prefix `agent`): each is a short process that sends one request to the service and prints one JSON result.
3. **Claude** is the only chooser. It runs the loop by calling the client commands one at a time.

```
Claude --agent look--> service --capture--> evidence + compact digest
Claude --reads screenshot/digest/xml--> chooses ONE action + short reason
Claude --agent act--> service: validate -> execute -> settle -> capture -> compare -> record -> structured result
(repeat; Claude decides scrolling, descending, backtracking, stopping)
```

### 2.2 Client commands

| Command | What it does | Chooses anything? |
|---|---|---|
| `agent start --package P --authorized [--engine E] [--policy-file F] [--input-policy F] [--allow-engines a,b] [--idle-minutes N]` | start the service, take the lock, open the engine, capture the first screen | no |
| `agent look [--image auto\|always\|never]` | capture now; return the state digest (below) | no |
| `agent capabilities` | actions the current engine supports, their parameters, authorization needs, what is unsupported and why; other configured engines and whether switching is authorized | no |
| `agent act --action <name> [params] --reason "<concise reason>"` | validate and perform one action (see 2.3) | no |
| `agent memory [--brief]` | reload exploration memory: current state, visited states, frontier, unsupported frontiers, refusals, last decisions, counters | no |
| `agent switch-engine --to E` | close engine A, open engine B inside the same lock (only if authorized at start) | no, Claude asks |
| `agent end [--reason R]` | finish: write final evidence, release lock, reap | no |
| `agent resume --run DIR` | start a new service from a previous run's memory (after interruption or context loss) | no |

### 2.3 Action vocabulary (initial, minimal)

`tap` (target = an element id from the latest digest), `scroll` (container id + direction), `back`, `type` (field id + a rule id from the input policy; the **value comes from the policy**, Claude cannot invent one), `dismiss` (only a local dismissal allowed by a policy `dialog_actions` exception), `restore` (Claude names a known state id; the service performs the existing verified path restore, it does not pick the target), `observe` (re-capture, no input), `mark` (record a frontier note, for example "skipped: unsupported", "skipped: out of scope"), `stop` (Claude ends the exploration with a reason).

Not offered: raw coordinates, shell commands, arbitrary engine calls, anything outside this list. Missing capabilities are proposed separately (section 9), never added silently during a run.

### 2.4 The digest Claude receives (`agent look`)

Compact JSON, about 0.5-1.5k tokens for a typical screen:
- `state_ref` (`S0004` or `new`), `family`, `version` (a counter; every action must cite the latest version, so stale choices are rejected), package, activity, window kind (with its marking: observed or inferred), keyboard, display.
- `elements`: id (`E7`), class, label, resource id, bounds, container id, flags (clickable, editable, toggle), and the **pre-computed policy verdict** (`allowed`, or `denied` with the rule). Claude sees why something is not offered.
- `containers`: id, bounds, axes seen, scroll coverage so far for this state, whether the engine can report the end of the scroll.
- `frontier_here`: actions of this state already tried (with outcomes) and untried.
- `evidence`: relative paths and stable ids (`C0012` capture, `screenshots/…png`, `hierarchy/…xml`).

### 2.5 The result Claude receives (`agent act`)

`{ok, verdict: performed | refused | failed | unknown_delivery, refusal: {rule, detail} (when refused), outcome: new_state | known_state | no_change | local_content | left_app | blocked_dialog, from_state, to_state, version, evidence: {capture, screenshot, hierarchy, transition}, frontier_delta, counters, elapsed_s}`. A refusal returns the rule id and changes nothing on the device.

### 2.6 Safety stays in the execution layer

The same code that guards the runtime-led mode validates every `act`: deny patterns and policy files, destructive-action exclusions, settings toggles, external destinations, input allow-list, dialog assessment, permission dialogs never operated, `--allow-risky` not available in agent mode, exact-match authorization from `agent start`. The `reason` text is stored and never read by validation, so reasoning cannot bypass a rule. Repeated attempts at a refused action are counted and shown in memory. Bounded command timeouts and retries (positioning only; a sent action is never resent) are unchanged.

## 3. Reusable modules

| Reuse as is | Reuse after extraction | New |
|---|---|---|
| `me_runner` (lock, lease, heartbeat, reap, cancellation), `me_run` (run dir, manifest), `me_capture` (Recorder), `me_state` (snapshot, fingerprints, scroll_motion), `me_input` (InputPolicy), `me_graph` (compare-graphs, compare-engines), `me_config`, the three engines and adapters, `me_sim` (offline tests) | From `me_dfs.GraphExplorer`: `_snap/_look`, `_family/_resolve`, `_keys` (identity), `_policy`, `_dialog_assess/_dialog_safe`, `_scroll/_scan/_collect_rows` (scroll mechanics, called when Claude asks for a scroll), `_act` verify/outcome part, `_restore/_replay/_follow`, `_persist/_load_memory`, `_result_class`. Move into a mechanism class (`me_mech.py`) used by both modes. **Runtime-led behaviour must stay byte-for-byte identical in results**, proven by the existing offline suites and graph comparison | `me_agent.py` (service, request handling, decisions log), `agent` subcommands in `me.py`, `reference/agent-exploration.md`, `reference/agent-interfaces.md`, tests |

## 4. How Claude sees images and layouts

Claude opens `screenshots/<state>.png` with its file-read tool, which presents images to the model, and reads the digest from the command output. Raw `hierarchy/*.xml` (about 30-40 KB) is **not** pushed into context; Claude reads or greps it only when the digest is insufficient. `--image auto` returns the screenshot path only when the state is new, ambiguous, a dialog or after a refusal; `never` for cheap text-only steps; `always` on request. The service writes a downscaled JPEG next to the PNG (Pillow is available locally) to reduce image tokens; the full PNG remains the evidence.

## 5. Do the existing engine tools support this?

| Need | Appium | Mobile MCP | Maestro |
|---|---|---|---|
| tap, back, scroll, type | yes | yes | yes |
| screenshot + hierarchy | yes | yes (flat list) | yes |
| window kind | inferred from the hierarchy | not provided | not provided |
| scroll-end signal | yes | no | no |
| per-call cost | low once a session exists | low once the server runs | high (a flow per action) |
| keeps a session between decisions | needs the service | needs the service (stdio server stays up) | needs the service |

So all three can be driven action by action, but only through a persistent session. Agent-led mode on Mobile MCP and Maestro inherits their blind spots (blocked sheet, unknown scroll end) and must report them as such.

## 6. Sessions, locking and recovery between decisions

- The service holds the device lock and renews the heartbeat while Claude thinks. If the service dies, the lease (30 s) expires and the existing stale-owner logic cleans up.
- **Idle limit:** if no client call arrives for `--idle-minutes` (proposed default 20), the service saves memory, closes the engine and releases the lock, so a forgotten session cannot hold the emulator. This is a cleanup limit, not an exploration cap; depth, actions, states and exploration time stay uncapped by default.
- **Cancellation:** `agent end`, SIGINT or SIGTERM finalise partial evidence (traversal summary with result class, memory) and release the lock.
- **Memory:** an atomic `agent-memory.json` is rewritten after every action (visited states with families, per-state action tables, frontier, unsupported-action frontiers, refusals, recovery counters) and `decisions.jsonl` is append-only. After context loss or interruption, Claude runs `agent memory --brief` (or `agent resume`), which re-validates the device is in the expected app and tells Claude where it is. If the position differs, Claude asks for `restore <state>`; the service performs the verified path restore or reports that it cannot.
- **Decision record** (no private chain-of-thought): `{step, t, state_before, action, params, reason (<= 200 chars), validation, result, state_after, evidence refs}`.
- Engine switch happens inside the same lock, one engine at a time, only for engines listed in `--allow-engines`.

## 7. Capability discovery and unsupported actions

`agent capabilities` returns, per action: supported yes/no, parameters, authorization requirement, and a reason when unsupported (for example "Mobile MCP: no scroll-end signal; scrolling is allowed but its end stays unknown"). The Appium adapter gets a `capabilities` dict like the MCP adapters.

When an action is unsupported: Claude checks `capabilities` for other configured engines; `switch-engine` is accepted only if the engine is authorized, supports the action and the device is idle in this session. Otherwise Claude calls `mark` with `unsupported_action`: the service records an unsupported-action frontier (state, element, action, evidence), Claude continues with independent branches, and the final report counts it as unresolved coverage (result class `partial_unresolved_or_blocked`).

## 8. Speed, context and cost (estimates, to be measured in the pilot)

- Runtime-led, measured: Appium on wdiodemoapp took about 965 s for 37 actions (about 26 s per action, including restores and scroll probes), with no model cost.
- Agent-led, estimated: engine work per decision about 5-12 s (settle, capture, compare) plus one model turn (about 5-20 s). Roughly **15-35 s per decision**. A 6-screen app might need 40-100 decisions, so **about 15-60 minutes**, longer than the runtime-led run, because every step waits on a model turn.
- Context: about 1-2k tokens per decision with image-on-demand, plus about 1.5-3k per image actually viewed. Roughly **100-400k tokens per exploration**. Long sessions will cross context limits, which is why memory reload is a requirement, not an extra.
- Benefit to trade against: judgement (skip pointless branches, recognise a login wall, follow meaningful flows, stop for a reason). Costs: time, tokens, run-to-run variability.

## 9. Changes to SKILL.md, references and roadmap

**Progressive loading (requirement).** `SKILL.md` stays the entry point and routing guide and stays concise (target ≤ 100 lines). Changes: description gains "agent-led exploration"; one routing row ("Explore with Claude choosing each step → `reference/agent-exploration.md`, then `reference/agent-interfaces.md` only for command schemas"); a 3-line mode choice (runtime-led = `explore`, agent-led = `agent`); anti-patterns. New references: `agent-exploration.md` (loop procedure, how to read the digest, decision and stop rules, reasons, memory reload, reporting) and `agent-interfaces.md` (command schemas, capability discovery, result and error formats). `INDEX.md` gets the rows. Load order: SKILL.md → agent-exploration.md → on demand: agent-interfaces.md (schemas), state-discovery.md (comparing states), evidence-and-recovery.md (evidence layout), lifecycle.md only when a lifecycle task arises. Claude never loads all references at start; a test pins that SKILL.md links rather than inlines them.

New anti-patterns: never write a script or loop that calls `act` repeatedly or picks actions (that would be an autonomous loop mislabelled agent-led); never describe a runtime-led run as agent-led; never request an action outside the vocabulary; never claim full coverage.

**Roadmap (new Phase 4b, proposed acceptance criteria):**
- AG-1 one `act` = one validated action; no selection logic in `me_agent.py` (static test).
- AG-2 every refusal rule enforced identically to runtime-led mode; reason text cannot change a verdict.
- AG-3 capability discovery matches engine behaviour; unsupported action yields a frontier, not a failure.
- AG-4 memory reload after kill reproduces state, frontier and counters; stale ids rejected.
- AG-5 lock held between decisions, released on end, idle limit, SIGTERM and crash (lease).
- AG-6 decisions logged with concise reasons and evidence refs; no chain-of-thought.
- AG-7 runtime-led suites and results unchanged.
- AG-8 live pilot on the fixture and on wdiodemoapp with a fair comparison (section 10); no full-coverage claim.

## 10. Fair comparison of agent-led and runtime-led

Same target and policy files, same engine (Appium first), same starting state (restart before each run), same safety rules, no caps, same evidence format. At least three runs per mode on wdiodemoapp and one to three on the fixture (the fixture has known ground truth: 3 states). Metrics, reported separately and not merged into one score: states and transitions found (`compare-graphs`, matching by label signature), actions attempted, frontier left and why, unresolved and blocked coverage, refusals, recovery counts, wall-clock time, decisions and tokens, stop reason. Treat the union of both modes as a reference set, **not** ground truth. Expect agent-led variance; report it. Differences caused by deliberate choices (skipped branches) are listed as such, not as failures.

## 11. Proposed implementation plan

1. Extract mechanisms from `GraphExplorer` into `me_mech.py` without behaviour change; prove with the full offline suites and an identical graph on the simulator (runtime-led regression gate).
2. `me_agent.py`: service (socket, request loop, idle limit, signals), request validation, memory and decisions log, capability discovery; Appium `capabilities`.
3. `me.py agent …` subcommands, `--allow-engines`, `switch-engine`.
4. `SKILL.md`, two new references, `INDEX.md`, roadmap and traceability.
5. Offline tests on `me_sim` (see 12), then CommunityTools linter and format audit.
6. Live pilot after the owner approves: fixture first (one session), then wdiodemoapp (one session), then the comparison runs. One engine on the device at a time.

## 12. Proposed validation plan

Offline: one-action-per-call; stale `version` rejected; each safety rule refuses even with a persuasive reason; permission dialog never operated; input value taken only from policy; unsupported action produces a frontier; engine switch only if authorized and never concurrent; memory reload after a killed service; lock release on end, idle, SIGTERM; no-autonomy static test (the module has no loop that chooses and acts); progressive-loading test (SKILL.md ≤ 100 lines, references linked not inlined); all existing suites (Phase 1 30, Phase 2 23, Phase 3 15 and 11, Phase 4 15, 12, 5, 7) still pass. Live (after approval): pilot on the fixture and wdiodemoapp, interruption and resume, one comparison set. Evidence in a clearly named Phase 4b development directory with README and RESULTS_SUMMARY.md, separate from application results.

## 13. Missing reusable capabilities to propose separately (not added during exploration)

Coordinate taps and long-press; wait-for-element; region screenshot; typed text without a policy rule (deliberately excluded); diagnosing Maestro's "UiAutomation not connected". Each would need its own design, safety review and tests.

## 14. Decisions requested from the owner

1. Approve the session-service architecture (the smallest way to keep one lock and one engine session across decisions), or prefer another.
2. Idle limit default (proposed 20 minutes) and image default (`auto`).
3. Keep raw coordinates and `--allow-risky` out of agent mode (proposed: yes).
4. Approve section 9 as new Phase 4b acceptance criteria, and the implementation order in section 11.
