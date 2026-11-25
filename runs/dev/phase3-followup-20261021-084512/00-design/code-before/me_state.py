"""Phase 3 state model (me.state/2, me.capture/1, me.transition/1, fingerprint scheme me.fp/2).

Engine-independent and device-free: works on hierarchy XML text plus optional engine facts (keyboard, gesture index).
Every derived fact carries its basis and whether it was observed or inferred; what cannot be known is "unknown".
Fingerprint levels (what each includes and what equality means) are documented in reference/state-discovery.md.
"""
import hashlib, json, re
import xml.etree.ElementTree as ET
from me_engine import BOUNDS_RE, EngineError, element_key

SCHEMA_STATE, SCHEMA_CAPTURE, SCHEMA_TRANSITION, FP_SCHEME = "me.state/2", "me.capture/1", "me.transition/1", "me.fp/2"
CLASSES = ("equivalent", "content-only", "viewport-only", "structural")
DIALOG_RE = re.compile(r"(alertTitle|buttonPanel|parentPanel|customPanel|contentPanel|id/button[123]\b|dialog)", re.I)
SHEET_RE = re.compile(r"(bottom.?sheet|design_bottom_sheet)", re.I)
POPUP_CLASS_RE = re.compile(r"(\.ListView$|PopupWindow|\.MenuPopup|DropDown)", re.I)


def _h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _bounds(n):
    m = BOUNDS_RE.fullmatch(n.get("bounds", ""))
    return [int(x) for x in m.groups()] if m else None


def _flag(n, k):
    return n.get(k) == "true"


# ---- snapshot -----------------------------------------------------------------------------------------------------------
def snapshot(xml_text, package, activity=None, keyboard=None, gesture_index=None):
    """Parse one hierarchy into the engine-independent snapshot used for fingerprints and records.

    keyboard: True/False when an engine query observed it, None when unsupported (recorded as unknown).
    gesture_index: number of controlled scroll gestures applied before this capture, or None when unknown.
    """
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise EngineError(f"hierarchy is not valid XML: {e}")
    disp = [int(root.get("width", 0) or 0), int(root.get("height", 0) or 0)] if root.tag == "hierarchy" else [0, 0]
    rotation = root.get("rotation")
    tops = [c for c in root] if root.tag == "hierarchy" else [root]
    windows = []
    for t in tops:
        pk = t.get("package") or next((d.get("package") for d in t.iter() if d.get("package")), None)
        windows.append({"package": pk, "bounds": _bounds(t), "class": t.get("class", t.tag), "node": t})
    app_windows = [w for w in windows if w["package"] == package]
    window = _window_kind(app_windows, windows, disp, package)

    containers, elements = [], []

    def walk(n, cont):
        if n.get("package") != package:
            for c in n:
                walk(c, cont)
            return
        b = _bounds(n)
        here = cont
        if b and b[2] > b[0] and b[3] > b[1] and n.get("displayed") != "false":
            interactive = _flag(n, "clickable") or _flag(n, "scrollable") or _flag(n, "long-clickable") or _flag(n, "checkable") \
                or n.get("class", "").endswith("EditText")
            text, desc = n.get("text", ""), n.get("content-desc", "")
            if _flag(n, "scrollable"):
                containers.append({"id": len(containers), "class": n.get("class", n.tag), "resource_id": n.get("resource-id", ""),
                                   "bounds": b, "flags": _flags(n)})
                here = len(containers) - 1
            if interactive or text or desc:
                el = {"class": n.get("class", n.tag), "resource_id": n.get("resource-id", ""), "text": text, "desc": desc,
                      "bounds": b, "flags": _flags(n), "checked": _flag(n, "checked"), "enabled": n.get("enabled") != "false",
                      "container": cont, "interactive": interactive}
                el["key"] = element_key({**el, "label": text or desc})
                elements.append(el)
        for c in n:
            walk(c, here)

    for w in app_windows:
        walk(w["node"], None)
    elements.sort(key=lambda e: (e["bounds"][1], e["bounds"][0]))
    snap = {"package": package, "activity": activity, "display": disp, "rotation": rotation, "window": window,
            "keyboard": _keyboard(keyboard), "containers": containers, "elements": elements,
            "gesture_index": gesture_index,
            "other_packages": sorted({w["package"] for w in windows if w["package"] and w["package"] != package})}
    snap["fingerprints"] = fingerprints(snap)
    return snap


def _flags(n):
    return [k for k in ("clickable", "long-clickable", "checkable", "scrollable", "password") if _flag(n, k)] + \
           (["editable"] if n.get("class", "").endswith("EditText") else [])


def _keyboard(k):
    if k is None:
        return {"state": "unknown", "marking": "unknown", "basis": "the engine cannot query the keyboard"}
    return {"state": "shown" if k else "hidden", "marking": "observed", "basis": "engine keyboard query"}


def _window_kind(app_windows, windows, disp, package):
    """Classify the active window. Appium's source contains only the active window, so a partial-size sole window is an
    INFERRED overlay; the basis and its limits are recorded. Never reported as observed."""
    if not app_windows:
        pk = next((w["package"] for w in windows if w["package"]), None)
        return {"kind": "other_package", "marking": "observed", "package": pk,
                "basis": "no node of the target package in the page source"}
    w = app_windows[0]
    b, W, H = w["bounds"], disp[0], disp[1]
    if not b or not W or not H:
        return {"kind": "unknown", "marking": "unknown", "basis": "window bounds or display size missing"}
    full = (b[2] - b[0]) >= 0.98 * W and (b[3] - b[1]) >= 0.9 * H
    if full and len(app_windows) == 1:
        return {"kind": "main", "marking": "inferred", "basis": "window covers the display", "bounds": b}
    ids = " ".join(d.get("resource-id", "") + " " + d.get("class", "") for d in w["node"].iter())
    if SHEET_RE.search(ids) or (b[3] >= 0.95 * H and b[1] > 0.2 * H and (b[2] - b[0]) >= 0.9 * W):
        kind, basis = "bottom_sheet", "partial window anchored at the display bottom"
    elif DIALOG_RE.search(ids):
        kind, basis = "dialog", "partial window with dialog panel ids"
    elif any(POPUP_CLASS_RE.search(d.get("class", "")) for d in w["node"].iter()):
        kind, basis = "popup_menu", "partial window containing a list/popup class"
    else:
        kind, basis = "partial_window", "partial window of unknown role"
    return {"kind": kind, "marking": "inferred", "basis": basis, "bounds": b}


# ---- fingerprints -------------------------------------------------------------------------------------------------------
def _structural(e):
    return (e["class"], e["resource_id"], tuple(sorted(e["flags"])))


def _content(e):
    return (e["class"], e["resource_id"], e["text"], e["desc"], e["checked"], e["enabled"])


def fingerprints(s):
    """me.fp/2 levels. L1 structure, L2 content, L3 viewport; plus the two digests used to classify pairs."""
    outside = [e for e in s["elements"] if e["container"] is None]
    inside = [e for e in s["elements"] if e["container"] is not None]
    win = s["window"]["kind"]
    kb = "shown" if s["keyboard"]["state"] == "shown" else "not_shown"      # unknown counts as not shown
    l1 = _h([s["package"], s["activity"] or "", win, kb, sorted(_structural(e) for e in outside),
             sorted(_structural(c) for c in s["containers"])])
    outside_content = _h(sorted(_content(e) for e in outside))
    viewport = _h(sorted(_content(e) for e in inside))
    l2 = _h([l1, outside_content, viewport])
    ordered = [[e["key"] for e in inside if e["container"] == c["id"]] for c in s["containers"]]
    l3 = _h([l2, ordered, s["gesture_index"]])
    return {"scheme": FP_SCHEME, "l1": l1, "l2": l2, "l3": l3, "content_outside": outside_content, "viewport": viewport}


def classify(a, b):
    """Compare two snapshots (or capture records). Returns {class, levels_equal, reasons}. Classes:
    structural (L1 differs), content-only (same L1, outside-container content differs), viewport-only (same L1 and
    outside content, scroll-container items or gesture index differ), equivalent (all equal). Class `unknown` when a
    side has no fingerprints."""
    fa, fb = a.get("fingerprints"), b.get("fingerprints")
    if not fa or not fb or fa.get("scheme") != FP_SCHEME or fb.get("scheme") != FP_SCHEME:
        return {"class": "unknown", "levels_equal": {}, "reasons": ["a side has no me.fp/2 fingerprints"]}
    eq = {k: fa[k] == fb[k] for k in ("l1", "l2", "l3")}
    reasons = []
    if not eq["l1"]:
        cls = "structural"
        reasons.append("L1 differs")
    elif fa["content_outside"] != fb["content_outside"]:
        cls = "content-only"
        reasons.append("same L1; content outside scroll containers differs")
    elif not eq["l3"]:
        cls = "viewport-only"
        reasons.append("same L1 and outside content; scroll-container items, their order or the gesture index differ")
    else:
        cls = "equivalent"
    return {"class": cls, "levels_equal": eq, "reasons": reasons}


def diff_summary(a, b, limit=10):
    """Human-readable difference between two snapshots (for the compare command)."""
    ka, kb = {e["key"] for e in a["elements"]}, {e["key"] for e in b["elements"]}
    name = {e["key"]: (e["text"] or e["desc"] or e["resource_id"] or e["class"]) for e in a["elements"] + b["elements"]}
    return {"only_in_a": sorted(name[k] for k in ka - kb)[:limit], "only_in_b": sorted(name[k] for k in kb - ka)[:limit],
            "window_a": a["window"]["kind"], "window_b": b["window"]["kind"],
            "activity_a": a["activity"], "activity_b": b["activity"],
            "keyboard_a": a["keyboard"]["state"], "keyboard_b": b["keyboard"]["state"]}


# ---- scroll position ----------------------------------------------------------------------------------------------------
def scroll_position(before, after, gesture_index):
    """Position is never read from the device (UiAutomator exposes no offset). Recorded: the controlled gesture index and,
    when the visible items of a container overlap between two captures, an anchor-based approximation."""
    pos = {"status": "gesture_index" if gesture_index is not None else "unknown", "gesture_index": gesture_index,
           "exact_offset": "unknown"}
    if before and after:
        by = {e["key"]: e["bounds"] for e in before["elements"] if e["container"] is not None}
        shifts = [by[e["key"]][1] - e["bounds"][1] for e in after["elements"] if e["container"] is not None and e["key"] in by]
        if shifts:
            pos["approximate_shift_px"] = sorted(shifts)[len(shifts) // 2]
            pos["approximation"] = "median vertical shift of items visible in both captures (anchor-based, pixels, may repeat for similar items)"
        else:
            pos["approximation"] = "no shared item between the captures; shift unknown"
    return pos


# ---- records ------------------------------------------------------------------------------------------------------------
def evidence(run, rel, data):
    """Write evidence bytes under the run directory and return {path, sha256, bytes}."""
    if data is None:
        return None
    run.write_bytes(rel, data)
    return {"path": rel, "sha256": sha256_bytes(data), "bytes": len(data)}


def capture_record(cid, snap, ts, source, device, screenshot, hierarchy, gesture=None, note=None):
    """me.capture/1: one observation with its own evidence. Created for every observation, even an equivalent recapture."""
    return {"schema": SCHEMA_CAPTURE, "id": cid, "ts": ts, "source": source, "device": device,
            "package": snap["package"], "activity": snap["activity"], "display": snap["display"], "rotation": snap["rotation"],
            "window": snap["window"], "keyboard": snap["keyboard"], "other_packages": snap["other_packages"],
            "scroll": {"containers": [{k: c[k] for k in ("id", "class", "resource_id", "bounds")} for c in snap["containers"]],
                       "gesture_index": snap["gesture_index"], "gesture": gesture,
                       "position": scroll_position(None, None, snap["gesture_index"])},
            "element_count": len(snap["elements"]), "elements": [{k: v for k, v in e.items() if k != "interactive"} for e in snap["elements"]],
            "fingerprints": snap["fingerprints"], "evidence": {"screenshot": screenshot, "hierarchy": hierarchy},
            "note": note}


def transition_record(tid, action, frm, to, outcome, ts, cmp_=None, kind=None):
    """me.transition/1: action, before/after captures (each with its own evidence), kind and the comparison class."""
    return {"schema": SCHEMA_TRANSITION, "id": tid, "ts": ts, "action": action, "from_capture": frm, "to_capture": to,
            "outcome": outcome, "kind": kind, "comparison": cmp_}


def transition_kind(a, b):
    """Describe what a transition changed between two snapshots (inferred from the two captures)."""
    k = []
    if a["activity"] != b["activity"]:
        k.append("activity_changed")
    if a["window"]["kind"] != b["window"]["kind"]:
        k.append(f"window_{a['window']['kind']}_to_{b['window']['kind']}")
    if a["keyboard"]["state"] != b["keyboard"]["state"]:
        k.append(f"keyboard_{a['keyboard']['state']}_to_{b['keyboard']['state']}")
    c = classify(a, b)["class"]
    return k or ([] if c == "equivalent" else [c]) or ["none"]


# ---- reading records (v2 and historical v1) ---------------------------------------------------------------------------
def load_snapshot(path, package=None, activity=None):
    """Snapshot from a hierarchy XML file, a me.capture/1 file or a me.state/2 / v1 state file (via its preserved hierarchy).
    Read-only; never contacts a device."""
    import os
    p = str(path)
    if p.endswith(".xml"):
        if not package:
            raise EngineError("package is required to read a bare hierarchy file")
        return snapshot(open(p, encoding="utf-8").read(), package, activity)
    rec = json.load(open(p, encoding="utf-8"))
    schema = rec.get("schema", "me.state/1")
    if schema == SCHEMA_CAPTURE or (schema == SCHEMA_STATE and rec.get("fingerprints")):
        # v2 records carry the fingerprints; the hierarchy is still re-parsed so differences can be listed
        hier = (rec.get("evidence") or {}).get("hierarchy") or (rec.get("evidence") or {}).get("hierarchy_path")
        base = _run_root(p)
        if hier and os.path.exists(os.path.join(base, hier["path"] if isinstance(hier, dict) else hier)):
            hp = os.path.join(base, hier["path"] if isinstance(hier, dict) else hier)
            s = snapshot(open(hp, encoding="utf-8").read(), rec["package"], rec.get("activity"),
                         {"shown": True, "hidden": False}.get((rec.get("keyboard") or {}).get("state")),
                         (rec.get("scroll") or {}).get("gesture_index"))
            s["source_record"] = {"schema": schema, "id": rec.get("id")}
            return s
        raise EngineError(f"{p}: the preserved hierarchy evidence is missing")
    # v1 state: re-derive from the preserved hierarchy
    hier = rec.get("hierarchy")
    if not hier:
        raise EngineError(f"{p}: v1 state without a preserved hierarchy cannot be compared")
    hp = os.path.join(_run_root(p), hier)
    if not os.path.exists(hp):
        raise EngineError(f"{p}: hierarchy file {hier} not found")
    s = snapshot(open(hp, encoding="utf-8").read(), rec["package"], rec.get("activity"))
    s["source_record"] = {"schema": "me.state/1", "id": rec.get("id")}
    return s


def _run_root(record_path):
    import os
    d = os.path.dirname(os.path.abspath(record_path))
    return os.path.dirname(d)
