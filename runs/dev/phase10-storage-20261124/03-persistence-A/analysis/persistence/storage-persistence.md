# Storage persistence (com.google.samples.apps.nowinandroid.demo.debug)

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

Persistence is what the snapshots show after the stated transitions; a transition that was not performed is not tested. `unknown` means the later snapshot could not show the item.

- Snapshots: A0-baseline-stopped (complete), A1-running-after-launch (complete), A2-after-force-stop (complete), A3-running-after-restart (complete), A2b-after-force-stop-repeat (complete)
- Transitions: action:launch, force_stop, restart, force_stop
- Evidence completeness: **complete**

## Summary by transition
- action: {"persisted_changed": 21, "persisted_unchanged": 65, "removed": 2}
- force_stop: {"persisted_changed": 17, "persisted_unchanged": 155, "removed": 4}
- restart: {"persisted_changed": 20, "persisted_unchanged": 66, "removed": 2}
