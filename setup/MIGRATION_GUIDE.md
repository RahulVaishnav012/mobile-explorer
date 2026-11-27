# Migration Guide

How to move ME development to another dev machine, execution host, emulator or physical device.

**Principle:** migration starts with **discovery and validation, not with replaying the old machine's commands.** Paths, serials, AVD names, IPs, usernames and versions recorded in this repo describe the *old* environment. **Status:** this procedure has never been exercised.

## 1. What to copy (reviewed allowlist only)
Nothing here is safe to hand over just because it sits in this repository. **The whole `setup/` directory, `runs/` and the tracker must NOT be copied wholesale**: they hold owner-specific hosts, serials and paths, per-application policy files (some for applications that are excluded from ME work), decision history that names private material, and evidence that can contain personal or application data. Future packaging must use a reviewed allowlist, prepared and reviewed by the owner before anything is shared, that excludes private and excluded material.

| Candidate (each file reviewed, none assumed safe) | Notes |
|---|---|
| `mobile-explorer/` | The skill: `SKILL.md`, `reference/`, `scripts/`. Review before sharing: it holds no application names or host paths by design, but this is checked, not assumed |
| `tests/` | Offline suites; review fixtures |
| Selected files of `setup/` | Only individually reviewed documents and generic policy files (names ending `.generic.json`). Exclude application-specific policy files (any `<package>.json`, `<package>.*`), any file about an excluded application, `*.env` device/target files, `start_*.sh`, host-specific inventories and the local override file |
| Selected parts of `runs/` | Optional; only evidence the owner has reviewed for sensitive data |
| `MOBILE_EXPLORER_PROGRESS.md`, `Decision.md`, `Implementation_log.md` | Project history: review for private names and paths before sharing; not needed for ME to run |

## 2. What to recreate on the new side

SSH keys and `~/.ssh/config`, `known_hosts` entries, Android SDK/emulator/AVDs (or use existing ones), JDK/Python/Node as needed, the UI engine (once selected), environment variables, the local override file (`setup/ENVIRONMENT_CONFIG.local.yaml`).

## 3. Never copy

Private SSH keys, passphrases, ssh-agent sockets, tokens, `known_hosts` blindly, application test credentials, runtime secrets, raw evidence containing personal data, the old `ENVIRONMENT_CONFIG.local.yaml`.

## 4. Fields to change in configuration

`execution_host.ssh.{alias,hostname,user,identity_file}`, `android_sdk.root`, `device_policy.selection.serial`, `development_machine.user`, any `ANDROID_AVD_HOME`, protected-resource list, and everything under `observed_current_environment` (replace with newly observed facts; keep the old block as history only in the changelog). Do not edit source code to change these.

## 5. Steps

1. **Read** the tracker and `setup/README.md`; start a new section in `CHANGELOG.md`.
2. **Discover (read-only)** on the new machines: INSTALLATION_GUIDE §1, §5 (discovery), §7 (AVD discovery), §9. Record what exists in `ENVIRONMENT_INVENTORY.md` (new dated section or replace, noting the old one in the changelog).
3. **Establish SSH**: INSTALLATION_GUIDE §4. New key pair on the new dev machine; install only the public key; verify the host fingerprint; keep host-key checking on.
4. **Find SDK paths and serials** by discovery; set overrides.
5. **Install only what is missing and needed** for the current phase; do not install an unselected UI engine.
6. **Validate the device**: emulator — boot readiness, `-accel-check`; physical device — authorization prompt, USB debugging state, `getprop` capabilities. Physical devices and other ABIs are **unverified**: record results, do not assume parity.
7. **Check protected resources**: identify anything on the new host that other workloads own (running emulators, adb server, services) and add them to the protected list before running anything.
8. **Run** [VALIDATION_CHECKLIST.md](VALIDATION_CHECKLIST.md); register evidence.
9. **Reconcile documents:** update config, inventory, prerequisites (if requirements differ), troubleshooting (new problems), decisions (new/superseded), changelog, tracker (note that Phase 0 evidence from the old environment does not automatically carry over — re-verify what Phase 0 acceptance depends on).
10. Resume work from the tracker's current phase only when mandatory-now checks pass.

## 6. Avoiding carried-over assumptions

Do not assume the same username, hostname (both current machines report `kali` — use aliases), subnet, SDK path, Linux distribution/version, Android API level, ABI, AVD name, timezone, or KVM availability. If a previously working command fails, treat it as new information and diagnose.

## 7. Known unknowns

Behavior on arm64, macOS/Windows hosts, physical devices, other Android versions and UI-engine/Android-version compatibility is untested.
