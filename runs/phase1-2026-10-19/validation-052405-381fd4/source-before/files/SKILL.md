---
name: mobile-explorer
description: Explore an authorized Android application depth-first through a managed Appium runtime, inspect screen and action evidence, and report observed coverage and blockers. Use for mobile application exploration, device discovery, or runner readiness checks. Not for websites or vulnerability validation.
---

# Mobile Explorer (ME)

Read this skill before acting. Claude Code/Codex owns the workflow: interpret the request, confirm scope, invoke the existing runtime, inspect evidence, and explain the actual outcome. Do not generate an ad hoc Python explorer for each request. The scripts are the reusable implementation of these instructions; they perform device operations and the deterministic depth-first search (DFS). The agent does not currently choose each individual tap.

ME is separate from Site Explorer. Never import from or modify Site Explorer.

## Scope and explicit authorization
- Require an authorized target package and device access before a real exploration. Pass `--authorized` only for the app and actions the owner authorized.
- Use the existing installed application. Phase 1 does not install/uninstall, clear data, type text, or intentionally change settings. Never tap destructive controls or stop/restart/wipe/reconfigure the emulator.
- Preserve all installed engines, helper packages, backups and previous evidence. Anything outside this scope requires explicit authorization.
- Report observations with evidence, never automatically classify them as vulnerabilities.

## Execute the request
Resolve this skill directory as `SKILL_DIR`. Use `python3 -B` for all commands to avoid bytecode files in the skill. Read `reference/configuration.md` when configuring the host or output location, and `reference/interfaces.md` for errors and command options.

1. Run `python3 -B "$SKILL_DIR/scripts/me.py" doctor`. If checks fail, report the concrete blocker; do not start exploration or improvise environment changes.
2. Run `python3 -B "$SKILL_DIR/scripts/me.py" devices`, then `select` with the requested serial when supplied. Select only the explicit device or the single ready device; never guess among several ready devices.
3. Invoke the existing exploration runtime once for the authorized target:

```bash
python3 -B "$SKILL_DIR/scripts/me.py" explore --package "<authorized-package>" --authorized
```

Add `--serial "<selected-serial>"` when necessary. Use the configured output root or global `--runs-dir "<outside-skill-directory>"` before `explore`.

4. Allow depth-first traversal to continue until eligible actions in the observed state graph are exhausted. Do not supply depth, action, state, or total-time limits by default. Explicit operator-requested limits and controlled regression tests may use optional cap flags; never insert them merely to shorten the work.
5. Monitor progress without imposing an outer total-run timeout. If the execution tool yields a running process, continue monitoring it. Do not launch duplicate explorers. Cancellation and individual command/HTTP timeouts remain available for failures.
6. Read the final JSON result, then the saved manifest, traversal, action records, relevant states, hierarchies and screenshots. Inspect recorded failures/skips and confirm cleanup evidence rather than assuming exit alone proves cleanup.
7. Explain discovered states/paths, termination, exclusions, errors, output location, and remaining work. A completed traversal means the current runtime exhausted eligible observed actions; it is not proof of complete application coverage.

## Depth-first behavior
Start at the initial state, follow an eligible action into a new state, finish that branch before returning to sibling actions, and backtrack to the parent when exhausted. Remember visited states and attempted actions to avoid repeating cycles. Preserve incomplete evidence when interrupted or blocked. Do not invent unobserved screens or infer that skipped actions succeeded.

The current runtime handles visible taps, BACK and app activation/replay. Scrolling, typing, authentication workflows and other later-phase capabilities are not implemented. Report those coverage gaps; removing caps does not implement them. Application state is not automatically reset before or restored after a run.

## Safety, failure and results
- One engine per device: retain the device lock and heartbeat. A busy or ambiguous lock is a refusal, not permission to bypass it. The lock does not coordinate unrelated tools/manual ADB.
- Destructive text, descriptions and resolved labels are checked together. Destructive controls stay excluded even with risky actions enabled. Submit/send/spend actions are skipped by default; ambiguous or state-changing controls still require agent review and appropriate authorization. Keyword filtering cannot establish that every eligible control is safe.
- Keep per-command timeouts, bounded recovery, cancellation and cleanup. A session/engine failure is incomplete exploration; do not report full coverage or blindly rerun consequential actions.
- Run data stays outside the skill in a fresh `runs/<run-id>/` directory. Preserve old runs and failures. Do not claim automatic secret redaction of screenshots or hierarchy text.
- No arbitrary exploration cap is set by default. The promoted runner still has an operational daemon lifetime (currently 1800 seconds); uninterrupted long-session operation is not validated. If that guard ends Appium, report the failure and preserved partial evidence. Do not silently disable runner safeguards.

For an offline demonstration: `python3 -B "$SKILL_DIR/scripts/me.py" explore --engine simulated`. This tests a fixture, not a real application.

## References
- `reference/interfaces.md` — CLI and engine/runner integration contracts, exit codes, invocation/activation.
- `reference/configuration.md` — environment and JSON configuration, output root.
- `reference/evidence-and-recovery.md` — evidence formats, DFS completion, recovery and limitations.
