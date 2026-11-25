# WTCrew capture: API-by-API details (structure only, no values)

Run `me-20261123T045653-c7043287`. Built from the protected originals; field NAMES, types and counts only. No tokens, passwords, personal data or header values appear here.

Backend base: `https://yms-security-backoffice.actbi.com/crewapi` (HTTP/2, TLS 1.3). Every response carries `x-route`. Every call after login sends `authorization` (bearer) + `accept`, `accept-encoding`, `user-agent`; no cookies. Gzip/br responses are decoded in protected `*.body.decoded`.

| Flow | Method + path | Query names | Request body | Response (status, bytes, shape) |
|---|---|---|---|---|
| F0003 | POST /login | - | JSON 214 B: username, password, device_id, device_model, device_os_version, device_app_version, device_locale | 200, 197 B: access_token, token_type |
| F0004 | GET /user-details | - | none | 200, 356 B: user_id, crew_id, full_name, username, first_name, last_name, email, phone_number, mobile_id, role, permission, manager_details[2]{yard} |
| F0006, F0007, F0013, F0014 | GET /jso/load_jsos_trips_stops | ticket_type, crew_id, limit, cursor, jso_status, search (blank) | none | 200, 1.5-1.9 KB: data[10]{truck, scheduled_date, driver_id, driver_name, load_crew, trips[1]}, pagination{next_cursor, previous_cursor, limit, has_more} (cursor paging) |
| F0008, F0015 | GET /jso/details/load_trips | ticket_type, truck_code, crew_id, role, jso_status, scheduled_date, search (blank) | none | 200, 1032 / 581 B: truck, scheduled_date, driver_id, driver_name, load_crew, trips[1]{trip_no, loading[] or unloading[] (18 fields each)} |
| F0011 | GET /inventory_counts/locations | - | none | 200, 294,970 B: array of 11,712 {location, job_address, job_city, job_state, job_zip, job_zone}; 5.3 s |
| F0012 | GET /credit_card/select_equipment_number | is_real | none | 200, 46,741 B: array of 3,928 {id, equipment, code} |
| F0016, F0018, F0019 | GET /credit_card/list-receipts | crew_id, search (blank) | none | 200, 15 B: {receipts: []}; F0019 adds `if-modified-since` |
| F0017 | GET /list-managed-employees | user_id | none | 200, 3,208 B: array of 123 {id, employee_number, full_name, email, phone_number} |
| F0020 | GET /credit_card/payment_methods | - | none | 200, 201 B: array of 3 {value, label, is_default} |
| F0021 | GET /credit_card/card_holders/names | - | none | 200, 1,018 B: array of 27 {id, full_name} |
| F0022 | GET /wo/vendors | is_work_order | none | 200, 1,586 B: array of 50 {id, code, name, vendor_description} |
| F0023 | POST /logout | - | JSON 2 B: `{}` | 200, 37 B: {message} |

## Media (Azure blob, HTTP/1.1, no auth header; access is by a signed URL whose query names are se, sig, sp, sr, sv)
- F0009 GET `ymsbackofficestorage.blob.core.windows.net/media-develop/crewapp/images/074eb672ed584ec59e06.jpg`: 200, image/jpeg, 48,529 B, complete.
- F0010 GET `.../images/0f8be702a1d84dceb5fb.jpg`: 200, image/jpeg, **partial**, 64,939 B kept (the client closed the connection early).

## Firebase and Google calls (not the app's own backend)
| Flow | Call | Result |
|---|---|---|
| F0001 | POST firebaseinstallations.googleapis.com/v1/projects/crewhubapp-mobile-app/installations (body fid, appId, authVersion, sdkVersion; headers X-Android-Package, X-Android-Cert, x-goog-api-key) | 403, error{code,message,status} (PERMISSION_DENIED) |
| F0002 | POST android.apis.google.com/c2dm/register3 (459 B form body; headers app, gcm_ver, app_ver) | 200, 40 B text |
| F0005 | POST www.google.com/m/voice-search/down | 400, nothing received (cancelled), partial_received |
| F0024, F0025 | GET www.google.com/complete/search | 200, about 3.4 KB each (search suggestions) |
| F0026 | POST www.googleapis.com/androidantiabuse/v1/x/create | 200, protobuf 855 B in, 68,924 B out |
| F0027 | POST android.googleapis.com/auth/devicekey | 400, 32,515 B in, 801 B out |
| F0028 | POST android-context-data.googleapis.com/...KollektomatService/Offer (gRPC) | 200, empty response |

## Where each thing is stored
Run folder (redacted, shareable): `/home/kali/Desktop/Mobile Exploration/runs/dev/phase9-network-20261117/gate-k/runs/me-20261123T045653-c7043287/`
- `network/flows.jsonl` (28 redacted exchanges), `network/api-inventory.json`, `network/connections.jsonl`, `network/capture-summary.json`, `network/network.json`, `network/https-capability.json`
- `manual/` (start/stop/ready/final records, redaction note), `logs/` (redacted device log), `integrity.json`

Protected originals (execution host `mobile-explorer-host`, NOT this machine; owner-only 0700/0600):
`/home/kali/me-protected-evidence/wtcrew-manual-20261123/me-20261123T045653-c7043287/`
- `sf307e73575/F0001 ... F0028/` each with `exchange.json` (full URL with query values, all headers, timing, TLS, hashes), `request.body`, `response.body`, and `*.body.decoded` where gzip/br applied
- `sf307e73575/manifest.json` (sha256 `b45b45807ff1ef448237426ed359211657919857ad66be96fee6fd8496dfe948`)
- `device-logs/` (raw logcat), `shareable-originals-before-redaction/`

Analysis: this folder (`WTCREW_REPORT.md`, `timeline.md`, `endpoint-inventory.md`, `summary.json`, this file).
