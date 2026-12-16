---
name: mobile-explorer
description: Explores an authorized Android application depth-first on an emulator through a managed Appium runtime (scrolling to find off-screen controls), recording screens, actions, screenshots, captures and transitions with comparable fingerprints, and controls the app's lifecycle (APK inspection, status, install, launch, stop, restart, backup, restore, reset, reinstall) with explicit per-operation authorization. Use when the user asks to explore, crawl or map an Android app, compare or observe app states (scroll, overlay, keyboard), check device or runner readiness, list devices, inspect an APK, or install, launch, stop, restart, back up, restore, reset or reinstall an authorized app on the test emulator. Also supports agent-led exploration, where Claude inspects each screen and chooses every action through a local session service. Also writes run reports and platform, permission, workflow and network records (network traffic, destinations, correlation with actions). Not for websites or vulnerability validation.
---

# Mobile Explorer (ME)

Claude reads this skill and follows it; the reusable runtime in `scripts/` performs the work (device operations, the deterministic depth-first search, lifecycle commands). Claude interprets the request, confirms scope, invokes the existing commands, reads the saved evidence and explains the real outcome. By default the runtime chooses the taps (runtime-led); in agent-led mode Claude chooses each action and the service performs it. Claude never writes an ad hoc explorer per request.

ME is separate from Site Explorer. It never imports from or modifies Site Explorer.

## When to use

- Explore an installed, authorized Android app and report observed screens, transitions and blockers.
- Record and compare UI states: controlled observation steps, fingerprints, read-only comparison of recorded states.
- Check that the execution host, device and runner are ready; list and select a device.
- Inspect an APK or the state of an installed app; install, launch, stop or restart it.
- Back up, restore, reset or reinstall an authorized app (destructive operations need the extra steps below).

## Prerequisites

- An execution host reachable over SSH (key in the agent; host-key verification stays on) with the Android SDK, a running emulator and the Appium engine. Settings come from environment variables or a JSON file: [reference/configuration.md](reference/configuration.md).
- The target package is already installed (exploration) or an APK set is available (install). ME does not install apps during exploration.
- The owner has authorized the app and the actions. Authorization is per request; nothing here is a standing permission.

## Routing: which reference to read

| Task | Read | Commands |
|---|---|---|
| Readiness, devices, selecting a device | [reference/interfaces.md](reference/interfaces.md), [reference/configuration.md](reference/configuration.md) | `doctor`, `devices`, `select` |
| Explore an app (runtime-led) | [reference/exploration.md](reference/exploration.md), [reference/graph-exploration.md](reference/graph-exploration.md), then [reference/evidence-and-recovery.md](reference/evidence-and-recovery.md) | `explore`, `compare-graphs`, `compare-engines` |
| Explore with Claude choosing each action (agent-led) | [reference/agent-exploration.md](reference/agent-exploration.md); [reference/agent-interfaces.md](reference/agent-interfaces.md) only for exact schemas | `agent start`, `look`, `act`, `memory`, `end`, `audit` |
| Observe states, scroll, overlays, keyboard; compare recorded states | [reference/state-discovery.md](reference/state-discovery.md) | `observe`, `compare-states` |
| APK inspection, status, install, launch, stop, restart; backup, restore, reset, reinstall | [reference/lifecycle.md](reference/lifecycle.md) (backup, recovery limits, restore guarantees) | `apk-info`, `status`, `install`, `launch`, `stop`, `restart`, `backup`, `restore`, `reset`, `reinstall` |
| Report, integrity check, device logs of a run | [reference/reports.md](reference/reports.md) | `report`, `verify-run` |
| Platform inventory (package, components, runtime context) and its correlation with an exploration; permission inventory, recorded prompts, device state, guarded permission and device-behavior operations | [reference/platform-intelligence.md](reference/platform-intelligence.md); [reference/permissions.md](reference/permissions.md) | [reference/platform-intelligence.md](reference/platform-intelligence.md), [reference/permissions.md](reference/permissions.md) |
| Authentication and business workflows: record, check, compare, redact, export; scoped account policy | [reference/workflows.md](reference/workflows.md) | `workflow gates`, `workflow build`, `workflow validate`, `workflow plan`, `workflow compare`, `workflow export` |
| Network use, capture with a run, HTTPS setup: destinations, failures, bodies, links to UI actions | [reference/network.md](reference/network.md); HTTPS, certificates, trust only: [reference/https-provisioning.md](reference/https-provisioning.md) | `--network-policy` (explore, agent start), `network-watch`, `network setup`, `provision`, `restore`, `build`, `validate`, `summary`, `correlate`, `capture`, `export-metadata` |
| Storage: files, databases (schema), preferences, snapshots, diffs, persistence | [reference/storage.md](reference/storage.md) | `storage-snapshot`, `storage` |
| Static APK analysis: manifest, resources, libraries, endpoint references, comparison with runtime evidence | [reference/static-analysis.md](reference/static-analysis.md) | `static-analyze`, `static` |
| Relationship model linking existing evidence (entities, relationships, observations, evidence references): build, check, trace, query | [reference/relationship-model.md](reference/relationship-model.md) | `model` |
| Attack surface over a model (labelled hypotheses; no vulnerability classes), tool-neutral QA plans from evidence (nothing executed), or executable specifications of approved cases and their authorized runs | [reference/attack-surface.md](reference/attack-surface.md), [reference/qa-planning.md](reference/qa-planning.md), [reference/qa-execution.md](reference/qa-execution.md) | `surface`, `qa` |
| Unsure, or combining tasks | [reference/INDEX.md](reference/INDEX.md) | |

Resolve this directory as `SKILL_DIR` and run every command as `python3 -B "$SKILL_DIR/scripts/me.py" ...` (the flag keeps bytecode out of the skill). Global options (`--runs-dir`, `--config`) go before the command.

## Exploration flow

1. `doctor`: if checks fail, report the concrete blocker and stop; do not improvise environment changes.
2. `devices`, then `select --serial <serial>` when a serial is given. Use the explicit device or the single ready device; do not guess among several.
3. Run `explore --package <package> --authorized` once (add `--serial <serial>` if needed). No depth, action, state or total-time cap is set by default; the runtime does the depth-first search, remembers visited states, backtracks with BACK and keeps per-command timeouts.
4. Monitor the process without an outer time limit, then read the final JSON, `manifest.json`, `traversal.json`, actions, states, hierarchies and screenshots.
5. Report observations with state and action ids and file paths: discovered screens and paths, termination reason, skipped actions and why, errors, output location, remaining work. A completed traversal means the eligible observed actions were exhausted; it is not complete application coverage. Report the `result_class`, unresolved scroll coverage (the run is `partial`), blocked frontiers (permission dialogs are never answered) and qualified merges from `traversal.json`.

Details, safety policy, optional caps and failure handling: [reference/exploration.md](reference/exploration.md).

## Lifecycle flow

1. `status --package <package>` first (read-only); `apk-info` to inspect an APK set or copy the installed one.
2. Every mutating command needs `--package <package>` and `--authorize <command>:<package>` (exact match).
3. Before `reset` or `reinstall --mode clean`: verify an APK set, take a `backup` and verify it, then pass `--acknowledge-recovery-limits <operation>:<package>`. These operations delete the app's keystore keys, which a `/data/data` backup cannot preserve.
4. Read the recorded checks and the restoration fields, not just the exit code; report the real before and after state.

Commands, modes and semantics: [reference/lifecycle.md](reference/lifecycle.md).

## Authorization boundaries

- Exploration needs `--authorized` for the app and actions the owner authorized. It does not install, stop, clear or uninstall anything, and exploration authorization does not apply to a lifecycle command.
- Lifecycle commands need the exact operation token; reset and clean reinstall also need the recovery-limits acknowledgment. System and automation-helper packages are refused.
- Destructive controls stay excluded even with risky actions enabled; settings toggles are skipped; text is typed only when an input policy file allows an identified field with a synthetic value; nothing is submitted; permission dialogs are never answered.
- Preserve installed engines, helper packages, backups and earlier evidence. Anything outside the owner's authorization needs new explicit authorization.
- Report observations with evidence; do not classify them as vulnerabilities. Network observation never decrypts traffic, installs certificates, sets proxies or VPNs, changes device settings or contacts destinations without the owner's explicit authorization; a timing link between an action and an event is not a cause, no event observed is not proof of no request, and capture never chooses actions or limits exploration.

## Outputs

- Exploration writes one fresh `runs/<run-id>/` directory outside this skill (`manifest.json`, `traversal.json`, `states/`, `captures/`, `transitions/`, `screenshots/`, `hierarchy/`, `actions/`, `logs/`, `errors/`, `device/`).
- Lifecycle commands write `runs/<run-id>/lifecycle/operation.json` (intent, pre-state, steps, checks, post-state) plus a manifest. APK sets and backups live in run-owned directories on the host.
- Development and test evidence is kept separate from these application results.

## References

- [reference/INDEX.md](reference/INDEX.md): navigator and loading manifest.
- [reference/workflows.md](reference/workflows.md): workflow records, authentication gates, the scoped account policy, redaction, replay comparison.
- [reference/exploration.md](reference/exploration.md): exploration instructions, safety policy, failures, reporting.
- [reference/agent-exploration.md](reference/agent-exploration.md): agent-led procedure; [reference/agent-interfaces.md](reference/agent-interfaces.md): its commands and schemas.
- [reference/state-discovery.md](reference/state-discovery.md): captures, states, transitions, fingerprint levels, observe and compare commands.; [reference/graph-exploration.md](reference/graph-exploration.md): family strategy, scrolling and coverage, identity, variants, `compare-graphs`.
- [reference/lifecycle.md](reference/lifecycle.md): lifecycle commands, authorization, backup and restore guarantees, recovery limits.
- [reference/interfaces.md](reference/interfaces.md): CLI, exit codes, engine and runner contracts; [reference/configuration.md](reference/configuration.md): environment and JSON configuration, output root.
- [reference/evidence-and-recovery.md](reference/evidence-and-recovery.md): evidence schemas, DFS rules, recovery; [reference/recovery.md](reference/recovery.md): delivery ledger, retries, re-entry, locator reliability.

## Anti-Patterns

- NEVER write a new explorer per request instead of invoking the existing runtime, and do not launch duplicate explorers.
- In agent-led mode never script a loop that picks actions, never call a run agent-led when the runtime chose the path, and never claim full coverage.
- Do not add depth, action, state or time caps by default, and do not report an exhausted state graph or a scroll-stall stop as full coverage.
- Keep scripts and references independent of any test app: package names, labels, test data, credentials and target-specific exceptions belong in policy files, annotations or environment references; a missing general capability is added generically, never as an app-specific branch.
- Do not treat a file inventory match as proof that the app works after a restore, or an unknown keystore count as proof that no keys exist.
- NEVER clear data, uninstall or reinstall without a verified backup, a verified APK set and the exact authorization and acknowledgment.
- Do not reuse one authorization for a different operation, package or device, and do not retry a failed mutating command blindly or resend any action whose delivery is unknown.
- Do not run lifecycle commands against system, helper or unrelated apps, and do not claim automatic redaction of screenshots or hierarchy text.
