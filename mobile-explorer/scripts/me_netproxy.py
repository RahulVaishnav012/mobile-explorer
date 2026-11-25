"""Phase 9: device proxy manager, certificate and trust state, provisioning plan and setup guide. Standard library only.

Rules it enforces: the Android system proxy (`settings put global http_proxy host:port`) is read first and recorded in a journal BEFORE any change; only a change ME made is restored, and only
when the setting still has the value ME wrote (otherwise the conflict is reported and nothing is overwritten); restoration is `pending` until read back and verified; no CA private key is read
or written; the system trust store is never modified; nothing is installed on the device by this module except, with an exact authorization token, the PUBLIC CA certificate file copied to shared
storage. The emulator `-http-proxy` flag is not used and is not treated as equivalent. A cached provisioning record is never proof of current readiness."""
import base64, hashlib, json, os, re, shlex, time

JOURNAL_SCHEMA = "me.proxy-journal/1"
PROXY_KEYS = ("http_proxy", "global_http_proxy_host", "global_http_proxy_port", "global_http_proxy_exclusion_list", "global_proxy_pac_url")
ENDPOINT_RE = re.compile(r"^[A-Za-z0-9._-]{1,253}:\d{1,5}$")
RESTORED_NONE = (None, ":0")


class ProxyError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def shq(s):
    return shlex.quote(s)


class DeviceShell:
    """adb shell for one explicit device through a host object with `exec(command, timeout_s)` (the runner scope, or a local host in tests)."""

    def __init__(self, host, adb, serial):
        self.host, self.adb, self.serial = host, adb, serial

    def sh(self, command, timeout=30):
        r = self.host.exec(f"{self.adb} -s {shq(self.serial)} shell {shq(command)} </dev/null 2>&1 | tr -d '\\r'", timeout)
        return r.get("exit_code", 1), (r.get("stdout") or "").strip()

    def host_sh(self, script, timeout=60):
        r = self.host.exec(script, timeout)
        return r.get("exit_code", 1), (r.get("stdout") or "").strip()


# ---- system proxy ------------------------------------------------------------------------------------------------------
def read_proxy_state(dev):
    out = {}
    for k in PROXY_KEYS:
        rc, v = dev.sh(f"settings get global {k}")
        out[k] = None if (rc != 0 or v in ("", "null")) else v
    return out


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


class Journal:
    """The recovery journal: written (and fsynced) before the first change, updated after every step. A crash leaves its last status behind: `applied` means a restoration is pending."""

    def __init__(self, path, data=None):
        self.path = path
        self.d = data or {}

    @classmethod
    def load(cls, path):
        return cls(path, json.load(open(path)))

    def save(self):
        _write_json(self.path, self.d)

    def step(self, name, **kw):
        self.d.setdefault("steps", []).append(dict({"step": name, "t": round(time.time(), 3)}, **kw))
        self.save()


def valid_endpoint(ep):
    if not ENDPOINT_RE.match(ep or ""):
        return False
    return 1 <= int(ep.rsplit(":", 1)[1]) <= 65535


def apply_proxy(dev, journal_path, endpoint, run_id, authorized_endpoint):
    """Set the system proxy. `authorized_endpoint` is the exact value the policy or the owner approved for this device: any other value is refused before anything is read or written."""
    if not valid_endpoint(endpoint):
        raise ProxyError("usage_error", "the proxy endpoint must be host:port")
    if endpoint != authorized_endpoint:
        raise ProxyError("not_authorized", f"proxy change to {endpoint} is not the authorized endpoint")
    before = read_proxy_state(dev)
    j = Journal(journal_path, {"schema": JOURNAL_SCHEMA, "run_id": run_id, "serial": dev.serial, "owner": "me", "endpoint": endpoint, "status": "planned", "before": before,
                               "planned": [f"settings put global http_proxy {endpoint}"], "restore_plan": ("settings put global http_proxy :0; settings delete global http_proxy" if before["http_proxy"] is None
                                                                                                         else f"settings put global http_proxy {before['http_proxy']}"),
                               "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "steps": []})
    j.save()                                                                                  # persisted BEFORE the first change
    if before["http_proxy"] == endpoint:
        j.d.update(status="not_owned", note="the setting already had this value: ME did not change it and will not restore it")
        j.save()
        return j
    rc, out = dev.sh(f"settings put global http_proxy {endpoint}")
    after = read_proxy_state(dev)
    ok = rc == 0 and after["http_proxy"] == endpoint
    j.step("apply", rc=rc, read_back=after["http_proxy"], ok=ok)
    j.d.update(status="applied" if ok else "apply_failed", applied_value=endpoint if ok else None, after=after)
    j.save()
    if not ok:
        restore_proxy(dev, j)                                                                 # a failed apply may have left a partial change
    return j


def restore_proxy(dev, journal):
    """Conflict-aware, verified restoration of ME's own change. -> the journal with status restored | restore_conflict | restore_failed | nothing_to_restore."""
    j = journal
    st = j.d.get("status")
    if st in ("restored", "not_owned", "planned", "nothing_to_restore"):
        return j
    cur = read_proxy_state(dev)
    before = j.d["before"]["http_proxy"]
    mine = j.d.get("applied_value") or j.d["endpoint"]
    if cur["http_proxy"] == before and st == "apply_failed":
        j.d.update(status="nothing_to_restore", current=cur)
        j.save()
        return j
    if cur["http_proxy"] != mine:
        j.d.update(status="restore_conflict", current=cur, note="the setting no longer has the value ME wrote: another actor changed it, so nothing was overwritten")
        j.save()
        return j
    cmds = [f"settings put global http_proxy {before}"] if before else ["settings put global http_proxy :0", "settings delete global http_proxy"]
    rcs = [dev.sh(c)[0] for c in cmds]
    after = read_proxy_state(dev)
    ok = (after["http_proxy"] == before) if before else (after["http_proxy"] in RESTORED_NONE)
    j.step("restore", rc=rcs, read_back=after["http_proxy"], ok=ok)
    j.d.update(status="restored" if ok else "restore_failed", after_restore=after)
    j.save()
    return j


def probe_device_to_proxy(dev, host, port):
    """TCP reachability from the device to the proxy endpoint. -> verified | failed | unknown (no probe tool on the device)."""
    rc, out = dev.sh(f"command -v nc >/dev/null 2>&1 && (nc -w 3 {host} {int(port)} </dev/null 2>&1; echo rc=$?) || echo no_nc")
    if "no_nc" in out or "nknown option" in out or "sage:" in out:
        return {"state": "unknown", "basis": "the device's nc cannot probe this way; reachability is established only by a proxied request (controlled test)"}
    return {"state": "verified" if "rc=0" in out else "failed", "basis": f"device-side TCP connect to {host}:{int(port)}: {out[-40:]}"}


def restored_proxy_usability(dev, journal):
    """After a restoration: is the value ME put back usable from the device? Read-only; ME never changes the owner's setting because of it. -> {} when no proxy value was restored."""
    before = ((journal.d.get("before") or {}).get("http_proxy") or "").strip()
    if journal.d.get("status") != "restored" or ":" not in before:
        return {}
    host, _, port = before.rpartition(":")
    if not host or not port.isdigit():
        return {}
    pr = probe_device_to_proxy(dev, host, int(port))
    out = {"restored_value": before, "reachable_from_device": pr["state"], "basis": pr["basis"]}
    if pr["state"] == "failed":
        out["notice"] = "the restored proxy value is not reachable from the device: apps have no connectivity until a listener is started there or the owner changes the setting. ME does not change it"
    return out


def pending_journals(paths):
    """Journals whose status leaves a restoration pending (a crash or an unverified restore). Reported, never silently acted on."""
    out = []
    for p in paths:
        try:
            j = json.load(open(p))
        except (OSError, ValueError):
            continue
        if j.get("schema") in (JOURNAL_SCHEMA, REVERSE_SCHEMA) and j.get("status") in ("applied", "restore_failed", "restore_conflict", "apply_failed"):
            out.append({"journal": p, "serial": j.get("serial"), "status": j["status"], "run_id": j.get("run_id")})
    return out


# ---- root detection (read-only, bounded, state-aware) -----------------------------------------------------------------
ROOT_FORMS = ("su -c", "su 0")          # Magisk and most su builds take `su -c CMD`; the userdebug su takes `su 0 CMD`
ROOT_STATES = ("ok", "denied", "unavailable", "timeout", "unknown")


def classify_root_probe(out):
    """One probe output (`timeout N <form> id; echo rc=$?`) -> ok | denied | unavailable | timeout | unknown. uid=0 must be seen to be `ok`; anything else is never `ok`."""
    out = out or ""
    if re.search(r"\buid=0\b", out):
        return "ok"
    if re.search(r"(^|\n)rc=124\s*$", out.strip()):
        return "timeout"
    if re.search(r"denied|not allowed|not permitted|permission", out, re.I):
        return "denied"
    if re.search(r"not found|inaccessible|no such file", out, re.I):
        return "unavailable"
    return "unknown"


def root_status(dev, bound_s=10):
    """Does the device give this host a root shell? Tries each su form once, bounded ON THE DEVICE (a pending Magisk grant prompt cannot hang the host), and keeps unavailable, denied, timeout and unknown distinct.
    Read-only: it only runs `id`; it never requests, grants or changes anything. Probed on every call (a grant can change); the last result is kept on `dev` only so root_argv() knows the verified form. -> {state, form, uid, detail}"""
    seen = []
    for form in ROOT_FORMS:
        rc, out = dev.sh(f"timeout {int(bound_s)} {form} id 2>&1; echo rc=$?", timeout=bound_s + 20)
        st = classify_root_probe(out)
        seen.append((form, st, (out or "").strip().splitlines()[0][:80] if (out or "").strip() else ""))
        if st == "ok":
            res = {"state": "ok", "form": form, "uid": 0, "detail": f"uid=0 verified through `{form} id`"}
            break
        if st in ("denied", "timeout"):
            res = {"state": st, "form": form, "uid": None, "detail": (f"`{form} id` was refused: {seen[-1][2]}" if st == "denied" else f"`{form} id` gave no answer within {int(bound_s)} s (a grant prompt may be waiting on the device)")}
            break
    else:
        states = {x[1] for x in seen}
        res = ({"state": "unavailable", "form": None, "uid": None, "detail": "no su on this device"} if states == {"unavailable"}
               else {"state": "unknown", "form": None, "uid": None, "detail": "su answered, but not with uid=0: " + "; ".join(f"{f}: {o or 'no output'}" for f, _, o in seen)})
    dev._me_root_status = res
    return res


def root_argv(dev, argv):
    """The shell command that runs `argv` (one command line) as root through the form that verified uid 0. Call only after root_status(dev)['state'] == 'ok'."""
    form = (getattr(dev, "_me_root_status", None) or {}).get("form") or "su 0"
    return f"su 0 {argv}" if form == "su 0" else f"su -c {shq(argv)}"


def root_script_command(dev):
    form = (getattr(dev, "_me_root_status", None) or {}).get("form") or "su 0"
    return "su 0 sh" if form == "su 0" else "su -c sh"


# ---- certificates ----------------------------------------------------------------------------------------------------
def parse_ca_info(kv_text):
    kv = dict(re.findall(r"^([a-z_]+)=(.*)$", kv_text, re.M))
    fp = (kv.get("fingerprint") or "").split("=", 1)[-1].replace(":", "").lower()
    return {"public_cert_present": kv.get("cert") == "1", "private_key_present": kv.get("key") == "1", "subject": kv.get("subject"), "sha256": fp or None, "not_after": kv.get("not_after"),
            "subject_hash_old": kv.get("hash") or None,
            "state": "available" if kv.get("cert") == "1" and kv.get("key") == "1" else ("public_only" if kv.get("cert") == "1" else "missing")}


def device_ca_state(dev, ca, user_id=0):
    """Where observable: is this public CA in the device's USER credential store? Needs a root shell; without it the answer is `unknown`, never `not_installed`."""
    if not ca or not ca.get("sha256") or not ca.get("subject_hash_old"):
        return {"state": "unknown", "basis": "the CA identity is not known"}
    rs = root_status(dev)
    if rs["state"] != "ok":
        return {"state": "unknown", "basis": f"no root shell (root {rs['state']}: {rs['detail']}): the user credential store cannot be read; installation is unverified", "root": rs["state"]}
    path = f"/data/misc/user/{int(user_id)}/cacerts-added/{ca['subject_hash_old']}.0"
    rc, out = dev.sh(root_argv(dev, f"ls {path} 2>&1"))
    if "No such file" in out:
        return {"state": "not_installed", "basis": f"{path} does not exist (user {int(user_id)})"}
    if rc != 0:
        return {"state": "unknown", "basis": out[:100]}
    rc, fpo = dev.host_sh(f"{dev.adb} -s {shq(dev.serial)} shell {shq(root_argv(dev, 'cat ' + path))} </dev/null | openssl x509 -noout -fingerprint -sha256 2>&1")
    got = fpo.split("=", 1)[-1].replace(":", "").lower() if "=" in fpo else None
    if got == ca["sha256"]:
        return {"state": "installed_verified", "basis": "a file with this CA's name exists and its SHA-256 fingerprint matches; this shows installation, not that any app trusts it"}
    return {"state": "installed_name_only", "basis": "a file with this CA's name exists but its fingerprint could not be matched"}


# ---- the target's network security configuration -------------------------------------------------------------------------
def parse_nsc(xmltree_text):
    """Trust-relevant parts of `aapt2 dump xmltree` of a network security config."""
    import me_platform as P
    tree = P.parse_xmltree(xmltree_text)
    root = next((n for n in tree if n["tag"] == "network-security-config"), None)
    if root is None:
        raise ValueError("not a network security config")

    def anchors(node):
        out = []
        for ta in node["children"]:
            if ta["tag"] == "trust-anchors":
                out += [c["attrs"].get("src") for c in ta["children"] if c["tag"] == "certificates"]
        return [a for a in out if a]
    res = {"base": {"anchors": None, "cleartext": None}, "domains": [], "debug_overrides": None, "pinning": False}
    for n in root["children"]:
        if n["tag"] == "base-config":
            res["base"] = {"anchors": anchors(n) or None, "cleartext": n["attrs"].get("cleartextTrafficPermitted")}
        elif n["tag"] == "debug-overrides":
            res["debug_overrides"] = {"anchors": anchors(n)}
        elif n["tag"] == "domain-config":
            doms = [d["attrs"].get("") or next(iter(d["attrs"].values()), None) for d in n["children"] if d["tag"] == "domain"]
            pin = any(c["tag"] == "pin-set" for c in n["children"])
            res["pinning"] = res["pinning"] or pin
            res["domains"].append({"domains": [d for d in doms if d], "anchors": anchors(n) or None, "cleartext": n["attrs"].get("cleartextTrafficPermitted"), "pin_set": pin})
    return res


def assess_trust(app_attrs, nsc, target_sdk, debuggable, nsc_read_error=None):
    """Does the target accept a USER-installed CA? Evidence first: the declared network security config when there is one; the platform default only when none is declared (labelled inferred).
    Target SDK or the debuggable flag alone never decide while a config is declared. Pinning declared in a config is reported; absence of pins proves nothing about code-level pinning."""
    ev = []
    declared = (app_attrs or {}).get("networkSecurityConfig")
    if declared and nsc is None:
        return {"user_ca_trust": "unknown", "system_ca_trust": "unknown", "basis": ev + [f"a network security config is declared ({declared}) but could not be read" + (f": {nsc_read_error}" if nsc_read_error else "")],
                "config_declared": True, "pinning_declared": None, "evidence_kind": "unreadable"}
    if not declared:
        default_trusts = (target_sdk is not None and target_sdk < 24)
        return {"system_ca_trust": "trusted", "user_ca_trust": "trusted" if default_trusts else ("not_trusted" if target_sdk is not None else "unknown"),
                "basis": [f"no network security config declared: platform default for target SDK {target_sdk} (user CAs {'are' if default_trusts else 'are not'} trusted by default); inferred, code-level trust settings are not visible"],
                "config_declared": False, "pinning_declared": None, "evidence_kind": "platform_default"}
    base = (nsc["base"]["anchors"] or [])
    trusts = "user" in base
    ev.append(f"base-config trust anchors: {base or 'platform default'}")
    if nsc["base"]["anchors"] is None:
        default_trusts = (target_sdk is not None and target_sdk < 24)
        trusts = default_trusts
        ev.append(f"base-config declares none: platform default for target SDK {target_sdk}")
    dbg = nsc.get("debug_overrides")
    if dbg and "user" in (dbg["anchors"] or []):
        ev.append(f"debug-overrides trust user CAs; they apply only when the app is debuggable (debuggable={debuggable})")
        if debuggable:
            trusts = True
    per_domain = [d for d in nsc["domains"] if d["anchors"] and "user" in d["anchors"]]
    if per_domain and not trusts:
        ev.append("some domain-config entries trust user CAs: " + ", ".join(sum((d["domains"] for d in per_domain), [])))
    sys_base = nsc["base"]["anchors"] is None or "system" in (nsc["base"]["anchors"] or [])
    sys_dom = [d for d in nsc["domains"] if d["anchors"] and "system" in d["anchors"]]
    system_trust = "trusted" if sys_base else ("domain_specific" if sys_dom else "not_trusted")
    return {"system_ca_trust": system_trust, "user_ca_trust": "trusted" if trusts else ("domain_specific" if per_domain else "not_trusted"), "basis": ev + [f"system CAs: {'trusted by base-config' if sys_base else 'not in the base-config trust anchors'}"], "config_declared": True, "pinning_declared": bool(nsc["pinning"]),
            "evidence_kind": "network_security_config", "domain_configs": nsc["domains"]}


NSC_SCRIPT = r'''
APK=@APK@
AAPT=$(ls -d "${ANDROID_SDK_ROOT:-@SDK@}"/build-tools/*/aapt2 2>/dev/null | sort -V | tail -1)
[ -x "$AAPT" ] || { echo "error=no_aapt2"; exit 0; }
REF=$("$AAPT" dump xmltree --file AndroidManifest.xml "$APK" 2>/dev/null | grep -m1 -o 'networkSecurityConfig([^)]*)=@0x[0-9a-f]*' | sed 's/.*=@//')
[ -n "$REF" ] || { echo "declared=0"; exit 0; }
FILE=$("$AAPT" dump resources "$APK" 2>/dev/null | grep -A4 "resource $REF" | grep -m1 -o 'res/xml/[^ ]*\.xml')
[ -n "$FILE" ] || { echo "declared=1"; echo "error=resource_not_found"; exit 0; }
echo "declared=1"; echo "file=$FILE"; echo "@@xml"; "$AAPT" dump xmltree --file "$FILE" "$APK" 2>&1
'''


def parse_nsc_output(text):
    kv = dict(re.findall(r"^([a-z_]+)=(.*)$", text.split("@@xml")[0], re.M))
    if kv.get("error"):
        return {"declared": kv.get("declared") == "1", "error": kv["error"], "xml": None}
    if kv.get("declared") != "1":
        return {"declared": False, "error": None, "xml": None}
    xml = text.split("@@xml", 1)[1].strip() if "@@xml" in text else ""
    return {"declared": True, "error": None if xml else "empty_output", "file": kv.get("file"), "xml": xml or None}


# ---- notification, plan and guide ---------------------------------------------------------------------------------------
CHOICES = [{"id": "setup_now", "label": "Set up HTTPS inspection now"}, {"id": "continue_without", "label": "Continue without HTTPS inspection"}, {"id": "show_instructions", "label": "Show setup instructions"}]


def setup_required(reason, device, ca, trust, applied_fallback, proposed_changes=None):
    """The structured result of a missing HTTPS-inspection prerequisite. Nothing waits for input: the fallback has already been applied when this is returned."""
    return {"status": "setup_required", "reason": reason, "choices": CHOICES, "default_applied": applied_fallback,
            "message": ("HTTPS inspection is not currently available for this Android device. ME continues exploring and captures the network metadata it can observe, but it may not be able to read "
                        "encrypted API requests and responses. Choose: set up HTTPS inspection now, continue without it, or show the setup instructions."),
            "device": device, "ca": {k: (ca or {}).get(k) for k in ("subject", "sha256", "not_after", "state")}, "target_trust": trust, "proposed_changes": proposed_changes or []}


def provisioning_plan(serial, ca, endpoint, ca_host_path):
    """The exact, proposed provisioning steps and the token that authorizes the one ME may perform."""
    pre = (ca or {}).get("sha256", "")[:16]
    return {"serial": serial, "ca_sha256": (ca or {}).get("sha256"), "installed_as": "user certificate (installed by you in the device settings; ME does not write the user credential store and never touches the system trust store)",
            "me_steps": [f"copy the PUBLIC CA certificate ({ca_host_path}) to /sdcard/Download/me-ca-{pre[:8]}.cer on {serial}"],
            "your_steps": ["open the device's certificate installation screen and choose that file (see the saved setup guide)"],
            "me_verification": ["read the user credential store (root shell only) and compare the fingerprint", "run the controlled HTTPS test with the fixture", "report target-app HTTPS capture separately"],
            "removal": ["remove the certificate in the device settings", f"delete /sdcard/Download/me-ca-{pre[:8]}.cer"],
            "authorize_token": f"provision-ca:{serial}:{pre}", "security_implications": SECURITY_NOTES}


SECURITY_NOTES = ["A CA you trust can sign certificates for any site: anyone holding its private key can read traffic of apps that trust it. Keep the private key on the capture host only, with restrictive permissions, and remove the certificate when the testing ends.",
                  "A user-installed CA is trusted by apps only if they allow it (target SDK 24 and later ignore user CAs unless their network security config says otherwise); installing it does not make any particular app trust it.",
                  "Apps that pin certificates or use their own trust settings will still refuse the proxy: ME records this and does not bypass it, patch the app or touch the system trust store."]


def setup_guide(device, ca, endpoint, trust, ca_origin):
    """Saved setup guide. Menu paths differ by Android version and maker: the path given is what is typical and is marked unverified unless the device was observed."""
    rel = (device or {}).get("android_release") or "unknown"
    L = ["# HTTPS inspection setup guide", "",
         f"Device: {(device or {}).get('serial')} (Android {rel}, SDK {(device or {}).get('sdk')}); capture endpoint: {endpoint}", "",
         "## The certificate", f"- Subject: {(ca or {}).get('subject')}", f"- SHA-256 fingerprint: {(ca or {}).get('sha256')}", f"- Valid until: {(ca or {}).get('not_after')}",
         f"- Origin: {ca_origin} (the public certificate only; the private key must never leave the capture host)", "",
         "Compare the fingerprint shown by the device with the one above before trusting the certificate.", "",
         "## Install as a user certificate",
         "1. Get the public certificate file onto the device (the approved ME step copies it to shared storage, or copy it yourself from the capture host).",
         "2. Open the device settings and find the certificate installation screen. On recent Android versions this is usually under Security (or Security and privacy) > Encryption and credentials > Install a certificate > CA certificate; "
         "the exact path differs by Android version and manufacturer and was NOT verified for this device." if rel != "unknown" else "2. Open the device settings and find the certificate installation screen (the path differs by version and manufacturer).",
         "3. Choose the file and confirm the warning. A screen lock may be required.", "",
         "## Verify", "- In the settings, look for the certificate under user credentials and compare the fingerprint.", "- Run the ME controlled HTTPS test (fixture). Its success shows the device and the fixture trust the CA, not that the target app does.", "",
         "## The target application", f"- Trust of user CAs by the target: {trust.get('user_ca_trust')} ({'; '.join(trust.get('basis', []))})." if trust else "- Not assessed.",
         "- If the target still fails TLS after installation, that is recorded as a TLS failure. It is not proof of certificate pinning: pinning, custom trust settings, a proxy bypass or an application-layer protocol are separate hypotheses.", "",
         "## Remove", "- Delete the certificate under user credentials in the device settings, and delete the copied file from shared storage.", "",
         "## Security implications"] + [f"- {x}" for x in SECURITY_NOTES]
    return "\n".join(L) + "\n"


def device_key(serial, android_user, ca_sha256, endpoint):
    """Cache key for remembered provisioning information. A cached record is a hint, never current readiness or authorization: every field is re-checked."""
    return hashlib.sha256(f"{serial}|{android_user}|{ca_sha256}|{endpoint}".encode()).hexdigest()[:16]


# ---- system CA provisioning (owner-authorized per operation, one emulator) -------------------------------------------------------
# Android 14 reads system CAs from the Conscrypt APEX (`/apex/com.android.conscrypt/cacerts`), not from `/system/etc/security/cacerts`. The least disruptive supported method here
# needs no remount, no verified-boot change and no framework: a private tmpfs copy of the APEX certificate directory plus the public CA is bind-mounted over the APEX path inside the
# mount namespaces of the zygotes (every app started afterwards inherits it) and of the named running apps. It is TEMPORARY: it lasts until the emulator reboots (or the unmount), and a
# process that started earlier keeps its old view until it restarts. Originals are copied, never overwritten; the partition is never written.
SYSTEM_CA_WORK = "/data/local/tmp/me-ca"
APEX_CACERTS = "/apex/com.android.conscrypt/cacerts"
SYSTEM_CA_LABEL = "u:object_r:system_security_cacerts_file:s0"
SYSTEM_CA_LIFETIME = ("temporary: tmpfs and bind mounts inside the mount namespaces of the zygotes and the named apps; lost when the emulator reboots or the mounts are removed; "
                      "apps already running when it is applied keep the old view until they restart; reapply after every reboot with `network ca-system apply`")


def system_ca_token(serial, ca):
    return f"system-ca:{serial}:{(ca or {}).get('sha256', '')[:16]}"


def _sh_pem(pem):
    return pem.strip() + "\n"


SYSTEM_CA_COMMON = r"""
W=@WORK@; APEX=@APEX@; H=@HASH@; LABEL=@LABEL@
"""

SYSTEM_CA_APPLY = SYSTEM_CA_COMMON + r"""
for t in nsenter mount chcon cmp env; do command -v $t >/dev/null 2>&1 || { echo "error=missing_tool:$t"; exit 30; }; done
mkdir -p $W && chmod 700 $W
[ -f $W/before-apex-cacerts.txt ] || { ls -lnZ $APEX > $W/before-apex-cacerts.txt; ls $APEX > $W/before-apex-names.txt; mount > $W/before-mounts.txt; }
cat > $W/ca.pem <<'PEMEOF'
@PEM@PEMEOF
chmod 644 $W/ca.pem
# a file with this name that is NOT this certificate would be a hash collision: refuse, never overwrite
if [ -e $APEX/$H.0 ] && ! cmp -s $APEX/$H.0 $W/ca.pem && ! grep -q " $APEX " /proc/self/mountinfo; then echo "error=hash_collision:$H.0"; exit 20; fi
PIDS="$(pidof zygote64 zygote) @APPPIDS@"
for PID in $PIDS; do
  if nsenter --mount=/proc/$PID/ns/mnt -- env APEX=$APEX W=$W H=$H sh -c 'cmp -s "$APEX/$H.0" "$W/ca.pem"' 2>/dev/null; then echo "already pid=$PID"; continue; fi
  S=$W/stage.$PID
  if nsenter --mount=/proc/$PID/ns/mnt -- env S=$S APEX=$APEX W=$W H=$H LABEL=$LABEL sh -c 'set -e; mkdir -p "$S"; mount -t tmpfs -o mode=755 tmpfs "$S"; cp -a "$APEX"/. "$S"/; cp "$W/ca.pem" "$S/$H.0"; chown 1000:1000 "$S/$H.0"; chmod 644 "$S/$H.0"; chcon "$LABEL" "$S"/*; mount --bind "$S" "$APEX"'; then echo "applied pid=$PID"; else echo "failed pid=$PID"; fi
done
echo done
"""

SYSTEM_CA_REMOVE = SYSTEM_CA_COMMON + r"""
# unmount only mounts this tool made: the APEX path mount and the stage mounts under $W/stage.*, in every namespace that has one
for P in $(ls /proc | grep -E '^[0-9]+$'); do
  if grep -q "$W/stage" /proc/$P/mountinfo 2>/dev/null; then
    if nsenter --mount=/proc/$P/ns/mnt -- env APEX=$APEX W=$W sh -c 'for i in 1 2 3; do grep -q " $APEX " /proc/self/mountinfo && umount "$APEX" 2>/dev/null; done; for S in "$W"/stage.*; do [ -d "$S" ] && umount "$S" 2>/dev/null; done; true'; then echo "unmounted pid=$P"; fi
  fi
done
echo done
"""

SYSTEM_CA_CLEAN = r"""
W=@WORK@
if grep -q "$W/stage" /proc/mounts 2>/dev/null; then echo "error=still_mounted"; exit 40; fi
rm -rf $W/stage.* $W/ca.pem; echo cleaned
"""

# Is this CA in the namespace's store? By identity, not by who wrote the file: byte-identical to ME's own staged PEM, or the certificate in the file (DER or PEM, as another mechanism such as a
# Magisk module may have written it) has the expected SHA-256 fingerprint.
CAPRESENT_SNIPPET = r"""f="$APEX/$H.0"; [ -e "$f" ] || { echo 0; exit; }; cmp -s "$f" "$W/ca.pem" && { echo 1; exit; }
[ -n "$FP" ] || { echo 0; exit; }
a=$(sha256sum "$f" | cut -d" " -f1); b=$(sed "/^-----/d" "$f" | base64 -d 2>/dev/null | sha256sum | cut -d" " -f1)
if [ "$a" = "$FP" ] || [ "$b" = "$FP" ]; then echo 1; else echo 0; fi"""

SYSTEM_CA_STATE = SYSTEM_CA_COMMON + r"""
CAPRESENT='""" + CAPRESENT_SNIPPET + r"""'
echo "@@before"; cat $W/before-apex-names.txt 2>/dev/null | wc -l
echo "@@now_init"; ls $APEX | wc -l; [ -e $APEX/$H.0 ] && echo "ca_in_init=1" || echo "ca_in_init=0"
for PID in $(pidof zygote64 zygote) @APPPIDS@; do
  N=$(nsenter --mount=/proc/$PID/ns/mnt -- env APEX=$APEX sh -c 'ls "$APEX" | wc -l' 2>/dev/null)
  F=$(nsenter --mount=/proc/$PID/ns/mnt -- env APEX=$APEX W=$W H=$H FP=@FP@ sh -c "$CAPRESENT" 2>/dev/null)
  M=$(grep -c "me-ca/stage" /proc/$PID/mountinfo 2>/dev/null)
  echo "ns pid=$PID name=$(cat /proc/$PID/comm 2>/dev/null) certs=$N ca_present=$F me_mounts=$M"
done
echo "@@orig_all_present"
for n in $(cat $W/before-apex-names.txt 2>/dev/null); do [ -e $APEX/$n ] || echo "missing_in_init:$n"; done
echo "@@perm"; Z=$(pidof zygote64 zygote | cut -d' ' -f1); [ -n "$Z" ] && nsenter --mount=/proc/$Z/ns/mnt -- env APEX=$APEX H=$H sh -c 'ls -lnZ "$APEX/$H.0" 2>/dev/null' 
"""


def system_ca_render(template, ca_pem, subject_hash, app_pids=(), fingerprint=None):
    if not re.fullmatch(r"[0-9a-f]{8}", subject_hash or ""):
        raise ProxyError("usage_error", "the CA subject hash is not 8 hex digits")
    pids = " ".join(str(int(x)) for x in app_pids)
    out = (template.replace("@WORK@", SYSTEM_CA_WORK).replace("@APEX@", APEX_CACERTS).replace("@HASH@", subject_hash).replace("@LABEL@", SYSTEM_CA_LABEL)
           .replace("@APPPIDS@", pids))
    fp = (fingerprint or "").lower().replace(":", "")
    out = out.replace("@FP@", fp if re.fullmatch(r"[0-9a-f]{64}", fp) else "''")
    if "@PEM@" in out:
        if "PRIVATE" in (ca_pem or "") or "BEGIN CERTIFICATE" not in (ca_pem or ""):
            raise ProxyError("usage_error", "only a PUBLIC certificate may be provisioned")
        out = out.replace("@PEM@", _sh_pem(ca_pem))
    return out


def system_ca_plan(serial, ca, apps=()):
    """The exact, reviewable plan; the token authorizes `apply` for this device and this CA fingerprint only."""
    return {"serial": serial, "ca_sha256": (ca or {}).get("sha256"), "method": "tmpfs copy of the Conscrypt APEX certificate directory plus the PUBLIC CA, bind-mounted over the APEX path in the mount namespaces of the zygotes and the named apps",
            "device_changes": [f"{SYSTEM_CA_WORK}/ (work directory: before-state record, the public certificate, one tmpfs stage per namespace)", f"bind mount over {APEX_CACERTS} in each zygote namespace and in the named running apps' namespaces"],
            "not_changed": ["the /system or APEX partitions (read-only, never remounted)", "verified boot, the system image, the AVD", "any original certificate (copied, never overwritten)", "any other emulator or device"],
            "lifetime": SYSTEM_CA_LIFETIME, "apps_named": list(apps), "authorize_token": system_ca_token(serial, ca),
            "rollback": ["`network ca-system remove` (needs its own token) unmounts only mounts made by this tool, then `ca-system status` shows the original store", "or reboot the emulator (the mounts are not persistent)"],
            "after_apply": "restart the apps that must see it (an app already running keeps its old view)"}


def parse_system_ca_state(text):
    nss = [dict(re.findall(r"(\w+)=(\S*)", l)) for l in text.splitlines() if l.startswith("ns pid=")]
    missing = [l.split(":", 1)[1] for l in text.splitlines() if l.startswith("missing_in_init:")]
    return {"namespaces": [{"pid": int(n["pid"]), "certificates": int(n["certs"] or 0), "ca_present": n["ca_present"] == "1", "me_mounts": int(n["me_mounts"] or 0)} for n in nss],
            "originals_missing_in_init": missing, "ca_in_init_namespace": "ca_in_init=1" in text, "permissions": (text.split("@@perm", 1)[1].strip() if "@@perm" in text else "")}


def _run_root_script(dev, script, timeout=180):
    """Run a script as root on the device through `adb shell <su form> sh`, fed on stdin (nothing is pushed to the device). Only after root_status(dev) is `ok`."""
    rs = root_status(dev)
    if rs["state"] != "ok":                                                       # no provisioning operation without its prerequisite
        return 1, f"error: no root shell (root {rs['state']}: {rs['detail']}); nothing was run\n"
    b64 = base64.b64encode(script.encode()).decode()
    r = dev.host.exec(f"printf %s {shq(b64)} | base64 -d | {dev.adb} -s {shq(dev.serial)} shell {shq(root_script_command(dev))} 2>&1 | tr -d '\\r'", timeout)
    return r.get("exit_code", 1), (r.get("stdout") or "")


def app_pids(dev, packages):
    out = []
    for pkg in packages:
        rc, v = dev.sh(f"pidof {pkg}")
        out += [int(x) for x in v.split() if x.isdigit()]
    return out


def system_ca_status(dev, ca, packages=()):
    """Read-only evidence of the system-CA provisioning: the certificate file and mounts in each namespace. It is file and mount evidence only: it never says that an app trusts the CA."""
    if not ca or not ca.get("subject_hash_old"):
        return {"state": "unknown", "basis": "the CA identity is not known"}
    rs = root_status(dev)
    if rs["state"] != "ok":
        return {"state": "unknown", "basis": f"no root shell: root {rs['state']} ({rs['detail']})", "root": rs["state"]}
    pids = app_pids(dev, packages)
    rc, text = _run_root_script(dev, system_ca_render(SYSTEM_CA_STATE, None, ca["subject_hash_old"], pids, fingerprint=ca.get("sha256")), 120)
    st = parse_system_ca_state(text)
    nss = st["namespaces"]
    zyg = [n for n in nss if n["me_mounts"] or n["ca_present"]]
    all_ok = bool(nss) and all(n["ca_present"] for n in nss)
    state = "applied_verified" if all_ok and not st["originals_missing_in_init"] else ("partial" if zyg else "not_applied")
    return {"state": state, "namespaces": nss, "originals_missing_in_init": st["originals_missing_in_init"], "ca_visible_in_init_namespace": st["ca_in_init_namespace"], "permissions": st["permissions"],
            "lifetime": SYSTEM_CA_LIFETIME, "effective_trust_observed": "not_observed (file and mount evidence only; observe it from an app process)", "raw_excerpt": text[-600:]}


def system_ca_apply(dev, ca, pem, packages=()):
    pids = app_pids(dev, packages)
    rc, text = _run_root_script(dev, system_ca_render(SYSTEM_CA_APPLY, pem, ca["subject_hash_old"], pids), 300)
    return {"output": text.strip(), "failed": [l for l in text.splitlines() if l.startswith(("failed", "error"))]}


def system_ca_remove(dev, ca):
    rc, text = _run_root_script(dev, system_ca_render(SYSTEM_CA_REMOVE, None, ca["subject_hash_old"]), 300)
    rc2, clean = _run_root_script(dev, system_ca_render(SYSTEM_CA_CLEAN, None, ca["subject_hash_old"]), 60)
    return {"output": text.strip(), "clean": clean.strip()}


# ---- adb reverse routing (ME-owned device port to capture-host port) ------------------------------------------------------------
REVERSE_SCHEMA = "me.reverse-journal/1"
_REV_LINE = re.compile(r"tcp:(\d+)\s+tcp:(\d+)")


def reverse_list(dev):
    """The device's current reverse mappings as {device_port: host_port}. Run through the capture host's ADB server."""
    rc, out = dev.host_sh(f"{dev.adb} -s {shq(dev.serial)} reverse --list </dev/null 2>&1")
    return {int(m.group(1)): int(m.group(2)) for m in (_REV_LINE.search(l) for l in out.splitlines()) if m}


def apply_reverse(dev, journal_path, mappings, run_id, search=50):
    """Create the requested mappings [(device_port, host_port)]. The journal is written BEFORE the first change. An existing mapping is never overwritten: a conflicting device port is moved to the next free one
    and the result is recorded. -> Journal with `created` (the mappings ME made) and `resolved` (requested device port -> device port actually used)."""
    for d, h in mappings:
        if not (1024 <= int(d) <= 65535 and 1024 <= int(h) <= 65535):
            raise ProxyError("usage_error", "reverse ports must be 1024 to 65535")
    before = reverse_list(dev)
    j = Journal(journal_path, {"schema": REVERSE_SCHEMA, "run_id": run_id, "serial": dev.serial, "owner": "me", "status": "planned", "before": {str(k): v for k, v in before.items()},
                               "requested": [list(m) for m in mappings], "created": [], "resolved": {}, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "steps": []})
    j.save()
    cur = dict(before)
    for d, h in mappings:
        d, h = int(d), int(h)
        use = d
        if use in cur and cur[use] == h:
            j.d["resolved"][str(d)] = use
            j.step("exists", device_port=use, host_port=h, note="an identical mapping already existed: not ME's, not removed by ME")
            continue
        while use in cur and use < d + search:
            use += 1
        if use in cur:
            j.d["status"] = "apply_failed"
            j.step("no_free_port", device_port=d)
            j.save()
            raise ProxyError("reverse_port_conflict", f"no free device port from {d} to {d + search}")
        rc, out = dev.host_sh(f"{dev.adb} -s {shq(dev.serial)} reverse tcp:{use} tcp:{h} </dev/null 2>&1")
        cur2 = reverse_list(dev)
        ok = cur2.get(use) == h
        j.step("reverse", device_port=use, host_port=h, requested_device_port=d, ok=ok, output=out[:80])
        if not ok:
            j.d["status"] = "apply_failed"
            j.save()
            restore_reverse(dev, j)
            raise ProxyError("reverse_failed", f"adb reverse tcp:{use} tcp:{h} was not confirmed")
        j.d["created"].append([use, h])
        j.d["resolved"][str(d)] = use
        cur = cur2
    j.d["status"] = "applied" if j.d["created"] else "not_owned"
    j.d["after"] = {str(k): v for k, v in cur.items()}
    j.save()
    return j


def restore_reverse(dev, journal):
    """Remove only the mappings ME created, and only while they still point where ME put them; verify the list afterwards."""
    j = journal
    if j.d.get("status") in ("restored", "not_owned", "planned"):
        return j
    cur = reverse_list(dev)
    removed, conflicts = [], []
    for d, h in j.d.get("created", []):
        if cur.get(d) == h:
            dev.host_sh(f"{dev.adb} -s {shq(dev.serial)} reverse --remove tcp:{d} </dev/null 2>&1")
            removed.append([d, h])
        elif d in cur:
            conflicts.append({"device_port": d, "expected_host_port": h, "now": cur[d]})
    after = reverse_list(dev)
    still = [[d, h] for d, h in j.d.get("created", []) if after.get(d) == h]
    before = {int(k): v for k, v in j.d.get("before", {}).items()}
    j.step("restore", removed=removed, conflicts=conflicts, remaining_created=still)
    j.d.update(status="restore_conflict" if conflicts else ("restored" if not still and all(after.get(k) == v for k, v in before.items()) else "restore_failed"), after_restore={str(k): v for k, v in after.items()})
    j.save()
    return j


# ---- startup preflight and recovery -----------------------------------------------------------------------------------------
PROBE_URL = re.compile(r"^https?://[A-Za-z0-9._-]{1,253}(:\d{1,5})?(/[A-Za-z0-9._~/%-]{0,200})?$")


def host_internet_check(host, probes, skip=lambda h: False):
    """Read-only reachability of the capture host from configured probe URLs (none unless the policy lists them). Each result is ok | tls_mismatch (certificate verification failed: a network that re-signs
    HTTPS) | captive_redirect (a redirect to another host) | unexpected_status | unreachable | skipped_by_policy. Verification is never switched off."""
    out = []
    for p in probes or []:
        url, want = p.get("url", ""), int(p.get("expect_status", 200))
        hostname = re.sub(r"^https?://([^/:]+).*$", r"\1", url)
        if not PROBE_URL.match(url):
            out.append({"url": url, "state": "invalid_probe"})
            continue
        if skip(hostname):
            out.append({"url": url, "state": "skipped_by_policy"})
            continue
        r = host.exec(f"curl -sS -m 10 -o /dev/null -w '%{{http_code}} %{{ssl_verify_result}} %{{redirect_url}}' {shq(url)} 2>&1; echo \" rc=$?\"", 25)
        line = (r.get("stdout") or "").strip().splitlines()[-1] if (r.get("stdout") or "").strip() else ""
        m = re.match(r"^(\d{3}) (\d+) ?(\S*) rc=(\d+)$", line) or re.match(r"^(.*)rc=(\d+)$", line)
        if not m:
            out.append({"url": url, "state": "unreachable", "detail": line[-120:]})
            continue
        if len(m.groups()) == 4:
            code, ssl, redir, rc = int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(4))
            rhost = re.sub(r"^https?://([^/:]+).*$", r"\1", redir) if redir else ""
            if ssl != 0 or rc == 60:
                state = "tls_mismatch"
            elif 300 <= code < 400 and rhost and rhost != hostname:
                state = "captive_redirect"
            elif code == want and rc == 0:
                state = "ok"
            else:
                state = "unexpected_status"
            out.append({"url": url, "state": state, "status": code, "redirect_host": rhost or None})
        else:
            out.append({"url": url, "state": "tls_mismatch" if "rc=60" in line else "unreachable", "detail": line[-120:]})
    return {"probes": out, "all_ok": bool(out) and all(x["state"] == "ok" for x in out), "checked": bool(out)}


def recover_abandoned(dev, proxy_journal_paths, reverse_journal_paths, probe=probe_device_to_proxy):
    """Finish what an earlier ME run left pending, through ITS OWN journals, conflict-aware. The proxy is restored only while the device still holds the value ME wrote (another operator's value is never
    overwritten) and only to a previous value that is empty or reachable (a dead previous proxy is reported, not re-applied). Reverse mappings are removed only while they still point where ME put them."""
    report = []
    for path in proxy_journal_paths:
        try:
            j = Journal.load(path)
        except (OSError, ValueError):
            continue
        if j.d.get("schema") != JOURNAL_SCHEMA or j.d.get("serial") != dev.serial or j.d.get("status") not in ("applied", "restore_failed"):
            continue
        before = (j.d.get("before") or {}).get("http_proxy")
        if before:
            h, p = before.rsplit(":", 1)
            pr = probe(dev, h, p)
            if pr.get("state") == "failed":
                report.append({"journal": path, "action": "not_restored", "reason": f"the journaled previous proxy {before} is not reachable from the device; re-applying it would leave a dead proxy. Decide the value yourself.", "status": j.d["status"]})
                continue
        j = restore_proxy(dev, j)
        report.append({"journal": path, "action": "restored" if j.d["status"] == "restored" else "not_restored", "status": j.d["status"], "note": j.d.get("note")})
    for path in reverse_journal_paths:
        try:
            j = Journal.load(path)
        except (OSError, ValueError):
            continue
        if j.d.get("schema") != REVERSE_SCHEMA or j.d.get("serial") != dev.serial or j.d.get("status") not in ("applied", "restore_failed"):
            continue
        j = restore_reverse(dev, j)
        report.append({"journal": path, "action": "reverse_restored" if j.d["status"] == "restored" else "not_restored", "status": j.d["status"]})
    return report
