# Phase 9 Gate C: live validation package (PROPOSAL, nothing in it has been done)

Status: 2026-11-17. Gate B implementation is finished offline (see `PHASE9_SCOPE.md` section 4 and `runs/dev/phase9-network-20261117/`). **No Gate C operation has been performed**: no tool installed, no CA generated, no proxy set, no certificate installed, no fixture installed or run, no network request made. Each item below needs your explicit approval; you may approve parts.

## 1. Selected capture host and verified tool versions
- **Host: the execution host (Kali) beside the emulator**, as you prefer. Read-only inspection on 2026-11-17: Python 3.13.12, OpenSSL present, 8 CPUs, 14.9 GB RAM (about 8 GB available), 339 GB free, ports 8080, 8081, 8888 and 18080 free, the emulator's host alias answers (ping to 10.0.2.2 from the device, 0% loss), the device's system proxy is unset.
- **`mitmdump` is NOT installed on the execution host** (nor mitmproxy as a Python module). It is installed on the development machine (mitmproxy 12.2.3, Python 3.13.12).
- **Installation proposal (needs approval; I did not install anything):** a private virtual environment in `~/me-engines/mitmproxy/` (the same user-owned, reversible pattern as the other engines, ADR-ME-013), `python3 -m venv` then `pip install mitmproxy==12.2.3` (the version used for the offline tests), no global or sudo install, nothing outside that directory. Requires the host to reach the Python package index. Removal: delete the directory. If you prefer the development machine as the capture host (it has mitmdump already), the policy supports `capture_host: local`, but a route from the emulator host to this machine is unverified and would need a firewall decision; I did not switch.
- **Existing mitmproxy directory on the execution host:** `~/.mitmproxy` from 2026-03-10 holds a CA named `CN=mitmproxy, O=mitmproxy` (SHA-256 `81:97:B8:08:F1:FE:ED:2E:A0:97:6C:16:5C:84:7D:8A:4A:D4:02:EB:5C:C8:B6:0C:9C:6C:73:11:12:55:79:6E`, valid to 2036-03-09). Its origin is unknown and it may belong to the MobSF set-up you do not want. **I recommend not using it.** Proposal: a dedicated directory `~/me-engines/mitmproxy-conf/` and a newly generated ME-only CA (see 4). I did not read the private key of either.

## 2. Target device and fixture identity
- Device: `ME_Android14_API34`, `emulator-5556`, Android 14 (API 34), google_apis x86_64, userdebug with a root shell; the only emulator in use; no MobSF artifacts found.
- Target application (default): Now in Android demo (`com.google.samples.apps.nowinandroid.demo.debug`), SDK 36. Its network security configuration is read at run time (`network setup` / the run itself); until read, its trust of user CAs is **unknown** (expected: not trusted by default). Its external destinations currently fail (the emulator has no validated internet route).
- Fixture (built offline, **not installed**): package `me.fixture.netlab` 1.0, built with `runs/dev/phase9-network-20261117/fixture/build.sh` (sha256 `f0c2131b10d55dcf924c26667e5b7e8265de5c3b4bf95b76a5ffcf6efb199c62`, built offline 2026-11-17, signed with a throw-away fixture key, not installed), permission INTERNET only, development-only network security config that trusts user CAs and allows cleartext to `10.0.2.2` only; one button per request (GET item, POST item, GET sensitive, GET large, GET large gzip, GET missing, HTTPS GET, HTTPS POST, GET ignoring the proxy). Installation is a device change and is requested below.
- Fixture server (offline, **not started**): `fixture_server.py`, synthetic data, bound to `127.0.0.1` on the execution host, ports 18081 (HTTP) and 18443 (HTTPS), writes its own request log (independent validation evidence), opens no connection to anything.

## 3. Exact proxy changes
- Capture proxy: `mitmdump` listening on `127.0.0.1:18080` of the execution host (reached by the emulator as `10.0.2.2:18080`).
- Device: `settings put global http_proxy 10.0.2.2:18080` on `emulator-5556` only, journaled before the change (`proxy-recovery-journal.json`), read back, and restored at the end (`settings put global http_proxy :0` then `settings delete global http_proxy`, since the original value is empty), verified by read-back. If the setting changes meanwhile, the conflict is reported and nothing is overwritten. No `-http-proxy` emulator flag, no `adb reverse`, no VPN, no firewall or network setting change, no change to any other device or app.
- Authorization to give: `preauthorized.proxy_change = {serial: emulator-5556, endpoint: 10.0.2.2:18080}` in the run policy; any other device or endpoint stays refused.

## 4. Public CA identity, generation and provisioning
- Generation (needs approval): mitmdump creates its CA when started with a configuration directory that has none: `~/me-engines/mitmproxy-conf/` (mode 700). The private key stays there (`mitmproxy-ca.pem`, mode 600) and is never copied, printed or put in a run or project directory. The public certificate identity (subject, SHA-256, validity) will be shown to you before any provisioning step.
- Provisioning (user certificate only): `network provision --plan-only` shows the plan and exact token; after your approval ME copies only the PUBLIC certificate to `/sdcard/Download/me-ca-<8 hex>.cer` on `emulator-5556`. **You install it** in the device settings (user certificate; ME does not write the user credential store, and never touches the system trust store, patches an app or bypasses pinning). ME then reads the user credential store with the root shell (read-only), compares the fingerprint, and runs the controlled HTTPS test. A fixture success is reported separately from the target's.
- Removal at the end: delete the certificate in the device settings, delete the copied file, and (your choice) remove `~/me-engines/mitmproxy-conf/`.

## 5. Controlled endpoints and expected requests
Server log, proxy flows and the fixture's own log are three independent records; the proxy flows must match the server log.
| Step | Request (fixture button) | Expected at the server | Expected in the proxy flow |
|---|---|---|---|
| HTTP | GET `/api/items/42?token=...&page=1` | 200, JSON with synthetic fields, a Set-Cookie | method, path, query names, 200, timing; token and cookie redacted |
| HTTP | POST `/api/items` (synthetic JSON with a password-like field) | 201 | request body captured and redacted when bodies are enabled |
| HTTP | GET `/api/sensitive` | 200 with password, token, api_key, cookie | redaction check |
| HTTP | GET `/api/large?kb=1024`, `kb=4096&gzip=1` | 1 MiB text, 4 MiB gzipped | truncation at the body limit, decoded limit, aggregate overflow recorded |
| HTTP | GET `/api/missing` | 404 | status 404 |
| HTTPS | GET `/api/items/43`, POST `/api/items` | same as HTTP | decrypted exchange (fixture trusts the user CA) |
| bypass | GET `/api/items/44` ignoring the proxy | seen at the server | NOT in the proxy; passive observer shows a direct connection (limitation reported) |
Destinations: only `10.0.2.2:18081` and `10.0.2.2:18443` (the execution host's loopback). **No external destination is contacted by ME or the fixture.** Now in Android may attempt its own external destinations (`firebasestorage.googleapis.com`, `i.ytimg.com`, `blogger.googleusercontent.com`, `firebase-settings.crashlytics.com`, `firebaselogging-pa.googleapis.com`), which failed in every earlier run; a proxy would see those attempts as failed connections or TLS passthrough.
- A server self-signed certificate (`make-server-cert.sh`, CN and SAN `10.0.2.2`, 30 days, not a CA, not installed on any device) is needed for the HTTPS endpoint; mitmdump is told to trust it for upstream verification.

## 6. Raw and body retention policy
- Bodies: enabled only for the fixture runs, limits 256 KiB encoded and 256 KiB decoded per body, 16 MiB aggregate (overflow omits later bodies, recorded; never an exploration limit). Off for Now in Android unless you enable it.
- Raw retention: off by default. For the fixture validation, raw may be retained on the execution host in `~/me-engines/mitmproxy-raw/<run id>/` (owner-only 700/600, marked sensitive, never copied into the run directory or the report), deleted after review. Say if you want it off.
- Everything under `runs/dev/phase9-network-20261117/<scenario>/` is development evidence; ordinary exploration keeps one run directory and its report.

## 7. Cleanup and restoration
At the end of each scenario and on interruption: stop the owned capture processes (found by their environment marker only), restore the previous proxy value and verify it, remove the session directory on the execution host, stop the fixture server, and report any step that could not be verified as pending. Kept until you approve removal: the fixture app (uninstall needs your authorization), the CA files, the device certificate. Not promised: restoration under every failure; a crash leaves the journal, and `network restore` finishes it.

## 8. Scenarios
| # | Scenario | In this package |
|---|---|---|
| 1 | HTTP fixture, independently verified against the server log | yes |
| 2 | Trusted HTTPS fixture with decrypted bodies | yes (needs the CA step) |
| 3 | Missing CA: setup_required notification | yes |
| 4 | Accepted provisioning: approval, copy, your install, verification, controlled test | yes |
| 5 | Declined provisioning: exploration continues | yes |
| 6 | Setup instructions for the actual device (Android 14) | yes |
| 7 | Target application does not trust the CA (Now in Android) | yes, result reported as found |
| 8 | Large response, truncation | yes |
| 9 | Sensitive data, redaction | yes |
| 10 | Proxy start failure fallback | yes (a busy port) |
| 11 | Proxy interruption, recovery, partial evidence | yes (stop the owned mitmdump mid-run) |
| 12 | Existing proxy setting preserved and restored; conflict reported | yes (a synthetic pre-existing value) |
| 13 | Emulator validation | yes (all of the above) |
| 14 | Physical USB device | **not validated: no physical device available** |
| 15 | Physical Wi-Fi device | **not validated: no physical device available** |
| 16 | Background traffic correlation | yes (idle periods around fixture actions) |
| 17 | TLS trust failure, metadata only | yes (scenario 7, or fixture without the CA) |
| 18 | Proxy bypass limitation | yes (the bypass button) |
| 19 | Cancellation: cleanup and restoration | yes |
| 20 | Repeated run: provisioning not repeated | yes |
| 21 | New device detection | **not validated** unless you create a second AVD; the device key logic is tested offline |
Also validated live: capture alongside an agent-led session (Claude chooses every action) and alongside runtime-led `explore`; body limits, redaction and cleanup. UI traversal status, network visibility and the observed endpoint inventory are reported separately; no overall API-completeness figure is produced. Each scenario is run once; a repeat only for a failure or a specific unresolved concern.

## 9. Decisions needed
1. Approve the `mitmdump` installation in `~/me-engines/mitmproxy/` (version 12.2.3), or choose the development machine as the capture host.
2. Approve generating a new ME-only CA in `~/me-engines/mitmproxy-conf/` (and confirm the older `~/.mitmproxy` CA is not to be used).
3. Approve installing the fixture (`me.fixture.netlab`) on `emulator-5556`, starting the fixture server and creating its server certificate.
4. Approve the proxy change on `emulator-5556` as in section 3, and the public-CA copy to shared storage (and that you will install the user certificate yourself).
5. Raw retention on or off for the fixture runs.
