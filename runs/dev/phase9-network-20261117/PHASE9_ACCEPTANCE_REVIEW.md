# Phase 9 acceptance record, after Gate K and the shareable-output closure (2026-11-23) - CLOSED: Phase 9 COMPLETE (owner approval 2026-11-23, DEC-109)

**Closure:** the owner approved closing Phase 9 within the demonstrated scope and the limitations documented below (DEC-109). The text of this record is the version the owner reviewed; the version as presented is kept as `PHASE9_ACCEPTANCE_REVIEW_20261123_presented_for_closure.md`. Not a claim of complete traffic coverage, zero-risk redaction or physical-device, QUIC, WebSocket-payload or other-application validation.

Phase 9 is COMPLETE as of the owner's approval. Phase 10 is not started. Nothing was waived. Earlier versions are kept beside this file (`PHASE9_ACCEPTANCE_REVIEW_20261120.md`, `..._20261123_before_gate_i.md`, `..._before_gate_j.md`, `..._20261123_after_gate_j.md`). Legend: LIVE = shown on the real emulator; OFFLINE = tests only; UNVALIDATED = not shown. Evidence added since the last version: `GATE_K_RESULTS.md`, `gate-k/`, `PRIVACY_REVIEW_STATUS.md`, `gate-k/shareable-metadata-only-final/`, `tests/phase9/test_export_offline.py`.

**Owner instruction (2026-11-23):** the WTCrew run (`com.crewhubapp`) was a one-time check of whether the existing mitmproxy setup can capture requests and responses. That check is finished. The application is excluded from any further testing, is not a test target, and ME carries no logic specific to it. The default target is unchanged (Now in Android demo, `com.google.samples.apps.nowinandroid.demo.debug`). Decisions on record: the controlled fixture is accepted as evidence of the UI/network correlation mechanism; Now in Android action linkage and attribution stay unverified; passthrough byte counts are accepted as unavailable.

## 1. Implemented and verified
| # | Original requirement | Evidence | State |
|---|---|---|---|
| 1 | Collect visible destinations, methods, paths, status codes | Fixture (Gate C2, 8 flows), Now in Android (Gates D, G, I, J), **real app (Gate K): 28 exchanges, 8 hosts, 20 sanitized endpoint entries** | LIVE |
| 2 | Request/response metadata and bodies where authorized | Bounded default; `full_capture` complete bodies with protected store (fixture 48/48; Now in Android; **Gate K: 25 of 28 responses and 7 of 7 non-empty requests complete, 0 bytes lost, 49 body hashes re-verified, manifest unchanged**) | LIVE |
| 3 | Timing and failure information | timings, incomplete states, TLS failures with per-process evidence, proxy restoration; **Gate K: 1 TLS failure (not attributed, not pinning), 1 abandoned download kept as `partial` (64,939 B), 1 cancelled stream** | LIVE |
| 4 | Correlate UI actions with network events | Fixture only (tap linked to the request); Gate K manual taps are NOT correlated (action records absent: reported `not_run`) | LIVE on the fixture (owner-accepted) |
| 5 | Background and repeated requests | Classification; recurrence lowers confidence | LIVE |
| 6 | Document encrypted-traffic and instrumentation limits | Limitations in every record; passthrough connection records; capability states | LIVE |
| 7 | Redact secrets and sensitive data | Header/field/token-shape redaction; protected raw store; strict leak checks per run; **metadata-only export (new, section 3)** | LIVE, see limitation L1 |
| 8 | Observed facts vs inferred behavior | attribution states; Gate K: 1 `declared_by_request`, 27 `unknown`; evidence groups reported separately | LIVE |
| 10 | `--expect` validation | Gate H fixture: `matched`, controls correct | LIVE (fixture) |
| 11 | Evidence in `network/` sealed | `verify-run` OK on Gates G-K runs (Gate K: 24 files after the repair re-seal) | LIVE |

**HTTP and HTTPS capture evidence**
- **Plain HTTP:** fixture only: Gate C2 (5 plain-HTTP exchanges including POST, 404, 1 MiB truncated and a gzip body; server log as ground truth), Gate H (tap matched), Gate E (48/48). No real application in the demonstrated set used plain HTTP (cleartext disabled in both); plain HTTP on a real app is therefore not shown.
- **Decrypted HTTPS, real applications:** Now in Android (4 exchanges per run, Gates G, I, J, across a cold boot); **WTCrew, Gate K: 28 of 28 exchanges decrypted (HTTP/2 25, HTTP/1.1 3), TLS 1.3, bodies decoded (gzip 14, br 2), login through logout.** Fixture HTTPS: Gate C2 (decrypted).
- **Trust path:** owner's Magisk/Cert-Fixer CA survives cold boots (Gate J); ME added no certificates; upstream TLS verification never disabled; no pinning bypass.

## 2. Actual defects or missing required functionality
**None open inside the Phase 9 scope.** Defects found and fixed during Phase 9: routed keep-alive stall; root probe; system-store identity; cold-boot proxy-clearing race (Gate J); validator rejecting `tls_failure` events (Gate K); raw application log and unmasked personal data in a shareable run (Gate K, repaired; closure in section 3).
Not a requirement, not done: `network capture` has no automatic correlation of manual taps to requests by design.

## 3. Shareable-output concern (resolved conservatively)
- New generic command `network export-metadata` (whitelist; no body text, header, cookie or query values, no raw app log messages, no body hashes; ids and tokens in paths masked; free-text errors reduced to a class; completeness reported honestly; refuses existing or nested outputs; read-only on the run; self-check refuses on secret-shaped output).
- Applied to the Gate K run: `gate-k/shareable-metadata-only-final/` (28 exchanges, 20 endpoint entries; not fully complete: F0005 cancelled stream, F0010 partial download; bytes lost 0). A strict check against 24,365 protected values found 0 credential, token, signature or personal-data values; overlaps are flag words, content types and host names. One over-masked path (a gRPC service segment shown as `{token}`) is a conservative false positive.
- Earlier output that still needs review is listed in `PRIVACY_REVIEW_STATUS.md`. **No universal or zero-risk redaction claim is made.** Protected originals were verified unchanged (manifest sha256 `b45b4580...fe948`, 49 body files, 0 mismatches, modes 0700/0600).

## 4. Accepted limitations
- L1 Redaction is name- and shape-based: the same text under an innocent field name stays in the redacted flows of earlier runs (151 residual matches in the Gate K shareable `flows.jsonl`); the metadata-only export is the safe form.
- L2 Proxy capture alone cannot prove that every application request was captured (device-wide proxy, sampled bypass check, UDP/QUIC and non-HTTP invisible, pinned traffic invisible).
- L3 "Complete" means the message as mitmproxy exposes it, not wire bytes.
- L4 Now in Android action linkage and attribution unverified; fixture is the evidence for the mechanism; passthrough byte counts unavailable (owner-accepted).
- L5 The wait for the device network (`ME_PROXY_WAIT`) is a bound, not a guarantee.
- L6 mitmproxy reuses connections by address (routing aid only).
- L7 Per-app attribution on a device-wide proxy rests on client-supplied evidence (package header or body) or timing.
- L8 Not validated, not part of closure: HTTP/2 trailers, WebSocket payloads, QUIC, zstd, physical devices, other applications.

## 5. Optional future enhancements (not required)
- A policy option that omits response text from shareable flows at capture time (today: use `export-metadata` afterwards).
- Per-app attribution through a per-uid mechanism instead of a device-wide proxy.
- A capture-time field-value redactor driven by a protected-value list; automatic strict leak check as a built-in command.
- Plain-HTTP capture of a real application (needs a target that allows cleartext) and WebSocket/QUIC visibility.

## 6. Known issues outside Phase 9
- Lifecycle data operations: `me_lifecycle.py` uses `su 0 ...` while this device's Magisk `su` needs `-c`; `backup`, `restore`, `reset` and clean `reinstall` refuse safely (`root_unavailable`, fails closed), `reinstall --mode replace` reports preservation as unverified. Open, not changed; owner's separate decision.
- The target app used for the one-time demonstration logs credentials, tokens and personal data to the device log (an observation about that application; not ME's defect).

## 7. Gaps needing a new live test?
None required for closure. If the owner wants plain-HTTP capture shown on a real application, the smallest first step is a controlled fixture (already done, Gates C2, E, H); a real-app run is not proposed. No live test was run in this step.


## Sensitive-data and coverage notes the owner asked to be explicit (2026-11-23)
- **Original and earlier redacted captures may contain sensitive data.** The protected stores hold complete originals (credentials, tokens, personal data). Earlier redacted `flows.jsonl`, device logs and run folders were produced under narrower, name- and shape-based rules; the Gate K shareable `flows.jsonl` still has 151 residual personal-data matches. They need privacy review before any external sharing (`PRIVACY_REVIEW_STATUS.md`).
- **Metadata-only exports still require review before external sharing.** Hosts, path words, query and header names remain; the shape self-check is not proof.
- **New capture outputs are not automatically sanitized by the offline export command.** `network export-metadata` is a separate, manual step run on a finished run; a new capture's shareable folder (`network/flows.jsonl`, logs, reports) stays in its redacted-text form, with the limits above, until someone exports and reviews it. The export never changes the run.
- **Partial and unavailable responses and proxy coverage limits stay explicit.** Partial, unavailable and cancelled exchanges are labelled in every record and in the export (Gate K: F0005 cancelled, F0010 partial 64,939 B). A proxy cannot show that every request was captured (device-wide proxy, sampled bypass check, UDP/QUIC and non-HTTP invisible, pinned traffic invisible).
- **Lifecycle Magisk compatibility is still open outside Phase 9** (`su 0` vs Magisk `su -c`; backup, restore, reset and clean reinstall refuse safely). Not changed by closure.
- **WTCrew (`com.crewhubapp`) stays excluded from all future testing** (no launch, backend contact, replay, state change or uninstall); its evidence is preserved.

## 8. Readiness and closure
Ready, and closed by the owner's approval on 2026-11-23: Phase 9 COMPLETE within the demonstrated scope. Phase 10 is not started (it needs its own owner authorization).
