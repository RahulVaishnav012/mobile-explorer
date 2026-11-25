# Phase 9 acceptance review, after Gate J (2026-11-23) - presented for the owner's closure approval

Phase 9 stays IN_PROGRESS. Phase 10 not started. Nothing is waived. This replaces the earlier versions, all kept beside it (`PHASE9_ACCEPTANCE_REVIEW_20261120.md`, `..._20261123_before_gate_i.md`, `..._20261123_before_gate_j.md`). Evidence added since the last version: `GATE_J_RESULTS.md`, `gate-j/`. Legend: LIVE = shown on the real emulator (fixture, browser or Now in Android); OFFLINE = tests only; UNVALIDATED = not shown.

Owner decisions on record (2026-11-23): the controlled fixture is accepted as evidence that the UI/network correlation mechanism works; Now in Android action linkage and attribution stay explicitly **unverified**; passthrough byte counts are accepted as unavailable, with reports that distinguish connection metadata from inspected HTTP exchanges.

## A. Original roadmap requirements demonstrated
| # | Requirement | Implemented behavior | Evidence | State | Note |
|---|---|---|---|---|---|
| 1 | Collect visible destinations, methods, paths, status codes | Proxy flows (method, host, path, status) and inventory; passive observer | gate-c2 (8 fixture flows); gate-d, gate-e, gate-g, gate-i, gate-j (Now in Android); gate-h (fixture) | LIVE | Now in Android coverage is small (4 exchanges per run, images cached). An entry count is not an API count. |
| 2 | Request/response metadata where authorized and accessible | Metadata and bounded bodies (default); explicit `full_capture` (complete bodies, protected store) | GATE_C2 (joined by request id); GATE_E (fixture 48/48); GATE_G, GATE_I, GATE_J (Now in Android, manifest hashes verified) | LIVE | "Complete" = the message as mitmproxy exposes it, not wire bytes. |
| 3 | Record timing and failure information | Timings, failure classes, incomplete states, TLS failures with per-process evidence, proxy-lost and restoration | gate-c, gate-c2, gate-d/08, gate-e, GATE_H, GATE_I, GATE_J | LIVE | Routed keep-alive stall fixed (section C). An unanswered request is still an explicit incomplete exchange. |
| 4 | Correlate UI actions with network events | `network correlate` and in-session correlation | gate-c2 and gate-h (fixture: tap linked to the request); tests N8, N13 | LIVE on the fixture | Accepted by the owner for the mechanism. **Now in Android action linkage stays unverified** (events there are `background`). |
| 5 | Identify background and repeated requests | Classification; recurrence lowers link confidence | gate-d, gate-g, gate-h, gate-i, gate-j | LIVE | Periodicity stays an inference. |
| 6 | Document encrypted-traffic and instrumentation limitations | Limitations and capability states in every record; HTTPS modes; passthrough connection records (end, duration, `http_messages_seen`, `inspection`, `bytes: unavailable`) | `reference/network.md`; capture summaries; GATE_H section 4; C22 | LIVE | Passthrough byte counts accepted as unavailable; reports distinguish `metadata_only` connection events from decrypted exchanges. |
| 7 | Redact secrets and sensitive response data | Header and field-name redaction, token shapes; raw in a protected store; no private key in evidence | gate-c2; gate-e (a leak found and fixed); gate-g, gate-i, gate-j (0 of 4 real credentials in shareable output each) | LIVE | Name-based; unnamed fields and free text are covered by token-shape rules only. |
| 8 | Distinguish observed facts from inferred behavior | Events hold observed facts; attribution `verified` / `declared_by_request` / `inferred` / `unknown` | gate-c2 (verified through a unique id); gate-d, gate-g, gate-i, gate-j (Now in Android: none verified) | LIVE | **Now in Android attribution stays unverified.** |
| 9 | Acceptance: representative actions linked to events with evidence and limitations | Rows 4 and 6 | as above | LIVE on the fixture | Fixture accepted by the owner. |
| 10 | Validation: trigger a known action, confirm a matching event (`--expect`) | Verdicts `matched`, `matched_ambiguous`, `not_observed`, `no_action_matched` | gate-h: `e1 matched`, controls correct | LIVE (fixture) | A clock-offset defect was found and fixed on the way. |
| 11 | Evidence in `network/` | `network/*` sealed with integrity.json | gate-g, gate-h, gate-i, gate-j runs (`verify-run` 51 files, 0 changed) | LIVE | |

## B. Owner-requested extensions (not original requirements)
| Extension | State | Evidence / note |
|---|---|---|
| HTTPS provisioning, CA state, recovery journals | LIVE (Gates C-D) | |
| Automatic reprovisioning of the temporary mount | LIVE (Gate D); not used since the owner's Cert-Fixer setup | removed from the real-app policy copy, so ME adds no mount |
| Full exchange capture, protected store, manifest hashes | LIVE (Gate E fixture 48/48; Gates G, I, J Now in Android) | |
| **Real-application HTTPS capture after a cold start, no ME CA reprovisioning** | **LIVE (Gate J)**: 4 requests and 4 responses decrypted, request bodies 1 complete and 3 empty, responses 4 complete, 0 TLS failures | `gate-j/runs/me-20261123T041507-1639c46c`; protected `/home/kali/me-protected-evidence/phase9-gate-e-nia/me-20261123T041507-1639c46c/sa228931e97/` (manifest sha256 `2e047c74...63c6`); Gate I run gives the same result before the restart |
| **Cert-Fixer CA persists across a cold boot** | **VERIFIED (Gate J)**: two cold boots (one controlled by ME with nothing reapplied, one the owner's normal run); ME CA fingerprint in the init and zygote namespaces and in processes started at that boot; no ME mount; Cert-Fixer log shows the boot run | ME's own check `applied_verified`, `me_mounts: 0` |
| **Full startup path (root check, listener start, proxy decision)** | **VERIFIED (Gate J)** on two cold boots; one defect found and fixed (below) | `GATE_J_RESULTS.md` section 2; the console output of the owner's cold boot was not captured, the end state was |
| Runtime root detection (bounded, state-aware, `su -c` and `su 0`) | LIVE and OFFLINE (C23) | `root: ok` in every session since |
| System-store identity by fingerprint | LIVE and OFFLINE (C25) | |
| Managed manual listener | LIVE (13 manager cases; started by the script at two cold boots; reused on a warm run) | |
| Passthrough connection metadata, standalone clock offsets, restored-proxy usability report | LIVE and OFFLINE (C22, N13, C5) | |
| Per-process pinning evidence | LIVE: Chrome's Google hosts rejected with `net_error -150` | not bypassed; not about Now in Android |

## C. Defects
| Defect | Scope | State |
|---|---|---|
| Routed keep-alive stall (6th request on a persistent client connection through `route_upstream`) | fixture routing aid | **FIXED, verified** (Gate I: cause proved, regression C24, live tool 60 requests per connection, HTTPS verified) |
| ME runtime root probe could not see Magisk root | network runtime | **FIXED, verified** (Gate I) |
| System-store check did not recognise a CA written by another mechanism | network runtime | **FIXED, verified** (Gate I) |
| Start script checked the device route about 17 s before the device network was up at cold boot and cleared the owned proxy | startup script | **FIXED, verified** (Gate J): bounded `ME_PROXY_WAIT`, simulation, live unreachable-to-reachable transition, correct end state at the owner's cold boot |

**No open defect remains inside the Phase 9 scope.**

## D. Tracked separately: lifecycle data-operation `su` compatibility (outside Phase 9; open, not changed)
`me_lifecycle.py` decides root with `su 0 id -u` and runs its data commands as `su 0 ...`; Magisk's `su` needs `-c`, so on this device ME records root as unavailable although it works.
| Affected | Consequence on this device |
|---|---|
| state probe (`device-state`, `status`, every operation) | `data_operations` reported `unavailable`, `keystore_inspection` `unverified`; basic exploration unaffected |
| `backup`, `restore`, `reset`, `reinstall --mode clean` | refused with `root_unavailable` (exit 70) before anything is changed: nothing read, restored or wiped; ME cannot take the backup that precedes destructive operations |
| `reinstall --mode replace` | runs; data preservation reported `unverified: no root shell` |
| `install`, `launch`, `stop`, `restart`, `permissions`, `platform`, `network-watch` | no root needed; unaffected (used throughout Phase 9) |
The effect is conservative (fails closed). No Phase 9 requirement uses these operations. Proposed correction, for the owner's separate decision: reuse the bounded `root_status` probe and make the five command shapes form-aware, with offline tests and a live check, because restore and reset are destructive.

## E. Accepted limitations
- Now in Android action linkage and attribution unverified (the app does not log requests; timing alone is never high confidence); the fixture is the evidence for the linkage mechanism; passthrough byte counts unavailable: all accepted by the owner.
- "Complete" means the message as mitmproxy exposes it, not wire bytes or all traffic the app could generate; pinned or proxy-bypassing traffic is invisible; Now in Android bodies are small and its topic images were cached in every run (app data is never cleared to force traffic).
- Redaction is name-based plus token shapes.
- mitmproxy reuses connections by address: with the routing aid, a direct request to the routed address can reuse a routed connection (aid only; documented).
- The wait for the device network (`ME_PROXY_WAIT`, default 60 s) is a bound, not a guarantee: if the network takes longer, the script reports the endpoint unreachable and clears only an owned proxy, never another operator's.
- Not validated, not part of this closure: HTTP/2 trailers, WebSocket payloads (counted only), QUIC, br/zstd decoding, physical devices, other apps.

## F. Pending verification
None required for closure. Optional: the console output of a future normal startup would show the new "waiting up to 60 s" line only when the device network is slow; the end state is already verified.

## G. Reconciled results (Now in Android, same profile in Gate G, I and J)
4 requests and 4 responses (3 GET Crashlytics, 1 POST Installations, HTTP 400 from the demo app's placeholder Firebase configuration); request bodies 1 complete and 3 empty; response bodies 4 complete; 4 decrypted, 0 TLS failures; attribution not verified; inventory 2 entries from 4 exchanges (an entry count is not an API count); protected manifests verified in each run (4/4 exchanges, 5/5 bodies); run seals 51 files unchanged; 0 real credentials in shareable output. Full message capture of these exchanges is not application or API coverage. Proxy stall: fixed. Lease losses: a different mechanism, none in any Gate D to J session. Deleted Gate G folder: disclosed, host originals recovered (`gate-g/RECOVERY_NOTE.md`).

## H. Is any Phase 9 blocker left?
No. Every original roadmap requirement has live evidence within the demonstrated scope, the owner-accepted limitations are recorded, the two pending checks (startup path and Cert-Fixer persistence) are verified, and no defect is open inside Phase 9. One item is open outside Phase 9 (section D).

## I. Closure request
Phase 9 is presented for the owner's closure approval. It is not marked COMPLETE and Phase 10 is not started until the owner approves.
