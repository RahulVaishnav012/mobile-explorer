"""Phase 7: permissions and device behavior. Parsers and records for the permission inventory (`me.permissions/1`), the comparison of two inventories,
the analysis of permission prompts recorded in an exploration run, device-state snapshots, and the guarded operations that change permission or device state
(`permission-set`, `permission-matrix`, `device-behavior`). Standard library only.

Rules: the read-only parts never change the device. The mutating operations run through the lifecycle machinery (exclusive device session, exact
per-action authorization token, recorded pre-state, verified post-state, restore of the original state, dry run); nothing here operates a permission prompt
through the UI except `permission-prompt`, which answers ONE prompt that the owner authorized for this device, package, permission and choice after
Claude inspected the prompt image (`permission-prompt-inspect`); nothing grants or revokes anything automatically."""
import base64, glob, hashlib, html, json, os, re, secrets, time
import xml.etree.ElementTree as ET

import me_lifecycle as L
import me_platform as P

SCHEMA = "me.permissions/1"
BEHAVIOR_SCHEMA = "me.device-behavior/1"
SCENARIOS = ("background-foreground", "rotation", "network")
from me_constants import PERMISSION_PACKAGES
PERM_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
CATEGORY_BY_GROUP = {"LOCATION": "location", "CAMERA": "camera", "MICROPHONE": "microphone", "STORAGE": "media_storage", "READ_MEDIA_AURAL": "media_storage",
                     "READ_MEDIA_VISUAL": "media_storage", "CONTACTS": "contacts", "PHONE": "phone", "SMS": "sms", "CALENDAR": "calendar", "SENSORS": "body_sensors",
                     "ACTIVITY_RECOGNITION": "activity_recognition", "NEARBY_DEVICES": "nearby_devices", "NOTIFICATIONS": "notifications", "CALL_LOG": "call_log"}
CATEGORY_KEYWORDS = (("MEDIA_LOCATION", "media_storage"), ("LOCATION", "location"), ("CAMERA", "camera"), ("RECORD_AUDIO", "microphone"), ("NOTIFICATION", "notifications"), ("STORAGE", "media_storage"),
                     ("MEDIA", "media_storage"), ("CONTACTS", "contacts"), ("SMS", "sms"), ("CALENDAR", "calendar"), ("PHONE", "phone"), ("BODY_SENSORS", "body_sensors"),
                     ("BLUETOOTH", "nearby_devices"), ("BIOMETRIC", "biometrics"), ("FINGERPRINT", "biometrics"))
RELEVANT = ("camera", "microphone", "location", "media_storage", "notifications")
APPOP_NAME = {"ACCESS_FINE_LOCATION": "FINE_LOCATION", "ACCESS_COARSE_LOCATION": "COARSE_LOCATION", "POST_NOTIFICATIONS": "POST_NOTIFICATION",
              "ACCESS_MEDIA_LOCATION": "ACCESS_MEDIA_LOCATION"}
SCOPE_NOTES = ("Empty limitations means no source failed or disagreed; it is not a claim that the permission inventory is complete.",
               "Granted and denied are the device's recorded state at collection time. \"No decision recorded\" is inferred from the flags: it does not prove that a prompt was never shown.",
               "A permission group, category or appop is the device's own classification or a keyword map; a category says nothing about which screens use the permission.",
               "App-op output that is empty, or has no record for a permission, is not evidence that the permission was never used: the device lists only the operations it has recorded for the app.",
               "Nothing here proves how the app behaves with or without a permission; that needs the observed states of an exploration or the behavior snapshots of a matrix run.")



def category_of(perm, group=None):
    if group:
        g = group.split("permission-group.")[-1].upper()
        if g in CATEGORY_BY_GROUP:
            return CATEGORY_BY_GROUP[g]
    name = perm.split(".")[-1].upper()
    for kw, cat in CATEGORY_KEYWORDS:
        if kw in name:
            return cat
    return "other"


# ---- parsers --------------------------------------------------------------------------------------------------------
def parse_runtime_flags(text, package):
    """{permission: {'granted': bool, 'flags': [...]}} for the runtime permissions listed under the package (user 0)."""
    out = {}
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(f"  Package [{package}]")), None)
    if start is None:
        return out
    for l in lines[start + 1:]:
        if re.match(r"^  \S", l):
            break
        m = re.match(r"^\s+([\w.]+): granted=(true|false), flags=\[(.*?)\]", l)
        if m:
            out[m.group(1)] = {"granted": m.group(2) == "true", "flags": [f for f in re.split(r"[|\s]+", m.group(3)) if f]}
    return out


def parse_dangerous(text):
    """{permission: group} from `pm list permissions -d -g`; group is None for ungrouped permissions."""
    out, group = {}, None
    for l in text.splitlines():
        l = l.strip()
        if l.startswith("group:"):
            group = l[len("group:"):]
            if group.endswith(".UNDEFINED"):       # the device lists permissions it cannot place under this pseudo group; it is not a real grouping
                group = None
        elif l.startswith("ungrouped:"):
            group = None
        elif l.startswith("permission:"):
            out[l[len("permission:"):]] = group
    return out


def parse_appops(text):
    """{op: {'mode', 'last_access', 'last_reject'}} from `cmd appops get <package>`."""
    out = {}
    for l in text.splitlines():
        m = re.match(r"^\s*(?:Uid mode: )?([A-Z][A-Z_0-9]+): (\w+)(?:;\s*(.*))?$", l)
        if m:
            d = dict(x.split("=", 1) for x in (m.group(3) or "").split("; ") if "=" in x)
            out[m.group(1)] = {"mode": m.group(2), "last_access": d.get("time"), "last_reject": d.get("rejectTime"), "uid_level": l.lstrip().startswith("Uid mode:")}
    return out


def parse_notifications(text, package):
    recs = [l for l in text.splitlines() if "NotificationRecord(" in l and f"pkg={package}" in l]
    return {"active_records": len(recs), "ids": sorted({m.group(1) for l in recs for m in [re.search(r"\bid=(-?\d+)", l)] if m})}


def decision_of(granted, flags, target_sdk=None):
    fl = set(flags)
    if granted:
        if "GRANTED_BY_DEFAULT" in fl:
            return "granted_by_default"
        if "USER_SET" in fl:
            return "granted_by_user"
        return "granted_without_recorded_user_decision"
    if "POLICY_FIXED" in fl:
        return "denied_by_policy"
    if "USER_FIXED" in fl:
        return "denied_user_fixed"
    if "USER_SET" in fl:
        return "denied_by_user"
    if "REVIEW_REQUIRED" in fl:
        return "review_required"
    return "not_granted_no_decision_recorded"


# ---- the inventory --------------------------------------------------------------------------------------------------
def build_inventory(package, serial, sections, declared, collected_at):
    """`declared` is None or {'uses_permissions': [...], 'declared_permissions': [...], 'source': str} (from a platform inventory)."""
    lim = []
    dump = sections.get("dumpsys_package", "")
    dp = P.parse_dumpsys_package(dump, package)
    if not dp["found"]:
        lim.append("dumpsys package did not list the package: runtime permission state is missing")
    runtime = parse_runtime_flags(dump, package)
    dangerous = parse_dangerous(sections.get("dangerous", ""))
    if not dangerous:
        lim.append("the device's list of dangerous permissions could not be read: protection levels are unknown")
    if dangerous and all(g is None for g in dangerous.values()):
        lim.append("the device did not place its dangerous permissions under real groups (it lists them under a pseudo group): permission groups are unknown")
    appops = parse_appops(sections.get("appops", ""))
    if not appops:
        lim.append("no app-ops were reported (none recorded for the app, or the command failed): last access times are missing")
    if declared is None:
        lim.append("no platform inventory was given: which permissions the manifest declares is not recorded")
    requested = set(dp.get("requested_permissions", []))
    install = set(dp.get("install_permissions_granted", []))
    declared_set = set((declared or {}).get("uses_permissions", []))
    names = sorted(requested | declared_set | set(runtime))
    ts = dp.get("target_sdk")
    if isinstance(ts, int) and ts < 23:
        lim.append(f"the app targets SDK {ts} (below 23): its permissions are granted at install and the user cannot decide them per permission")
    rows = []
    for n in names:
        grp = dangerous.get(n)
        r = {"name": n, "declared_in_manifest": (n in declared_set) if declared is not None else None, "requested_on_device": n in requested,
             "protection": ("dangerous" if n in dangerous else ("not_dangerous_or_unknown" if dangerous else "unknown")), "group": grp, "category": category_of(n, grp)}
        if n in runtime:
            g = runtime[n]["granted"]
            r.update(state="granted" if g else "denied", flags=runtime[n]["flags"], decision=decision_of(g, runtime[n]["flags"], ts), kind="runtime")
        elif n in install:
            r.update(state="granted", flags=[], decision="granted_at_install", kind="install_time")
        else:
            r.update(state="not_granted_or_unreported", flags=[], decision="not_listed_as_granted", kind="other")
        op = APPOP_NAME.get(n.split(".")[-1], n.split(".")[-1])
        if op in appops:
            r["appop"] = {"op": op, **appops[op]}
        rows.append(r)
    counts = {}
    for r in rows:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    relevant = {c: [{"name": r["name"], "state": r["state"], "decision": r["decision"], "appop_reported": "appop" in r, "last_access": (r.get("appop") or {}).get("last_access")} for r in rows if r["category"] == c] for c in RELEVANT}
    notif = parse_notifications(sections.get("notifications", ""), package)
    sdk = None
    for l in sections.get("props", "").splitlines():
        if l.startswith("ro.build.version.sdk="):
            sdk = l.split("=", 1)[1].strip()
    notes = ["notification permission: not applicable on this Android release (it exists from Android 13 / API 33); notifications are enabled unless the user turned them off"] if (sdk or "").isdigit() and int(sdk) < 33 else []
    return {"schema": SCHEMA, "package": package, "serial": serial, "collected_at": collected_at,
            "sources": {"runtime_state": "device:dumpsys package", "protection": "device:pm list permissions -d -g", "appops": "device:cmd appops get",
                        "declared": (declared or {}).get("source"), "notifications": "device:dumpsys notification"},
            "limitations": lim, "scope_notes": list(SCOPE_NOTES), "target_sdk": ts, "android_sdk": int(sdk) if (sdk or "").isdigit() else None, "permissions": rows,
            "summary": {"total": len(rows), "by_state": counts, "dangerous": sum(1 for r in rows if r["protection"] == "dangerous"), "relevant_access": relevant},
            "notifications": {**notif, "notes": notes}}


def diff_inventories(a, b):
    """Changes between two inventories of the same package: permissions added, removed, and state, decision or app-op changes."""
    ia = {r["name"]: r for r in a.get("permissions", [])}
    ib = {r["name"]: r for r in b.get("permissions", [])}
    changes = []
    for n in sorted(set(ia) | set(ib)):
        if n not in ia:
            changes.append({"permission": n, "change": "added", "now": ib[n]["state"]})
        elif n not in ib:
            changes.append({"permission": n, "change": "removed", "was": ia[n]["state"]})
        else:
            for k in ("state", "decision"):
                if ia[n].get(k) != ib[n].get(k):
                    changes.append({"permission": n, "change": k, "was": ia[n].get(k), "now": ib[n].get(k)})
            if sorted(ia[n].get("flags", [])) != sorted(ib[n].get("flags", [])):
                changes.append({"permission": n, "change": "flags", "was": sorted(ia[n].get("flags", [])), "now": sorted(ib[n].get("flags", []))})
            if (ia[n].get("appop") or {}).get("mode") != (ib[n].get("appop") or {}).get("mode"):
                changes.append({"permission": n, "change": "appop_mode", "was": (ia[n].get("appop") or {}).get("mode"), "now": (ib[n].get("appop") or {}).get("mode")})
    return {"schema": "me.permissions-diff/1", "package": b.get("package"), "from": a.get("collected_at"), "to": b.get("collected_at"), "same_package": a.get("package") == b.get("package"),
            "changes": changes, "unchanged": not changes,
            "note": "app-op last access times are not compared: they change by use, not by decision"}


# ---- permission prompts recorded in a run ---------------------------------------------------------------------------
def _read_json(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return json.loads(fh.read().replace("\x00", ""))
    except (OSError, ValueError):
        return None


def _nodes(xml):
    return [{k: (html.unescape(m.group(k)) if k == "text" else m.group(k)) for k in ("text", "rid", "clickable")} for m in
            re.finditer(r'<[\w.$]+ [^>]*?text="(?P<text>[^"]*)"[^>]*?resource-id="(?P<rid>[^"]*)"[^>]*?clickable="(?P<clickable>[^"]*)"', xml)]


def button_role(text, rid):
    r, t = (rid or "").lower(), (text or "").strip().lower().replace("\u2019", "'")
    if r.endswith("permission_allow_foreground_only_button") or t in ("while using the app", "allow only while using the app"):
        return "allow_while_using"
    if r.endswith("permission_allow_one_time_button") or t == "only this time":
        return "allow_once"
    if r.endswith("permission_deny_and_dont_ask_again_button") or t in ("deny & don't ask again", "deny and don't ask again"):
        return "deny_dont_ask_again"
    if r.endswith("permission_allow_button") or t == "allow":
        return "allow"
    if r.endswith("permission_deny_button") or t in ("deny", "don't allow"):
        return "deny"
    return None


def category_from_text(text):
    t = text.lower()
    for kw, cat in (("location", "location"), ("camera", "camera"), ("take pictures", "camera"), ("record video", "camera"), ("send you notifications", "notifications"), ("record audio", "microphone"), ("microphone", "microphone"), ("photos", "media_storage"), ("media", "media_storage"),
                    ("files", "media_storage"), ("storage", "media_storage"), ("contacts", "contacts"), ("notification", "notifications"), ("phone", "phone"), ("sms", "sms"),
                    ("calendar", "calendar"), ("physical activity", "activity_recognition"), ("nearby", "nearby_devices")):
        if kw in t:
            return cat
    return None


def prompts_from_run(run_dir, inventory=None):
    """Permission prompts recorded in a run: for each transition whose resulting window belongs to a permission controller, the triggering action and screen,
    the prompt text, the options with their roles and the evidence. The explorer never answers a prompt, so every prompt is `operated: false`."""
    run_dir = os.path.abspath(run_dir)
    prompts = []
    for tp in sorted(glob.glob(os.path.join(run_dir, "transitions", "T*.json"))):
        t = _read_json(tp)
        if not t or not t.get("to_capture"):
            continue
        cap = _read_json(os.path.join(run_dir, "captures", t["to_capture"] + ".json")) or {}
        win = cap.get("window") or {}
        pkgs = set(cap.get("other_packages") or []) | {win.get("package")}
        if not (pkgs & set(PERMISSION_PACKAGES)):
            continue
        ev = cap.get("evidence") or {}
        hp = (ev.get("hierarchy") or {}).get("path") if isinstance(ev.get("hierarchy"), dict) else None
        xml = ""
        if hp and os.path.isfile(os.path.join(run_dir, hp)):
            xml = open(os.path.join(run_dir, hp), encoding="utf-8", errors="replace").read()
        nodes = _nodes(xml)
        buttons = [{"label": n["text"], "resource_id": n["rid"], "role": button_role(n["text"], n["rid"])} for n in nodes if button_role(n["text"], n["rid"])]
        msg = next((n["text"] for n in nodes if n["rid"].endswith("permission_message") and n["text"]), None)
        texts = [n["text"] for n in nodes if n["text"] and not button_role(n["text"], n["rid"])]
        msg = msg or next((x for x in texts if x.lower().startswith("allow ")), None) or (texts[0] if texts else None)
        act = (t.get("action") or {})
        el = act.get("element") or {}
        cat = category_from_text(msg or " ".join(texts))
        row = {"transition": t.get("id"), "action": act.get("action_id"), "trigger_label": el.get("label") or el.get("text"), "trigger_state": act.get("from_state"),
               "prompt_window_package": win.get("package") or sorted(pkgs & set(PERMISSION_PACKAGES))[0], "prompt_text": msg, "other_texts": texts[:10], "options": buttons,
               "category_inferred_from_text": cat, "operated": False, "capture": t.get("to_capture"),
               "evidence": {"screenshot": (ev.get("screenshot") or {}).get("path") if isinstance(ev.get("screenshot"), dict) else None, "hierarchy": hp, "transition": f"transitions/{t.get('id')}.json"}}
        if inventory is not None and cat:
            rows = [r for r in inventory.get("permissions", []) if r["category"] == cat and r["kind"] == "runtime"]
            row["inventory_check"] = ({"declared_or_requested": [r["name"] for r in rows], "states_now": {r["name"]: r["state"] for r in rows}} if rows else
                                      {"declared_or_requested": [], "note": "the inventory lists no runtime permission of this category"})
        prompts.append(row)
    man = _read_json(os.path.join(run_dir, "manifest.json")) or {}
    return {"schema": "me.permission-prompts/1", "run": man.get("run_id"), "package": (man.get("target") or {}).get("package"), "prompts": prompts, "count": len(prompts),
            "meaning": "A prompt is a recorded permission window met while exploring. The explorer never operates one, so this records that a prompt appeared and what triggered it; it does not say what the app does after a decision. The category is inferred from the prompt text.",
            "limitations": ([] if prompts else ["no permission prompt appears in the recorded transitions of this run (not evidence that the app never asks)"])}


# ---- device state and behavior --------------------------------------------------------------------------------------
def parse_device_state(sections, package):
    kv = {}
    for l in sections.get("settings", "").splitlines():
        if "=" in l:
            k, v = l.split("=", 1)
            kv[k.strip()] = v.strip()
    ime = sections.get("ime", "")
    shown = None
    m = re.search(r"mInputShown=(true|false)|mIsInputViewShown=(true|false)", ime)
    if m:
        shown = (m.group(1) or m.group(2)) == "true"
    rtxt = sections.get("rotation", "")
    rot = re.search(r"mCurrentRotation=(?:ROTATION_(\d+)|(\d))|mRotation=(\d)", rtxt)
    degrees = None
    if rot:
        degrees = int(rot.group(1)) if rot.group(1) else {"0": 0, "1": 90, "2": 180, "3": 270}.get(rot.group(2) or rot.group(3))
    app_o = re.search(r"mCurrentAppOrientation=(SCREEN_ORIENTATION_\w+)", rtxt)
    umode = re.search(r"mUserRotationMode=(USER_ROTATION_\w+)(?: mUserRotation=ROTATION_(\d+))?", rtxt)
    fixed = re.search(r"mFixedToUserRotation=(true|false)", rtxt)
    res = P.parse_resumed_any(sections.get("resumed", ""))
    pids = [int(x) for x in sections.get("pids", "").split() if x.isdigit()]
    texts = []
    scr = sections.get("screen", "")
    dump_ok = "<hierarchy" in scr
    for t in ([html.unescape(x) for x in re.findall(r' text="([^"]+)"', scr)] if dump_ok else []):
        if t not in texts:
            texts.append(t)
    num = lambda k: int(kv[k]) if kv.get(k, "").lstrip("-").isdigit() else None
    raw = {k: kv.get(k) for k in ("accelerometer_rotation", "user_rotation", "airplane_mode_on", "wifi_on", "mobile_data")}
    return {"orientation": {"accelerometer_rotation": num("accelerometer_rotation"), "user_rotation": num("user_rotation"), "current_rotation_degrees": degrees,
                            "app_requested_orientation": app_o.group(1) if app_o else None, "user_rotation_mode": umode.group(1) if umode else None,
                            "window_user_rotation_degrees": int(umode.group(2)) if umode and umode.group(2) else None, "fixed_to_user_rotation": (fixed.group(1) == "true") if fixed else None},
            "keyboard": {"input_shown": shown},
            "connectivity": {"airplane_mode": num("airplane_mode_on"), "wifi_on": num("wifi_on"), "mobile_data": num("mobile_data")},
            "foreground": ({**res[0], "is_target_app": res[0]["package"] == package} if res else None), "process": {"pids": pids, "running": bool(pids)},
            "settings_raw": raw, "visible_texts": texts[:80] if dump_ok else None, "screen_dump_available": dump_ok,
            "sources": {"orientation": "device:settings, dumpsys window", "keyboard": "device:dumpsys input_method", "connectivity": "device:settings",
                        "foreground": "device:dumpsys activity activities", "visible_texts": "device:uiautomator dump"}}


def state_difference(a, b):
    """Flat list of what changed between two device-state snapshots."""
    out = []
    for grp in ("orientation", "keyboard", "connectivity", "process"):
        for k in sorted(set(a.get(grp, {})) | set(b.get(grp, {}))):
            if a.get(grp, {}).get(k) != b.get(grp, {}).get(k):
                out.append({"field": f"{grp}.{k}", "was": a.get(grp, {}).get(k), "now": b.get(grp, {}).get(k)})
    fa, fb = (a.get("foreground") or {}).get("activity"), (b.get("foreground") or {}).get("activity")
    if fa != fb:
        out.append({"field": "foreground.activity", "was": fa, "now": fb})
    ta, tb = a.get("visible_texts"), b.get("visible_texts")
    if ta is None or tb is None:
        if ta != tb:
            out.append({"field": "visible_texts", "was": None if ta is None else len(ta), "now": None if tb is None else len(tb), "note": "unknown on one side: no screen dump"})
    elif ta != tb:
        out.append({"field": "visible_texts", "was": len(ta), "now": len(tb), "added": [t for t in tb if t not in ta][:20], "removed": [t for t in ta if t not in tb][:20]})
    return out


# ---- device side: read-only collection ------------------------------------------------------------------------------
PERMISSIONS_SCRIPT = L.DEV + r'''
echo "@@props"; echo "ro.build.version.sdk=$(D "getprop ro.build.version.sdk")"
echo "@@dumpsys_package"; D "dumpsys package @PKG@" | head -c 900000
echo "@@dangerous"; D "pm list permissions -d -g"
echo "@@appops"; D "cmd appops get @PKG@"
echo "@@notifications"; D "dumpsys notification --noredact" | grep -E "NotificationRecord\(.*pkg=@PKG@" | head -50
echo "@@end"
'''

DEVICE_STATE_SCRIPT = L.DEV + r'''
echo "@@settings"
echo "accelerometer_rotation=$(D "settings get system accelerometer_rotation")"
echo "user_rotation=$(D "settings get system user_rotation")"
echo "airplane_mode_on=$(D "settings get global airplane_mode_on")"
echo "wifi_on=$(D "settings get global wifi_on")"
echo "mobile_data=$(D "settings get global mobile_data")"
echo "@@rotation"; D "dumpsys window displays" | grep -E "mCurrentRotation|mRotation=|mCurrentAppOrientation|mUserRotationMode|mFixedToUserRotation" | head -10
echo "@@ime"; D "dumpsys input_method" | grep -m3 -E "mInputShown|mIsInputViewShown"
echo "@@resumed"; D "dumpsys activity activities" | grep -E "ResumedActivity" | head -20
echo "@@pids"; D "pidof @PKG@" | tr '\n' ' '
echo
echo "@@screen"; @ADB@ -s @SER@ exec-out "uiautomator dump /dev/tty" </dev/null 2>&1 | tr -d '\r' | head -c 300000
echo "@@end"
'''


RAW_STEPS = ("permissions_collect", "permission_state_before", "permission_state_final")


def _raw(ops, step, text):
    """Keep the unparsed device output of the main read steps next to the parsed record, so a parse can be checked against what the device said."""
    sink = getattr(ops, "sink", None)
    if sink is None or not (step in RAW_STEPS or step.startswith("device_state")):
        return
    n = ops.__dict__.setdefault("_raw_n", {})
    n[step] = n.get(step, 0) + 1
    os.makedirs(sink.p("device", "raw"), exist_ok=True)
    sink.write_bytes(f"device/raw/{step}-{n[step]:02d}.txt", (text or "")[:600000].encode("utf-8", "replace"))


def _sections(ops, step, script, timeout=120):
    r = ops._exec(step, ops._fill(script), timeout)
    _raw(ops, step, r["stdout"])
    sec = P.parse_sections(r["stdout"])
    ops._check(f"{step}_complete(end marker present)", True, "end" in sec, "end" in sec)
    return sec


def _inventory(ops, step, declared=None):
    return build_inventory(ops.package, ops.serial, _sections(ops, step, PERMISSIONS_SCRIPT), declared, time.strftime("%Y-%m-%dT%H:%M:%S%z"))


def _snapshot(ops, step="device_state"):
    return parse_device_state(_sections(ops, step, DEVICE_STATE_SCRIPT, 120), ops.package)


def _declared_from(platform):
    if not platform:
        return None
    path = os.path.join(platform, "device", "platform.json") if os.path.isdir(platform) else platform
    inv = _read_json(path)
    if not inv or inv.get("schema") != P.SCHEMA:
        raise L.LifecycleError("usage_error", f"--platform: not a me.platform/1 inventory ({path})", 64)
    perms = inv.get("permissions", {})
    return {"uses_permissions": perms.get("declared_by_manifest", []), "declared_permissions": perms.get("declared_permissions", []), "source": f"manifest via {path}"}


def op_permissions(ops, platform=None):
    inv = _inventory(ops, "permissions_collect", _declared_from(platform))
    return {"artifact": {"path": "device/permissions.json", "data": inv},
            "summary": {"package": ops.package, **inv["summary"], "limitations": inv["limitations"], "notifications_active": inv["notifications"]["active_records"]}}


def op_device_state(ops):
    snap = _snapshot(ops)
    return {"artifact": {"path": "device/device-state.json", "data": {"schema": BEHAVIOR_SCHEMA, "kind": "device-state", "package": ops.package, "collected_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "state": snap}},
            "summary": {"orientation": snap["orientation"], "keyboard": snap["keyboard"], "connectivity": snap["connectivity"], "foreground": snap["foreground"],
                        "process": snap["process"], "visible_texts": None if snap["visible_texts"] is None else len(snap["visible_texts"]), "screen_dump_available": snap["screen_dump_available"]}}


# ---- device side: guarded changes -----------------------------------------------------------------------------------
UNRESTORABLE = ["permission flags (for example the user-set and user-fixed bits): `pm grant` and `pm revoke` may set them and no shell command here clears them",
                "app-op modes and access times: not changed by this tool; compared and reported only"]
FIXED_FLAGS = ("POLICY_FIXED", "SYSTEM_FIXED")


def _runtime_row(inv, permission):
    row = next((r for r in inv["permissions"] if r["name"] == permission), None)
    if row is None or not row["requested_on_device"]:
        raise L.LifecycleError("permission_not_requested", f"{permission} is not requested by the app on this device", 64)
    if row["kind"] != "runtime" or row["protection"] != "dangerous":
        raise L.LifecycleError("permission_not_runtime", f"{permission} is not a dangerous (runtime) permission: only those can be granted or revoked here", 64)
    return row


def _sig(row):
    return {"state": row["state"], "flags": sorted(row["flags"]), "appop_mode": (row.get("appop") or {}).get("mode")}


def _sig_differences(a, b):
    return [{"field": k, "original": a[k], "now": b[k]} for k in ("state", "flags", "appop_mode") if a[k] != b[k]]


def _changeable(row, permission, declared):
    reasons = []
    if set(row["flags"]) & set(FIXED_FLAGS):
        reasons.append("policy_fixed: the permission is fixed by policy or the system and is never changed here")
    if declared is not None and permission not in declared["uses_permissions"]:
        reasons.append("not_declared_in_manifest")
    return reasons


def _sink_required(ops, what):
    if getattr(ops, "sink", None) is None and not ops.dry_run:
        raise L.LifecycleError("recovery_plan_not_persisted", f"{what} changes device state and needs a run directory to persist its recovery plan before the first change", 70)


def _persist_plan(ops, plan):
    sink = getattr(ops, "sink", None)
    if sink is not None:
        sink.write_json("device/recovery-plan.json", plan)
    return sink is not None


def permission_set(ops, permission, action, inv=None, declared=None):
    """Grant or revoke ONE runtime permission of the package, verified. Refuses anything that is not a requested, declared, changeable dangerous permission."""
    if action not in ("grant", "revoke") or not PERM_RE.match(permission or ""):
        raise L.LifecycleError("usage_error", "a permission name and an action grant|revoke are required", 64)
    inv = inv or _inventory(ops, "permission_state_before")
    row = _runtime_row(inv, permission)
    reasons = _changeable(row, permission, declared)
    if reasons:
        raise L.LifecycleError("permission_not_changeable", f"{permission}: {'; '.join(reasons)}", 64)
    want = "granted" if action == "grant" else "denied"
    res = {"permission": permission, "action": action, "before": {"state": row["state"], "decision": row["decision"], "flags": row["flags"], "appop_mode": _sig(row)["appop_mode"]}}
    if row["state"] == want:
        res.update(changed=False, note="already in the requested state; no command was run")
        return res
    r = ops._exec("permission_set", ops._fill(L.DEV + 'D "pm ' + action + ' @PKG@ ' + permission + '"\n'), 60, mutating=True)
    if ops.dry_run:
        res.update(changed=False, dry_run=True, note="dry run: the command was not sent")
        return res
    out = (r["stdout"] or "").strip()
    if re.search(r"Exception|Error|not allowed|Unknown permission", out):
        raise L.LifecycleError("permission_set_failed", f"pm {action} refused: {out[:200]}", 70, {"stdout": out[-300:]})
    ok, after = ops._poll(lambda: (lambda i: (_runtime_row(i, permission)["state"] == want, i))(_inventory(ops, "permission_state_after")), 15, 1.0)
    row2 = _runtime_row(after, permission)
    ops._check(f"permission_state_is_{want}({permission})", want, row2["state"])
    res.update(changed=True, after={"state": row2["state"], "decision": row2["decision"], "flags": row2["flags"], "appop_mode": _sig(row2)["appop_mode"]})
    return res


def op_permission_set(ops, permission, action, platform=None):
    declared = _declared_from(platform)
    inv = _inventory(ops, "permission_state_before")
    row = _runtime_row(inv, permission)
    reasons = _changeable(row, permission, declared)
    if reasons:
        raise L.LifecycleError("permission_not_changeable", f"{permission}: {'; '.join(reasons)}", 64)
    _sink_required(ops, "permission-set")
    inverse = "revoke" if action == "grant" else "grant"
    _persist_plan(ops, {"schema": "me.recovery-plan/1", "operation": "permission-set", "package": ops.package, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "dry_run": ops.dry_run,
                        "original": {permission: _sig(row)}, "planned_commands": [f"pm {action} {ops.package} {permission}"],
                        "recovery_commands": [f"adb -s {ops.serial} shell pm {inverse} {ops.package} {permission}"] if row["state"] != ("granted" if action == "grant" else "denied") else [],
                        "not_restorable_by_tool": UNRESTORABLE})
    res = permission_set(ops, permission, action, inv, declared)
    return {"artifact": {"path": "device/permission-set.json", "data": {"schema": BEHAVIOR_SCHEMA, "kind": "permission-set", "package": ops.package, **res,
                                                                       "meaning": "The permission state changed; nothing here shows how the app behaves. This operation does not undo itself: the recovery plan lists the inverse command."}}, "summary": res}


def op_permission_matrix(ops, permissions, platform=None):
    """For each named runtime permission: record the original state, revoke, snapshot the device, grant, snapshot, then restore the original grant state and verify it.
    The restore also runs after a failure or an interruption (not under every crash or lost connection). Everything is validated and the recovery plan is
    persisted before the first change. Flags and app-ops are compared after the restore; differences are reported, never forced."""
    perms = list(dict.fromkeys(permissions))
    if not perms or len(perms) > 8:
        raise L.LifecycleError("usage_error", "name between 1 and 8 permissions", 64)
    declared = _declared_from(platform)
    inv0 = _inventory(ops, "permission_state_before")
    rows0 = {p: _runtime_row(inv0, p) for p in perms}                      # refuses before anything changes
    confirm, blocked = {}, []
    for p, row in rows0.items():
        reasons = _changeable(row, p, declared)
        confirm[p] = {"requested_on_device": True, "dangerous_runtime_permission": True, "declared_in_manifest": (p in declared["uses_permissions"]) if declared else None,
                      "state": row["state"], "flags": row["flags"], "appop": row.get("appop"), "changeable": not reasons, "refusal_reasons": reasons}
        if reasons:
            blocked.append(f"{p}: {'; '.join(reasons)}")
    if blocked:
        raise L.LifecycleError("permission_not_changeable", " | ".join(blocked), 64)
    original = {p: _sig(rows0[p]) for p in perms}
    planned = []
    for p in perms:
        planned += ([f"pm revoke {ops.package} {p}"] if original[p]["state"] == "granted" else []) + [f"pm grant {ops.package} {p}"] + ([f"pm revoke {ops.package} {p}"] if original[p]["state"] != "granted" else [])
    plan = {"schema": "me.recovery-plan/1", "operation": "permission-matrix", "package": ops.package, "serial": ops.serial, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "dry_run": ops.dry_run,
            "original": original, "confirmations": confirm, "planned_commands": planned,
            "recovery_commands": [f"adb -s {ops.serial} shell pm {'grant' if original[p]['state'] == 'granted' else 'revoke'} {ops.package} {p}" for p in perms],
            "not_restorable_by_tool": UNRESTORABLE}
    if ops.dry_run:
        _persist_plan(ops, plan)
        return {"artifact": {"path": "device/permission-matrix.json", "data": {"schema": BEHAVIOR_SCHEMA, "kind": "permission-matrix", "package": ops.package, "dry_run": True, "plan": plan, "entries": []}},
                "summary": {"permissions": perms, "dry_run": True, "confirmations": {p: {k: c[k] for k in ("state", "declared_in_manifest", "changeable")} for p, c in confirm.items()}, "planned_commands": planned}}
    _sink_required(ops, "permission-matrix")
    _persist_plan(ops, plan)
    start = _snapshot(ops, "device_state_before")
    app_running = bool(start["process"]["running"]) and bool((start["foreground"] or {}).get("is_target_app"))
    entries, restoration = [], {}
    try:
        for p in perms:
            e = {"permission": p, "original": original[p], "steps": []}
            entries.append(e)
            for action in ("revoke", "grant"):
                r = permission_set(ops, p, action, None, declared)
                e["steps"].append({"action": action, "result": r, "snapshot": _snapshot(ops, "device_state_after_" + action)})
            e["behavior_difference_revoked_vs_granted"] = state_difference(e["steps"][0]["snapshot"], e["steps"][1]["snapshot"])
    finally:
        for p in perms:
            try:
                inv = _inventory(ops, "permission_state_restore_check")
                if _runtime_row(inv, p)["state"] != original[p]["state"]:
                    permission_set(ops, p, "grant" if original[p]["state"] == "granted" else "revoke", inv, declared)
                final = _runtime_row(_inventory(ops, "permission_state_final"), p)
                diffs = _sig_differences(original[p], _sig(final))
                state_ok = final["state"] == original[p]["state"]
                restoration[p] = {"state_restored": state_ok, "flags_equal": not any(d["field"] == "flags" for d in diffs), "appop_mode_equal": not any(d["field"] == "appop_mode" for d in diffs),
                                  "differences": diffs, "final": _sig(final), "complete": not diffs}
                ops._check(f"permission_restored({p})", original[p]["state"], final["state"])
            except L.LifecycleError as ex:
                restoration[p] = {"state_restored": False, "error": str(ex), "complete": False}
                ops._check(f"permission_restored({p})", original[p]["state"], f"restore failed: {ex}")
    data = {"schema": BEHAVIOR_SCHEMA, "kind": "permission-matrix", "package": ops.package, "dry_run": False, "app_in_foreground_and_running_at_start": app_running,
            "observation_note": (None if app_running else "the app was not in the foreground or not running when the matrix started: the snapshots show no app behavior, only that the permission state changed"),
            "original": original, "restoration": restoration, "entries": entries, "confirmations": confirm,
            "unrestorable_by_tool": UNRESTORABLE,
            "meaning": "Each snapshot is a read-only picture of the device after the permission change (foreground activity, process, orientation, keyboard, connectivity, visible texts). Revoking a permission stops the app process, so the snapshots show what is on screen afterwards, not how the app behaves while using the feature, and a permission-state change is not a grant/deny flow through the UI.",
            "scope_notes": list(SCOPE_NOTES)}
    return {"artifact": {"path": "device/permission-matrix.json", "data": data},
            "summary": {"permissions": perms, "original": original, "restoration": {p: {k: v[k] for k in ("state_restored", "flags_equal", "appop_mode_equal", "complete") if k in v} for p, v in restoration.items()},
                        "steps": sum(len(e["steps"]) for e in entries)}}


def _setting_put(ops, step, ns, key, value):
    cmd = f"settings delete {ns} {key}" if value is None else f"settings put {ns} {key} {int(value)}"
    return ops._exec(step, ops._fill(L.DEV + 'D "' + cmd + '"\n'), 30, mutating=True)


def _original_setting(snap, key, allow=None):
    """The original value of a setting: an integer, or None when the device reports it absent ("null"). Anything else is refused: no value is invented."""
    raw = (snap.get("settings_raw") or {}).get(key)
    if raw == "null":
        return None
    if raw is not None and raw.lstrip("-").isdigit() and (allow is None or int(raw) in allow):
        return int(raw)
    raise L.LifecycleError("original_setting_unknown", f"the original value of {key} could not be read as {'0 or 1' if allow else 'an integer'} (got {raw!r}): nothing is changed", 70)


def op_device_behavior(ops, scenario):
    """One device-behavior scenario: snapshot, persist the recovery plan, change, snapshot, restore the original state, verify the restore (also when a step fails)."""
    if scenario not in SCENARIOS:
        raise L.LifecycleError("usage_error", f"scenario must be one of {', '.join(SCENARIOS)}", 64)
    before = _snapshot(ops, "device_state_before")
    c = before["connectivity"]
    if scenario == "rotation":
        ao = before["orientation"]["app_requested_orientation"] or ""
        if (before["foreground"] or {}).get("is_target_app") and re.search(r"PORTRAIT|LANDSCAPE", ao):
            raise L.LifecycleError("rotation_blocked_by_app_orientation",
                                   f"the foreground app requests a fixed orientation ({ao}): the display does not follow the user rotation while it is in front, so the scenario would change settings without a result. Nothing was changed.", 64,
                                   {"app_requested_orientation": ao, "user_rotation_mode": before["orientation"]["user_rotation_mode"]})
    plan = {"schema": "me.recovery-plan/1", "operation": "device-behavior", "scenario": scenario, "package": ops.package, "serial": ops.serial, "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "dry_run": ops.dry_run, "not_touched": ["airplane mode", "host networking", "ssh configuration", "unrelated settings"], "not_restorable_by_tool": ["app state lost when the process stops"]}
    o = {}
    if scenario == "rotation":
        o = {"accelerometer_rotation": _original_setting(before, "accelerometer_rotation"), "user_rotation": _original_setting(before, "user_rotation")}
        plan.update(original={k: ("absent" if v is None else v) for k, v in o.items()}, original_display_rotation_degrees=before["orientation"]["current_rotation_degrees"],
                    planned_commands=["wm set-user-rotation lock 1   (writes accelerometer_rotation=0 and user_rotation=1; a plain `settings put` of user_rotation was observed not to rotate this display)"],
                    recovery_commands=[f"adb -s {ops.serial} shell " + (f"settings delete system {k}" if v is None else f"settings put system {k} {v}") for k, v in o.items()])
    elif scenario == "network":
        o = {"wifi_on": _original_setting(before, "wifi_on", (0, 1)), "mobile_data": _original_setting(before, "mobile_data", (0, 1))}
        plan.update(original=o, planned_commands=["svc wifi disable"],
                    recovery_commands=[f"adb -s {ops.serial} shell svc wifi enable"] if o["wifi_on"] == 1 else [],
                    note="Wi-Fi only: mobile data and airplane mode are never changed (mobile data is recorded and verified unchanged); a Wi-Fi that was originally off stays off")
    else:
        plan.update(original={"foreground": before["foreground"]}, planned_commands=["input keyevent KEYCODE_HOME", f"am start -W -n <launcher activity of {ops.package}>"], recovery_commands=[],
                    note="no setting changes; the app is started again")
    rec = {"schema": BEHAVIOR_SCHEMA, "kind": "device-behavior", "scenario": scenario, "package": ops.package, "dry_run": ops.dry_run, "before": before, "plan": plan, "steps": []}
    if ops.dry_run:
        _persist_plan(ops, plan)
        return {"artifact": {"path": "device/device-behavior.json", "data": rec}, "summary": {"scenario": scenario, "dry_run": True, "planned_commands": plan["planned_commands"],
                                                                                              "original": plan.get("original"), "recovery_commands": plan["recovery_commands"]}}
    _sink_required(ops, "device-behavior")
    _persist_plan(ops, plan)
    try:
        if scenario == "background-foreground":
            ops._exec("bg_home", ops._fill(L.DEV + 'D "input keyevent KEYCODE_HOME"\n'), 30, mutating=True)
            ok, bg = ops._poll(lambda: (lambda s: (not (s["foreground"] or {}).get("is_target_app"), s))(_snapshot(ops, "device_state_background")), 15, 1.0)
            rec["steps"].append({"step": "background", "snapshot": bg})
            ops._check("app_not_in_foreground_after_home", True, not (bg["foreground"] or {}).get("is_target_app"))
            lr = ops.launch()
            fg = _snapshot(ops, "device_state_foreground")
            was_running = bool((before["foreground"] or {}).get("is_target_app")) and before["process"]["running"]
            rec["precondition"] = {"app_in_foreground_and_running_at_start": was_running}
            rec["transition_tested"] = ("background_then_resume_of_a_running_app" if was_running else
                                        "not_a_resume: the app was not in the foreground or not running at the start, so HOME acted on another screen and the launch was a cold start")
            rec["steps"].append({"step": "foreground", "launch": lr, "snapshot": fg})
            lo = lr.get("launch_outcome")
            rec["launch_outcome"] = lo                                  # launched_foreground or launched_prompt_pending (a failed or unverified launch fails its own checks)
            ops._check("app_launched_after_home(foreground, or its own permission prompt pending)", True, lo in ("launched_foreground", "launched_prompt_pending"))
            rec["process_kept_across_transition"] = (bg["process"]["pids"] == fg["process"]["pids"] and bool(bg["process"]["pids"])) if was_running else None
            rec["difference_background_vs_foreground"] = state_difference(bg, fg)
        elif scenario == "rotation":
            r = ops._exec("rotation_set_landscape", ops._fill(L.DEV + 'D "wm set-user-rotation lock 1"\n'), 30, mutating=True)
            if re.search(r"Exception|Error|Unknown|not found", (r["stdout"] or "")):
                raise L.LifecycleError("rotation_set_failed", f"wm set-user-rotation refused: {(r['stdout'] or '').strip()[:200]}", 70)
            ok, land = ops._poll(lambda: (lambda s: (s["orientation"]["current_rotation_degrees"] == 90, s))(_snapshot(ops, "device_state_landscape")), 20, 1.0)
            rec["steps"].append({"step": "landscape", "snapshot": land})
            ops._check("orientation_changed_to_landscape", 90, land["orientation"]["current_rotation_degrees"])
            if land["orientation"]["current_rotation_degrees"] != 90:
                rec["rotation_explanation"] = ("the display did not rotate; the window manager's app orientation was " + str(land["orientation"]["app_requested_orientation"]) +
                                               ", user rotation mode " + str(land["orientation"]["user_rotation_mode"]))
            rec["difference_portrait_vs_landscape"] = state_difference(before, land)
        else:
            ops._exec("network_wifi_off", ops._fill(L.DEV + 'D "svc wifi disable"\n'), 30, mutating=True)
            ok, off = ops._poll(lambda: (lambda s: (s["connectivity"]["wifi_on"] == 0, s))(_snapshot(ops, "device_state_offline")), 25, 1.5)
            try:                                                    # the screen WHILE offline (the app's visible response); a failure here never delays the restoration in the finally block
                png = _png(ops, "device_png_offline")
                if png and getattr(ops, "sink", None) is not None:
                    os.makedirs(ops.sink.p("device", "behavior"), exist_ok=True)
                    ops.sink.write_bytes("device/behavior/offline-screenshot.png", png)
                    off["screenshot_file"] = "device/behavior/offline-screenshot.png"
                else:
                    off["screenshot_file"] = None
            except Exception:
                off["screenshot_file"] = None
            rec["steps"].append({"step": "offline", "snapshot": off})
            ops._check("wifi_off", 0, off["connectivity"]["wifi_on"])
            rec["difference_online_vs_offline"] = state_difference(before, off)
    finally:
        try:
            if scenario == "rotation":
                _setting_put(ops, "rotation_restore_user", "system", "user_rotation", o["user_rotation"])
                _setting_put(ops, "rotation_restore_auto", "system", "accelerometer_rotation", o["accelerometer_rotation"])
            elif scenario == "network":
                if o["wifi_on"] == 1:
                    ops._exec("network_wifi_restore", ops._fill(L.DEV + 'D "svc wifi enable"\n'), 30, mutating=True)
            if scenario != "background-foreground":
                key = lambda s: (s["orientation"]["user_rotation"], s["orientation"]["accelerometer_rotation"], s["connectivity"]["wifi_on"], s["connectivity"]["mobile_data"],
                                 s["orientation"]["current_rotation_degrees"])
                ok, after = ops._poll(lambda: (lambda s: (key(s) == key(before), s))(_snapshot(ops, "device_state_restored")), 25, 1.5)
                rec["after_restore"] = after
                rec["restoration"] = {"original": list(key(before)), "now": list(key(after)), "complete": key(after) == key(before), "raw_settings_now": after["settings_raw"]}
                ops._check("device_settings_restored", list(key(before)), list(key(after)))
        except L.LifecycleError as ex:
            rec["restoration"] = {"complete": False, "error": str(ex)}
            ops._check("device_settings_restored", "restored", f"restore failed: {ex}")
    rec["scope_notes"] = ["A snapshot is the device's recorded state, not proof of how the app behaves; the visible texts come from one UI dump."]
    return {"artifact": {"path": "device/device-behavior.json", "data": rec}, "summary": {"scenario": scenario, "dry_run": False, "steps": [s["step"] for s in rec["steps"]], "transition_tested": rec.get("transition_tested"),
                                                                                          "process_kept_across_transition": rec.get("process_kept_across_transition"), "restoration": rec.get("restoration")}}


# ---- guarded answer of ONE system permission prompt -----------------------------------------------------------------------
# `permission-prompt-inspect` (read-only) captures the prompt that is on screen, writes an image whose banner carries a code and records only a salted hash of that
# code. `permission-prompt` (mutating, exact token bound to device, package, permission and choice) re-validates the live prompt, checks the code that Claude read
# from the image and taps exactly one button. Exploration (`explore`, `agent`) never answers a permission dialog; nothing there calls this module.
PROMPT_SCHEMA = "me.prompt-inspection/1"
PROMPT_CHOICES = ("allow", "allow-while-using", "allow-always", "deny", "deny-dont-ask")
PROMPT_BUTTON_IDS = {"allow": "permission_allow_button", "allow-while-using": "permission_allow_foreground_only_button", "allow-always": "permission_allow_always_button",
                     "deny": "permission_deny_button", "deny-dont-ask": "permission_deny_and_dont_ask_again_button"}
PROMPT_BUTTON_TEXTS = {"allow": ("allow",), "allow-while-using": ("allow only while using the app", "while using the app"), "allow-always": ("allow all the time",),
                       "deny": ("deny", "don't allow"), "deny-dont-ask": ("deny & don't ask again", "deny and don't ask again")}
PROMPT_MESSAGE_CATEGORIES = ((r"location information from your media|media collection", "media_storage"), (r"take pictures and record video", "camera"), (r"record audio", "microphone"),
                             (r"device's location|your location|access location", "location"), (r"photos, media,? and files|access photos", "media_storage"), (r"contacts", "contacts"),
                             (r"phone calls", "phone"), (r"\bsms\b", "sms"), (r"calendar", "calendar"), (r"send you notifications", "notifications"),
                             (r"physical activity", "activity_recognition"), (r"vital signs|body sensors", "body_sensors"))
INSPECTION_MAX_AGE_S = 180
_BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")

PROMPT_SCRIPT = L.DEV + r'''
echo "@@resumed"; D "dumpsys activity activities" | grep -E "ResumedActivity" | head -10
echo "@@grant"; D "dumpsys activity activities" | grep -A40 -E "ActivityRecord\{.*GrantPermissionsActivity" | grep -E "ActivityRecord\{|launchedFromPackage|launchedFromUid" | head -30
echo "@@screen"; @ADB@ -s @SER@ exec-out "uiautomator dump /dev/tty" </dev/null 2>&1 | tr -d '\r' | head -c 300000
echo "@@end"
'''
PROMPT_PNG_SCRIPT = r'''
echo "@@png"; @ADB@ -s @SER@ exec-out "screencap -p" </dev/null | base64 -w0
echo
echo "@@end"
'''


def _norm(text):
    return " ".join(html.unescape(text or "").replace("\u2019", "'").lower().split())


def prompt_category(message):
    m = _norm(message)
    for pat, cat in PROMPT_MESSAGE_CATEGORIES:
        if re.search(pat, m):
            return cat
    return None


def parse_prompt(xml_text):
    """What a `uiautomator dump` shows of a system permission dialog: message, page counter ("1 of 2"), the offered buttons with bounds. Never raises."""
    out = {"is_permission_dialog": False, "message": None, "category": None, "page_total": None, "buttons": [], "other_buttons": [], "message_nodes": 0, "problems": []}
    if not xml_text or "<hierarchy" not in xml_text:
        out["problems"].append("no_hierarchy")
        return out
    try:
        root = ET.fromstring(xml_text[xml_text.index("<"):xml_text.rindex(">") + 1])
    except (ET.ParseError, ValueError):
        out["problems"].append("hierarchy_unparsable")
        return out
    ids = {v: k for k, v in PROMPT_BUTTON_IDS.items()}
    for n in root.iter("node"):
        if n.get("package") not in PERMISSION_PACKAGES:
            continue
        rid, text, cls = (n.get("resource-id") or ""), n.get("text") or "", n.get("class") or ""
        suffix = rid.split("/")[-1]
        b = _BOUNDS.search(n.get("bounds") or "")
        box = [int(x) for x in b.groups()] if b else None
        if suffix == "permission_message":
            out["message_nodes"] += 1
            out["message"] = text
        elif suffix == "current_page_text":
            m = re.search(r"(\d+)\s+of\s+(\d+)", text)
            out["page_total"] = int(m.group(2)) if m else out["page_total"]
        elif suffix in ids:
            out["buttons"].append({"choice": ids[suffix], "id": suffix, "text": text, "bounds": box, "center": [(box[0] + box[2]) // 2, (box[1] + box[3]) // 2] if box else None,
                                   "clickable": n.get("clickable") == "true"})
        elif "Button" in cls and text and box:
            out["other_buttons"].append({"id": suffix, "text": text, "bounds": box, "center": [(box[0] + box[2]) // 2, (box[1] + box[3]) // 2]})
    out["is_permission_dialog"] = bool(out["message_nodes"]) and bool(out["buttons"] or out["other_buttons"])
    out["category"] = prompt_category(out["message"]) if out["message"] else None
    return out


def parse_grant_records(resumed_text, grant_text):
    """The package that launched the permission activity (`launchedFromPackage` of its ActivityRecord) and the resumed activity."""
    launched, in_grant = [], False
    for line in (grant_text or "").splitlines():
        if "ActivityRecord{" in line:
            in_grant = "GrantPermissionsActivity" in line
        elif in_grant and "launchedFromPackage=" in line:
            m = re.search(r"launchedFromPackage=(\S+)", line)           # an empty or unreadable value is "unknown", never a crash and never a package
            if m:
                launched.append(m.group(1))
            in_grant = False
    m = re.search(r"ActivityRecord\{\S+ u\d+ (\S+?)/(\S+) t\d+", resumed_text or "")
    return {"launched_from": sorted(set(launched)), "resumed": {"package": m.group(1), "activity": m.group(2)} if m else None}


def prompt_fingerprint(prompt, requesting):
    return hashlib.sha256(json.dumps({"m": _norm(prompt["message"]), "t": prompt["page_total"], "r": requesting, "b": sorted((b["id"], _norm(b["text"])) for b in prompt["buttons"])}, sort_keys=True).encode()).hexdigest()


def _chosen_button(prompt, choice):
    hits = [b for b in prompt["buttons"] if b["choice"] == choice]
    if not hits:                                                           # id not found: a unique button with the exact expected text
        hits = [b for b in prompt["other_buttons"] if _norm(b["text"]) in PROMPT_BUTTON_TEXTS[choice]]
    return hits


def validate_prompt(snap, package, permission, choice):
    """Refuse everything that is not one clear prompt of `package` for `permission` offering `choice`. -> (requesting_package, button)."""
    pr = snap["prompt"]
    if not pr["is_permission_dialog"]:
        raise L.LifecycleError("no_permission_prompt", "no system permission prompt is on the screen" + (f" ({', '.join(pr['problems'])})" if pr["problems"] else ""), 64)
    if pr["message_nodes"] != 1 or (pr["page_total"] or 1) > 1:
        raise L.LifecycleError("ambiguous_prompt", f"the screen shows {pr['message_nodes']} prompt message(s) and a page counter of {pr['page_total']}: only a single, clear prompt is answered", 64)
    who = snap["grant"]["launched_from"]
    if who != [package]:
        raise L.LifecycleError("requesting_package_mismatch", f"the prompt was launched by {who or 'an unknown package'}, not by {package}", 64, {"launched_from": who})
    cat = category_of(permission)
    if pr["category"] is None or pr["category"] != cat:
        raise L.LifecycleError("prompt_permission_mismatch", f"the prompt text {pr['message']!r} is {pr['category'] or 'not recognised'}; {permission} is {cat}", 64)
    hits = _chosen_button(pr, choice)
    if len(hits) != 1 or not hits[0]["center"]:
        raise L.LifecycleError("choice_not_offered", f"the prompt does not offer exactly one button for {choice!r} (offered: {[b['choice'] for b in pr['buttons']]})", 64)
    return who[0], hits[0]


def _prompt_snapshot(ops, step):
    sec = _sections(ops, step, PROMPT_SCRIPT, 90)
    return {"prompt": parse_prompt(sec.get("screen", "")), "grant": parse_grant_records(sec.get("resumed", ""), sec.get("grant", "")), "xml": sec.get("screen", "")}


def _png(ops, step):
    r = ops._exec(step, ops._fill(PROMPT_PNG_SCRIPT), 120)
    raw = P.parse_sections(r["stdout"]).get("png", "").strip()
    try:
        data = base64.b64decode(raw, validate=True)
    except Exception:
        data = b""
    return data if data[:8] == b"\x89PNG\r\n\x1a\n" else None


def _prompt_files(ops, tag, snap, png):
    sink = ops.sink
    os.makedirs(sink.p("device", "prompt"), exist_ok=True)
    files = {}
    if snap is not None:
        files["hierarchy"] = sink.write_bytes(f"device/prompt/{tag}.xml", (snap["xml"] or "").encode("utf-8", "replace"))
    if png:
        files["screenshot"] = sink.write_bytes(f"device/prompt/{tag}.png", png)
    return files


def op_permission_prompt_inspect(ops):
    """Read-only: capture the prompt on the screen as evidence and an image with a code in its banner. The record keeps only a salted hash of the code."""
    if getattr(ops, "sink", None) is None:
        raise L.LifecycleError("recovery_plan_not_persisted", "permission-prompt-inspect writes its evidence into a run directory", 70)
    snap = _prompt_snapshot(ops, "prompt_collect_inspect")
    pr = snap["prompt"]
    rec = {"schema": PROMPT_SCHEMA, "package": ops.package, "serial": ops.serial, "created_at_epoch": time.time(), "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "prompt_present": pr["is_permission_dialog"], "prompt": pr, "requesting": snap["grant"], "scope_notes": [
               "The prompt facts come from one UI dump and the dumpsys record of the activity that launched the permission screen; they are not a guarantee about other windows.",
               "The code is only in the image banner; this file keeps a salted hash of it. Open the image and pass the banner code to `permission-prompt --seen`."]}
    summary = {"prompt_present": pr["is_permission_dialog"], "message": pr["message"], "category": pr["category"], "page_total": pr["page_total"], "launched_from": snap["grant"]["launched_from"],
               "offered": [{"choice": b["choice"], "text": b["text"]} for b in pr["buttons"]] + [{"choice": None, "text": b["text"]} for b in pr["other_buttons"]], "problems": pr["problems"]}
    if not pr["is_permission_dialog"] and snap["grant"]["launched_from"]:
        try:                                                        # hierarchy collection failed but the permission screen is up: keep an independent DIAGNOSTIC image (never an answer authorization)
            dpng = _png(ops, "prompt_png_diagnostic")
        except Exception:
            dpng = None
        if dpng:
            summary["diagnostic_screenshot"] = _prompt_files(ops, "diagnostic", None, dpng)["screenshot"]
            summary["diagnostic_note"] = "UNVERIFIED image: the hierarchy could not be collected, so requester options are not established and nothing can be answered from it"
    if pr["is_permission_dialog"]:
        png = _png(ops, "prompt_png_inspect")
        rec["evidence"] = _prompt_files(ops, "inspect", snap, png)
        if png is None:
            raise L.LifecycleError("view_unavailable", "the prompt screenshot could not be captured: no image to inspect, so no prompt can be answered", 70)
        code = "".join(secrets.choice("ACDEFGHJKLMNPQRSTUVWXYZ2345679") for _ in range(5))
        import me_agent
        os.makedirs(ops.sink.p("views"), exist_ok=True)
        ok, note = me_agent.make_view(png, code, 1, ops.sink.p("views", "P0001.jpg"))
        if not ok:
            raise L.LifecycleError("view_unavailable", f"the viewing image could not be made ({note}); no prompt can be answered without it", 70)
        nonce = secrets.token_hex(8)
        rec.update(view="views/P0001.jpg", nonce=nonce, code_sha256=hashlib.sha256(f"{nonce}:{code}".encode()).hexdigest(), fingerprint=prompt_fingerprint(pr, snap["grant"]["launched_from"]))
        summary.update(view="views/P0001.jpg", next="open the view with the image-reading tool, check the prompt and pass its banner code to permission-prompt --seen")
    return {"artifact": {"path": INSPECTION_ARTIFACT, "data": rec}, "summary": summary}


INSPECTION_ARTIFACT = "device/prompt-inspection.json"                   # the path the inspection operation declares for its record (standalone runs store it exactly here)


def inspection_record_path(ref):
    """THE single reader-side contract. `ref` is the inspection record itself (a file: how a QA run stores it, under whatever audit name its writer chose and reports back) or the directory of a standalone
    inspection run (the record at INSPECTION_ARTIFACT). No other name is ever searched for."""
    ref = ref or ""
    return ref if os.path.isfile(ref) else os.path.join(ref, *INSPECTION_ARTIFACT.split("/"))


def _load_inspection(path, package, serial):
    f = inspection_record_path(path)
    try:
        rec = json.load(open(f))
    except (OSError, ValueError):
        raise L.LifecycleError("inspection_missing", f"--inspection must be the inspection record or a permission-prompt-inspect run directory (no readable {f})", 64)
    if rec.get("schema") != PROMPT_SCHEMA or rec.get("package") != package or rec.get("serial") != serial or not rec.get("prompt_present") or not rec.get("code_sha256"):
        raise L.LifecycleError("inspection_mismatch", "the inspection is not for this device and package, or it recorded no prompt", 64)
    age = time.time() - float(rec.get("created_at_epoch", 0))
    if age > INSPECTION_MAX_AGE_S or age < -5:
        raise L.LifecycleError("stale_inspection", f"the inspection is {int(age)} s old (limit {INSPECTION_MAX_AGE_S} s): inspect the prompt again", 64)
    return rec


def op_permission_prompt(ops, permission, choice, seen, inspection):
    """Answer ONE authorized system permission prompt. Refuses before any tap unless: the inspection is fresh and the code read from its image matches, the
    permission is a requested runtime permission that is not granted, the live prompt is single, was launched by the package, is about this permission's
    category and offers exactly one button for the choice, and the prompt is still the inspected one. Nothing is restored afterwards: the recovery plan lists
    the commands, and permission flags set by the answer cannot be cleared by this tool."""
    if choice not in PROMPT_CHOICES or not PERM_RE.match(permission or ""):
        raise L.LifecycleError("usage_error", f"a permission name and a choice ({', '.join(PROMPT_CHOICES)}) are required", 64)
    rec = _load_inspection(inspection, ops.package, ops.serial)
    if hashlib.sha256(f"{rec['nonce']}:{(seen or '').strip().upper()}".encode()).hexdigest() != rec["code_sha256"]:
        raise L.LifecycleError("view_not_confirmed", "the code does not match the inspected image: open the view and read the banner", 64)
    inv0 = _inventory(ops, "permission_state_before")
    row = _runtime_row(inv0, permission)
    reasons = _changeable(row, permission, None)
    if reasons:
        raise L.LifecycleError("permission_not_changeable", f"{permission}: {'; '.join(reasons)}", 64)
    if row["state"] == "granted":
        raise L.LifecycleError("permission_already_granted", f"{permission} is already granted: no prompt can be pending for it", 64)
    snap = _prompt_snapshot(ops, "prompt_collect_1")
    requesting, button = validate_prompt(snap, ops.package, permission, choice)
    if prompt_fingerprint(snap["prompt"], [requesting]) != rec["fingerprint"]:
        raise L.LifecycleError("stale_prompt", "the prompt on the screen is not the one that was inspected (message, buttons or requesting package changed)", 64)
    want = "granted" if choice.startswith("allow") else "denied"
    before = {"state": row["state"], "decision": row["decision"], "flags": row["flags"], "appop_mode": _sig(row)["appop_mode"]}
    plan = {"schema": "me.recovery-plan/1", "operation": "permission-prompt", "package": ops.package, "serial": ops.serial, "permission": permission, "choice": choice,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "dry_run": ops.dry_run, "original": {permission: _sig(row)},
            "planned_commands": [f"input tap {button['center'][0]} {button['center'][1]}   (button {button['id'] or button['text']!r}: {button['text']!r})"],
            "recovery_commands": [f"adb -s {ops.serial} shell pm {'revoke' if want == 'granted' else 'grant'} {ops.package} {permission}"] if _sig(row)["state"] != want else [],
            "not_restorable_by_tool": UNRESTORABLE + ["answering a prompt through the UI sets the user-set (and, after a repeated denial, user-fixed) permission flags; restoring the state with `pm` does not clear them"]}
    _sink_required(ops, "permission-prompt")
    _persist_plan(ops, plan)
    base = {"schema": BEHAVIOR_SCHEMA, "kind": "permission-prompt", "package": ops.package, "serial": ops.serial, "permission": permission, "choice": choice, "dry_run": ops.dry_run,
            "inspection": {"dir": inspection, "fingerprint": rec["fingerprint"], "age_s": int(time.time() - rec["created_at_epoch"]), "code_verified": True},
            "prompt": snap["prompt"], "requesting_package": requesting, "button": button, "before": before, "plan": plan}
    if ops.dry_run:
        return {"artifact": {"path": "device/permission-prompt.json", "data": base}, "summary": {"dry_run": True, "validated": True, "requesting_package": requesting, "button": {k: button[k] for k in ("id", "text", "center")}}}
    snap2 = _prompt_snapshot(ops, "prompt_collect_2")                      # the screen right before the tap
    if prompt_fingerprint(snap2["prompt"], snap2["grant"]["launched_from"]) != rec["fingerprint"] or snap2["grant"]["launched_from"] != [requesting]:
        raise L.LifecycleError("stale_prompt", "the prompt changed between validation and the tap: nothing was tapped", 64)
    x, y = button["center"]
    ops._exec("prompt_tap", ops._fill(L.DEV + f'D "input tap {int(x)} {int(y)}"\n'), 30, mutating=True)
    ok, after_prompt = ops._poll(lambda: (lambda s: (not s["prompt"]["is_permission_dialog"], s))(_prompt_snapshot(ops, "prompt_after")), 20, 1.5)
    ops._check("prompt_dismissed", True, ok)
    behavior = _snapshot(ops, "device_state_after_prompt")
    png_after = _png(ops, "prompt_png_after")
    row2 = _runtime_row(_inventory(ops, "permission_state_final"), permission)
    after = {"state": row2["state"], "decision": row2["decision"], "flags": row2["flags"], "appop_mode": _sig(row2)["appop_mode"]}
    ops._check(f"permission_state_is_{want}({permission})", want, row2["state"])
    ev = _prompt_files(ops, "after", None, png_after)
    diffs = _sig_differences(_sig(row), _sig(row2))
    base.update(tap={"x": x, "y": y}, dialog_dismissed=ok, after=after, state_as_expected=row2["state"] == want, differences=diffs, app_behavior_after=behavior,
                evidence={"screenshot_after": ev.get("screenshot"), "inspection_view": rec.get("view"), "hierarchy_before": (rec.get("evidence") or {}).get("hierarchy")},
                state_left_as_chosen="the permission state is left as the answer made it; the recovery plan lists the command that restores the state, which needs its own authorization",
                meaning="The answer was given through the real system prompt; the state, flags and app-ops are the device's own record. What the app did afterwards is the visible text of one UI dump, not a verdict on its behavior.",
                scope_notes=list(SCOPE_NOTES))
    return {"artifact": {"path": "device/permission-prompt.json", "data": base},
            "summary": {"permission": permission, "choice": choice, "requesting_package": requesting, "before": before, "after": after, "state_as_expected": row2["state"] == want,
                        "dialog_dismissed": ok, "differences": diffs}}
