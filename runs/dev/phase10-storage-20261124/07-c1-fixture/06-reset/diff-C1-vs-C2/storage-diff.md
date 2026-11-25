# Storage diff `C1-pre-backup-with-markers` -> `C2-after-reset` (me.fixture.statelab)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

A change between two snapshots shows what differs, not which action caused it; link the diff to the workflow, state or action that was exercised (references).

- Files: +0 -9 changed 2 (2 outside cache areas); databases changed 1; preference files changed 0.
- Evidence completeness: **complete**

## Files removed
- `cache` (directory, 4096 B)
- `code_cache` (directory, 4096 B)
- `cache` (directory, 4096 B)
- `cache/oat_primary` (directory, 4096 B)
- `cache/oat_primary/x86_64` (directory, 4096 B)
- `cache/oat_primary/x86_64/base.art` (cache, 12288 B)
- `code_cache` (directory, 4096 B)
- `me-c1-ae7d56b3.db` (sqlite_db, 12288 B)
- `me-c1-ae7d56b3.txt` (file, 241 B)

## Files changed
- `.` mtime
- `.` mtime

## Databases
- `me-c1-ae7d56b3.db`: {"change": "removed"}
