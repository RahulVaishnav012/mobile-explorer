# Phase 12 scope and evidence: Unified Relationship Model

Status: **COMPLETE** (closed 2026-11-27 by the owner within the demonstrated scope with the qualifications in section 8, DEC-125). Earlier text kept unchanged. Started 2026-11-26 (DEC-122). Application-independent: no UI, upload flow or device selector is assumed (`ARCHITECTURE.md`, consumers and interfaces).

## 1. What was built
`mobile-explorer/scripts/me_model.py` and `me.py model build|check|trace|query` (reference: `mobile-explorer/reference/relationship-model.md`). Offline, read-only on every input, JSON/JSONL, existing dependencies only (`me_report.verify_run` and the `me.static-integrity/1` record for seals, `me_redact` secret shapes). Output goes to a NEW directory: `model.json`, `entities.jsonl`, `relationships.jsonl`, `observations.jsonl`, `evidence.jsonl`, `contradictions.jsonl`, `unresolved.jsonl`, `build-info.json`.
Current schemas were read from the evidence, not taken from the proposal: runs `me.run/1`, `me.state/2`, `me.capture/1`, `me.transition/1`, `me.traversal/2`, `actions.jsonl`; network `me.network/2`, `me.network.correlation/2`, `me.api-inventory/1` (flows `flows.jsonl` with protected `full_ref`); `me.platform/1`; `me.permissions/1`; `me.lifecycle/1`; `me.storage-snapshot/1`, `me.storage-diff/1`; `me.workflow/1`; `me.static-analysis/1`; `me.integrity/1` and `me.static-integrity/1`.

## 2. Requirement-to-evidence table
| Requirement | Where it is met | Evidence |
|---|---|---|
| Application-independent model linking existing evidence; no UI assumption | `me_model.py`; types and keys in `model.json`; `ARCHITECTURE.md` reworded | reference doc; test G10 |
| Reuse schemas, integrity checks, resolvers | `me_report.verify_run`, static integrity record, locator resolution against the source files | real model: 34 evidence files sealed_verified, 2 unsealed |
| Representative evidence: Now in Android, selected by identity checks; no WTCrew; no new device evidence | input manifest (section 3) | `runs/dev/phase12-model-20261126/inputs-nia.txt`, `build_nia.sh` |
| No silent merge of builds, users, devices, runs; missing identity qualified or unresolved | separate weaker entities, rule R0 `possibly_same_as` (unverified, qualified), `run_possibly_of_build`, `unresolved.jsonl`, identity contradictions | tests G2, G3; real model: 2 builds, 4 devices, 3 qualified identity links |
| Commands build, check, trace, minimal read-only query (predefined filters) | `me.py model` | tests G6, G10; examples in `runs/dev/phase12-model-20261126/examples/` |
| Deterministic IDs from documented keys; identity separate from observations and timestamps | `ENTITY_TYPES` keys; `observations.jsonl` | test G1; real rebuild in reversed input order: 7 files byte-identical |
| No merge by label; run-local ids scoped | key fields include `run`; only exact canonical key equality merges | test G2 (equal labels and fingerprints across runs stay separate) |
| Every claim keeps source, timestamps, evidence state, identity scope; absent/unknown/unsupported/not-observed distinct | relationship `state`, `qualified`, `scope`, `evidence`; observation `value_state`, `ts` | test G7; real model: 193 present, 8 unknown, 1 not_observed |
| Small documented inference rules with premises; timing never causation | R0, R1, R2; `causation: not_established` enforced by `check` | tests G4, G6; real model: 8 inferred, each with rule and premises |
| Contradictions visible; unresolved evidence reported, claim not presented as verified | `contradictions.jsonl`; trace/query `evidence_resolved`; `check` reports unresolved references | tests G5, G7; real tamper demo (`04-tamper-demo-real-model-copy`: digest mismatch, exit 70) |
| Security observations and QA tests placeholders only | entity and link types `concerns`, `supports`; none created | test G8; real model has none |
| Privacy: no bodies, credentials, tokens, app data, keys; protected evidence by id; not claimed safe | forbidden field names and secret-shape lint; flows by `flow:ID` never opened; typed-input labels not copied | tests G8; `check` notes |
| Validation: determinism, stable identity, isolation, consistency, valid/invalid evidence, tampered digests, duplicate ids, invalid relationship types, inferences without premises, observed claims without evidence, query and trace | tests G1-G10 | `tests/phase12/test_model_offline.py` |
| Independent comparison with sources; legitimate differences explained | `runs/dev/phase12-model-20261126/compare_counts.py` | `compare-02.txt`: 0 differences in 20 comparisons |
| Honest seal status | each input and evidence file has a seal state | 2 inputs unsealed (storage diff, workflow) and reported as such |

## 3. Input manifest (selected by package and build identity checks)
All inputs are Now in Android (`com.google.samples.apps.nowinandroid.demo.debug`). Identity as recorded: the static inventory and the platform inventory on emulator-5554 carry the same apk hash (`5a3ac7e9...`, version 0.1.2 code 8); the emulator-5556 evidence carries version 0.1.2 code 8 from a lifecycle record without an apk hash (version-only identity). The runs record only the package. Other Now in Android runs exist and were not used (selection is one coherent slice, not an exhaustive load).
| Kind | Path under `runs/dev/` | sha256 (12) | Seal |
|---|---|---|---|
| static | phase11-static-20261124/14-fixtures-final/nia/inventory.json | 959215932119 | sealed_verified (me.static-integrity/1) |
| platform | phase7-nia-20261104/live/runs/me-20261104T070957-e4802f77/device/platform.json | 2bd1dfca0227 | sealed_verified |
| permissions | phase7-nia-20261104/live/runs/me-20261104T071003-dd505ca2/device/permissions.json | 8c36b3919657 | sealed_verified |
| run (emulator-5554) | phase7-nia-20261104/live/runs/me-20261104T071039-2f902613 | b92ac08531f5 | sealed_verified |
| run (emulator-5554) | phase8-validation-20261113/live/runs/me-20261116T022257-94379497 | de20bc20e004 | sealed_verified |
| workflow | phase8-validation-20261113/live/workflows/nia-follow-bookmark-saved/workflow.json | ff915ef1ee37 | unsealed |
| run + network (emulator-5556) | phase9-network-20261117/gate-g/runs/me-20261120T053337-b478cdf0 | fc3c2bf1abd9 | sealed_verified |
| run (emulator-5556) | phase10-storage-20261124/05-follow-unfollow-B/me-20261124T013704-ab7d7d6f | a6de11b170c8 | sealed_verified |
| lifecycle (identity, emulator-5556) | phase10-storage-20261124/05-follow-unfollow-B/me-20261124T013853-15f5abde/lifecycle/operation.json | e78f58a459ef | sealed_verified |
| storage-snapshot B1, B2 | phase10-storage-20261124/05-follow-unfollow-B/me-20261124T013853-15f5abde/storage/snapshot-B1-before-following.json; .../me-20261124T014119-610e6c64/storage/snapshot-B2-after-follow-confirmed.json | 34931f8759a5; 0ab59209bb4f | sealed_verified |
| storage-diff | phase10-storage-20261124/05-follow-unfollow-B/analysis/diff-follow-window/storage-diff.json | cf27a6b6002f | unsealed |
Result (`runs/dev/phase12-model-20261126/02-nia-model`): 161 entities, 301 relationships (287 observed, 8 inferred, 7 unverified; 24 qualified), 202 observations, 36 evidence files, 0 contradictions, 0 unresolved; `check --root`: 0 problems, 872 references resolved, 4 protected references not opened. The first build (`01-nia-model-SUPERSEDED-first-build`, kept) was replaced after two corrections: static analyses use a second integrity record (`me.static-integrity/1`), reported as unreadable by the first version; and the diff loader's claims collided (items reported in both sections of the diff). A superseded `examples-SUPERSEDED-old-field-names` folder is also kept (the trace field was renamed `evidence_resolved` so that resolved evidence is never read as a verified claim).

## 4. Legitimate count differences (compare-02.txt)
Actions 15 but action_to_state 11: an action without a recorded destination state has no to-link. Components 32 from two sources (platform and static) of the same build: one union. Devices 4 for 2 serials: each serial has a strong (properties known) and a weaker (serial only) identity, linked as unverified. storage_item 73 for 146 snapshot entries: the same path in two snapshots is one entity with one observation per snapshot. diff_reports_change 5: one path appears in both the files and the preferences sections.

## 5. Limits and remaining gaps
- A run's build is never established from the run: all run-to-build links are unverified and qualified (the runs record only the package).
- Static references (URLs) are not linked to observed endpoints; endpoint attribution to the application stays as recorded (unknown). Not implemented in this phase.
- No timing association exists in the real model because the one network run's correlation had no linked events (recorded as not_observed); the timing path is covered by synthetic tests only.
- Two inputs are unsealed (storage diff, workflow) and are labelled so; their evidence resolves but cannot be integrity-verified.
- Building hashes the files that an existing integrity record lists, including a run's redacted `flows.jsonl`; protected flow bodies are not read.
- The privacy check is heuristic; metadata (hosts, paths, counts, timestamps) can be sensitive; the model is not claimed safe to share.
- Not done by design: Phase 13 and 14 classification, any UI, new device evidence.

## 6. Follow-up (2026-11-27, DEC-123): correlation, static-to-runtime links, build identity, unsealed inputs
Phase 12 stays IN_PROGRESS; Phase 13 not started. Evidence: `runs/dev/phase12-model-20261126/` (inputs-v3.txt, build_v3.sh, `06-model-v3`, `07-model-v3-rebuild-reversed-order`, check-06.json, compare-06.txt, trace-new-06.txt; the first v3 build `05-model-v3-SUPERSEDED-first-static-refs` and everything earlier are kept).

### 6.1 Real correlation evidence (gap 1)
The controlled fixture `me.fixture.netlab` (run `phase9-network-20261117/gate-h/runs/me-20261123T022618-af278573`, sealed, with its recorded association and an existing static/runtime comparison) was added in its own identity scope next to Now in Android. Imported and independently traced: the source class (`directly_correlated`), its reasons, the event time basis (`capture_host_clock`), the clock uncertainty (0.91 s), lookback and settle windows, the source's own meaning sentence, the action label, the endpoint attribution (`verified`), the status code, and the capture's limitation statements and clock basis (run-level observations). The source records no confidence value: the claim says `not_recorded_by_source`. `association: timing_only`, `causation: not_established`; `check` rejects any other value. No fixture entity is linked to a Now in Android entity (same family ids in different packages are not linked; R1 now also requires the same package, which a review of this round showed it did not).
### 6.2 Static references to endpoints (gap 2, rule R3)
New entity `static_reference` (static presence in the files of one build) and relationship `static_reference_matches_endpoint` with classes exact, pattern, path_only, host_only; compatible package required; build compatibility through R4 chains; qualified when the build link or the attribution is not established; premises, rule and three uncertainty statements on every match; static presence and observed runtime are separate claim fields; existing comparison records (`static-compare` input) are carried as informational corroboration (they leave unattributed runtime endpoints out of their `static_and_runtime` states, which the claim says). Real result: 237 static references in two builds, 3 matches (netlab: one path_only pattern, one host_only; Now in Android: one host_only), 233 references without a match, none of them called unused. The netlab path match and host match agree with the existing comparison (`static_and_runtime`); the Now in Android host match is `static_only` in the existing comparison because that comparison excludes unattributed endpoints: both facts are recorded.
### 6.3 Build identity (gap 3, rule R4)
Why every run-to-build link was qualified: the runs record only the package, and the first version used only identity records on the same device as unverified candidates. Investigation of the existing sealed records: the platform record carries the apk hash, the install path token (Android assigns a new random directory name per installation) and the package's last update time; later lifecycle records carry the token and last update time. Where an identity record with the hash precedes a run, a later record follows it, and every loaded record between them shows the same marker, installation continuity is defensible without using the version: R4 (inferred, with stated uncertainty: the marker is an Android installation property, only loaded records are considered). Result: 4 of 6 runs have an R4 continuity inference (emulator-5556: three Now in Android runs, token plus last update time; emulator-5554: one run, last update time only because the older platform record has no install token, so it is qualified and weaker). These are inferences, not verified builds (see section 7). Not chained, and still qualified: the Phase 8 run on emulator-5554 (no identity record after it exists in the project evidence) and the netlab fixture run (no identity record for its build exists, matching the existing comparison's `qualified_package_name_only`). Version alone never creates a link (tested).
Smallest future evidence-recording improvement (PROPOSED, a cross-phase change, NOT made): record in each run's `manifest.json`, at start and end, the installation marker of the target (install path token and last update time from `dumpsys package`, read-only and cheap). This would make an R4 continuity inference possible far more often and shrink the unobserved gaps, but it would still be an inference: it would not guarantee exact build identity. Exact identity would need the hash of the installed apk recorded by the run itself (costlier, a separate decision). Optional: have `apk-info`/`platform` always record the hash; seal workflow and diff outputs when they are written.
### 6.4 Unsealed inputs (gap 4)
The workflow, the storage diff and the two comparison records are unsealed. They were not changed. `model.json` lists each with its CURRENT digest, the sources it states for itself (the workflow's source run and recorded integrity hash, checked against the sealed source run; the diff's snapshot labels and action references) and a note that building or sealing the model does not verify the originals. `check` reports claims by seal basis: 1,436 claims rest only on sealed evidence, 21 include an unsealed or unverified-seal input. Representative traces in this round use sealed inputs.
### 6.5 Validation
Suite `model` 15 of 15 (G11 correlation import, G12 R3 classes and scope, G13 R4 and what breaks it, G14 unsealed inputs, G15 invalid forms rejected); two mutants of the new rules were caught. Independent tracing of every new real relationship to its source files (`trace_new_relationships.py`): 0 failures; independent counts (`compare_counts_v3.py`): 0 differences; real model: 413 entities, 578 relationships (549 observed, 22 inferred: R1 1, R2 14, R3 3, R4 4; 7 unverified; 35 qualified), 0 contradictions, 3 unresolved (each with its reason), `check --root` 0 problems with 1,788 references resolved and 10 protected references not opened; rebuild in reversed input order is byte-identical. Zero consistency errors does not imply verified identity, exhaustive coverage or proven causation (`meaning_of_ok`).
### 6.6 Updated requirement-to-evidence table (changes to section 2)
| Requirement | Status now | Evidence |
|---|---|---|
| Timing/correlation import path exercised with real controlled-fixture evidence, separate scope, labels kept | demonstrated | 6.1; G11; trace-new-06.txt |
| Static-reference to endpoint relationship, compatible scope, three classes (plus path_only), premises and uncertainty | demonstrated | 6.2; G12; trace-new-06.txt |
| Build identity: defensible chain where records allow, otherwise qualified | demonstrated for 4 of 6 runs; the rest qualified with the missing evidence named | 6.3; G13 |
| Unsealed inputs recorded honestly | demonstrated | 6.4; G14 |
| Model check results not over-read | clarified in output, reference and docs | `meaning_of_ok`; G14 |
### 6.7 Final review: what remains
Actual defects found and fixed this round: (1) the correlation importer dropped the source's classes, reasons, clock basis and limitations (importer gap); (2) R1 could link an activity to a component of another application by class name alone (latent); (3) static-reference attributes conflicted across duplicate inventory rows (occurrence counts are now observations). No known defect remains.
Missing implementation: none required by the approved scope. Not implemented by design: any statement that code issued a request, Phase 13 and 14 classification, any UI.
Historical evidence limitations (not defects): four unsealed inputs; the Phase 8 run has no later identity record; the netlab fixture run has no identity record for its build; the emulator-5554 chain rests on the last update time alone; the existing comparison records name their network record by id only, so they cannot be matched to a run (used as informational corroboration); the one Now in Android network run selected earlier had no linked events.
Optional improvements for your decision: the run-manifest installation marker (cross-phase, proposed above); sealing workflow and diff outputs at creation; a `query` filter by match class; a stricter policy to hide host_only matches by default (they are weak by definition); loading more existing Now in Android runs.

## 7. Final reporting and rule-strength review (2026-11-27, DEC-124)
Phase 12 stays IN_PROGRESS; Phase 13 not started; no other phase changed; no new collection, no protected body opened. Evidence: `runs/dev/phase12-model-20261126/` (`08-model-v4`, `09-model-v4-rebuild-reversed-order`, check-08.json, reconcile-08.txt, trace-new-08.txt, compare-08.txt; v3 `06-`/`07-` kept as superseded).
### 7.1 Static-reference counts reconcile (real model)
| Category | Count | Meaning |
|---|---|---|
| Inventory rows seen | 239 | Now in Android 229 (228 URLs, 1 pattern) + fixture 10 (3 URLs, 7 path strings) |
| Well-known namespace rows excluded | 0 | none in these two inventories |
| Rows imported | 239 | |
| Unique static references | 237 | 2 duplicate rows of one fixture path collapse (7 path rows give 5 unique) |
| Not matchable | 1 | a pattern with a placeholder host (`https://{host}/%s/%s`): no host or path to compare; classified, not dropped |
| Considered | 236 | 228 Now in Android URLs + 8 fixture references |
| Matched unique references | 3 | 2 host_only, 1 path_only |
| Match relationships | 3 | here one per matched reference; in general one reference can match several endpoints |
| Unmatched unique references | 233 | all of them in applications that had observed endpoints but none matched; 0 belong to an application with no observed traffic. Not claimed unused |
| Pairs excluded for incompatible build evidence | 0 | |
| Heuristic host/IP candidates not imported | 8 | by design (heuristic, not exact strings) |
237 = 1 + 236; 236 = 3 + 233; rows 239 = 239 + 0. The first summary mixed rows, unique references and relationships; the new summary separates them and `check` verifies the identities (a mutated count is rejected). An independent script recomputes every candidate match from the source files: 0 missing, 0 extra, same classes (`reconcile-08.txt`).
### 7.2 Build identity strength (R4)
R4 is inferred and says so: `verification: not_directly_verified`; the text reads "is consistent with having used ...; an inference from bracketing records, not a verification of the apk used". Last-update-time-only chains are qualified and labelled weaker; token-plus-time chains are labelled stronger and are unqualified only in the sense of no missing record, with the uncertainty still stated: installation states between the bracketing records and during the run were not observed, and only the loaded records are considered. The unobserved gaps are recorded in seconds: for the three emulator-5556 runs the time from the earlier record to the run start is 2.9 to 6.8 days and from the run end to the later record 13 seconds to 3.8 days; for the emulator-5554 run 37 seconds and 1 second (last update time only). The four chained runs are NOT described as verified builds anywhere in the model. Static-to-endpoint relationships inherit this: a strong chain adds the uncertainty "R4 continuity inference, not a direct verification"; a weaker chain adds a qualification; no chain or conflicting candidate evidence qualifies or excludes the match.
### 7.3 Match strength and application scope
`match_strength` is explicit (strongest exact, strong pattern, weak path_only, weakest host_only); host_only and path_only are always qualified (`weak match class`); `check` rejects an unqualified weak match or a wrong strength. In the real model all three matches are qualified by their weak class (two host_only, one path_only); in addition the Now in Android host_only match has unestablished attribution (its observing runs have an R4 continuity chain), and the two fixture matches have an unverified build link (their attribution is established). Same-package builds that are demonstrably different (a run chained to another build, or only candidate builds with a different hash or version) cannot create a match, qualified or not (tests G17). Unknown attribution is explicit: `attribution_state: not_established`, an attribution qualification, and "attribution not established" in the text; `check` rejects a mismatch.
### 7.4 Validation
Suite `model` 18 of 18 (new: G16 reconciliation, G17 strength, scope, build evidence and inherited uncertainty, G18 overclaims rejected); mutants of the incompatible-build and weak-class logic were caught; independent reconciliation 0 differences; independent tracing 0 failures (now also R4 wording, strength and gaps); independent counts 0 differences; real model `check --root`: 0 problems, 1,788 references resolved, 10 protected not opened; rebuild in reversed input order byte-identical. `ok` still means only internal consistency.
### 7.5 Original Phase 12 requirement table (roadmap text) with final status
| Roadmap item | Status | Evidence |
|---|---|---|
| Objective: connected application model | demonstrated on Now in Android plus a separate controlled fixture | sections 2, 3, 6 |
| Entities: app, device, state, action, activity, workflow, endpoint, permission, storage, evidence | all present (plus build, component, static reference, run, snapshot, item, diff) | `model.json` counts |
| Relationships | 27 types, documented, endpoint types enforced | `check`; G4 |
| Stable IDs | deterministic from documented keys, identity separate from observations | G1; rebuilds byte-identical |
| Provenance and timestamps | evidence references, seal status, source timestamps in observations | G5; section 6.4 |
| Observed / inferred / unverified distinction | enforced; inferences carry rule, premises, uncertainty | G4, G15, G18 |
| Security observations and QA tests linked to evidence | schema and link types only; nothing classified | G8 |
| Consistency validation | `check` (structure, evidence, privacy lint, reconciliation) | G4, G5, G16, G18 |
| Acceptance: a representative app as a connected, traceable model | Now in Android model: 413 entities, 578 relationships, every claim traceable | 7.4 |
| Validation: consistency checks; trace sample entities to evidence | done, with independent tracing | 7.4 |
### 7.6 Historical evidence limitations (not defects)
Four inputs are unsealed (workflow, storage diff, two comparison records). The Phase 8 run has no later identity record and the fixture run has no identity record for its build: both stay qualified. The emulator-5554 chain rests on the last update time alone. The existing comparison records name their network record by id only. The strong chains have long unobserved gaps before the run (days). The one Now in Android network run selected first had no linked events.
### 7.7 Defects
Fixed this round (reporting and rule strength, none a data-integrity defect): the static-reference summary conflated rows, unique references and relationships; R4's wording ("used") overstated, last-update-only chains were not marked weaker, and R3 did not inherit the chain strength; weak match classes were not always qualified; candidate build evidence that conflicted with the static build did not exclude a match for unchained runs. Actual remaining defect: none known.
### 7.8 Proposed improvements, not made (other phases not changed)
The run-manifest installation marker (it would make R4 inferences possible more often; it would not guarantee exact identity) and sealing workflow and diff outputs when they are written. Also optional: a `query` filter by match class; hiding host_only matches by default.

## 8. Closure (2026-11-27, DEC-125)
The owner approved closing Phase 12 within its demonstrated scope. No test was rerun for the closure; the evidence is the checks recorded in sections 3 to 7 (suite `model` 18 of 18, independent reconciliation, tracing and counts with 0 differences, real model `08-model-v4` with `check --root` 0 problems, byte-identical rebuild).
### 8.1 Retained qualifications
1. Model consistency and resolved references do not establish exhaustive coverage, verified identity or causation.
2. R4 build continuity remains inferred, including its unobserved gaps and the weaker last-update-time-only case.
3. All three demonstrated static-to-endpoint matches are weak (two host_only, one path_only) and qualified.
4. Unknown endpoint attribution remains explicit.
5. Four historical inputs are unsealed (workflow, storage diff, two comparison records); their current digests do not retrospectively verify them.
6. Missing historical build-identity evidence remains recorded (the Phase 8 run has no later identity record; the fixture run has none for its build).
7. Security observations and QA tests are link and schema placeholders only; nothing is classified (Phases 13 and 14).
8. Protected evidence was not opened; model metadata still requires privacy review before sharing and is not claimed safe to share.
### 8.2 BACKLOG (proposed improvements; NOT implemented, NOT completed functionality)
- B1 Run-manifest installation marker (cross-phase change to the run recorder): record the target's install path token and last update time at run start and end. It would make R4 continuity inferences possible more often and shrink the unobserved gaps; it would not guarantee exact build identity.
- B2 Record the hash of the installed apk with each run (cross-phase, costlier): the only route to direct build identity for a run.
- B3 Seal workflow and storage-diff outputs when they are written (cross-phase), so future inputs are not unsealed.
- B4 `model query` filter by match class.
- B5 Hide host_only matches by default in views of the model.
- B6 Load more existing Now in Android runs into a model.
Superseded and historical outputs are kept: `01-nia-model-SUPERSEDED-first-build`, `examples-SUPERSEDED-old-field-names`, `05-model-v3-SUPERSEDED-first-static-refs`, `06-`/`07-` (v3), `02-` to `04-`, and every source run.
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              