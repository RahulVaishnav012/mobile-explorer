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
- surface items (observed facts and inferred indicators): 123
- concern hypotheses: 8
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 18
- by classification: {"concern_hypothesis": 8, "inferred_indicator": 14, "observed_fact": 109}
- results with qualifications: 114; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {"supported": 10, "unknown": 17}
- rule notes: {"S4_event_records_dry_run_not_performed": 2, "S4_permission_records_read": 190, "S4_sensitive_or_dangerous_among_them": 81, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 8; hypotheses: 3)

### Surface items (facts and indicators)
- **S1:0b514cd8326aa915** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 2 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:219ac3ff82d0256f** [observed_fact] activity ComponentActivity is declared exported (explicit); no permission is declared on it; 0 intent filter(s); enabled: true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 2 reference(s), sealed_only
- **S1:308cbe7f8ac5dfcd** [observed_fact] activity MainActivity is declared exported (explicit); no permission is declared on it; 1 intent filter(s); enabled: true
  - scope: build: build me.fixture.netlab apk 03d1ed0193e8
  - evidence: 1 reference(s), sealed_only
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
(surface items: 94; hypotheses: 0)

Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.

### Surface items (facts and indicators)
- **S4:a9e8f0999b3ae1b9** [observed_fact] permission POST_NOTIFICATIONS (category notifications, protection dangerous) was recorded as denied with decision not_granted_no_decision_recorded on device emulator-5556 at 2026-11-06T01:07:06-0500; a recorded state at that time, not a current state
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: device emulator-5556
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:8e5aee9387fa465f** [observed_fact] permission POST_NOTIFICATIONS (category notifications, protection dangerous) was recorded as denied with decision denied_by_user on device emulator-5556 at 2026-11-06T01:11:38-0500; a recorded state at that time, not a current state
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: device emulator-5556
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:6b3b9c0c5713298d** [observed_fact] permission POST_NOTIFICATIONS (category notifications, protection dangerous) was recorded as denied with decision not_granted_no_decision_recorded on device emulator-5556 at 2026-11-06T01:12:31-0500; a recorded state at that time, not a current state
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: device emulator-5556
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:c8ab4623d182c578** [observed_fact] permission POST_NOTIFICATIONS (category notifications, protection dangerous) was recorded as denied with decision denied_by_user on device emulator-5556 at 2026-11-06T01:13:53-0500; a recorded state at that time, not a current state
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: device emulator-5556
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:297247980a75d8c3** [observed_fact] a permission dialog (category notifications) attributed to com.google.samples.apps.nowinandroid.demo.debug was visible on emulator-5556 at 2026-11-06T01:07:57-0500; choices offered: allow, deny; the dialog was inspected, not answered
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T010757-f56b6ad8
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:dc5a2083c3371102** [observed_fact] the platform dialog for POST_NOTIFICATIONS requested by com.google.samples.apps.nowinandroid.demo.debug was answered 'allow' by the authorized operation on emulator-5556 at 2026-11-06T01:08:17-0500: denied/not_granted_no_decision_recorded to granted/granted_by_user; the decision was set through the dialog by the operation, not by a user in normal use
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T010817-2bb24d37
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:069f801969c2ef34** [observed_fact] POST_NOTIFICATIONS was changed (revoke) by the authorized permission-set operation on emulator-5556 at 2026-11-06T01:08:53-0500: granted/granted_by_user to denied/denied_by_user; a configuration change made by the operation, not behaviour of the application
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T010853-a955a58e
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:c2f47f1c5f8e067e** [observed_fact] no permission dialog was visible on emulator-5556 at 2026-11-06T01:09:28-0500 when inspected; a screen at one moment: not evidence that the application never asks
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T010928-d26c04c8
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2dd973d861e5b3f1** [observed_fact] no permission dialog was visible on emulator-5556 at 2026-11-06T01:09:43-0500 when inspected; a screen at one moment: not evidence that the application never asks
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T010943-33cd1cfc
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:8bb91502081fb03c** [observed_fact] a permission dialog (category notifications) attributed to com.google.samples.apps.nowinandroid.demo.debug was visible on emulator-5556 at 2026-11-06T01:13:09-0500; choices offered: allow, deny; the dialog was inspected, not answered
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T011309-58ad43ee
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:e75381c3bfa173e2** [observed_fact] the platform dialog for POST_NOTIFICATIONS requested by com.google.samples.apps.nowinandroid.demo.debug was answered 'deny' by the authorized operation on emulator-5556 at 2026-11-06T01:13:25-0500: denied/not_granted_no_decision_recorded to denied/denied_by_user; the decision was set through the dialog by the operation, not by a user in normal use
  - scope: package: com.google.samples.apps.nowinandroid.demo.debug, device: emulator-5556, run: me-20261106T011325-c64e495e
  - qualifications: build identity is version only (no apk hash): a weaker identity | read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:019c1fa10e5ce8ff** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:0d9128e0fc982d9b** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2f3989c9a56cc107** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:3569b82425354d83** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:9594128cc6e975c8** [observed_fact] permission RECORD_AUDIO (category microphone, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:afd2d63845872a62** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:ba9479148c5a671c** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:c06a2a1a17ef5d38** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:c99467a722a054dc** [observed_fact] permission ACCESS_COARSE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:d43ce9260f2a6fff** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:d84e50c84d4a20f3** [observed_fact] permission ACCESS_MEDIA_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:43:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:14f6b86929d7b3d5** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2e075a0a216c9188** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:76773910bac2fe19** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:7b86a021591a369d** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:8a4d8687cffdc468** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:a2b84b6a7b85b607** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:bf0c6ebf8bcbb4c1** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:cdf47653abf91dbe** [observed_fact] permission ACCESS_COARSE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:d13470d770975700** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:d3474b4e05349f55** [observed_fact] permission RECORD_AUDIO (category microphone, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:de4461a7f8086cb7** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T04:45:54-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:15cf47ca4df9ad0c** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2313309007f4cda6** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2be076ce168d2b13** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2d11ce60ab2c02fb** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:43767326b10948ad** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:56c2d4f6469e857a** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:797cd62bc62a9663** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-03T05:21:52-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- ... 54 more in surface-items.jsonl

## S5: API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)
(surface items: 6; hypotheses: 2)

### Surface items (facts and indicators)
- **S5:29df1bc43d864d12** [inferred_indicator] the query name 'token' of an observed endpoint matches the name pattern token_like: an indicator from the NAME only; no value was read
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - qualifications: the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: review of the value in an authorized, protected context (not done here)
- **S5:30b1af0989d6b0e0** [observed_fact] GET http://clientservices.googleapis.com:80/chrome-variations/seed was observed in 1 run(s); transport: cleartext http; decryption recorded: {"failed": 1}
  - scope: runs of: me.fixture.netlab; build links: unresolved
  - qualifications: attribution to the application is not established (recorded: {"unknown": 1}) | the build of the observing run(s) is not established by a strong chain (unresolved)
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S5:493d98bea79e83b2** [observed_fact] POST https://firebaseinstallations.googleapis.com:443/v1/projects/abc/installations was observed in 2 run(s); transport: https; decryption recorded: {"decrypted": 2}
  - scope: runs of: com.google.samples.apps.nowinandroid.demo.debug; build links: inferred_R4_install_token_and_last_update
  - qualifications: attribution to the application is not established (recorded: {"declared_by_request": 2})
  - evidence: 2 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S5:4ad0a951782ba26c** [inferred_indicator] an exchange with endpoint GET http://netlab.test/api/items/42 overlapped the time of action A0001 (tap) of run me-20261123T022618-af278573 (source label: directly_correlated; timing only: the action is not shown to have caused it)
  - scope: run: me-20261123T022618-af278573
  - qualifications: clock uncertainty 0.91 s | timing association is not causation
  - evidence: 1 reference(s), sealed_only; to resolve: an authorized, repeated, controlled action with the capture running
- **S5:84417295a63b4a8f** [observed_fact] GET https://firebase-settings.crashlytics.com:443/spi/v2/platforms/android/gmp/Your:App:Id/settings was observed in 2 run(s); transport: https; decryption recorded: {"decrypted": 6}
  - scope: runs of: com.google.samples.apps.nowinandroid.demo.debug; build links: inferred_R4_install_token_and_last_update
  - qualifications: attribution to the application is not established (recorded: {"unknown": 6})
  - evidence: 2 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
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
(surface items: 14; hypotheses: 2)

### Surface items (facts and indicators)
- **S6:003647c4856bb755** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:009cf6183d48afbb** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:3db3c74b75be1a88** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:3df0a3d28983771d** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/aqs.aafcb16148b24cacb7c73bd5f929e381' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:4224227cb3781953** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/report' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:450fa7ff5fbad181** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:56c170e933e1a30a** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:58530856f75a07dd** [inferred_indicator] the stored item name 'files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:901b44f74369c3e7** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/aqs.aafcb16148b24cacb7c73bd5f929e381' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:9560850a91c468b3** [observed_fact] the manifest of build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650 declares allowBackup=true
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 1 reference(s), sealed_only
- **S6:a6ef23ff2eeb2dbe** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:ca910381b71a6db6** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/start-time' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:cb20bb0c4395b91c** [inferred_indicator] the stored item name 'files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313' matches the name pattern session_like: an indicator from the NAME only; its value was not read and is not retained
  - scope: device: emulator-5556, series: nia-p10b-20261124
  - qualifications: the snapshot does not record the build
  - evidence: 1 reference(s), sealed_only; to resolve: review of the content in an authorized, protected context (not done here)
- **S6:ee3d1261fd10a040** [observed_fact] the manifest of build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650 declares debuggable=true (this flag usually marks a development build)
  - scope: build: build com.google.samples.apps.nowinandroid.demo.debug apk 5a3ac7e9f650
  - evidence: 1 reference(s), sealed_only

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
- **S7:13528495b9977e0c** (unexplored UI) run me-20261116T022257-94379497: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 0 blocked frontiers, 7 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:159d6fbe7fedb282** (components without runtime evidence) 7 of 8 activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use; to resolve: exploration that reaches them, or an authorized invocation
- **S7:1d7483e77c8cd35e** (build identity) a run's build is not established (run_build_chain): no installation-marker chain: no later identity record on this device; to resolve: an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)
- **S7:2fdffb982679a65b** (unexplored UI) run me-20261123T041507-1639c46c: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:3b24fe35b2b50b9a** (unexplored UI) run me-20261104T071039-2f902613: result partial_unresolved_or_blocked; 2 unresolved scroll regions, 1 blocked frontiers, 24 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:4860539a5423cf8d** (unsealed input) input storage-diff:runs/dev/phase10-storage-20261124/05-follow-unfollow-B/analysis/diff-follow-window/storage-diff.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:49532cff4214cdbf** (unexplored UI) run me-20261124T013704-ab7d7d6f: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 11 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:496c499972dcc60c** (unexplored UI) run me-20261120T053337-b478cdf0: result incomplete_stopped; 3 unresolved scroll regions, 0 blocked frontiers, 13 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:4d4a1f13ddf8e5d2** (unexplored UI) run me-20261123T022618-af278573: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 8 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:5a918319da1adde4** (unsealed input) input workflow:runs/dev/phase8-validation-20261113/live/workflows/nia-follow-bookmark-saved/workflow.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:767e8b9177938a5a** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/netlab/comparison.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:8b5a4f12827d378d** (unsealed input) input static-compare:runs/dev/phase11-static-20261124/15-comparisons-final/nia/comparison.json is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:af9829764272b6a1** (network capture limits) run me-20261123T022618-af278573: target HTTPS state 'no_target_traffic_observed'; 0 direct connection(s) that may have bypassed the capture; 0 possible pinning indicator(s): traffic outside the capture is not observed; to resolve: an authorized capture configuration that covers the remaining traffic
- **S7:d2a613d709636624** (network capture limits) run me-20261123T041507-1639c46c: target HTTPS state 'decrypted_and_declared_by_request_not_verified'; 1 direct connection(s) that may have bypassed the capture; 0 possible pinning indicator(s): traffic outside the capture is not observed; to resolve: an authorized capture configuration that covers the remaining traffic
- **S7:d45625a4a6bc59b8** (network capture limits) run me-20261120T053337-b478cdf0: target HTTPS state 'decrypted_and_declared_by_request_not_verified'; 1 direct connection(s) that may have bypassed the capture; 0 possible pinning indicator(s): traffic outside the capture is not observed; to resolve: an authorized capture configuration that covers the remaining traffic
- **S7:dd929a79a0e23461** (auth boundaries) workflow nia follow bookmark saved records no authentication gate: not observed (this does not show that none exists); to resolve: a workflow recorded across the application's login and gated screens
- **S7:e37e94f44aca7d01** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:e596aaa166e3e394** (contradiction) the model records a attribute_conflict that was kept visible; to resolve: review of the conflicting sources

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

