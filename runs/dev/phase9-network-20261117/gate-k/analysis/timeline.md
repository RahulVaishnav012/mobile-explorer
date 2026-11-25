# WTCrew manual-interaction capture: redacted chronological timeline

Run `me-20261123T045653-c7043287`. Paths are shown without query values (query parameter NAMES only); no header values, no bodies. Times are seconds after the first exchange (capture-host clock). A sequence of timestamps is NOT evidence of which tap caused a request: compare it with your own steps (login, menus, logout) yourself.

| t (s) | flow | method | host | path | query names | status | ms | exchange state | request body | response body | group | ME attribution |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| +0.0 | F0001 | POST | firebaseinstallations.googleapis.com | /v1/projects/crewhubapp-mobile-app/installations | - | 403 | 110 | complete | complete 141B | complete 128B (application/json) | C | declared_by_request |
| +1.1 | F0002 | POST | android.apis.google.com | /c2dm/register3 | - | 200 | 156 | complete | complete 459B | complete 40B (text/plain) | C | unknown |
| +44.2 | F0003 | POST | yms-security-backoffice.actbi.com | /crewapi/login | - | 200 | 532 | complete | complete 214B | complete 197B (application/json) | A | unknown |
| +45.7 | F0004 | GET | yms-security-backoffice.actbi.com | /crewapi/user-details | - | 200 | 308 | complete | empty 0B | complete 356B (application/json) | A | unknown |
| +51.7 | F0005 | POST | www.google.com | /m/voice-search/down | pair | 400 | n/a | partial_received | empty 0B | unavailable 0B (text/html) | D | unknown |
| +57.9 | F0006 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/load_jsos_trips_stops | crew_id,cursor,jso_status,limit,search,ticket_type | 200 | 4316 | complete | empty 0B | complete 1782B (application/json) | A | unknown |
| +62.9 | F0007 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/load_jsos_trips_stops | crew_id,cursor,jso_status,limit,search,ticket_type | 200 | 3214 | complete | empty 0B | complete 1925B (application/json) | A | unknown |
| +67.9 | F0008 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/details/load_trips | crew_id,jso_status,role,scheduled_date,search,ticket_type,truck_code | 200 | 618 | complete | empty 0B | complete 1032B (application/json) | A | unknown |
| +70.5 | F0009 | GET | ymsbackofficestorage.blob.core.windows.net | /media-develop/crewapp/images/074eb672ed584ec59e06.jpg | se,sig,sp,sr,sv | 200 | 1365 | complete | empty 0B | complete 48529B (image/jpeg) | B | unknown |
| +70.6 | F0010 | GET | ymsbackofficestorage.blob.core.windows.net | /media-develop/crewapp/images/0f8be702a1d84dceb5fb.jpg | se,sig,sp,sr,sv | 200 | n/a | partial_received | empty 0B | partial 64939B (image/jpeg) | B | unknown |
| +81.5 | F0011 | GET | yms-security-backoffice.actbi.com | /crewapi/inventory_counts/locations | - | 200 | 5269 | complete | empty 0B | complete 294970B (application/json) | A | unknown |
| +81.5 | F0012 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/select_equipment_number | is_real | 200 | 1228 | complete | empty 0B | complete 46741B (application/json) | A | unknown |
| +93.8 | F0013 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/load_jsos_trips_stops | crew_id,cursor,jso_status,limit,search,ticket_type | 200 | 2411 | complete | empty 0B | complete 1558B (application/json) | A | unknown |
| +98.6 | F0014 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/load_jsos_trips_stops | crew_id,cursor,jso_status,limit,search,ticket_type | 200 | 1246 | complete | empty 0B | complete 1471B (application/json) | A | unknown |
| +107.5 | F0015 | GET | yms-security-backoffice.actbi.com | /crewapi/jso/details/load_trips | crew_id,jso_status,role,scheduled_date,search,ticket_type,truck_code | 200 | 743 | complete | empty 0B | complete 581B (application/json) | A | unknown |
| +118.6 | F0016 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/list-receipts | crew_id,search | 200 | 359 | complete | empty 0B | complete 15B (application/json) | A | unknown |
| +118.6 | F0017 | GET | yms-security-backoffice.actbi.com | /crewapi/list-managed-employees | user_id | 200 | 485 | complete | empty 0B | complete 3208B (application/json) | A | unknown |
| +118.6 | F0018 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/list-receipts | crew_id,search | 200 | 350 | complete | empty 0B | complete 15B (application/json) | A | unknown |
| +119.2 | F0019 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/list-receipts | crew_id,search | 200 | 288 | complete | empty 0B | complete 15B (application/json) | A | unknown |
| +124.1 | F0020 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/payment_methods | - | 200 | 334 | complete | empty 0B | complete 201B (application/json) | A | unknown |
| +126.7 | F0021 | GET | yms-security-backoffice.actbi.com | /crewapi/credit_card/card_holders/names | - | 200 | 299 | complete | empty 0B | complete 1018B (application/json) | A | unknown |
| +127.3 | F0022 | GET | yms-security-backoffice.actbi.com | /crewapi/wo/vendors | is_work_order | 200 | 2845 | complete | empty 0B | complete 1586B (application/json) | A | unknown |
| +145.3 | F0023 | POST | yms-security-backoffice.actbi.com | /crewapi/logout | - | 200 | 995 | complete | complete 2B | complete 37B (application/json) | A | unknown |
| +152.2 | F0024 | GET | www.google.com | /complete/search | client,cp,dpr,gl,hl,nolsbt,oe,psi,q,xhr,xssi | 200 | 307 | complete | empty 0B | complete 3423B (application/x-protobuffer) | D | unknown |
| +152.2 | F0025 | GET | www.google.com | /complete/search | client,cp,dpr,gl,hl,nolsbt,oe,psi,q,xhr,xssi | 200 | 325 | complete | empty 0B | complete 3408B (application/x-protobuffer) | D | unknown |
| +217.9 | F0026 | POST | www.googleapis.com | /androidantiabuse/v1/x/create | alt,key | 200 | 411 | complete | complete 855B | complete 68924B (application/x-protobuf) | D | unknown |
| +219.1 | F0027 | POST | android.googleapis.com | /auth/devicekey | - | 400 | 294 | complete | complete 32515B | complete 801B (text/html) | D | unknown |
| +219.9 | F0028 | POST | android-context-data.googleapis.com | /google.internal.android.location.kollektomat.v1.KollektomatService/Of | - | 200 | 495 | complete | complete 303B | empty 0B (application/grpc) | D | unknown |
