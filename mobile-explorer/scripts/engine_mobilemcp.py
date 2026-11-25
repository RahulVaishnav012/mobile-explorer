"""Mobile MCP (`@mobilenext/mobile-mcp`, the installed version under ~/me-engines) as a UIEngine (ADR-ME-015 adapter).

Only these tools are ever called: list devices, foreground app, launch app, screen size, tap at coordinates, list elements, press BACK, swipe, type keys,
screenshot. Install, uninstall, cloud, location, clipboard, URL, log, recording, orientation and fold tools are not reachable.
Unsupported or approximated by this engine (reported in `capabilities`): clickable/scrollable flags (clickable is inferred from the element type, scrollable
from the class name), the tree structure (rebuilt from bounds containment), the activity name (read from the system), the window kind and the end-of-scroll signal.
"""
import os, re
from engine_mcp import McpStdio, McpUI, nest_flat
from me_engine import EngineError

ALLOWED = ("mobile_list_available_devices", "mobile_get_foreground_app", "mobile_launch_app", "mobile_get_screen_size", "mobile_click_on_screen_at_coordinates",
           "mobile_list_elements_on_screen", "mobile_press_button", "mobile_swipe_on_screen", "mobile_type_keys", "mobile_take_screenshot")
LINE = re.compile(r"^@(e\d+) (\S+)(.*)$")
CLICKABLE_TYPES = ("Button", "ImageButton", "CheckBox", "Switch", "RadioButton", "ToggleButton", "EditText", "CheckedTextView", "TabWidget", "Spinner")
SCROLL_TYPES = ("ScrollView", "HorizontalScrollView", "RecyclerView", "ListView", "GridView", "ViewPager", "NestedScrollView")
SYNTH = re.compile(r"[A-Za-z0-9 ._-]{1,64}")


def parse_elements(text):
    """The element list text -> normalised flat items (document order)."""
    items = []
    for l in text.splitlines():
        m = LINE.match(l.strip())
        if not m:
            continue
        rest = m.group(3)
        g = lambda k: (re.search(k + r'="([^"]*)"', rest) or [None, ""])[1]
        a, s = re.search(r"at=(-?\d+),(-?\d+)", rest), re.search(r"size=(\d+)x(\d+)", rest)
        if not a or not s:
            continue
        x, y, w, h = int(a.group(1)), int(a.group(2)), int(s.group(1)), int(s.group(2))
        typ = m.group(2)
        cls = typ if "." in typ else ("android.widget." + typ if typ[0].isupper() and typ not in ("View", "ViewGroup") else "android.view." + typ)
        items.append({"cls": cls, "text": g("text") or g("value"), "desc": g("label") or g("name"), "rid": g("id"), "bounds": [x, y, x + w, y + h],
                      "clickable": typ in CLICKABLE_TYPES, "scrollable": typ in SCROLL_TYPES, "enabled": "[disabled]" not in rest, "checked": "[checked]" in rest,
                      "focused": "[focused]" in rest, "checkable": typ in ("CheckBox", "Switch", "ToggleButton", "RadioButton")})
    return items


class MobileMcpUI(McpUI):
    name = "mobilemcp"
    capabilities = {"engine": "Mobile MCP", "clickable": "inferred from the element type", "scrollable": "inferred from the class name",
                    "tree": "rebuilt from bounds containment (flat list)", "activity": "system query", "window_kind": "not provided by the engine",
                    "scroll_end_signal": "not provided (unknown)", "keyboard": "system query (single source)"}

    def __init__(self, scope, serial=None, engines_dir=None, sdk=None, opener=None, **kw):
        super().__init__(scope, serial)
        eng = engines_dir or os.environ.get("ME_ENGINES_DIR", "$HOME/me-engines")
        sdk = sdk or os.environ["ME_ANDROID_SDK_ROOT"]
        self.mcp = McpStdio(scope, f"ANDROID_HOME={sdk} ANDROID_SDK_ROOT={sdk} PATH={sdk}/platform-tools:$PATH exec node {eng}/mobile-mcp/node_modules/.bin/mcp-server-mobile",
                            ALLOWED, "mobilemcp", serial, opener)

    def _D(self):
        return {"device": self.serial}

    def open(self, package, activity):
        self.package = package
        self.mcp.start()
        devs = self.mcp.text(self.mcp.call("mobile_list_available_devices"))
        if self.serial not in devs:
            raise EngineError("the locked device is not listed by the engine")
        self.size = self._screen_size()
        self.activate(package)

    def _screen_size(self):
        m = re.search(r"(\d+)x(\d+)", self.mcp.text(self.mcp.call("mobile_get_screen_size", self._D())))
        if not m:
            raise EngineError("screen size unavailable")
        return int(m.group(1)), int(m.group(2))

    def activate(self, package):
        if package != self.package:
            raise EngineError("this adapter only activates the target package")
        self.mcp.call("mobile_launch_app", {**self._D(), "packageName": package})

    def _tree(self):
        items = parse_elements(self.mcp.text(self.mcp.call("mobile_list_elements_on_screen", self._D())))
        return nest_flat(items), self.size[0], self.size[1]

    def _tap(self, x, y):
        self.mcp.call("mobile_click_on_screen_at_coordinates", {**self._D(), "x": int(x), "y": int(y)})

    def back(self):
        self.mcp.call("mobile_press_button", {**self._D(), "button": "BACK"})

    def _swipe(self, x0, y0, x1, y1):
        # mobile_swipe_on_screen takes a start point, a direction and a distance
        dx, dy = x1 - x0, y1 - y0
        if abs(dy) >= abs(dx):
            direction, dist = ("up" if dy < 0 else "down"), abs(dy)
        else:
            direction, dist = ("left" if dx < 0 else "right"), abs(dx)
        self.mcp.call("mobile_swipe_on_screen", {**self._D(), "direction": direction, "x": int(x0), "y": int(y0), "distance": int(dist)})

    def screenshot(self):
        return self.mcp.image(self.mcp.call("mobile_take_screenshot", self._D()))

    def input_text(self, element, text, account=False):
        if account:
            raise EngineError(f"{self.name} engine does not support typing account values (use the appium engine)")
        if not SYNTH.fullmatch(text or ""):
            raise EngineError("refusing to type: the value is not plain synthetic ASCII")
        self.tap(element)
        self.mcp.call("mobile_type_keys", {**self._D(), "text": text, "submit": False})
        return {"typed": len(text), "method": "mobile_type_keys (submit=false)"}
