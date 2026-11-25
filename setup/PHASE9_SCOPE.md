# Phase 9 scope and traceability: API + Network Discovery

Status: **COMPLETE (closed 2026-11-23 by the owner within the demonstrated scope, DEC-109; the text below is the historical 2026-11-16 status).** Started 2026-11-16 (DEC-092). Offline implementation done and checked; **no live collection has been run and none is authorized yet**. Phase 10 is not started. Phase 9 closes only on the owner's acceptance after validation.

> **Current status (2026-11-23).** This file keeps the 2026-11-16 scope and traceability plan as written. Sections 1 to 3 (the owner's original roadmap text, the accepted decisions and the traceability table) are preserved unchanged and remain the reference for what Phase 9 must show. Sections 4 to 6 describe the state of 2026-11-16 (offline only, passive observation chosen, active interception not implemented, live proposals L1 to L3 waiting) and are **historical**: they were superseded by the owner-directed gates that followed (Gates A to H: mitmproxy capture, HTTPS provisioning, full exchange capture, correlation and expectation checks). The current acceptance table, evidence and remaining items are in `runs/dev/phase9-network-20261117/PHASE9_ACCEPTANCE_REVIEW.md` (the table of 2026-11-20 is kept beside it as `PHASE9_ACCEPTANCE_REVIEW_20261120.md`). Phase 9 was closed on 2026-11-23 (the owner's approval followed the review; earlier wording: it stayed IN_PROGRESS until the owner approved closure).


Authorization: the owner (2026-11-16) closed Phase 8 within its demonstrated scope and asked for Phase 9 only: read the original roadmap and accepted decisions, present a traceability plan, implement the independently authorized portions offline with focused checks, and present exact destinations, collection method, device changes and sensitive-data handling before any newly consequential network action. Not authorized: installing certificates, changing proxy, VPN or device settings, bypassing TLS protections, contacting new external destinations, using credentials. Now in Android stays the default target; another application only for a capability it cannot exercise.

## 1. Original roadmap (the owner's text, first session) and tracker fields
_Preserved unchanged from 2026-11-16. This is the reference text for the acceptance review._

Objective: "Discover network interactions and correlate them with application behavior."
Tasks: "Collect visible destinations, methods, paths, and status codes." "Capture relevant request/response metadata where authorized and accessible." "Record timing and failure information." "Correlate UI actions with network events." "Identify background and repeated requests." "Document encrypted-traffic and instrumentation limitations." "Redact secrets and sensitive response data." "Distinguish observed facts from inferred behavior."
Acceptance criteria: "Representative UI actions can be linked to observed network events with explicit evidence and known limitations."
Tracker: dependencies observable UI actions (Phases 3-4) and a network collection capability "to be chosen"; validation "Trigger known action; confirm matching event"; evidence `network/`.

## 2. Accepted decisions that apply
ADR-ME-005 (observations are not findings); ADR-ME-018 (application results separate from development evidence: network records go to their own run or a new `--out` directory; dev evidence under `runs/dev/`); ADR-ME-019 and the Phase 7 rules (read-only device operations need no token, anything that changes the device needs exact authorization); ADR-ME-020 (CommunityTools skill format: short navigator, one reference file loaded only for network tasks, negative rules under Anti-Patterns); ADR-ME-021 (application independence: no target packages, labels, endpoints or navigation in the reusable code; destinations in expectations and policies come from files); Phase 4 decision D-P4-7 (known external destinations are excluded by a target-specific policy; traffic limits are disclosed); the owner's capability states and "consent never creates root" (2026-11-16); Phase 8 redaction rules (known values and shapes only; raw evidence is sensitive; share only redacted records). Phase 8 qualification: workflow records do not establish application coverage; the same applies to network records.

Collection capability chosen (the roadmap left it open): **passive observation that needs no device change** (the app's own socket tables, traffic counters and logs, read through the existing read-only device mechanism) plus **offline import of an owner-supplied capture** (HAR). Active interception (proxy, certificate, TLS bypass, instrumentation) is not chosen and is not implemented: it changes device or app trust and needs separate owner authorization.

## 3. Traceability
_The table below is the 2026-11-16 plan (its right-hand column names live validation that was not yet possible). Where each requirement stands now, with evidence, is in the acceptance review linked at the top._

| Original requirement | Existing mechanisms and evidence reused | New implementation | Focused offline checks | Live validation needed / authorization missing |
|---|---|---|---|---|
| Collect visible destinations, methods, paths, status codes | read-only device commands through the host runner (`Ops._exec`, `platform` style); run layout and integrity seal; real logcat evidence already in the Phase 8 runs (`logs/device-logcat.txt` of the Now in Android runs) | `me_network.py`: socket-table, counter, logcat and HAR parsers; `network-watch` (read-only collector), `network build` | N1, N2, N4, N5, N12 (real recorded logcat) | `network-watch` on the emulator: first live use (section 5, L1) |
| Request/response metadata where authorized and accessible | the same; HAR import as the authorized path for captures | method, host, path, status, durations, sizes, failure, header names; bodies, header values, cookies and query values never copied | N4, N5, N6 | a method/path/status over an unencrypted or app-logged request: L2; encrypted capture: L3 (not requested) |
| Record timing and failure information | device and host clocks; action record times | per-sample host and device clock pair, offset, uncertainty and rate; durations and timing parts; failure classes (connect, DNS, timeout, TLS, cleartext) | N2, N3, N4 | needs a paired clock reading: L1 |
| Correlate UI actions with network events | actions, transitions, manifest times of a run; agent-led session | `network correlate`: windows around each action, classification of every event, confidence with reasons, quiet actions noted, never "high" from timing | N7 | L1 (a known action with idle time around it); L2 for a known request |
| Identify background and repeated requests | the same | repeated destinations and spacing in the record; outside-window events and recurrence lower the confidence of a link; periodicity is inferred | N7, N12 | idle time during L1 |
| Document encrypted-traffic and instrumentation limitations | `platform` manifest facts (`usesCleartextTraffic`, `networkSecurityConfig`) | limitations in every record, a per-field source table, `source_status` (collected, unavailable, not collected and why) | N2, N6 | none |
| Redact secrets and sensitive response data | `me_redact.py` | token shapes, e-mails and given secrets in kept fields; query values, URL user information, bodies, header values and cookies are never kept; `validate` re-scans for residual secrets | N4, N5, N6, N10 | none (raw files stay sensitive) |
| Distinguish observed facts from inferred behavior | workflow records already keep observed and inferred apart | events hold observed facts only (validated); links, background labels and periodicity live in the correlation with `basis` and `confidence` | N6, N7 | none |
| Acceptance: UI actions linked to observed events with evidence and limitations | all of the above | `network.md` summary of record and correlation | N7, N10 | L1 and L2 |
| Validation: trigger a known action, confirm a matching event | operator expectations | `--expect` file: action or label pattern, destination pattern, method, status; verdicts `matched`, `matched_ambiguous`, `not_observed`, `no_action_matched` | N8 | L2 (a request that is known in advance and succeeds) |
| Evidence: `network/` | run layout | `network/network.json`, `network/watch-raw.txt` (sensitive), sealed; offline records and correlations in new `--out` directories | N9, N10 | none |

## 4. Implementation status (offline, checked)
_Historical (2026-11-16): the offline implementation of that date. Later gates added the proxy capture, journals, full exchange capture, attribution and reporting._

Code: `scripts/me_network.py` (new), `me_lifecycle.py` (`NETWORK_SCRIPT`, `Ops.network_watch`, the `network-watch` operation), `me.py` (`network` command, `network-watch` lifecycle operation). Reference: `reference/network.md`, SKILL.md routing, description (1019 of 1024 characters) and anti-patterns, INDEX. Tests: `tests/phase9/test_network_offline.py` (12 tests, suite `network`); mutation checks 4 of 4 caught (query values kept, high confidence, other uid counted, overlap not ambiguous); collector script checked with `bash -n`; guard N11 (no target identifiers, no network library, read-only script, skill rules).
Existing evidence analysed (no device): the logcat of four Phase 8 Now in Android runs parse into records (`runs/dev/phase9-20261116/existing-evidence/`): destinations observed, GET methods and paths, ConnectException failures, repeated requests, token values not kept. Findings in `runs/dev/phase9-20261116/PHASE9_OFFLINE_RESULTS.md`.
Known limits: the collector has never run on a device; whether the emulator's kernel tables and counters are readable to the shell user is unverified (Android 10 expected: tables yes, counters via `xt_qtaguid`; Android 14 uses eBPF, so counters would be reported unavailable). Historical logs have only the device clock: their events are recorded but cannot be linked to actions without a paired clock reading. Log lines are only what the app logged. Nothing here decrypts traffic.

## 5. Live validation: exact proposal and what is missing (nothing below has been run)
_Historical (2026-11-16): proposals L1 to L3 as they were written, before any live work. The live work that was authorized and done is recorded in `runs/dev/phase9-network-20261117/GATE_B_RESULTS.md` to `GATE_H_RESULTS.md`; L3 (encrypted capture), described here as not requested, was later requested and implemented._

**L1. Passive observation of the default target (Now in Android), no device change.**
- Destinations: ME contacts none. The app itself may contact the destinations already seen in its recorded logs: `firebasestorage.googleapis.com:443`, `i.ytimg.com:443`, `blogger.googleusercontent.com:443`, `firebase-settings.crashlytics.com:443`, `firebaselogging-pa.googleapis.com:443`. In the recorded runs every attempt failed with a connection error (the emulator had no usable route), so success is not expected. Any other destination that appears is recorded, not contacted by ME.
- Method: one `network-watch` window of 90 to 120 s at a 2 s interval (read-only: `/proc/net/{tcp,tcp6,udp,udp6}`, per-uid counters where present, `logcat` of the app's processes, host and device clock read together) while Claude performs 3 to 4 navigation-only actions in one agent-led session, with 20 s of idle time before the first and after the last. No text input, no state-changing control.
- Device changes: none. Same Appium session mechanism as before; nothing is installed, no setting, proxy or VPN is touched, no root.
- Sensitive data: the raw output and logs can contain tokenized image URLs of the app's own content (token query values). Raw files stay in the run and are marked sensitive; records keep host, port, path and parameter names only. No account, credential or personal data is involved.
- Authorization needed: the existing Now in Android exploration authorization already covers the actions; the owner is asked to confirm the window, the idle time and the expectation that the five destinations above are the app's own.
- Establishes: collector works on this emulator, sources available or not, clock pairing, link and background classification on real traffic. It cannot demonstrate a method, path and status for an action, because the recorded requests fail.

**L2. A known action that produces a known, successful request (needed to validate "trigger a known action; confirm a matching event").**
- Why another application: the default target's requests are not tied to a controllable action and fail without a route; a deterministic request with a status code needs a controlled endpoint.
- Proposal: one uniquely named local fixture (same build method as the Phase 8 fixture) with one button that sends one HTTP GET and one POST with synthetic data to `http://10.0.2.2:<port>/…` (the emulator's name for the host's loopback), cleartext allowed for that address only, logging its own request and response lines; a throwaway listener on the host bound to `127.0.0.1` only, returning fixed synthetic JSON, started and stopped by ME for the test, logging method, path and status.
- Destinations: `10.0.2.2:<one port>` only (the host loopback). No external destination, no real data, no credential.
- Device changes: install of the fixture (uniquely named, no permission other than INTERNET, uninstalled only if the owner authorizes it); no proxy, VPN, `adb reverse` or setting change.
- Authorization needed: build and install the fixture; the host listener on the loopback address and the one port; the exact button actions.

**L3. Capture of encrypted traffic (not requested).** Needs a proxy, a certificate trusted by the app and the device, or app instrumentation, and may be blocked by the app's own TLS configuration. It changes device trust and sends app traffic through a host service. Not authorized, not prepared; the limitation is documented in every record. If the owner wants it, a separate proposal will give the destinations, collector, trust changes, restoration and data handling first.

## 6. Remaining blockers and open items
_Historical (2026-11-16): the open items of that date. Current blockers, accepted limitations and pending verification are listed in the acceptance review._

1. Owner decision on L1 (and the host must be reachable: not checked in this work).
2. Owner decision on L2 (fixture build and install, host listener); without it the roadmap's "known action produces a matching event with a method and status" is shown offline only (N7, N8) and on historical logs for failures, not live.
3. L3 is a documented limitation unless the owner asks for it.
4. First live run will settle the unverified items listed in section 4.


## 8. Gate A, Gate B and Gate C (2026-11-17)
Gate A (`PHASE9_GATE_A.md`): inspection and architecture, approved with clarifications. Gate B (DEC-096): implemented offline: `me_mitm_addon.py`, `me_netcap.py`, `me_netproxy.py`, schema `me.network/2`, `--network-policy`, report Network section, `reference/https-provisioning.md`, suite `capture`. Gate C (`PHASE9_GATE_C.md`): the live validation package, **not approved, nothing run**. Section 5 above (L1 to L3) is superseded by Gate C. Results: `runs/dev/phase9-network-20261117/GATE_B_RESULTS.md`.
