# WTCrew network capture policy (manual interaction), written 2026-11-23

**STATUS (2026-11-23, owner instruction): this policy served ONE completed capture demonstration. The application is excluded from any further testing (no launch, interaction, replay, backend contact or change of its permissions, data or login state) and is not a test target. The file is kept only as the record of what was configured for that run; ME has no logic specific to it.**

Target: `com.crewhubapp` (WTCrew App 1.0.1, code 5), inspected from the APK (package, version, SDK 24 to 36, signer, SHA-256 `5eb77fa4b73366ee2ff0362012a9b93b07bfd0774bbe58cb9fba50f54535abbb`). A person operates the app; ME only observes (`network capture start|status|stop`, no engine, no input, no retries).

Declared configuration (APK): React Native (Hermes bundle), Firebase and Google services, ML Kit; cleartext traffic disabled, no custom network security config (system CAs trusted). Backend hosts found in the bundle: the `*.actbi.com` environment family (several named environments) and `yms.whiting-turner.com`; `fcm.googleapis.com`, `clients3.google.com`. No identity-provider host is declared. None of these falls under the excluded domains: no conflict between the app's declared services and the exclusions.

Decisions in this policy:
- Destination scope: the Now in Android Firebase allowlist is NOT reused. `allowed_upstream` is unset, so every destination reached through the device proxy during the session is observed, because the owner authorized the app's ordinary service destinations reached by manual activity and an allowlist built from declared hosts alone could silently break a login that needs an undeclared service. The exclusions stay: `drop_hosts` keeps `*.1rivet.com` and `*.forge-d.com` (never contacted, never recorded; any attempt would show as a blocked connection).
- Device-wide proxy: unrelated device traffic can arrive too. It is kept apart by attribution (`X-Android-Package` and the app's own log), never labelled as the app's.
- Full capture: `full_capture` with `sensitive_authorized` true (owner's explicit authorization for this app during this test), protected owner-only directory `/home/kali/me-protected-evidence/wtcrew-manual-20261123`, 10 GiB free-space floor and a 20 GiB total cap (a limit marks the run capture-incomplete, never "complete"). `raw.retain` stays false.
- TLS: upstream verification is never disabled; no pinning bypass. After 15 TLS failures on the app's own hosts ME falls back to passthrough (uninspected, reported as such) to keep the app working.
- No CA reprovisioning is preauthorized (the Cert-Fixer setup is the trust path); the only preauthorized device change is ME's own proxy route on 127.0.0.1:18090 (restored at the end).
