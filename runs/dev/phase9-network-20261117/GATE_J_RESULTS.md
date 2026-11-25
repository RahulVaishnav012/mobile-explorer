# Gate J: controlled cold start, startup path, Cert-Fixer persistence, native-app HTTPS (2026-11-23)

Phase 9 stays IN_PROGRESS. Phase 10 not started. Authorized by the owner: one controlled shutdown and cold start of `ME_Android14_API34` with app data preserved. Before-shutdown record: `gate-j/pre-shutdown-record.md`. Development evidence; protected evidence (owner-only, execution host) is kept apart from the redacted run outputs.

## 1. Controlled shutdown and cold start (mine, headless) - 14:39 to 14:42 host clock
- Before: identity verified (`emulator-5556`, AVD `ME_Android14_API34`, one process); ME CA fingerprint recorded (63:06:A0:76:55:8C:25:C7:20:56:2F:DB:89:60:63:44:F7:55:52:AA:F2:E3:10:96:88:52:45:68:73:19:66:5C); proxy `10.0.2.2:8080`; Now in Android stopped through `me.py stop --authorize` (data kept); managed listener stopped cleanly; no other owned session. Power-off by Android's own shutdown (`reboot -p`), the emulator exited in 10 s (no `emu kill`).
- Cold start: `start_me_emulator.sh` with `ME_EMU_HEADLESS=1` (no display over ssh) and `MITM_CERT_PATH` pointing at nothing, so the script's own certificate-injection step could not add a temporary mount and make the persistence test pass for the wrong reason. The AVD is `forceColdBoot=yes` and the script passes `-no-snapshot-load`; a new `boot_id` proves a cold boot (`db4e57e3...` to `72488d72...`). No wipe, no reset, no Magisk change, no certificate or trust-store change.

## 2. Startup path verification
| Check | Result |
|---|---|
| Exactly one intended emulator | yes: one process, AVD `ME_Android14_API34`, one adb device (both cold boots) |
| Managed listener started or safely reused | started by the script (cold boot 1: pid 105449; owner's cold boot 2: pid 121678, owned, port 8080 loopback only); a second script run reused it ("already running; no second listener started") |
| Correct listener CA | 63:06:A0:76...19:66:5C, matches the expected identity |
| Root check reports the actual result | `root: ok (uid=0(root) via 'su -c id')` |
| No stale 192.168.4.136:8080 | none in the script (0 occurrences), the device helper (0) or the device proxy at any point |
| Existing certificates and app data preserved | Cert-Fixer module hash `fcefd8912571b37e` and user store sha256 `6306a076558c25c7` unchanged; 10 third-party packages, same hash; 233 `/data/data` entries, same names hash; Now in Android 47 files and 21 directories, names identical after cold boot 1 (0 differing lines); the only change after the later capture run is Crashlytics rotating its own open-session folder |
| Proxy set only after its route is reachable | see the defect below: it was NOT right at cold boot 1; fixed and verified; end state correct at cold boot 2 |

### Defect found by the cold start, fixed
At cold boot 1 the script checked the device-to-listener route about 17 s before the device's Wi-Fi network was connected (device log: proxy broadcast 14:40:54, network registered 14:41:11), concluded "NOT reachable", and cleared the owned proxy (`:0`). Safe direction, wrong result; the saved Wi-Fi static proxy re-applied `10.0.2.2:8080` a moment later. Fix in `~/start_me_emulator.sh`: a bounded wait (`ME_PROXY_WAIT`, default 60 s, polling every 3 s) before declaring the endpoint unreachable; no waiting if the listener itself failed to start; a foreign proxy is still never touched. Backup `~/.me-emulator/backups/manual-listener-integration-20261123T071527Z/start_me_emulator.sh.before-reachability-wait`.
Verification: simulation (old script reproduces the race, new one waits and sets; never reachable: cleared after the wait; listener failed: no waiting; foreign proxy untouched; immediate: no wait); a live unreachable-to-reachable transition on the running emulator (proxy stayed empty while the script waited, the listener was started 6 s later, the device reached it after 9 s, the proxy was set only then); and the owner's cold boot 2 (end state correct: listener owned, proxy `10.0.2.2:8080`, device reaches it). Not captured: the console output of the owner's cold boot 2, so the wait itself was not seen at a real cold boot; the end state was.

## 3. Cert-Fixer persistence (read-only, before any ME certificate operation)
After cold boot 1, with no ME operation having run and no ME mount (`ME-mounts: 0`, no `me-ca` mount): the Cert-Fixer log shows a run at this boot (14:40; before 12:08), and the certificate in the effective store has the ME CA's fingerprint in the init namespace, the zygote namespace and every process started at this boot (Play services, Chrome). After the owner's cold boot 2 (their normal script run, including its injection step): again in the init and zygote namespaces, with one mount over the store (Cert-Fixer's) and no ME or script mount. ME's own read-only check agreed (`applied_verified`, `me_mounts: 0`) before the session, and a freshly launched Now in Android process inherited it. Nothing was reapplied. Persistence across a cold boot: **verified (two cold boots)**.

## 4. Native-app HTTPS confirmation (Now in Android, existing full-capture policy, no ME CA reprovisioning)
Run `gate-j/runs/me-20261123T041507-1639c46c` on cold boot 1, policy `gate-i/policy-nia-full-intercept-noreprov.json` (the Gate G policy minus ME's own CA reprovisioning), a fresh app process started by ME, one tap on Interests, 20 s wait, app data not cleared.
- Capture: proxy mode, HTTPS intercept, device-to-proxy verified; root `ok`; system store `applied_verified` (`me_mounts` 0); `reprovision: None`.
- 4 requests and 4 responses, all decrypted (3 GET firebase-settings.crashlytics.com, 1 POST firebaseinstallations.googleapis.com, HTTP 400 from the demo app's placeholder Firebase configuration, not TLS); 0 TLS failures; 0 plain HTTP; no capture errors; attribution not verified.
- Bodies (full capture): request complete 1 (105 B), request empty 3; response complete 4 (largest 281 B); partial 0, unavailable 0, omitted 0; capture_incomplete false. Caching: the topic images were cached again (no image requests); not expanded.
- Evidence: redacted `gate-j/runs/me-20261123T041507-1639c46c/network/`; protected `/home/kali/me-protected-evidence/phase9-gate-e-nia/me-20261123T041507-1639c46c/sa228931e97/`, manifest sha256 `2e047c74fa8f6538a9c9ca4f95504f945488429cbdb07fd0ca83c47e5b0063c6`. Checks: `verify-run` 51 files unchanged; manifest 4 of 4 exchange hashes and 5 of 5 body hashes match; directories 0700, files 0600, no key files; 0 of 4 real credential-like values in any shareable file.
- Restoration: proxy restored to `10.0.2.2:8080`, restored endpoint verified reachable, route removed; afterwards the owner asked to stop everything: the managed listener was stopped with its own stop command and the emulator powered off gracefully (no force-kill).

## 5. Tracked separately: lifecycle data-operation `su` compatibility (not Phase 9 network scope; not changed)
`me_lifecycle.py` decides root with `su 0 id -u` and runs its data commands as `su 0 ...`. Magisk's `su` takes `su -c CMD`, so on this device `su 0 id -u` does not return 0 and ME records `root_available: false` although root works.
| Operation | Uses `su 0` for | Consequence on this Magisk device (from the code) |
|---|---|---|
| state probe (used by `device-state`, `status` and every operation) | `su 0 id -u`, data-dir test, keystore entry count, file listing and hashing | reports root unavailable; capability `data_operations` = `unavailable` ("no root shell (`su 0`)"), `keystore_inspection` = `unverified`; basic exploration unaffected |
| `backup` | `su 0 tar -cf - -C /data/data <package>` | refused with `root_unavailable` (exit 70) before anything is changed |
| `restore` | `su 0 tar -xf -`, ownership/SELinux fix script via `su 0 sh` | refused (`root_unavailable`), nothing changed |
| `reset` | `su 0 sh -c 'rm -rf ...'` after a verified backup | refused (`root_unavailable`), nothing wiped |
| `reinstall --mode clean` | data-directory read and wipe via `su 0` | refused (`root_unavailable`) |
| `reinstall --mode replace` | before and after data inventory via `su 0` | still runs; data preservation is reported `unverified: no root shell` |
| `install`, `launch`, `stop`, `restart`, `permissions`, `platform`, `network-watch` | no root | unaffected (used throughout Phase 9) |
Consequence: the conservative direction. Nothing is read, changed or wiped, destructive operations are blocked, and ME cannot take the backup that precedes them. No Phase 9 requirement uses these operations. Proposed correction (needs its own decision and offline plus live checks, because restore and reset are destructive): reuse the bounded, state-aware root probe of `me_netproxy.root_status` and make the five command shapes form-aware.

## 6. Verification of the changes
Only the start-script wait changed in this step (host script, outside the repo); checked by the simulation, the live transition and the two cold boots above. No code in the repository changed; the affected suites of Gate I (capture 25, network 13, skill 30, lifecycle 27, report 10, agent 33) were not repeated because nothing they cover changed. No bytecode in the skill folder; SKILL.md 100 lines.

## 7. Blockers
None remaining for Phase 9. Open outside Phase 9: lifecycle `su` compatibility (section 5).
