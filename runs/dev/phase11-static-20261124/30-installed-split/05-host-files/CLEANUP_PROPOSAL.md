# Cleanup proposal for task-created files outside the task directory (NOT EXECUTED)

Provenance (evidence: session transcript 2026-11-24T11:56:20Z, file mtimes, binary strings, hashes)
- One command only: `sdkmanager --sdk_root=<task sdk> --version` (06:56:20 local). Only JAVA_HOME was exported; `ANDROID_USER_HOME` was not, because env.sh did not exist yet.
- The official cmdline-tools build 16111833 ships `sdkmanager` as a deprecated shim that runs the small `bin/android` launcher. On first run the launcher downloads the full Android CLI (https://dl.google.com/android/cli/latest/...) to `$ANDROID_USER_HOME/bin/android-cli` and the CLI unpacks a bundle (jre, lib, main.jar) into `$ANDROID_USER_HOME/cli/bundles/<id>`. Without the variable the home default is `~/.android`.
- Later runs (after env.sh) wrote the same files under `tools/android-user/` as intended: the task-local copies are byte-identical (android-cli sha256 9803784d...; bundle tree hash identical). So nothing in ~/.android is needed by the task.
- Nothing else uses them: no process, PATH entry, shell-startup reference or ME reference; no other Android installation owns them (Android Studio/emulator files in ~/.android are different names).

Confirmed task-created (167 files, ~340 MB, all dated 2026-11-24 06:56-06:57; manifest-before.sha256 lists every file)
1. ~/.android/bin/android-cli (single file, 77.6 MB)
2. ~/.android/cli/bundles/e4b2aa79d9db0d5359271640f49dd829b8ace37b/ (tree) and ~/.android/cli/bundles/lock
3. ~/.android/cli/analytics/ (last_upload_time, empty spool), ~/.android/cli/last_update_check, ~/.android/cli/tos_displayed
4. then, only if empty: ~/.android/bin and ~/.android/cli

Probable, not proven (owner decision): ~/.config/.android/analytics.settings (127 bytes, 06:57:38, opted out; same format as the task-local one; the directory also holds the AVD folder, which stays).

Must NOT be touched: ~/.android/adbkey, adbkey.pub, adb.5037, analytics.settings (2026-03-05), ~/.config/.android/avd/, anything under ~/Android/Sdk.

Exact commands (run only after approval; each step checks before it deletes, no wildcard on the parent dirs)
  cd ~ && sha256sum -c --quiet "<this-dir>/manifest-before.sha256"          # every file still as recorded
  rm -- .android/bin/android-cli
  rm -r -- .android/cli/bundles/e4b2aa79d9db0d5359271640f49dd829b8ace37b     # same id and hash as tools/android-user copy
  rm -- .android/cli/bundles/lock .android/cli/analytics/last_upload_time .android/cli/last_update_check .android/cli/tos_displayed
  rmdir .android/cli/analytics/metrics/spool .android/cli/analytics/metrics .android/cli/analytics .android/cli/bundles .android/cli .android/bin
Afterwards: `ls -la ~/.android` must show only adbkey, adbkey.pub, adb.5037, analytics.settings.
Reversible: a re-run of the shim without ANDROID_USER_HOME would download them again; with tools/task-sdk.sh it cannot.
