# Storage snapshot `live-run-as` (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows). Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

- Access: private storage via `run-as`; shared app dirs via shell; run-as ok; root ok.
- Evidence completeness: **complete** (0 gap(s)); areas collected: internal, device_protected, external_app, external_media, external_obb; not collected: none.
- Entries 73; databases 3; preference files 5 (13 keys).

## Capability states (existing vocabulary)
- storage_inspection_run_as: **available_authorized**: the application is debuggable and run-as works
- storage_inspection_root: **available_authorized**: root verified (uid=0 verified through `su -c id`)
- storage_inspection_shared_app_dirs: **available_authorized**: the application's own shared-storage directories are listed with the shell identity

## Areas
- internal: ok, 68 entries
- device_protected: ok, 5 entries
- external_app: absent (the directory does not exist), 0 entries
- external_media: absent (the directory does not exist), 0 entries
- external_obb: absent (the directory does not exist), 0 entries

## Entries by class
- cache: 27
- datastore: 2
- directory: 26
- files: 6
- no_backup: 2
- shared_preferences: 4
- sqlite_db: 3
- sqlite_sidecar: 3

## Databases (schema only)
- `databases/com.google.android.datatransport.events` (internal): ok; consistency stable; 7 table(s)
- `databases/nia-database` (internal): ok; consistency stable; 18 table(s)
- `no_backup/androidx.work.workdb` (internal): ok; consistency stable; 9 table(s)

## Sensitive-name hints (names only)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions`
- `files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb`
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml#fire-cls/19.3.0 device-name/sdk_gphone64_x86_64 fire-installations/18.0.0 android-min-sdk/24 android-installer/ fire-rc/22.0.1 kotlin/2.3.0 fire-abt/21.1.1 fire-android/34 fire-core/21.0.0 device-brand/google fire-core-ktx/21.0.0 fire-perf/21.0.3 fire-analytics/22.1.2 android-platform/ fire-transport/19.0.0 android-target-sdk/36 fire-sessions/2.0.7 device-model/emu64xa`
- `files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb#session_id`

## Limitations
- Only what the chosen access method can read is listed; an unreadable area is reported as such, never as empty.
- Shared storage means this application's own directories under Android/data, Android/media and Android/obb; files other applications or MediaStore own are not enumerated per application.
- Row counts and sizes are observations at one moment; an application that writes while it is read can make a snapshot differ from the next one (consistency is recorded per database).
- Encrypted stores (SQLCipher, EncryptedSharedPreferences, other encrypted files) are recognised only by their shape; their content is never decrypted.
- Preferences DataStore is parsed for key names and value types only; other protobuf files are classified, not parsed.
- A diff between two snapshots is not a proof of which action changed what; link it to the workflow or state that was exercised.
