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
- surface items (observed facts and inferred indicators): 50
- concern hypotheses: 0
- reproduced behaviours (from supplied authorized records): 0
- coverage gaps: 9
- by classification: {"observed_fact": 50}
- results with qualifications: 50; with unsealed or unverified-seal evidence: 0
- precondition statuses across hypotheses: {}
- rule notes: {"S4_event_records_dry_run_not_performed": 1, "S4_permission_records_read": 72, "S4_sensitive_or_dangerous_among_them": 44, "S6_storage_names_masked_at_collection": 0} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)

## S1: exported components and entry points (manifest declarations, guarding permission, intent filters)
(surface items: 0; hypotheses: 0)

## S2: deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)
(surface items: 0; hypotheses: 0)

## S3: authentication boundaries (Phase 8 inferred gates; none recorded is not evidence that none exist)
(surface items: 0; hypotheses: 0)

## S4: permission behavior (recorded permission states, sensitive categories)
(surface items: 50; hypotheses: 0)

Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.

### Surface items (facts and indicators)
- **S4:38d210e783380a8f** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:3eea2e8ebc470d43** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:50a2697caf95fa99** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:681b9ba881fe912b** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:861143efc3f45404** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:9aa47daf539949e9** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:a8f2a7e5b663a958** [observed_fact] permission RECORD_AUDIO (category microphone, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:afbf4ed69c367ec5** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:b27bdad30db29986** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:eb7c7298a85aa377** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:fdb4de31b8ec56ec** [observed_fact] permission ACCESS_COARSE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T04:48:32-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:109a2d3604d856af** [observed_fact] permission ACCESS_COARSE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:49c55892ceecd91b** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:59c287f8654def58** [observed_fact] permission RECORD_AUDIO (category microphone, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:627722fb16b76830** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:9cd8f3991c3ac8b5** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:c007059a1bdfd2ec** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:ce6d717d25c96c64** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:d625e7dc63574057** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:ea206cc85b3524b5** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:f675e35c7e731b62** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:f9df42d7526b67eb** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:16:13-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:075234faed6b7986** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:0ab32dea3fb1d488** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:2462153102a45b9c** [observed_fact] permission READ_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:25ba33964c8b8ab1** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:50cf2f72735c0237** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:540e60e8823e572e** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:568752bd3722ca73** [observed_fact] permission CAMERA (category camera, protection dangerous) was recorded as denied with decision not_granted_no_decision_recorded on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:9945a70231de78f3** [observed_fact] permission RECORD_AUDIO (category microphone, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:e18875f4470b45fe** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:e60d640525e5a5fe** [observed_fact] permission ACCESS_COARSE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:f2104533e10c46aa** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:18:19-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:0bc128253abc8289** [observed_fact] permission READ_MEDIA_VIDEO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:4aa0de8df09b64a9** [observed_fact] permission READ_MEDIA_IMAGES (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:5b03e45c3c4022a0** [observed_fact] permission READ_MEDIA_VISUAL_USER_SELECTED (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:61b520a20230f2e1** [observed_fact] permission ACCESS_MEDIA_LOCATION (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:65814fa278f77207** [observed_fact] permission WRITE_EXTERNAL_STORAGE (category media_storage, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:8d2eaddf23329fea** [observed_fact] permission ACCESS_FINE_LOCATION (category location, protection dangerous) was recorded as granted with decision granted_without_recorded_user_decision on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- **S4:901a8d4b59b0dea6** [observed_fact] permission READ_MEDIA_AUDIO (category media_storage, protection not_dangerous_or_unknown) was recorded as not_granted_or_unreported with decision not_listed_as_granted on device emulator-5554 at 2026-11-05T06:21:21-0500; a recorded state at that time, not a current state
  - scope: package: com.wdiodemoapp, device: device emulator-5554
  - qualifications: the permission inventory does not record the build or the installation
  - evidence: 1 reference(s), sealed_only; to resolve: the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)
- ... 10 more in surface-items.jsonl

## S5: API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)
(surface items: 0; hypotheses: 0)

## S6: storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)
(surface items: 0; hypotheses: 0)

## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)
- **S7:2922d07824f64fcf** (unexplored UI) run me-20261022T062504-f3473a95: result None; 0 unresolved scroll regions, 1 blocked frontiers, 0 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:41ac53c949a117c0** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:5cbfb33a43c601c1** (unexplored UI) run me-20261023T065013-106a705d: result partial_unresolved_or_blocked; 4 unresolved scroll regions, 0 blocked frontiers, 19 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:5e7fcae0789183fa** (auth boundaries) no workflow evidence was supplied: authentication boundaries were not assessed; to resolve: recorded workflows across the login and gated screens
- **S7:864b2b7b85f83be0** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:9b0f087ab49d4266** (build identity) a run's build is not established (run_build): no build identity record exists for this run's device and package; the run's build is unresolved; to resolve: a build identity record for the run
- **S7:9f07dd918e1a0a6b** (unexplored UI) run me-20261028T081844-230fd9ec: result incomplete_stopped; 0 unresolved scroll regions, 0 blocked frontiers, 20 pending frontier actions: parts of the application were not explored; to resolve: a further authorized exploration of the pending and blocked areas
- **S7:e93377ac76fc3d85** (unsealed input) input run:runs/dev/phase4-20261022-053517/02-live/runs/me-20261022T062504-f3473a95 is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written
- **S7:f4fd09daf1db5f38** (unsealed input) input run:runs/dev/phase4b-agent-led-20261023-063900/runs/me-20261023T065013-106a705d is unsealed: its current digest does not verify it retrospectively; to resolve: an integrity record created when the input was written

## Tracing
Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.

