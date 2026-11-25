# Android platform intelligence

`platform --package <package>` collects a read-only inventory of an installed app and its device into `runs/<run-id>/device/platform.json` (`me.platform/1`). It needs no authorization token and changes nothing on the device; it copies the installed APK into the run-owned host directory (the same read-only copy as `apk-info --from-installed`) to read the manifest.

## What it records, and where each part comes from
| Group | Content | Source |
|---|---|---|
| `runtime_context` | Android release, SDK level, model, manufacturer, ABI, emulator or physical (with the property that decided it) | `device:getprop` |
| `package_info` | name, version name and code, minimum, target and compile SDK, uid, installer, install times, flags, install location (APK paths, code path, data directory) | `device:dumpsys package`, `device:pm path`, manifest |
| `components` | activities, aliases, services, receivers, providers; `exported` with its basis (`explicit`, `implied_by_intent_filter`, defaults); the guarding permission (providers: read, write, `grant_uri_permissions`); intent filters; entry points (`launcher`, `deep_link`) | `manifest:<apk sha256>` |
| `resolver_components` | components the device resolver lists | `device:dumpsys package` |
| `permissions` | requested by the manifest, requested and runtime-granted on the device | manifest, `device:dumpsys package` |
| `runtime` | the device's current foreground activity (any app, with whether it is the target), the target's resumed activities, process ids, user state | `device:dumpsys activity`, `device:pidof` |
| `limitations` | every source that failed or disagreed (for example a version code that differs between device and manifest) | |

`scope_notes` always states what the inventory does not cover: components registered at runtime or in split APKs are not enumerated, `exported` was not tested, and empty `limitations` is not a claim of completeness. The device resolver and the manifest are cross-checked in both directions, with version code and SDK levels.

A failed source leaves its group empty and is listed under `limitations`; nothing is guessed. An unreadable manifest makes the operation fail.

## Correlating with an exploration
`correlate --platform PLATFORM_RUN --run EXPLORATION_RUN --out NEWDIR` (offline, inputs untouched) writes `correlation.json` and `correlation.md`: each declared activity with the states that name it, declared-but-not-observed and observed-but-not-declared activities, launcher versus first screen. Observed activities come from `states/*.json`; an engine that does not report an activity gives a limitation, not a comparison. Declared (in the manifest), observed (a recorded state names it) and reachable (a path to it exists) are three different things; only the first two are recorded, and a single-activity app cannot tell its screens apart by activity. "Declared but not observed" is not evidence that a component is unreachable, and an exported component is not a vulnerability: findings need separate evidence.
