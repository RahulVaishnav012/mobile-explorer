"""Phase 2 lifecycle operations for ONE authorized application: APK inspection, status, install, launch, stop, restart,
backup, restore, reset and reinstall. Standard library only. Exploration (me_explorer, ui_appium, `explore`) never imports this module.

Rules enforced here (see reference/lifecycle.md):
* every mutating operation needs `--authorize <operation>:<package>` that equals the command and `--package` exactly;
* protected packages (system, engine helper) are refused before any device command;
* mutating operations run inside the runner's exclusive device session (lock, heartbeat, identity binding, command timeouts);
* destructive operations (reset, clean reinstall, restore) need a verified backup that still matches the current data;
* each operation records intent, pre-state, steps, verified post-state and an explicit list of checks.
"""
import base64, hashlib, json, os, re, shlex, time
from me_config import PACKAGE_RE, SERIAL_RE
import me_netproxy as NP          # the verified, bounded root probe (root_status) and the su-form helpers are shared, not re-implemented

READ_ONLY = ("apk-info", "status", "platform", "permissions", "device-state", "permission-prompt-inspect", "storage-snapshot", "static-analyze")
MUTATING = ("install", "launch", "stop", "restart", "backup", "restore", "reset", "reinstall", "permission-set", "permission-matrix", "device-behavior", "permission-prompt")
PROTECTED_PREFIXES = ("android.", "com.android.", "com.google.android.", "io.appium.")
RUN_ID_RE = re.compile(r"^me-\d{8}T\d{6}-[0-9a-f]{8}$")
HOST_PATH_RE = re.compile(r"^(/|~/|\$HOME/)[A-Za-z0-9._/-]+$")
APK_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.apk$")
COMPONENT_RE = re.compile(r"^[A-Za-z0-9._]+/[A-Za-z0-9._$]+$")
MAX_CMD = 60000
INSTALLED_APK_RE = re.compile(r"^/data/app/[A-Za-z0-9._=+~/-]+\.apk$")      # Android 11+ installs under /data/app/~~<random>==/<package>-<random>==/ ; the path is always shell-quoted before use


class LifecycleError(Exception):
    def __init__(self, code, message, exit_code=64, extra=None):
        super().__init__(message)
        self.code, self.exit_code, self.extra = code, exit_code, extra or {}


# ---- Phase 16: delivery protection of mutating lifecycle steps ----------------------------------------------------------------------------
REPLAY_TOKEN_RE = re.compile(r"^replay-after-unknown:([a-z-]+):([A-Za-z0-9._]+):(me-\d{8}T\d{6}-[0-9a-f]{8})$")
SSH_CONNECT_PHASE = re.compile(r"ssh: connect to host .* (Connection timed out|Connection refused|No route to host)|Could not resolve hostname|Network is unreachable", re.I)


MAX_DISPATCHES_PER_STEP = 4


class LifecycleGuard:
    """Recovery discipline for the MUTATING steps of one lifecycle command (am force-stop, am start, install, pm clear ...).
    - the dispatch intent is fsynced to `recovery/delivery.jsonl` BEFORE the host command is sent (key `lc|<op>|<step>|1`);
    - the outcome is `delivered` (the remote command ran), `not_dispatched_proven` (the ssh process never started, or the connection failed in its connect phase) or `unknown_delivery`
      (timeout, a disconnect after the connection was made, an interruption, a lost response); reopening the ledger turns an intent without an outcome into `unknown_delivery`;
    - a persistent dispatch budget per step and run (MAX_DISPATCHES_PER_STEP, counted in `recovery/budget.jsonl`, read again by a restarted process of the same run) bounds loops; a step of this run
      whose own earlier dispatch is unknown or unresolved is never sent again (operations that legitimately stop twice, e.g. backup then restore, use ordinals 1, 2 of delivered steps);
    - an earlier UNKNOWN delivery of the same step on the same package and device (any run in the runs directory) refuses the new dispatch before anything is sent. Being idempotent
      (a second `force-stop` is harmless) grants no permission. The only exception is the owner's own token `replay-after-unknown:<op>:<package>:<earlier run id>` (`--authorize-replay`), which
      names one earlier run, applies to this operation and package only, supersedes only that run's unknown step, and is recorded in this run's intent; a second use finds nothing to supersede and is refused;
    - a read-only verification is a separate thing: when the state already shows the desired state, `stop` sends nothing and reports that the state was observed, not which earlier attempt caused it."""

    def __init__(self, run_path, runs_dir, op, package, serial, replay=(), policy=None, clock=time.time):
        import me_recovery as RC
        self.RC, self.op, self.package, self.serial, self.runs_dirs, self.run_path = RC, op, package, serial, runs_dir, run_path
        self.run_id = os.path.basename(run_path.rstrip("/"))
        self.ledger, self.budgets = RC.DeliveryLedger(run_path, policy, clock), RC.Budgets(run_path, clock)
        self.tokens = []
        for t in replay or ():
            m = REPLAY_TOKEN_RE.match(t or "")
            if not m:
                raise LifecycleError("usage_error", "--authorize-replay must be exactly replay-after-unknown:<operation>:<package>:<earlier run id>", 64)
            if (m.group(1), m.group(2)) != (op, package):
                raise LifecycleError("usage_error", f"the replay authorization names {m.group(1)} {m.group(2)}, not this command ({op} {package})", 64)
            self.tokens.append(m.group(3))
        applicable = {u["run_id"] for u in self._unresolved()}
        for rid in self.tokens:
            if rid not in applicable:
                raise LifecycleError("replay_authorization_not_applicable", f"run {rid} has no unresolved lifecycle step for {package} here (already superseded, never unknown, or another package/device): the authorization is refused, nothing was sent", 64)
        self.replayed = []

    def _unresolved(self, step=None):
        out = [u for u in self.RC.scan_unresolved(self.runs_dirs, self.package, self.serial, exclude=(self.run_id,)) if u["key"].startswith("lc|")]
        return [u for u in out if step is None or u["key"].split("|")[2] == step]

    def unresolved(self, step):
        return self._unresolved(step)

    def before_dispatch(self, step):
        prior = self._unresolved(step)
        uncovered = [u for u in prior if u["run_id"] not in self.tokens]
        if uncovered:
            raise LifecycleError("prior_unresolved_lifecycle_action",
                                 f"an earlier {step} of {self.package} has unknown delivery ({', '.join(sorted({u['run_id'] for u in uncovered}))}): it is never repeated automatically, even though it may be idempotent; nothing was sent. "
                                 "Verify the state read-only; if the state is already the desired one nothing needs sending; otherwise the owner must authorize the repeat with --authorize-replay", 73,
                                 {"unresolved": uncovered, "delivery": "not_attempted_refused_before_dispatch"})
        pre = f"lc|{self.op}|{step}|"
        own = {k: v for k, v in self.ledger.keys.items() if k.startswith(pre)}
        bad = [k for k, v in own.items() if v["status"] != "delivered" and v["status"] != "not_dispatched_proven"]
        if bad:
            raise LifecycleError("prior_unresolved_lifecycle_action", f"this run's own earlier {step} has unknown or unresolved delivery ({bad[0]}): it is not sent again; nothing was sent", 73, {"delivery": "not_attempted_refused_before_dispatch"})
        if not self.budgets.try_consume("lifecycle_dispatch", f"{self.op}|{step}", MAX_DISPATCHES_PER_STEP, note=self.package):
            raise LifecycleError("attempt_budget_exhausted", f"{step} reached its dispatch budget of {MAX_DISPATCHES_PER_STEP} in this run; nothing was sent", 73, {"delivery": "not_attempted_refused_before_dispatch"})
        replay = [{"run_id": u["run_id"], "key": u["key"]} for u in prior]
        self.replayed += replay
        self.last_key = f"{pre}{len(own) + 1}"
        return self.ledger.begin(self.last_key, step, extra={"replay_of": replay} if replay else None)

    @staticmethod
    def settle(att, r):
        """Map the host result of the step to a delivery state (read from the exec result only)."""
        st = r.get("status")
        if st in ("ok", "nonzero_exit"):
            att.delivered(host_status=st, exit_code=r.get("exit_code"))
        elif st == "spawn_error" or (st == "ssh_disconnect" and SSH_CONNECT_PHASE.search(r.get("stderr") or "")):
            att.not_dispatched(f"host command never reached the host ({st})")
        else:
            att.unknown(f"host command ended with status {st}")
        return st

    def summary(self):
        by = {"delivered": [], "not_dispatched_proven": [], "unknown_delivery": []}
        for k, v in sorted(self.ledger.keys.items()):
            by.setdefault(v["status"] or "unresolved", []).append(k)
        return {"ledger": self.RC.LEDGER_FILE, "by_status": by, "replay_authorized_for": self.replayed,
                "rule": "unknown delivery is never repeated automatically; idempotence is not a permission; read-only verification is separate from mutation"}


# ---- pure helpers (unit-tested without a device) -----------------------------------------------------------------------
def check_authorization(op, package, token, expected=None):
    """The only accepted token is exactly '<operation>:<package>' (or the exact `expected` string of a finer-grained operation) for the operation being run."""
    if op not in MUTATING:
        raise LifecycleError("usage_error", f"{op!r} is not a mutating lifecycle operation")
    if not PACKAGE_RE.match(package or ""):
        raise LifecycleError("usage_error", "--package: not a valid Android package name")
    expected = expected or f"{op}:{package}"
    if token != expected:
        raise LifecycleError("authorization_required",
                             f"{op} needs an explicit authorization: pass --authorize {expected} (exploration or other-operation authorization does not apply)")
    return True


def check_package_allowed(package, system_flag=None):
    if not PACKAGE_RE.match(package or ""):
        raise LifecycleError("usage_error", "--package: not a valid Android package name")
    if package.startswith(PROTECTED_PREFIXES):
        raise LifecycleError("protected_package", f"{package} is a system or automation-engine package; lifecycle operations are refused")
    if system_flag:
        raise LifecycleError("protected_package", f"{package} is flagged as a system application; lifecycle operations are refused")
    return True


RECOVERY_LIMITS_TEXT = (
    "A verified /data/data backup does NOT preserve Android Keystore keys (for example the AndroidX master key behind EncryptedSharedPreferences), "
    "runtime permission grants, the app uid after a reinstall, or process state. Clearing the data or uninstalling the app deletes the app's keystore keys; "
    "restoring the backup afterwards restores the files only, so data encrypted with a deleted key is expected to be unreadable. That loss cannot be undone from the backup.")
KEYSTORE_NOTE = ("counts legacy keystore file names for the app uid only; a present entry does not prove it is the key that encrypted the data, and an unknown or "
                 "zero count does not prove that no keys exist")
# What a lifecycle backup covers and what it does not: reported by backup, restore, reset and the storage snapshot report so that "inspected", "backed up", "files restored" and "application state recovered" are never mixed up.
BACKUP_COVERAGE = {
    "inspected_by_lifecycle": ["internal storage: /data/data/<package> (user 0): inventoried (type, size, mode, owner, SELinux context, sha256) before and after each data operation"],
    "included_in_backup": ["internal storage: /data/data/<package> (databases, shared_prefs, files, caches)"],
    "not_included_in_backup": ["device-protected storage: /data/user_de/<user>/<package> (a data clear removes it; the app recreates it)", "external and shared storage (Android/data, Android/media, obb)",
                               "Android Keystore keys", "runtime permission grants and app-ops", "system-side state: scheduled jobs, notification channels, standby bucket, accounts, default handlers", "running process state"]}
# exclusions that every restoration report names, even for a backup made before they were listed
STANDARD_EXCLUSIONS = (("keystore", "Android Keystore keys: outside the app data directory; deleted when data is cleared or the app is uninstalled; whether the app uses any is unknown unless verified"),
                       ("device-protected", "device-protected storage under /data/user_de (not covered by the /data/data backup; a data clear removes it and the app recreates it)"),
                       ("permission grants", "runtime permission grants and app-ops (recorded, not restored)"),
                       ("system-side", "system-side state: scheduled jobs, notification channels, standby bucket, accounts, default handlers (not restored)"))

FILE_RESTORE_GUARANTEE = ("A successful restore guarantees that the files under /data/data/<package> match the verified backup inventory (paths, types, sizes, modes, mapped owner ids, "
                          "mapped SELinux contexts, sha256). It does NOT guarantee that the application works with those files: keystore keys, permission grants and process state are not restored.")


def recovery_ack_op(op, mode=None):
    """Operation name that needs the recovery-limits acknowledgment, or None."""
    if op == "reset":
        return "reset"
    if op == "reinstall" and mode == "clean":
        return "reinstall-clean"
    return None


def check_recovery_acknowledgment(ack_op, package, token):
    """reset and clean reinstall delete the app's keystore keys, which a /data/data backup cannot preserve. The caller must acknowledge that
    explicitly, bound to this operation and package (scriptable: a flag value, no prompt)."""
    expected = f"{ack_op}:{package}"
    if token != expected:
        raise LifecycleError("recovery_acknowledgment_required",
                             f"{ack_op} cannot be undone from the backup: {RECOVERY_LIMITS_TEXT} To proceed, pass --acknowledge-recovery-limits {expected} "
                             f"(in addition to --authorize). Nothing was changed.", 64, {"expected_flag": f"--acknowledge-recovery-limits {expected}", "disclosure": RECOVERY_LIMITS_TEXT})
    return True


def keystore_status(n):
    return "unknown" if n is None else ("none_observed" if n == 0 else "present")


def restoration_report(diffs, manifest, state_now, verified_ran=True):
    """Separate file restoration from application-state restoration and name what is excluded or already lost."""
    bak_n = (manifest.get("app") or {}).get("keystore_entries_for_uid")
    now_n = state_now.get("keystore_entries_for_uid")
    losses = []
    if bak_n is None:
        losses.append({"item": "android_keystore_keys", "status": "unknown", "detail": "this backup did not record the keystore state; whether keys were lost is not known from the backup"})
    elif bak_n > 0 and now_n == 0:
        losses.append({"item": "android_keystore_keys", "status": "lost", "observed": True, "at_backup": bak_n, "now": now_n,
                       "detail": "a keystore entry existed when the backup was made and none exists now; data encrypted with it is expected to be unreadable (not tested)"})
    elif bak_n > 0 and now_n is None:
        losses.append({"item": "android_keystore_keys", "status": "unknown", "detail": "the current keystore state could not be read"})
    elif bak_n > 0 and now_n and now_n > 0:
        losses.append({"item": "android_keystore_keys", "status": "unverified", "at_backup": bak_n, "now": now_n,
                       "detail": "an entry exists now; it is not proven to be the key that encrypted the data"})
    losses.append({"item": "uid", "status": "remapped", "backup_uid": (manifest.get("app") or {}).get("uid"), "now": state_now.get("uid")}) \
        if (manifest.get("app") or {}).get("uid") != state_now.get("uid") else None
    return {
        "file_restoration": {"status": ("verified" if not diffs else "failed") if verified_ran else "unverified",
                             "basis": "inventory comparison against the verified backup" if verified_ran else "verification did not run", "differences": len(diffs) if verified_ran else None},
        "application_state_restoration": {"status": "unverified",
                                          "reason": "no functional check of the app reading its restored state was performed by this command",
                                          "checked": ["files, modes, mapped owners, mapped SELinux contexts, sha256"],
                                          "not_checked": ["decryption of keystore-bound data", "app behaviour with the restored files", "runtime permission grants"]},
        "coverage": {"storage_areas_inspected": BACKUP_COVERAGE["inspected_by_lifecycle"], "storage_areas_included_in_backup": BACKUP_COVERAGE["included_in_backup"],
                     "storage_areas_not_included_in_backup": BACKUP_COVERAGE["not_included_in_backup"],
                     "file_restoration": "verified, failed or unverified: see file_restoration (internal storage only)", "functional_application_state_recovery": "unverified: see application_state_restoration"},
        "known_exclusions": list(manifest.get("cannot_preserve") or []) + [t for k, t in STANDARD_EXCLUSIONS if k not in " ".join(manifest.get("cannot_preserve") or []).lower()],
        "irreversible_losses": [x for x in losses if x],
        "guarantee": FILE_RESTORE_GUARANTEE,
    }


def host_path_ok(path):
    return bool(path) and bool(HOST_PATH_RE.match(path)) and ".." not in path.split("/") and "/.me-runs/me-" in path


def fill(template, **kw):
    out = template
    for k, v in kw.items():
        out = out.replace(f"@{k}@", str(v))
    if re.search(r"@[A-Z_]+@", out):
        raise LifecycleError("internal_error", "unfilled template placeholder")
    return out


def parse_kv(text):
    kv = {}
    for line in text.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()
    return kv


def parse_state(kv):
    csv = lambda s: [x for x in (s or "").split(",") if x]
    st = _parse_state(kv, csv)
    st["keystore_status"] = keystore_status(st["keystore_entries_for_uid"])
    return st


def _parse_state(kv, csv):
    return {
        "installed": kv.get("installed") == "1",
        "apk_paths": csv(kv.get("apk_paths")),
        "version_code": int(kv["version_code"]) if (kv.get("version_code") or "").isdigit() else None,
        "version_name": kv.get("version_name") or None,
        "uid": int(kv["uid"]) if (kv.get("uid") or "").isdigit() else None,
        "first_install": kv.get("first_install") or None,
        "last_update": kv.get("last_update") or None,
        "signatures": kv.get("signatures") or None,
        "system": kv.get("system") not in (None, "", "0"),
        "stopped": kv.get("stopped") == "true",
        "granted_permissions": csv(kv.get("granted")),
        "foreground": kv.get("foreground") or None,
        "pids": [int(x) for x in (kv.get("pids") or "").split() if x.isdigit()],
        "data_dir_present": (kv.get("data_dir") == "1") if (kv.get("root_uid") == "0" and kv.get("data_dir") in ("0", "1")) else None,    # None = unknown: no root shell, never "absent"
        "root_available": kv.get("root_uid") == "0",
        "sdk": int(kv["sdk"]) if (kv.get("sdk") or "").isdigit() else None,
        "current_user": int(kv["current_user"]) if (kv.get("current_user") or "").strip().isdigit() else None,
        # the legacy keystore file listing exists only before Android 12 (keystore2 keeps entries in a database) and needs root: otherwise the count is unknown
        "keystore_entries_for_uid": (int(kv["keystore_entries"]) if ((kv.get("keystore_entries") or "").isdigit() and kv.get("root_uid") == "0"
                                                                      and not ((kv.get("sdk") or "").isdigit() and int(kv["sdk"]) >= 31)) else None),
    }


def parse_inventory(text):
    """Device inventory lines: S|type|size|mode|uid|gid|path, Z|context|path, H|sha256|path (paths start with './')."""
    inv = {}
    def entry(path):
        path = "." if path == "." else path[2:] if path.startswith("./") else path
        return inv.setdefault(path, {"type": None, "size": None, "mode": None, "uid": None, "gid": None, "ctx": None, "sha256": None})
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split("|")
        tag = parts[0]
        if tag == "S" and len(parts) == 7:
            typ = "regular file" if parts[1] == "regular empty file" else parts[1]      # stat names a zero-size file differently
            e = entry(parts[6]); e.update(type=typ, size=int(parts[2]), mode=parts[3], uid=int(parts[4]), gid=int(parts[5]))
        elif tag == "Z" and len(parts) == 3:
            entry(parts[2])["ctx"] = parts[1]
        elif tag == "H" and len(parts) == 3:
            entry(parts[2])["sha256"] = parts[1]
        else:
            raise LifecycleError("inventory_unparseable", f"unexpected inventory line: {line[:80]!r}", 70)
    return inv


def inventory_digest(inv):
    """Content-and-layout digest (path, type, size for files, mode, sha256); excludes uid/gid/context, which can change with a new install."""
    rows = []
    for p in sorted(inv):
        e = inv[p]
        rows.append("|".join([p, e["type"] or "", str(e["size"]) if e["type"] == "regular file" else "", e["mode"] or "", e["sha256"] or ""]))
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def map_owner(entry, old_uid, new_uid):
    uid = new_uid if entry["uid"] == old_uid else entry["uid"]
    gid = entry["gid"]
    if gid == old_uid:
        gid = new_uid
    elif gid == old_uid + 10000:
        gid = new_uid + 10000
    return uid, gid


def map_ctx(ctx, new_categories):
    if not ctx or new_categories is None:
        return ctx
    parts = ctx.split(":")
    return ":".join(parts[:4] + [new_categories]) if len(parts) >= 5 else ctx


def categories_of(ctx):
    parts = (ctx or "").split(":")
    return parts[4] if len(parts) >= 5 else None


def compare_inventories(expected, observed, old_uid=None, new_uid=None, new_categories=None, check_ctx=True):
    """List of differences between the expected (backup) inventory and the observed device inventory; [] means identical
    after mapping the owner ids and SELinux categories to the current install."""
    diffs = []
    for p in sorted(set(expected) | set(observed)):
        if p not in observed:
            diffs.append({"path": p, "field": "presence", "expected": "present", "observed": "missing"}); continue
        if p not in expected:
            diffs.append({"path": p, "field": "presence", "expected": "absent", "observed": "present"}); continue
        e, o = expected[p], observed[p]
        uid, gid = (map_owner(e, old_uid, new_uid) if old_uid is not None and new_uid is not None else (e["uid"], e["gid"]))
        want = {"type": e["type"], "mode": e["mode"], "uid": uid, "gid": gid}
        if e["type"] == "regular file":
            want.update(size=e["size"], sha256=e["sha256"])
        if check_ctx and e.get("ctx") and o.get("ctx"):
            want["ctx"] = map_ctx(e["ctx"], new_categories)
        for k, v in want.items():
            if o.get(k) != v:
                diffs.append({"path": p, "field": k, "expected": v, "observed": o.get(k)})
    return diffs


def build_fix_script(package, inv, old_uid, new_uid, new_categories):
    """Root script that re-applies owner, mode and SELinux context from the backup inventory (mapped to the current install)."""
    lines = [f"cd /data/data/{package} || exit 1"]
    for p in sorted(inv, key=lambda x: (x.count("/"), x)):
        if "'" in p or "\n" in p or "|" in p:
            raise LifecycleError("unsupported_filename", f"file name not supported by the restore script: {p[:40]!r}", 70)
        e = inv[p]
        uid, gid = map_owner(e, old_uid, new_uid)
        q = "'" + p + "'"
        lines.append(f"chown {uid}:{gid} {q}")
        lines.append(f"chmod {e['mode']} {q}")
        ctx = map_ctx(e.get("ctx"), new_categories)
        if ctx:
            lines.append(f"chcon {ctx} {q}")
    return "\n".join(lines) + "\n"


# ---- host-side helper (runs on the execution host with python3; stdlib only) ---------------------------------------
HOST_TOOL = r'''
import sys, os, json, hashlib, tarfile, zipfile, subprocess, glob, re
os.umask(0o077)      # files this helper writes (inventory.json, apk inspection output) are owner-only from creation
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
def tool(name):
    cands = glob.glob(os.environ["SDK"] + "/build-tools/*/" + name)
    return sorted(cands, key=lambda p: (("rc" not in p.split("/")[-2]), [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-]", p.split("/")[-2])]))[-1]

def badging_permissions(text):
    """(declared, implied) permission names from `aapt2 dump badging` text. aapt2 adds `uses-implied-permission` lines, and a matching
    `uses-permission` line, when a manifest has no uses-sdk (configuration and feature splits) or an old targetSdk: those names are not
    declared in the file, so they are returned apart and never mixed into the declared list."""
    implied = set(re.findall(r"uses-implied-permission: name='([^']+)'", text))
    declared = [x for x in re.findall(r"uses-permission: name='([^']+)'", text) if x not in implied]
    return declared, sorted(implied)

def apkset(d, write):
    out = {"dir": d, "files": [], "problems": []}
    files = sorted(glob.glob(os.path.join(d, "*.apk")))
    if not files:
        out["problems"].append("no .apk files in the directory"); print(json.dumps(out)); return
    aapt2, signer = tool("aapt2"), tool("apksigner")
    env = dict(os.environ)
    pkgs, digests, bases = set(), set(), 0
    for f in files:
        e = {"name": os.path.basename(f), "bytes": os.path.getsize(f), "sha256": sha256_file(f)}
        try:
            e["zip_ok"] = zipfile.ZipFile(f).testzip() is None
        except Exception as ex:
            e["zip_ok"] = False; out["problems"].append(e["name"] + ": not a readable zip (" + type(ex).__name__ + ")")
        r = subprocess.run([aapt2, "dump", "badging", f], capture_output=True, text=True)
        m = re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'", r.stdout)
        if not m:
            out["problems"].append(e["name"] + ": aapt2 could not read the package badge"); out["files"].append(e); continue
        e.update(package=m.group(1), version_code=int(m.group(2)), version_name=m.group(3))
        sp = re.search(r"split='([^']+)'", r.stdout); e["split"] = sp.group(1) if sp else None
        la = re.search(r"launchable-activity: name='([^']+)'", r.stdout); e["launchable_activity"] = la.group(1) if la else None
        e["permissions"], e["implied_permissions_not_declared"] = badging_permissions(r.stdout)
        sdk = re.search(r"targetSdkVersion:'(\d+)'", r.stdout); e["target_sdk"] = int(sdk.group(1)) if sdk else None
        s = subprocess.run([signer, "verify", "--print-certs", f], capture_output=True, text=True, env=env)
        e["signature_verified"] = s.returncode == 0
        e["signer_sha256"] = re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", s.stdout)
        if s.returncode != 0:
            out["problems"].append(e["name"] + ": apksigner verification failed")
        pkgs.add(e["package"]); digests.add(tuple(e["signer_sha256"])); bases += 0 if e["split"] else 1
        out["files"].append(e)
    if len(pkgs) != 1: out["problems"].append("files belong to different packages: " + ",".join(sorted(pkgs)))
    if bases != 1: out["problems"].append("expected exactly one base APK, found %d" % bases)
    if len(digests) > 1: out["problems"].append("files are signed by different certificates")
    if any(not e.get("zip_ok", False) for e in out["files"]): out["problems"].append("an APK failed the zip integrity test")
    base = next((e for e in out["files"] if e.get("package") and not e.get("split")), {})
    out.update(package=base.get("package"), version_code=base.get("version_code"), version_name=base.get("version_name"),
               launchable_activity=base.get("launchable_activity"), signer_sha256=base.get("signer_sha256"), ok=not out["problems"])
    if write:
        open(os.path.join(d, "apkset.json"), "w").write(json.dumps(out, indent=1))
    print(json.dumps(out))
def inventory_of(tarp, pkg):
    inv, problems = {}, []
    with tarfile.open(tarp) as t:
        for m in t:
            n = m.name
            if n.startswith("/") or ".." in n.split("/"):
                problems.append("unsafe member name: " + n); continue
            if n.rstrip("/") == pkg:
                rel = "."
            elif n.startswith(pkg + "/"):
                rel = n[len(pkg) + 1:].rstrip("/")
            else:
                problems.append("member outside the package directory: " + n); continue
            typ = "directory" if m.isdir() else "regular file" if m.isreg() else "symbolic link" if m.issym() else "other"
            sha = None
            if m.isreg():
                h = hashlib.sha256()
                f = t.extractfile(m)
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
                sha = h.hexdigest()
            inv[rel] = {"type": typ, "size": m.size if m.isreg() else None, "mode": format(m.mode & 0o7777, "o"), "uid": m.uid, "gid": m.gid, "sha256": sha}
    return inv, problems
def tarinfo(tarp, pkg, outp):
    inv, problems = inventory_of(tarp, pkg)
    json.dump({"package": pkg, "entries": inv}, open(outp, "w"), indent=1)
    print(json.dumps({"sha256": sha256_file(tarp), "bytes": os.path.getsize(tarp), "members": len(inv), "regular_files": sum(1 for e in inv.values() if e["type"] == "regular file"), "problems": problems}))
def verify(tarp, invp, sha, nbytes, pkg):
    res = {"readable": False, "sha_ok": False, "bytes_ok": False, "inventory_ok": False, "problems": []}
    try:
        inv, problems = inventory_of(tarp, pkg); res["readable"] = True; res["problems"] += problems
        res["inventory_ok"] = json.load(open(invp))["entries"] == inv
    except Exception as ex:
        res["problems"].append(type(ex).__name__ + ": " + str(ex)[:100])
    try:
        res["sha_ok"] = sha256_file(tarp) == sha; res["bytes_ok"] = os.path.getsize(tarp) == int(nbytes)
    except Exception as ex:
        res["problems"].append(type(ex).__name__)
    res["ok"] = res["readable"] and res["sha_ok"] and res["bytes_ok"] and res["inventory_ok"] and not res["problems"]
    print(json.dumps(res))
def manifest(d):
    base = os.path.join(d, "base.apk")
    out = {"dir": d, "problems": []}
    if not os.path.isfile(base):
        out["problems"].append("no base.apk in the directory"); print(json.dumps(out)); return
    out.update(name="base.apk", sha256=sha256_file(base), signer_sha256=[])
    r = subprocess.run([tool("aapt2"), "dump", "xmltree", "--file", "AndroidManifest.xml", base], capture_output=True, text=True)
    if r.returncode != 0 or "E: manifest" not in r.stdout:
        out["problems"].append("aapt2 could not read AndroidManifest.xml")
    else:
        out["xmltree"] = r.stdout[:3000000]
    print(json.dumps(out))
a = sys.argv[1:]
{"apkset": lambda: apkset(a[1], a[2] == "write"), "manifest": lambda: manifest(a[1]), "tarinfo": lambda: tarinfo(a[1], a[2], a[3]), "verify": lambda: verify(a[1], a[2], a[3], a[4], a[5])}[a[0]]()
'''

# ---- host/device scripts (templates; values are validated before substitution) ---------------------------------------
DEV = "D(){ @ADB@ -s @SER@ shell \"$1\" </dev/null 2>&1 | tr -d '\\r'; }\n"
# R runs ONE command line as root through the su form that verified uid 0 (@ROOTSH@ = `su -c sh` or `su 0 sh`): the line is fed to a root `sh` on stdin, so there is no nested su quoting and the su form is the only thing that differs.
RDEV = DEV + "R(){ printf '%s\\n' \"$1\" | @ADB@ -s @SER@ shell \"@ROOTSH@\" 2>&1 | tr -d '\\r'; }\n"

STATE_SCRIPT = RDEV + r'''
PP=$(D "pm path @PKG@")
echo "apk_paths=$(echo "$PP" | grep '^package:' | sed 's/^package://' | tr '\n' ',')"
if echo "$PP" | grep -q '^package:'; then echo installed=1; else echo installed=0; fi
DS=$(D "dumpsys package @PKG@")
echo "version_code=$(echo "$DS" | grep -m1 -o 'versionCode=[0-9]*' | cut -d= -f2)"
echo "version_name=$(echo "$DS" | grep -m1 'versionName=' | sed 's/.*versionName=//' | tr -d ' ')"
UIDV=$(echo "$DS" | grep -m1 -oE '(userId|appId)=[0-9]+' | head -1 | cut -d= -f2); [ -n "$UIDV" ] || UIDV=$(echo "$DS" | grep -m1 -o 'appId=[0-9]*' | cut -d= -f2); echo "uid=$UIDV"
echo "first_install=$(echo "$DS" | grep -m1 'firstInstallTime=' | sed 's/.*firstInstallTime=//')"
echo "last_update=$(echo "$DS" | grep -m1 'lastUpdateTime=' | sed 's/.*lastUpdateTime=//')"
echo "signatures=$(echo "$DS" | grep -m1 -o 'signatures:\[[0-9a-f,]*\]')"
echo "system=$(echo "$DS" | grep -m1 'flags=' | grep -c 'SYSTEM')"
echo "stopped=$(echo "$DS" | grep -m1 -o 'stopped=[a-z]*' | cut -d= -f2)"
echo "granted=$(echo "$DS" | sed -n '/runtime permissions:/,/^$/p' | grep 'granted=true' | sed 's/^ *//; s/:.*//' | tr '\n' ',')"
echo "foreground=$(D "dumpsys activity activities" | grep -m1 -E ' m?ResumedActivity:' | sed 's/.* u0 //; s/ .*//')"
echo "pids=$(D "pidof @PKG@" | tr '\n' ' ' | sed 's/ *$//')"
echo "sdk=$(D "getprop ro.build.version.sdk")"
echo "current_user=$(D "am get-current-user")"
ROOTUID=$(R "id -u" | tr -d '\r\n ')
echo "root_uid=$ROOTUID"
if [ "$ROOTUID" = "0" ]; then
  echo "data_dir=$(R 'test -d /data/data/@PKG@ && echo 1 || echo 0')"
  echo "keystore_entries=$(R "ls /data/misc/keystore/user_0 2>/dev/null | grep -c \"^${UIDV}_\"")"
else
  echo "data_dir=unknown"; echo "keystore_entries=unknown"
fi
'''

INVENTORY_SCRIPT = RDEV + r'''
R 'cd /data/data/@PKG@ 2>/dev/null && find . -exec stat -c "S|%F|%s|%a|%u|%g|%n" {} + </dev/null'
R 'cd /data/data/@PKG@ 2>/dev/null && find . -exec ls -dZ {} + </dev/null' | sed 's/^/Z|/; s/ /|/'
R 'cd /data/data/@PKG@ 2>/dev/null && find . -type f -exec sha256sum {} + </dev/null' | sed 's/^\([0-9a-f]*\)  /H|\1|/'
'''

# the cd guard is part of the command: if the package directory cannot be entered, nothing is removed
WIPE_SCRIPT = RDEV + "R 'cd /data/data/@PKG@ && rm -rf ./* ./.[!.]* ./..?*'\n"

PS_SCRIPT = DEV + 'D "ps -A -o PID,USER,PPID,STAT,ETIME,NAME 2>&1"\n'


def parse_ps(text):
    rows = []
    for line in (text or "").splitlines():
        parts = line.split(None, 5)
        if len(parts) == 6 and parts[0].isdigit():
            rows.append({"pid": int(parts[0]), "user": parts[1], "ppid": int(parts[2]) if parts[2].isdigit() else None, "stat": parts[3], "etime": parts[4], "name": parts[5]})
    return rows


def uid_of_user(user):
    """Android process owner name -> uid: u0_a194 is 10194 (user 0, app id 194); a bare number is the uid itself."""
    m = re.match(r"^u(\d+)_a(\d+)$", user or "")
    if m:
        return int(m.group(1)) * 100000 + 10000 + int(m.group(2))
    return int(user) if (user or "").isdigit() else None


PLATFORM_SCRIPT = DEV + r'''
echo "@@props"
for K in @PROPS@; do echo "$K=$(D "getprop $K")"; done
echo "@@pm_path"; D "pm path @PKG@"
echo "@@dumpsys_package"; D "dumpsys package @PKG@" | head -c 900000
echo "@@resumed"; D "dumpsys activity activities" | grep -E "ResumedActivity" | head -20
echo "@@pids"; D "pidof @PKG@" | tr '\n' ' '
echo
echo "@@end"
'''

NETWORK_SCRIPT = DEV + r'''
UIDN=$(D "dumpsys package @PKG@" | grep -m1 -oE '(userId|appId)=[0-9]+' | head -1 | cut -d= -f2)
PIDS0=$(D "pidof @PKG@")
echo "@@watch uid=$UIDN duration=@DUR@ interval=@INT@ host_start=$(date +%s.%N)"
END=$(( $(date +%s) + @DUR@ )); N=0
while :; do
  N=$((N+1)); B=$(date +%s.%N)
  OUT=$(@ADB@ -s @SER@ shell 'echo device_epoch=$(date +%s); for f in tcp tcp6 udp udp6; do echo "@@$f"; cat /proc/net/$f 2>&1; done; echo "@@qtaguid"; cat /proc/net/xt_qtaguid/stats 2>&1' </dev/null 2>&1 | tr -d '\r')
  A=$(date +%s.%N)
  echo "@@sample n=$N host_before=$B host_after=$A"; echo "$OUT"; echo "@@end_sample"
  [ "$(date +%s)" -ge "$END" ] && break
  sleep @INT@
done
PIDS1=$(D "pidof @PKG@")
echo "@@pids"; echo "$PIDS0 $PIDS1"
echo "@@logcat"
for P in $(echo "$PIDS0 $PIDS1" | tr ' ' '\n' | sort -u); do D "logcat -d --pid=$P -v threadtime -v epoch -t 4000"; done
echo "@@end"
'''

PULL_SCRIPT = r'''
set -o pipefail
D="$HOME/.me-runs/@RID@/lifecycle/apk"; mkdir -p "$D" || exit 90
for P in @PATHS@; do @ADB@ -s @SER@ pull "$P" "$D/" </dev/null >/dev/null 2>"$D/pull.stderr" || { echo "pull_failed=$P"; exit 91; }; done
echo "dir=$D"
for F in "$D"/*.apk; do echo "host_sha=$(sha256sum "$F" | cut -d' ' -f1)  $(basename "$F")"; done
'''

DEVICE_SHA_SCRIPT = DEV + r'''
for P in @PATHS@; do echo "device_sha=$(D "sha256sum $P" | cut -d' ' -f1)  $(basename "$P")"; done
'''

BACKUP_TAR_SCRIPT = r'''
set -o pipefail
umask 077      # a backup holds application data: the directory, the tar and the stderr file are owner-only on the execution host
D="$HOME/.me-runs/@RID@/lifecycle/backup/@TS@"; mkdir -p "$D" || exit 90
@ADB@ -s @SER@ @ROOTTAR_MODE@ "@ROOTTAR_C@" > "$D/@PKG@.tar" 2> "$D/tar.stderr" </dev/null; echo "tar_rc=$?"
echo "dir=$D"; echo "tar_stderr_bytes=$(wc -c < "$D/tar.stderr")"
'''

RESTORE_EXTRACT_SCRIPT = r'''
@ADB@ -s @SER@ shell "@ROOTTAR_X@" < "@TAR@"; echo "extract_rc=$?"
'''

APPLY_FIX_SCRIPT = r'''
@ADB@ -s @SER@ shell "@ROOTSH@" < "@FIX@"; echo "fix_rc=$?"
'''


def _keystore_loss(before, after):
    """Facts about keystore entries across a destructive operation. An unknown count is never read as 'no keys'."""
    b, a = before.get("keystore_entries_for_uid"), after.get("keystore_entries_for_uid")
    if b is None or a is None:
        return [{"item": "android_keystore_keys", "status": "unknown", "before": b, "after": a, "detail": KEYSTORE_NOTE}]
    if b > 0 and a == 0:
        return [{"item": "android_keystore_keys", "status": "lost", "observed": True, "before": b, "after": a,
                 "detail": "keystore entries for the app uid were deleted; data encrypted with them is expected to be unreadable (not tested)"}]
    return [{"item": "android_keystore_keys", "status": "no_loss_observed" if a >= b else "reduced", "before": b, "after": a, "detail": KEYSTORE_NOTE}]


# Optional capability states (one vocabulary for the CLI now and for a later UI): available_authorized, available_awaiting_authorization, unavailable, unverified.
# "available" only means technically available; every mutating operation still needs its own exact authorization token, and none of this creates root access.
def capability_report(st):
    """-> list of {capability, state, reason, requires, additional_coverage}. Reads the device state record only; changes nothing."""
    root, user = st.get("root_available"), st.get("current_user")
    rstate = st.get("root_state")
    if root is None:
        s, why = "unverified", "the root probe produced no usable result"
    elif not root and rstate in ("timeout", "unknown"):
        s, why = "unverified", f"the root probe was inconclusive ({rstate}: {st.get('root_detail')}); a grant prompt may be waiting on the device"
    elif not root and rstate == "denied":
        s, why = "unavailable", f"root was refused on the device ({st.get('root_detail')})"
    elif not root:
        s, why = "unavailable", "no root shell on this device (`su -c` and `su 0` probed); consent cannot create one"
    elif user not in (None, 0):
        s, why = "unavailable", f"current user {user} is not user 0 (/data/data)"
    else:
        s, why = "available_awaiting_authorization", "root shell on user 0 present; each operation needs its own authorization token and recovery acknowledgement"
    out = [{"capability": "data_operations", "state": s, "reason": why, "requires": ["root shell on user 0 (verified `su -c` or `su 0`)", "per-operation authorization", "recovery-limit acknowledgement for destructive operations"],
            "additional_coverage": "backup, restore, reset and clean reinstall of the app's data; does not make exploration complete"}]
    ks = st.get("keystore_status")
    out.append({"capability": "keystore_inspection", "state": "unverified" if s != "available_awaiting_authorization" or ks in (None, "unknown") else "available_awaiting_authorization",
                "reason": f"keystore status: {ks}", "requires": ["root shell (verified `su -c` or `su 0`)"], "additional_coverage": "keystore entry counts only where the legacy directory exists (Android < 12)"})
    out.append({"capability": "basic_exploration", "state": "available_awaiting_authorization", "reason": "does not depend on the optional capabilities above", "requires": ["an authorized package and device"],
                "additional_coverage": "reachable screens and actions only; not a claim of complete app coverage"})
    return out



class Ops:
    """One lifecycle operation. `scope` is a RunScope (or a test double with the same exec/_require_locked/log interface)."""

    def __init__(self, scope, serial, package, sdk, java_home=None, run_id=None, dry_run=False, sleep=time.sleep, clock=time.time, locked=True,
                 acknowledged_recovery_limits=None):
        if not SERIAL_RE.match(serial or ""):
            raise LifecycleError("usage_error", "invalid device serial")
        self.scope, self.serial, self.package = scope, serial, package
        self.sdk = sdk
        self.adb = f"{sdk}/platform-tools/adb"
        self.java_home = java_home
        self.run_id = run_id or scope.run_id
        if not RUN_ID_RE.match(self.run_id or ""):
            raise LifecycleError("usage_error", "invalid run id")
        self.dry_run, self._sleep, self._clock, self.locked = dry_run, sleep, clock, locked
        self.steps, self.checks = [], []
        self.ack = acknowledged_recovery_limits
        self.activity = None

    def _require_ack(self, ack_op):
        if not self.dry_run:                                              # library-level guard in addition to the CLI check
            check_recovery_acknowledgment(ack_op, self.package, self.ack)

    READ_RETRIES = 4                                                     # read-only steps only; backoff 4, 8, 16, 30 s

    # ---- plumbing ---------------------------------------------------------------------------------------------
    def _fill(self, template, **kw):
        if re.search(r"@ROOT[A-Z_]*@", template) and "ROOTSH" not in kw:
            kw.update(self._root_fill())                                   # fails closed: no verified su form, no root command
        return fill(template, ADB=self.adb, SER=self.serial, PKG=self.package, RID=self.run_id, **kw)

    # ---- root (the su form is verified by the shared bounded probe; never assumed) ---------------------------------------
    class _StepHost:
        """Lets the shared probe run its read-only device commands as recorded lifecycle steps."""
        def __init__(self, ops):
            self.ops = ops

        def exec(self, command, timeout_s):
            return self.ops._exec("root_probe", command, int(timeout_s))

    def root(self):
        """Bounded, read-only root probe (`su -c id`, then `su 0 id`; states ok / denied / unavailable / timeout / unknown). Probed on every call; the verified form is used by every root command of this operation."""
        self._rdev = NP.DeviceShell(Ops._StepHost(self), self.adb, self.serial)
        self._rs = NP.root_status(self._rdev)
        return self._rs

    def _root_fill(self):
        rs = getattr(self, "_rs", None)
        if not rs or rs.get("state") != "ok":
            raise LifecycleError("root_unavailable", "a root command was requested without a verified root shell: nothing was changed", 70,
                                 {"root_state": (rs or {}).get("state", "not probed"), "capability": "data_operations", "capability_state": "unavailable"})
        if not PACKAGE_RE.match(self.package or ""):
            raise LifecycleError("usage_error", "invalid package name")
        return {"ROOTSH": NP.root_script_command(self._rdev), "ROOTTAR_C": NP.root_argv(self._rdev, f"tar -cf - -C /data/data {self.package}"),
                "ROOTTAR_X": NP.root_argv(self._rdev, "tar -xf - -C /data/data"),
                # measured on an Android 14 emulator with Magisk: `adb exec-out su -c ...` allocates a pty and corrupts binary output (carriage returns added); `adb shell su -c ...` is byte-exact. `su 0` keeps the exec-out path it was validated with.
                "ROOTTAR_MODE": "exec-out" if (self._rs.get("form") == "su 0") else "shell"}

    TRANSIENT = ("timeout", "ssh_disconnect", "remote_timeout_ambiguous")

    def _exec(self, step, script, timeout, mutating=False, retries=None):
        """Run one host step. Read-only (idempotent) steps are retried a bounded number of times when the link drops; mutating steps and
        steps that append to files are never retried: a repeated mutation could change the device twice."""
        if mutating and self.locked:
            self.scope._require_locked(self.serial)                      # identity binding: the lock protects exactly this device
        if len(script.encode()) > MAX_CMD:
            raise LifecycleError("internal_error", f"step {step}: script too large")
        if mutating and self.dry_run:
            self.steps.append({"step": step, "mutating": True, "dry_run": True, "status": "skipped"})
            return {"status": "ok", "stdout": "", "stderr": "", "exit_code": 0, "dry_run": True}
        retries = (0 if mutating else self.READ_RETRIES) if retries is None else retries
        guard = getattr(self, "guard", None)
        att = guard.before_dispatch(step) if (mutating and guard) else None      # refuses BEFORE anything is sent; the intent is durable before the host command
        attempt = 0
        while True:
            t0 = self._clock()
            try:
                r = self.scope.exec(f": ME_STEP={step}\n" + script, timeout)
            except BaseException as e_:                                   # SIGINT/SIGTERM (Cancelled) or anything else mid-step
                if att:
                    att.unknown(f"interrupted during dispatch: {e_.__class__.__name__}")
                self.steps.append({"step": step, "mutating": mutating, "status": "interrupted", "outcome": "unknown",
                                   "note": "interrupted while this step ran; whether it took effect is unknown - read the device state"})
                raise
            if att:
                guard.settle(att, r)
            entry = {"step": step, "mutating": mutating, "status": r["status"], "exit_code": r["exit_code"], "seconds": round(self._clock() - t0, 2)}
            if attempt:
                entry["retry"] = attempt
            self.steps.append(entry)
            if r["status"] in self.TRANSIENT and attempt < retries:
                attempt += 1
                self._sleep(min(30, 4 * 2 ** (attempt - 1)))
                continue
            break
        if r["status"] in ("timeout", "ssh_disconnect", "cancelled", "spawn_error", "remote_timeout_ambiguous"):
            extra = {"stderr": r["stderr"][-200:]}
            if att:
                extra["delivery"] = (guard.ledger.keys.get(guard.last_key) or {}).get("status")
                extra["meaning"] = "the step is not repeated automatically; read the state, and see --authorize-replay for the owner's exception"
            raise LifecycleError("runner_unavailable", f"step {step}: host command ended with status {r['status']}", 69, extra)
        return r

    def _check(self, name, expected, observed, ok=None):
        ok = (expected == observed) if ok is None else bool(ok)
        self.checks.append({"check": name, "expected": expected, "observed": observed, "ok": ok})
        return ok

    def verified(self):
        return all(c["ok"] for c in self.checks)

    # ---- reading state ------------------------------------------------------------------------------------------
    def state(self):
        rs = self.root()
        r = self._exec("state", self._fill(STATE_SCRIPT, **({} if rs["state"] == "ok" else {"ROOTSH": "exit 1"})), 90)       # without a verified form the root lines run `exit 1` and the guard below sees no uid 0
        st = parse_state(parse_kv(r["stdout"]))
        st.update(root_state=rs["state"], root_form=rs.get("form"), root_detail=rs.get("detail"))
        if rs["state"] != "ok":
            st["root_available"] = False
        return st

    def inventory(self, step="inventory"):
        r = self._exec(step, self._fill(INVENTORY_SCRIPT), 90)
        return parse_inventory(r["stdout"])

    def require_installed(self, st):
        if not st["installed"]:
            raise LifecycleError("not_installed", f"{self.package} is not installed on {self.serial}; nothing was changed", 64, {"serial": self.serial})
        check_package_allowed(self.package, st["system"])

    def _poll(self, fn, timeout=15, interval=1.0):
        t0 = self._clock()
        while True:
            v = fn()
            if v[0] or self._clock() - t0 >= timeout:
                return v
            self._sleep(interval)

    # ---- APK inspection ---------------------------------------------------------------------------------------------
    def _helper(self, step, args, timeout=120):
        script = f"SDK={shlex.quote(self.sdk)}; export SDK" + (f"; JAVA_HOME={shlex.quote(self.java_home)}; export JAVA_HOME" if self.java_home else "") + \
                 "\npython3 - " + " ".join(shlex.quote(a) for a in args) + " <<'PYEOF'\n" + HOST_TOOL + "\nPYEOF\n"
        r = self._exec(step, script, timeout)
        try:
            return json.loads(r["stdout"].strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise LifecycleError("helper_failed", f"host helper {args[0]} returned no result", 70, {"stderr": r["stderr"][-300:]})

    def apk_info(self, apk_set=None, from_installed=False):
        out = {}
        if from_installed:
            st = self.state()
            self.require_installed(st)
            paths = st["apk_paths"]
            if not paths or any(not INSTALLED_APK_RE.match(p) or ".." in p.split("/") for p in paths):
                raise LifecycleError("apk_path_unexpected", "installed APK paths are missing or unexpected", 70)
            r = self._exec("apk_pull", self._fill(PULL_SCRIPT, PATHS=" ".join(shlex.quote(p) for p in paths)), 180)
            kv = parse_kv(r["stdout"])
            if "dir" not in kv or r["exit_code"] != 0:
                raise LifecycleError("apk_pull_failed", "could not copy the installed APK(s) to the run-owned host directory", 70, {"stdout": r["stdout"][-200:], "stderr": r["stderr"][-200:]})
            apk_set = kv["dir"]
            host_sha = {l.split("  ")[1]: l.split("=", 1)[1].split("  ")[0] for l in r["stdout"].splitlines() if l.startswith("host_sha=")}
            d = self._exec("apk_device_sha", self._fill(DEVICE_SHA_SCRIPT, PATHS=" ".join(shlex.quote(p) for p in paths)), 60)
            dev_sha = {l.split("  ")[1]: l.split("=", 1)[1].split("  ")[0] for l in d["stdout"].splitlines() if l.startswith("device_sha=")}
            self._check("copy_integrity(device sha256 == host sha256)", dev_sha, host_sha, dev_sha == host_sha and bool(host_sha))
            out["installed_state"] = st
        if not host_path_ok(apk_set):
            raise LifecycleError("usage_error", "--apk-set must be an absolute run-owned host path under .me-runs/me-*/", 64)
        info = self._helper("apk_inspect", ["apkset", apk_set, "write"])
        out["apk_set_dir"] = apk_set
        out["apk_set"] = info
        self._check("apk_set_valid(zip integrity, one base, one signer, signatures verify)", True, info.get("ok"), info.get("ok"))
        self._check("apk_package_matches_requested", self.package, info.get("package"))
        if from_installed:
            st = out["installed_state"]
            self._check("apk_version_matches_installed", st["version_code"], info.get("version_code"))
            self._check("split_count_matches_pm_path", len(st["apk_paths"]), len(info.get("files", [])))
        return out

    def platform(self):
        """Read-only platform inventory (`me.platform/1`): device properties, the device's package record, the resumed activity, the process state and the
        manifest of the installed APK (the same read-only copy `apk-info --from-installed` makes into the run-owned host directory)."""
        import me_platform as P
        r = self._exec("platform_collect", self._fill(PLATFORM_SCRIPT, PROPS=" ".join(P.PROP_KEYS)), 120)
        sections = P.parse_sections(r["stdout"])
        self._check("platform_collect_complete(end marker present)", True, "end" in sections, "end" in sections)
        info = self.apk_info(None, True)
        mf = self._helper("manifest", ["manifest", info["apk_set_dir"]])
        if mf.get("problems"):
            raise LifecycleError("manifest_unreadable", "; ".join(mf["problems"]), 70)
        base = next((f for f in info["apk_set"].get("files", []) if not f.get("split")), {})
        apk = {"sha256": mf.get("sha256"), "name": mf.get("name"), "signer_sha256": base.get("signer_sha256")}
        inv = P.build_inventory(self.package, self.serial, sections, mf.get("xmltree"), apk, time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        return {"inventory": inv, "summary": P.summarize(inv), "apk_set_dir": info["apk_set_dir"]}

    def network_watch(self, duration, interval, label=None, year=None):
        """Read-only passive observation of the app's network use for a bounded window: the uid's kernel socket tables and traffic counters sampled at an interval
        (host and device clock read together) plus the app processes' logcat. It generates no traffic, changes no device setting and installs nothing."""
        import me_network as N
        if not (5 <= duration <= N.MAX_DURATION) or not (1 <= interval <= N.MAX_INTERVAL) or interval > duration:
            raise LifecycleError("usage_error", f"--duration must be 5 to {N.MAX_DURATION} s and --interval 1 to {N.MAX_INTERVAL} s (not above the duration)", 64)
        r = self._exec("network_watch", self._fill(NETWORK_SCRIPT, DUR=int(duration), INT=int(interval)), int(duration) + 120, retries=0)
        raw = r["stdout"]
        sink = getattr(self, "sink", None)
        if sink is not None:
            sink.write_bytes("network/watch-raw.txt", raw.encode("utf-8", "replace"))
        rec = N.build_from_watch(raw, label or "watch", self.package, year=year, collected_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        self._check("network_watch_complete(end marker present)", True, "@@end" in raw, "@@end" in raw)
        problems = N.validate(rec)
        self._check("network_record_consistent", [], problems, not problems)
        return {"artifact": {"path": "network/network.json", "data": rec},
                "summary": {"events": rec["summary"]["events"], "by_kind": rec["summary"]["by_kind"], "destinations": sorted(rec["summary"]["destinations"]), "sources": rec["source_status"],
                            "clock": rec["clock"], "samples": rec["observation"].get("sample_count"), "limitations": rec["limitations"][len(N.BASE_LIMITATIONS):]}}

    # ---- launch / stop / restart -----------------------------------------------------------------------------------
    def _resolve_component(self):
        """An explicit `activity` (operator-supplied, e.g. for an app with several or no launcher activity) is used as given after a format check; otherwise the
        launcher activity is resolved. Several launcher activities are reported, not silently picked."""
        if self.activity:
            a = self.activity if "/" in self.activity else f"{self.package}/{self.activity}"
            if not COMPONENT_RE.match(a) or not a.startswith(self.package + "/"):
                raise LifecycleError("usage_error", "--activity must be a class name of the authorized package (or <package>/<class>)")
            return a
        r = self._exec("resolve_activity", self._fill(DEV + 'D "cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER @PKG@" | grep "/"\n'), 40)
        comps = sorted({l.strip() for l in r["stdout"].splitlines() if COMPONENT_RE.match(l.strip()) and l.strip().startswith(self.package + "/")})
        if not comps:                                                      # older Android: no query-activities
            r = self._exec("resolve_activity_legacy", self._fill(DEV + 'D "cmd package resolve-activity --brief -c android.intent.category.LAUNCHER @PKG@" | grep "/" | tail -1\n'), 40)
            comps = [l.strip() for l in r["stdout"].splitlines() if COMPONENT_RE.match(l.strip()) and l.strip().startswith(self.package + "/")][-1:]
        if not comps:
            raise LifecycleError("launcher_activity_unresolved", f"could not resolve a launcher activity for {self.package}; pass --activity", 70)
        if len(comps) > 1:
            self.steps.append({"step": "launcher_activities_found", "components": comps, "used": comps[0]})
        return comps[0]

    # Launch outcomes (the result field `launch_outcome`):
    #   launched_foreground      the target's activity is in front and its process runs
    #   launched_prompt_pending  the target's process runs and a system permission prompt that the target itself launched is in front; the prompt is left as it is
    #   unverified               the evidence does not establish a launch (unreadable foreground, an unrelated window or another package's prompt in front, a process without a window)
    #   failed                   `am start` reported an error, or no process exists after the wait (raised as launch_failed, exit 70)
    GRANT_RECORD_SCRIPT = DEV + r'''
echo "@@grant"; D "dumpsys activity activities" | grep -A40 -E "ActivityRecord\{.*GrantPermissionsActivity" | grep -E "ActivityRecord\{|launchedFromPackage" | head -30
echo "@@end"
'''

    def _launch_classify(self, st):
        """-> (outcome, detail dict). Reads one extra record only when a permission screen is in front, to learn which package launched it."""
        fg, pids = st.get("foreground"), st.get("pids") or []
        if not fg:
            return "unverified", {"reason": "the foreground activity could not be read", "foreground": None}
        if fg.startswith(self.package + "/"):
            return ("launched_foreground", {"foreground": fg}) if pids else ("unverified", {"reason": "the target is in front but no process id was read", "foreground": fg})
        import me_permissions as Pm, me_platform as P
        pkg = fg.split("/")[0]
        if pkg in Pm.PERMISSION_PACKAGES and "GrantPermissionsActivity" in fg:
            r = self._exec("launch_grant_record", self._fill(self.GRANT_RECORD_SCRIPT), 60)
            who = Pm.parse_grant_records("", (P.parse_sections(r["stdout"]).get("grant") or ""))["launched_from"]
            if who == [self.package] and pids:
                return "launched_prompt_pending", {"foreground": fg, "prompt_requested_by": who, "note": "a permission prompt launched by the target is in front; it was not answered"}
            if who and who != [self.package]:
                return "unverified", {"reason": f"a permission prompt of {who} is in front, not of the target", "foreground": fg, "prompt_requested_by": who}
            return "unverified", {"reason": "a permission prompt is in front but its requesting package could not be established" if not who else "the prompt is the target's but no process id was read", "foreground": fg, "prompt_requested_by": who}
        return "unverified", {"reason": f"another window ({pkg}) is in front; nothing shows that it belongs to the target", "foreground": fg, "process_running": bool(pids)}

    def launch(self):
        comp = self._resolve_component()
        r = self._exec("am_start", self._fill(DEV + f'D "am start -W -n {comp}"\n'), 60, mutating=True)
        if self.dry_run:
            return {"component": comp, "dry_run": True}
        out = (r.get("stdout") or "")
        if re.search(r"^Error|Exception|does not exist|Error type", out, re.M):
            raise LifecycleError("launch_failed", f"am start reported an error: {out.strip()[:200]}", 70, {"launch_outcome": "failed", "am_start_output": out.strip()[-300:]})
        ok, st = self._poll(lambda: (lambda s: (self._launch_classify(s)[0] in ("launched_foreground", "launched_prompt_pending"), s))(self.state()), 20)
        outcome, detail = self._launch_classify(st)
        if outcome == "unverified" and detail.get("process_running") is False:                # an unrelated window in front and no process of the target: the launch did not happen
            raise LifecycleError("launch_failed", "no process of the target exists after the launch and another window is in front", 70, {"launch_outcome": "failed", "foreground": st["foreground"]})
        if outcome == "launched_foreground":
            self._check("foreground_is_package", self.package, (st["foreground"] or "").split("/")[0])
        elif outcome == "launched_prompt_pending":
            self._check("target_prompt_pending(permission prompt launched by the target is in front)", True, True)
        else:
            self._check("launch_verified", "launched_foreground or launched_prompt_pending", f"{outcome}: {detail.get('reason')}")
        self._check("process_running", True, bool(st["pids"]))
        return {"component": comp, "state": st, "launch_outcome": outcome, "launch_detail": detail}

    def stop(self):
        before = self.state()
        g = getattr(self, "guard", None)
        if g and not self.dry_run and not before["pids"] and g.unresolved("force_stop"):
            # a read-only observation, kept apart from mutation: an earlier force-stop of unknown delivery exists and the app is already not running. Nothing is sent. The observation does not say
            # whether that earlier attempt, an earlier stop of the app, or something else caused it.
            self._check("no_process", [], before["pids"])
            self._check("not_foreground", True, not (before["foreground"] or "").startswith(self.package + "/"))
            return {"pids_before": [], "state": before, "dispatch": "none: the desired state was already observed (read-only)", "earlier_unresolved": g.unresolved("force_stop"),
                    "cause_established": False, "note": "the state is the desired one; which earlier attempt, if any, caused it is not established; the earlier record stays unknown_delivery"}
        self._exec("force_stop", self._fill(DEV + 'D "am force-stop @PKG@"\n'), 40, mutating=True)
        if self.dry_run:
            return {"pids_before": before["pids"], "dry_run": True}
        t0, hist = self._clock(), []

        def probe():
            s = self.state()
            hist.append({"t_s": round(self._clock() - t0, 2), "pids": s["pids"], "stopped_flag": s.get("stopped"), "foreground": s.get("foreground")})
            return (not s["pids"], s)
        ok, st = self._poll(probe, 15)
        resid, remaining = None, st["pids"]
        if st["pids"]:
            # pidof matches by process NAME only: say whose process remains (read-only `ps`), so an unrelated name match is not mistaken for a surviving target process and a real survivor is identified
            r = self._exec("process_identity", self._fill(PS_SCRIPT), 30)
            rows = [x for x in parse_ps(r.get("stdout") or "") if x["pid"] in st["pids"]]
            uid = st.get("uid")
            owned = [x for x in rows if uid is not None and uid_of_user(x["user"]) == uid]
            cls = "identity_unavailable" if not rows or uid is None else ("target_uid_process_present_after_force_stop" if len(owned) == len(rows) else ("other_uid_name_match_only" if not owned else "mixed"))
            resid = {"pids": st["pids"], "processes": rows, "target_uid": uid, "classification": cls, "pids_before_force_stop": before["pids"], "new_pid_after_force_stop": bool(set(st["pids"]) - set(before["pids"])),
                     "meaning": "a process whose name equals the package, observed after the force-stop; its owner is checked against the package uid; it does not say why it started"}
            if cls in ("other_uid_name_match_only",):
                remaining = []                                     # not the target's process: not counted against the stop
            elif cls == "mixed":
                remaining = [x["pid"] for x in owned]
        self._check("no_process", [], remaining)
        self._check("not_foreground", True, not (st["foreground"] or "").startswith(self.package + "/"))
        return {"pids_before": before["pids"], "state": st, "poll_history": hist, "residual_process": resid}

    def stop_for_data_operation(self):
        """Stop the app before an operation whose result depends on it being stopped (backup copy, restore, reset, reinstall). A stop that did not verify refuses the operation BEFORE any data step: the failed check was
        previously recorded but the operation went on. (restart keeps its own flow: it launches next and checks for a new process.)"""
        res = self.stop()
        if not self.dry_run and any(c["check"] == "no_process" and not c["ok"] for c in self.checks):
            raise LifecycleError("stop_not_verified", "the application is not verified stopped after the force-stop (a process of the target remains); the data operation was not started", 70,
                                 {"residual_process": (res or {}).get("residual_process"), "operation": "no data step ran"})
        return res

    def restart(self):
        before = self.state()
        stopped = self.stop()
        started = self.launch()
        if not self.dry_run:
            self._check("new_process(pid differs from before)", True, bool(started["state"]["pids"]) and started["state"]["pids"] != before["pids"])
        return {"pids_before": before["pids"], "stop": stopped, "launch": started}

    # ---- backup / restore --------------------------------------------------------------------------------------------
    def _write_host_text(self, step, path, text):
        raw = base64.b64encode(text.encode()).decode()
        for i in range(0, len(raw), 40000):
            op = ">" if i == 0 else ">>"
            self._exec(f"{step}_{i // 40000}", f"umask 077; printf %s {shlex.quote(raw[i:i + 40000])} | base64 -d {op} {shlex.quote(path)}", 60, mutating=False, retries=0)      # backup metadata and the restore fix script are owner-only from the first byte

    def require_data_access(self, st, what):
        """Data operations need a root shell on user 0. Missing evidence is a refusal with its own reason, never 'no data' and never a pass; nothing has been changed yet."""
        if not st.get("root_available"):
            raise LifecycleError("root_unavailable", f"{what} needs a root shell on the device (`su -c` or `su 0`, probed); this device did not provide a verified one (root: {st.get('root_state') or 'unavailable'}), so the app's data directory could not be read: nothing was changed", 70,
                                 {"root_available": False, "supported": "emulators, userdebug images and rooted devices where `su -c id` or `su 0 id` reports uid=0", "root_state": st.get("root_state"), "capability": "data_operations", "capability_state": "unavailable", "basic_exploration": "unaffected"})
        if st.get("current_user") not in (None, 0):
            raise LifecycleError("unsupported_user", f"{what} works on user 0 (/data/data); the current user is {st.get('current_user')}: nothing was changed", 70, {"current_user": st.get("current_user"), "capability": "data_operations", "capability_state": "unavailable", "basic_exploration": "unaffected"})

    def backup(self, label="backup"):
        st = self.state()
        self.require_installed(st)
        self.require_data_access(st, "backup")
        if not st["data_dir_present"]:
            raise LifecycleError("no_data_dir", "the app has no data directory to back up", 70)
        self.stop_for_data_operation()                                    # a consistent copy needs a stopped app
        before = self.inventory("inventory_before_backup")
        ts = time.strftime("%Y%m%dT%H%M%S", time.localtime(self._clock())) + f"-{label}"
        r = self._exec("backup_tar", self._fill(BACKUP_TAR_SCRIPT, TS=ts), 180, mutating=True)
        kv = parse_kv(r["stdout"])
        d = kv.get("dir")
        if self.dry_run:
            return {"dry_run": True}
        if not d or not host_path_ok(d + "/x"):
            raise LifecycleError("backup_failed", "backup directory not created", 70)
        tarp, invp, mp = f"{d}/{self.package}.tar", f"{d}/inventory.json", f"{d}/backup.json"
        info = self._helper("backup_tarinfo", ["tarinfo", tarp, self.package, invp])
        after = self.inventory("inventory_after_backup")
        tar_inv = json.loads(self._exec("backup_read_inventory", f"cat {shlex.quote(invp)}", 60)["stdout"])["entries"]
        self._check("tar_command_exit_zero", "0", kv.get("tar_rc"))
        self._check("tar_readable_without_problems", [], info.get("problems"))
        self._check("data_unchanged_while_copying(device inventory before == after)", inventory_digest(before), inventory_digest(after))
        diffs = compare_inventories(before, {p: dict(e, ctx=(before.get(p) or {}).get("ctx")) for p, e in tar_inv.items()}, check_ctx=False)
        self._check("backup_matches_device_data(paths, types, sizes, modes, owners, sha256)", [], diffs[:10], not diffs)
        manifest = {
            "schema": "me.backup/1", "package": self.package, "serial": self.serial, "label": label, "run_id": self.run_id,
            "created_epoch": int(self._clock()), "created_iso": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(self._clock())),
            "app": {"version_code": st["version_code"], "version_name": st["version_name"], "uid": st["uid"], "signatures": st["signatures"], "granted_permissions": st["granted_permissions"],
                    "keystore_entries_for_uid": st["keystore_entries_for_uid"], "keystore_status": st["keystore_status"], "keystore_note": KEYSTORE_NOTE},
            "tar": tarp, "tar_sha256": info["sha256"], "tar_bytes": info["bytes"], "members": info["members"], "regular_files": info["regular_files"],
            "inventory_file": invp, "inventory_digest": inventory_digest(before), "device_contexts": {p: e.get("ctx") for p, e in before.items()},
            "method": "root tar -cf - -C /data/data <package> (su form verified by the bounded probe) streamed by adb exec-out to the run-owned host directory",
            "covers": ["everything under /data/data/<package> (databases, shared_prefs, files, cache, code_cache) with names, sizes, modes, numeric owner ids and sha256 per file",
                       "SELinux contexts are recorded in this manifest (tar does not store them)"],
            "coverage": BACKUP_COVERAGE,
            "cannot_preserve": ["Android Keystore keys (for example the AndroidX master key behind EncryptedSharedPreferences): they live outside the app data directory and are deleted when data is cleared or the app is uninstalled, so restored encrypted files may be unreadable by the app",
                                "runtime permission grants and app-ops (recorded, not restored)", "the app's uid after an uninstall/reinstall (ownership is re-mapped on restore)",
                                "device-protected storage under /data/user_de (not covered by the /data/data backup; a data clear removes it and the app recreates it), running process state, notifications, accounts, external-storage data outside /data/data"],
            "restore_method": "me.py restore --backup <this file>: snapshot current data, force-stop, replace the data directory contents from the tar, re-apply owner/mode/SELinux context mapped to the current uid, verify against inventory.json",
            "note": "a checksum proves the archive is unchanged and readable; it does not prove a restore works. Restoration is verified separately against the inventory."}
        self._write_host_text("backup_manifest", mp, json.dumps(manifest, indent=1))
        v = self._helper("backup_verify", ["verify", tarp, invp, info["sha256"], str(info["bytes"]), self.package])
        self._check("backup_verified_after_write(readable, sha256, size, inventory re-derived from the tar)", True, v.get("ok"), v.get("ok"))
        return {"coverage": BACKUP_COVERAGE, "manifest": mp, "dir": d, "tar": tarp, "tar_sha256": info["sha256"], "tar_bytes": info["bytes"], "members": info["members"], "regular_files": info["regular_files"],
                "inventory_digest": manifest["inventory_digest"], "entries": sorted(before)}

    def load_backup(self, manifest_path):
        if not host_path_ok(manifest_path) or not manifest_path.endswith("/backup.json"):
            raise LifecycleError("usage_error", "--backup must be the backup.json of a run-owned backup directory (.me-runs/me-*/lifecycle/backup/*/backup.json)", 64)
        r = self._exec("backup_load", f"cat {shlex.quote(manifest_path)}", 30)
        try:
            m = json.loads(r["stdout"])
        except ValueError:
            raise LifecycleError("backup_unreadable", "backup manifest is missing or not valid JSON", 64)
        if m.get("schema") != "me.backup/1" or m.get("package") != self.package or m.get("serial") != self.serial:
            raise LifecycleError("backup_mismatch", "backup is for a different package, device or schema", 64)
        d = os.path.dirname(manifest_path)
        if m.get("tar") != f"{d}/{self.package}.tar" or m.get("inventory_file") != f"{d}/inventory.json":
            raise LifecycleError("backup_mismatch", "backup manifest paths do not match its directory", 64)
        v = self._helper("backup_reverify", ["verify", m["tar"], m["inventory_file"], m["tar_sha256"], str(m["tar_bytes"]), self.package])
        if not v.get("ok"):
            raise LifecycleError("backup_unverified", "the backup failed verification (unreadable, checksum, size or inventory mismatch)", 64, {"verify": v})
        inv = json.loads(self._exec("backup_load_inventory", f"cat {shlex.quote(m['inventory_file'])}", 60)["stdout"])["entries"]
        for p, e in inv.items():
            e["ctx"] = (m.get("device_contexts") or {}).get(p)
        if inventory_digest(inv) != m["inventory_digest"]:
            raise LifecycleError("backup_unverified", "inventory digest does not match the manifest", 64)
        return m, inv

    def require_backup_matches_current(self, m, inv, step):
        cur = self.inventory(step)
        if inventory_digest(cur) != m["inventory_digest"]:
            raise LifecycleError("backup_stale", "the app data changed since this backup was made; take a fresh backup (nothing was changed)", 64,
                                 {"differences": compare_inventories(inv, cur, check_ctx=False)[:10]})
        return cur

    def _apply_restore(self, m, inv, step):
        st = self.state()
        new_uid = st["uid"]
        old_uid = m["app"]["uid"]
        cur = self.inventory(f"{step}_pre_inventory")
        root = cur.get(".") or {}
        new_cat = categories_of(root.get("ctx")) or categories_of(m["device_contexts"].get("."))
        self._exec(f"{step}_wipe", self._fill(WIPE_SCRIPT), 60, mutating=True)
        r = self._exec(f"{step}_extract", self._fill(RESTORE_EXTRACT_SCRIPT, TAR=m["tar"]), 120, mutating=True)
        rc = parse_kv(r["stdout"]).get("extract_rc")
        d = os.path.dirname(m["tar"])
        fix = build_fix_script(self.package, inv, old_uid, new_uid, new_cat)
        self._write_host_text(f"{step}_fix_upload", f"{d}/restore-fix-{self.run_id}.sh", fix)
        r2 = self._exec(f"{step}_apply_fix", self._fill(APPLY_FIX_SCRIPT, FIX=f"{d}/restore-fix-{self.run_id}.sh"), 120, mutating=True)
        frc = parse_kv(r2["stdout"]).get("fix_rc")
        return old_uid, new_uid, new_cat, rc, frc

    def restore(self, manifest_path):
        m, inv = self.load_backup(manifest_path)
        st = self.state()
        self.require_installed(st)
        self.require_data_access(st, "restore")
        snapshot = None
        if st["data_dir_present"]:
            snapshot = self.backup("pre-restore")                         # never replace data that is not itself backed up
        self.stop_for_data_operation()
        if self.dry_run:
            return {"dry_run": True, "snapshot": snapshot}
        old_uid, new_uid, new_cat, rc, frc = self._apply_restore(m, inv, "restore")
        after = self.inventory("restore_post_inventory")
        diffs = compare_inventories(inv, after, old_uid, new_uid, new_cat)
        self._check("tar_extract_exit_zero", "0", rc)
        self._check("ownership_mode_context_script_exit_zero", "0", frc)
        self._check("restored_data_matches_backup(paths, types, sizes, modes, mapped owners, mapped SELinux contexts, sha256)", [], diffs[:20], not diffs)
        now_state = self.state()
        res = {"backup": manifest_path, "pre_restore_snapshot": snapshot, "uid_before_backup": old_uid, "uid_now": new_uid, "categories_applied": new_cat,
               "differences": diffs, "restored_files": len(after), "keystore_status_now": now_state["keystore_status"]}
        res.update(restoration_report(diffs, m, now_state))
        return res

    def compare_with_backup(self, manifest_path):
        """Read-only comparison of the files in /data/data with a verified backup. It reports a COMPARISON (match / different / unverified),
        never a restoration: no restore happened, and a comparison says nothing about whether the application works with the files."""
        m, inv = self.load_backup(manifest_path)
        st = self.state()
        base = {"backup": manifest_path, "uid_backup": m["app"]["uid"], "uid_now": st["uid"], "backup_inventory_digest": m["inventory_digest"],
                "application_state": {"assessed": False, "note": "a file comparison does not test whether the application works with the files"}}

        def result(outcome, basis, diffs=None, reason=None, cur=None):
            fc = {"outcome": outcome, "basis": basis, "difference_count": None if diffs is None else len(diffs)}
            if reason:
                fc["reason"] = reason
            return dict(base, file_comparison=fc, differences=(diffs or [])[:20], current_inventory_digest=inventory_digest(cur) if cur else None,
                        observations_since_backup=[x for x in restoration_report([], m, st)["irreversible_losses"] if x["item"] != "uid"])
        if not st["installed"]:
            return result("unverified", "the files could not be read", reason="the app is not installed, so there is no data directory to compare")
        if st["data_dir_present"] is None:
            return result("unverified", "the files could not be read", reason="no verified root shell or not user 0: the data directory could not be read, which is not the same as it being absent")
        if not st["data_dir_present"]:
            diffs = [{"path": ".", "field": "presence", "expected": "present", "observed": "missing"}]
            return result("different", "the data directory is absent; the backup has files", diffs)
        try:
            cur = self.inventory("status_compare_inventory")
        except LifecycleError as e:
            return result("unverified", "the files could not be read", reason=f"the current inventory could not be parsed ({e.code})")
        if "." not in cur:
            return result("unverified", "the files could not be read", reason="the data directory exists but its inventory came back empty (read failure)")
        root = cur["."]
        diffs = compare_inventories(inv, cur, m["app"]["uid"], st["uid"], categories_of(root.get("ctx")) or categories_of((m.get("device_contexts") or {}).get(".")))
        return result("match" if not diffs else "different", "inventory comparison against the verified backup (paths, types, sizes, modes, mapped owners, mapped contexts, sha256)", diffs, cur=cur)

    # ---- reset (clear data) ----------------------------------------------------------------------------------------
    def reset(self, manifest_path):
        self._require_ack("reset")
        m, inv = self.load_backup(manifest_path)
        st = self.state()
        self.require_installed(st)
        self.require_data_access(st, "reset")
        self.stop_for_data_operation()
        cur = self.require_backup_matches_current(m, inv, "reset_pre_inventory")
        r = self._exec("pm_clear", self._fill(DEV + 'D "pm clear @PKG@"\n'), 60, mutating=True)
        if self.dry_run:
            return {"dry_run": True}
        after_state = self.state()
        after = self.inventory("reset_post_inventory")
        orig_files = [p for p, e in inv.items() if e["type"] == "regular file"]
        self._check("pm_clear_reported_success", "Success", r["stdout"].strip().splitlines()[-1] if r["stdout"].strip() else "")
        self._check("original_data_files_gone", [], [p for p in orig_files if p in after])
        self._check("app_still_installed_same_version", st["version_code"], after_state["version_code"])
        self._check("app_not_running", [], after_state["pids"])
        return {"pre_inventory_files": len(cur), "post_inventory_files": len(after), "post_state": after_state, "backup": manifest_path,
                "keystore_entries_before": st["keystore_entries_for_uid"], "keystore_entries_after": after_state["keystore_entries_for_uid"],
                "keystore_status_before": st["keystore_status"], "keystore_status_after": after_state["keystore_status"],
                "irreversible_losses_observed": _keystore_loss(st, after_state), "recovery_limits_acknowledged": self.ack, "recovery_limits": RECOVERY_LIMITS_TEXT, "coverage": BACKUP_COVERAGE}

    # ---- install / reinstall ---------------------------------------------------------------------------------------
    def _load_apk_set(self, apk_set):
        if not host_path_ok(apk_set):
            raise LifecycleError("usage_error", "--apk-set must be an absolute run-owned host path under .me-runs/me-*/", 64)
        info = self._helper("apk_inspect", ["apkset", apk_set, "check"])
        if not info.get("ok"):
            raise LifecycleError("apk_set_invalid", "the APK set failed validation: " + "; ".join(info.get("problems", []))[:200], 64, {"apk_set": info})
        if info.get("package") != self.package:
            raise LifecycleError("package_mismatch", f"the APK set is for {info.get('package')!r}, not the requested {self.package!r}; nothing was changed", 64)
        for f in info["files"]:
            if not APK_NAME_RE.match(f["name"]):
                raise LifecycleError("apk_set_invalid", f"unsafe APK file name {f['name']!r}", 64)
        return info

    def _installed_hashes(self, st):
        r = self._exec("installed_apk_sha", self._fill(DEVICE_SHA_SCRIPT, PATHS=" ".join(shlex.quote(p) for p in st["apk_paths"])), 60)
        return {l.split("  ")[1]: l.split("=", 1)[1].split("  ")[0] for l in r["stdout"].splitlines() if l.startswith("device_sha=")}

    def _install_cmd(self, info, apk_set, replace):
        names = " ".join(shlex.quote(f["name"]) for f in info["files"])
        return f'cd {shlex.quote(apk_set)} && {self.adb} -s {self.serial} install-multiple {"-r " if replace else ""}{names} </dev/null'

    def _verify_installed(self, info, before=None):
        st = self.state()
        self._check("installed_after", True, st["installed"])
        self._check("version_code_equals_apk", info["version_code"], st["version_code"])
        want = {f["name"]: f["sha256"] for f in info["files"]}
        self._check("installed_apk_sha256_equals_apk_set", want, self._installed_hashes(st) if st["installed"] else {})
        return st

    def install(self, apk_set, mode):
        if mode not in ("replace", "fresh"):
            raise LifecycleError("usage_error", "--mode must be replace or fresh")
        info = self._load_apk_set(apk_set)
        pre = self.state()
        check_package_allowed(self.package, pre["system"])
        if mode == "fresh" and pre["installed"]:
            raise LifecycleError("already_installed", "mode fresh refuses to replace an installed app; use --mode replace (keeps data) or reinstall", 64)
        if mode == "replace" and not pre["installed"]:
            raise LifecycleError("not_installed", "mode replace needs an installed app; use --mode fresh", 64)
        if pre["installed"] and info["version_code"] < (pre["version_code"] or 0):
            raise LifecycleError("downgrade_refused", "the APK set is older than the installed version; downgrades are not performed", 64)
        before_inv = self.inventory("install_pre_inventory") if (pre["installed"] and pre["data_dir_present"]) else {}
        r = self._exec("install", self._fill(self._install_cmd(info, apk_set, mode == "replace")), 240, mutating=True)
        if self.dry_run:
            return {"dry_run": True, "mode": mode}
        out = (r["stdout"] + r["stderr"]).strip()
        self._check("install_command_reported_success", True, "Success" in out, "Success" in out)
        st = self._verify_installed(info)
        if mode == "replace" and before_inv:
            after_inv = self.inventory("install_post_inventory")
            self._check("data_preserved_by_replace(inventory digest unchanged)", inventory_digest(before_inv), inventory_digest(after_inv))
            self._check("permission_grants_unchanged", pre["granted_permissions"], st["granted_permissions"])
        res = {"mode_requested": mode, "mode_performed": mode, "installer_output": out[-200:], "version": st["version_code"], "uid": st["uid"],
               "first_install": st["first_install"], "last_update": st["last_update"]}
        if mode == "replace":
            res["data_preservation"] = ("verified: the data inventory digest is unchanged" if before_inv else
                                        ("unverified: no root shell, so the data directory could not be read before or after" if not pre.get("root_available") else "unverified: the app had no readable data before the update"))
        return res

    def reinstall(self, mode, apk_set, manifest_path=None):
        if mode not in ("clean", "replace"):
            raise LifecycleError("usage_error", "--mode must be clean (uninstall then install: REMOVES app data) or replace (in-place update: KEEPS app data)")
        info = self._load_apk_set(apk_set)
        pre = self.state()
        self.require_installed(pre)
        if mode == "replace":
            res = self.install(apk_set, "replace")
            res["mode_requested"] = "replace"; res["data_preserved_expected"] = True
            return res
        if not manifest_path:
            raise LifecycleError("backup_required", "a clean reinstall removes the app data and needs --backup <backup.json> (create one with the backup command)", 64)
        self._require_ack("reinstall-clean")
        if info["version_code"] != pre["version_code"]:
            raise LifecycleError("apk_version_differs", f"a reinstall uses the same version ({pre['version_code']}); the APK set is {info['version_code']}. Nothing was changed", 64)
        m, inv = self.load_backup(manifest_path)
        self.require_data_access(pre, "a clean reinstall")
        self.stop_for_data_operation()
        self.require_backup_matches_current(m, inv, "reinstall_pre_inventory")
        r = self._exec("uninstall", self._fill(f'{self.adb} -s {self.serial} uninstall {self.package} </dev/null'), 90, mutating=True)
        if self.dry_run:
            return {"dry_run": True, "mode": mode}
        out = (r["stdout"] + r["stderr"]).strip()
        mid = self.state()
        self._check("uninstall_reported_success", True, "Success" in out, "Success" in out)
        self._check("package_gone_after_uninstall", False, mid["installed"])
        self._check("data_dir_gone_after_uninstall", False, mid["data_dir_present"])
        r2 = self._exec("install_after_uninstall", self._fill(self._install_cmd(info, apk_set, False)), 240, mutating=True)
        out2 = (r2["stdout"] + r2["stderr"]).strip()
        self._check("install_command_reported_success", True, "Success" in out2, "Success" in out2)
        st = self._verify_installed(info)
        after_inv = self.inventory("reinstall_post_inventory") if st["data_dir_present"] else {}
        orig_files = [p for p, e in inv.items() if e["type"] == "regular file"]
        self._check("data_removed_by_clean_reinstall(original data files absent)", [], [p for p in orig_files if p in after_inv])
        self._check("same_signing_identity", pre["signatures"], st["signatures"])
        return {"mode_requested": "clean", "mode_performed": "clean", "data_preserved": False, "uid_before": pre["uid"], "uid_after": st["uid"],
                "first_install_before": pre["first_install"], "first_install_after": st["first_install"], "version_before": pre["version_code"], "version_after": st["version_code"],
                "keystore_entries_before": pre["keystore_entries_for_uid"], "keystore_entries_after": st["keystore_entries_for_uid"],
                "keystore_status_before": pre["keystore_status"], "keystore_status_after": st["keystore_status"], "irreversible_losses_observed": _keystore_loss(pre, st),
                "recovery_limits_acknowledged": self.ack, "recovery_limits": RECOVERY_LIMITS_TEXT, "coverage": BACKUP_COVERAGE, "backup": manifest_path,
                "uninstall_output": out[-100:], "install_output": out2[-100:]}


def execute(op, ops, args):
    """Run one operation with a recorded intent, pre-state, result and post-state. Returns the operation record."""
    ops.ack = args.get("acknowledged_recovery_limits", ops.ack)
    rec = {"schema": "me.lifecycle/1", "operation": op, "package": ops.package, "serial": ops.serial, "dry_run": ops.dry_run,
           "intended": {k: v for k, v in args.items() if v is not None}, "pre_state": None, "result": None, "post_state": None,
           "steps": ops.steps, "checks": ops.checks, "outcome": None}
    try:
        if op not in ("apk-info", "static-analyze"):
            rec["pre_state"] = ops.state()
            if op == "install" and not rec["pre_state"]["installed"]:
                check_package_allowed(ops.package)                       # a fresh install: nothing installed yet to inspect
            elif op != "status":
                ops.require_installed(rec["pre_state"])
        if op == "status":
            st0 = rec["pre_state"]
            rec["result"] = {"capabilities": capability_report(st0), "data_inventory_files": (len(ops.inventory("status_inventory")) if st0["data_dir_present"] else 0) if st0["data_dir_present"] is not None else None,
                             "data_access": ("available (root shell, user 0)" if st0.get("root_available") and st0.get("current_user") in (None, 0) else
                                             "unavailable: " + ("no root shell (`su -c` and `su 0` probed)" if not st0.get("root_available") else f"current user {st0.get('current_user')} is not user 0") + "; data, keystore and backup facts are unknown, not absent"),
                             "keystore": {"entries_for_uid": st0["keystore_entries_for_uid"], "status": st0["keystore_status"], "note": KEYSTORE_NOTE}}
            if args.get("backup"):
                rec["result"]["backup_comparison"] = ops.compare_with_backup(args["backup"])
        elif op == "apk-info":
            rec["result"] = ops.apk_info(args.get("apk_set"), bool(args.get("from_installed")))
        elif op == "platform":
            rec["result"] = ops.platform()
        elif op == "static-analyze":
            import me_static
            rec["result"] = me_static.op_analyze(ops, args)
        elif op == "storage-snapshot":
            import me_storage
            rec["result"] = me_storage.op_snapshot(ops, dict(args, pre=rec["pre_state"]))
        elif op == "network-watch":
            rec["result"] = ops.network_watch(args["duration"], args["interval"], args.get("label"), args.get("year"))
        elif op in ("permissions", "device-state", "permission-set", "permission-matrix", "device-behavior", "permission-prompt", "permission-prompt-inspect"):
            import me_permissions as Pm
            rec["result"] = {"permissions": lambda: Pm.op_permissions(ops, args.get("platform")), "device-state": lambda: Pm.op_device_state(ops),
                             "permission-set": lambda: Pm.op_permission_set(ops, args["permission"], args["action"], args.get("platform")),
                             "permission-matrix": lambda: Pm.op_permission_matrix(ops, args["permissions"], args.get("platform")),
                             "device-behavior": lambda: Pm.op_device_behavior(ops, args["scenario"]),
                             "permission-prompt-inspect": lambda: Pm.op_permission_prompt_inspect(ops),
                             "permission-prompt": lambda: Pm.op_permission_prompt(ops, args["permission"], args["choice"], args.get("seen"), args["inspection"])}[op]()
        elif op == "install":
            rec["result"] = ops.install(args["apk_set"], args["mode"])
        elif op == "launch":
            rec["result"] = ops.launch()
        elif op == "stop":
            rec["result"] = ops.stop()
        elif op == "restart":
            rec["result"] = ops.restart()
        elif op == "backup":
            rec["result"] = ops.backup()
        elif op == "restore":
            rec["result"] = ops.restore(args["backup"])
        elif op == "reset":
            rec["result"] = ops.reset(args["backup"])
        elif op == "reinstall":
            rec["result"] = ops.reinstall(args["mode"], args["apk_set"], args.get("backup"))
        if op in ("launch", "restart") and isinstance(rec["result"], dict) and not ops.dry_run:
            rec["launch_outcome"] = rec["result"].get("launch_outcome") or (rec["result"].get("launch") or {}).get("launch_outcome")
        if op not in ("apk-info", "static-analyze") and not ops.dry_run:
            rec["post_state"] = ops.state()
        rec["outcome"] = "dry_run" if ops.dry_run else ("ok" if ops.verified() else "verification_failed")
    except LifecycleError as e:
        rec["outcome"] = "refused" if e.exit_code == 64 else "failed"
        rec["error"] = {"code": e.code, "message": str(e), "extra": e.extra}
        rec["exit_code"] = e.exit_code
        if (e.extra or {}).get("launch_outcome"):
            rec["launch_outcome"] = e.extra["launch_outcome"]
        try:
            if rec["pre_state"] is not None and not ops.dry_run and e.exit_code != 64:
                rec["post_state"] = ops.state()                          # what is the device state after a failure?
        except Exception:
            pass
    except BaseException as e:                                             # Cancelled / KeyboardInterrupt: keep what is known, run nothing more
        if isinstance(e, Exception):
            raise                                                          # ordinary errors keep their own handling and exit codes
        rec["outcome"] = "interrupted"
        rec["interrupted"] = type(e).__name__
        e.lifecycle_record = rec
        raise
    finally:
        if getattr(ops, "guard", None):
            rec["delivery"] = ops.guard.summary()
    return rec
