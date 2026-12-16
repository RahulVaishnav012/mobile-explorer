# Reference navigator

Loading manifest for this skill: which files to read for which task. `SKILL.md` is always read first; load only the rows you need.

## By task

| Task | Load (in order) | ~Lines |
|---|---|---:|
| Readiness, devices, device selection | [interfaces.md](interfaces.md), [configuration.md](configuration.md) | 100 |
| Explore an app | [exploration.md](exploration.md), then [evidence-and-recovery.md](evidence-and-recovery.md) when reading results | 150 |
| Explore with Claude choosing each action (agent-led) | [agent-exploration.md](agent-exploration.md); [agent-interfaces.md](agent-interfaces.md) only for exact schemas | 110 |
| Understand the default exploration (scrolling, coverage, identity, variants) | [graph-exploration.md](graph-exploration.md) after [exploration.md](exploration.md) | 70 |
| Observe states, compare recorded states, read captures and fingerprints | [state-discovery.md](state-discovery.md) | 60 |
| Inspect an APK set or an installed app | [lifecycle.md](lifecycle.md) (commands, `apk-info`, `status`) | 110 |
| Install, launch, stop, restart | [lifecycle.md](lifecycle.md) (authorization, modes) | 110 |
| Back up, restore, reset, reinstall | [lifecycle.md](lifecycle.md) (backup, recovery limits, restore guarantees) | 110 |
| Read a run's report, check its integrity, find device logs | [reports.md](reports.md) | 30 |
| Collect or read the platform inventory; correlate it with an exploration | [platform-intelligence.md](platform-intelligence.md) | 30 |
| Permissions, recorded prompts, device state; change a permission or device setting under authorization | [permissions.md](permissions.md) | 45 |
| Record, check, compare or export an authentication or business workflow; scoped account policy; redaction | [workflows.md](workflows.md) | 55 |
| Observe or capture network use with a run, build or correlate a network record | [network.md](network.md) | 60 |
| HTTPS inspection setup, proxy CA, trust of the target, TLS failures (only for these) | [https-provisioning.md](https-provisioning.md) | 40 |
| Inspect an app's storage: snapshots (files, database schemas, preference structure), diffs, persistence; access methods and evidence completeness | [storage.md](storage.md) | 55 |
| Analyse an APK statically (manifest, resources, libraries, references) and compare it with runtime evidence; identity and split coverage | [static-analysis.md](static-analysis.md) | 40 |
| Link existing runs, platform, permission, storage, workflow, network and static records into one traceable model; check it; trace a claim to its evidence; query it | [relationship-model.md](relationship-model.md) | 45 |
| Attack surface inventory and labelled concern hypotheses over a model (exported components, deep links, auth boundaries, permissions, API, storage, coverage gaps); nothing classed as a vulnerability | [attack-surface.md](attack-surface.md) | 40 |
| Tool-neutral QA plans from existing evidence (expectation sources kept apart, statuses, priority/confidence/risk separate, nothing executed) | [qa-planning.md](qa-planning.md) | 35 |
| Executable specifications of approved QA cases, per-run authorization, interpreter, outcomes and causes, cleanup, negative controls, repeatability | [qa-execution.md](qa-execution.md) | 95 |
| A failed or uncertain action, lost connection, changed screen, retries, late effects, authorized re-entry, locator reliability and recovery reports | [recovery.md](recovery.md) | 35 |
| Understand output files or recovery rules | [evidence-and-recovery.md](evidence-and-recovery.md) | 45 |

## One-line summaries

- [static-analysis.md](static-analysis.md): static APK analysis with installed tools, evidence classes (exact URLs versus inferred patterns), libraries as evidence, source references, identity-gated comparison with runtime records.
- [attack-surface.md](attack-surface.md): the offline attack-surface layer (Phase 13): four classes, rules S1-S7, preconditions, coverage gaps, build/check/trace/query, limits.
- [qa-planning.md](qa-planning.md): the offline QA planning layer (Phase 14): expectation sources, statuses and approvals, rules Q1-Q6, build/check/trace/query, limits.
- [qa-execution.md](qa-execution.md): Phase 15: approved cases to declarative specifications (`qa generate`), authorization, `qa run`, outcomes and causes, cleanup, negative controls, `qa compare`.
- [recovery.md](recovery.md): Phase 16: delivery ledger (intent before dispatch, no resend of delivered or unknown actions), budgets, late-effect observation, verified re-entry steps, locator reliability, `qa recovery-report`, `qa reliability`.
- [relationship-model.md](relationship-model.md): the offline relationship model (Phase 12): identity keys, entity and relationship types, evidence states, inference rules, build/check/trace/query, privacy limits.
- [storage.md](storage.md): read-only storage snapshots (run-as or root), structure only, keyed digests, diffs, persistence records, references, evidence completeness, sensitivity rules.
- [exploration.md](exploration.md): how to run, monitor, restrict and report an exploration.
- [agent-exploration.md](agent-exploration.md): the agent-led loop: look, read the image, one act, reasons, restore, memory reload, stopping, reporting.
- [agent-interfaces.md](agent-interfaces.md): agent commands, action list, digest and result fields, refusal rules, session files.
- [graph-exploration.md](graph-exploration.md): the family strategy: scroll discovery, stop reasons, identity, variants, partial reporting, `compare-graphs`, the report classes, engines (`compare-engines`).
- [state-discovery.md](state-discovery.md): captures, states, transitions, fingerprint levels, `observe` and `compare-states`.
- [lifecycle.md](lifecycle.md): lifecycle commands, exact authorization, backup/restore guarantees, the recovery-limits acknowledgment.
- [interfaces.md](interfaces.md): CLI commands, options, exit codes, engine and runner contracts.
- [configuration.md](configuration.md): environment variables, JSON file, defaults, output root.
- [reports.md](reports.md): `report.md`, `report.json`, `integrity.json`, device logs, `report` and `verify-run`.
- [platform-intelligence.md](platform-intelligence.md): `platform` inventory (package, components, runtime context, sources) and `correlate`.
- [workflows.md](workflows.md): workflow records, authentication gates, the scoped account policy for agent-led sessions, redaction, replay comparison and redacted export.
- [network.md](network.md): sources and what each shows, capture with a run (policy, proxy, fallback, restoration), commands, evidence, bodies and raw retention, correlation.
- [https-provisioning.md](https-provisioning.md): the four HTTPS facts, setup_required, approved provisioning steps, TLS failures, routing by device type, key handling.
- [permissions.md](permissions.md): the permission inventory, recorded prompts, device-state snapshots, and the three authorization-gated operations with their exact tokens.
- [evidence-and-recovery.md](evidence-and-recovery.md): run directory layout, schemas, DFS rules, timeouts and recovery.

## Routing notes

- Agent-led and runtime-led exploration are separate modes with separate commands; read only the files of the mode in use.
- Exploration and lifecycle are separate tasks with separate authorization; reading one does not authorize the other.
- When a request mixes them (for example reset the app, then explore it), run the lifecycle steps first, read their recorded checks, then start a new exploration.
- Everything produced by a command is under its `runs/<run-id>/` directory; development and test evidence is not part of application results.
