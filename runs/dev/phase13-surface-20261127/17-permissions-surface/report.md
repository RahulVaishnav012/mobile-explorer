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
- surface items (observed facts and inferred indicators): 94
- concern hypotheses: 0
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 2
- by classification: {"observed_fact": 94}
- results with qualifications: 94; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {}
- rule notes: {"S4_event_records_dry_run_not_performed": 2, "S4_permission_records_read": 190, "S4_sensitive_or_dangerous_among_them": 81, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 0; hypotheses: 0)

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 0; hypotheses: 0)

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
(surface items: 0; hypotheses: 0)

## S6: storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)
(surface items: 0; hypotheses: 0)

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:5e7fcae0789183fa** (auth boundaries) no workflow evidence was supplied: authentication boundaries were not assessed; to resolve: recorded workflows across the login and gated screens
- **S7:e596aaa166e3e394** (contradiction) the model records a attribute_conflict that was kept visible; to resolve: review of the conflicting sources

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

