# Phase 9 acceptance review, after Gate I (2026-11-23) - for the owner's closure review

Phase 9 stays IN_PROGRESS. Phase 10 not started. Nothing is waived. This replaces the versions of 2026-11-20 and of 2026-11-23 (before Gate I), both kept beside it (`PHASE9_ACCEPTANCE_REVIEW_20261120.md`, `PHASE9_ACCEPTANCE_REVIEW_20261123_before_gate_i.md`). Evidence added since the last version: `GATE_I_RESULTS.md`, `gate-i/`. Legend: LIVE = shown on the real emulator (fixture, browser or Now in Android); OFFLINE = tests only; UNVALIDATED = not shown.

Owner decisions recorded 2026-11-23: the controlled fixture is accepted as evidence that the UI/network correlation mechanism works; Now in Android action linkage and attribution stay explicitly **unverified**; passthrough byte counts are accepted as unavailable, with reports that distinguish connection metadata from inspected HTTP exchanges.

## A. Original roadmap requirements demonstrated
| # | Requirement | Implemented behavior | Evidence | State | Note |
|---|---|---|---|---|---|
| 1 | Collect visible destinations, methods, paths, status codes | Proxy flows (method, host, path, status) and inventory; passive observer | gate-c2 (8 fixture flows); gate-d, gate-e, gate-g, gate-i (Now in Android); gate-h (fixture) | LIVE | Now in Android coverage is small (4 exchanges per run, images cached). An entry count is not an API count. |
| 2 | Request/response metadata where authorized and accessible | Metadata and bounded bodies (default); explicit `full_capture` (complete bodies, protected store) | GATE_C2 (joined by request id); GATE_E (fixture 48/48); GATE_G and GATE_I (Now in Android, manifest hashes verified) | LIVE | "Complete" = the message as mitmproxy exposes it, not wire bytes. |
| 3 | Record timing and failure information | Timings, failure classes, incomplete states, TLS failures with per-process evidence, proxy-lost and restoration | gate-c, gate-c2, gate-d/08, gate-e, GATE_H, GATE_I | LIVE | The routed keep-alive stall is fixed (section C). An unanswered request is still recorded as an explicitly incomplete exchange. |
| 4 | Correlate UI actions with network events | `network correlate` and in-session correlation (windows, classification, confidence with reasons) | gate-c2 and gate-h (fixture: joined ids, tap linked to the request); N13 | LIVE on the fixture | Accepted by the owner as the evidence for the mechanism. **Now in Android action linkage stays unverified** (events there are `background`; the app does not log requests). |
| 5 | Identify background and repeated requests | Classification; recurrence lowers link confidence | gate-d, gate-g, gate-h, gate-i | LIVE | Periodicity stays an inference. |
| 6 | Document encrypted-traffic and instrumentation limitations | Limitations and capability states in every record; HTTPS modes; passthrough connection records (end, duration, `http_messages_seen`, `inspection`, `bytes: unavailable`) | `reference/network.md`; capture summaries; GATE_H section 4; C22 | LIVE | Passthrough byte counts accepted as unavailable; reports distinguish `metadata_only` connection events from decrypted exchanges. |
| 7 | Redact secrets and sensitive response data | Header and field-name redaction, token shapes; raw kept in a protected store; no private key in evidence | gate-c2; gate-e (a leak found and fixed); gate-g and gate-i (0 of 4 real credentials in shareable output) | LIVE | Name-based; an unnamed field or free text is covered by token-shape rules only. |
| 8 | Distinguish observed facts from inferred behavior | Events hold observed facts; attribution `verified` / `declared_by_request` / `inferred` / `unknown` | gate-c2 (verified through a unique id); gate-d, gate-g, gate-i (Now in Android: none verified) | LIVE | **Now in Android attribution stays unverified.** |
| 9 | Acceptance: representative actions linked to events with evidence and limitations | Rows 4 and 6 | as above | LIVE on the fixture | Fixture accepted by the owner. |
| 10 | Validation: trigger a known action, confirm a matching event (`--expect`) | Verdicts `matched`, `matched_ambiguous`, `not_observed`, `no_action_matched` | gate-h: `e1 matched`, controls correct; N8, N13 | LIVE (fixture) | A clock-offset defect was found and fixed on the way. |
| 11 | Evidence in `network/` | `network/*` sealed with integrity.json | gate-g, gate-h, gate-i runs (`verify-run` 51 files, 0 changed) | LIVE | |

## B. Owner-requested extensions (not original requirements)
| Extension | State | Evidence / note |
|---|---|---|
| HTTPS provisioning, CA state, recovery journals | LIVE (Gates C-D) | |
| Automatic reprovisioning of the temporary mount | LIVE (Gate D); not used since the owner's Cert-Fixer setup | Gate I removed it from the real-app policy so ME adds no mount |
| Full exchange capture, protected store, manifest hashes | LIVE (Gate E fixture 48/48; Gate G and Gate I Now in Android) | |
| **Real-application HTTPS capture on the current setup** | **LIVE (Gate I)**: Now in Android, 4 requests and 4 responses decrypted, bodies complete or empty, 0 TLS failures | `gate-i/runs/me-20261123T031011-7a8024c5`; protected store `/home/kali/me-protected-evidence/phase9-gate-e-nia/me-20261123T031011-7a8024c5/s750a787a52/` |
| Runtime root detection (bounded, state-aware, `su -c` and `su 0`) | LIVE and OFFLINE (C23) | `root: ok` recorded in `https-capability.json`; the lifecycle `su 0` calls are outside the network runtime (section C) |
| System-store identity by certificate fingerprint | LIVE and OFFLINE (C25) | `applied_verified` for the Cert-Fixer copy, `me_mounts: 0` |
| Managed manual listener, startup integration, root check in the start script | LIVE for the listener manager (13 cases) and read-only dry runs; start script simulated | full startup path pending (section E) |
| Passthrough connection metadata, standalone clock offsets, restored-proxy usability report | LIVE and OFFLINE (C22, N13, C5) | |
| Per-process pinning evidence | LIVE: Chrome's Google hosts rejected with `net_error -150` | not bypassed; not about Now in Android |
| Cert-Fixer CA across a cold start | OBSERVED once on the owner's cold start (2026-11-23), not a deliberate test by ME | |

## C. Remaining defects
| Defect | Scope | State |
|---|---|---|
| Routed keep-alive stall (6th request on a persistent client connection through `route_upstream`) | fixture routing aid only | **FIXED and verified** (Gate I): cause proved (broken connection reuse plus mitmproxy's 5-connections-per-address limit); regression C24 and live tool; 60 requests per connection, HTTPS verified, ordered receipt, cleanup. Not retried, not hidden. |
| ME runtime root probe could not see Magisk root (`su 0 id`) | network runtime | **FIXED and verified** (Gate I): C23 and live `root: ok`. |
| ME system-store check could not recognise a CA written by another mechanism | network runtime | **FIXED and verified** (Gate I): C25 and live `applied_verified`. |
| Lifecycle data operations (backup, restore, wipe, keystore status in `me_lifecycle.py`) use `su 0` and cannot see Magisk root | outside Phase 9 network scope (Phases 2 and 7 features) | **OPEN, not changed**: not requested; on this device they would report root unavailable. Needs its own decision. |

No open defect remains inside the Phase 9 network scope.

## D. Accepted limitations
- Now in Android action linkage and attribution unverified (the app does not log requests; timing alone is never high confidence): accepted by the owner.
- The controlled fixture is the evidence for the linkage mechanism: accepted by the owner.
- Passthrough byte counts unavailable: accepted by the owner.
- "Complete" means the message as mitmproxy exposes it, not wire bytes or all traffic the app could generate; pinned or proxy-bypassing traffic is invisible; Now in Android bodies were small and images cached.
- Redaction is name-based plus token shapes; unnamed fields and free text are only partly covered.
- mitmproxy reuses connections by address: with the routing aid, a direct request to the routed address can reuse a routed connection (aid only; documented).
- Not validated, not part of this closure: HTTP/2 trailers, WebSocket payloads (counted only), QUIC, br/zstd decoding, physical devices, other apps.

## E. Pending verification
- **Full start-script path without the dry-run flag (root check, listener start and proxy decision together): PENDING until observed at the next normal emulator start.** Checklist: `setup/NEXT_STARTUP_CHECK.md`. Until then it is covered only by simulations and read-only dry runs.
- A deliberate cold-boot test of Cert-Fixer persistence by ME: not run (observed once on the owner's own cold start).

## F. Reconciled results
Now in Android, Gate G run `me-20261120T053337-b478cdf0` and Gate I run `me-20261123T031011-7a8024c5` (same profile): 4 requests and 4 responses (3 GET Crashlytics, 1 POST Installations, all HTTP 400 from the demo app's placeholder Firebase configuration); request bodies 1 complete and 3 empty; response bodies 4 complete; 4 decrypted, 0 TLS failures; attribution not verified; inventory 2 entries from 4 exchanges; protected manifests verified (Gate G 4/4 and 5/5, Gate I 4/4 and 5/5); run seals 51 files unchanged; 0 real credentials in shareable output. Full message capture of these exchanges is not application or API coverage.
Proxy stall: fixed (section C). Lease losses: a different mechanism (host stalls or clock adjustment); none in any Gate D to I session; cause on the host never proven. Deleted Gate G folder: disclosed and host-side originals recovered (`gate-g/RECOVERY_NOTE.md`).

## G. Closure recommendation
Every original roadmap requirement has live evidence within the demonstrated scope, the owner-accepted limitations are recorded, and no defect remains open inside the Phase 9 network scope. One item is still pending verification (the full start-script path at the next normal startup); one defect is open outside the Phase 9 scope (lifecycle `su 0`). Recommendation: ready for the owner's closure approval, with the startup check recorded as a post-closure verification or checked first at the owner's choice. Phase 9 is closed only on the owner's explicit approval.
