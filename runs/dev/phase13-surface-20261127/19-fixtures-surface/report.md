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
- surface items (observed facts and inferred indicators): 13
- concern hypotheses: 2
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 15
- by classification: {"concern_hypothesis": 2, "inferred_indicator": 8, "observed_fact": 5}
- results with qualifications: 12; with unsealed or unverified-seal evidence: 6
- precondition statuses across hypotheses: {"supported": 3, "unknown": 5}
- rule notes: {"S4_event_records_dry_run_not_performed": 0, "S4_permission_records_read": 0, "S4_sensitive_or_dangerous_among_them": 0, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 3; hypotheses: 0)

### Surface items (facts and indicators)
- **S1:308cbe7f8ac5dfcd** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 1 intent filter(s); enabled: true
  - scope: build: build me.fixture.netlab apk 03d1ed0193e8
  - evidence: 1 reference(s), sealed_only
- **S1:a070a100ffc91e24** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 1 intent filter(s); enabled: true
  - scope: build: build me.fixture.statelab apk 2f14c35fc7e1
  - evidence: 1 reference(s), sealed_only
- **S1:d499f7ceee422bde** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 1 intent filter(s); enabled: true
  - scope: build: build me.fixture.authlab apk 6f354650cf18
  - evidence: 1 reference(s), sealed_only

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 0; hypotheses: 0)

## S3: authentication boundaries (Phase 8 inferred gates; none recorded is not evidence that none exist)
(surface items: 6; hypotheses: 0)

### Surface items (facts and indicators)
- **S3:365633620adf15ab** [inferred_indicator] workflow session expiry records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated
- **S3:7ee488f9ed5d78ee** [inferred_indicator] workflow login success records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated
- **S3:7fbbcc2173148ad2** [inferred_indicator] workflow session expiry records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated
- **S3:e446c25dedfdf5bb** [inferred_indicator] workflow login success records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated
- **S3:eca996f9008b475c** [inferred_indicator] workflow login failure records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated
- **S3:f4298ef1cef439ab** [inferred_indicator] workflow session expiry records an authentication gate or auth-related screen (gated_navigation); recorded by an earlier phase as an inference from screen signals
  - scope: package: me.fixture.authlab
  - qualifications: evidence includes input(s) that are not integrity-verified (unsealed): their current digest does not verify them retrospectively | inferred by the workflow phase; the source run's build link is not established by the workflow
  - evidence: 1 reference(s), includes_unsealed_or_unverified_seal; to resolve: an owner-reviewed workflow with the gate annotated

## S4: permission behavior (recorded permission states, sensitive categories)
(surface items: 0; hypotheses: 0)

Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.

## S5: API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)
(surface items: 4; hypotheses: 2)

### Surface items (facts and indicators)
- **S5:29df1bc43d864d12** [inferred_indicator] the query name 'token' of an observed endpoint matches the name pattern token_like: an indicator from the NAME only; no value was read
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - qualifications: the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: review of the value in an authorized, protected context (not done here)
- **S5:30b1af0989d6b0e0** [observed_fact] GET http://clientservices.googleapis.com:80/chrome-variations/seed was observed in 1 run(s); transport: cleartext http; decryption recorded: {"failed": 1}
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - qualifications: attribution to the application is not established (recorded: {"unknown": 1}) | the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S5:4ad0a951782ba26c** [inferred_indicator] an exchange with endpoint GET http://netlab.test/api/items/42 overlapped the time of action A0001 (tap) of run me-20261123T022618-af278573 (source label: directly_correlated; timing only: the action is not shown to have caused it)
  - scope: run: me-20261123T022618-af278573
  - qualifications: clock uncertainty 0.91 s | timing association is not causation
  - evidence: 1 reference(s), sealed_only; to resolve: an authorized, repeated, controlled action with the capture running
- **S5:c8a8e05b23a3edea** [observed_fact] GET http://netlab.test:18081/api/items/42 was observed in 1 run(s); transport: cleartext http; decryption recorded: {"plain_http": 1}
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - qualifications: the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)

### Concern hypotheses (potential concerns to examine; not findings)
- **S5:4de177771cc85ef7** [concern_hypothesis] cleartext http traffic to clientservices.googleapis.com was observed: a potential concern to examine, not a finding
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - preconditions: the endpoint was observed over cleartext http (supported); the traffic belongs to the application (unknown); the traffic carries sensitive data (unknown); an attacker can observe or alter the network path (unknown)
  - potential impact: If the traffic carries sensitive data and an attacker can observe or alter the path, that data could be exposed or changed (conditional: content and path not assessed).
  - qualifications: attribution to the application is not established (recorded: {"unknown": 1}) | the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: an owner-reviewed note of what this traffic carries (without copying it here); attribution of the exchange to the application
- **S5:9dc0dc21f46252a3** [concern_hypothesis] cleartext http traffic to netlab.test was observed: a potential concern to examine, not a finding
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - preconditions: the endpoint was observed over cleartext http (supported); the traffic belongs to the application (supported); the traffic carries sensitive data (unknown); an attacker can observe or alter the network path (unknown)
  - potential impact: If the traffic carries sensitive data and an attacker can observe or alter the path, that data could be exposed or changed (conditional: content and path not assessed).
  - qualifications: the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: an owner-reviewed note of what this traffic carries (without copying it here); attribution of the exchange to the application

## S6: storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)
(surface items: 0; hypotheses: 0)

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:1539f15e8e30fdf8** (unexplored UI) run me-20261113T050149-a8fa9d38: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 17 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:46d8736820cc0586** (permission behavior) no permission inventory was among the supplied evidence: permission behavior was not assessed; to resolve: a permission inventory collected with the application installed
- **S7:4c16bf33fa6f8156** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:4d4a1f13ddf8e5d2** (unexplored UI) run me-20261123T022618-af278573: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 8 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:61648013c751bdd7** (components without runtime evidence) 3 of 3 activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use; to resolve: exploration that reaches them, or an authorized invocation
- **S7:75cb9225034f6609** (unexplored UI) run me-20261113T050006-2290a7e8: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 9 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:767e8b9177938a5a** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/netlab/comparison.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:7dbd7df6d0a5530a** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-failure/workflow.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:98ac4de1897d9fb3** (unexplored UI) run me-20261113T050830-378c27be: result partial_unresolved_or_blocked; 0 unresolved scroll regions, 0 blocked frontiers, 16 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:ac2351ed4a2de5de** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:af9829764272b6a1** (network capture limits) run me-20261123T022618-af278573: target HTTPS state 'no_target_traffic_observed'; 0 direct connection(s) that may have bypassed the capture; 0 possible pinning indicator(s): traffic outside the capture is not observed; to resolve: an authorized capture configuration that covers the remaining traffic
- **S7:cd3817ff376ac920** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/login-success/workflow.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:de62135f7a72f2d4** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/session-expiry/workflow.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:e37e94f44aca7d01** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:f1c7a891136764ce** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

