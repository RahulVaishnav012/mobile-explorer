"""Simulated UI engine: a scripted app model used for dry runs and controlled DFS demonstrations (no device, no host).

It implements the same `UIEngine` interface as the real adapters and produces UiAutomator-style hierarchy XML that goes
through the same parser, so the explorer code path is identical.
"""
import struct, time, zlib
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


def _png():
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = zlib.compress(b"\x00\x00\x00\x00\xff")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


class SimulatedEngine(UIEngine):
    name = "simulated"

    def __init__(self, scenario="demo", back_mode="stack", flake=1, open_fails=False, tap_delay=0.0):
        if scenario not in GRAPHS:
            raise EngineError(f"unknown simulated scenario {scenario!r}; available: {sorted(GRAPHS)}")
        self.g = GRAPHS[scenario]
        self.start = self.g.get("start", "HOME")
        self.back_mode, self.flake_left, self.open_fails, self.tap_delay = back_mode, flake, open_fails, tap_delay
        self.package = None
        self.stack, self.foreground = [], None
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

    def observe(self):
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
        return _png()

    def close(self):
        self.log.append(("close", None))
