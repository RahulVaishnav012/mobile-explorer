# Exploration report: com.crewhubapp

Run `me-20261123T045107-f7d8cb41`. Result: **completed**.

This directory is not an exploration run (it holds a lifecycle or other operation); the exploration figures below are empty.

## In short

- 0 screen(s) found; 0 action(s) tried, 0 completed, 0 failed; 0 skipped (reasons under Coverage).
- Mode: unknown; engine: not recorded. Took 1 min 18 s.
- All actions the explorer was allowed to take were tried; this is not full coverage of the app.

## Facts

| | |
|---|---|
| Application | com.crewhubapp, version not recorded (not recorded) |
| Launch activity | not recorded |
| Device | sdk_gphone64_x86_64, Android 14 (API 34), x86_64, device type not recorded, emulator-5556 |
| Started | 2026-11-23T04:51:08-0500 |
| Ended | 2026-11-23T04:52:26-0500 |
| Failures / retries | 0 failed action(s); 0 retry(ies) |
| Recovery | none recorded |

The application version is not part of this run's evidence (`platform` records it).

## Coverage

- Graph: not recorded.
- Scrolling areas scanned: not recorded; scroll gestures: not recorded; areas not fully scanned: none.
- Candidate actions left open: 0; blocked by a dialog or prompt: 0.
- This summarizes what this run reached; it is not a measure of how much of the application exists.

## Network

- Capture mode requested: proxy; at the end: proxy. Exchanges seen by the proxy: 0; decrypted HTTPS: 0; plain HTTP: 0; TLS failures: 0; metadata-only connections: 0.

### HTTPS capability

- Proxy CA: CN=mitmproxy, O=mitmproxy, SHA-256 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c (available).
- Device proxy: journal restored; device to proxy: verified.
- CA installed on the device (where observable): installed_verified (a file with this CA's name exists and its SHA-256 fingerprint matches; this shows installation, not that any app trusts it).
- Controlled HTTPS test: not_run. Target application HTTPS capture: no_target_traffic_observed.
- Target trust of user CAs: not_trusted (no network security config declared: platform default for target SDK 36 (user CAs are not trusted by default); inferred, code-level trust settings are not visible).
- Possible pinning or custom trust: no TLS failures recorded. Possible proxy bypass: none seen.

### Observed inventory entries (0)

- 0 observation row(s) reconcile to 0 exchange(s) (0 proxy, 0 app-log only; 0 app-log row(s) corroborate a proxy exchange), 0 distinct resource(s) and 0 entr(ies) (by class {'api_like': 0, 'media_static': 0, 'unknown': 0}). Entries are method + host + path patterns; they are not a count of business APIs.

No endpoint was observed in captured exchanges.

### Correlation with actions (inferred from timing; never a proven cause)

- Event classes: None.

### Completeness (reported separately)

- ui exploration: see the exploration section of this report: coverage, unresolved areas and stop reason are reported there; this capture says nothing about it
- network capture: mode at end: proxy; sources: {'sockets': 'collected', 'counters': 'unavailable', 'logcat': 'unavailable', 'har': 'not_collected: needs an authorized capture (proxy and certificate); see setup/PHASE9_SCOPE.md', 'proxy': 'not_collected: the proxy produced no events'}; intervals where capture may have altered behavior: 0
- api discovery: 0 inventory entr(ies) from 0 exchange(s) (0 observation row(s) before reconciling app-log rows with proxy exchanges); entries are method+host+path patterns, not business APIs, and this is what was seen, not the application's API surface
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
- the device clock ran at 1.0156 times the host clock during the window: the offset is valid only near the samples

Bodies: True; outcomes {'captured': 0, 'truncated': 0, 'omitted': 0, 'unavailable': 0, 'redaction_failed': 0}. Raw retention: no raw flows were kept. The files under `network/` can contain sensitive data even after redaction; do not share them without review.

### Full exchange capture (sensitive evidence kept apart)

- Complete exchanges: 0; body states {}; largest body None; capture-incomplete: False ; open at shutdown: [].
- Meaning of complete: the whole message as mitmproxy exposes it; not wire bytes, HTTP framing or TLS records.
- The unredacted exchanges are in a protected owner-only directory on the capture host (`/home/kali/me-protected-evidence/wtcrew-rehearsal-20261123/me-20261123T045107-f7d8cb41/s1060b5ccf5`, manifest SHA-256 1564d99bc0e5bb1acefbe39fb04f7ec6883975aa0e3ecd9fd3777f3f9cc7d145). They are not copied into this report; the redacted records link to them by flow id.

## Limits of this result

- Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.
- A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried.
- No platform inventory is attached (package version, components); run `platform` to collect it.

## Device logs

- [device-crash.txt](logs/device-crash.txt) (38 bytes), [device-logcat.txt](logs/device-logcat.txt) (6770 bytes). Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data.

## Where things are

- `reports/report.json`: the same facts for tools
- `integrity.json`: sha256 of every evidence file
- `manifest.json`: run identity, device, settings, final status
- `traversal.json`: visit order, edges, backtracks, coverage
- `states/`: one record per screen found
- `screenshots/`: one picture per screen (S0001.png ...)
- `hierarchy/`: the UI tree of each screen
- `actions/`: every action tried or skipped, scroll gestures
- `logs/`: run log, runner events, device logs (device-logcat.txt)
- `errors/`: failures and failure pictures
- `network/`: network capture: flows, API inventory, correlation, HTTPS capability, proxy journal (sensitive: see the network section)
- `device/`: device identity and platform inventory when collected

## Check this report

Rebuild it from the evidence: `me.py report --run <this directory> --out <new directory>`. Check that nothing changed since the run ended: `me.py verify-run --run <this directory>` (compares every file with `integrity.json`; it detects accidental changes, it does not prove who made them).
