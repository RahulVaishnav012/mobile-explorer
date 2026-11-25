# Agent-led exploration

Claude inspects each screen and chooses every action. A local session service captures evidence, validates and performs ONE requested action per call, records the result and hands control back. The service never chooses a branch, scrolls to find more or continues by itself. Command and result schemas are in [agent-interfaces.md](agent-interfaces.md); load that file only when you need an exact option or field. The runtime-led mode (`explore`, [exploration.md](exploration.md)) is unchanged.

## When to use it

- The owner asks for exploration where Claude decides the path, or for a judgement-driven walk through a small or sensitive area. For broad systematic coverage, use `explore`.
- Never describe a runtime-led run as agent-led, and never script a loop that chooses actions and calls `agent act`: that is an autonomous loop, not agent-led exploration.

## Before you start

- Authorization is the same as for `explore`: the owner authorized the package and these actions (`--authorized`). Add `--policy-file` and `--input-policy` when the owner provided them. `--allow-risky` is not available in this mode.
- `doctor`, `devices`, `select` first when using a real device. One session holds the device lock; do not start another explorer or session meanwhile.
- You must be able to open images with your file-reading tool. If you cannot, say so: text-only decisions need `--allow-text-only` at start and are recorded as a limitation.

## The loop (one decision per round)

1. `agent start --package <pkg> --authorized [--policy-file F] [--input-policy F]` (session service, device lock, first capture).
2. `agent look`, then open `evidence.view` (a JPEG with a code in its banner) and read the digest: state, window kind, dialog assessment, elements with their policy verdict, containers with coverage so far, frontier counts.
3. Choose ONE action and `agent act --action <a> ... --version <v> --seen <code> --reason "<concise reason>"`. The code proves you read the image; a path in JSON proves nothing. The reason is at most 200 characters and states the decision, not private reasoning.
4. Read the structured result (verdict, outcome, new state, evidence ids). A successful `act` already returns the next digest and view; open that view before the next decision. Use `look` again only to re-check after a refusal or a wait.
5. Repeat. You decide scrolling (`scroll` is one gesture), going deeper (`tap`), going back (`back`), recovery (`restore`) and stopping (`stop`).

## Decision guidance

- Prefer controls not yet tried (`tried` empty, `frontier_here.pending`), then follow what looks meaningful in the image. A refused or denied control is final: do not retry it with a different reason.
- Scroll only when the image or the container coverage suggests more content. A scroll reports whether the content moved and what the engine knows about the end; an unknown end stays unresolved coverage.
- Off-screen controls are unknown until you scroll; the frontier lists known candidates only.
- Use `back` for ordinary backtracking. Use `restore --to <state> --plan-only` to see the recovery path first, then `restore --to <state>`; it stops on an unexpected screen, a refusal or an unknown delivery and never replays typing or steps that need a scrolled viewport.
- If the engine cannot do something, record it with `mark --kind unsupported_action` and continue with independent branches. Check `agent capabilities`; switching engines is possible only for engines named in `--allow-engines` at start (`agent switch-engine`), one at a time.
- Typing happens only with `type` on a field an input-policy rule identifies; the value comes from the policy.
- Stop with `stop --reason ... --evidence S0001,C0007` naming states or captures that support the reason. Open frontier remains reported; a stop is not a coverage claim.

## Scoped control exception (policy `control_actions`, agent-led only)
Toggles are refused by default (`skipped_state_change`). For one owner-authorized test a policy file may name up to three controls (unique `id`s), each `{"id", "serial", "control_desc" and/or "control_label" (the exact computed label, for apps whose controls carry no description), "control_class" (default Switch), "screen_desc" and/or "screen_texts" (up to three), "max_taps" (1 or 2)}` with the policy's `target` equal to the package. It lifts only the toggle exclusion, only for the element whose exact content description and class match, only while an element with `screen_desc` and the required visible texts is on the observed screen, only for this package on the device named by `serial` (`--serial` or `ME_DEVICE_SERIAL` must be that device), for at most `max_taps` taps in the session. Every tap re-observes the screen first; a spent budget, another device, package, screen or control, a deny pattern, a dialog, a restore replay and a resumed session all keep the refusal. The digest marks the element with `scoped_exception`; the action record carries `control_exception`; `agent/control-exceptions.json` holds the count. `explore` and `observe` ignore the key. Values are exact plain text, never patterns. The exception is the owner's authorization for that one control: use it only for the test it was written for.

## Scoped account policy (policy `auth_flow`, agent-led only)
For an owner-approved test account, one `auth_flow` object lets the `type` action fill the named credential fields (values by environment reference, never recorded) and lets one named submit and one named logout control be tapped, on one screen of one package on one device. Details, refusals and the sensitivity of the run: [workflows.md](workflows.md). The digest marks such elements with `scoped_auth`.

## What the service refuses (and what to do)

Missing or stale `--version`, a wrong or missing `--seen` code, a changed screen or moved target (`stale_*`: `look` again), denied controls and dialogs (destructive, risky, toggles, unsupported or ambiguous dialogs, permission dialogs), typing without a rule, a restore it cannot do safely. A refusal changes nothing on the device and is counted in memory.

## Interruption, idle timeout, context loss

- The session saves memory after every request. An idle timeout (default 20 minutes; `agent renew --idle-minutes N|off`) saves everything, releases the device and reports a resumable partial; it never marks the frontier exhausted.
- After context loss run `agent memory --brief` (and `agent status`). If the service ended, `agent resume --run <previous run dir>` starts a new session from the saved memory; the device is observed, nothing is replayed, and an action that may have been sent stays `unknown_delivery`.
- After a crash the device lock follows the runner's ownership and stale-run checks; a short lease is not proof that the device is free.
- `resume` does not restore in-app state. It starts a new engine session and only observes the device: a counter, a field's text or a screen position may or may not have survived; check, do not assume. Before the first decision after a resume, read the first digest and image and compare them with the remembered state; typed values and open sheets are not assumed. If the screen is not the one memory expects, navigate with ordinary actions or `restore --plan-only`, and treat remembered statuses (`done`, `unknown_delivery`) as history, not as the current screen.

## Reporting

Report `result_class`, states and actions, refusals, unsupported frontiers, unresolved coverage, the stop reason and evidence, and `agent audit` (every device call tied to a request, image acknowledgement on every navigation decision, concise reasons). Never claim full coverage. State any text-only decisions and any imaging limitation.

## Loading rules

Read SKILL.md first, then this file. Load [agent-interfaces.md](agent-interfaces.md) only for exact schemas; [state-discovery.md](state-discovery.md) only when comparing recorded states; [evidence-and-recovery.md](evidence-and-recovery.md) only for evidence layouts; [lifecycle.md](lifecycle.md) only for a lifecycle task. Do not load references you do not need.
