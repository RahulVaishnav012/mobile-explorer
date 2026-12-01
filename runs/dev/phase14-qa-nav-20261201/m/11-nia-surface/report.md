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
- surface items (observed facts and inferred indicators): 33
- concern hypotheses: 6
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 4
- by classification: {"concern_hypothesis": 6, "inferred_indicator": 23, "observed_fact": 10}
- results with qualifications: 23; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {"supported": 7, "unknown": 12}
- rule notes: {"S4_event_records_dry_run_not_performed": 0, "S4_permission_records_read": 0, "S4_sensitive_or_dangerous_among_them": 0, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 7; hypotheses: 3)

### Surface items (facts and indicators)
- **S1:0b514cd8326aa915** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 2 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:219ac3ff82d0256f** [observed_fact] activity ComponentActivity is declared exported (explicit); no permission is declared on it; 0 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:555c5151b798d4c3** [observed_fact] receiver DiagnosticsReceiver is declared exported (explicit); it is guarded by the permission android.permission.DUMP; 1 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:759d84ce579fcba8** [observed_fact] activity PreviewActivity is declared exported (explicit); no permission is declared on it; 0 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:8ea90f7c4cb8b81e** [observed_fact] service SystemJobService is declared exported (explicit); it is guarded by the permission android.permission.BIND_JOB_SERVICE; 0 intent filter(s); enabled: a resource reference that was not resolved
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:a677ee0c50404a01** [observed_fact] receiver ProfileInstallReceiver is declared exported (explicit); it is guarded by the permission android.permission.DUMP; 4 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:d39de691e3b03e86** [observed_fact] receiver TracingReceiver is declared exported (explicit); it is guarded by the permission android.permission.DUMP; 1 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only

### Concern hypotheses (potential concerns to examine; not findings)
- **S1:1419c9dbf3f07e89** [concern_hypothesis] activity PreviewActivity is exported without a guarding permission: a potential concern to examine, not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - preconditions: the component is enabled in the manifest (supported); another application on the device can reach the component (unknown); the component acts on externally supplied data in a way that matters (unknown)
  - potential impact: If another application can reach it and it processes supplied data unsafely, this entry point could be a way into the application (conditional: behavior not examined).
  - evidence: 2 reference(s), sealed_only; to resolve: an authorized, recorded invocation of the entry point from another application on an owner-controlled device, and review of how it handles the data it receives
- **S1:1615561fad5864ba** [concern_hypothesis] activity ComponentActivity is exported without a guarding permission: a potential concern to examine, not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - preconditions: the component is enabled in the manifest (supported); another application on the device can reach the component (unknown); the component acts on externally supplied data in a way that matters (unknown)
  - potential impact: If another application can reach it and it processes supplied data unsafely, this entry point could be a way into the application (conditional: behavior not examined).
  - evidence: 2 reference(s), sealed_only; to resolve: an authorized, recorded invocation of the entry point from another application on an owner-controlled device, and review of how it handles the data it receives
- **S1:da799b84c250027d** [concern_hypothesis] activity MainActivity is exported without a guarding permission: a potential concern to examine, not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - preconditions: the component is enabled in the manifest (supported); another application on the device can reach the component (unknown); the component acts on externally supplied data in a way that matters (unknown)
  - potential impact: If another application can reach it and it processes supplied data unsafely, this entry point could be a way into the application (conditional: behavior not examined).
  - evidence: 2 reference(s), sealed_only; to resolve: an authorized, recorded invocation of the entry point from another application on an owner-controlled device, and review of how it handles the data it receives

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 1; hypotheses: 1)

### Surface items (facts and indicators)
- **S2:7be8b5e723d2a4db** [observed_fact] activity MainActivity declares a deep link filter (schemes: https; hosts: www.nowinandroid.apps.samples.google.com; browsable: True); declared, not exercised in the supplied evidence
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only

### Concern hypotheses (potential concerns to examine; not findings)
- **S2:c74bb7a03417ebc7** [concern_hypothesis] a browsable deep link reaches MainActivity: a potential concern to examine, not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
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
(surface items: 25; hypotheses: 2)

### Surface items (facts and indicators)
- **S6:0d05ce642fa2820f** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/aqs.9acab560f2fa4fc9af4de80d4ffe56e7' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:11305a796941f5c0** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:1f38bc4ad09726c3** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6D800108000127FAD8B23B19091B/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:2c13f3248a98c2e9** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:4aff692f1d76866e** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:5241a60c90300f91** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:6534236d5d072566** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:65cbbe2b32db93ea** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:67387685d66d90bd** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6D800108000127FAD8B23B19091B/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:8e7f252f1cfc2340** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:9034fb77ae4f42a3** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/aqs.9acab560f2fa4fc9af4de80d4ffe56e7' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:92ad529f1d0e5c64** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6D800108000127FAD8B23B19091B' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:9560850a91c468b3** [observed_fact] the manifest of build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650 declares allowBackup=true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 1 reference(s), sealed_only
- **S6:9ca14dd3ed9a0800** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:9eb8cbd6cac3594b** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:a51f7e4e1af8847c** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:a560dff045d161a9** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:ab941fc3f0867879** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:c06ea849b5632304** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:c67516d5825edf15** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/aqs.aafcb16148b24cacb7c73bd5f929e381' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:e33697f5519f6ba7** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:ee3d1261fd10a040** [observed_fact] the manifest of build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650 declares debuggable=true (this flag usually marks a development build)
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 1 reference(s), sealed_only
- **S6:ef7eec55efe8f8d2** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:f737391880eba337** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:f7604d1daf439024** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nav-nia
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)

### Concern hypotheses (potential concerns to examine; not findings)
- **S6:1107d6159579ecf0** [concern_hypothesis] allowBackup=true is declared for build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650: a potential concern to examine (often expected for a development build), not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - preconditions: the flag allowBackup=true is declared (supported); a build with this flag is installed where an attacker has access (unknown); the application stores data worth protecting (unknown)
  - potential impact: If an attacker can obtain a backup of the application's data, stored data could be read outside the application's protection (conditional: backup path and data not assessed).
  - evidence: 1 reference(s), sealed_only; to resolve: the intended build type and distribution of this build; an authorized review of what the application stores
- **S6:d47f2ef03c4dfd9f** [concern_hypothesis] debuggable=true is declared for build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650: a potential concern to examine (often expected for a development build), not a finding
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - preconditions: the flag debuggable=true is declared (supported); a build with this flag is installed where an attacker has access (unknown); the application stores data worth protecting (unknown)
  - potential impact: If an attacker has debug access to a device where this build is installed, the application's data and process could be inspected (conditional: access and installation not assessed).
  - evidence: 1 reference(s), sealed_only; to resolve: the intended build type and distribution of this build; an authorized review of what the application stores

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:3ea371681b4bfdd7** (unexplored UI) run me-20261201T012928-e600c2e6: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 11 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:46d8736820cc0586** (permission behavior) no permission inventory was among the supplied evidence: permission behavior was not assessed; to resolve: a permission inventory collected with the application installed
- **S7:4eeabb6f33be9bbc** (components without runtime evidence) 6 of 7 activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use; to resolve: exploration that reaches them, or an authorized invocation
- **S7:5e7fcae0789183fa** (auth boundaries) no workflow evidence was supplied: authentication boundaries were not assessed; to resolve: recorded workflows across the login and gated screens

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

