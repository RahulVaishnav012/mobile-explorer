# Exploration report: me.fixture.netlab

Run `me-20261118T053654-259a91ee`. Result: **partial** (client_end), class `incomplete_stopped`.

## In short

- 1 screen(s) found; 3 action(s) tried, 3 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: agent-led; engine: appium. Took 3 min 26 s.
- Coverage is partial: see the limits below.

## Facts

| | |
|---|---|
| Application | me.fixture.netlab, version not recorded (not recorded) |
| Launch activity | me.fixture.netlab.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-18T05:36:54-0500 |
| Ended | 2026-11-18T05:40:20-0500 |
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
| no_change | 3 |

## Coverage

- Graph: partial; eligible actions were left open.
- Scrolling areas scanned: 0; scroll gestures: 0; areas not fully scanned: none.
- Candidate actions left open: 6 (pending 6); blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Network

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 2; decrypted HTTPS: 1; plain HTTP: 1; TLS failures: 24; metadata-only connections: 2.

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
| E001 | GET | 127.0.0.1 | `/api/items/44` | 1 | 200 x1 | not assessed |
| E002 | POST | netlab.test | `/api/items` | 2 | 502 x1, 201 x1 | not assessed |
| E003 | POST | netlab.test | `/api/items` | 1 | 201 x1 | not assessed |
| E004 | GET | netlab.test | `/api/items/42` | 4 | 200 x3, none x1 | verified 1 |
| E005 | GET | netlab.test | `/api/items/43` | 6 | none x2, 200 x4 | verified 1 |
| E006 | GET | netlab.test | `/api/large` | 2 | 200 x2 | not assessed |
| E007 | GET | netlab.test | `/api/missing` | 1 | 404 x1 | not assessed |
| E008 | GET | netlab.test | `/api/sensitive` | 1 | 200 x1 | not assessed |

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: {'background': 43, 'temporally_associated': 3}.
- A0001 "GET item" (S0001 -> None): N0024 [background], N0025 [temporally_associated], N0026 [background]
- A0002 "GET ignoring proxy" (S0001 -> None): N0027 [temporally_associated], N0028 [background], N0029 [temporally_associated], N0030 [background], N0031 [background], N0032 [background], N0033 [background], N0034 [background], N0035 [background]
- A0003 "HTTPS GET item" (S0001 -> None): N0038 [background], N0039 [background], N0040 [background]

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'collected', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'collected'}; intervals where capture may have altered behavior: 0
- api discovery: 8 endpoint(s) observed in captured exchanges; this is what was seen, not the application's API surface
- https inspection: 1 decrypted exchange(s), 24 TLS failure(s), 2 metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package

### Limits of the network evidence

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available

Bodies: True; outcomes {'captured': 2, 'truncated': 0, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- 6 candidate action(s) were left open: pending.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Agent-led details

3 recorded decision(s), 3 made after reading the screen image. Details: `agent/decisions.jsonl`.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (11615 bytes), [device-logcat.txt](logs/device-logcat.txt) (24594 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
