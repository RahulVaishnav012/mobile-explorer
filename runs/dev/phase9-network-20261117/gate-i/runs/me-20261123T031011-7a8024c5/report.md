# Exploration report: com.google.samples.apps.nowinandroid.demo.debug

Run `me-20261123T031011-7a8024c5`. Result: **partial** (client_end), class `incomplete_stopped`.

## In short

- 3 screen(s) found; 1 action(s) tried, 1 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 2 min 6 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.google.samples.apps.nowinandroid.demo.debug, version not recorded (not recorded) |
| Launch activity | com.google.samples.apps.nowinandroid.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-23T03:10:12-0500 |
| Ended | 2026-11-23T03:12:18-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Search, Settings, Headlines Headlines, Headlines, UI UI |
| S0002 | S0001 |  | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Search, Settings, Headlines Headlines, Headlines, UI UI |
| S0003 | S0002 | A0001 | [S0003.png](screenshots/S0003.png); [record](states/S0003.json), [tree](hierarchy/S0003.xml) | Search, Settings, Accessibility Follow interest, Follow interest, Android Auto Follow interest, Follow interest |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 1 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 3; scroll gestures: 0; areas not fully scanned: S0001 (not_scanned), S0002 (not_scanned), S0003 (not_scanned).
- Candidate actions left open: 13 (pending 13); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Network

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 4; decrypted HTTPS: 4; plain HTTP: 0; TLS failures: 0; metadata-only connections: 4.

### HTTPS capability

- Proxy CA: CN=mitmproxy, O=mitmproxy, SHA-256 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c (available).
- Device proxy: journal restored; device to proxy: verified.
- CA installed on the device (where observable): installed_verified (a file with this CA's name exists and its SHA-256 fingerprint matches; this shows installation, not that any app trusts it).
- Controlled HTTPS test: not_run. Target application HTTPS capture: decrypted_and_declared_by_request_not_verified.
- Target trust of user CAs: not_trusted (no network security config declared: platform default for target SDK 36 (user CAs are not trusted by default); inferred, code-level trust settings are not visible).
- Possible pinning or custom trust: no TLS failures recorded. Possible proxy bypass: ['172.217.116.4:443'].

### Observed inventory entries (2)

- 4 observation row(s) reconcile to 4 exchange(s) (4 proxy, 0 app-log only; 0 app-log row(s) corroborate a proxy exchange), 2 distinct resource(s) and 2 entr(ies) (by class {'api_like': 2, 'media_static': 0, 'unknown': 0}). Entries are method + host + path patterns; they are not a count of business APIs.

| Endpoint | Method | Host | Path | Requests | Statuses | Attribution |
|---|---|---|---|---:|---|---|
| E001 | GET | firebase-settings.crashlytics.com | `/spi/v2/platforms/android/gmp/Your:App:Id/settings` | 3 | 400 x3 | unknown 3 |
| E002 | POST | firebaseinstallations.googleapis.com | `/v1/projects/abc/installations` | 1 | 400 x1 | declared_by_request 1 |

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: {'background': 10}.
- A0001 "Interests" (S0002 -> S0003): no event observed in its interval

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'collected', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'collected'}; intervals where capture may have altered behavior: 0
- api discovery: 2 inventory entr(ies) from 4 exchange(s) (4 observation row(s) before reconciling app-log rows with proxy exchanges); entries are method+host+path patterns, not business APIs, and this is what was seen, not the application's API surface
- https inspection: 4 decrypted exchange(s), 0 TLS failure(s), 4 metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package

### Limits of the network evidence

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available

Bodies: True; outcomes {'captured': 5, 'truncated': 0, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

### Full exchange capture (sensitive evidence kept apart)

- Complete exchanges: 4; body states {'request_empty': 3, 'response_complete': 4, 'request_complete': 1}; largest body {'flow_id': 'F0001', 'side': 'response', 'bytes': 281, 'state': 'complete'}; capture-incomplete: False ; open at shutdown: [].
- Meaning of complete: the whole message as mitmproxy exposes it; not wire bytes, HTTP framing or TLS records.
- The unredacted exchanges are in a protected owner-only directory on the capture host (`/home/kali/me-protected-evidence/phase9-gate-e-nia/me-20261123T031011-7a8024c5/s750a787a52`, manifest SHA-256 e93bd392adb8a806c2c28e51ea28508e41c8458a3ca1aec9394888d71725d518). They are not copied into this report; the redacted records link to them by flow id.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 3 scrolling area(s) could not be fully scanned: S0001 (not_scanned), S0002 (not_scanned), S0003 (not_scanned).
- 13 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

1 recorded decision(s), 1 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (13549 bytes), [device-logcat.txt](logs/device-logcat.txt) (107158 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

## Where things are

- `reports/report.json`: the same facts for tools
- `integrity.json`: sha256 of every evidence file
- `manifest.json`: run identity, device, settings, final status
- `traversal.json`: visit order, edges, backtracks, coverage
- `states/`: one record per screen found
- `screenshots/`: one picture per screen (S0001.png ...)
- `hierarchy/`: the UI tree of each screen
- `captures/`: every observation with its own picture and tree
- `transitions/`: one record per action taken
- `actions/`: every action tried or skipped, scroll gestures
- `logs/`: run log, runner events, device logs (device-logcat.txt)
- `errors/`: failures and failure pictures
- `network/`: network capture: flows, API inventory, correlation, HTTPS capability, proxy journal (sensitive: see the network section)
- `device/`: device identity and platform inventory when collected

## Check this report

Rebuild it from the evidence: `me.py report --run <this directory> --out <new directory>`. Check that nothing changed since the run ended: `me.py verify-run --run <this directory>` (compares every file with `integrity.json`; it detects accidental changes, it does not prove who made them).
