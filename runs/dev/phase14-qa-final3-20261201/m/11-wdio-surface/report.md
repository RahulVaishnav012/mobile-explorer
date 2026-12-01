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
- surface items (observed facts and inferred indicators): 4
- concern hypotheses: 3
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 4
- by classification: {"concern_hypothesis": 3, "observed_fact": 4}
- results with qualifications: 0; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {"supported": 4, "unknown": 6}
- rule notes: {"S4_event_records_dry_run_not_performed": 0, "S4_permission_records_read": 0, "S4_sensitive_or_dangerous_among_them": 0, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 2; hypotheses: 1)

### Surface items (facts and indicators)
- **S1:dee12fbb28a726ce** [observed_fact] receiver ProfileInstallReceiver is declared exported (explicit); it is guarded by the permission android.permission.DUMP; 4 intent filter(s); enabled: true
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - evidence: 2 reference(s), sealed_only
- **S1:fc0ba1a75989333c** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 2 intent filter(s); enabled: true
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - evidence: 2 reference(s), sealed_only

### Concern hypotheses (potential concerns to examine; not findings)
- **S1:0554b337d9e86714** [concern_hypothesis] activity MainActivity is exported without a guarding permission: a potential concern to examine, not a finding
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - preconditions: the component is enabled in the manifest (supported); another application on the device can reach the component (unknown); the component acts on externally supplied data in a way that matters (unknown)
  - potential impact: If another application can reach it and it processes supplied data unsafely, this entry point could be a way into the application (conditional: behavior not examined).
  - evidence: 2 reference(s), sealed_only; to resolve: an authorized, recorded invocation of the entry point from another application on an owner-controlled device, and review of how it handles the data it receives

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 1; hypotheses: 1)

### Surface items (facts and indicators)
- **S2:bbf98e04112db112** [observed_fact] activity MainActivity declares a deep link filter (schemes: exp+wdiodemoapp, wdio; hosts: none; browsable: True); declared, not exercised in the supplied evidence
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - evidence: 2 reference(s), sealed_only

### Concern hypotheses (potential concerns to examine; not findings)
- **S2:6f2826be7711681f** [concern_hypothesis] a browsable deep link reaches MainActivity: a potential concern to examine, not a finding
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - preconditions: the link filter is declared on the component (supported); the component is exported (supported); the host is verified for this application (so other applications cannot claim it) (unknown); the handler processes the URL or its parameters in a way that matters (unknown)
  - potential impact: If other applications or web pages can open it with attacker-influenced data and the handler trusts that data, the link could be a way into the application (conditional: never opened or tested).
  - evidence: 2 reference(s), sealed_only; to resolve: an authorized, recorded opening of the link on an owner-controlled device and review of the handler; a record of the link verification state

## S3: authentication boundaries (Phase 8 inferred gates; none recorded is not evidence that none exist)
(surface items: 0; hypotheses: 0)

## S4: permission behavior (recorded permission states, sensitive categories)
(surface items: 0; hypotheses: 0)

Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.

## S5: API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)
(surface items: 0; hypotheses: 0)

## S6: storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)
(surface items: 1; hypotheses: 1)

### Surface items (facts and indicators)
- **S6:3a5ace091ad4723a** [observed_fact] the manifest of build com.wdiodemoapp apk fe1d605ce099 declares allowBackup=true
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - evidence: 1 reference(s), sealed_only

### Concern hypotheses (potential concerns to examine; not findings)
- **S6:153bb03939708687** [concern_hypothesis] allowBackup=true is declared for build com.wdiodemoapp apk fe1d605ce099: a potential concern to examine (often expected for a development build), not a finding
  - scope: build: build com.wdiodemoapp apk fe1d605ce099
  - preconditions: the flag allowBackup=true is declared (supported); a build with this flag is installed where an attacker has access (unknown); the application stores data worth protecting (unknown)
  - potential impact: If an attacker can obtain a backup of the application's data, stored data could be read outside the application's protection (conditional: backup path and data not assessed).
  - evidence: 1 reference(s), sealed_only; to resolve: the intended build type and distribution of this build; an authorized review of what the application stores

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:46d8736820cc0586** (permission behavior) no permission inventory was among the supplied evidence: permission behavior was not assessed; to resolve: a permission inventory collected with the application installed
- **S7:5e7fcae0789183fa** (auth boundaries) no workflow evidence was supplied: authentication boundaries were not assessed; to resolve: recorded workflows across the login and gated screens
- **S7:7c5a2b7e55b6cb9b** (components without runtime evidence) 3 of 3 activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use; to resolve: exploration that reaches them, or an authorized invocation
- **S7:ff7728d002c1c7e9** (unexplored UI) run me-20261201T043722-fcbf275c: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 17 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

