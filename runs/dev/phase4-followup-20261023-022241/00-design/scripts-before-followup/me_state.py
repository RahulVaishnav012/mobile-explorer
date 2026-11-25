"""Phase 3 state model (me.state/2, me.capture/1, me.transition/1, fingerprint scheme me.fp/2).

Engine-independent and device-free: works on hierarchy XML text plus optional engine facts (keyboard, gesture index).
Every derived fact carries its basis and whether it was observed or inferred; what cannot be known is "unknown".
Fingerprint levels (what each includes and what equality means) are documented in reference/state-discovery.md.
"""
import hashlib, json, re
import xml.etree.ElementTree as ET
from me_engine import BOUNDS_RE, EngineError, element_key

SCHEMA_STATE, SCHEMA_CAPTURE, SCHEMA_TRANSITION, FP_SCHEME = "me.state/2", "me.capture/1", "me.transition/1", "me.fp/3"
CLASSES = ("equivalent", "content-only", "viewport-only", "structural")
DIALOG_STRONG_RE = re.compile(r"(alertTitle|buttonPanel|parentPanel|customPanel|contentPanel|id/button[123]$|id/message$)", re.I)
DIALOG_WEAK_RE = re.compile(r"dialog", re.I)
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
def snapshot(xml_text, package, activity=None, keyboard=None, gesture_index=None, keyboard_check=None):
    """Parse one hierarchy into the engine-independent snapshot used for fingerprints and records.

    keyboard: True/False when an engine query observed it, None when unsupported (recorded as unknown).
    keyboard_check: an independent second source (True/False/None); disagreement makes the keyboard state unknown.
    gesture_index: net controlled scroll gestures before this capture (evidence of how it was reached; NEVER part of a fingerprint).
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
            "keyboard": _keyboard(keyboard, keyboard_check), "containers": containers, "elements": elements,
            "gesture_index": gesture_index,
            "other_packages": sorted({w["package"] for w in windows if w["package"] and w["package"] != package})}
    snap["fingerprints"] = fingerprints(snap)
    return snap


def _flags(n):
    return [k for k in ("clickable", "long-clickable", "checkable", "scrollable", "password") if _flag(n, k)] + \
           (["editable"] if n.get("class", "").endswith("EditText") else [])


def _keyboard(k, check=None):
    """Keyboard state. `observed` comes from an engine query; an independent second source (when supported) can confirm it.
    Two sources that disagree give `unknown` (never a guess); one source is observed with that single basis."""
    if k is None and check is None:
        return {"state": "unknown", "marking": "unknown", "basis": "no keyboard query is supported", "sources": {}}
    src = {"engine_query": k, "independent_check": check}
    if k is not None and check is not None and k != check:
        return {"state": "unknown", "marking": "unknown", "basis": "the two keyboard sources disagree", "sources": src}
    v = k if k is not None else check
    basis = "engine keyboard query" if check is None else ("independent system check only" if k is None else "engine query confirmed by an independent system check")
    return {"state": "shown" if v else "hidden", "marking": "observed", "basis": basis, "sources": src}


def _window_kind(app_windows, windows, disp, package):
    """Classify the active window. Appium's source contains only the active window, so a partial-size sole window is an
    INFERRED overlay; `signals` lists what supports it and `confidence` is strong only for explicit alert-panel ids. A dialog
    is reported only on strong signals; weaker ones stay `partial_window` with the weak signal noted. A full-screen window is
    `main`, so a dialog-themed full-screen activity cannot be told apart from a normal screen (stated limit)."""
    if not app_windows:
        pk = next((w["package"] for w in windows if w["package"]), None)
        return {"kind": "other_package", "marking": "observed", "package": pk, "confidence": "observed",
                "basis": "no node of the target package in the page source", "signals": []}
    w = app_windows[0]
    b, W, H = w["bounds"], disp[0], disp[1]
    if not b or not W or not H:
        return {"kind": "unknown", "marking": "unknown", "confidence": "none", "signals": [],
                "basis": "window bounds or display size missing", "missing": [m for m, v in (("window bounds", b), ("display size", W and H)) if not v]}
    full = (b[2] - b[0]) >= 0.98 * W and (b[3] - b[1]) >= 0.9 * H
    if full and len(app_windows) == 1:
        return {"kind": "main", "marking": "inferred", "confidence": "moderate", "basis": "window covers the display", "bounds": b, "signals": ["full_size_window"]}
    ids = [d.get("resource-id", "") for d in w["node"].iter()]
    classes = [d.get("class", "") for d in w["node"].iter()]
    sig = []
    strong = [i for i in ids if DIALOG_STRONG_RE.search(i)]
    weak = [i for i in ids if DIALOG_WEAK_RE.search(i)]
    sheet_id = [i for i in ids + classes if SHEET_RE.search(i)]
    bottom = b[3] >= 0.95 * H and b[1] > 0.2 * H and (b[2] - b[0]) >= 0.9 * W
    if sheet_id:
        kind, conf, sig = "bottom_sheet", "strong", ["bottom_sheet_id_or_class"]
    elif strong:
        kind, conf, sig = "dialog", "strong", ["alert_panel_ids:" + ",".join(sorted(set(i.split("/")[-1] for i in strong))[:4]), "partial_window"]
    elif bottom:
        kind, conf, sig = "bottom_sheet", "weak", ["partial_window_anchored_at_bottom", "no explicit sheet id"]
    elif any(POPUP_CLASS_RE.search(c) for c in classes):
        kind, conf, sig = "popup_menu", "moderate", ["partial_window", "list_or_popup_class"]
    else:
        kind, conf, sig = "partial_window", "none", ["partial_window"] + (["weak_signal_dialog_in_id"] if weak else [])
    return {"kind": kind, "marking": "inferred", "confidence": conf, "signals": sig, "bounds": b,
            "basis": "partial-size sole window: " + ", ".join(sig)}


# ---- fingerprints -------------------------------------------------------------------------------------------------------
def _structural(e):
    return (e["class"], e["resource_id"], tuple(sorted(e["flags"])))


def _content(e):
    return (e["class"], e["resource_id"], e["text"], e["desc"], e["checked"], e["enabled"])


def fingerprints(s):
    """me.fp/3 levels. L1 structure, L2 content, L3 viewport (items and their order). The gesture history is evidence of how a
    screen was reached and is NOT part of any level. `parts` keeps the components separately so a comparison can use only the
    information both sides actually have (missing metadata is then reported, not turned into a structural difference)."""
    outside = [e for e in s["elements"] if e["container"] is None]
    inside = [e for e in s["elements"] if e["container"] is not None]
    win = s["window"]["kind"]
    kbs = s["keyboard"]["state"]
    kb = "shown" if kbs == "shown" else "not_shown"                          # unknown counts as not shown in L1
    structure = _h([sorted(_structural(e) for e in outside), sorted(_structural(c) for c in s["containers"])])
    l1 = _h([s["package"], s["activity"] or "", win, kb, structure])
    outside_content = _h(sorted(_content(e) for e in outside))
    viewport = _h(sorted(_content(e) for e in inside))
    l2 = _h([l1, outside_content, viewport])
    ordered = [[e["key"] for e in inside if e["container"] == c["id"]] for c in s["containers"]]
    order = _h(ordered)
    l3 = _h([l2, order])
    parts = {"package": s["package"], "activity": s["activity"], "window": win, "keyboard": kbs, "structure": structure,
             "containers": len(s["containers"]), "viewport_items": len(inside)}
    return {"scheme": FP_SCHEME, "l1": l1, "l2": l2, "l3": l3, "content_outside": outside_content, "viewport": viewport,
            "order": order, "parts": parts}


def classify(a, b):
    """Compare two snapshots or capture records using only the information both sides have.

    Classes: structural (an observed difference in package, activity, window kind, observed keyboard or element structure),
    content-only (same structure, content outside scroll containers differs), viewport-only (same structure and outside content;
    the items in a scroll container or their order differ), equivalent, unknown (evidence insufficient).
    Missing metadata (window kind, activity or keyboard unavailable on a side) is never a difference: it is listed in `missing`
    and the result is `qualified`. An overlay on one side against an unknown window on the other is `unknown`. Scroll
    containers that expose no items on both sides leave the viewport undecidable (`unknown`). Gesture history is not used.
    `differs_in` lists every content component that differs (the class reports the first by priority: outside content, then viewport)."""
    fa, fb = a.get("fingerprints"), b.get("fingerprints")
    if not fa or not fb or fa.get("scheme") != FP_SCHEME or fb.get("scheme") != FP_SCHEME:
        return {"class": "unknown", "qualified": True, "missing": ["fingerprints"], "levels_equal": {},
                "reasons": [f"a side has no {FP_SCHEME} fingerprints (re-read the record's hierarchy to recompute)"]}
    pa, pb = fa["parts"], fb["parts"]
    eq = {k: fa[k] == fb[k] for k in ("l1", "l2", "l3")}
    out = {"class": None, "qualified": False, "missing": [], "levels_equal": eq, "reasons": []}

    # every content component that differs, whatever the class: a counter outside a list does not hide a viewport difference
    out["differs_in"] = [n for n, k in (("outside_content", "content_outside"), ("viewport_items", "viewport"), ("viewport_order", "order")) if fa[k] != fb[k]]

    def done(cls, why):
        out["class"] = cls
        out["reasons"].append(why)
        out["qualified"] = bool(out["missing"])
        return out
    if pa["package"] != pb["package"]:
        return done("structural", "observed: different package")
    if pa["structure"] != pb["structure"]:
        return done("structural", "observed: element structure differs (fields present on both sides)")
    for field, label in (("activity", "activity"), ("window", "window kind"), ("keyboard", "keyboard state")):
        x, y = pa[field], pb[field]
        known_x, known_y = x not in (None, "unknown"), y not in (None, "unknown")
        if known_x and known_y:
            if x != y:
                return done("structural", f"observed difference in {label}: {x} vs {y}" + (" (window kinds are inferred)" if field == "window" else ""))
        elif known_x or known_y:
            out["missing"].append(f"{label} unavailable on {'side b' if known_x else 'side a'}")
            other = x if known_x else y
            if field == "window" and other != "main":
                out["reasons"].append(f"the known window is {other}; the other side's window kind is unknown")
                return done("unknown", "an overlay cannot be compared with an unknown window")
        else:
            out["missing"].append(f"{label} unavailable on both sides")
    if fa["content_outside"] != fb["content_outside"]:
        return done("content-only", "same structure; content outside scroll containers differs")
    both_empty = pa["containers"] and pb["containers"] and pa["viewport_items"] == 0 and pb["viewport_items"] == 0
    if fa["viewport"] != fb["viewport"] or fa["order"] != fb["order"]:
        return done("viewport-only", "same structure and outside content; scroll-container items or their order differ")
    if both_empty:
        out["missing"].append("scroll-container items (none exposed on either side)")
        return done("unknown", "the scroll containers expose no items, so the viewport cannot be compared")
    return done("equivalent", "same structure, content and viewport on the information both sides have")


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
    """The device offset is never readable (UiAutomator exposes none): `exact_offset` is always unknown.
    `gesture_index` is the net controlled gestures since the last navigation: history, not position. Between two captures an
    anchor-based approximation is given ONLY when it is trustworthy:
    - anchors are items present in both captures whose key occurs exactly once in each (repeated labels are ambiguous) and
      that are not clipped by the scroll container's edge in either capture;
    - all anchors must agree on the vertical shift within 2 px; otherwise the shift is `unknown` (inconsistent);
    - the result is a pixel shift between the two captures, never an absolute offset, and says nothing about content that
      was visible in neither capture."""
    pos = {"status": "unknown", "gesture_index": gesture_index, "exact_offset": "unknown"}
    if gesture_index is not None:
        pos["status"] = "gesture_history"
    if before and after:
        def uniq(snap):
            """Anchors: items whose key occurs once and that are NOT clipped by the container edge (a clipped item reports
            a truncated height, so its top edge says nothing about the scroll distance)."""
            seen, bad = {}, set()
            for e in snap["elements"]:
                if e["container"] is None:
                    continue
                if e["key"] in seen:
                    bad.add(e["key"])
                cl, ct, cr, cb = snap["containers"][e["container"]]["bounds"]
                clipped = e["bounds"][1] <= ct or e["bounds"][3] >= cb
                seen[e["key"]] = None if clipped else e["bounds"]
            return {k: v for k, v in seen.items() if k not in bad and v is not None}
        ua, ub = uniq(before), uniq(after)
        shifts = [ua[k][1] - ub[k][1] for k in ua if k in ub]
        if not shifts:
            pos.update(shift_px="unknown", approximation="no unique shared item between the captures")
        elif max(shifts) - min(shifts) > 2:
            pos.update(shift_px="unknown", approximation=f"anchors disagree on the shift ({min(shifts)}..{max(shifts)} px)", anchors=len(shifts))
        else:
            pos.update(shift_px=shifts[0], anchors=len(shifts), approximation="vertical shift of unique items present in both captures (relative, pixels); positive = items moved up (before.top - after.top)")
    return pos


# ---- records ------------------------------------------------------------------------------------------------------------
def evidence(run, rel, data):
    """Write evidence bytes under the run directory and return {path, sha256, bytes}."""
    if data is None:
        return None
    run.write_bytes(rel, data)
    return {"path": rel, "sha256": sha256_bytes(data), "bytes": len(data)}


def capture_record(cid, snap, ts, source, device, screenshot, hierarchy, gesture=None, note=None, previous=None):
    """me.capture/1: one observation with its own evidence. Created for every observation, even an equivalent recapture."""
    return {"schema": SCHEMA_CAPTURE, "id": cid, "ts": ts, "source": source, "device": device,
            "package": snap["package"], "activity": snap["activity"], "display": snap["display"], "rotation": snap["rotation"],
            "window": snap["window"], "keyboard": snap["keyboard"], "other_packages": snap["other_packages"],
            "scroll": {"containers": [{k: c[k] for k in ("id", "class", "resource_id", "bounds")} for c in snap["containers"]],
                       "gesture_index": snap["gesture_index"], "gesture": gesture,
                       "position": scroll_position(previous, snap if previous else None, snap["gesture_index"])},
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
                         _kb_engine(rec.get("keyboard")), (rec.get("scroll") or {}).get("gesture_index"), _kb_check(rec.get("keyboard")))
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


def _kb_engine(k):
    """Engine-query value stored in a capture record (older records: derived from the state)."""
    k = k or {}
    src = k.get("sources")
    if src is not None:
        return src.get("engine_query")
    return {"shown": True, "hidden": False}.get(k.get("state"))


def _kb_check(k):
    return ((k or {}).get("sources") or {}).get("independent_check")


def scroll_motion(before, after, ci_before, ci_after):
    """Did a scroll gesture move the items of ONE container? Decided from items present in both captures (unique keys, not clipped by
    the container edge): any anchor that moved vertically or horizontally = moved; all anchors still = not moved (a counter that changes
    inside a row does not count as motion). Without shared anchors the exact item lists are compared (a full page jump).
    Returns {"moved": True|False, "dy": int|None, "dx": int|None, "anchors": n, "basis": str}."""
    def anchors(snap, ci):
        seen, bad = {}, set()
        cb = snap["containers"][ci]["bounds"]
        for e in snap["elements"]:
            if e["container"] != ci:
                continue
            if e["key"] in seen:
                bad.add(e["key"])
            clipped = e["bounds"][1] <= cb[1] or e["bounds"][3] >= cb[3] or e["bounds"][0] <= cb[0] or e["bounds"][2] >= cb[2]
            seen[e["key"]] = None if clipped else e["bounds"]
        return {k: v for k, v in seen.items() if k not in bad and v is not None}
    ua, ub = anchors(before, ci_before), anchors(after, ci_after)
    shared = [k for k in ua if k in ub]
    if shared:
        dys = [ua[k][1] - ub[k][1] for k in shared]
        dxs = [ua[k][0] - ub[k][0] for k in shared]
        moved = any(abs(v) > 2 for v in dys + dxs)
        return {"moved": moved, "dy": dys[0] if len(set(dys)) == 1 else None, "dx": dxs[0] if len(set(dxs)) == 1 else None,
                "anchors": len(shared), "basis": "shared unique unclipped items " + ("moved" if moved else "did not move")}
    ia = [(e["class"], e["resource_id"], e["text"], e["desc"]) for e in before["elements"] if e["container"] == ci_before]
    ib = [(e["class"], e["resource_id"], e["text"], e["desc"]) for e in after["elements"] if e["container"] == ci_after]
    return {"moved": ia != ib, "dy": None, "dx": None, "anchors": 0, "basis": "no shared anchor; exact item lists compared"}
