# Storage diff `A1-running-after-launch` -> `A2-after-force-stop` (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +3 -4 changed 13 (11 outside cache areas); databases changed 1; preference files changed 1.
- Evidence completeness: **complete**

## Files added
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EDB006D0001214340C05DC27684` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EDB006D0001214340C05DC27684/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EDB006D0001214340C05DC27684/start-time` (files, 0 B)

## Files removed
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EAA033D00011E90094D14D587D1` (directory, 4096 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EAA033D00011E90094D14D587D1/aqs.a8cdb4a016a140e28fd5f5ccc340d2eb` (files, 0 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EAA033D00011E90094D14D587D1/report` (files, 808 B)
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions/6B052EAA033D00011E90094D14D587D1/start-time` (files, 0 B)

## Files changed
- `cache/data/user/0/com.google.samples.apps.nowinandroid.demo.debug/no_backup/androidx.work.workdb.lck` mtime (cache area)
- `cache/nia-database.lck` mtime (cache area)
- `databases/nia-database` size,mtime,content
- `databases/nia-database-shm` mtime,content
- `databases/nia-database-wal` mtime,content
- `files` mtime
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2` mtime
- `files/.crashlytics.v3/c26448405a71dea5c18925e849a70a8accafbec2/open-sessions` mtime
- `files/profileInstalled` mtime,content
- `no_backup/androidx.work.workdb-shm` mtime,content
- `no_backup/androidx.work.workdb-wal` mtime,content
- `shared_prefs` mtime
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` mtime,content

## Databases
- `databases/nia-database`: {"category": "app_state_candidate", "row_count_changes": [{"after": 4043, "before": 3732, "table": "newsResourcesFts"}, {"after": 4043, "before": 3732, "table": "newsResourcesFts_content"}, {"after": 4043, "before": 3732, "table": "newsResourcesFts_docsize"}, {"after": 13, "before": 12, "table": "newsResourcesFts_segdir"}, {"after": 299, "before": 276, "table": "newsResourcesFts_segments"}, {"after": 247, "before": 228, "table": "topicsFts"}, {"after": 247, "before": 228, "table": "topicsFts_content"}, {"after": 247, "before": 228, "table": "topicsFts_docsize"}, {"after": 13, "before": 12, "table": "topicsFts_segdir"}]}

## Preferences
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml`: {"category": "background_telemetry", "value_changed": ["fire-global"]}
