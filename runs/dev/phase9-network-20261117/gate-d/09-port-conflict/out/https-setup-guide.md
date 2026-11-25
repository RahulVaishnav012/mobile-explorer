# HTTPS inspection setup guide

Device: emulator-5556 (Android 14, SDK 34); capture endpoint: 127.0.0.1:18080

## The certificate
- Subject: CN=mitmproxy, O=mitmproxy
- SHA-256 fingerprint: 6306a076558c25c720562fdb89606344f75552aaf2e31096885245687319665c
- Valid until: Nov 13 12:49:33 2036 GMT
- Origin: $HOME/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem (the public certificate only; the private key must never leave the capture host)

Compare the fingerprint shown by the device with the one above before trusting the certificate.

## Install as a user certificate
1. Get the public certificate file onto the device (the approved ME step copies it to shared storage, or copy it yourself from the capture host).
2. Open the device settings and find the certificate installation screen. On recent Android versions this is usually under Security (or Security and privacy) > Encryption and credentials > Install a certificate > CA certificate; the exact path differs by Android version and manufacturer and was NOT verified for this device.
3. Choose the file and confirm the warning. A screen lock may be required.

## Verify
- In the settings, look for the certificate under user credentials and compare the fingerprint.
- Run the ME controlled HTTPS test (fixture). Its success shows the device and the fixture trust the CA, not that the target app does.

## The target application
- Trust of user CAs by the target: not_trusted (no network security config declared: platform default for target SDK 36 (user CAs are not trusted by default); inferred, code-level trust settings are not visible).
- If the target still fails TLS after installation, that is recorded as a TLS failure. It is not proof of certificate pinning: pinning, custom trust settings, a proxy bypass or an application-layer protocol are separate hypotheses.

## Remove
- Delete the certificate under user credentials in the device settings, and delete the copied file from shared storage.

## Security implications
- A CA you trust can sign certificates for any site: anyone holding its private key can read traffic of apps that trust it. Keep the private key on the capture host only, with restrictive permissions, and remove the certificate when the testing ends.
- A user-installed CA is trusted by apps only if they allow it (target SDK 24 and later ignore user CAs unless their network security config says otherwise); installing it does not make any particular app trust it.
- Apps that pin certificates or use their own trust settings will still refuse the proxy: ME records this and does not bypass it, patch the app or touch the system trust store.
