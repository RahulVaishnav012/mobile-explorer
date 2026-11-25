# Phase 9 acceptance review, updated (2026-11-23) - for the owner's closure review

Phase 9 stays IN_PROGRESS. Phase 10 not started. This replaces the table of 2026-11-20 (kept unchanged as `PHASE9_ACCEPTANCE_REVIEW_20261120.md`). Nothing is waived. Evidence added since: GATE_G (reconciled), GATE_H (this step), `gate-g/RECOVERY_NOTE.md`. Legend: LIVE = shown on the real emulator (fixture, browser or Now in Android); OFFLINE = tests or saved evidence only; UNVALIDATED = not shown.

## A. Original requirements (roadmap Phase 9)
| # | Requirement | Implemented behavior | Evidence path | State | Remaining actual defect / acceptance blocker |
|---|---|---|---|---|---|
| 1 | Collect visible destinations, methods, paths, status codes | Proxy flows (method, host, path, status) and inventory by method+host+path; passive observer | gate-c2 (8 fixture flows); gate-d, gate-e, gate-g (Now in Android); gate-h (fixture) | LIVE | None for what was observed. Now in Android coverage is small (4 exchanges, images cached); an entry count is not an API count. |
| 2 | Request/response metadata where authorized and accessible | Metadata and bounded bodies (default), explicit `full_capture` (complete bodies, protected store) | GATE_C2 (joined by request id), GATE_E (fixture 48/48), GATE_G (4 exchanges, manifest 4/4 and 5/5 verified) | LIVE | br/zstd decode and trailers not validated; "complete" = the message as mitmproxy exposes it, not wire bytes. |
| 3 | Record timing and failure information | Timings, failure classes, incomplete states (`partial_received`, `failed_without_response`, `open_at_shutdown`), TLS failures with per-process evidence | gate-c, gate-c2, gate-d/08, gate-e, GATE_H sections 3 and 6 | LIVE | **Proxy stall reproduced deterministically** (section D): a persistent client connection through a routed origin stalls on its 6th request. Scope: only the fixture routing aid `route_upstream`; real-app paths 0 stalls. Recorded as incomplete only when capture ends. Open limitation; cause supported by source reading, not proven. |
| 4 | Correlate UI actions with network events | `network correlate` (windows, classification, confidence with reasons); in-session correlation | gate-c2 (fixture, joined ids, attribution `verified`); gate-h (F0002 directly correlated with the tap, expectation matched); gate-d, gate-g (Now in Android: `background`) | LIVE on the fixture | **Defect found and fixed 2026-11-23:** the standalone command ignored the clock offset between the ME machine and the capture host (16.68 s here); it now reads the run's measured offsets (test N13). **Owner question stays:** on Now in Android no exchange could be tied to an action (the app does not log requests; timing alone is never high confidence). |
| 5 | Identify background and repeated requests | Classification; recurrence lowers link confidence | gate-d (12 start-up images = background); gate-g (10 background); gate-h (browser background call, killed by scope) | LIVE | None. Periodicity stays an inference. |
| 6 | Document encrypted-traffic and instrumentation limitations | Limitations and four capability states in every record and report; HTTPS modes intercept/passthrough/none | `reference/network.md`; capture summaries; https-capability.json | LIVE | **Passthrough metadata: closed except byte counts.** `connection_seen` now has end, duration, `http_messages_seen`, `payload_not_inspected` (live with a throwaway proxy and example.com; test C22). Byte counts are not exposed by the proxy for relayed connections (stated as `unavailable`, not invented). |
| 7 | Redact secrets and sensitive response data | Header-name and field-name redaction, token shapes, secret scan; raw kept apart in a protected store; no private key in evidence | gate-c2 (9 synthetic secrets absent); gate-e (real leak found and fixed); gate-g (0 of 4 real credentials in shareable output) | LIVE | The check is name-based; a secret in an unnamed field or free text is covered only by token-shape rules. |
| 8 | Distinguish observed facts from inferred behavior | Events hold observed facts; attribution `verified` / `declared_by_request` / `inferred` / `unknown` | gate-c2 (verified via unique id); gate-d, gate-g (Now in Android: none verified) | LIVE | Attribution for Now in Android stays unverified. |
| 9 | Acceptance: representative actions linked to events with evidence and limitations | Rows 4 and 6 | as above | LIVE on the fixture; not on Now in Android | Same owner question as row 4. |
| 10 | Validation: trigger a known action, confirm a matching event (`--expect`) | Verdicts `matched`, `matched_ambiguous`, `not_observed`, `no_action_matched` | gate-h: `e1 matched` (known request, tap on the fixture), controls `not_observed` and `no_action_matched`; `gate-h/expect-result-clock.json`; tests N8, N13 | **LIVE (fixture)** | Closed. The clock defect was found and fixed on the way (row 4). |
| 11 | Evidence in `network/` | `network/*` sealed with integrity.json | gate-g and gate-h runs; `verify-run` 51 files, 0 changed (gate-g) | LIVE | None. |

## B. Extensions (owner-directed after the roadmap; not original requirements)
| Extension | State | Note |
|---|---|---|
| HTTPS provisioning, CA state, recovery journals | LIVE (Gates C-D) | |
| Automatic reprovisioning of the temporary mount | LIVE (Gate D); skipped without root since Gate G | ME's runtime root probe (`su 0 id`) cannot see Magisk root, so trust stays `unknown` (safe direction) |
| Full exchange capture, protected store, manifest hashes | LIVE (Gate E fixture 48/48; Gate G Now in Android) | |
| Owner's Magisk Cert-Fixer CA across a cold start | **OBSERVED once, not a deliberate test:** the owner started the emulator fresh on 2026-11-23; with no ME operation, the CA fingerprint 63:06...19:66:5C was in the init and zygote namespaces and in Play services, Chrome and the media process | One boot observed; a reboot test by ME was not run. |
| Managed manual listener, startup integration, proxy decision | LIVE for the listener manager (13 cases) and a read-only dry run; start script simulated | **Full startup path without the dry-run flag (listener start, proxy decision, root check together): not exercised live; to be checked at the next normal startup.** |
| Passthrough metadata, standalone clock offsets | LIVE (throwaway proxy, fixture session) plus OFFLINE tests | |
| Per-process pinning evidence | LIVE: Chrome's Google hosts rejected with `net_error -150` (pinned key) | not bypassed; not about Now in Android |
| HTTP/2 trailers, WebSocket payloads (counted only), QUIC, br/zstd, physical devices, wire-level capture | UNVALIDATED / out of scope | |
| Verified attribution for apps that do not log requests | UNVALIDATED | not claimable from timing |

## C. Reconciled results (unchanged evidence)
Now in Android, run `me-20261120T053337-b478cdf0`: 4 requests and 4 responses (3 GET Crashlytics, 1 POST Installations, all HTTP 400 from the demo app's placeholder Firebase configuration); request bodies 1 complete and 3 empty; response bodies 4 complete; 4 decrypted, 0 TLS failures; attribution not verified; inventory 2 entries from 4 exchanges (an entry count is not an API count); protected manifest 4/4 and 5/5 hashes verified; run seal 51 files; 0 real credentials in shareable output. Full message capture of these four is not application or API coverage.

## D. Proxy stall and lease losses (updated, GATE_H section 6)
- Reproducible on current code: yes, deterministically, on the routed path with persistent client connections (6th request per connection). Not reproduced on direct paths (0 of 60), with new connections (0 of 80), nor in any real-app or fixture-check session (Gate E 27 exchanges, Gate G 4, Gate H 1).
- Explicitly incomplete: yes, written at capture end as `capture ended before the exchange finished`, `incomplete: true`; not visible as incomplete while capture runs.
- Cleanup and continued exploration: not compromised; later requests on a new connection succeed.
- Lease losses: a different mechanism (host stalls or clock adjustment, runner lease); none in any Gate D to H session. The cause on the host was never proven.

## E. Deleted Gate G evidence
Disclosed in `gate-g/RECOVERY_NOTE.md`: the local run folder of the first failed attempt was deleted by my cleanup; original host-side files (including the mitmdump traceback) were recovered; no traffic evidence existed or was lost; the folder's own manifest and records are not recoverable.

## F. Closure recommendation
Against the original roadmap, every requirement has live evidence within the demonstrated scope. Items for the owner:
1. Now in Android action linkage (rows 4 and 9): accept the fixture as the linkage evidence, or ask for more Now in Android work.
2. Proxy stall (row 3): accept as a documented limitation of the fixture routing aid, or ask for a fix (request-level routing).
3. Passthrough byte counts (row 6): accept as unavailable.
4. Full startup path: verify at the next normal emulator start (a post-closure check is reasonable).
5. Extensions and unvalidated items in section B stay open and are not part of closure.

Recommendation: ready for the owner's closure review. No remaining defect blocks the original requirements as stated; items 1 to 3 are acceptance decisions and item 4 is a pending verification. Phase 9 is closed only on the owner's explicit approval.
