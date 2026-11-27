# Phase 13 proposal: Attack Surface Intelligence (PROPOSAL ONLY, awaiting owner approval; no code written)

Date: 2026-11-27. Status of Phase 13: `NOT_STARTED`. Application-independent, minimal skill, selectively loaded references, future UI unspecified.

## 1. Original roadmap text (tracker, unchanged)
Objective: Evidence-backed attack surface inventory and potential concerns. Scope: exported components/entry points; deep links/intent filters/auth boundaries/permission behavior; API <-> workflow; storage <-> sensitive data; unexplored areas; evaluate with evidence and preconditions; separate confirmed/hypothesis/informational; reproducibility, impact, confidence, limitations. Dependencies: Phases 6, 7, 8, 9, 10, 11. Acceptance: traceable attack surface report; no vulnerability classification without adequate evidence (ADR-ME-005, LOCKED). Validation: review each finding's evidence chain. Evidence: `reports/`.

## 2. The objective in simple words
List the ways something outside the app could reach it or its data (entry points, links, permissions, network endpoints, stored data), say for each one exactly what the evidence shows, what would have to be true for it to matter, and how sure we are. It is an inventory with honest labels, not a list of vulnerabilities: nothing is called a vulnerability, and nothing is attacked.

## 3. Requirement to implementation mapping
| Roadmap item | Implementation (all offline, read-only, over a Phase 12 model and its evidence) | Evidence it rests on |
|---|---|---|
| Exported components / entry points | rule S1: exported or intent-filtered components, `exported_basis` (explicit or implied), guarding permission, entry-point kind, enabled flag; S1 notes components that were or were not shown at runtime (static presence only) | static inventory, platform record (model `component` entities) |
| Deep links / intent filters | S2: browsable and custom-scheme filters, hosts, schemes; verification state if recorded | manifest observations |
| Auth boundaries | S3: Phase 8 auth gates (already INFERRED by that phase) and gated navigations; "none recorded" is stated as not observed, not as absent | workflow records |
| Permission behavior | S4: declared, requested, granted/denied state, dangerous ones, recorded prompts and device behavior | permission inventories, prompt records |
| API <-> workflow | S5: observed endpoints with attribution, scheme (cleartext or TLS), decryption status, pinning or bypass hints recorded by Phase 9, and the timing-only association with actions and workflow steps (never "the workflow calls the API") | network records, model timing relationships |
| Storage <-> sensitive data | S6: storage areas and classes, file modes, external storage use, backup-allowed and debuggable flags, preference/database NAMES whose shape suggests sensitive content (patterns in an external policy file); values were never retained by Phase 10 | storage snapshots and diffs |
| Unexplored areas | S7: unresolved coverage, blocked frontiers, pending frontier, capabilities unavailable (for example no HTTPS decryption), components with no runtime evidence | exploration records, capability states |
| Evaluate with evidence and preconditions | every finding lists its evidence chain (model ids and evidence references, re-resolved) and explicit preconditions | model `trace` |
| Confirmed / hypothesis / informational | see section 6 | |
| Reproducibility, impact, confidence, limitations | fixed fields on every finding, derived by documented rules (section 6) | |
| Traceable report | `report.md` and `report.json` plus `findings.jsonl` | `reports/` convention |
| No vulnerability classification without evidence | the word "vulnerability" is never produced; `check` rejects it; concerns stay potential | ADR-ME-005 |

## 4. Existing components to reuse (no change to them)
- `me_model` (Phase 12): `load_model`, `trace`, `query`, `check`, evidence resolution and seal status, qualified and unverified states, the `security_observation` entity and `concerns` / `supports` relationships (already defined as link types, currently unused).
- Phase 11 inventory fields: components with `exported`, `exported_basis`, `permission`, `intent_filters`, `deep_link_schemes`, `entry_point`; application flags (`debuggable`, `allowBackup`); network-security-config state; library evidence.
- Phase 6/7: platform inventory (resolver components, runtime context), permission inventory, prompt and device-behavior records.
- Phase 8: workflow gates and records. Phase 9: api-inventory, attribution, https-capability, correlation. Phase 10: snapshots, diffs, change-class policy. Phase 4/5: traversal coverage and the report conventions.
- `me_report` integrity, `me_redact` secret shapes, the `me_export` whitelist pattern, external policy files under `setup/policies/` (generic only).

## 5. Proposed new or changed files
New: `mobile-explorer/scripts/me_surface.py` (about 700 to 900 lines: the seven documented rules S1 to S7, finding records, confidence rules, report writer, checker); `setup/policies/surface-rules.generic.json` (generic parameters only: sensitive-name patterns, dangerous-permission categories; no application, host or package names); `mobile-explorer/reference/attack-surface.md` (about 40 lines); `tests/phase13/test_surface_offline.py`; `setup/PHASE13_SCOPE.md`.
Changed: `me.py` (a `surface` command group: `build`, `check`, `report`, `query`; evidence tracing reuses `model trace`); `reference/INDEX.md` (one row); `SKILL.md` (a merged table row, still 100 lines); `tests/run_offline.py`; the logs, changelog and tracker.
Not changed: the Phase 12 model builder and every earlier phase. Findings are a DERIVED layer in a new directory that references model ids; the model stays deterministic and separate.
Output (new directory): `findings.jsonl`, `surface-items.jsonl` (the inventory), `coverage.json` (what could not be assessed), `report.md`, `report.json`, `build-info.json`.

## 6. Finding classes, strength and what is observed versus inferred
- Surface item (inventory fact): observed in a source record (or inferred, stated as such). Class `informational`. Example from the existing Now in Android evidence: 32 manifest components, of which 7 are exported (3 activities, 3 receivers and 1 service; 4 of them guarded by a permission) and one browsable `https` deep link on the launcher activity.
- Potential concern: a surface item plus a stated precondition ("another app can send this intent", "someone with debug access", "an observer on the network path"). Class `hypothesis` unless every precondition is evidenced. Class `confirmed` is reserved for a concern whose facts are all directly observed in sealed evidence of one verified build AND the concern was reproduced by an authorized probe (section 7); until a probe exists nothing is `confirmed`. Class `informational` is used when no concern follows (for example a launcher activity must be exported).
- Never produced: "vulnerability", exploitability, severity ratings, a statement that data is sensitive (only that a NAME has a sensitive shape), a statement that code issued a request, or that an unmatched or unexercised item is unused.
- Fields on every finding: rule id, plain-language statement, subject ids, evidence chain (references, seal status, resolved or not), identity scope (build link: verified, inferred R4, unverified), preconditions, reproducibility (`not_attempted` / `reproduced` / `not_reproduced` with the probe record), potential impact (qualitative, "if the precondition holds", with its basis, never rated), confidence (documented table: it drops for qualified identity, unsealed inputs, unknown attribution, weak match classes, incomplete coverage), limitations (inherited and listed).
- Observed: manifest and platform facts, permission state, exchange metadata, storage structure. Inferred: sensitivity from names, auth gates, static-to-runtime matches, build continuity. Not observed (stated as such): behavior when an entry point is invoked, exploit success, data content, impact.

## 7. Authorization and access
- The proposed Phase 13 core is offline and read-only on existing evidence: no device, host, network or application involvement, no new collection, protected evidence never opened, metadata only. It needs no authorization beyond reading the named evidence directories (same as Phase 12). Application-specific exceptions stay in external policy files.
- Anything active is OUT of the core: invoking an exported component with an intent, opening a deep link, extracting a backup, reading stored values, probing TLS behavior. Each would need your per-operation authorization, an owner-controlled fixture or app, and recorded evidence, and is the only route to `confirmed`. I propose to leave active confirmation probes as a later, separately approved step and to list candidate probes per finding as `suggested_confirmation` (text only).
- Privacy: findings hold identifiers, names, counts and references; the report states that metadata can be sensitive and is not claimed safe to share.

## 8. Focused validation plan
1. Synthetic mini-models for every rule S1 to S7, with expected findings, classes and preconditions; mutants that would over-classify (a hypothesis reported as confirmed, "vulnerability" wording, a concern without evidence, an unqualified finding on unverified identity) must fail `check`.
2. Controlled fixtures with designed properties (authlab for gates and login boundaries, netlab for cleartext, sensitive-named endpoint and attribution, statelab for storage) to confirm each rule fires only where the design says; this uses existing fixture evidence, not new capture.
3. Real Now in Android model (the Phase 12 model `08-model-v4`): the report's inventory counts compared independently with the manifest (exported components, filters, flags), the permission inventory and the storage snapshots; every finding traced through its evidence chain with an independent script (the roadmap's validation: review each finding's evidence chain).
4. Determinism (same model, same bytes), identity scoping (findings never merge builds or devices), privacy lint (no values, bodies, tokens), and a check that unmatched, unexercised or unobserved items are never described as unused or safe.
5. Suite registered as `surface`; no live tests, no broad campaign.

## 9. Decisions needed from you
1. Meaning of `confirmed`: my recommendation is the two-axis rule above (fact observed and concern reproduced by an authorized probe), so nothing is confirmed in the offline core. Alternative: allow `confirmed` for a surface FACT only. Which?
2. May the core stay offline-only, with active confirmation probes deferred to a separately approved step (recommended)?
3. Which evidence slice for the representative report: the Phase 12 Now in Android model (recommended) plus the three controlled fixtures for rule validation?
4. Wording: may reports use "potential concern" and "hypothesis" and never "vulnerability" (recommended, per ADR-ME-005)?
5. Sensitive-name patterns: a small generic external policy file (recommended) or none (S6 then reports storage structure only)?
6. Should Phase 12 backlog items (B1 installation marker, B2 apk hash, B3 sealing, B4 to B6) be done first, in parallel, or stay backlog? My view: stay backlog; findings simply inherit the identity limits.
