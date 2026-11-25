# Storage diff `A0-baseline-stopped` -> `A2b-after-force-stop-repeat` (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +4 -4 changed 17 (15 outside cache areas); databases changed 2; preference files changed 2.
- Evidence completeness: **complete**

## Files added
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EFE001A0001249AC1AAB0F36E5C` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EFE001A0001249AC1AAB0F36E5C/aqs.9deb88f6774e4931a1bdb5192d7bb340` (files, 0 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EFE001A0001249AC1AAB0F36E5C/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EFE001A0001249AC1AAB0F36E5C/start-time` (files, 0 B)

## Files removed
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B04045A01C90001185FF2F7664FEECC` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B04045A01C90001185FF2F7664FEECC/aqs.69186e14d87347b38598effb491717d1` (files, 0 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B04045A01C90001185FF2F7664FEECC/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B04045A01C90001185FF2F7664FEECC/start-time` (files, 0 B)

## Files changed
- `cache/data/user/0/com.google.samples.apps.nowinandroid.demo.debug/no_backup/androidx.work.workdb.lck` mtime (cache area)
- `cache/nia-database.lck` mtime (cache area)
- `databases/com.google.android.datatransport.events` mtime,content
- `databases/com.google.android.datatransport.events-journal` mtime
- `databases/nia-database` size,mtime,content
- `databases/nia-database-shm` mtime,content
- `databases/nia-database-wal` mtime,content
- `files` mtime
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2` mtime
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions` mtime
- `files/datastore` mtime
- `files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb` mtime,content
- `files/profileInstalled` mtime,content
- `no_backup/androidx.work.workdb-shm` mtime,content
- `no_backup/androidx.work.workdb-wal` mtime,content
- `shared_prefs` mtime
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` mtime,content

## Databases
- `databases/com.google.android.datatransport.events`: {"category": "background_telemetry", "row_count_changes": [{"after": 30, "before": 0, "table": "event_metadata"}, {"after": 2, "before": 0, "table": "events"}]}
- `databases/nia-database`: {"category": "app_state_candidate", "row_count_changes": [{"after": 4354, "before": 3421, "table": "newsResourcesFts"}, {"after": 4354, "before": 3421, "table": "newsResourcesFts_content"}, {"after": 4354, "before": 3421, "table": "newsResourcesFts_docsize"}, {"after": 14, "before": 11, "table": "newsResourcesFts_segdir"}, {"after": 322, "before": 253, "table": "newsResourcesFts_segments"}, {"after": 266, "before": 209, "table": "topicsFts"}, {"after": 266, "before": 209, "table": "topicsFts_content"}, {"after": 266, "before": 209, "table": "topicsFts_docsize"}, {"after": 14, "before": 11, "table": "topicsFts_segdir"}]}

## Preferences
- `files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb`: {"category": "background_telemetry", "value_changed": ["session_id"]}
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml`: {"category": "background_telemetry", "keys_added": ["{name:a0c96e6485e0}"], "keys_removed": ["{name:8082c982ec79}"], "value_changed": ["fire-global", "last-used-date"]}
