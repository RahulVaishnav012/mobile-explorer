# Exploration report: com.google.samples.apps.nowinandroid.demo.debug

Run `me-20261119T023748-2aef1131`. Result: **partial** (client_end), class `incomplete_stopped`.

## In short

- 2 screen(s) found; 1 action(s) tried, 1 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 2 min 45 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | com.google.samples.apps.nowinandroid.demo.debug, version not recorded (not recorded) |
| Launch activity | com.google.samples.apps.nowinandroid.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-19T02:37:48-0500 |
| Ended | 2026-11-19T02:40:33-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | Search, Settings, Headlines Headlines, Headlines, UI UI |
| S0002 | S0001 | A0001 | [S0002.png](screenshots/S0002.png); [record](states/S0002.json), [tree](hierarchy/S0002.xml) | Search, Settings, Accessibility Follow interest, Follow interest, Android Auto Follow interest, Follow interest |

## What the actions did

| Outcome | Count |
|---|---:|
| new_state | 1 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 2; scroll gestures: 0; areas not fully scanned: S0001 (not_scanned), S0002 (not_scanned).
- Candidate actions left open: 8 (pending 8); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Network

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 0; decrypted HTTPS: 0; plain HTTP: 0; TLS failures: 13; metadata-only connections: 10.

### HTTPS capability

- Proxy CA: CN=mitmproxy, O=mitmproxy, SHA-256 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c (available).
- Device proxy: journal restored; device to proxy: verified.
- CA installed on the device (where observable): not_installed (/data/misc/user/0/cacerts-added/c8750f0d.0 does not exist (user 0)).
- Controlled HTTPS test: not_run. Target application HTTPS capture: tls_failed_for_hosts_the_app_contacts.
- Target trust of user CAs: not_trusted (no network security config declared: platform default for target SDK 36 (user CAs are not trusted by default); inferred, code-level trust settings are not visible).
- Possible pinning or custom trust: TLS failures seen; they do not by themselves show pinning. Possible proxy bypass: ['142.251.126.94:443', '172.217.113.4:443', '172.217.116.4:443'].

### Observed endpoints (12)

| Endpoint | Method | Host | Path | Requests | Statuses | Attribution |
|---|---|---|---|---:|---|---|
| E001 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Accessibility.svg` | 1 | none x1 | not assessed |
| E002 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Android-Auto.svg` | 1 | none x1 | not assessed |
| E003 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Android-Studio.svg` | 2 | none x2 | not assessed |
| E004 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Android-TV.svg` | 1 | none x1 | not assessed |
| E005 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Architecture.svg` | 2 | none x2 | not assessed |
| E006 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Camera-_-Media.svg` | 1 | none x1 | not assessed |
| E007 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Compose.svg` | 2 | none x2 | not assessed |
| E008 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Data-Storage.svg` | 1 | none x1 | not assessed |
| E009 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Games.svg` | 1 | none x1 | not assessed |
| E010 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Headlines.svg` | 2 | none x2 | not assessed |
| E011 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_Testing.svg` | 1 | none x1 | not assessed |
| E012 | GET | firebasestorage.googleapis.com | `/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_UI.svg` | 1 | none x1 | not assessed |

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: {'background': 42, 'temporally_associated': 1}.
- A0001 "Interests" (S0001 -> S0002): N0013 [temporally_associated], N0014 [background], N0015 [background], N0016 [background], N0017 [background], N0018 [background], N0019 [background], N0020 [background], N0021 [background], N0022 [background], N0023 [background], N0024 [background], N0025 [background], N0026 [background], N0027 [background], N0028 [background], N0029 [background], N0030 [background], N0031 [background], N0032 [background], N0033 [background], N0034 [background], N0035 [background], N0036 [background], N0037 [background], N0038 [background], N0039 [background], N0040 [background], N0041 [background]

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'collected', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'collected'}; intervals where capture may have altered behavior: 0
- api discovery: 12 endpoint(s) observed in captured exchanges; this is what was seen, not the application's API surface
- https inspection: 0 decrypted exchange(s), 13 TLS failure(s), 10 metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package

### Limits of the network evidence

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available

Bodies: False; outcomes {'captured': 0, 'truncated': 0, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 2 scrolling area(s) could not be fully scanned: S0001 (not_scanned), S0002 (not_scanned).
- 8 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

1 recorded decision(s), 1 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (21856 bytes), [device-logcat.txt](logs/device-logcat.txt) (125128 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
