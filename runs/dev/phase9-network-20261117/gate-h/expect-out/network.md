# Network discovery: capture (NW-5dc19e0b)

Events: 5 (connection_seen 2, http_exchange 2, http_failure 1); log mentions that are not requests: 0

## Destinations observed

- `127.0.0.1:18080`: 1 event(s), connection_seen 1
- `127.0.0.1:18081`: 1 event(s), connection_seen 1
- `clientservices.googleapis.com:80`: 1 event(s), http_failure 1; failures Connection killed: blocked by the capture scope policy: upstream host not allowed
- `netlab.test:18081`: 2 event(s), http_exchange 2; statuses [200]

## What each source could show

- destination_host: logcat, proxy
- destination_ip: proxy, sockets
- port: logcat, proxy, sockets
- method: logcat, proxy
- path: logcat, proxy
- status: logcat, proxy
- timing: logcat, proxy
- bytes: proxy
- failure: proxy

## Actions and linked events (inferred from timing)

- A0001 'GET item': no event observed in the window

## Limitations

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- per-uid traffic counters were not readable on this device: byte volumes are not available
- HTTPS inspection is not available: the CA is not verified as installed
