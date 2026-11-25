# Exploration instructions

How to run and report an exploration. The runtime does the depth-first search; Claude invokes it, monitors it and explains the evidence. Command options and exit codes: [interfaces.md](interfaces.md). Evidence formats and recovery rules: [evidence-and-recovery.md](evidence-and-recovery.md).

## Before you start

- Confirm the owner authorized this package and these actions. Pass `--authorized` only for what was authorized.
- Run `doctor`, `devices` and `select` first. A failed check is a blocker to report, not something to work around.
- The app must already be installed. Exploration does not install, stop, clear or uninstall anything; use [lifecycle.md](lifecycle.md) for that.
- The explorer starts from whatever screen the app is showing and does not reset application state. If a clean start matters, say so and ask the owner how to establish it; do not assume the app is on its entry screen.

## Run it once

```bash
python3 -B "$SKILL_DIR/scripts/me.py" explore --package <package> --authorized
```

Add `--serial <serial>` when needed. Use the configured output root or the global `--runs-dir <dir-outside-the-skill>` before `explore`. Do not start a second explorer while one is running.

## Monitor without an outer time limit

If the tool yields a running process, keep monitoring it. Do not add an outer total-run timeout. Per-command and HTTP timeouts, bounded recovery and cancellation stay active inside the runtime. Interrupting the process (SIGINT/SIGTERM) ends the run cleanly with exit 130; see failures below.

## What the runtime does

- Start at the initial state, follow an eligible tap into a new state, finish that branch, then backtrack with BACK and take the parent's next action.
- Remember state fingerprints and attempted actions so cycles are not repeated; a known state is recorded as a `known_state` edge.
- If BACK does not return to the expected state, re-activate the app, then replay the recorded path with taps; if that fails the run ends `recovery_failed` with partial results.
- Taps on enabled, clickable controls of the target package are used; with the default `family` strategy containers are scrolled automatically to find off-screen controls ([graph-exploration.md](graph-exploration.md)). There is no text entry, login, drag-and-drop or other later-phase capability: report those as coverage gaps; removing caps does not add them.

## Safety policy

- Text, content description and resolved label are checked together. Destructive wording (delete, remove, erase, wipe, reset, clear, factory, uninstall, log out, sign out) is always skipped, also with `--allow-risky`.
- Submit, send, pay, purchase, buy, confirm, order, checkout and donate controls are skipped unless `--allow-risky` is given.
- Switches, checkboxes, toggle buttons and rows holding one are skipped as `skipped_state_change` (Android `checkable` metadata or widget class). Controls that change state without such metadata cannot be recognised; this is a limitation, not a guarantee.
- The keyword lists are heuristics and miss some destructive wordings. Keyword filtering does not prove that every eligible control is safe; when the owner restricts the scope, enforce it explicitly with `--deny-pattern` as below.

### Restricting a run to an authorized scope

`--deny-pattern <regex>` adds a case-insensitive deny list to the destructive pattern. Use it when the owner wants parts of an app left alone, for example `--deny-pattern 'more options|settings|contact'`. A run limited this way validates only the permitted part; say so in the report. To allow only one control, deny everything else with a negative lookahead (`'^(?!.*<label>).*$'`).

## Caps and the daemon lifetime

- No depth, action, state or total-time cap is set by default; unset values are `null` in `manifest.json`. Add `--max-depth`, `--max-actions`, `--max-states` or `--max-seconds` only when the owner asks for a limited scope or for a controlled test, and disclose it. A cap that ends the run gives status `partial`.
- One finite backstop exists: the run-owned Appium daemon ends after `ME_APPIUM_DAEMON_MAX_SECONDS` (default 86400, 24 hours). The device lock lease with its heartbeat, per-command timeouts and cleanup are unchanged. Multi-hour operation is not demonstrated; do not claim long or unlimited uninterrupted sessions.
- If a guard ends Appium, report the failure and the preserved partial evidence; do not disable a runner safeguard.

## Failures and interruption

| Situation | Result |
|---|---|
| Device busy or lock state ambiguous | refusal, exit 75; do not bypass the lock |
| Host unreachable or command timed out | exit 69; nothing is assumed about the app |
| Engine or session failure | `engine_failure`, partial evidence; not complete coverage; do not rerun consequential actions blindly |
| SIGINT/SIGTERM | status `interrupted`, exit 130; counts agree in the CLI result, manifest and traversal |

An action cut short by an interruption is recorded as `interrupted_before_tap` (nothing sent) or `interrupted_unknown` (tap sent, outcome never observed: it may or may not have been delivered). Candidates not yet evaluated at that moment have no record.

## Read the evidence and report

1. Read the final JSON result, then `manifest.json`, `traversal.json`, `actions/actions.jsonl` and the relevant `states/`, `hierarchy/` and `screenshots/` files. Open at least one real screenshot and its hierarchy; simulated runs (`--engine simulated`) use 1x1 placeholder images and are labelled `engine: simulated` in the manifest.
2. Confirm cleanup from the events log; the exit code alone does not prove cleanup.
3. Report: discovered states and paths with state and action ids, termination reason and detail, skipped and failed actions with their reasons, errors, the output directory, and what remains unexplored.
4. State the scope honestly: a completed traversal means the eligible observed actions were exhausted. Skipped actions are observations, not findings; a security finding needs separate evidence.

## Anti-Patterns

- Calling an exhausted eligible graph complete application coverage, or treating a filtered run as unrestricted.
- Adding caps to shorten a run, or removing runner safeguards to lengthen one.
- Assuming the app starts on its entry screen or that skipped actions would have succeeded.
- Inventing screens that were not observed.
