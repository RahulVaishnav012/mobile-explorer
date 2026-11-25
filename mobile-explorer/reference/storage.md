# Storage intelligence (Phase 10)

What an application stores and keeps, as STRUCTURE. Read-only: no write, delete, permission, data or process change on the device. Package names and paths of any application are arguments; nothing is built in.

## Commands
- `storage-snapshot --package P [--serial S] [--label L] [--series NAME] [--access auto|run-as|root] [--ref KIND:ID@PATH] [--no-db-schema]` (read-only, no authorization token). Writes `storage/snapshot-<label>.json` in a sealed run.
- `storage diff --before A.json --after B.json [--policy FILE] [--ref ...] [--out NEWDIR]`, `storage attribute --control-from B0 --control-to B1 --action-from B1 --action-to B2 --reverse-to B3 [--policy FILE]`, `storage persistence --snapshot A --snapshot B ... --transition T ...`, `storage report --snapshot A [--out NEWDIR]`, `storage validate --snapshot A` (offline, never touch a device; `--out` must be new).
- Snapshots that will be compared share a `--series` (the keyed-digest key is kept on the execution host in an owner-only directory; digests are comparable only inside one series).

## What a snapshot holds
Areas: `internal`, `device_protected`, the app's own `external_app`, `external_media`, `external_obb` (shared storage means these directories only). Per entry: type, size, mode, owner, mtime, class (sqlite_db, sqlite_sidecar, shared_preferences, datastore, cache, code_cache, no_backup, files, ...), keyed content digest. SQLite: tables, columns, indexes, row counts, user_version, schema digest, copy consistency. SharedPreferences and Preferences DataStore: key names and value TYPES. Never: preference values, database rows, file contents.

## Access methods and capability states
`run-as` (debuggable app, no root; used first by `auto`) and root through the su form the bounded probe verified (`su -c` or `su 0`). Capability states are the existing vocabulary only: `available_authorized` (read-only inspection under the owner's standing authorization), `available_awaiting_authorization`, `unavailable`, `unverified`. Anything not reachable is reported, never guessed.
- Binary reads through root use `adb shell` for the `su -c` form: `adb exec-out su -c ...` goes through a pty and adds carriage returns on Magisk devices (measured: 2,777,088 bytes became 2,789,208).

## Coverage block (inspected, backed up, restored, recovered)
Every snapshot carries `backup_coverage` and the report prints it: the areas inspected by this snapshot, the areas a lifecycle backup includes (internal only) and does not include (device-protected and external areas; Keystore keys, runtime grants and system-side state). A snapshot proves neither that a backup exists, nor that files were restored, nor that the application recovered; `restore` reports file restoration and keeps application-state recovery `unverified` without a functional check.

## Evidence completeness (separate from capability)
`complete`, `partial` or `none`, with gaps listed (`no_access`, `permission_denied`, `listing_incomplete`, `entry_limit`, `db_unstable_copy`, `db_unreadable`, `prefs_unreadable`, ...). A capability can be available while the evidence is partial. An unreadable area is a gap, never an empty area; a diff or persistence record involving partial evidence says that absences may be gaps (`unknown`, not `removed`).

## Temporary content: what is read, where, and what is kept
Schema inspection copies each database (main file, write-ahead log, journal) to a protected temporary directory on the execution host (mode 0700, files 0600; removed afterwards, also when the database cannot be opened or the copy fails). While the copy exists, rows exist in it and in memory: they are read only to derive counts, types and keyed digests, and are not retained in the snapshot. Preference and DataStore files are read in memory the same way (key names, types, keyed digests). Each database record states the copy's mode and whether it was removed (`temp_copy`); a copy that is not removed becomes a gap. Raw database copies are never written to the run.

## Databases and concurrent writes
Each database is copied (main file plus write-ahead log and journal) to an owner-only temporary directory on the execution host, which is removed afterwards. The files are compared before and after the copy; an unstable copy is retried (3 attempts) and then kept as `provisional` with a gap. Schemas come from the copy, never from the live file; the copy is opened query-only.

## Sensitive evidence
Paths, file names, preference keys, table and column names can themselves be sensitive. Names that are not identifier-like (spaces, very long, unusual characters) are replaced by a stable keyed id `{name:...}` because they can carry data. Digests are HMAC-SHA256 under the series key: they allow before/after comparison, not guess-confirmation. `storage report` writes a counts-only summary (no names). None of this makes a snapshot safe to share: review before sharing outside the owner's team. Encrypted stores are recognised by shape only.

## Change categories and attribution
`diff`, `persistence` and `attribute` label every change: `volatile_cache`, `background_telemetry` (patterns from an external, generic policy file, e.g. `setup/policies/storage-change-classes.generic.json`; the code holds none), `database_sidecar`, `directory_metadata` (a directory's own size or mtime), `timestamp_only`, or `app_state_candidate`. A candidate is not a finding. `attribute` compares a control window (no action), the action window and the reverse window: `none` for background classes and anything that also changed in the control window; `low` for timing alone or a partial reversal; `moderate` only when a unit is absent from the control window, changed by the action, changed again by the reverse and back at its pre-action digest. Even `moderate` is consistent with the action, not proven; nothing is ever `high`, and one control window is a sample of background drift, not a bound. A window that contains several steps (for example opening a page and then toggling) cannot separate them.

## Diffs, persistence, references
`diff` reports files added, removed and changed (cache areas flagged volatile), database schema and row-count changes, preference key and keyed-value changes; digests of snapshots from different series are `not comparable`. `persistence` follows each item across stated transitions (`none`, `force_stop`, `restart`, `action[:label]`, `data_clear`, `reinstall`, `reboot`); a transition that was not performed is not tested. A diff shows what differs, not which action caused it: link it with `--ref workflow|state|action:ID@PATH` (resolved against the named run or workflow record).

## Limits
Entries 5,000 per area; hashing up to 20 MB per file; databases up to 200 MB; parsed preference files up to 2 MB. Anything beyond is a stated gap. Encrypted or other protobuf files are classified, not parsed. State-changing checks (force-stop, restart, data clear, reinstall) are separate operations that need their own authorization and, for data operations, a verified backup and the recovery-limit acknowledgement (see lifecycle.md).
