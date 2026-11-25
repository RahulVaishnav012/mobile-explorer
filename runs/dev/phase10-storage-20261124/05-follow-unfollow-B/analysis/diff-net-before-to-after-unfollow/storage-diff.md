# Storage diff `B1-before-following` -> `B3-after-unfollow-confirmed` (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +0 -0 changed 6 (6 outside cache areas); databases changed 0; preference files changed 1.
- Evidence completeness: **complete**

## References
- action `A0002` (resolved: True)
- action `A0003` (resolved: True)

## Files changed
- `databases/com.google.android.datatransport.events` mtime,content
- `databases/com.google.android.datatransport.events-journal` mtime
- `files/datastore` mtime
- `files/datastore/user_preferences.pb` mtime
- `shared_prefs` mtime
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` mtime,content

## Preferences
- `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml`: {"category": "background_telemetry", "value_changed": ["fire-global"]}
