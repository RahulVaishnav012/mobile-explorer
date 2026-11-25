# Exploration report: me.fixture.netlab

Run `me-20261118T054158-91e8f53e`. Result: **completed**, class `complete_no_unresolved`.

## In short

- 1 screen(s) found; 9 action(s) tried, 9 completed, 0 failed; 3 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: appium. Took 2 min 25 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | me.fixture.netlab, version not recorded (not recorded) |
| Launch activity | me.fixture.netlab.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-18T05:41:58-0500 |
| Ended | 2026-11-18T05:44:23-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | http://netlab.test:18081, https://netlab.test:18443, http://127.0.0.1:18081, GET item, POST item, GET sensitive |

## What the actions did

| Outcome | Count |
|---|---:|
| no_change | 9 |
| skipped_input | 3 |

## Coverage

- Graph: graph_exhausted; the explorer exhausted the eligible actions of the screens it reached.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- 3 candidate action(s) text fields not typed into (no input permission for them).
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Network

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 8; decrypted HTTPS: 2; plain HTTP: 5; TLS failures: 10; metadata-only connections: 2.

### HTTPS capability

- Proxy CA: CN=mitmproxy, O=mitmproxy, SHA-256 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c (available).
- Device proxy: journal restored; device to proxy: verified.
- CA installed on the device (where observable): not_installed (/data/misc/user/0/cacerts-added/c8750f0d.0 does not exist (user 0)).
- Controlled HTTPS test: not_run. Target application HTTPS capture: captured_verified_target_traffic.
- Target trust of user CAs: trusted (base-config trust anchors: ['system', 'user']; system CAs: trusted by base-config).
- Possible pinning or custom trust: TLS failures seen; they do not by themselves show pinning. Possible proxy bypass: none seen.

### Observed endpoints (8)

| Endpoint | Method | Host | Path | Requests | Statuses | Attribution |
|---|---|---|---|---:|---|---|
| E001 | GET | 127.0.0.1 | `/api/items/44` | 1 | none x1 | not assessed |
| E002 | POST | netlab.test | `/api/items` | 2 | 201 x2 | verified 1 |
| E003 | POST | netlab.test | `/api/items` | 2 | 201 x2 | verified 1 |
| E004 | GET | netlab.test | `/api/items/42` | 2 | 200 x2 | verified 1 |
| E005 | GET | netlab.test | `/api/items/43` | 2 | 200 x2 | verified 1 |
| E006 | GET | netlab.test | `/api/large` | 4 | 200 x4 | verified 2 |
| E007 | GET | netlab.test | `/api/missing` | 2 | none x2 | verified 1 |
| E008 | GET | netlab.test | `/api/sensitive` | 2 | 200 x2 | verified 1 |

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: {'before_run_start': 16, 'directly_correlated': 7, 'temporally_associated': 24}.
- A0001 "http://netlab.test:18081" (S0001 -> None): N0017 [temporally_associated], N0018 [temporally_associated], N0019 [temporally_associated], N0020 [temporally_associated], N0021 [temporally_associated], N0022 [temporally_associated]
- A0002 "https://netlab.test:18443" (S0001 -> None): N0020 [temporally_associated], N0021 [temporally_associated], N0022 [temporally_associated]
- A0003 "http://127.0.0.1:18081" (S0001 -> None): N0020 [temporally_associated], N0021 [temporally_associated], N0022 [temporally_associated]
- A0004 "GET item" (S0001 -> None): N0020 [temporally_associated], N0021 [temporally_associated], N0022 [temporally_associated], N0024 [temporally_associated]
- A0005 "POST item" (S0001 -> None): N0023 [directly_correlated], N0024 [temporally_associated], N0026 [temporally_associated]
- A0006 "GET sensitive" (S0001 -> None): N0025 [directly_correlated], N0026 [temporally_associated]
- A0007 "GET large" (S0001 -> None): N0027 [directly_correlated], N0028 [temporally_associated], N0030 [temporally_associated]
- A0008 "GET large gzip" (S0001 -> None): N0029 [directly_correlated], N0030 [temporally_associated]
- A0009 "GET missing" (S0001 -> None): N0031 [directly_correlated], N0032 [temporally_associated]
- A0010 "HTTPS GET item" (S0001 -> None): N0033 [directly_correlated], N0034 [temporally_associated], N0035 [temporally_associated], N0036 [temporally_associated], N0037 [temporally_associated], N0038 [temporally_associated], N0042 [temporally_associated]
- A0011 "HTTPS POST item" (S0001 -> None): N0036 [temporally_associated], N0037 [temporally_associated], N0038 [temporally_associated], N0039 [temporally_associated], N0040 [directly_correlated], N0041 [temporally_associated], N0042 [temporally_associated], N0043 [temporally_associated], N0044 [temporally_associated]
- A0012 "GET ignoring proxy" (S0001 -> None): N0045 [temporally_associated], N0046 [temporally_associated], N0047 [temporally_associated]

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'collected', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'collected'}; intervals where capture may have altered behavior: 0
- api discovery: 8 endpoint(s) observed in captured exchanges; this is what was seen, not the application's API surface
- https inspection: 2 decrypted exchange(s), 10 TLS failure(s), 2 metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package

### Limits of the network evidence

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available

Bodies: True; outcomes {'captured': 7, 'truncated': 2, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (11615 bytes), [device-logcat.txt](logs/device-logcat.txt) (31389 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
