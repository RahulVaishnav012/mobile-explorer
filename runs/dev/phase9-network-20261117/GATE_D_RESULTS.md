# Phase 9 Gate D (2026-11-19): CA persistence, automatic capture lifecycle, real-app validation

Development evidence under `gate-d/`. Phase 9 stays IN_PROGRESS.

## Starting state (verified, `gate-d/01-state/s.out`)
AVD `ME_Android14_API34` on `emulator-5556`, userdebug, SELinux enforcing. The guest had rebooted earlier (qemu running 1h59, guest uptime 1h05), so the temporary system-CA mount from Gate C was gone: 134 stock certificates in the init and zygote namespaces, no ME CA anywhere. An operator's `mitmdump` (pid 53595, not started by ME) listened on 127.0.0.1:18080, device `http_proxy` was `127.0.0.1:18080`, `adb reverse` held `tcp:18080`. A mapping existing does not prove a working route; ME probes the connection from the device. ME CA SHA-256 `63:06:A0:76:…:66:5C` (host copy; the private key is mode 600 on the execution host only).

## Persistence: what this image supports (`gate-d/02-persistence/p.out`, `03-a-test/`)
- `/`, `/system`, `/system_ext`, `/product`, `/vendor` are read-only on dm-verity devices (`system-verity` mapper device); the Conscrypt APEX is mounted from dm-28 (read-only, signed). Making a certificate part of the effective system store needs the verity/partition/APEX changes that were excluded; none was done.
- `/system/etc/security/cacerts` is not the store apps read on Android 14 (the APEX path is).
- Tested the one writable candidate: the PUBLIC CA at `/data/misc/keychain/cacerts-added/c8750f0d.0` (owner system, label `keychain_data_file`, byte-identical), then a fresh Now in Android process through the managed proxy (forced interception): **10 TLS handshakes to `firebasestorage.googleapis.com` failed**, no decrypted exchange (`04-nia-a`). The file and directory were removed again (`03-a-test/rm.out`).
- Result: **A (a certificate genuinely persisted in the effective system store) is not available within the authorized boundaries.** Implemented **B: automatic reprovisioning** of the temporary mount, labelled as such everywhere.

## Cold boot (`06-coldboot/`)
`adb reboot` (full guest reboot, new `boot_id`; the qemu process was not restarted). Before: ME CA in the zygote namespace (135 certificates). After, with no reapply: **ME CA absent in both namespaces (134)**, stock certificate hash identical before and after (`4f04becad548ade5`), no stock file changed, Now in Android installed with its data directory intact. The CA did **not** survive the reboot, as expected for B. The `http_proxy` setting did survive; the `adb reverse` mapping did not (runtime state).

## Automatic lifecycle (policy only, no manual proxy commands)
`gate-d/05-nia-b` and `07-nia-after-boot` (policy `policy-nia-b.json`): ME found the mount missing (`not_applied`), reapplied it under the pre-authorization for exactly this device and CA fingerprint (`applied_verified`), started its own listener on 18090 (the operator's 18080 listener untouched), created its own journaled reverse mapping, journaled the previous proxy (`127.0.0.1:18080`), set the proxy only after the route existed, verified the device-side connection (`rc=0`), explored, then restored the previous proxy and removed only its own mapping (both journals `restored`).

## Real native app: Now in Android (`com.google.samples.apps.nowinandroid.demo.debug`, versionCode 8)
Installed and verified before use; stopped through the ME lifecycle command, started after the mount, one agent-led action (Interests tab), bodies off, raw off.
- First session (`05-nia-b/runs/me-20261119T024111-6c147b66`): **16 decrypted HTTPS exchanges**, 13 `GET firebasestorage.googleapis.com /v0/b/now-in-android.appspot.com/o/img%2Fic_topic_*.svg` 200 (topic images; they rendered in the app), `POST firebaseinstallations.googleapis.com /v1/projects/abc/installations` 400, `GET firebase-settings.crashlytics.com …/settings` 400 (the demo build ships placeholder Firebase settings, so 400 is the app's normal result). Bodies: omitted (`body_capture_disabled`).
- After the cold boot (`07-nia-after-boot/runs/me-20261119T024607-8a05097a`): reprovisioned automatically, 4 decrypted exchanges (images were cached by then), no TLS failure.
- Attribution: **no exchange is `verified`** (the app does not log its requests). One (`POST …/installations`) is `declared_by_request`: the request carries a package header naming the target (a client-supplied claim, not proof). The topic-image GETs are `inferred` (the app's sockets/log show the same destination near that time). Crashlytics requests carried no package header: `unknown`.
- Correlation: the 12 requests during the one action's interval are `background` (confidence low): the same destination was also requested before the action (at start-up), so timing does not tie them to the tap. No direct causation is claimed.
- API inventory (`api-inventory.json`): 27 entries in the first session (the topic image paths appear twice, as decrypted exchange and as the app's own log mention; none normalized because each path was seen once).

## Failure handling
- Owned collector killed mid-session (`08-proxy-lost`): ME detected `proxy_process_ended`, restored the previous proxy, removed its reverse mapping, continued passively, recorded the interval; no ME process remained; the operator's listener was untouched.
- Port in use by a process ME did not start (`09-port-conflict`): the capability record names the owner pid and command and `owner_is_me: false`; a run plans `proxy_port_busy` with a handover step (stop it yourself or choose another port), never stopping or adopting it.
- Host connectivity preflight, abandoned-journal recovery and reprovisioning are covered offline (C19): classification of ok / tls_mismatch / captive_redirect / unexpected_status / unreachable, never disabling verification; another operator's proxy value never overwritten; a dead previous proxy not re-applied.

## Remaining
No verified attribution for an app that does not log its requests; the declared-package header is a claim. Temporary CA only (reapplied automatically, lost at reboot); apps started before the mount keep the old view. HTTP/2, WebSocket, QUIC and physical devices unvalidated. Intermittent proxy stall and host-stall lease losses (Gate C) not re-investigated. The persistent host-side mitm of the operator (pid 53595) and its device route were not touched by ME.


## Correction (2026-11-19, Gate E)
Recounted from the saved `flows.jsonl` files (the originals above are kept as written): the first session held 16 exchanges = **12** image GETs (200), **1** Installations POST (400) and **3** Crashlytics GETs (400); the session after the reboot held 4 exchanges = **1** Installations POST and **3** Crashlytics GETs (no images: cached). The "13 images / 2 Crashlytics" and "4 more image exchanges" statements were wrong. The first session's inventory held 27 rows only because 12 app-log observations of the same image requests were listed beside their 12 proxy exchanges; reconciled it is 16 exchanges and 14 entries (see GATE_E_RESULTS.md).
