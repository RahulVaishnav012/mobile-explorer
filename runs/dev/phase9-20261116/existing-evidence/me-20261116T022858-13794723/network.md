# Network discovery: history-me-20261116T022858-13794723 (NW-79f93f13)

Events: 34 (connect_failure 4, http_failure 29, http_request 1); log mentions that are not requests: 34

## Destinations observed

- `blogger.googleusercontent.com:443`: 4 event(s), http_failure 4; failures ConnectException
- `firebase-settings.crashlytics.com:443`: 1 event(s), connect_failure 1; failures ConnectException
- `firebaselogging-pa.googleapis.com:443`: 3 event(s), connect_failure 3; failures ConnectException
- `firebasestorage.googleapis.com:443`: 23 event(s), http_failure 23; failures ConnectException
- `firebasestorage.googleapis.com:?`: 1 event(s), http_request 1
- `i.ytimg.com:443`: 2 event(s), http_failure 2; failures ConnectException

## What each source could show

- destination_host: logcat
- destination_ip: logcat
- port: logcat
- method: logcat
- path: logcat
- status: no source gave it
- timing: no source gave it
- bytes: no source gave it
- failure: logcat

## Limitations

- Encrypted traffic is not decrypted: no certificate was installed, no proxy or VPN was configured and no TLS protection was bypassed. Methods, paths, status codes and bodies of HTTPS traffic are visible only where the app itself logs them or an authorized capture supplies them.
- A socket table shows addresses and ports, not host names, and only the connections open when it was sampled: a connection shorter than the sampling interval can be missed, and a closing connection loses its owner.
- All processes of an app share one user id, so an observed connection belongs to the app, not to a particular screen, library or request.
- A log is written by the app and is bounded: a request that was not logged is not seen, and a URL mentioned in a log line is not evidence that a request was made.
- No event observed in a window is not evidence that no request was made.
- A link between an action and an event is inferred from timing only. It never states why the request was made and never proves that the action caused it.
- Redaction recognises the given secrets, token shapes and e-mail addresses in the fields kept here; other sensitive text is not detected. Request and response bodies, header values and cookies are never copied into a record.
- no device clock offset was given: log events carry the device clock only and cannot be linked to actions
- 25 log lines of other processes were skipped
