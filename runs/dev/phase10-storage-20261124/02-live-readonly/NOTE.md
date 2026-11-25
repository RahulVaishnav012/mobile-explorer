# Live read-only storage inspection, Now in Android demo build (2026-11-24)
Authorized by the owner: read-only inventory and schema inspection on the verified emulator; no permission, data, login or process change.
- `final-*`, `me-*/storage/snapshot-final-*.json`, `final-diff-runas-vs-root/`, `final-report-run-as/`: the evidence to use (run-as and root, one series; complete; the two access methods agree).
- `failed-attempt-no-storage-dir/`: two collections whose artifact could not be written (a missing `storage/` run subdirectory, fixed); their run folders `me-20261124T004955-*`, `me-20261124T005001-*` hold only the operation record.
- `superseded-root-before-binary-fix/`: a root collection that was partial because `adb exec-out su -c` corrupts binary output on this device (carriage returns added); fixed by using `adb shell` for the `su -c` form.
- `superseded-before-name-masking/`: collections made before non-identifier-like key and schema names were masked; one preference file used a long string with device details as a KEY name. These files still contain it; review before any sharing.
Kept, not deleted (evidence rule). The snapshots contain structure only: no preference values, database rows or file contents; paths, file names and key names can still be sensitive.

SENSITIVE run folders (unmasked key names inside their storage/ artifacts; see PRIVACY_STATUS.md): me-20261124T005021-483ad064, me-20261124T005026-8904df46, me-20261124T005625-55a7f520. Do not include them in any shareable export.
