# WTCrew manual-interaction capture: evidence-backed report (2026-11-23)

Phase 9 stays IN_PROGRESS pending the owner's review. This report contains counts, field names, hosts, paths and states only: no passwords, tokens, cookies or body values.

## 0. What was observed, and how
- Application: `com.crewhubapp` (WTCrew App 1.0.1, code 5), installed fresh by ME (it had never been launched before the capture). APK SHA-256 `5eb77fa4b73366ee2ff0362012a9b93b07bfd0774bbe58cb9fba50f54535abbb`, one signer (`O=WT`, certificate SHA-256 `1235d68cbc09101f88541b7caa4634bc4e630d5afb5ef3ab07e429589b378fe3`), min SDK 24, target SDK 36, cleartext traffic disabled, no custom network security config.
- Session: a person logged in, visited menus and logged out; ME only observed (`network capture`, no engine, no input, no retries or replays). Run `me-20261123T045653-c7043287`, capture length 413 s (first exchange to last: 220 s), `proxy` mode with HTTPS interception, ME CA 63:06:A0:76...19:66:5C, no CA reprovisioning, full capture with sensitive retention authorized.
- Ended cleanly on the owner's "done"; the proxy was restored to `10.0.2.2:8080` (endpoint verified reachable), ME's route removed, no ME process left, the app's data untouched (no logout forced, no uninstall).

## 1. Evidence paths
| What | Path |
|---|---|
| Redacted run (shareable) | `runs/dev/phase9-network-20261117/gate-k/runs/me-20261123T045653-c7043287/` (`network/`, `manual/`, `logs/`, `report.md`, `integrity.json`) |
| Protected originals (execution host, owner-only 0700/0600) | `/home/kali/me-protected-evidence/wtcrew-manual-20261123/me-20261123T045653-c7043287/sf307e73575/` (28 exchanges; manifest sha256 `b45b45807ff1ef448237426ed359211657919857ad66be96fee6fd8496dfe948`) |
| Raw device logs and the first redaction of the flows (protected) | `.../me-20261123T045653-c7043287/device-logs/` and `.../shareable-originals-before-redaction/` |
| Analysis | `gate-k/analysis/` (`WTCREW_REPORT.md`, `timeline.md`, `endpoint-inventory.md`, `summary.json`, `protected-aggregates.json`: flags and field names derived from protected data, no values) |
| Policy and install records | `setup/policies/com.crewhubapp.network-manual-capture.json` (+ README), `gate-k/install/`, `gate-k/stop.json`, `gate-k/start.json` |

## 2. Totals
- **28 requests observed by the proxy, 28 responses with a status line**; all 28 decrypted HTTPS (25 HTTP/2, 3 HTTP/1.1); **0 plain HTTP**; 8 POST and 20 GET.
- Exchange states: 26 `complete`, 2 `partial_received` (the client ended them early, section 4).
- Status codes: 200 x25, 400 x2 (both Google), 403 x1 (Firebase Installations).
- Timing (26 exchanges with a duration): min 110 ms, median 490 ms, 90th percentile 2.8 s, max 5.3 s (`inventory_counts/locations`, the largest response).
- Connections: 13 upstream connections were opened and closed. 10 carried HTTP messages (inspected). **3 carried none** (two to `www.google.com`, one idle 15.6 s connection to the backend): no application payload was observed on them. There was no passthrough: nothing was relayed uninspected on purpose.

## 3. Body states (protected store; "complete" = the message as mitmproxy exposes it, not wire bytes)
| | complete | empty | partial | unavailable | omitted |
|---|---|---|---|---|---|
| request bodies (28) | 7 | 21 | 0 | 0 | 0 |
| response bodies (28) | 25 | 1 | 1 | 1 | 0 |
- Bytes: request 34,489 seen and stored; response 546,900 seen and stored; **0 bytes lost**; largest body 294,970 B. `capture_incomplete` is false; no limit (disk floor, size cap) was reached.
- Non-complete responses: `F0010` (an image download from the media storage host, status 200, client disconnected: 64,939 bytes received and kept, state `partial`); `F0005` (Google voice-search, 400, client reset the stream: nothing received, `unavailable`); `F0028` (a gRPC reply, genuinely 0 bytes, `empty`).
- Encodings: 13 gzip and 2 br responses; 15 decoded copies kept separately from the encoded originals; **an independent decode matched all 16 decoded copies** (14 gzip, 2 br; 0 mismatches), so brotli decoding is now verified live.
- Headers: all headers kept in the protected store; the only repeated header name is the response `vary`.

## 4. Hosts, methods, paths and failures
| Host | exchanges | notes |
|---|---|---|
| `yms-security-backoffice.actbi.com` | 18 | `/crewapi/...`: login, user-details, trips (`jso/load_jsos_trips_stops`, `jso/details/load_trips`), `inventory_counts/locations`, `credit_card/*` (select_equipment_number, list-receipts, payment_methods, card_holders/names), `list-managed-employees`, `wo/vendors`, logout; all 200 |
| `ymsbackofficestorage.blob.core.windows.net` | 2 | images under `/media-develop/crewapp/images/` with signed-URL parameters (names only recorded); one finished, one abandoned |
| `firebaseinstallations.googleapis.com` | 1 | POST for project `crewhubapp-mobile-app`, **403 PERMISSION_DENIED** ("The caller does not have permission"; cause not established) |
| `android.apis.google.com` | 1 | `/c2dm/register3` (push registration), 200 |
| `www.google.com` | 3 | `/m/voice-search/down` (400, cancelled by the client) and two `/complete/search` (200) |
| `www.googleapis.com`, `android.googleapis.com`, `android-context-data.googleapis.com` | 3 | `androidantiabuse/v1/x/create` (200), `auth/devicekey` (400), a location-context gRPC call (200, empty reply) |
- Failures: the 403 above; two 400s (Google); two partial exchanges; **1 TLS failure**: `www.google.com`, "connection closed early" at +152 s, which is the client ending the connection during the handshake. It is not attributed to the app and it is not evidence of pinning or of a trust failure.
- Excluded domains: **0 requests to `*.1rivet.com` or `*.forge-d.com`; 0 connections blocked by the exclusion**: the app's declared and observed services had no conflict with the exclusions.

## 5. Endpoint inventory (details in `endpoint-inventory.md`)
28 exchanges collapse to **21 entries** (repeats deduplicated: `load_jsos_trips_stops` x4, `list-receipts` x3, `details/load_trips` x2, `complete/search` x2). By ME's content class: 19 `api_like`, 2 `media_static` (the two images). By evidence: 12 backend entries (18 exchanges), 2 media entries, 2 app-claimed entries, 5 device/Google entries. An entry count is not an API count (`business_apis` stays null).

## 6. Authentication-related exchanges (no values)
- **Login:** `POST /crewapi/login`, 200. Request JSON field names: `device_app_version, device_id, device_locale, device_model, device_os_version, password, username`. Response JSON field names: `access_token, token_type`. No `Set-Cookie` and no `Cookie` header anywhere in the session.
- **Session use:** every later backend request (17 of 17) carries an `Authorization` header (bearer scheme per `token_type`); the push registration to Google also carries a device-level `Authorization` header (not the app's token). `user-details` returned a 12-field profile object.
- **Logout:** `POST /crewapi/logout`, empty JSON request body, `Authorization` header present, response `{message}`, 200. After it there are **no further backend requests**; the later exchanges are Google and Play-services traffic.
- Not tested and not done by ME: token validity or lifetime, replay, brute force. No request was resent.

## 7. TLS, proxy bypass and unsupported protocols
- **Bypass check:** the passive observer sampled the app's sockets 270 times (4 local ports) and saw **only the proxy (`127.0.0.1:18090`)** as destination, no direct internet destination and no UDP. This is "no bypass observed", not "no bypass": sampling can miss short connections and the traffic counters were unavailable.
- **Pinning:** the backend connections (`*.actbi.com`) and the storage host were intercepted and decrypted with the system-trusted ME CA, so those connections do not pin the certificate in a way that rejected it. No TLS or trust error from the app appears in the device log.
- **Not visible by design:** QUIC/HTTP/3 and any other UDP or non-HTTP TCP traffic (for example a push-notification channel) cannot pass through this HTTP proxy; none was seen in the app's sockets, but absence is not proven. WebSocket: none seen. gRPC: 1 exchange (request complete, empty reply); HTTP/2 and gRPC trailers are not stored.

## 8. Attribution (device-wide proxy: other apps and services share it)
ME's own states: `declared_by_request` 1 (`X-Android-Package` header on the Firebase Installations call), `unknown` 27. Additional, separate evidence (not ME states): the package name `com.crewhubapp` appears in the request (a client-supplied claim of the same strength as the header) for 2 exchanges: Firebase Installations and the push registration.
| Group | exchanges | evidence and confidence |
|---|---|---|
| A. Backend, declared host in the APK | 18 | host declared in the app bundle plus a bearer session that starts with the login seen in this session: **likely the target, not verified** (no per-request app log, no package header) |
| B. Media storage | 2 | image paths under `/media-develop/crewapp/`, host not declared in the bundle: **likely the target, unverified** |
| C. Package claim in the request | 2 | client-declared as the app's (weak: a client can write any package name) |
| D. Unattributed device/Google traffic | 6 | no package evidence; Google search, voice, anti-abuse, device-key and location-context services: **not the app's, as far as the evidence goes, and unattributed**, not labelled as WTCrew |
The app's own log (1,086 lines in the filtered device log, 1,000 from the app's process) is not a per-request record; only 2 lines mention the backend host. **Observation:** the app writes request and response data, including the login fields, a token and personal data, to the device log (confirmed by matching protected values against the raw log). That raw log is kept in protected storage only.

## 9. Timeline (redacted; full table in `timeline.md`; a timestamp sequence is not proof of which tap caused a request)
+0 to +1 s first launch: Firebase Installations (403), push registration. +44 s login; +45 s user-details. +58 to +68 s trips, then job details and two images (+70 s: one finished, one abandoned). +81 s inventory counts and credit-card setup. +94 to +127 s trips again, receipts, managed employees, payment methods, card-holder names, work-order vendors. **+145 s logout.** +152 s Google search suggestions (one TLS "closed early"). +218 to +220 s Play-services calls. This matches the owner's description (login, menus, logout) in order; ME has no action records for manual taps and says `correlation: not_run`, so no tap is linked to any request.

## 10. Coverage conclusion
- **Captured:** the whole login, session and logout traffic of the app to its backend and media host, as 28 decrypted HTTPS exchanges with all headers, complete request and response bodies where observable (25 of 28 responses, 7 of 7 non-empty requests), protected originals hash-verified (all 28 exchange hashes and all body hashes), decoded copies independently verified, redacted evidence separate.
- **Known to fail or stay invisible:** the abandoned image download (partial, received part kept); the cancelled Google voice-search (nothing received); one Google TLS "closed early"; the Firebase Installations 403; anything outside this proxy (UDP/QUIC, non-HTTP TCP, anything bypassing it); wire-level bytes and HTTP/2 trailers.
- **All observed completed bodies retained?** Yes: every body observed was stored in the protected store (0 bytes lost); the partial one is kept as received and labelled partial; empty ones were genuinely empty. In the shareable flows only text bodies up to 8 MiB appear, redacted.
- **Can it be established that every application request was captured? No.** A proxy sees only what is routed through it; the passive socket sampling cannot prove absence (short connections, no counters); the proxy is device-wide, so 27 of 28 exchanges have no per-request attribution; there is no per-request app log to cross-check; requests before the capture started or after it stopped are outside it. The result is consistent with complete coverage of this session's HTTPS traffic, not proof of exhaustive network coverage.

## 11. Problems found in ME's own handling, and what was done
1. The strict redaction check (3,507 protected secret and personal values against every shareable file) found the **raw device log with the login data and token in the shareable run folder**, and **personal-data fields and a storage signature in the redacted `flows.jsonl` body text**. Repaired the same day: originals moved to the protected store (checksum verified), widened redaction rules (personal-data field names, signature parameters, `name`), the target app's own log messages withheld in the shareable log, the run re-sealed (`manual/POST_RUN_REDACTION_NOTE.md`); the manual-capture service now protects device logs itself. After the repair: **0 secret values** in any shareable file.
2. **Residual limitation (not fixed, reported):** 151 substring matches of personal-data values remain in `flows.jsonl`. They are strings that the app repeats under non-personal field names (a city under `job_city`, a vendor name under `vendor_description`, codes, ids, short numbers) and about 5 occurrences inside longer strings. Key-based redaction cannot mask the same text under an innocent field name. If zero residual risk is wanted, the shareable flows can omit response text entirely (the protected originals keep everything); that is the owner's choice.
3. The record validator wrongly rejected the TLS-failure event for having no flow; fixed (a TLS failure is connection-level) and test-covered; the real record now validates.
