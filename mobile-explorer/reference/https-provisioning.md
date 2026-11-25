# HTTPS inspection setup

Load this only when HTTPS inspection, a proxy CA, trust or provisioning is the task. Everything here needs the owner's authorization for the exact step; ME never installs a certificate silently, never patches an app, never disables certificate validation and never bypasses pinning. A system trust store change is made only through `network ca-system` with its own exact token and only when the owner authorized it for that device.

## Four separate facts (each `verified`, `inferred` or `unknown`)
1. Device reaches the proxy: a device-side TCP probe, or a proxied request.
2. The proxy CA is installed on the device: read only with a root shell (the user credential store); without root it is `unknown`, never "not installed". A file match shows installation, not that any app trusts it.
3. A controlled HTTPS test succeeded: a client known to trust the CA. Its success never marks the target app as trusting the CA.
4. The target app's HTTPS was captured: decrypted exchanges verified as the target's by the app's own log.
The target's trust of user CAs is read from its declared network security configuration (`https-capability.json`, `target_trust_assessment`). When no configuration is declared the platform default for the target SDK applies and is labelled inferred. A declared but unreadable configuration is `unknown`; SDK or debug status alone never decide.

## The setup_required result
`network setup` and a run with an unmet prerequisite return `setup_required` with the reason, the device, the CA identity (subject, SHA-256), the target trust assessment and three choices: set up now, continue without, show instructions. The fallback (passive observation, or proxy with TLS passed through) has already been applied; nothing waits. Show the choices to the person, record the answer in the policy (`https.decision`), do not repeat the same notice in one run. A remembered decision is a cache keyed by device, Android user, CA fingerprint and proxy endpoint: it quiets a notice, never replaces a check or an authorization.

## If the person chooses set up now
1. `network provision --plan-only` and show the exact steps, the CA identity, the token and the security implications.
2. After explicit approval, `network provision ... --authorize TOKEN`: ME copies only the PUBLIC certificate to the device's shared storage. The person installs it as a user certificate in the device settings (the menu path differs by Android version and maker; the saved guide says what is verified and what is not).
3. Verify: read the user credential store (root only), run the controlled HTTPS test, then report target capture separately.
4. Declined or unavailable: continue; explain the limit; the saved guide (`https-setup-guide.md`) lists origin, fingerprint, install, verify, remove and the security implications.

## TLS failures
A failed TLS handshake is recorded as `tls_failure` with unproven hypotheses: CA not trusted by the app, certificate pinning, custom trust configuration. It is not evidence of pinning by itself. Read the target's declared trust configuration and the CA installation state first. Do not bypass, patch or reconfigure; continue exploring with passive metadata.

## Routing by device type
- Emulator: reaches the machine that runs the emulator through its host alias; a proxy elsewhere needs a verified route.
- USB device: ADB connectivity does not prove a route to the proxy; an ME-owned port forward is a device change and must be journaled and authorized.
- Wi-Fi device: needs LAN reachability to the proxy's listen address.
Each is checked with a probe, never assumed. Physical-device routing is design and checks only until validated on a real device.

## Keys and storage
The CA private key stays in the capture host's mitmproxy directory with restrictive permissions. It never goes into project configuration, reports or run directories. Do not generate a CA unless the policy says `https.ca_generation_authorized`.

## System CA (only when the owner authorized it for one device)
`network ca-system plan|status|apply|remove --policy FILE --package P [--apps ...] [--serial S] [--authorize TOKEN]`. Android 14 reads system CAs from the Conscrypt APEX, so copying into the system partition's certificate directory is not enough and the partition is never remounted. `apply` copies the APEX certificate directory to a private tmpfs, adds the PUBLIC CA (named by its subject hash; a name collision with another certificate is refused), sets owner, mode and SELinux label like the originals, and bind-mounts it over the APEX path in the zygotes' mount namespaces (every app started afterwards inherits it) and in the named running apps. It is TEMPORARY: it lasts until the emulator reboots or `remove` unmounts it, and apps already running keep their old view until restarted; reapply after every reboot. `remove` unmounts only mounts this tool made; nothing is removed automatically, and the CA lifecycle is separate from run cleanup.
Keep four facts apart in every report: file and mount evidence (`device_system_ca`), effective trust observed from an app process (a decrypted exchange from that app, never inferred from the file), controlled HTTPS capture success (fixture), target application capture success. Set `https.provisioning: "system"` in the policy so the decision uses the target's `system_ca_trust`; the target's user-CA trust is not required then.

## Persistence (what this image supports, and what is only reprovisioned)
On an Android 14 image whose system and APEX partitions sit behind dm-verity, a certificate cannot be made part of the effective system store without changing those partitions (excluded: verity stays on, no remount, no APEX replacement). `/system/etc/security/cacerts` is not the store apps read, and a copy under `/data/misc/keychain/cacerts-added` was tested with a real app and was NOT trusted (TLS failed). So the supported method is the temporary mount, plus **automatic reprovisioning**: with `preauthorized.system_ca_reprovision` naming the exact device and CA fingerprint, a proxy run reapplies the mount when it is missing (it is lost at every reboot). Report it as reprovisioning, never as a persistent certificate. Apps started before it keep their old view: stop the target first so it starts after the mount.
