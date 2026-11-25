# Installation Guide

Goal: build or adopt a compatible environment on a **new** pair of machines. Start read-only, reuse what exists, change as little as possible.

**Status of this guide:** compiled from commands that were run in the original environment (marked ✔ *run*) plus standard procedures that were **not** tested here (marked ◻ *untested*). It has **not** been executed on a clean machine.

Conventions — each step lists **Where** (DEV = development machine, HOST = execution host), **Changes** (what it modifies), **Verify**, **Re-run safe?**. Replace `<alias>`, `<sdk>`, `<serial>` with your values; never copy another machine's values blindly.

> ⚠ **STOP-and-ask commands.** Anything that wipes/creates/boots an AVD, clears app data, uninstalls an app, edits system-wide config, adds users to groups, or restarts adb/emulator/services needs explicit authorization first. These are marked ⛔ and are never part of normal setup.

## 1. Pre-installation checks (read-only)

| # | Where | Command | Changes | Verify | Re-run safe |
|---|---|---|---|---|---|
| 1.1 | DEV | `uname -sm; grep PRETTY_NAME /etc/os-release` | nothing | x86_64 Linux | yes |
| 1.2 | DEV | `python3 --version; ssh -V; command -v adb aapt appium maestro` | nothing | note what exists | yes |
| 1.3 | HOST | `uname -sm; nproc; free -h` | nothing | adequate resources | yes |
| 1.4 | HOST | `ls -l /dev/kvm; id; grep -c -E 'vmx\|svm' /proc/cpuinfo` | nothing | `/dev/kvm` exists, user in `kvm`, count>0 | yes |
| 1.5 | HOST | `find ~ -maxdepth 4 -name platform-tools -type d 2>/dev/null` | nothing | finds existing SDK | yes |

## 2. OS compatibility

Verified only on Kali Rolling x86_64 for both machines. Other distributions: unverified; follow the same steps with that distribution's package manager.

## 3. System packages

◻ DEV: `sudo apt install openssh-client python3 jq` (system change; needs authorization if shared). HOST: `openssh-server`, a JDK if `sdkmanager`/`avdmanager` are required. Verify with the checks in PREREQUISITES §3, §9. Safe to re-run.

## 4. SSH setup (DEV → HOST)

| # | Where | Command | Changes | Verify | Safe |
|---|---|---|---|---|---|
| 4.1 | DEV | `ssh-keygen -t ed25519 -f ~/.ssh/<key> -C "mobile-explorer"` (enter a **passphrase**) | creates key pair | `ls -l ~/.ssh/<key>*` (private `600`) | **No** — never re-run over an existing key (it would replace it); skip if a key exists |
| 4.2 | DEV | `ssh-copy-id -i ~/.ssh/<key>.pub <user>@<host>` (one-time password login) | appends public key to host `authorized_keys` | next step | yes (dedupes) |
| 4.3 | DEV | add to `~/.ssh/config`: `Host <alias>` / `HostName <host>` / `User <user>` / `IdentityFile ~/.ssh/<key>` / `IdentitiesOnly yes` (optional `AddKeysToAgent yes`) ; `chmod 600 ~/.ssh/config` | edits user SSH config | `ssh -G <alias>` | yes |
| 4.4 | DEV | verify host fingerprint out-of-band, accept on first connect. **Never** set `StrictHostKeyChecking no` | writes `known_hosts` | `ssh-keygen -F <host>` | yes |
| 4.5 | DEV | `ssh-add ~/.ssh/<key>` in **the same shell that launches Claude Code** | loads key in agent | `ssh-add -l` lists key | yes |
| 4.6 | DEV | `ssh -o BatchMode=yes <alias> 'echo ok; exit 3'; echo $?` | nothing | prints `ok` then `3` | yes |

✔ run on the original setup: 4.5–4.6 (see TS-001). Steps 4.1–4.4 were done before this documentation and are ◻ untested here. Do not store the passphrase in a file; do not enable passwordless privileged access.

## 5. Android SDK installation or discovery (HOST)

1. Discover: `ls <sdk>` and `<sdk>/cmdline-tools/latest/bin/sdkmanager --list_installed` (✔ run). Reuse an existing SDK.
2. Only if none exists (◻ untested): download Google's command-line tools and install `platform-tools`, `emulator`, `cmdline-tools;latest` via `sdkmanager` — changes the filesystem under the SDK root; requires network; safe to re-run. Accept licenses only knowingly.
3. Record the SDK root in your local override, e.g. `ME_ANDROID_SDK_ROOT`.

## 6. ADB (HOST)

`<sdk>/platform-tools/adb version` (✔ run; observed 1.0.41 / 37.0.0). Use absolute paths in remote commands. ⛔ `adb kill-server`/`adb start-server` can disrupt other users of the adb server (manual users, other tools) — do not run without approval.

## 7. Emulator and system images (HOST)

1. Discover AVDs: `<sdk>/emulator/emulator -list-avds` (✔ run). **Also check `ANDROID_AVD_HOME` of running emulators** — AVDs outside `~/.android/avd` are not listed (TS-003): `tr '\0' '\n' < /proc/<qemu-pid>/environ | grep ANDROID_AVD_HOME`.
2. Prefer an existing running emulator/device. ⛔ Creating (`avdmanager create avd`), booting, or wiping an AVD needs approval and is not required if a device is already available.

## 8. Acceleration (HOST, read-only)

`ls -l /dev/kvm; id; <sdk>/emulator/emulator -accel-check` (✔ run). Expected: "KVM (version N) is installed and usable". If not: enable virtualization in firmware/hypervisor; adding the user to `kvm` is a system change ⛔ (authorization).

## 9. Device discovery and readiness (HOST)

```
<sdk>/platform-tools/adb devices -l
<sdk>/platform-tools/adb -s <serial> shell getprop sys.boot_completed     # expect 1
<sdk>/platform-tools/adb -s <serial> shell getprop ro.build.version.release
```
✔ run (observed `emulator-5554`, `sys.boot_completed=1`). With several devices, choose explicitly (`ME_DEVICE_SERIAL`); never default to the first one. Read-only; safe to re-run.

## 10. Screenshot sanity check (HOST→DEV)

`ssh <alias> '<adb> -s <serial> exec-out screencap -p' > runs/<run-id>/screenshots/<serial>-$(date +%Y%m%dT%H%M%S%z).png` then verify PNG signature/decode and look at it (✔ run once). Changes: creates one local file. Safe to re-run.

## 11. UI automation engine

**Selected: Appium + UiAutomator2 (ADR-ME-014). Maestro and Mobile MCP are retained for later comparison (ADR-ME-015) — do not remove them during cleanup.** The steps below were executed once on the original host (✔ run) and are isolated, user-owned and reversible with `rm -rf ~/me-engines` (the device keeps any helper apps the engines installed; see cleanup). Run on the **HOST**, never as root, no global installs:

| # | Command (HOST) | Changes | Verify | Re-run safe |
|---|---|---|---|---|
| 11.1 | `mkdir -p ~/me-engines/{appium,appium-home,mobile-mcp,maestro,downloads,backup}` | creates dirs | `ls ~/me-engines` | yes |
| 11.2 | `cd ~/me-engines/appium && npm init -y && npm install appium@3.8.0` | local node_modules only | `./node_modules/.bin/appium --version` → 3.8.0 | yes |
| 11.3 | `APPIUM_HOME=~/me-engines/appium-home ~/me-engines/appium/node_modules/.bin/appium driver install uiautomator2@8.7.0` | driver in isolated home | `driver list --installed` | yes |
| 11.4 | `cd ~/me-engines/mobile-mcp && npm init -y && npm install @mobilenext/mobile-mcp@1.0.10` | local node_modules | `ls node_modules/.bin` shows `mcp-server-mobile` | yes |
| 11.5 | download `maestro.zip` and `checksums_sha256.txt` from the GitHub release `cli-2.11.0`; **compare sha256 before unzipping** to `~/me-engines/maestro` | files only | `JAVA_HOME=<JDK21> MAESTRO_CLI_NO_ANALYTICS=1 ~/me-engines/maestro/maestro/bin/maestro --version` → 2.11.0 | yes |
| 11.6 | start Appium (localhost only): `APPIUM_HOME=… ANDROID_HOME=<sdk> setsid nohup ~/me-engines/appium/node_modules/.bin/appium --address 127.0.0.1 --port 4723 --log ~/me-engines/appium-server.log &` and record the PID | one listener on 127.0.0.1:4723 | `curl -s 127.0.0.1:4723/status` → ready | yes (stop first) |
| 11.7 | **DEV**: `ssh -f -N -o ExitOnForwardFailure=yes -L 14723:127.0.0.1:4723 <alias>` | local forward | `curl -s 127.0.0.1:14723/status` | yes; close it by PID |

Warnings: (a) only **one** UiAutomation client per device — never run two engines at once and stop Mobile MCP's `mobilecli` daemon and any adb forward it created after use (TS-012). (b) Appium adds `io.appium.settings` and `io.appium.uiautomator2.server(+.test)` to the device and Maestro/Mobile MCP may add transient helpers; on a shared device record package/settings before and after. (c) Mobile MCP exposes `mobile_install_app`/`mobile_uninstall_app`; do not expose it to an agent without an allow-list. (d) Appium `noReset` + app already running does **not** bring the app to the foreground; use `mobile: activateApp` (TS-011).

## 12. Project directory setup (DEV)

```
mkdir -p "$ME_PROJECT_ROOT"/{setup,runs}
```
Later (Phase 1, ◻ not yet created): `mobile-explorer/{SKILL.md,scripts/,reference/}`. Runtime output only in `runs/` (ADR-ME-003). Safe to re-run.

## 13. Environment variables

Set only what discovery cannot find (see `ENVIRONMENT_CONFIG.yaml → environment_variables`). Put them in a shell profile or the local override, **never secrets**. Note: no ME code reads them yet.

## 14. Permissions

HOST user needs `kvm` group (emulator) and access to the SDK directory. DEV needs write access to `runs/`. No sudo is required by ME.

## 15. End-to-end validation

Runner prototype check (DEV; ✔ run on the original environment, final run 19/19 on 2026-10-14 incl. SIGKILL/stale-takeover/identity tests; the suite takes ≈7 minutes; creates only per-run dirs under `$HOME/.me-runs` / `$HOME/.me-locks` on the HOST and uses inert `sleep` processes, plus Appium sessions for T9): `ME_SSH_ALIAS=<alias> ME_ANDROID_SDK_ROOT=<sdk> ME_TEST_OUT=<dir> ME_TARGET_PACKAGE=<pkg> ME_TARGET_ACTIVITY=<activity> python3 -I phase0-tools/test_runner_ac01.py` (omit the two TARGET variables to skip the Appium tests). It touches the emulator only through test-owned `adb forward` entries and read-only Appium sessions of an already-installed, authorized app. Not safe to run while another tool drives the device.

Run [VALIDATION_CHECKLIST.md](VALIDATION_CHECKLIST.md); retain evidence. Setup is done only when mandatory-now checks pass **in this environment**.

## 16. Cleanup and recovery

- Local temporary files under `runs/` may be deleted; evidence referenced by the tracker must not be.
- Stuck SSH client: kill the local `ssh` PID. A remote command may keep running after a local timeout (TS-002); identify it with `ssh <alias> "pgrep -af '<unique marker>'"` and end only your own harmless process.
- Lost SSH access: TS-001.
- Never "fix" problems by wiping an AVD, killing adb or restarting services without approval.
