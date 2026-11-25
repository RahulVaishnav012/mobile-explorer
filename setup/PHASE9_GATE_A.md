# Phase 9 Gate A: inspection and architecture proposal (2026-11-17)

Status: PROPOSAL for owner review. Nothing below is implemented. No code, device, proxy, certificate, host or tool was changed. Phase 9 stays IN_PROGRESS. Implementation approval (Gate B) and live-device or provisioning approval (Gate C) are separate and neither is given.

This supersedes the "no live interception" scope of `PHASE9_SCOPE.md` section 2 only as a proposal; the offline passive work recorded there stays valid. Completed phases keep their recorded qualifications; nothing here claims universal Android compatibility.

## 1. What exists (read-only inspection)
| Area | Present | Gap |
|---|---|---|
| Passive collection | `network-watch` (me_lifecycle.py `NETWORK_SCRIPT`, `Ops.network_watch`): the app uid's socket tables, per-uid counters, app-process logcat, host and device clock per sample; read-only, no lock, never retried. Never run on a device. | not part of `explore` or `agent`; one bounded window per command |
| Parsers and record | `me_network.py`: sockets, counters, logcat, HAR import; `me.network/1` record (events hold observed facts, source and field table, limitations); `validate` with residual-secret scan | no mitmproxy source; no endpoint inventory; no per-flow identity beyond `N000n` |
| HAR | import only (`parse_har`); no export | export of redacted HAR not needed for the live path (see section 3) |
| Bodies | deliberately never copied (request/response bodies, header values, cookies, query values); only names, sizes, status, timing | body capture under policy, limits, truncation records, raw/redacted separation are all missing |
| Correlation | `correlate`: windows around action record time (lookback/settle), classes linked_candidate, ambiguous, before_run_start, outside windows, time_unaligned; never "high" from timing; background/repeated; operator expectations | uses the action record time (completion after capture), not gesture start and end; no attribution field; no state links |
| Redaction | `me_redact.py` (known secrets, token shapes, e-mails, password fields, rectangles) | no header/body/JSON-field policy |
| Proxy and certificates | none in ME. `permissions.py` changes Wi-Fi (`svc wifi`) with a persisted recovery plan (`me.recovery-plan/1`, written before the first change) and read-back verification: the pattern to reuse for proxy settings | no proxy setting, no CA handling, no provisioning, no restoration of a proxy |
| Recorded device facts | `platform` inventory: target SDK, `INTERNET`; the Now in Android demo build targets SDK 36 | the effective network security config of the target is not read: unverified whether it trusts user CAs |
| Reports | `me_report.collect_facts/render_md/write_report` read run files; sealed with `integrity.json` | no network section |
| Sessions | agent-led service (one validated action per request, image gate), runtime-led DFS (`explore`); both record `actions/actions.jsonl` with whole-second record time; agent keeps `agent/requests.jsonl` (started/finished) and `device-calls.jsonl` (time of the gesture call) | action boundaries are not sub-second in the runtime-led recorder |
| Tools on this machine | `mitmdump` 12.2.3 (Python 3.13) installed at `/usr/bin`; `~/.mitmproxy` does not exist, so **no CA has been generated** | CA generation is a first-run side effect: needs approval; the execution host's tools were not inspected (would need SSH): unverified |
| Devices | one emulator seen (Android 10) and a disposable Android 14 AVD (Phase 7); physical devices: none seen, untested | physical USB and Wi-Fi validation cannot be done now: will be recorded as `not validated`, not dropped |

## 2. Proposed requirement classification
Original Phase 9 scope (needed anyway): destinations, methods, paths, status; metadata where authorized; timing and failures; correlation; background and repeated requests; limitation documentation; redaction; observed versus inferred. The roadmap left "collection capability to be chosen"; mitmproxy plus passive fallback is the choice you directed.

Extensions beyond the original roadmap text, with cost (S about 1 working day with tests, M about 2-3, L about a week; offline work plus live validation shown separately):
| Extension | Why not in the original text | Cost | Proposal |
|---|---|---|---|
| Managed mitmdump session and addon, health, process ownership | the chosen capability | M | in |
| Device proxy manager with recovery journal, ME-owned-change restoration, conflict reporting | needed to use the chosen capability safely | M | in |
| CA state, setup guide, `setup_required`, preauthorized policy, provisioning refusal | needed for HTTPS | M | in; guide and detection first, approved provisioning steps limited to what is verifiable |
| Body capture with limits, truncation, raw/redacted separation, retention policy | roadmap implies bodies ("sensitive response data") | M | in, off by default |
| API inventory with route normalization (observed vs inferred) | roadmap says endpoints/destinations | S-M | in, minimal |
| Sub-second action start/end times in both exploration modes | needed for honest correlation; touches Phase 3-4 recorders additively | S | in; additive fields, `me.actions` consumers unchanged |
| Combined report section and completeness lines | requested | S | in |
| Remote capture host and multiple connected devices (explicit selection only) | deployment scope | M | in as configuration and checks; concurrent multi-device exploration not built |
| USB, Wi-Fi device routing | deployment scope | M design, validation blocked | design and offline checks in; live validation recorded `not validated` (no physical device) |
| WebSocket, HTTP/2, QUIC, DNS | protocol breadth | M each | HTTP/1.1 and HTTPS first; mitmproxy may carry HTTP/2 and WebSocket but they stay `not validated` until tested; QUIC `unsupported/blocked`; DNS stays passive-source only |
| Controlled HTTP/HTTPS fixture (app and server) | needed to validate "known action, matching event" and the trust boundary | M (one local fixture app, one host-side server) | in, needs Gate C approval to build and install |
Nothing is silently deferred: each row above gets an implementation and validation status in the final report.

## 3. Proposed architecture (smallest complete HTTP and trusted-HTTPS integration)
Principle: capture is a separate observer. It never chooses navigation actions, never loops, and never caps exploration. In agent-led mode it starts with the session and stops with `end` or on interruption; Claude still inspects every image and picks every action. In runtime-led mode it wraps `explore` the same way. A capture failure never stops exploration.

Components (logical responsibilities; fewer files than the suggested list):
1. `me_netcap.py` (new): `NetworkCaptureEngine` interface (`check_capabilities`, `initialize`, `start`, `health`, `collect`, `stop`, `export`, `cleanup`); the mitmproxy adapter (managed `mitmdump` child with session id and run id, ownership by pid plus start time plus command marker, readiness probe, health, partial evidence kept, stops only its own process); the passive adapter wrapping the existing `network-watch`; the manager that picks mode `off | passive | proxy` and records every transition. Runs locally or on a configured capture host through the existing runner (no host values hardcoded).
2. `me_mitm_addon.py` (new, runs inside mitmdump; the only file that imports mitmproxy): streams one JSON line per flow to a session file with monotonic and wall times, method, URL parts, header names and values (value redaction applied at write time), status, durations, TLS outcome and client address; bodies only if policy enables them, with per-body limit applied to decoded data, aggregate limit with explicit overflow behavior (`bodies_dropped_storage_limit`, never an action or duration cap), omission/truncation/decode failures recorded per flow; raw flow store only when the policy retains it (see below).
3. `me_netproxy.py` (new): device proxy manager and provisioning state. Reads the current proxy first, writes `device/proxy-recovery-journal.json` before any change, applies the Android system proxy (`settings put global http_proxy host:port`; the emulator `-http-proxy` flag is not used and is not treated as equivalent), verifies by read-back and by a connectivity probe, restores only ME-owned changes, reports conflicts (the setting changed by someone else meanwhile) instead of overwriting, reports restoration `pending` until verified, and re-checks on every run. Certificate side: public CA identity (subject, SHA-256), whether it is installed where detectable (read-only listing on a rooted emulator; otherwise `unknown`), the device-specific setup guide, the structured `setup_required` result with options and the recorded decision. No CA private key is ever written to project config, reports or run directories; it stays in the capture host's mitmproxy directory with restrictive permissions.
4. Extensions inside existing files, not new ones: `me_network.py` (mitmproxy event source, endpoint inventory, correlation v2 with action intervals, attribution, state links; record schema `me.network/2` additive, `/1` records still validate), `me_redact.py` (header, cookie and JSON-field policy), `me_report.py` (combined network section and four completeness lines), `me.py` (options and a `network setup|status|restore` command), `me_agent.py` and `me_explorer.py` (start, stop and boundary markers only), `reference/network.md` plus one new `reference/https-provisioning.md` loaded only for HTTPS setup.
5. Policy: `--network-policy FILE` (JSON, external): mode, capture host and proxy profile reference, body capture on/off and limits, retention of raw flows, exclusions, and whether provisioning steps are preauthorized (exact steps, device serial, CA fingerprint). Noninteractive invocation without a policy: result `setup_required` with the selected fallback applied (passive), never waiting for input. Interactive: the three choices (set up now, continue without, show instructions) are returned as a structured result for Claude to put to you; one notice per known limitation per run; a remembered decision is a cache keyed by device identity, Android user, CA fingerprint and proxy endpoint and is re-verified, never treated as authorization.

Four separate readiness facts, each `verified | inferred | unknown`: device reaches proxy; CA identity and installation; controlled HTTPS test success (fixture); target app HTTPS capture success. A fixture or browser success never marks the target as trusting the CA. A TLS failure alone is recorded as `tls_failure`, not as pinning; pinning, custom trust, proxy bypass, application-layer encryption and unavailable traffic are reported as hypotheses with the evidence that supports each.

Fallback when interception breaks app connectivity: the app's own failures (connect and TLS errors) trigger a recorded decision to restore the previous working proxy state (or none), verify it by read-back and probe, continue with passive observation, and mark the interval in which capture altered behavior. Restoration is promised only within the approved policy and never claimed under every failure; after a crash the journal makes the pending state visible to the next run.

Attribution and correlation: each flow carries `app_attribution: verified | inferred | unknown`. `verified` only from evidence that names the package (for example a per-uid source that matches a connection, or an app log line naming the request); a device-wide proxy also carries other apps and system services, so hostname, timing or the selected target alone give `inferred` or `unknown`. A UI action marker gives an interval (gesture start and end with clock uncertainty), never causation; classes stay directly_correlated (only with explicit evidence), temporally_associated, background, unknown. Observations and inferred relationships live in separate structures.

Storage and privacy: bodies off by default; per-body and aggregate limits; omission, truncation and failures recorded; raw HAR or flow dumps are never written beside redacted reports automatically; retaining raw needs an explicit policy, `0700/0600` permissions and a sensitivity marker; redacted and raw flow identifiers keep provenance through a flow id plus a raw reference that exists only when raw is retained. Endpoint normalization is inferred and keeps the observed URLs' evidence; routes are not merged without a stated reason (for example a repeated numeric or UUID segment).

Routing by device type: emulator (the emulator's alias for the host loopback reaches a proxy bound on the machine that runs the emulator; a proxy on another machine needs a verified route); USB device (ADB connectivity does not prove proxy reachability; options are the host's LAN address or an ME-owned `adb reverse`, which is a device change to journal); Wi-Fi device (same LAN reachability needed, plus the listen address and firewall). Each is checked by a probe, not assumed.

## 4. Exact proposed file changes
New: `scripts/me_netcap.py`, `scripts/me_mitm_addon.py`, `scripts/me_netproxy.py`, `reference/https-provisioning.md`, `tests/phase9/` additions (same suite `network`, plus a fixture HTTP/HTTPS server helper and fake mitmproxy flow files), one fixture app source under dev evidence (needs approval).
Changed: `me_network.py`, `me_redact.py`, `me_report.py`, `me.py`, `me_agent.py`, `me_explorer.py` (and `me_dfs.py` only for additive action timestamps if the recorder is there), `me_lifecycle.py` (reuse only), `reference/network.md`, `SKILL.md` (one routing row, line budget 100 unchanged), `INDEX.md`, `setup/*` records, guard lists in the Phase 1 tests.
Untouched: Phase 1-8 evidence, the DFS decision logic, the agent action set, safety policy.

## 5. Implementation sequence (Gate B, after approval)
1. Schema v2 and compatibility, body/limit/redaction policy model, endpoint inventory, correlation v2 with action intervals and attribution: all offline against fake flow files.
2. Addon and mitmproxy adapter with a fake mitmdump for offline tests; process ownership and cleanup tests.
3. Proxy manager, journal, restoration and conflict logic with a fake host; setup guide generation; `setup_required` and policy handling.
4. Integration hooks in agent-led and runtime-led modes (start, stop, markers only), combined report.
5. Offline suite, mutation checks, all existing suites once.
6. Gate C package for the live scenarios.

## 6. Validation plan and honest status
Live scenarios run once each by default; HTTP and HTTPS controlled endpoints first; proxy-captured exchanges verified against the independent server log (server logs are validation evidence, not captured traffic). One development-evidence root `runs/dev/phase9-network-<date>/` with a subdirectory per scenario.
| # | Scenario | Offline | Live | Needs |
|---|---|---|---|---|
| 1 | HTTP fixture | fake flows | emulator | fixture app and server, proxy setting, approval |
| 2 | Trusted HTTPS fixture with bodies | fake flows | emulator | CA installed by you (user CA), fixture that trusts user CAs |
| 3 | Missing CA: notification | yes | emulator | none beyond 1 |
| 4 | Accepted provisioning: approval recorded, setup verified | policy logic | emulator | your manual CA install; ME verifies and tests |
| 5 | Declined: exploration continues | yes | emulator | none |
| 6 | Setup guide for the actual device and Android version | yes | emulator, Android 14 AVD | none |
| 7 | Target app does not trust the CA: accurate report | yes | emulator, target app | target at SDK 36: expected untrusted unless it declares otherwise (unverified) |
| 8 | Large response: limits, truncation | yes | emulator | fixture endpoint |
| 9 | Sensitive data: redaction | yes | emulator | synthetic secrets in the fixture |
| 10 | Proxy startup failure: fallback | yes | emulator | none |
| 11 | Proxy interruption: recovery, partial evidence | yes | emulator | none |
| 12 | Existing proxy setting preserved and restored; conflict reported | yes | emulator | a synthetic pre-existing setting |
| 13 | Emulator | n/a | yes | as above |
| 14 | Physical USB device | design only | **not available**: no physical device seen | recorded `not validated` |
| 15 | Physical Wi-Fi device | design only | **not available** | recorded `not validated` |
| 16 | Background traffic, correlation accuracy | yes | emulator | idle periods, fixture |
| 17 | TLS trust failure: metadata only | yes | emulator | scenario 7 |
| 18 | Proxy bypass: limitation reported | yes | emulator | an app or fixture connection that ignores the system proxy |
| 19 | Cancellation: cleanup and restoration | yes | emulator | none |
| 20 | Repeated run: provisioning not repeated | yes | emulator | none |
| 21 | New device: first-time detection | yes | second device or AVD | the Android 14 AVD if available |
Also validated explicitly: capture alongside agent-led exploration and alongside runtime-led `explore`; body limits, redaction and cleanup. UI traversal status, network visibility and observed API inventory are reported separately; no overall API-completeness percentage is computed.

## 7. Risks
- Target app at SDK 36 will not trust a user CA by default: HTTPS content from the target may be unobtainable; the report must say so, and fixtures cannot stand in.
- User CA installation on modern Android needs user action in Settings; a non-root, ADB-only install is not available. ME verifies and guides; it does not modify the system trust store.
- The system proxy is honored only by apps that use it; proxy bypass and non-HTTP traffic are invisible to mitmproxy.
- Capture host versus emulator host: the dev machine has mitmdump 12.2.3; the execution host was not inspected. A cross-host route is unverified and may need a firewall decision.
- First mitmdump start generates a CA private key on the capture host (approval needed; kept off the project tree).
- Stale proxy setting after a crash breaks device connectivity: mitigated by the journal and a pre-run check, not guaranteed.
- Android 14 differences in proxy and certificate handling are untested.
- Adding capture hooks to the agent service and recorder must not add loops or caps: guarded by tests that fail if the capture code issues device actions.

## 8. Decisions needed from you
1. Approve, change or reject the architecture, file list and sequence (Gate B), including the extensions marked "in".
2. Where the capture host runs: this machine (mitmdump 12.2.3 present, route from the emulator host unverified) or the execution host (tools not inspected).
3. Whether a read-only inspection of the execution host (mitmproxy availability, route to this machine) may be done as part of Gate C preparation.
4. Whether I may build the fixture app and server (Gate B offline build; install and runs need Gate C).
5. Whether a physical device can be provided; otherwise scenarios 14 and 15 stay `not validated`.
