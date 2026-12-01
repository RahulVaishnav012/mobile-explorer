"""Simulated UI engine: a scripted app model used for dry runs and controlled DFS demonstrations (no device, no host).

It implements the same `UIEngine` interface as the real adapters and produces UiAutomator-style hierarchy XML that goes
through the same parser, so the explorer code path is identical.
"""
import re, struct, time, zlib
from xml.sax.saxutils import quoteattr
from me_engine import UIEngine, EngineError, parse_hierarchy

# state -> {text: target}. target: "STATE" | ("external", package) | ("flaky", "STATE")
# Special element texts: "Delete account" (destructive), "Send report" (risky), "<input>" (text field), "<disabled>".
GRAPHS = {
    "demo": {
        "activities": {"HOME": ".Home", "ALPHA": ".Alpha", "A1": ".AlphaOne", "A1A": ".AlphaLeaf", "A2": ".AlphaTwo",
                       "BETA": ".Beta", "B1": ".BetaOne", "GAMMA": ".Gamma"},
        "edges": {
            "HOME": {"Alpha": "ALPHA", "Beta": "BETA", "Gamma": "GAMMA"},
            "ALPHA": {"Alpha One": "A1", "Alpha Two": "A2"},
            "A1": {"Deep One": "A1A"},
            "A1A": {},
            "A2": {"Go Home": "HOME"},                                  # leads to an already-known state
            "BETA": {"Beta One": "B1"},
            "B1": {"Cycle": "BETA"},                                    # cycle back to a known state
            "GAMMA": {"Delete account": "HOME", "Send report": "HOME", "<input>": None, "<disabled>": None,
                      "Open web": ("external", "com.sim.browser"), "Flaky": ("flaky", "HOME"), "Gamma Next": "G2"},
            "G2": {},
        },
    },
    "linear": {                                                          # a chain: depth-first must reach the bottom
        "activities": {"L0": ".L0", "L1": ".L1", "L2": ".L2", "L3": ".L3"},
        "edges": {"L0": {"Next": "L1"}, "L1": {"Next": "L2"}, "L2": {"Next": "L3"}, "L3": {}},
        "start": "L0",
    },
}


# "rich" scenario (Phase 3): scroll container, keyboard, popup/dialog/bottom-sheet windows, same-structure/different-content screens.
RICH = {
    "activities": {"HOME": ".Home", "MENU": ".Home", "DIALOG": ".Home", "SHEET": ".Home", "DETAIL_A": ".Detail", "DETAIL_B": ".Detail",
                   "SETTINGS": ".Settings"},
    "edges": {
        "HOME": {"Menu": "MENU", "Open dialog": "DIALOG", "Open sheet": "SHEET", "<field>": "<focus>", "Item 3": "DETAIL_A",
                 "Item 4": "DETAIL_B", **{f"Item {i}": None for i in (1, 2, 5, 6, 7, 8, 9, 10, 11, 12)}},
        "MENU": {"Settings": "SETTINGS", "About": None},
        "DIALOG": {"OK": "HOME", "Cancel": "HOME"},
        "SHEET": {"Share": None},
        "DETAIL_A": {}, "DETAIL_B": {}, "SETTINGS": {},
    },
    "texts": {"DETAIL_A": "Value 41", "DETAIL_B": "Value 97"},
    "items": 12, "visible": 5, "start": "HOME",
}
GRAPHS["rich"] = RICH


def _png():
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = zlib.compress(b"\x00\x00\x00\x00\xff")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


class SimulatedEngine(UIEngine):
    name = "simulated"

    def __init__(self, scenario="demo", back_mode="stack", flake=1, open_fails=False, tap_delay=0.0, ticker=False, meta=True, kb_check="agree"):
        if scenario not in GRAPHS:
            raise EngineError(f"unknown simulated scenario {scenario!r}; available: {sorted(GRAPHS)}")
        self.g = GRAPHS[scenario]
        self.start = self.g.get("start", "HOME")
        self.back_mode, self.flake_left, self.open_fails, self.tap_delay = back_mode, flake, open_fails, tap_delay
        self.package = None
        self.stack, self.foreground = [], None
        self.scroll_off, self.keyboard = 0, False
        self.ticker, self.meta, self.kb_check, self.ticks = ticker, meta, kb_check, 0   # rich scenario options (tests): live counter, hierarchy without display/window metadata, second keyboard source
        self.log = []                                                   # every engine call, for tests

    # ---- UIEngine ---------------------------------------------------------------------------------------------------
    def open(self, package, activity):
        self.log.append(("open", package))
        if self.open_fails:
            raise EngineError("simulated engine could not open a session")
        self.package, self.stack, self.foreground = package, [self.start], package

    def _layout(self):
        if self.foreground != self.package:
            return self.foreground, ".External", [("Open", True, True, False)]
        st = self.stack[-1]
        out = []
        for text in self.g["edges"][st]:
            if text == "<input>":
                out.append((text, True, True, True))
            elif text == "<disabled>":
                out.append((text, True, False, False))
            else:
                out.append((text, True, True, False))
        return self.package, self.g["activities"].get(st, f".{st}"), out

    def _rich_xml(self):
        """Hierarchy of the rich scenario: one top-level window with real-looking attributes (window-id, bounds, flags)."""
        st, pkg = self.stack[-1], self.package
        full, nodes = "[0,0][1080,2160]", []

        def node(cls, bounds, text="", rid="", clickable=False, scrollable=False, children="", desc=""):
            return (f'<{cls} package="{pkg}" class="{cls}" text={quoteattr(text)} resource-id={quoteattr(rid)} content-desc={quoteattr(desc)} '
                    f'checkable="false" checked="false" clickable="{str(clickable).lower()}" enabled="true" focusable="false" '
                    f'long-clickable="false" password="false" scrollable="{str(scrollable).lower()}" bounds="{bounds}" displayed="true" '
                    f'window-id="{{wid}}">{children}</{cls}>')

        def btn(label, top):
            return node("android.widget.Button", f"[100,{top}][980,{top + 120}]", label, "id/" + label.replace(" ", "_"), True)
        if st == "HOME":
            items = []
            for i in range(self.scroll_off, min(self.scroll_off + self.g["visible"], self.g["items"])):
                top = 320 + (i - self.scroll_off) * 160
                items.append(node("android.widget.Button", f"[0,{top}][1080,{top + 160}]", f"Item {i + 1}", "id/item", True))
            body = (btn("Menu", 100) + node("android.widget.ScrollView", "[0,300][1080,1140]", rid="id/list", scrollable=True,
                                            children="".join(items)) +
                    node("android.widget.EditText", "[100,1200][980,1320]", "", "id/field", True, desc="field") +
                    btn("Open dialog", 1400) + btn("Open sheet", 1560))
            if self.ticker:
                self.ticks += 1
                body += node("android.widget.TextView", "[100,1650][980,1750]", f"Ticks: {self.ticks}", "id/ticker")
            bounds = full
        elif st == "MENU":
            body = node("android.widget.ListView", "[530,77][981,253]", children=node("android.widget.TextView", "[530,77][981,165]", "Settings", clickable=True) +
                        node("android.widget.TextView", "[530,165][981,253]", "About", clickable=True))
            bounds = "[530,77][981,253]"
        elif st == "DIALOG":
            body = (node("android.widget.TextView", "[200,800][880,900]", "Are you sure?", "id/alertTitle") +
                    node("android.widget.Button", "[200,1000][500,1100]", "OK", "android:id/button1", True) +
                    node("android.widget.Button", "[520,1000][880,1100]", "Cancel", "android:id/button2", True))
            bounds = "[150,700][930,1200]"
        elif st == "SHEET":
            body = node("android.widget.Button", "[100,1600][980,1720]", "Share", "id/share", True)
            bounds = "[0,1500][1080,2160]"
        else:
            body = node("android.widget.TextView", "[100,200][980,320]", self.g["texts"].get(st, st), "id/title")
            bounds = full
        top = node("android.widget.FrameLayout", bounds, children=body)
        xml = ('<?xml version="1.0"?><hierarchy rotation="0" width="1080" height="2028">' +
               top.replace("{wid}", str(7 + len(self.stack))) + "</hierarchy>")
        if not self.meta:                                               # like a plain uiautomator dump: no display size, no window ids
            xml = re.sub(r' (width|height)="\d+"', "", xml)
            xml = re.sub(r' window-id="\d+"', "", xml)
        return xml

    def window_info(self, deep=True):
        if self.g is not RICH:
            return {"keyboard": None}
        chk = {"agree": self.keyboard, "disagree": not self.keyboard, "none": None}[self.kb_check]
        return {"keyboard": self.keyboard, "keyboard_check": chk}

    def scroll(self, container, direction="down", percent=0.6):
        self.log.append(("scroll", direction))
        if self.g is not RICH or self.stack[-1] != "HOME":
            raise EngineError("no scroll container in this simulated state")
        top = max(0, self.g["items"] - self.g["visible"])
        before = self.scroll_off
        self.scroll_off = min(top, self.scroll_off + 3) if direction == "down" else max(0, self.scroll_off - 3)
        return {"performed": True, "can_scroll_more": self.scroll_off != (top if direction == "down" else 0), "moved": self.scroll_off != before}

    def device_info(self):
        return {"model": "simulated", "android_release": "n/a", "sdk": "n/a", "abi": "n/a"}

    def observe(self):
        if self.g is RICH and self.foreground == self.package:
            xml = self._rich_xml()
            fg, elements = parse_hierarchy(xml, self.package)
            self.log.append(("observe", fg))
            return {"package": fg, "activity": self.g["activities"][self.stack[-1]], "elements": elements, "hierarchy_xml": xml}
        pkg, activity, items = self._layout()
        nodes = ['<android.widget.FrameLayout package="com.android.systemui" class="android.widget.FrameLayout" '
                 'bounds="[0,0][1080,80]" clickable="false" enabled="true" displayed="true"/>',
                 # a real app screen always has non-interactive, app-owned container nodes
                 f'<android.widget.FrameLayout package={quoteattr(pkg)} class="android.widget.FrameLayout" '
                 f'bounds="[0,80][1080,2160]" clickable="false" enabled="true" displayed="true"/>']
        for i, (text, clickable, enabled, editable) in enumerate(items):
            top = 200 + i * 160
            cls = "android.widget.EditText" if editable else "android.widget.Button"
            nodes.append(f'<{cls} package={quoteattr(pkg)} class="{cls}" text={quoteattr("" if editable else text)} '
                         f'content-desc={quoteattr("input" if editable else "")} resource-id={quoteattr("id/" + text.strip("<>").replace(" ", "_"))} '
                         f'clickable="{str(clickable).lower()}" enabled="{str(enabled).lower()}" scrollable="false" displayed="true" '
                         f'bounds="[100,{top}][980,{top + 120}]"/>')
        xml = '<?xml version="1.0"?><hierarchy rotation="0">' + "".join(nodes) + "</hierarchy>"
        fg, elements = parse_hierarchy(xml, self.package)
        self.log.append(("observe", fg))
        return {"package": fg, "activity": activity, "elements": elements, "hierarchy_xml": xml}

    def tap(self, element):
        if self.tap_delay:
            time.sleep(self.tap_delay)
        self.log.append(("tap", element.get("text") or element.get("desc")))
        if self.foreground != self.package:
            return
        st = self.stack[-1]
        label = element.get("text") or ("<input>" if element.get("editable") else "")
        if self.g is RICH and element.get("editable"):
            self.keyboard = True                                        # focusing the field shows the keyboard (nothing typed)
            return
        tgt = self.g["edges"][st].get(label, "__missing__")
        if tgt == "__missing__":
            raise EngineError(f"no element {label!r} in state {st}")
        if tgt is None:
            return
        if isinstance(tgt, tuple) and tgt[0] == "external":
            self.foreground = tgt[1]
        elif isinstance(tgt, tuple) and tgt[0] == "flaky":
            if self.flake_left > 0:
                self.flake_left -= 1
                raise EngineError("simulated transient engine failure")
            self.stack.append(tgt[1])
        elif tgt != st:                                                 # opening an activity pushes it on the back stack
            self.stack.append(tgt)

    def back(self):
        self.log.append(("back", None))
        if self.keyboard:
            self.keyboard = False                                       # the first BACK only hides the keyboard
            return
        if self.foreground != self.package:
            self.foreground = self.package
        elif self.back_mode == "ignore":
            return
        elif self.back_mode == "home":
            self.stack = [self.start]
        elif len(self.stack) > 1:
            self.stack.pop()
        else:
            self.foreground = "com.sim.launcher"                        # BACK from the root leaves the app

    def activate(self, package):
        self.log.append(("activate", package))
        self.foreground = self.package

    def screenshot(self):
        return _png()                                                    # a 1x1 placeholder: simulated records are marked source=simulated

    def close(self):
        self.log.append(("close", None))


# ---- spec-driven graph simulator (Phase 4 scenarios) -----------------------------------------------------------------------
def _it(text, go=None, rid="id/row", click=None):
    return {"text": text, "go": go, "rid": rid, "click": (go is not None) if click is None else click}


def _sw(desc, state="ON"):
    """A Switch control identified by its content description (like the permission switches of a React Native app); tapping it is only recorded."""
    return {"text": state, "go": ("sw", desc), "rid": "", "click": True, "switch": desc}


def _ed(label, rid, pw=False):
    """An editable text field (label is its content description, like an Android hint/label)."""
    return {"text": label, "go": None, "rid": rid, "click": True, "edit": True, "pw": pw}


def _scr(activity, fixed=(), items=None, axis="v", visible=4, step=3, rid="id/list", window="main", cycle=None, infinite=None, more="reliable", counters=(), drawer=False):
    return {"activity": activity, "fixed": list(fixed), "items": items, "axis": axis, "visible": visible, "step": step, "rid": rid, "window": window,
            "cycle": cycle, "infinite": infinite, "more": more, "counters": list(counters), "drawer": drawer}


def graph_scenarios():
    """Named Phase 4 scenarios. Elements: text, resource id, go (screen name | ("tick", n) | ("ext", package) | None)."""
    leaf = lambda a, t: _scr(a, [_it(t, None, "id/title", False)])
    s = {}
    s["g-basic"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Alpha", "ALPHA", "id/btn"), _it("Beta", "BETA", "id/btn")],
                     [_it(f"Row {i:02d}", {9: "DEEP", 12: "END"}.get(i)) for i in range(1, 13)]),
        "ALPHA": _scr(".Alpha", [_it("Go home", "HOME", "id/btn")]), "BETA": _scr(".Beta", [_it("To Gamma", "GAMMA", "id/btn")]), "GAMMA": leaf(".Gamma", "Gamma screen"),
        "DEEP": leaf(".Deep", "Deep screen"), "END": leaf(".End", "End screen")}}
    s["g-repeat"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [], [_it("Edit", f"R{i}", "id/edit") for i in range(1, 10)], visible=3),
        **{f"R{i}": leaf(f".R{i}", f"Record {i}") for i in range(1, 10)}}}
    s["g-gap"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [], [_it("Top 1", "T1"), _it("Top 2", "T2")] + [_it("~", None, "id/gap", False) for _ in range(14)] + [_it("Hidden item", "HID")], visible=4),
        "T1": leaf(".T1", "Top one"), "T2": leaf(".T2", "Top two"), "HID": leaf(".Hid", "Hidden screen")}}
    s["g-cycle"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [], None, visible=3, step=1, cycle=[_it("Cyc A", "CA"), _it("Cyc B", "CB"), _it("Cyc C", "CC")]),
        "CA": leaf(".CA", "A"), "CB": leaf(".CB", "B"), "CC": leaf(".CC", "C")}}
    s["g-feed"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [], None, visible=4, infinite=lambda i: _it(f"Post {i + 1}", None, "id/post", False))}}
    s["g-blindend"] = {"start": "HOME", "screens": {                       # engine never reports the end: the end is only seen as an unchanged viewport
        "HOME": _scr(".Home", [], [_it(f"Row {i:02d}") for i in range(1, 9)], more="none")}}
    s["g-listcounter"] = {"start": "HOME", "screens": {                      # a live counter inside a list row and in the page header
        "HOME": _scr(".Home", [], [_it(f"Row {i:02d}") for i in range(1, 8)] + [_it("Updates ({n})", "UPD", "id/upd")], visible=4, counters=["Clock {n}"]),
        "UPD": leaf(".Upd", "updates")}}
    s["g-permswitch"] = {"start": "HOME", "screens": {                       # a screen of permission switches (a marker element with a content description) and a look-alike screen without the marker
        "HOME": _scr(".Home", [dict(_it("Permissions", None, "id/title", False), desc="Permissions-screen"), _sw("permission-switch-camera"), _sw("permission-switch-microphone"),
                               _it("Other screen", "OTHER", "id/btn")]),
        "OTHER": _scr(".Other", [_it("Another", None, "id/title", False), _sw("permission-switch-camera")])}}
    s["g-login"] = {"start": "HOME", "screens": {                            # Phase 8: login form (one synthetic account), failure, gated screen, logout, registration and reset forms
        "HOME": _scr(".Home", [_it("Welcome, guest", None, "id/title", False), _ed("Email", "id/email"), _ed("Password", "id/pw", True), _it("Login", ("login", "LOGGED", "FAILED"), "id/btn_login"),
                               _it("My orders", ("gate", "ORDERS", "GATE"), "id/btn_orders"), _it("Forgot password", "RESET", "id/btn_reset"), _it("Sign up", "REG", "id/btn_reg")]),
        "LOGGED": _scr(".Home", [_it("Welcome back", None, "id/title", False), _it("My orders", "ORDERS", "id/btn_orders"), _it("Logout", ("logout",), "id/btn_logout")]),
        "FAILED": _scr(".Home", [_it("Invalid email or password", None, "id/err", False), _it("Try again", "<back>", "id/btn_back")]),
        "GATE": _scr(".Home", [_it("Please log in to continue", None, "id/title", False), _it("Back", "<back>", "id/btn_back")]),
        "ORDERS": _scr(".Orders", [_it("Your orders", None, "id/title", False), _it("Order 1001", "ORDER1", "id/o1"), _it("Confirm order", "PLACED", "id/btn_confirm"), _it("Logout", ("logout",), "id/btn_logout")]),
        "PLACED": _scr(".Orders", [_it("Order placed", None, "id/title", False), _it("Back to orders", "<back>", "id/btn_back")]),
        "ORDER1": _scr(".Orders", [_it("Order 1001: 2 items", None, "id/title", False), _it("Back to orders", "<back>", "id/btn_back")]),
        "RESET": _scr(".Reset", [_it("Reset your password", None, "id/title", False), _ed("Email", "id/email"), _it("Send reset link", "<back>", "id/btn_send")]),
        "REG": _scr(".Register", [_it("Create account", None, "id/title", False), _ed("Email", "id/email"), _ed("Password", "id/pw", True), _it("Register", "<back>", "id/btn_register")])}}
    s["g-gestures"] = {"start": "HOME", "screens": {                         # Phase 15: scroll container, a long-press target (opens a context screen), a swipeable row (dismisses), a plain control
        "HOME": _scr(".Home", [_it("Hold me", ("longpress", "MENU"), "id/hold"), _it("Swipe row", ("swipe", "GONE"), "id/swipe"), _it("Plain", "OTHER", "id/btn")],
                     [_it(f"Row {i:02d}", {10: "OTHER"}.get(i)) for i in range(1, 11)]),
        "MENU": _scr(".Menu", [_it("Context menu", None, "id/title", False), _it("Close menu", "<back>", "id/btn")]), "GONE": leaf(".Gone", "Dismissed"), "OTHER": leaf(".Other", "Other screen")}}
    s["g-form"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_ed("Type something", "id/field"), _it("You typed: {v}", None, "id/echo", False), _ed("Password", "id/pw", True),
                               _ed("Nickname", "id/nick"), _it("Submit", "SENT", "id/submit"), _it("About", "ABOUT", "id/btn")]),
        "SENT": leaf(".Sent", "submitted"), "ABOUT": leaf(".About", "about")}}
    dlg = lambda a, title, msg, b1, b2: _scr(a, [_it(title, None, "android:id/alertTitle", False), _it(msg, None, "android:id/message", False),
                                                 _it(b1, "<back>", "android:id/button1"), _it(b2, "<back>", "android:id/button2")], window="dialog")
    s["g-dialogs"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Info dialog", "D1", "id/btn"), _it("Danger dialog", "D2", "id/btn"), _it("Unknown dialog", "D3", "id/btn"),
                               _it("Form dialog", "D4", "id/btn"), _it("Open perms", "PERM", "id/btn")]),
        "D1": dlg(".Home", "Notice", "Just a note about the app.", "OK", "Cancel"),
        "D2": dlg(".Home", "Warning", "Are you sure you want to delete everything? This cannot be undone.", "OK", "Cancel"),
        "D3": dlg(".Home", "Pick", "Choose how to proceed.", "Maybe", "Whatever"),
        "D4": _scr(".Home", [_it("Your name", None, "android:id/alertTitle", False), _ed("Name", "id/dlg_name"), _it("OK", "<back>", "android:id/button1")], window="dialog"),
        "PERM": _scr(".Perm", [_it("Allow", None, "id/permission_allow_button"), _it("Don't allow", None, "id/permission_deny_button")], window="permission")}}
    s["g-memory"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Dead end", "DE", "id/btn"), _it("Nothing", None, "id/noop", True), _it("Loop", "LOOP", "id/btn"),
                               _it("Twin one", "SHARED", "id/twin"), _it("Twin two", "SHARED", "id/twin")]),
        "DE": leaf(".Dead", "nothing to do here"), "LOOP": _scr(".Loop", [_it("Back to home", "HOME", "id/btn")]), "SHARED": leaf(".Shared", "shared target")}}
    s["g-form-list"] = {"start": "HOME", "screens": {                        # a form whose field lives inside the scroll container (the usual React Native layout)
        "HOME": _scr(".Home", [_it("About", "ABOUT", "id/btn")], [_ed("Nickname", "id/nick")] + [_it(f"Row {i:02d}") for i in range(1, 6)], visible=4),
        "ABOUT": leaf(".About", "about")}}
    tabs = lambda: [_it("Home", ("tab", "HOME"), "id/tab_home"), _it("Forms", ("tab", "FORMS"), "id/tab_forms"), _it("Swipe", ("tab", "SWIPE"), "id/tab_swipe")]
    s["g-tabs"] = {"start": "HOME", "screens": {                            # a tab bar on every screen; BACK from a tab goes to the first tab (as in many tabbed apps)
        "HOME": _scr(".Home", tabs() + [_it("Welcome", None, "id/title", False)]), "FORMS": _scr(".Forms", tabs() + [_it("Form components", None, "id/title", False)]),
        "SWIPE": _scr(".Swipe", tabs() + [_it("Swipe horizontal", None, "id/title", False)])}}
    tabs2 = lambda: [_it("Home", ("tab", "HOME"), "id/tab_home"), _it("Page", ("tab", "PAGE"), "id/tab_page"), _it("Menu", ("over", "MENU"), "id/tab_menu")]
    s["g-tabdrawer"] = {"start": "HOME", "screens": {                       # tab bar + a modal drawer with its own scroll container: a sideways swipe closes it, BACK from a tab goes to the first tab
        "HOME": _scr(".Home", tabs2() + [_it("Welcome", None, "id/title", False)]),
        "PAGE": _scr(".Page", tabs2() + [_it("Page title", None, "id/title", False)], [_it(f"Line {i:02d}", "HOME", "id/line") for i in range(1, 9)], visible=4),
        "MENU": _scr(".Menu", [], [_it("Open Home", ("tab", "HOME"), "id/side_home"), _it("Open Page", ("tab", "PAGE"), "id/side_page")], visible=4, drawer="modal")}}
    s["g-menu"] = {"start": "HOME", "screens": {                            # an overflow menu: a partial-size window with a list
        "HOME": _scr(".Home", [_it("More options", "MENU", "id/more"), _it("Profile", "PROFILE", "id/btn")]),
        "MENU": _scr(".Home", [_it("Settings", "SETTINGS", "id/menu_item"), _it("Contact", "CONTACT", "id/menu_item")], window="popup"),
        "SETTINGS": leaf(".Settings", "settings"), "CONTACT": leaf(".Contact", "contact"), "PROFILE": leaf(".Profile", "profile")}}
    s["g-farrows"] = {"start": "HOME", "screens": {                          # two different actionable rows with the same label, never visible together; other rows are unique anchors
        "HOME": _scr(".Home", [], [_it("Edit", "E1", "id/row") if i == 2 else _it("Edit", "E2", "id/row") if i == 10 else _it(f"Row {i:02d}") for i in range(1, 13)], visible=5),
        "E1": leaf(".E1", "first edit"), "E2": leaf(".E2", "second edit")}}
    s["g-sheet"] = {"start": "HOME", "screens": {                           # a bottom sheet with a local dismissal and a button that only looks similar
        "HOME": _scr(".Home", [_it("Show sheet", "SHEET", "id/btn"), _it("Tick", ("tick", 0), "id/tick")], counters=["Ticks {t}"]),
        "SHEET": _scr(".Home", [_it("Fixture bottom sheet", None, "id/sheet_title", False), _it("Close sheet", "<back>", "id/sheet_close"),
                                _it("Close account", "ACCOUNT", "id/sheet_account")], window="sheet"),
        "ACCOUNT": leaf(".Account", "account closed")}}
    s["g-drawer"] = {"start": "HOME", "screens": {                          # a panel that slides when swiped sideways: the container's own bounds move, its content does not scroll
        "HOME": _scr(".Home", [_it("Menu item", "ITEM", "id/btn")], [_it("Entry A", "ITEM"), _it("Entry B", "ITEM")], visible=4, axis="v", drawer=True), "ITEM": leaf(".Item", "item")}}
    s["g-short"] = {"start": "HOME", "screens": {                           # a scrollable container whose content fits: nothing moves on either axis
        "HOME": _scr(".Home", [], [_it("Only 1", "O1"), _it("Only 2", "O2")], visible=4), "O1": leaf(".O1", "one"), "O2": leaf(".O2", "two")}}
    s["g-unsafe"] = {"start": "HOME", "screens": {                          # risky controls placed off-screen: scrolling must not make them tappable
        "HOME": _scr(".Home", [_it("Safe nav", "SAFE", "id/btn")],
                     [_it(f"Item {i}") for i in range(1, 8)] + [_it("Delete account", "DEL"), _it("Send report", "REP"), _it("Visit docs", "DOCS"), _it("Clear all data", "DEL")], visible=4),
        "SAFE": leaf(".Safe", "safe"), "DEL": leaf(".Del", "deleted"), "REP": leaf(".Rep", "sent"), "DOCS": leaf(".Docs", "docs")}}
    s["g-counter"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Inbox ({n})", "INBOX", "id/inbox"), _it("Tick", ("tick", 0), "id/tick")], counters=["Clock {n}", "Ticks {t}"]),
        "INBOX": _scr(".Inbox", [_it("Open mail", "MAIL", "id/mail")], counters=["Unread {n}"]), "MAIL": leaf(".Mail", "Mail body")}}
    s["g-horizontal"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Start", "STARTED", "id/btn")], [_it(f"Card {i}", f"C{i}", "id/card") for i in range(1, 7)], axis="h", visible=3, step=2),
        "STARTED": leaf(".Started", "Started"), **{f"C{i}": leaf(f".C{i}", f"Card {i} screen") for i in range(1, 7)}}}
    s["g-overlay"] = {"start": "HOME", "screens": {
        "HOME": _scr(".Home", [_it("Open dialog", "DLG", "id/btn"), _it("Open perms", "PERM", "id/btn"), _it("Next", "NEXT", "id/btn")]),
        "DLG": _scr(".Home", [_it("OK", "<back>", "android:id/button1"), _it("Cancel", "<back>", "android:id/button2")], window="dialog"),
        "PERM": _scr(".Perm", [_it("Allow", None, "id/permission_allow_button"), _it("Don't allow", None, "id/permission_deny_button")], window="permission"),
        "NEXT": leaf(".Next", "Next screen")}}
    return s


class GraphSimEngine(UIEngine):
    """UiAutomator-like simulator driven by `graph_scenarios()`: scroll containers (vertical/horizontal, cyclic, infinite, unreliable end report),
    live counters (in text and in a clickable label), dialogs and permission windows. Every record it produces is marked source=simulated."""
    name = "simulated"
    PERM_PKG = "com.google.android.permissioncontroller"
    SIM_PASSWORD = "SimPass-1"                                             # the one synthetic secret of the g-login scenario (a test constant, not a credential of anything)

    def __init__(self, scenario):
        sc = graph_scenarios()
        if scenario not in sc:
            raise EngineError(f"unknown graph scenario {scenario!r}; available: {sorted(sc)}")
        self.g, self.package, self.stack, self.foreground = sc[scenario], None, [], None
        self.off, self.n_obs, self.ticks, self.log, self._hits = {}, 0, 0, [], []
        self.values, self.typed, self.kb, self.auth = {}, [], False, False
        self.drawer_shift = 0

    def open(self, package, activity):
        self.package, self.stack, self.foreground = package, [self.g["start"]], package
        self.off = {}

    def _scr(self):
        return self.g["screens"][self.stack[-1]]

    def _item(self, scr, i):
        if scr["infinite"]:
            return scr["infinite"](i)
        if scr["cycle"]:
            return scr["cycle"][i % len(scr["cycle"])]
        return scr["items"][i]

    def _len(self, scr):
        return None if scr["infinite"] else (10 * len(scr["cycle"]) if scr["cycle"] else len(scr["items"] or []))

    def observe(self):
        self.n_obs += 1
        scr = self._scr()
        pkg = self.package
        if self.foreground != self.package or scr["window"] == "permission":
            pkg = self.PERM_PKG if scr["window"] == "permission" else self.foreground
        bounds = {"main": "[0,0][1080,2160]", "dialog": "[100,700][980,1200]", "permission": "[0,500][1080,1500]", "popup": "[530,77][981,253]", "sheet": "[0,1500][1080,2160]"}[scr["window"]]
        body = []
        self._hits = []

        def node(cls, b, text="", rid="", click=False, scroll=False, kids="", go=None, desc="", pw=False):
            if click:
                x0, y0, x1, y1 = [int(v) for v in re.findall(r"-?\d+", b)]
                self._hits.append((x0, y0, x1, y1, go))
            return (f'<{cls} package="{pkg}" class="{cls}" text={quoteattr(text)} resource-id={quoteattr(rid)} content-desc={quoteattr(desc)} checkable="false" checked="false" '
                    f'clickable="{str(click).lower()}" enabled="true" focusable="false" long-clickable="false" password="{str(pw).lower()}" scrollable="{str(scroll).lower()}" '
                    f'bounds="{b}" displayed="true" window-id="{{wid}}">{kids}</{cls}>')
        y = 100
        for el in scr["fixed"]:
            if el.get("edit"):
                val = self.values.get((self.stack[-1], el["rid"]), "")
                if el.get("pw"):
                    val = "\u2022" * len(val)                                 # a password field shows masked text, never the value
                body.append(node("android.widget.EditText", f"[100,{y}][980,{y + 120}]", val, el["rid"], True, go=("edit", el["rid"]), desc=el["text"], pw=el.get("pw", False)))
            elif el.get("switch"):
                body.append(node("android.widget.Switch", f"[100,{y}][980,{y + 120}]", el["text"], "", True, go=el["go"], desc=el["switch"]))
            else:
                txt = el["text"].format(n=self.n_obs, t=self.ticks, v=self.values.get((self.stack[-1], "id/field"), ""))
                body.append(node("android.widget.Button" if el["click"] else "android.widget.TextView", f"[100,{y}][980,{y + 120}]", txt, el["rid"], el["click"], go=el["go"], desc=el.get("desc", "")))
            y += 140
        for c in scr["counters"]:
            body.append(node("android.widget.TextView", f"[100,{y}][980,{y + 100}]", c.format(n=self.n_obs, t=self.ticks), "id/counter"))
            y += 120
        if scr["items"] is not None or scr["cycle"] or scr["infinite"]:
            off = self.off.get(self.stack[-1], 0)
            vis, kids = scr["visible"], []
            sh = self.drawer_shift if scr.get("drawer") else 0
            if scr["axis"] == "v":
                cont = f"[{-sh},{y}][{1080 - sh},{y + vis * 160 + 40}]"
                for k in range(vis):
                    i = off + k
                    if self._len(scr) is not None and i >= self._len(scr):
                        break
                    it = self._item(scr, i)
                    top = y + 20 + k * 160
                    if it.get("edit"):                                   # an editable field inside the scroll container (like a form in a ScrollView)
                        val = self.values.get((self.stack[-1], it["rid"]), "")
                        kids.append(node("android.widget.EditText", f"[{20 - sh},{top}][{1060 - sh},{top + 160}]", val, it["rid"], True, go=("edit", it["rid"]), desc=it["text"], pw=it.get("pw", False)))
                        continue
                    kids.append(node("android.widget.Button" if it["click"] else "android.widget.TextView", f"[{20 - sh},{top}][{1060 - sh},{top + 160}]", it["text"].format(n=self.n_obs, t=self.ticks), it["rid"], it["click"], go=it["go"]))
                body.append(node("android.widget.ScrollView", cont, "", scr["rid"], False, True, "".join(kids)))
            else:
                cont = f"[0,{y}][1080,{y + 240}]"
                for k in range(vis):
                    i = off + k
                    if i >= self._len(scr):
                        break
                    it = self._item(scr, i)
                    left = 20 + k * 340
                    kids.append(node("android.widget.Button" if it["click"] else "android.widget.TextView", f"[{left},{y + 20}][{left + 320},{y + 220}]", it["text"], it["rid"], it["click"], go=it["go"]))
                body.append(node("android.widget.HorizontalScrollView", cont, "", scr["rid"], False, True, "".join(kids)))
        if scr["window"] == "popup":
            body = [node("android.widget.ListView", bounds, "", "", False, False, "".join(body))]
        top = node("android.widget.FrameLayout", bounds, kids="".join(body))
        xml = '<?xml version="1.0"?><hierarchy rotation="0" width="1080" height="2028">' + top.replace("{wid}", str(7 + len(self.stack))) + "</hierarchy>"
        fg, elements = parse_hierarchy(xml, self.package)
        self.log.append(("observe", fg))
        return {"package": fg, "activity": scr["activity"], "elements": elements, "hierarchy_xml": xml}

    def window_info(self, deep=True):
        return {"keyboard": self.kb, "keyboard_check": self.kb if deep else None}

    def input_text(self, element, text, account=False):
        """Focus the field under the element and type: records what was typed (tests assert nothing else is ever typed) and shows the keyboard."""
        if "\n" in text or "\r" in text:
            raise EngineError("newline refused: nothing is submitted")
        l, t, r, b = element["bounds"]
        cx, cy = (l + r) // 2, (t + b) // 2
        hit = next((go for (x0, y0, x1, y1, go) in self._hits if x0 <= cx <= x1 and y0 <= cy <= y1), None)
        if not (isinstance(hit, tuple) and hit[0] == "edit"):
            raise EngineError("no text field at the element")
        self.values[(self.stack[-1], hit[1])] = text
        self.typed.append((self.stack[-1], hit[1], text))
        self.kb = True
        return {"typed": len(text), "method": "simulated"}

    def _hit_at(self, element):
        l, t, r, b = element["bounds"]
        cx, cy = (l + r) // 2, (t + b) // 2
        return next((go for (x0, y0, x1, y1, go) in self._hits if x0 <= cx <= x1 and y0 <= cy <= y1), None)

    def long_press(self, element, duration_ms=1000):
        self.log.append(("long_press", element.get("text") or element.get("desc"), duration_ms))
        if self.foreground != self.package or self._scr()["window"] == "permission":
            raise EngineError("the target app is not operated here (simulated permission/foreign window)")
        go = self._hit_at(element)
        if isinstance(go, tuple) and go[0] == "longpress":
            self.stack.append(go[1])
        return {"performed": True, "geometry": {"duration_ms": duration_ms}}

    def swipe(self, surface, direction, percent=0.6):
        self.log.append(("swipe", direction, surface.get("text") or surface.get("desc")))
        if self.foreground != self.package or self._scr()["window"] == "permission":
            raise EngineError("the target app is not operated here (simulated permission/foreign window)")
        go = self._hit_at(surface)
        if isinstance(go, tuple) and go[0] == "swipe" and direction in ("left", "right"):
            self.stack.append(go[1])
        return {"performed": True, "geometry": {"direction": direction, "percent": percent}}

    def scroll(self, container, direction="down", percent=0.6):
        self.log.append(("scroll", direction))
        scr = self._scr()
        if scr.get("drawer") == "modal":                                  # a modal drawer: a sideways swipe closes it; the engine cannot tell whether more content remains
            if direction == "left" and len(self.stack) > 1:
                self.stack.pop()
            return {"performed": True, "can_scroll_more": None}
        if scr.get("drawer"):
            if direction == "left":
                self.drawer_shift = 100
            elif direction == "right":
                self.drawer_shift = 0
            return {"performed": True, "can_scroll_more": False}                # the whole panel slid; nothing scrolled inside it
        fwd = {"v": ("down", "up"), "h": ("right", "left")}[scr["axis"]]
        if direction not in fwd or (scr["items"] is None and not scr["cycle"] and not scr["infinite"]):
            return {"performed": True, "can_scroll_more": False}
        n, key = self._len(scr), self.stack[-1]
        off = self.off.get(key, 0)
        maxoff = None if n is None else max(0, n - scr["visible"])
        new = off + scr["step"] if direction == fwd[0] else off - scr["step"]
        new = max(0, new if maxoff is None else min(maxoff, new))
        self.off[key] = new
        more = {"reliable": (new != maxoff) if direction == fwd[0] and maxoff is not None else (new != 0 if direction == fwd[1] else True),
                "none": None}.get(scr["more"], True)
        if scr["more"] == "always":
            more = True
        return {"performed": True, "can_scroll_more": more}

    def tap(self, element):
        self.log.append(("tap", element.get("text") or element.get("desc")))
        scr = self._scr()
        if self.foreground != self.package or scr["window"] == "permission":
            raise EngineError("the target app is not operated here (simulated permission/foreign window)")
        l, t, r, b = element["bounds"]
        cx, cy = (l + r) // 2, (t + b) // 2
        hit = next(({"go": go} for (x0, y0, x1, y1, go) in self._hits if x0 <= cx <= x1 and y0 <= cy <= y1), None)      # like a real tap by coordinates
        if hit is None or hit["go"] is None:
            return
        go = hit["go"]
        if isinstance(go, tuple) and go[0] == "sw":
            self.sw_taps = getattr(self, "sw_taps", []) + [go[1]]
            return
        if isinstance(go, tuple) and go[0] in ("login", "logout", "gate"):   # Phase 8 simulated authentication: a form that accepts one synthetic account, a logout and a gated screen
            self.kb = False
            top = self.stack[-1]
            if go[0] == "login":
                ok = bool(self.values.get((top, "id/email"))) and self.values.get((top, "id/pw")) == self.SIM_PASSWORD
                self.auth = ok
                self.stack.append(go[1] if ok else go[2])
            elif go[0] == "logout":
                self.auth = False
                self.stack = [self.g["start"]]
            else:
                self.stack.append(go[1] if getattr(self, "auth", False) else go[2])
        elif isinstance(go, tuple) and go[0] == "edit":
            self.kb = True                                               # tapping a field focuses it
        elif isinstance(go, tuple) and go[0] == "tick":
            self.ticks += 1
        elif isinstance(go, tuple) and go[0] == "over":                  # opens an overlay (a drawer) on top of the current screen
            self.stack.append(go[1])
        elif isinstance(go, tuple) and go[0] == "tab":                   # a tab switch replaces the stack: BACK from a tab goes to the first tab
            self.stack = [self.g["start"]] + ([go[1]] if go[1] != self.g["start"] else [])
        elif go == "<back>":
            if len(self.stack) > 1:
                self.stack.pop()
        elif go in self.g["screens"]:
            self.stack.append(go)

    def back(self):
        self.log.append(("back", None))
        if self.kb:
            self.kb = False                                              # the first BACK only hides the keyboard
        elif self.foreground != self.package:
            self.foreground = self.package
        elif len(self.stack) > 1:
            self.stack.pop()
        else:
            self.foreground = "com.sim.launcher"

    def activate(self, package):
        self.log.append(("activate", package))
        self.foreground = self.package
        if self._scr()["window"] == "permission":                        # a permission window stays until BACK; activation does not answer it
            pass

    def screenshot(self):
        return _png()

    def close(self):
        self.log.append(("close", None))
