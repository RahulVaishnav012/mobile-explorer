# Phase 9 Gate B results (2026-11-17, offline)

Development evidence. No device, no live network, no tool installed, no CA generated, no proxy set. Gate A: `setup/PHASE9_GATE_A.md`; Gate C proposal: `setup/PHASE9_GATE_C.md`.

## Read-only host inspection (authorized)
Execution host: Python 3.13.12, OpenSSL, 8 CPUs, ~8 GB RAM free, 339 GB disk free, ports 8080/8081/8888/18080 free; **no mitmdump or mitmproxy module** (installation proposal in Gate C); `~/.mitmproxy` holds an older CA of unknown origin (identity recorded in Gate C, key never read); the emulator reaches the host alias; device proxy unset.

## Implemented (all offline)
- `me_mitm_addon.py` (new): mitmdump addon; observes only; bodies streamed through bounded counters; decoded size bound; aggregate limit; redaction before writing; redaction failure omits the body; raw retention only by explicit policy (0700/0600, sensitive, never beside the redacted output); exclusions; TLS and connection metadata; incomplete flows recorded.
- `me_netcap.py` (new): capture policy (fail-closed), `CaptureEngine` interface, mitmproxy adapter (ownership by environment marker, health, incremental collection, export without raw, cleanup), passive adapter (managed host loop), `CaptureManager` (decision, journal-backed proxy, polling, degradation to passive with verified restoration, evidence export), provisioning cache, protocol status table.
- `me_netproxy.py` (new): system proxy read/apply/restore with a journal written before the change, conflict-aware verified restoration, device-to-proxy probe, CA identity and device installation state (root read-only), target trust from the declared network security configuration, setup_required result, provisioning plan with exact token, saved setup guide.
- `me_network.py`: `me.network/2` (v1 still valid), proxy flow events, attribution (verified only with the app's own log naming the exchange), API inventory with justified normalization, correlation with gesture intervals and measured clock offsets.
- `me.py`: `--network-policy` for `explore` and `agent start`, capture start and stop around the run (also on cancellation), `network setup|provision|restore`; `me_dfs.py` and `me_agent.py`: gesture start and end times on action records (additive); `me_report.py`: Network section with four separate completeness lines; `me_lifecycle.py`: uid read for Android 14 (`appId=`) in `network-watch`.
- References: `network.md` (rewritten, progressive), `https-provisioning.md` (new, loaded only for HTTPS setup); SKILL.md routing row and one boundary sentence (still 100 lines, description 1019 of 1024).
- Fixture (offline only): `fixture/` (app source, build script, built APK sha256 f0c2131b10d55dcf924c26667e5b7e8265de5c3b4bf95b76a5ffcf6efb199c62, not installed), `fixture_server.py` (pure `route()`, own request log, not started), `make-server-cert.sh` (not run). The real `aapt2` output of the fixture's network security config parses and is assessed as trusting user CAs.

## Checks
Suite `capture` (15 tests, tests/phase9/test_capture_offline.py) plus the earlier `network` suite (12). Real mitmproxy flow objects (mitmproxy 12.2.3) exercised the addon in-process (no socket, no CA). Process ownership tests use a fake mitmdump and decoy processes; the proxy journal tests use a fake device; manager scenarios use a fake adb and fake mitmdump on a local host directory. Full offline run result: see the tracker entry.

## Known gaps (not hidden)
- No live run of anything. The collector scripts, `settings put global http_proxy` behavior on Android 14, the device probe, and mitmdump's behavior with `--ignore-hosts` and real clients are unvalidated.
- HTTP/2, WebSocket (handshake and counts), TLS passthrough metadata hooks are implemented but not validated; QUIC is not carried; physical USB and Wi-Fi devices not validated (none available).
- The network security config reader reports trust anchors and pins but not the domain names inside domain-config entries (aapt2 prints them as text nodes, which the reader does not parse).
- A captured exchange can be marked verified as the target's only when the app logged it; many apps log nothing, so most proxy traffic of a real target will stay `unknown` or `inferred`.
