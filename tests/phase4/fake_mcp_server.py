#!/usr/bin/env python3
"""A local fake MCP server (test-only) speaking JSON-RPC over stdio in the style of Mobile MCP (`mobile`) or Maestro MCP (`maestro`), backed by the
spec-driven GraphSimEngine. It lets the adapters run end to end without a device or an execution host. It logs every tool call to a file."""
import sys, json, re, os, base64, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mobile-explorer", "scripts"))
from me_sim import GraphSimEngine, _png
mode, scenario, logp = sys.argv[1], sys.argv[2], sys.argv[3]
eng = GraphSimEngine(scenario); eng.open("com.sim.app", ".Home")
focus = {"el": None}
B = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")


def log(name, args):
    open(logp, "a").write(json.dumps({"tool": name, "args": args}) + "\n")


def state():
    scr = eng._scr()
    pkg = eng.PERM_PKG if scr["window"] == "permission" else (eng.package if eng.foreground == eng.package else eng.foreground)
    open(logp + ".state", "w").write(json.dumps({"package": pkg, "activity": scr["activity"], "kb": eng.kb}))


def nodes():
    root = ET.fromstring(eng.observe()["hierarchy_xml"])
    out = []
    def walk(n, depth):
        for c in n:
            l, t, r, b = [int(x) for x in B.fullmatch(c.get("bounds")).groups()]
            out.append({"cls": c.get("class"), "text": c.get("text"), "desc": c.get("content-desc"), "rid": c.get("resource-id"), "b": [l, t, r, b],
                        "click": c.get("clickable") == "true", "scroll": c.get("scrollable") == "true", "pw": c.get("password") == "true"})
            walk(c, depth + 1)
    walk(root, 0)
    return out


def elem_at(x, y):
    for n in reversed(nodes()):
        l, t, r, b = n["b"]
        if n["click"] and l <= x <= r and t <= y <= b:
            return {"bounds": n["b"], "text": n["text"], "desc": n["desc"], "editable": n["cls"].endswith("EditText"), "resource_id": n["rid"]}
    return {"bounds": [x, y, x + 1, y + 1], "text": "", "desc": "", "editable": False, "resource_id": ""}


def text(s): return {"content": [{"type": "text", "text": s}]}
def image(): return {"content": [{"type": "image", "data": base64.b64encode(_png()).decode(), "mimeType": "image/png"}]}


def mobile_call(name, a):
    if name == "mobile_list_available_devices": return text(json.dumps({"devices": [{"id": "emulator-5554"}]}))
    if name == "mobile_get_foreground_app": return text("Foreground app: X (com.sim.app)")
    if name == "mobile_get_screen_size": return text("Screen size is 1080x2160 pixels")
    if name == "mobile_launch_app": eng.activate(a["packageName"]); return text("ok")
    if name == "mobile_take_screenshot": return image()
    if name == "mobile_press_button":
        if a["button"] != "BACK": return {"isError": True, "content": [{"type": "text", "text": "only BACK"}]}
        eng.back(); return text("ok")
    if name == "mobile_click_on_screen_at_coordinates":
        e = elem_at(a["x"], a["y"]); focus["el"] = e; eng.tap(e); return text("ok")
    if name == "mobile_type_keys":
        eng.input_text(focus["el"], a["text"]); return text("ok")
    if name == "mobile_swipe_on_screen":
        d = {"up": "down", "down": "up", "left": "right", "right": "left"}[a["direction"]]    # swiping the content up scrolls the list down
        cont = {"bounds": [0, 0, 1080, 2160]}
        eng.scroll(cont, d); return text("ok")
    if name == "mobile_list_elements_on_screen":
        lines = ["One element per line: @ref Type text= label= name= value= id= at=x,y size=WxH [focused] [selected] [checked] [disabled]"]
        for i, n in enumerate(nodes(), 1):
            l, t, r, b = n["b"]; typ = n["cls"].split(".")[-1]
            parts = [f"@e{i}", typ] + ([f'text="{n["text"]}"'] if n["text"] else []) + ([f'label="{n["desc"]}"'] if n["desc"] else []) + ([f'id="{n["rid"]}"'] if n["rid"] else [])
            lines.append(" ".join(parts) + f" at={l},{t} size={r - l}x{b - t}")
        return text("\n".join(lines))
    return {"isError": True, "content": [{"type": "text", "text": "unknown tool " + name}]}


FAILFILE = sys.argv[4] if len(sys.argv) > 4 else None


def _inject_lost():
    """Test hook: while the counter in FAILFILE is positive, inspect_screen fails like a Maestro driver whose adbd was killed."""
    if FAILFILE and os.path.exists(FAILFILE):
        n = int(open(FAILFILE).read() or 0)
        if n > 0:
            open(FAILFILE, "w").write(str(n - 1))
            return True
    return False


def maestro_call(name, a):
    if name == "list_devices": return text(json.dumps({"devices": [{"device_id": "emulator-5554"}]}))
    if name == "take_screenshot": return image()
    if name == "inspect_screen" and _inject_lost():
        return {"isError": True, "content": [{"type": "text", "text": "Failed to inspect screen: 'viewHierarchy' failed: INTERNAL - UiAutomation not connected!"}]}
    if name == "inspect_screen":
        def conv(x):
            d = {"b": x["bounds_s"], "cls": x["cls"]}
            if x["text"]: d["txt"] = x["text"]
            if x["desc"]: d["a11y"] = x["desc"]
            if x["rid"]: d["rid"] = x["rid"]
            if x["click"]: d["clickable"] = True
            if x["scroll"]: d["scroll"] = True
            return d
        root = ET.fromstring(eng.observe()["hierarchy_xml"])
        def walk(n):
            out = []
            for c in n:
                d = conv({"bounds_s": c.get("bounds"), "cls": c.get("class"), "text": c.get("text"), "desc": c.get("content-desc"), "rid": c.get("resource-id"),
                          "click": c.get("clickable") == "true", "scroll": c.get("scrollable") == "true"})
                kids = walk(c)
                if kids: d["c"] = kids
                out.append(d)
            return out
        return text(json.dumps({"ui_schema": {"platform": "android"}, "elements": walk(root)}))
    if name == "run":
        y = a["yaml"]; log("run.yaml", {"yaml": y})
        if not re.match(r"appId: [A-Za-z0-9_.]+\n---\n", y):         # the real engine rejects a flow without a config section ("Config Section Required")
            return {"isError": True, "content": [{"type": "text", "text": "Failed to run flow: Config Section Required"}]}
        if re.search(r'"[\d]+\.[\d]+%', y):                         # the real engine rejects fractional percentages
            return {"isError": True, "content": [{"type": "text", "text": 'Failed to run flow: For input string: "50.00"'}]}
        y = y.split("---\n", 1)[1]
        pt = re.search(r'point: "([\d.]+)%,([\d.]+)%"', y)
        if "- tapOn" in y and pt:
            x, yy = float(pt.group(1)) * 1080 / 100, float(pt.group(2)) * 2160 / 100
            e = elem_at(int(x), int(yy)); focus["el"] = e; eng.tap(e)
        elif "- back" in y: eng.back()
        elif "- launchApp" in y: eng.activate("com.sim.app")
        elif "- inputText" in y: eng.input_text(focus["el"], re.search(r'inputText: "([^"]*)"', y).group(1))
        elif "- swipe" in y:
            s = re.search(r'start: "([\d.]+)%,([\d.]+)%"\s+end: "([\d.]+)%,([\d.]+)%"', y); x0, y0, x1, y1 = [float(v) for v in s.groups()]
            dx, dy = x1 - x0, y1 - y0
            d = ("down" if dy < 0 else "up") if abs(dy) >= abs(dx) else ("right" if dx < 0 else "left")
            eng.scroll({"bounds": [0, 0, 1080, 2160]}, d)
        return text("ok")
    return {"isError": True, "content": [{"type": "text", "text": "unknown tool " + name}]}


for line in sys.stdin:
    try: m = json.loads(line)
    except ValueError: continue
    if "id" not in m: continue
    meth, i = m["method"], m["id"]
    if meth == "initialize": res = {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "fake"}}
    elif meth == "tools/list": res = {"tools": [{"name": "fake"}]}
    elif meth == "tools/call":
        name, args = m["params"]["name"], m["params"].get("arguments", {})
        log(name, args)
        res = mobile_call(name, args) if mode == "mobile" else maestro_call(name, args)
    else: res = {}
    state()
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": i, "result": res}) + "\n"); sys.stdout.flush()
