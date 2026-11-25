# Prerequisites

Legend — **Where:** DEV = development machine (runs Claude Code/ME skill), HOST = Android execution host. **Need:** M0 = mandatory for current Phase 0, OPT = optional, LATER = a later phase only, TBD = depends on a decision not yet made.
"Observed" values are from the 2026-10-13 inspection (see [ENVIRONMENT_INVENTORY.md](ENVIRONMENT_INVENTORY.md)); they are examples, not requirements. Version floors marked *proposed* have not been tested.

## 1. Development machine

| Item | Why | Where | Need | Check | Success | If it fails |
|---|---|---|---|---|---|---|
| x86_64 Linux | Runs Claude Code/Codex and local runner | DEV | M0 | `uname -sm; grep PRETTY_NAME /etc/os-release` | `Linux x86_64` (observed: Kali 2026.2) | Other OS/arch is untested; treat as unverified |
| Claude Code or Codex | Agent that drives ME | DEV | M0 | `claude --version` | version prints | Install per vendor docs |
| Project directory writable | Evidence and docs | DEV | M0 | `test -w "$ME_PROJECT_ROOT" && echo ok` | `ok` | Fix permissions/ownership |

## 2. Remote execution host

| Item | Why | Where | Need | Check | Success | If it fails |
|---|---|---|---|---|---|---|
| Linux, x86_64 (for x86_64 emulator images) | Runs emulator/ADB | HOST | M0 | `ssh <alias> 'uname -sm; grep PRETTY_NAME /etc/os-release'` | `Linux x86_64` | Another arch needs matching system images (untested) |
| Enough CPU/RAM | Emulator performance | HOST | M0 | `ssh <alias> 'nproc; free -h'` | observed 8 CPUs, ~14 GiB | Reduce emulator load; no minimum validated |
| Same-machine or reachable device | ME needs a target | HOST | M0 | see §8 | ≥1 device in `device` state | Start an emulator **only with approval**, or attach a device |

## 3. OS and system packages

| Item | Why | Where | Need | Check | If it fails |
|---|---|---|---|---|---|
| `openssh-client` | SSH | DEV | M0 | `ssh -V` | `sudo apt install openssh-client` |
| `openssh-server` | Accept SSH | HOST | M0 | `ssh <alias> true` works | install/enable `ssh` service (system change: needs authorization) |
| `python3` (≥3.10 *proposed*; observed 3.13.12) | Local runner, validation scripts | DEV (HOST OPT) | M0 | `python3 --version` | install via package manager |
| `jq` | JSON inspection | DEV/HOST | OPT | `jq --version` | optional |
| `flock`, `setsid`, `timeout`, `base64`, `pgrep` (util-linux/coreutils/procps) | Runner device lock, process scoping, dead-man timer, safe command transport | HOST | M0 (runner prototype) | `command -v flock setsid timeout base64 pgrep` | install `util-linux coreutils procps` (system change: authorization) |
| `bc` | not required; absent on dev VM | DEV | OPT | — | use bash arithmetic (TS-004) |
| PyYAML or any YAML parser | Validate config | DEV | OPT | `python3 -c 'import yaml;print(yaml.__version__)'` (observed 6.0.3) | `pip`/apt install; or validate with another parser |

## 4. SSH connectivity and authentication

| Item | Why | Where | Need | Check | Success | If it fails |
|---|---|---|---|---|---|---|
| SSH key pair | Non-interactive login | DEV (private), HOST (public in `authorized_keys`) | M0 | `ls -l ~/.ssh/<key>` mode `600`; `ssh-keygen -lf ~/.ssh/<key>.pub` | fingerprint prints | Generate key (INSTALLATION_GUIDE §4) |
| ssh-agent holding the key (if passphrase-protected) | Runner cannot type a passphrase | DEV | M0 | `ssh-add -l` | lists the key | `ssh-add <key>` in the shell that launches Claude Code (TS-001) |
| `~/.ssh/config` alias | Stable name for the host | DEV | M0 | `ssh -G <alias> \| grep -E '^(hostname\|user\|identityfile) '` | values match | Create the alias (do not store secrets) |
| Host key in `known_hosts` | Man-in-the-middle protection | DEV | M0 | `ssh-keygen -F <host>` | entry found | Verify fingerprint out-of-band, then accept once; **never disable checking** |
| Round trip | End-to-end | DEV→HOST | M0 | `ssh -o BatchMode=yes <alias> 'echo ok; exit 3'; echo $?` | `ok` and `3` | See TROUBLESHOOTING TS-001 |

## 5. Android SDK and command-line tools

| Item | Why | Where | Need | Check | Success |
|---|---|---|---|---|---|
| SDK root | Contains all tools | HOST | M0 | `ls <sdk>` | contains platform-tools, emulator (observed `/home/kali/Android/Sdk`) |
| `platform-tools` | adb | HOST | M0 | `<sdk>/platform-tools/adb version` | observed 1.0.41 / 37.0.0 |
| `cmdline-tools/latest` | avdmanager/sdkmanager | HOST | OPT (needed to list/create AVDs, inspect packages) | `<sdk>/cmdline-tools/latest/bin/sdkmanager --list_installed` | package table (a "SDK XML version" warning was observed, TS-005) |
| `build-tools` (aapt/aapt2) | APK metadata | HOST (or DEV) | LATER (APK checks; Phase 0 task 0.8) | `<sdk>/build-tools/<v>/aapt version` | observed `v0.2-14042983` |
| `platforms`, `sources` | Compilation/reference | HOST | not needed by ME so far | — | — |

Remote commands must use **absolute paths** (non-interactive SSH had no `ANDROID_*` variables, TS-006).

## 6. ADB

| Item | Why | Where | Need | Check | Success |
|---|---|---|---|---|---|
| adb on HOST | Device control | HOST | M0 | `<adb> devices -l` | device row with state `device` |
| adb on DEV | Only if DEV talks to a device/host adb server directly | DEV | TBD | `adb version` (observed present) | Not used by ME today; the SSH-to-host model is ADR-ME-004 |
| Single adb server owner | Avoid duplicate servers fighting | HOST | M0 | `pgrep -a adb` | one server (not verified) |

## 7. Emulator and hardware acceleration

| Item | Why | Where | Need | Check | Success | If it fails |
|---|---|---|---|---|---|---|
| CPU virtualization flags | KVM | HOST | M0 (emulator only) | `grep -c -E 'vmx\|svm' /proc/cpuinfo` | >0 (observed 8) | Enable VT-x/AMD-V in firmware/hypervisor; nested virt if the host is a VM |
| `/dev/kvm` access | Fast emulation | HOST | M0 (emulator only) | `ls -l /dev/kvm; id` | device exists; user in `kvm` group | add user to `kvm` group (system change, needs authorization) |
| Emulator binary | Run AVDs | HOST | M0 (emulator only) | `<sdk>/emulator/emulator -version; <sdk>/emulator/emulator -accel-check` | observed 36.4.9.0; "KVM (version 12) is installed and usable" | reinstall package (authorized) |
| Physical device alternative | Real hardware | HOST | OPT | `adb devices -l` | `device` state | **Unverified in this project** |

## 8. System images and AVDs

| Item | Why | Where | Need | Check |
|---|---|---|---|---|
| An existing compatible AVD **or** a physical device | Target | HOST | M0 | `<emulator> -list-avds` **with the right `ANDROID_AVD_HOME`** (TS-003); `<adb> devices -l` |
| System image for a *new* AVD | Only if none exists and creation is authorized | HOST | OPT | `sdkmanager --list_installed` |

ME must discover and reuse existing devices; creating an AVD is never assumed. Creating/booting any AVD requires approval (ADR-ME-010).

## 9. Language runtimes

| Item | Why | Where | Need | Check | Observed |
|---|---|---|---|---|---|
| JDK | sdkmanager/avdmanager; possibly Appium/Maestro | HOST (DEV if tools run there) | M0 for cmdline-tools; engine needs TBD | `java -version` | DEV 25.0.3, HOST 25.0.3-ea (cmdline-tools 12.0 ran on HOST) |
| Node.js/npm | Appium, Mobile MCP (if selected) | TBD | TBD | `node -v; npm -v` | DEV 22.22.2/11.13.0, HOST 22.22.2/11.12.1 |
| Python | runner/scripts | DEV | M0 | `python3 --version` | 3.13.12 both |

## 10. UI automation engine (selected: Appium + UiAutomator2 — ADR-ME-014; others retained — ADR-ME-015)

Appium + UiAutomator2 is mandatory from Phase 0 onward. Maestro and Mobile MCP are retained for the later three-engine skill comparison (optional until then; do not remove them). All three candidates were compared on 2026-10-13 (24/24 scenario runs each; EV-026–EV-029). Proposed primary: Appium + UiAutomator2. Engines are installed on the **execution host** under an isolated directory (ADR-ME-013).

| Candidate | Needs | Observed state |
|---|---|---|
| Mobile MCP 1.0.10 | Node ≥20; `adb` (Android platform-tools) on the host; run by the client over stdio via `ssh`; optional `--listen` HTTP with `MOBILEMCP_AUTH` | HOST: installed (`~/me-engines/mobile-mcp`), evaluated. Pulls Playwright/`mobilecli` npm deps. Leaves a `mobilecli` daemon + adb forward after exit (TS-012) |
| Maestro cli-2.11.0 | JDK (ran with Java 21; Java 25 not tried); CLI zip (checksum-verified); adb | HOST: installed (`~/me-engines/maestro`), evaluated; creates `~/.maestro/` test output; ≈12 s fixed cost per invocation |
| Appium 3.8.0 + UiAutomator2 8.7.0 | Node ^20.19/^22.12, JDK, adb, `ANDROID_HOME`, separate `APPIUM_HOME` | HOST: installed (`~/me-engines/appium`, `appium-home`), evaluated. DEV VM also has Appium 3.8.0/uiautomator2 8.7.0 (global, unused). Adds 3 helper packages to the device |

## 11. Optional APK inspection / static analysis (LATER, Phase 11)

`aapt/aapt2` (present in build-tools on HOST; `aapt` also runs from the dev VM's local SDK), `apkanalyzer` (not installed), others unselected. Not needed until APK checks (task 0.8) and Phase 11.

## 12. Network, firewall, permissions, filesystem

| Item | Check | Note |
|---|---|---|
| DEV→HOST TCP 22 | `ssh -o BatchMode=yes <alias> true` | no firewall change was needed |
| ADB/emulator ports | not exposed | keep local to HOST |
| Internet on HOST | only for SDK/engine installs | not tested |
| Write access for evidence | `test -w runs/` | on DEV |
| Remote scratch dir for transfers | currently none used; screenshots stream over SSH stdout | |

## 13. Storage and evidence retention

Evidence lives in `runs/<run-id>/` on DEV. Phase 0 evidence so far is small (<1 MB screenshot). Retention policy and size budget are **not yet defined** (set before Phase 5).

## 14. Test applications and fixtures

A designated, authorized test APK is **not yet identified** (blocks Phase 0 task 0.8). Required before install: source, authorization, package identity, expected impact. Test accounts/data: none yet (Phase 8).

## 15. Access permissions

| Permission | Where | Need | Note |
|---|---|---|---|
| Login as the host user via SSH key | HOST | M0 | verified |
| Membership in `kvm` group | HOST | M0 (emulator) | present for `kali` |
| Permission to read emulator via adb | HOST | M0 | verified (`emulator-5554`) |
| Authorization to use the existing (only) emulator | — | M0 | ADR-ME-010: use allowed for ME validation, **no disruption** |
| sudo/root | — | not required | Do not enable passwordless privileged access as a shortcut |
