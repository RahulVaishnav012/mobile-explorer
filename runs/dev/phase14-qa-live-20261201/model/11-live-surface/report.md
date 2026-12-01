# Attack surface report (offline, read-only)

This is an INVENTORY with labelled hypotheses. It is not a list of vulnerabilities and not a security assessment.

## Read this first
- nothing in this output is classified as a vulnerability
- no reproduction evidence supplied: no result is reproduced behaviour
- the word 'confirmed' is not used as a class: a declaration and a concern are different things
- absence of evidence is never read as safe, unused or not vulnerable
- no component was invoked, no link opened, no stored value read, no backup extracted and no protected evidence opened
- metadata can be sensitive: review before sharing; not claimed safe to share

## Classes
- **observed_fact**: a declaration or measurement in a source record; a declaration is not a verified behaviour
- **inferred_indicator**: an inference or a name-shape indicator; inherited inference stays inference
- **concern_hypothesis**: a potential concern whose preconditions are not all evidenced; impact is conditional; NOT a proven security finding
- **reproduced_behaviour**: behaviour reproduced in an existing, explicitly authorized reproduction record (none is created by this layer)

## Counts
- surface items (observed facts and inferred indicators): 2
- concern hypotheses: 0
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 3
- by classification: {"inferred_indicator": 1, "observed_fact": 1}
- results with qualifications: 1; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {}
- rule notes: {"S4_event_records_dry_run_not_performed": 0, "S4_permission_records_read": 0, "S4_sensitive_or_dangerous_among_them": 0, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 1; hypotheses: 0)

### Surface items (facts and indicators)
- **S1:d499f7ceee422bde** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 1 intent filter(s); enabled: true
  - scope: build: build me.fixture.authlab apk 6f354650cf18
  - evidence: 2 reference(s), sealed_only

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 0; hypotheses: 0)

## S3: authentication boundaries (Phase 8 inferred gates; none recorded is not evidence that none exist)
(surface items: 1; hypotheses: 0)

### Surface items (facts and indicators)
- **S3:65b0226a443c66cf** [inferred_indicator] workflow registration-live-20261201 records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), sealed_only; to resolve: an owner-reviewed workflow with the gate annotated

## S4: permission behavior (recorded permission states, sensitive categories)
(surface items: 0; hypotheses: 0)

Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.

## S5: API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)
(surface items: 0; hypotheses: 0)

## S6: storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)
(surface items: 0; hypotheses: 0)

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:46d8736820cc0586** (permission behavior) no permission inventory was among the supplied evidence: permission behavior was not assessed; to resolve: a permission inventory collected with the application installed
- **S7:b1bdfee8af0a4912** (unexplored UI) run me-20261201T002226-1e292a0d: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:e38cd25d080e24b9** (components without runtime evidence) 1 of 1 activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use; to resolve: exploration that reaches them, or an authorized invocation

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

