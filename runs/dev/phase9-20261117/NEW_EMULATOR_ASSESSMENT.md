# Assessment of AVD ME_Android14_API34 (2026-11-17, read-only)

Method: read-only commands over the existing SSH alias: AVD ini and config files, process list, `adb devices`, getprop, pm list, settings get, ls, `su 0 id`. Nothing was started, stopped, installed, changed or written on the host or device. ME's own `doctor` was not run.

## Facts observed
- AVD files: `~/.config/.android/avd/ME_Android14_API34.{ini,avd}` (created 2026-11-17 15:34). Image `system-images/android-34/google_apis/x86_64`, no Play Store, pixel_7 skin, 1080x2400 at 420 dpi, 3072 MB RAM, 8 GB data, emulator 36.4.9.
- Running now as `emulator-5556` (started with `-avd ME_Android14_API34 -port 5556 -no-snapshot-load -no-boot-anim`; no proxy, writable-system or other special flag). It is the only emulator running; no MobSF process.
- Android 14, SDK 34, security patch 2023-09-05, userdebug build, `ro.debuggable=1`, boot completed, user 0 only (Owner), time zone Asia/Kolkata.
- adb shell is uid 2000; `/system/xbin/su` exists and `su 0 id` returned uid 0 (root shell available).
- Third-party packages (all installed 2026-11-17 15:55 by adb, installer null): me.fixture.statelab, me.fixture.authlab, Now in Android demo debug, wdiodemoapp, injuredandroid. 228 packages in total. No `io.appium.*` package yet (the engine's helper packages are absent).
- Search for mobsf, frida, xposed, magisk, supersu, mitm, proxy and certificate packages or processes: only AOSP `com.android.proxyhandler` and `com.android.certinstaller` (stock). Global `http_proxy` and `global_http_proxy_host` are null; no private DNS setting; Wi-Fi on, airplane mode off; routes in the emulator's 10.0.2.0/24 network.
- Certificates: 134 in the conscrypt store, 134 in `/system/etc/security/cacerts`; the newest files are dated 1970 (not added later). No user CA directory (`cacerts-added` absent).
- Disk: /data 12% used.

## Not established
- That the AVD was never derived from a MobSF one: only the absence of MobSF packages, processes, proxy and extra certificates on the running device was observed.
- Whether `/proc/net/tcp*` is readable by the shell uid and whether per-uid counters exist on API 34 (expected: tables maybe, counters no: eBPF).
- Whether the Appium engine runs on this device (helper packages not installed yet).
- Device clock versus host clock offset.
