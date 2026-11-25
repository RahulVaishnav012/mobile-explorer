# POST_NOTIFICATIONS validation on a disposable API 34 device (2026-11-06)
Status: Phase 7 IN_PROGRESS, presented for closure review. Each scenario ran once. Evidence: `live/` (runs, raw outputs, screenshots, backup and reset records).

## Environment (read-only checks first)
Host reachable (three clean ping series; SSH worked again after the host rebooted), 8 CPUs, about 10 GB memory available, 342 GB disk free, installed image `android-34 google_apis x86_64`, existing AVDs Android_10_API_29 and Pixel_7, ports 5554/5555 in use, 5556/5557 free (`live/readiness.txt`). The original emulator had restarted with the host reboot (uptime 321 s at my baseline; apps, install times and fingerprint unchanged): `live/baseline-5554.txt`.
- AVD created: `me-notif-api34-20261106` from the installed image (pixel_7 definition, 1536 MB RAM; avdmanager read catalog metadata, no image downloaded). Booted headless on port 5556. Identity verified: `emu avd name` = me-notif-api34-20261106, Android 14 (API 34), no third-party apps (`live/identity-5556.txt`). Every later operation used `--serial emulator-5556`.
- APK: read-only copy from the original (`apk-info --from-installed`): com.google.samples.apps.nowinandroid.demo.debug 0.1.2 (8), sha256 5a3ac7e9f65050e747ca84d9fcb5455731ec948a5891ad8724bdaba2e7803004, signature verified, same as before. Fresh install on 5556 only (dry run, then install): success, 4 checks.

## Sequence (exact tokens, serial emulator-5556)
| Step | Result |
|---|---|
| baseline on the new device | POST_NOTIFICATIONS is a runtime, dangerous permission on API 34: denied, flags USER_SENSITIVE_*, no decision |
| launch; `permission-prompt-inspect` | Prompt observed on first launch: "Allow Now in Android to send you notifications?" (Allow, Don't allow), launched by the app itself. This is the runtime verification that this exact build requests the permission (the static finding is confirmed) |
| `permission-prompt --choice allow` | UI choice delivered and verified: granted_by_user, flags + USER_SET, app-op none; app still on For you, same process |
| `permission-set revoke` (dry run first) | denied, USER_SET kept, app-op ignore; the app process stopped |
| relaunch (cold start), inspected twice | no second prompt: the second choice was not available in this state (the app asks only when no rationale is pending; the flags show USER_SET and no USER_FIXED; which of the two is responsible was not isolated) |
| one app-data reset on the NEW device only | backup (41 entries, tar sha256 979e20a4...e95) verified, dry run, then `reset` with its token and the recovery-limits acknowledgment: data 41 files to 1; permission decision cleared (USER_SET gone, flags back to the two USER_SENSITIVE); keystore entries 0 before and after. New test condition recorded: fresh data, permission denied without decision. Before-reset evidence kept: `live/before-reset/` |
| launch; inspect; `permission-prompt --choice deny` | Prompt observed again; Deny delivered and verified: denied_by_user, flags + USER_SET, app-op ignore; app on For you, same process, usable |
| final | POST_NOTIFICATIONS denied, USER_SET, app-op ignore; active notification records for the package: 0 |

## Claims, separated
- Prompt observed: yes, twice (first launch, and after the reset); a second prompt after revoke was not produced.
- UI choice delivered and verified: Allow once and Deny once, each through the guarded operation after the prompt image was inspected, each confirmed by the permission state, flags and app-op; the system's own permission-controller records are in the prompt-operation runs.
- Permission state and flags: see the table; the final state is denied with USER_SET (a test condition on a disposable device, not a restoration target).
- App usable / UI: after each answer the app stayed on the For you screen with the same visible texts and the same process (hierarchy text and the recorded screenshots); no crash.
- Notification posting or delivery: NOT tested. The permission was granted for a time, but nothing was posted (0 notification records); a grant does not show that notifications are delivered.
- Android 10 button ids and texts were not assumed: the prompt was inspected on API 34; the parser found the buttons by the permission controller's ids and text matched.

## ME defect found and fixed (focused checks only)
On Android 14 the lifecycle state read an empty foreground activity and a null uid (`mResumedActivity` is `ResumedActivity` and `userId=` is `appId=` in the dumps), so `launch` reported `foreground_is_package` as failed even when the app was in front. Fixed in `STATE_SCRIPT` (me_lifecycle.py); test P7-24 runs the real script on recorded Android 10 and Android 14 output (permissions suite 24 passed, lifecycle 23 passed); confirmed live (`status` now reports uid 10192 and the foreground). A `launch` that raises a permission prompt still reports `verification_failed` because the prompt covers the app: documented in reference/permissions.md.

## Cleanup and the original emulator
- The new emulator was stopped (`emu kill`, by serial 5556); `adb devices` then shows only emulator-5554. The AVD files (`~/.android/avd/me-notif-api34-20261106.*`) and all evidence remain; nothing was deleted.
- Original emulator intact: uptime kept counting (321 s at the baseline, 943 s at the end: no restart by me), 11 third-party apps, same fingerprint, Now in Android and wdiodemoapp install times unchanged, wdiodemoapp not running, Pixel_7 files present, Now in Android permissions equal to the 2026-11-04 baseline (permissions-diff: no changes). The original was only read.
- Not touched: the original emulator, Pixel_7, the host configuration, other apps.
