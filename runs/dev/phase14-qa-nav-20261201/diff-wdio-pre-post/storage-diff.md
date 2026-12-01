# Storage diff `pre` -> `post-stopped` (com.wdiodemoapp)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +9 -0 changed 2 (2 outside cache areas); databases changed 0; preference files changed 1.
- Evidence completeness: **complete**

## Files added
- `cache/ExponentAsset-6e435534bd35da5fef04168860a9b8fa.ttf` (cache, 1307660 B)
- `cache/oat_primary` (directory, 4096 B)
- `cache/oat_primary/x86_64` (directory, 4096 B)
- `cache/oat_primary/x86_64/base.art` (cache, 1392640 B)
- `files` (directory, 4096 B)
- `files/profileInstalled` (files, 24 B)
- `files/profileinstaller_profileWrittenFor_lastUpdateTime.dat` (files, 8 B)
- `shared_prefs` (directory, 4096 B)
- `shared_prefs/expo.modules.kotlin.PersistentDataManager.xml` (shared_preferences, 65 B)

## Files changed
- `.` mtime
- `cache` mtime

## Preferences
- `shared_prefs/expo.modules.kotlin.PersistentDataManager.xml`: {"change": "added"}
