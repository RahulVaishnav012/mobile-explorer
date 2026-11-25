# Phase 9 Gate C, second part (2026-11-18): journaled adb reverse route

Development evidence. Scenario evidence is under `gate-c2/` (01-readiness, 02-fixture, 03-http, 04-bypass, 05-explore, 06-passthrough, 07-cancel, 08-nia, 09-cleanup). Earlier part: `GATE_C_RESULTS.md`. Phase 9 stays IN_PROGRESS.

## The route that worked
Device `tcp:18080` is mapped by a journaled `adb reverse` (executed through the execution host's ADB server) to host `tcp:18080`, where `mitmdump` listens on loopback only; the device system proxy is `127.0.0.1:18080`. A device-side TCP connect to it succeeded (`rc=0`), so this is real reachability, not ping. Android does not send loopback URLs through the proxy, so the fixture uses a synthetic hostname (`netlab.test`) and the proxy routes the two fixture origins to its own loopback listeners at the upstream connection (policy `route_upstream`; the recorded request is what the client sent, `routed_to` states the real upstream; upstream TLS verification stays on, trusting the fixture server's self-signed certificate whose SAN covers `netlab.test` and `127.0.0.1`).

## Verified exchanges (proxy against the server's independent log, joined on a unique synthetic request id)
Agent-led session (every action chosen after reading the screen image, code passed with `--seen`), final configuration:
| Request id | Request | Proxy | Server log | App's own log | Decryption |
|---|---|---|---|---|---|
| nl-58eo5qjp0-6 | POST /api/items | 201, body captured and redacted | 201 | yes | plain HTTP |
| nl-58lo2j5oi-7 | GET /api/sensitive | 200, redacted | 200 | yes | plain HTTP |
| nl-58tjq85gv-8 | GET /api/large (1 MiB) | 200, truncated at 262,144 | 200, 1,048,576 bytes | yes | plain HTTP |
| nl-59033zfuu-9 | GET /api/large gzip (4 MiB decoded) | 200, decoded bound 262,144 | 200, 15,327 bytes | yes | plain HTTP |
| nl-597h3d0j4-10 | GET /api/missing | 404 | 404 | yes | plain HTTP |
| nl-59dqvbtjd-11 | POST /api/items | 201, request body redacted | 201 | yes | **decrypted HTTPS** |
| nl-5a04g85xc-13 | GET /api/items/43 | 200 | 200 | yes | **decrypted HTTPS** |
Earlier first HTTP proof (before the final routing change): GET `nl-4nfuv9x3t-1` 200 (proxy flow, server record and screen agree). Later sessions: `nl-5d59ki5a8-14` (HTTP) and `nl-5e20qaxev-16` (HTTPS) verified; runtime-led `explore`: seven of eight exchanges matched the server (ids -17 to -24). Per-exchange method, path, status and byte counts agree wherever a server record exists.

HTTPS (client-side and upstream results recorded separately): the app process accepted TLS 1.3 from the proxy (client TLS established, ALPN http/1.1) and received `200`: effective trust of the system CA **observed from an app process**; the proxy's upstream TLS to the fixture server was established with verification on.

## Bodies, redaction, limits
Limits 256 KiB encoded, 256 KiB decoded, 16 MiB aggregate, raw retention OFF (no raw directory was created). None of nine synthetic secrets (passwords, api keys, token, cookies, e-mail, query token) appears anywhere in flows, record, inventory, correlation or summary; request and response bodies show `<redacted:value>` / `<redacted:email>`. Truncation recorded with reason; the aggregate limit was not reached (stored 524,840 bytes of 16 MiB), so overflow behavior was not exercised live (tested offline).

## API inventory, attribution, correlation (real flows)
Inventory: 7 endpoints observed in the 8-flow session (method, host, port, path, statuses, counts, decryption classes), no route normalization needed. Attribution `verified` for every exchange whose unique id appears in both the proxy flow and the app's own log; method, host, path and timing alone never verify. Correlation: gesture start/end intervals (agent-led and runtime-led), clocks measured through the run and interpolated (the host clock drifts several seconds against this machine); verified exchanges are `directly_correlated`, earlier-session events are `before_run_start`; classes never state a cause.

## Integration, interruption, cleanup
- Agent-led and runtime-led (DFS) with capture: both work; capture issued no device input (tests).
- Collector stopped mid-session: ME detected it, restored the previous proxy (read back), removed the route, fell back to passive observation, recorded the altered interval.
- Cancellation (SIGTERM of the session service) with a proxy active: proxy restored, reverse mapping removed, no process left, lock released, evidence kept, manifest `interrupted`; a crash recovery with `network restore` also worked on a real journal.
- Proxy bypass (one extra journaled reverse mapping): the bypassing request reached the server (`nl-5dhq17lm4-15`) and no proxy flow carries it; the passive observer did not see that short connection, so bypass is shown by the server log, not by the observer.
- Passthrough: plain HTTP still captured; the HTTPS request failed in the app (`SSLHandshakeException`: the relayed connection ends at the fixture server's self-signed certificate, which the app does not trust); **no passthrough metadata record was produced** (gap).
- Final state: proxy empty, no adb reverse or forward, no collector or observer or server process, no device lock; fixture and ME CA files left in place; the temporary system CA still mounted.

## Now in Android (default target), reported separately
Read configuration: none declared, so system CAs are trusted by platform default and user CAs are not; pinning not visible. Agent-led navigation only (Interests, Saved), upstream limited to loopback, excluded domains dropped. **No Now in Android request passed through the proxy** (its lists were empty, its start-up requests happened before the capture began, and a restart needs a lifecycle authorization I do not have): its HTTPS visibility is **not observed**. Nine TLS failures were device-wide system services outside the patched namespaces and are reported as unattributed, not as the target's. Its external destinations stay unreachable on this emulator.

## Defects found and fixed during this part (all with tests)
`adb` epoch log lines are space-padded and were not parsed (no app-side evidence, no verified attribution); capture polling shared the runner's reaping exec path (one lost command reaped Appium and the collector); the fallback threshold counted other processes' TLS failures; upstream connection routing and streamed bodies conflicted with `map_remote` (routing now at the upstream connection); a single averaged clock offset put events before their action; earlier-session log events made current exchanges look like background traffic and inflated the inventory; TLS failures were attributed to the target.

## Open issues and gaps
1. **Intermittent proxy stall**: 2 of about 25 plain-HTTP exchanges (`nl-59kxxvoiq-12`, then `GET /api/missing` in the DFS run) reached the proxy but never the server; the app timed out after 20 s, the proxy recorded them as incomplete. Not reproduced in isolation; cause not established (a keep-alive reuse problem between routed origins is a hypothesis only).
2. **Lease and host stability**: five attempts lost their daemons to the runner's lease watcher or a runner reap during a 20 to 90 s host stall or clock adjustment; mitigations: non-reaping observer path, `start_order: after_engine`, `lease_seconds`. The cause on the host is not proven.
3. Passthrough metadata not recorded; HTTP/2, WebSocket and QUIC not validated; physical USB and Wi-Fi devices not validated; persistence of the system CA across a reboot not verified (temporary by design).
4. Now in Android's HTTPS capability toward the ME CA: not observed.

## Final offline run (2026-11-18)
`tests/run_offline.py --all`: 260 passed, 0 failed in 16 suites (skill 30, lifecycle 27, state 15, state-followup 11, dfs 15, requirements 13, followup 5, engines 9, recovery 6, agent 33, report 10, platform 9, permissions 28, workflow 19, network 12, capture 18). Records: DEC-098, IMP-096, EV-102.
