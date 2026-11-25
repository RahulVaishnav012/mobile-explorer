# Environment Inventory

**Last inspected: 2026-10-13.** This is the last *observed* environment, not a set of defaults. Evidence IDs (EV-xxx) refer to `../MOBILE_EXPLORER_PROGRESS.md`; raw outputs are in `../runs/phase0-2026-10-13/`.
Status tags: **V** = verified by command in a recorded session · **R** = user-reported, not independently evidenced · **U** = unknown/not inspected.

## Machines

| Item | Dev machine (Kali VM) | Execution host |
|---|---|---|
| OS | Kali GNU/Linux Rolling 2026.2 (V) | Kali GNU/Linux Rolling 2026.1 (V; EV-006/008) |
| Kernel / arch | 6.19.14+kali-amd64 x86_64 (V) | 6.19.14+kali-amd64 x86_64 (V) |
| Hostname | `kali` (V) | `kali` (V) — **same hostname on both; always use the SSH alias** |
| CPU / RAM | U | 8 CPUs, ~14 GiB (V; EV-006) |
| Timezone | local offset -04:00 (V) | +05:30 (V) — timestamps differ in zone; compare in UTC |
| Network | Host reachable on TCP 22 from dev (V); addressing details intentionally omitted | |

## Connectivity

| Item | Value | Status |
|---|---|---|
| Transport | SSH, public-key, alias `mobile-explorer-host` | V (EV-003/004/007) |
| Alias fields | HostName, User `kali`, IdentityFile (path only), `IdentitiesOnly yes` | V (EV-002) |
| Key | ED25519, passphrase-protected, loaded via ssh-agent | V (EV-005/007) |
| Permissions | `~/.ssh` 700, `config` 600, `known_hosts` 600 | V |
| Host key in known_hosts | present | V |
| Remote stdout/stderr/exit | works, streams separate, exit 7 preserved | V (EV-012) |
| Local SSH timeout | exit 124 at ~5 s; remote process not killed | V (EV-013) |

## Android SDK (execution host)

| Item | Value | Status |
|---|---|---|
| SDK root | `/home/kali/Android/Sdk` | V |
| adb | `/home/kali/Android/Sdk/platform-tools/adb`, 1.0.41 (37.0.0-14910828) | V |
| emulator | `/home/kali/Android/Sdk/emulator/emulator`, 36.4.9.0 | V |
| cmdline-tools | `latest`, package revision 12.0; `avdmanager`, `sdkmanager` present | V |
| build-tools | 34.0.0, 36.1.0, 37.0.0-rc2; `aapt v0.2-14042983` | V |
| platforms | android-28, 29, 30, 34 | V |
| system images (installed per sdkmanager) | android-29 google_apis x86_64; android-30 google_apis x86_64; android-30 google_apis_playstore x86; android-34 google_apis x86_64 | V |
| sdkmanager warning | "SDK XML version 4 vs 3" | V; impact U (TS-005) |
| Env vars in non-interactive SSH | `ANDROID_*`, `JAVA_HOME` not set | V (TS-006) |
| Java / Python / Node / npm | openjdk 25.0.3-ea / 3.13.12 / 22.22.2 / 11.12.1 | V |
| Appium, Maestro, apkanalyzer, uv | not on PATH | V |
| Global npm packages | gemini-cli, MCP server-everything, MCP server-filesystem, cline (no Appium/Mobile MCP) | V |

A local Android SDK also exists on the dev VM at the same path (V: dir listing; `adb` 37.0.0, `aapt` present; whether ME will use it: undecided). Dev env vars set in the observed shell: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `JAVA_HOME`.

## Hardware acceleration (host)

8 vmx/svm flags; `/dev/kvm` `crw-rw----+ root:kvm`; user in `kvm`; `emulator -accel-check`: "KVM (version 12) is installed and usable" (V; EV-006/008).

## AVDs and devices

| Item | Value | Status |
|---|---|---|
| AVDs in `~/.android/avd` | `Android_10_API_29` (pixel_3, Android 10), `Pixel_7` (Android 14), and one more (Android 11; name in EV-008 raw file) | V (EV-008) |
| The running emulator's AVD | defined under `/home/kali/.config/.android/avd` (not default dir) | V (EV-010) |
| Connected devices | `emulator-5554` state `device` | V |
| Running emulator | AVD name in EV-009 raw file; qemu args `-writable-system -no-snapshot-load`; started by a host-side boot script (unrelated to ME); **protected: only emulator available** | V (EV-009/010) |
| Device metadata | Android 10, API 29, x86_64, `sdk_gphone_x86_64`, userdebug, `ro.debuggable=1`, fingerprint `google/sdk_gphone_x86_64/generic_x86_64:10/QSR1.211112.011/13135432:userdebug/dev-keys` | V (EV-009) |
| Boot readiness | `sys.boot_completed=1`, bootanim stopped | V |
| Screenshot | 1080×2160 PNG, valid, shows launcher | V (EV-011) |
| Physical devices | none seen | U (untested) |

## Emulator package state (read-only, 2026-10-13; EV-017, EV-018)

180 packages; third-party: `b3nac.injuredandroid`, `com.crewhubapp`, `com.example.noor` (identical build to `/home/kali/Downloads/noor_academy.apk` on the host), `com.inclusionservices.whitingturner`. Single user. `/data` 4.7 GB free. Global proxy `:0`. The emulator is started by a host-side boot script that only boots it; the owner clarified (2026-10-14) it has no relation to ME.

## UI engine status (updated 2026-10-13, EV-023–EV-032)

Host `~/me-engines/`: Appium 3.8.0 + uiautomator2 8.7.0 (own APPIUM_HOME), Maestro cli-2.11.0 (Java 21 per run), Mobile MCP 1.0.10 (all V). All evaluated 24/24 on the scenario matrix; selection confirmed by the owner (ADR-ME-014); all three retained (ADR-ME-015); the InjuredAndroid backup tar, `~/.maestro/` and Appium helper packages are protected from cleanup. Device residue: `io.appium.settings`, `io.appium.uiautomator2.server`, `io.appium.uiautomator2.server.test` (package count 181→184). Host extras: `~/.maestro/` (27 MB), `~/me-engines/backup/injuredandroid-data-before-clear.tar` (contains the app's pre-clear local data). Dev VM root disk 99% full (≈1 GB free). Host has Java 21 and 25, Node 22.22.2, 348 GB free. Emulator is a userdebug image where `su 0` works.

(Previous state: Appium 3.8.0/uiautomator2 8.7.0 only on the dev VM; unchanged and unused.)

## UI engine status (original 2026-10-13 morning notes)

Not selected. Dev VM: Appium 3.8.0 and `uiautomator2` driver 8.7.0 installed (V), not evaluated. Maestro, Mobile MCP: not installed on dev or host (V). 

## Project

Root `/home/kali/Desktop/Mobile Exploration` (V; owner-confirmed, BLK-002 resolved 2026-10-14). Layout: `MOBILE_EXPLORER_PROGRESS.md`, `runs/phase0-2026-10-13/{device,logs,screenshots}`, `setup/`. As of 2026-10-20 (Phase 1 closed): `mobile-explorer/` (the skill), `tests/phase1/`, `phase0-tools/`, `runs/phase1-*/` and `Decision.md`/`Implementation_log.md` also exist. No Phase 2 test APK designated (the original InjuredAndroid.apk was not found under /home/kali on 2026-10-20; the app itself is installed on the emulator).

## Confirmed successful checks

SSH key auth (user and agent session), exit status, stderr separation, local SSH timeout, KVM, SDK tool versions, AVD listing, device listing, boot readiness, one screenshot transfer and validation.

## Known gaps / unresolved

- APK lifecycle (install, launch, force-stop, restart, reset) not tested; no authorized test APK.
- UI engine comparison and selection not done.
- Runner-level timeouts and remote cleanup: validated for a Phase 0 prototype (EV-033–EV-043); OBS-015/OBS-016 fixed (EV-046), residuals OBS-020; repeatability over long periods and real network drops not validated.
- Clean-environment rebuild never attempted.
- Project root: confirmed (BLK-002 resolved).
- Host-side adb server ownership/count not checked.
- Dev machine CPU/RAM not recorded.
