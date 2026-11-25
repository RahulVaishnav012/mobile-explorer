# Phase 9 setup history and manual verification

Prepared 2026-11-18 from the saved Gate C evidence and the current implementation. This is a reconstruction and learning guide, not a record of a new installation. No remote commands were executed while preparing it.

## Read this before using the commands

Claude Code performed the earlier setup. The commands below have three labels:

- **Recorded:** an exact command or command template exists in a saved script, policy, journal or implementation. This does not mean every wrapper used to invoke it was preserved.
- **Equivalent reconstruction:** a command that reproduces the documented operation. The original literal shell invocation was not retained in the inspected evidence.
- **Manual check:** a command for checking the current state. Current state can differ from the historical result, especially after a reboot.

The available evidence does not include a complete terminal transcript of every historical SSH, pip, scp and process-start command. Consequently, it would be inaccurate to call every command here a verbatim historical command. Exact evidence locations accompany the steps.

Do not execute this whole document as a script. Setup sections change state. The manual-check sections are intended for inspection. Do not run manual tests while an ME session owns the device.

## 1. Machines, names and paths

There are three locations:

1. **Development machine:** this project and Claude Code.
2. **Execution host:** reached through the SSH alias `mobile-explorer-host`; runs ADB, the emulator, mitmdump and the fixture server.
3. **Android emulator:** the selected AVD was `ME_Android14_API34`, serial `emulator-5556`.

`127.0.0.1` always refers to the machine on which the connection is made. `10.0.2.2` is normally the Android Emulator alias for its emulator host's loopback. That route did not work in the recorded tests.

On the development machine, set convenience variables:

```bash
cd '/home/kali/Desktop/Mobile Exploration'
PROJECT="$PWD"
EVIDENCE="$PROJECT/runs/dev/phase9-network-20261117"
GATE="$EVIDENCE/gate-c"
POLICY="$GATE/policy-fixture.json"
ME="$PROJECT/mobile-explorer/scripts/me.py"
```

For commands explicitly marked **execution host**, open a separate terminal:

```bash
ssh mobile-explorer-host
ADB="$HOME/Android/Sdk/platform-tools/adb"
SERIAL=emulator-5556
MD="$HOME/me-engines/mitmproxy/bin/mitmdump"
CONF="$HOME/me-engines/mitmproxy-conf"
SERVER="$HOME/me-engines/netlab-server"
```

These are the paths in this recorded environment, not values that should be embedded in reusable ME code. If the host identity, SDK path or AVD differs, stop before making changes.

## 2. Verify device identity and original conditions

**Manual checks, execution host:**

```bash
date -u
uptime
python3 --version
"$ADB" devices -l
"$ADB" -s "$SERIAL" emu avd name
"$ADB" -s "$SERIAL" shell getprop ro.build.version.release
"$ADB" -s "$SERIAL" shell getprop ro.build.version.sdk
"$ADB" -s "$SERIAL" shell getprop ro.build.fingerprint
"$ADB" -s "$SERIAL" shell getprop ro.build.type
"$ADB" -s "$SERIAL" shell getprop sys.boot_completed
"$ADB" -s "$SERIAL" shell id
"$ADB" -s "$SERIAL" shell su 0 id
"$ADB" -s "$SERIAL" shell getenforce
```

Historical result: Android 14/API 34, userdebug, existing root capability, SELinux enforcing, correct AVD identity.

Check the proxy settings individually:

```bash
"$ADB" -s "$SERIAL" shell settings get global http_proxy
"$ADB" -s "$SERIAL" shell settings get global global_http_proxy_host
"$ADB" -s "$SERIAL" shell settings get global global_http_proxy_port
"$ADB" -s "$SERIAL" shell settings get global global_http_proxy_exclusion_list
"$ADB" -s "$SERIAL" shell settings get global global_proxy_pac_url
ss -ltnp
```

Historical baseline: proxy unset, component port `0`; selected service ports available. A missing Android setting generally prints `null`, not an empty string.

Evidence: `gate-c/01-preflight/preflight.sh` and `preflight.out`. The historical script also contains a test-write attempt against the read-only system partition. The commands above deliberately omit that probe; they suffice for manual inspection.

## 3. Private mitmproxy installation

### 3.1 The initial online attempt failed

The execution host could not verify the certificate presented for `pypi.org`. The error was a hostname mismatch. TLS verification was not disabled.

Evidence: `gate-c/02-install/install.out`. This was not proof that mitmproxy 12.2.3 did not exist; pip could not securely access the index.

### 3.2 Wheels were obtained on the development machine

The saved wheelhouse contains 42 wheels, with SHA-256 entries in `gate-c/02-install/wheels.sha256`.

**Manual verification of the archived downloads, development machine:**

```bash
(
  cd "$GATE/02-install/wheels"
  sha256sum -c ../wheels.sha256
)
```

Every entry should print `OK`. This compares with the saved manifest; it does not independently authenticate the manifest itself.

**Equivalent reconstruction of the download, only if creating a NEW wheelhouse:**

```bash
WHEELHOUSE=$(mktemp -d /tmp/me-mitm-wheels.XXXXXX)
python3 --version
python3 -m pip download --only-binary=:all: \
  --dest "$WHEELHOUSE" 'mitmproxy==12.2.3'
(
  cd "$WHEELHOUSE"
  sha256sum ./*.whl > wheels.sha256
)
```

The Python ABI, architecture and platform must match the execution host. This history used CPython 3.13/Linux x86_64-compatible wheels. A new download later can select different dependency versions; the archived 42 wheels reproduce this installation more closely.

### 3.3 Transfer and verify

**Equivalent reconstruction using the archived artifacts, development machine:**

```bash
ssh mobile-explorer-host 'mkdir -p "$HOME/me-engines/mitmproxy-wheels"'
scp "$GATE/02-install/wheels/"*.whl \
  "$GATE/02-install/wheels.sha256" \
  mobile-explorer-host:me-engines/mitmproxy-wheels/
```

**Execution host:**

```bash
(
  cd "$HOME/me-engines/mitmproxy-wheels"
  sha256sum -c wheels.sha256
)
```

Do not install if a checksum fails.

### 3.4 Install into a virtual environment

**Equivalent reconstruction; setup operation, not a required repeat:**

```bash
python3 -m venv "$HOME/me-engines/mitmproxy"
"$HOME/me-engines/mitmproxy/bin/python" -m pip install \
  --no-index \
  --find-links "$HOME/me-engines/mitmproxy-wheels" \
  'mitmproxy==12.2.3'
```

This installs into a private environment rather than the system Python. `--no-index` uses the already-verified local wheelhouse.

**Manual checks, execution host:**

```bash
"$MD" --version
"$HOME/me-engines/mitmproxy/bin/python" -m pip show mitmproxy
"$HOME/me-engines/mitmproxy/bin/python" -m pip check
```

Historical result: mitmproxy 12.2.3, Python 3.13.12. See `install-result.out` for the dependency list and captured OpenSSL/platform versions.

## 4. Generate and identify the separate ME CA

The existing `~/.mitmproxy` CA was preserved. ME uses its own `~/me-engines/mitmproxy-conf` directory.

**Equivalent reconstruction for a missing CA only; execution host:**

```bash
mkdir -p "$CONF"
chmod 700 "$CONF"
timeout --signal=TERM 5 "$MD" \
  --listen-host 127.0.0.1 \
  --listen-port 18080 \
  --set "confdir=$CONF" \
  --set flow_detail=0
```

This starts mitmdump briefly and lets it generate its files. Exit `124` from `timeout` means the timed command expired; it is not proof of a successful capture. This sample requires the port to be free. Do not delete existing CA files to regenerate them.

The literal original CA-generation shell command is not present in the inspected result file; the resulting identity and permissions are recorded in `gate-c/03-ca/ca-generation.out`.

**Manual checks; these inspect metadata and the PUBLIC certificate only:**

```bash
stat -c '%a %U:%G %n' "$CONF"
stat -c '%a %U:%G %n' "$CONF/mitmproxy-ca.pem"
stat -c '%a %U:%G %n' "$CONF/mitmproxy-ca.p12"
openssl x509 -in "$CONF/mitmproxy-ca-cert.pem" \
  -noout -subject -issuer -dates -fingerprint -sha256
openssl x509 -in "$CONF/mitmproxy-ca-cert.pem" \
  -noout -subject_hash_old
```

Historical public fingerprint:

```text
63:06:A0:76:55:8C:25:C7:20:56:2F:DB:89:60:63:44:F7:55:52:AA:F2:E3:10:96:88:52:45:68:73:19:66:5C
```

Historical subject hash: `c8750f0d`; public certificate filename in the Android store: `c8750f0d.0`.

`mitmproxy-ca.pem` and `mitmproxy-ca.p12` contain private material. Do not `cat`, copy or put them in reports. Public certificate fingerprint, public file SHA-256 and subject hash are three different identifiers and need not be equal.

## 5. Apply the public CA to Android 14's app-visible store

The selected device already had root. No new rooting framework, partition remount or verified-boot change was used.

Android app processes inherit a mount namespace from zygote. The implementation copied the stock Conscrypt CA directory into an in-memory tmpfs stage, added the public ME CA, and bind-mounted that directory at the Conscrypt path inside zygote's namespace. Processes started afterwards inherit that view.

Historical result:

- 134 stock certificates before.
- 135 certificates in zygote's modified view afterwards.
- All 134 original certificate files matched their recorded hashes.
- Init's view remained at 134.
- CA file owner/group `1000:1000`, mode `644`, label `u:object_r:system_security_cacerts_file:s0`.
- Applied to zygote PID `363` at that time. Never assume that PID remains current.

### 5.1 Supported ME command

**Recorded CLI form reconstructed from saved plan/apply output and the parser, development machine:**

```bash
export ME_SSH_ALIAS=mobile-explorer-host
export ME_ANDROID_SDK_ROOT=/home/kali/Android/Sdk

python3 -B "$ME" network ca-system plan \
  --policy "$POLICY" \
  --package com.google.samples.apps.nowinandroid.demo.debug \
  --serial emulator-5556
```

The plan returned this authorization token for the recorded CA:

```text
system-ca:emulator-5556:6306a076558c25c7
```

**Historical apply operation; changes the selected device:**

```bash
python3 -B "$ME" network ca-system apply \
  --policy "$POLICY" \
  --package com.google.samples.apps.nowinandroid.demo.debug \
  --serial emulator-5556 \
  --authorize system-ca:emulator-5556:6306a076558c25c7
```

Use the token emitted by a current plan if the CA identity changes; do not blindly reuse an old token.

**Manual status check through ME:**

```bash
python3 -B "$ME" network ca-system status \
  --policy "$POLICY" \
  --package com.google.samples.apps.nowinandroid.demo.debug \
  --serial emulator-5556
```

These commands also require the normal existing ME environment/configuration and SSH agent. Keep any additional established configuration rather than guessing a different host or SDK.

### 5.2 Exact underlying device operations

The implementation in `mobile-explorer/scripts/me_netproxy.py`, constants `SYSTEM_CA_COMMON` and `SYSTEM_CA_APPLY`, feeds a rendered script to:

```text
adb -s <selected serial> shell 'su 0 sh'
```

The transport is an encoded script piped through `base64 -d`; the inserted PEM is the PUBLIC certificate. The important recorded operations, with variables rendered by ME, are:

```bash
W=/data/local/tmp/me-ca
APEX=/apex/com.android.conscrypt/cacerts
H=c8750f0d
LABEL=u:object_r:system_security_cacerts_file:s0

# ME first checks tools, creates W with mode 700, saves the before-state,
# writes the PUBLIC certificate into W/ca.pem and checks hash collisions.
# It gets current zygote/app PIDs rather than hardcoding 363.

# For each selected PID, inside that process's mount namespace:
nsenter --mount=/proc/$PID/ns/mnt -- \
  env S="$W/stage.$PID" APEX="$APEX" W="$W" H="$H" LABEL="$LABEL" \
  sh -c '
    set -e
    mkdir -p "$S"
    mount -t tmpfs -o mode=755 tmpfs "$S"
    cp -a "$APEX"/. "$S"/
    cp "$W/ca.pem" "$S/$H.0"
    chown 1000:1000 "$S/$H.0"
    chmod 644 "$S/$H.0"
    chcon "$LABEL" "$S"/*
    mount --bind "$S" "$APEX"
  '
```

This excerpt is explanatory: `$PID` must be selected and the preceding safety/baseline operations must occur. Use the ME plan/apply command instead of independently running this fragment over an existing installation.

To inspect the complete current script template without executing or importing it, on the development machine:

```bash
python3 -B - <<'PY'
import ast
from pathlib import Path
p = Path('mobile-explorer/scripts/me_netproxy.py')
tree = ast.parse(p.read_text())
for node in tree.body:
    if isinstance(node, ast.Assign):
        names = [x.id for x in node.targets if isinstance(x, ast.Name)]
        if any(x in ('SYSTEM_CA_COMMON', 'SYSTEM_CA_APPLY') for x in names):
            print(ast.get_source_segment(p.read_text(), node))
PY
```

### 5.3 Independent read-only checks of the namespace

**Execution host:**

```bash
"$ADB" -s "$SERIAL" shell \
  'su 0 sh -c '\''pidof zygote64 zygote'\'''

"$ADB" -s "$SERIAL" shell \
  'su 0 sh -c '\''ls /apex/com.android.conscrypt/cacerts | wc -l'\'''

"$ADB" -s "$SERIAL" shell \
  'su 0 sh -c '\''for p in $(pidof zygote64 zygote); do
    echo "zygote=$p"
    nsenter --mount=/proc/$p/ns/mnt -- sh -c "ls /apex/com.android.conscrypt/cacerts | wc -l"
    nsenter --mount=/proc/$p/ns/mnt -- ls -lnZ /apex/com.android.conscrypt/cacerts/c8750f0d.0
    nsenter --mount=/proc/$p/ns/mnt -- cmp -s /apex/com.android.conscrypt/cacerts/c8750f0d.0 /data/local/tmp/me-ca/ca.pem
    echo "public_certificate_cmp_exit=$?"
  done'\'''
```

`cmp` exit `0` means the files are byte-identical. Counts alone do not establish this or prove originals were preserved; the historical `after-zygote-ns.txt` includes per-file hashes.

For a currently running target, inspect its view without launching it:

```bash
"$ADB" -s "$SERIAL" shell \
  'su 0 sh -c '\''for p in $(pidof com.google.samples.apps.nowinandroid.demo.debug); do
    echo "app_pid=$p"
    nsenter --mount=/proc/$p/ns/mnt -- ls -lnZ /apex/com.android.conscrypt/cacerts/c8750f0d.0
  done'\'''
```

No output can mean the app is not running. An app started before provisioning may retain another view. Neither file presence nor namespace visibility proves an actual TLS handshake accepted the CA.

### 5.4 Lifetime and removal

This installation is **temporary**. A reboot removes the active tmpfs/bind mounts; the host CA and device work files may remain. A current status check is necessary after a reboot.

ME's scoped rollback command is `network ca-system remove` with the corresponding `system-ca-remove:<serial>:<fingerprint prefix>` token. This guide does not execute removal. Inspect its plan/status and use the supported operation rather than unmounting arbitrary APEX mounts manually.

Evidence: `gate-c/04-system-ca/{plan.json,apply.json,before-mounts.txt,before-apex-cacerts.txt,after-zygote-ns.txt}` and `gate-c/07-nia/ca-status-with-nia.json`.

## 6. Build, transfer and install the network fixture

The fixture was built from project source; it was not an app-store download.

Source/build files:

- `runs/dev/phase9-network-20261117/fixture/source/`
- `fixture/build.sh`
- `fixture/fixture_server.py`
- `fixture/make-server-cert.sh`

The build script runs `aapt2 compile`, `aapt2 link`, `javac`, `d8`, ZIP assembly, `zipalign`, `apksigner sign`, `apksigner verify`, then `sha256sum`. The script contains the complete build commands and debug-fixture signing parameters. Its debug signing key is unrelated to the mitmproxy CA.

**Equivalent build invocation, development machine:**

```bash
cd "$EVIDENCE/fixture"
bash ./build.sh
```

This script clears its designated build output directory. Do not invoke it merely to check an already-built APK or point its output at evidence you need to retain.

**Manual local artifact check:**

```bash
sha256sum "$EVIDENCE/fixture/build/base.apk"
```

The fixture changed during testing. Recorded hashes include the original proposal `f0c2131b…`, an intermediate `c60ed272…`, and final Gate C install:

```text
252addbfb547fcfdba4bb99539b2b40fd2097c2b9a2dd87e269e4ae763a8fe5d
```

Match against the manifest for the particular build/run, not the superseded proposal hash. The current local build can also change later.

**Equivalent transfer/install, not a required repeat:**

```bash
ssh mobile-explorer-host 'mkdir -p "$HOME/me-engines/netlab-server"'
scp "$EVIDENCE/fixture/build/base.apk" \
  "$EVIDENCE/fixture/fixture_server.py" \
  "$EVIDENCE/fixture/make-server-cert.sh" \
  mobile-explorer-host:me-engines/netlab-server/
```

On the execution host, first install used:

```bash
sha256sum "$SERVER/base.apk"
"$ADB" -s "$SERIAL" install "$SERVER/base.apk"
```

The output records a streamed installation success. Later fixture URL changes were installed as updates. The output records `Success`; the literal update command was not retained. The conventional equivalent is `adb -s "$SERIAL" install -r "$SERVER/base.apk"`, which is a separate state-changing operation and should not be rerun merely for verification.

**Manual installed-package checks:**

```bash
"$ADB" -s "$SERIAL" shell pm path me.fixture.netlab
"$ADB" -s "$SERIAL" shell dumpsys package me.fixture.netlab
```

If the installed `pm path` is `/data/app/.../base.apk`, copying that exact path with `adb pull` into a NEW temporary local file and running `sha256sum` permits a byte-for-byte comparison. Do not guess an APK path; Android chooses it.

## 7. Fixture HTTPS server

The HTTPS fixture uses its own server certificate/key. These are separate from the proxy CA.

**Recorded script invocation form, execution host; setup operation:**

```bash
bash "$SERVER/make-server-cert.sh" "$SERVER"
```

The current saved script generates a 30-day self-signed server certificate with SAN `IP:127.0.0.1`. Its comment still mentions `10.0.2.2`; the OpenSSL command is the actual behavior. See the saved script before reusing it for a different routing scheme.

**Manual public-server-certificate check:**

```bash
openssl x509 -in "$SERVER/server-cert.pem" \
  -noout -subject -issuer -dates -fingerprint -sha256 -ext subjectAltName
```

**Equivalent foreground start, execution host, dedicated terminal:**

```bash
python3 "$SERVER/fixture_server.py" \
  --http-port 18081 \
  --https-port 18443 \
  --cert "$SERVER/server-cert.pem" \
  --key "$SERVER/server-key.pem" \
  --log "$SERVER/server-log-manual-$(date -u +%Y%m%dT%H%M%SZ).jsonl"
```

The historical wrapper for starting it in the background is not preserved in `server-start.out`. The saved output confirms listeners on `127.0.0.1:18081` and `127.0.0.1:18443`. A foreground run is easier to inspect and stop with Ctrl-C; do not start it if a current ME scenario already owns those ports.

From another host terminal, `ss -ltnp` checks the listeners. Starting the server is not proof that the emulator or proxy can reach it. Do not display or copy `server-key.pem` into evidence.

Historical cleanup stopped the server, so a missing listener now is expected.

## 8. Proxy/addon invocation and the historical policy

The exact test configuration is saved as `gate-c/policy-fixture.json`. It requests:

- execution-host collection;
- device proxy `10.0.2.2:18080`;
- dedicated ME CA/config directory;
- upstream verification against the fixture's public server certificate;
- fixture-only mapping from the emulator-facing origin to host loopback;
- system-CA provisioning mode;
- bodies on, 262144-byte encoded/decoded limits, 16777216-byte aggregate;
- raw retention off and explicit upstream restrictions.

The runtime copies the addon, redactor and a generated configuration into a private session directory under the run-owned remote work area. The exact session path/ID is dynamic.

**Recorded command template from `MitmproxyEngine.command()`; explanatory placeholders, not a paste-ready command:**

```bash
ME_CAPTURE_CONFIG='<session>/capture-config.json' \
ME_CAPTURE_SESSION='<session-id>' \
exec '<host-venv>/bin/mitmdump' \
  --listen-host 127.0.0.1 \
  --listen-port 18080 \
  --set 'confdir=<ME-only-CA-directory>' \
  -s '<session>/me_mitm_addon.py' \
  --set termlog_verbosity=warn \
  --set flow_detail=0 \
  --map-remote '|^http://10\.0\.2\.2:18081/|http://127.0.0.1:18081/' \
  --map-remote '|^https://10\.0\.2\.2:18443/|https://127.0.0.1:18443/' \
  --set 'ssl_verify_upstream_trusted_ca=<fixture>/server-cert.pem'
```

The runner starts this as a run-owned lease-bound process. It waits for the addon's readiness file and records process ownership. A standalone manual mitmdump does not reproduce that ownership, recovery or evidence integration.

For TLS passthrough the command builder adds `--ignore-hosts` for configured ports. That changes visibility; passthrough is not decrypted capture.

## 9. Proxy application, verification and restoration

Before changing Android settings, ME records the previous values in `network/proxy-recovery-journal.json`.

**Recorded historical setting:**

```bash
"$ADB" -s "$SERIAL" shell settings put global http_proxy 10.0.2.2:18080
"$ADB" -s "$SERIAL" shell settings get global http_proxy
```

Expected read-back after application: `10.0.2.2:18080`. Read-back proves the setting was stored; it does not prove proxy connectivity.

For the recorded initially unset proxy, restoration used:

```bash
"$ADB" -s "$SERIAL" shell settings put global http_proxy :0
"$ADB" -s "$SERIAL" shell settings delete global http_proxy
"$ADB" -s "$SERIAL" shell settings get global http_proxy
```

Historical final output: `null`. Do not use this restoration if a present-day baseline contains another proxy.

**Preferred recovery from a particular ME run, development machine:**

```bash
python3 -B "$ME" network restore \
  --serial emulator-5556 \
  --journal '<absolute-path-to-the-run>/network/proxy-recovery-journal.json'
```

This uses the journal and checks for conflicting changes. It is a restoration operation, not a read-only inspection command.

## 10. How the exploration invoked capture

The saved result for `me-20261118T022516-955fa164` says runtime-led family DFS completed, attempted nine fixture actions, and exhausted the eligible observed graph. It does not prove successful networking.

**Equivalent ME invocation; recreates the exploratory run and changes app state:**

```bash
python3 -B "$ME" explore \
  --engine appium \
  --package me.fixture.netlab \
  --serial emulator-5556 \
  --authorized \
  --network-policy "$POLICY"
```

Additional output-root or settle options in the original shell invocation are not preserved in `explore3.out`; the manifest and policy are the record of the run's effective settings. Do not rerun this merely to inspect the old evidence. The historical policy uses the route that failed.

The runtime starts the proxy, applies the journaled proxy setting, probes connectivity, observes actions, collects available evidence, stops owned capture processes and restores the proxy.

## 11. Actual result and connectivity failure

The proxy process reported ready, but the device-side TCP probe failed:

```text
nc: connect: Connection refused
```

**Manual diagnostic preparation, execution host:**

```bash
ss -ltnp
"$ADB" -s "$SERIAL" shell 'toybox nc --help'
"$ADB" -s "$SERIAL" shell ping -c 3 10.0.2.2
"$ADB" -s "$SERIAL" emu network status
"$ADB" -s "$SERIAL" emu redir list
```

Use the syntax supported by the installed device's `nc`. The exact ME TCP probe is in `probe_device_to_proxy()` in `me_netproxy.py`. A TCP check matters only while the intended host listener is actually running; refusal after cleanup is expected.

Historical output: emulator running, no emulator-console redirections; ping worked but TCP tests to the selected alias failed. This demonstrates a failed route, not a fully established underlying host-network cause. Loopback request bypass also affected the fixture tests; that behavior is client-dependent and should not be generalized to every Android networking library.

The saved proxy addon summary says:

```text
flows: 0
finished: 0
TLS failures: 0
stored body bytes: 0
captured/truncated/omitted/unavailable/redaction-failed bodies: all 0
```

Zero TLS failures with zero flows is not proof that TLS worked. It means no exchange reached the stage where the addon could demonstrate it.

One run did validate failure recovery: a host-link stall expired the run lease, the owned proxy ended, ME detected it, restored the proxy and continued passively. That is process-failure recovery evidence, not traffic-capture evidence.

## 12. Inspect the saved results without touching the device

**Development machine:**

```bash
RUN="$GATE/06-live/runs/me-20261118T022516-955fa164"
python3 -m json.tool "$RUN/network/proxy-recovery-journal.json"
python3 -m json.tool "$RUN/network/capture-state.json"
python3 -m json.tool "$RUN/network/addon-capture-summary.json"
python3 -m json.tool "$RUN/network/https-capability.json"
python3 -m json.tool "$RUN/network/api-inventory.json"
python3 -m json.tool "$RUN/network/correlation.json"
python3 -B "$ME" verify-run --run "$RUN"
```

Open `report.md` for the readable account. `verify-run` checks recorded file integrity, not scientific validity, app completeness or whether a capture succeeded.

There is an important diagnostic distinction in these artifacts: `capture-state.json` can say the process is active while `device_to_proxy.state` is `failed`. The latter prevents an end-to-end success claim.

## 13. Proposed ADB reverse route: not established by this evidence

The next proposed workaround is an ADB reverse mapping. It is separate from mitmproxy's own `--mode reverse` and separate from `adb forward`.

Conceptual route:

```text
device 127.0.0.1:18080
       -> adb reverse on the execution host
       -> execution-host 127.0.0.1:18080 (mitmdump)
```

The proposal includes these operations, but the Gate C results inspected here do NOT show they were performed:

```bash
# PROPOSED ONLY; alters the selected device's ADB routing.
"$ADB" -s "$SERIAL" reverse --list
"$ADB" -s "$SERIAL" reverse --no-rebind tcp:18080 tcp:18080
"$ADB" -s "$SERIAL" shell settings put global http_proxy 127.0.0.1:18080
```

The fixture also needs a suitable non-loopback request hostname routed only to its controlled server, with consistent HTTPS SAN/SNI/upstream verification. Merely adding `adb reverse` is not evidence that this part works. Existing reverse mappings must be preserved; do not use `reverse --remove-all`.

After a future authorized run, remove only the mappings it created and restore its own journaled proxy change. This document does not implement or validate the workaround.

## 14. What is established and what remains unproven

Established by the inspected history:

- Private mitmproxy installation and recorded versions.
- Dedicated CA generation and public identity.
- Temporary app-visible certificate files/mounts, originals preserved in the compared historical lists.
- Fixture installation and URL/build revisions.
- Server and proxy process starts.
- Proxy setting application/restoration and one failure/fallback event.
- Runtime-led exploration issuing fixture actions.

Still unproven by that history:

- Actual HTTP or decrypted HTTPS flows through the proxy.
- Effective TLS acceptance by a fixture or Now in Android.
- Body capture/truncation/redaction on real exchanges.
- API extraction and action correlation on actual proxy-captured traffic.
- Agent-led capture with real traffic.
- The proposed ADB reverse workaround.

## 15. Evidence index

- `runs/dev/phase9-network-20261117/GATE_C_RESULTS.md`: outcome and proposed next route.
- `setup/PHASE9_GATE_C.md`: approved/proposed topology and setup scope.
- `gate-c/01-preflight/`: host/device baseline and the saved shell probe.
- `gate-c/02-install/`: failed online install, wheel hashes and successful offline installation output.
- `gate-c/03-ca/ca-generation.out`: public CA identity and permission listing.
- `gate-c/04-system-ca/`: exact plan token, apply/status results, original and modified store evidence.
- `gate-c/05-fixture/`: install/update output, server listener output and cleanup output.
- `gate-c/06-live/`: exploration output, diagnosis and complete run directories.
- `gate-c/07-nia/`: Now in Android trust assessment and app-process namespace evidence.
- `mobile-explorer/scripts/me_netproxy.py`: generated CA scripts, proxy journal and connectivity probe.
- `mobile-explorer/scripts/me_netcap.py`: exact managed mitmdump command builder and lifecycle.

No private CA keys were read, printed or copied while writing this guide. No live checks, setup changes or tests were executed.
