# WTCrew endpoint inventory (deduplicated)

Repeated exchanges to the same method + host + path are one entry. `class` is ME's content class (api_like / media_static); it does not say whether an endpoint belongs to the app: see `group`. An entry count is not an API count.

| group | host | method | path pattern | class | exchanges | status codes | median ms | content types |
|---|---|---|---|---|---|---|---|---|
| A | yms-security-backoffice.actbi.com | GET | /crewapi/credit_card/card_holders/names | api_like | 1 | {'200': 1} | 298.8 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/credit_card/list-receipts | api_like | 3 | {'200': 3} | 349.5 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/credit_card/payment_methods | api_like | 1 | {'200': 1} | 334.1 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/credit_card/select_equipment_number | api_like | 1 | {'200': 1} | 1227.6 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/inventory_counts/locations | api_like | 1 | {'200': 1} | 5269.1 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/jso/details/load_trips | api_like | 2 | {'200': 2} | 680.75 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/jso/load_jsos_trips_stops | api_like | 4 | {'200': 4} | 2812.3 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/list-managed-employees | api_like | 1 | {'200': 1} | 484.8 | application/json |
| A | yms-security-backoffice.actbi.com | POST | /crewapi/login | api_like | 1 | {'200': 1} | 531.8 | application/json |
| A | yms-security-backoffice.actbi.com | POST | /crewapi/logout | api_like | 1 | {'200': 1} | 995.1 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/user-details | api_like | 1 | {'200': 1} | 307.5 | application/json |
| A | yms-security-backoffice.actbi.com | GET | /crewapi/wo/vendors | api_like | 1 | {'200': 1} | 2844.7 | application/json |
| B | ymsbackofficestorage.blob.core.windows.net | GET | /media-develop/crewapp/images/074eb672ed584ec59e06.jpg | media_static | 1 | {'200': 1} | 1364.7 | image/jpeg |
| B | ymsbackofficestorage.blob.core.windows.net | GET | /media-develop/crewapp/images/0f8be702a1d84dceb5fb.jpg | media_static | 1 | {'200': 1} | None | image/jpeg |
| C | android.apis.google.com | POST | /c2dm/register3 | api_like | 1 | {'200': 1} | 155.8 | text/plain |
| C | firebaseinstallations.googleapis.com | POST | /v1/projects/crewhubapp-mobile-app/installations | api_like | 1 | {'403': 1} | 109.6 | application/json |
| D | android-context-data.googleapis.com | POST | /google.internal.android.location.kollektomat.v1.KollektomatService/Offer | api_like | 1 | {'200': 1} | 495.4 | application/grpc |
| D | android.googleapis.com | POST | /auth/devicekey | api_like | 1 | {'400': 1} | 293.7 | text/html |
| D | www.google.com | GET | /complete/search | api_like | 2 | {'200': 2} | 316.04999999999995 | application/x-protobuffer |
| D | www.google.com | POST | /m/voice-search/down | api_like | 1 | {'400': 1} | None | text/html |
| D | www.googleapis.com | POST | /androidantiabuse/v1/x/create | api_like | 1 | {'200': 1} | 410.6 | application/x-protobuf |
