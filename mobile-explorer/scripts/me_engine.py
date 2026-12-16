"""Engine-adapter interface and engine-independent helpers.

The exploration core (me_explorer.py) imports ONLY this module, never an engine module, so engines (Appium first;
Maestro and Mobile MCP later, ADR-ME-015) can be swapped without redesigning the explorer.
"""
import hashlib, json, re
import xml.etree.ElementTree as ET


class EngineError(Exception):
    """The engine session or an engine command failed.
    `dispatched` (Phase 16): True when the adapter can PROVE the command reached the device, False when it can PROVE it did not, None (default) when it cannot tell.
    Only an adapter that can prove non-dispatch sets False (see NotDispatched); every other failure of a device action is an unknown delivery."""
    dispatched = None


class NotDispatched(EngineError):
    """The command was refused or failed BEFORE anything was sent to the device (proven by the adapter): the action is `not_dispatched_proven`, never an unknown delivery."""
    dispatched = False


class ObservationDeadline(EngineError):
    """A read-only observation had no time left in its window (raised before a call is made) or a call timed out at the remaining deadline. Never a delivery statement."""


class UIEngine:
    """Interface every UI-automation adapter implements. All methods act on the device protected by the run's lock."""
    name = "abstract"

    def open(self, package, activity):          # start the engine session for the target app
        raise NotImplementedError

    def observe(self):                          # -> dict(package, activity, elements[], hierarchy_xml)
        raise NotImplementedError

    def tap(self, element):                     # tap the element (centre of its bounds)
        raise NotImplementedError

    def back(self):                             # press BACK
        raise NotImplementedError

    def activate(self, package):                # bring the target app to the foreground (no restart, no data clearing)
        raise NotImplementedError

    def screenshot(self):                       # -> PNG bytes
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    # ---- Phase 3 additions (defaults mean "unsupported"; callers record unknown) --------------------------------------
    def window_info(self, deep=True):           # -> {"keyboard": True|False|None}; None = the engine cannot tell; deep=False skips independent cross-checks
        return {"keyboard": None}

    def scroll(self, container, direction="down", percent=0.6):   # one controlled gesture inside container bounds
        raise EngineError(f"{self.name} engine does not support scrolling")

    def swipe(self, surface, direction, percent=0.6):            # a swipe interaction on a bound surface (not a container scroll); may dismiss, delete or refresh
        raise EngineError(f"{self.name} engine does not support swiping")

    def long_press(self, element, duration_ms=1000):             # press and hold the element for duration_ms; never selects what appears
        raise EngineError(f"{self.name} engine does not support long-press")

    def reconnect_session(self):
        """Re-establish this engine's own device session after a transport failure (default: not supported, so no retry is possible)."""
        return False

    def app_state(self, package):
        """Read-only process state of `package` when the engine can tell: 'not_installed', 'not_running', 'background', 'foreground'; None = unknown (default). Never a device action."""
        return None

    def release_session(self):
        """Release the engine's own device session around a guarded operation that needs the screen dump. Default: nothing to release (simulated engines)."""
        return False

    def resume_session(self):
        return False

    def supports(self, action):                 # capability discovery: True when the adapter implements the action (a base-class stub does not count)
        m = {"tap": "tap", "back": "back", "input": "input_text", "scroll": "scroll", "swipe": "swipe", "long_press": "long_press"}.get(action)
        if m is None:
            return False
        impl = getattr(type(self), m, None)
        base = getattr(UIEngine, m, None)
        return impl is not None and impl is not base

    def device_info(self):                      # -> portable device/Android metadata (no serial, no host data)
        return {}

    def input_text(self, element, text, account=False):        # focus the field and type a synthetic ASCII value; never submits (no Enter); opt-in via an input policy
        raise EngineError(f"{self.name} engine does not support text input")


BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def element_key(el):
    """Stable identity of an element across scrolls/reorders: class, resource id, text, description and label (not bounds)."""
    raw = "|".join(str(el.get(k, "")) for k in ("class", "resource_id", "text", "desc", "label"))
    return hashlib.sha1(raw.encode()).hexdigest()[:10]


TOGGLE_CLASS_RE = re.compile(r"(^|\.)(\w*Switch\w*|ToggleButton|CheckBox\w*|RadioButton\w*|CheckedTextView|CompoundButton)$")


def _is_toggle(n):
    """True for a control that changes a setting/state when tapped: Android marks such widgets checkable, and they use well-known
    classes. A clickable container (a settings row) that holds one counts too. Generic Android metadata only."""
    for d in n.iter():
        if d.get("checkable") == "true" or TOGGLE_CLASS_RE.search(d.get("class", "")):
            return True
    return False


def parse_hierarchy(xml_text, target_package):
    """Parse a UiAutomator-style hierarchy. Returns (foreground_package, elements).

    elements: interactive nodes (clickable, scrollable or text input) of the TARGET package only, displayed and with
    non-empty bounds, in reading order (top-to-bottom, left-to-right). System UI and other packages are ignored.
    """
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise EngineError(f"hierarchy is not valid XML: {e}")
    packages, els = {}, []
    for n in root.iter():
        pkg = n.get("package")
        if pkg:
            packages[pkg] = packages.get(pkg, 0) + 1
        if pkg != target_package:
            continue
        m = BOUNDS_RE.fullmatch(n.get("bounds", ""))
        if not m:
            continue
        l, t, r, b = (int(x) for x in m.groups())
        if r <= l or b <= t or n.get("displayed") == "false":
            continue
        cls = n.get("class", n.tag)
        interactive = n.get("clickable") == "true" or n.get("scrollable") == "true" or cls.endswith("EditText")
        if not interactive:
            continue
        # label: what a person sees on the element. A text-less clickable container (menu item, list row) takes the
        # text of its descendants, so the safety policy and de-duplication can tell such elements apart.
        label = (n.get("text", "") or n.get("content-desc", "")).strip()
        if not label:
            parts = [(d.get("text") or d.get("content-desc") or "").strip() for d in n.iter() if d is not n]
            label = " ".join(p for p in parts if p)[:120]
        els.append({"class": cls, "resource_id": n.get("resource-id", ""), "text": n.get("text", ""), "label": label,
                    "desc": n.get("content-desc", ""), "bounds": [l, t, r, b], "clickable": n.get("clickable") == "true",
                    "enabled": n.get("enabled") != "false", "scrollable": n.get("scrollable") == "true",
                    "editable": cls.endswith("EditText"), "toggle": _is_toggle(n)})
    els.sort(key=lambda e: (e["bounds"][1], e["bounds"][0]))
    for e in els:
        e["key"] = element_key(e)
    if target_package in packages:
        fg = target_package
    else:
        others = {p: c for p, c in packages.items() if p != "com.android.systemui"}
        fg = max(others, key=others.get) if others else (next(iter(packages), None))
    return fg, els


def fingerprint(package, activity, elements):
    """Identity of a UI state: package, activity (when known) and interactive elements of the target package."""
    sig = sorted((e["class"], e["resource_id"], e["text"], e["desc"], e.get("label", ""), e["clickable"], e["editable"]) for e in elements)
    blob = json.dumps([package, activity or "", sig], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]
