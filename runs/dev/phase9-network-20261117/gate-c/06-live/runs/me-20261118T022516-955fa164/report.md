# Exploration report: me.fixture.netlab

Run `me-20261118T022516-955fa164`. Result: **completed**, class `complete_no_unresolved`.

## In short

- 1 screen(s) found; 9 action(s) tried, 9 completed, 0 failed; 3 skipped (reasons under Coverage).
- Mode: runtime-led depth-first search; engine: appium. Took 3 min 15 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | me.fixture.netlab, version not recorded (not recorded) |
| Launch activity | me.fixture.netlab.MainActivity |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-18T02:25:16-0500 |
| Ended | 2026-11-18T02:28:31-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | restores 0, back_presses 0, replays 0, app_exits 0, activations 0 |

The application version is not part of this run's evidence (`platform` records it).

## Screens found

| Screen | Reached from | Via action | Evidence | Some clickable labels |
|---|---|---|---|---|
| S0001 | start |  | [S0001.png](screenshots/S0001.png); [record](states/S0001.json), [tree](hierarchy/S0001.xml) | http://10.0.2.2:18081, https://10.0.2.2:18443, http://10.0.2.2:18081, GET item, POST item, GET sensitive |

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

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 0; decrypted HTTPS: 0; plain HTTP: 0; TLS failures: 0; metadata-only connections: 0.

### HTTPS capability

- Proxy CA: CN=mitmproxy, O=mitmproxy, SHA-256 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c (available).
- Device proxy: journal restored; device to proxy: failed.
- CA installed on the device (where observable): not_installed (/data/misc/user/0/cacerts-added/c8750f0d.0 does not exist (user 0)).
- Controlled HTTPS test: not_run. Target application HTTPS capture: no_https_traffic_observed.
- Target trust of user CAs: trusted (base-config trust anchors: ['system', 'user']; system CAs: trusted by base-config).
- Possible pinning or custom trust: no TLS failures recorded. Possible proxy bypass: none seen.

### Observed endpoints (0)

No endpoint was observed in captured exchanges.

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: {'temporally_associated': 1}.
- A0001 "http://10.0.2.2:18081" (S0001 -> None): no event observed in its interval
- A0002 "https://10.0.2.2:18443" (S0001 -> None): no event observed in its interval
- A0003 "http://10.0.2.2:18081" (S0001 -> None): no event observed in its interval
- A0004 "GET item" (S0001 -> None): no event observed in its interval
- A0005 "POST item" (S0001 -> None): N0001 [temporally_associated]
- A0006 "GET sensitive" (S0001 -> None): N0001 [temporally_associated]
- A0007 "GET large" (S0001 -> None): no event observed in its interval
- A0008 "GET large gzip" (S0001 -> None): no event observed in its interval
- A0009 "GET missing" (S0001 -> None): no event observed in its interval
- A0010 "HTTPS GET item" (S0001 -> None): no event observed in its interval
- A0011 "HTTPS POST item" (S0001 -> None): no event observed in its interval
- A0012 "GET ignoring proxy" (S0001 -> None): no event observed in its interval

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'collected', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'not_collected: the proxy produced no events'}; intervals where capture may have altered behavior: 0
- api discovery: 0 endpoint(s) observed in captured exchanges; this is what was seen, not the application's API surface
- https inspection: 0 decrypted exchange(s), 0 TLS failure(s), 0 metadata-only connection(s); decrypted traffic is verified as the target's only where evidence ties it to the package

### Limits of the network evidence

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available

Bodies: True; outcomes {'captured': 0, 'truncated': 0, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (8373 bytes), [device-logcat.txt](logs/device-logcat.txt) (48118 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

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
