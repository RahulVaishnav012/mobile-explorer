# Storage diff `pre` -> `mid1` (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +4 -4 changed 18 (16 outside cache areas); databases changed 2; preference files changed 2.
- Evidence completeness: **complete**

## Files added
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/aqs.9acab560f2fa4fc9af4de80d4ffe56e7` (files, 0 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B0E6CD90214000121D7A883B9A72B5F/start-time` (files, 0 B)

## Files removed
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/aqs.aafcb16148b24cacb7c73bd5f929e381` (files, 0 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052FCF02480001296917908E264313/start-time` (files, 0 B)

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
- `no_backup/androidx.work.workdb` mtime,content
- `no_backup/androidx.work.workdb-shm` mtime,content
- `no_backup/androidx.work.workdb-wal` mtime,content
- `shared_prefs` mtime
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` mtime,content

## Databases
- `databases/com.google.android.datatransport.events`: {"category": "app_state_candidate", "row_count_changes": [{"after": 15, "before": 45, "table": "event_metadata"}, {"after": 1, "before": 3, "table": "events"}, {"after": 1, "before": 0, "table": "log_event_dropped"}]}
- `databases/nia-database`: {"category": "app_state_candidate", "row_count_changes": [{"after": 4976, "before": 4665, "table": "newsResourcesFts"}, {"after": 4976, "before": 4665, "table": "newsResourcesFts_content"}, {"after": 4976, "before": 4665, "table": "newsResourcesFts_docsize"}, {"after": 16, "before": 15, "table": "newsResourcesFts_segdir"}, {"after": 368, "before": 345, "table": "newsResourcesFts_segments"}, {"after": 304, "before": 285, "table": "topicsFts"}, {"after": 304, "before": 285, "table": "topicsFts_content"}, {"after": 304, "before": 285, "table": "topicsFts_docsize"}, {"after": 16, "before": 15, "table": "topicsFts_segdir"}]}

## Preferences
- `files/datastore/firebase_session_Y29tLmdvb2dsZS5zYW1wbGVzLmFwcHMubm93aW5hbmRyb2lkLmRlbW8uZGVidWc=_data.preferences_pb`: {"category": "app_state_candidate", "value_changed": ["session_id"]}
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml`: {"category": "app_state_candidate", "keys_added": ["{name:f78581d6a1df}"], "keys_removed": ["{name:bb3fef419e41}"], "value_changed": ["fire-global", "last-used-date"]}
