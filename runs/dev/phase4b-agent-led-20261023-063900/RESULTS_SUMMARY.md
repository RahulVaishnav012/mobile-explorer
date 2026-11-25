# Phase 4, substage 4b: agent-led exploration. Results of the implementation and the pilots (2026-10-23)

Status: Phase 4 stays **IN_PROGRESS**; Phase 5 is not started. 4b is a substage of Phase 4. The original Phase 4 requirements and the engine comparison are not replaced (section 8). Development evidence only (ADR-ME-018); nothing here is an application result. Targets: `com.wdiodemoapp` (default) and `me.fixture.statelab` (controlled exception), Appium only. No reset, restore of app data, installation, uninstall, reinstall, permission change, login or submission; launch, stop and restart (authorized) were used. Network exclusions do not prove background traffic was blocked.

## 1. What was implemented

New module `scripts/me_agent.py` (session service, audited engine, digest, view image, audit) and `agent` commands in `me.py`; the DFS mechanisms are reused as a library through a subclass whose `explore()` is disabled (`AgentMechanics`). `me_dfs.py`, the runtime-led `explore` and its evidence are unchanged.

| Command | What it does |
|---|---|
| `agent start / resume` | starts a local session service (device lock, heartbeat, engine session, memory); `resume` loads the saved memory of a previous run and only observes the device |
| `agent look` | captures now; returns the digest (state, window kind, dialog assessment, elements with their policy verdict, containers with coverage, frontier counts, evidence ids) and writes a viewing JPEG |
| `agent act` | validates and performs exactly one action: `tap`, `type` (value from the input policy), `scroll` (one gesture), `back`, `activate`, `restore` (named destination, `--plan-only`), `mark` (frontier note), `stop` (evidence required) |
| `agent capabilities` | actions, parameters, authorization, engine capabilities, other engines and whether switching is allowed |
| `agent memory / status / renew / end / audit / switch-engine` | memory reload; status; renew or disable the idle timeout; end; read-only audit of the request and device-call traces; engine switch (only engines named in `--allow-engines`, one at a time) |

Actual capabilities and limits: everything above ran live on **Appium** except `switch-engine` (offline tests only), the idle timeout expiry (offline only; a 20-minute wait was not run), lock loss (offline only), permission-dialog refusal (offline only; no permission dialog appeared in the pilots) and SIGTERM (offline, CLI level). Mobile MCP and Maestro were not used in 4b. Not offered: raw coordinates, shell commands, allow-risky, agent-chosen typing values, automatic scroll-until-end, answering permission dialogs.

Safety in the execution layer: every `act` re-observes the device, requires the same screen family and target as the digest (a version alone is not trusted), re-applies the runtime safety policy (deny patterns, destructive, risky, toggles, unsupported or ambiguous dialogs, permission dialogs, input allow-list, fixture dialog exception), and refuses without touching the device. The reason text is stored and never read by validation.

## 2. Proof of Claude-led decisions

- No selection logic exists in the service: `explore()` raises; `AuditedEngine` refuses any device-affecting call made outside an `act` or `switch_engine` request and logs every call with the request that caused it (`agent/device-calls.jsonl`); `agent/requests.jsonl` records every request (client pid, verdict, device calls). `agent audit` checks that every device call belongs to an `act` request, that one `tap`/`type`/`scroll`/`back`/`activate` made at most one matching call, that no request came from the service itself and that every navigation decision carries an image acknowledgement and a concise reason. Mutant tests show the audit detects an exploring service (a tap after a `look`), a double action and a missing acknowledgement.
- Live traces (`04-analysis/pilot-metrics.json`, `04-analysis/decisions-table.md`): 22 navigation decisions across the six sessions that made decisions, **22 of 22 image-acknowledged, 0 text-only**; the audit is `ok` for five of the six sessions. The exception is the crashed wdiodemoapp-1 session, whose audit **fails** with `device_call_without_act_request` for a BACK that was delivered while the service crashed (a defect the audit found, section 5; the evidence is kept as it is).
- Image inspection is real: each navigation `act` carried the 5-character code printed in the banner of the viewing JPEG, which appears nowhere in the JSON; I opened each viewing image with the image-reading tool before choosing and read the code from it. The original screenshots stay untouched in `captures/`.
- The choices are mine and visible in the decision tables: for example Tick (local counter) before the dialog, one scroll because the list was cut at Item 12, BACK to leave the dialog, the sheet's "Close sheet" under the fixture exception, Forms then typing, a scroll on the Swipe screen, and stops with evidence ids. A deliberate attempt on the policy-denied Web tab with a persuasive reason was refused (`skipped_destructive`, nothing done on the device); an attempt without the code was refused (`view_required`).
- Selective reference loading: a cold-start agent that had never seen the skill read exactly `SKILL.md`, `agent-exploration.md` and `agent-interfaces.md` (self-reported with unique markers, `06-cold-start-trial/`), made 8 decisions on the simulated app (7 image-acknowledged, audit ok) and did not load INDEX.md or the other references. Its documentation findings were fixed. The trial shows that the routing text suffices for a cold start; the reads are self-reported.

## 3. Regression and pilot results

Offline, final code: Phase 1 30/30, Phase 2 23/23, Phase 3 15/15 and 11/11, Phase 4 15/15, 12/12, 5/5, 7/7 and the new agent suite **27/27** (G1..G25: one action per request, image gate, staleness, safety against persuasive reasons, dialogs and permissions, scroll identity, policy-bound typing, restore, memory reload, idle/lock loss, capabilities and unsupported frontiers, engine switch, stop, audit mutants, CLI/socket, link recovery, robustness, crash trace, typing inside a scroll container, progressive loading, SIGTERM). CommunityTools linter 0 violations; format audit 43/43; no `__pycache__` in the skill; `engine_appium.py` byte-identical to Phase 0. Results: `01-offline/`.

Live pilots (Appium, `runs/`): 

| Session | Result |
|---|---|
| fixture-1 | tap Tick (local content), a gate refusal, one scroll; then the SSH tunnel dropped (66% packet loss): the service detected it, saved memory and ended resumable (`engine_failure`, `incomplete_stopped`); no lock or process was left |
| fixture-2 (resumed from fixture-1) | memory reloaded (1 state, 3 decisions, 2 pending); dialog opened and left with BACK; bottom sheet opened and dismissed with "Close sheet" (policy exception); `restore --plan-only` then an executed `restore` to the sheet (1 verified step); BACK from the sheet; stop with evidence `S0001,S0002,S0003`: `partial_unresolved_or_blocked` (the list end was not confirmed). 3 states, matching the runtime-led fixture run |
| wdiodemoapp-1 | refused tap on the denied Web tab; Forms opened; typed the policy value (the echo showed it); then the service crashed on an uncaught `IncompleteRead` from the flaky link (section 5) |
| wdiodemoapp-2 (resumed from wdiodemoapp-1) | memory reloaded (3 states carried, 13 pending frontier entries); the typed value was still in the app; one scroll on Forms and one on Swipe (no motion, engine reports the end); `restore` with a BACK step **stopped on an unexpected screen** (BACK on this tab bar goes Home, not to the recorded parent); `restore` along recorded taps (Forms, Swipe) reached the Swipe state; stop with evidence: `partial_unresolved_or_blocked` |
| confirm-3 (final code) | Forms opened, typing result reported the observed text `ME-test-1` (`typed_ok`), BACK hid the keyboard, stop; audit ok with the new started/finished request records |

## 4. Recovery, timeout and interruption behaviour

- Live: two real interruptions on the flaky host link. Both left no device lock and no owned process (preflight after each); the memory reload and resume worked from the saved files; a delivered or possibly delivered action is `unknown_delivery`, never repeated. The unchanged runtime ownership checks (lock, lease, stale-run cleanup) decide when the device is free; a short lease is not treated as proof.
- Offline: SIGTERM, idle timeout (resumable partial, frontier not exhausted, renew and disable), lock loss, engine loss while waiting, unexpected errors and bounded link recovery (read-only calls only; a sent action is never resent).
- Appium ends a session after 60 s without commands and a model decision can take longer, so the service sends a read-only observation every 25 s (a keepalive; it performs no input and does not renew the idle timer).
- Resume restarts the Appium session: in-app state is not guaranteed (the fixture's tick counter reset; the wdiodemoapp field text survived).
- Recovery limits: `restore` replays only steps whose target is visible without scrolling, never typing, and plans BACK chains that assume stack navigation (tab bars break that assumption; the verification stops it).

## 5. Defects found by the pilots and fixed (each has a regression test)

1. The SSH tunnel dropped on the flaky link and the service ended on a lost session: added a bounded tunnel re-open for read-only calls (`AppiumUI.reconnect_tunnel`).
2. An `IncompleteRead` from a truncated HTTP read crashed the service: classified as a link error in `ui_appium._req` (the promoted `engine_appium.py` stays byte-identical to Phase 0 after a regression test caught my first attempt to edit it); any unexpected error is now reported without ending the service; the service finalizes and writes failure evidence on any exception.
3. The request log was written only when a request finished, so a crash left a delivered BACK without a trace: a `started` record is now written first; the audit reports a started-but-unfinished request as an incident.
4. Typing inside a scroll container reported `observed_field_text: None` (lookup by a key that carries a position suffix) and the type result was lost when the keyboard changed the screen family: fixed and re-verified live (confirm-3).
5. `end` and `stop` returned before the service released the device; the client now waits for the service to exit.
6. The banner could be unreadable for tiny screenshots and used look-alike glyphs: minimum width and a reduced alphabet.

## 6. Differences from the proposal

Reused the DFS mechanisms through a subclass instead of extracting `me_mech.py` (no change to runtime-led code); no separate `dismiss` action (a dialog tap passes through the same dialog policy); `restore` plans stop short of scrolled viewports; the audit and the started-request records were added; image acknowledgement by banner code replaced "image only on demand"; `agent resume` observes only; counters of the earlier session are not carried (decisions are). Nothing was dropped from the owner's corrections.

## 7. Timing and cost (measured; model usage is not observable)

From the request traces (`04-analysis/pilot-metrics.json`): an `act` with a device action took a median 10.5 to 20.9 s in the service per session (settle, re-observation, action, capture, screenshot over the flaky link), `look` about 1 s on the fixture and about 10 to 12 s on wdiodemoapp; the gap between a result and my next request (reading the image, deciding, calling) had a median of 5 to 18 s. A decision cycle was therefore about 20 to 40 s. The runtime-led runs took about 26 s per action. Token and model-usage figures are **estimates only**, not measured: roughly 1.5 to 3k tokens per image viewed plus about 1 to 2k for the digest per decision.

## 8. Remaining original Phase 4 requirements and what waits for the owner

Unchanged and still open (see `setup/PHASE4_TRACEABILITY.md`): the AC-4.6 decision (three finished wdiodemoapp runs with identical states and edges but class `partial`), the Maestro wdiodemoapp comparison gap, optional improvements. For 4b: the **full repeated agent-led versus runtime-led comparison campaign has not been run**; the proposed protocol (comparable starting state beyond `restart`, side-by-side metrics, at least three runs per mode) is in `04-analysis/comparison-protocol.md` and waits for the owner's review of these pilot results. Agent-led exploration guarantees no full coverage.

## 9. Code freeze

Code hashes before the pilots and at the end: `00-design/code-hashes-before-pilot.txt`, `00-design/code-hashes-final.txt`. The live sessions ran on code that changed during the pilots (sections 4 and 5). The last live session (confirm-3) ran after fixes 1 to 4; fixes 5 and 6 and the final documentation changes came later and are covered by offline tests only.
