# Phase 3 live fixture (2026-10-22) — development evidence

Minimal fixture app `me.fixture.statelab` (standard AlertDialog, a bottom sheet built as a framework Dialog anchored at the bottom — not the Material library —, a "Ticks" counter changed by a button, an automatic "Seconds" counter, a 30-item list "Item 01".."Item 30" in a ScrollView). No permissions, network, services, receivers or providers.

| Path | Contents |
|---|---|
| `fixture/` | source, manifest, resources, `build.sh` (build instructions; refuses an existing output directory) |
| `00-build/out3/` | the built APK (`me-fixture-statelab.apk`), throwaway debug keystore; `out/`, `out2/` are earlier failed build attempts (kept); `manifest-inspection.txt`; `APK_SHA256.txt` |
| `02-live/` | stages, preflight, apk-set record, install checks |

APK sha256: `2f14c35fc7e1ccc93251b0ec19dec9735e4457dfd9c9612facb10d3d3791bfb7`. Manifest inspected before installation: no permissions, one exported launcher activity.

## Status (2026-10-22 03:06)
- Installed with `install --mode fresh` (authorization `install:me.fixture.statelab`): 4/4 checks passed (uid 10153, installed APK sha256 equals the APK set, version 1).
- Launch and observe tests **not run**: the execution host rebooted (uptime 12 min) and the emulator is no longer running (`adb devices` empty). Starting the AVD is not covered by the authorization given, so it was not started. The fixture stays installed on the emulator disk (to be confirmed after the emulator is back).
