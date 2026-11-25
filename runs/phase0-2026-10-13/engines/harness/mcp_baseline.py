import json, re, time, base64
from mcp_client import *; from me_common import *
dev = discover(); PKG, SER, ACT = dev["package"], dev["serial"], dev["activity"]; D = {"device": SER}; TAG = "mobilemcp"
LINE = re.compile(r'^@(e\d+) (\S+)(.*)$')
def parse(t):
    els = []
    for l in t.splitlines():
        m = LINE.match(l.strip())
        if not m: continue
        rest = m.group(3); g = lambda k: (re.search(k + r'="([^"]*)"', rest) or [None, ""])[1]
        a = re.search(r'at=(\d+),(\d+)', rest); s = re.search(r'size=(\d+)x(\d+)', rest)
        els.append(dict(ref=m.group(1), type=m.group(2), text=g("text"), label=g("label"), id=g("id"),
                        x=int(a.group(1)) if a else 0, y=int(a.group(2)) if a else 0, w=int(s.group(1)) if s else 0, h=int(s.group(2)) if s else 0))
    return els
m = MCP(); m.init(); results = []
def els(): return parse(text_of(m.call("mobile_list_elements_on_screen", D)))
def label(e): return e["text"] or e["label"]
def title_visible(): return any(label(e) == "InjuredAndroid" and "systemui" not in e["id"] for e in els())
def tap(e): m.call("mobile_click_on_screen_at_coordinates", {**D, "x": e["x"] + e["w"] // 2, "y": e["y"] + e["h"] // 2})
def find(es, txt): return next((e for e in es if label(e) == txt), None)
def press(b): m.call("mobile_press_button", {**D, "button": b})
def shot(rep, name):
    if rep == 1:
        r = m.call("mobile_take_screenshot", D); img = next(c for c in r["content"] if c.get("type") == "image")
        save(f"{TAG}/shots/{name}.png", base64.b64decode(img["data"]), True)
for rep in (1, 2, 3):
    T = Timer(); r = {"rep": rep, "scenarios": {}}
    def scen(sid, fn):
        ssh(f"{dev['adb']} shell am start -n {PKG}/{ACT} </dev/null >/dev/null 2>&1"); time.sleep(1)   # neutral harness reset, same as Maestro run
        t0 = len(T.rows); ok = True; note = ""
        try: note = fn() or ""
        except Exception as e: ok = False; note = f"{type(e).__name__}: {e}"[:300]
        r["scenarios"][sid] = {"pass": ok, "note": note, "seconds": round(sum(x["seconds"] for x in T.rows[t0:]), 2)}
        print(f"rep{rep} {sid} {'PASS' if ok else 'FAIL'} {note[:110]}", flush=True)
    def s1():
        T.run("launch_app", lambda: m.call("mobile_launch_app", {**D, "packageName": PKG})); time.sleep(1.5)
        assert T.run("list_elements", title_visible), "title not visible"; shot(rep, "S1-main")
    def s2():
        es = T.run("list_elements", els); b = [label(e) for e in es if e["type"] == "Button"]
        assert len(b) >= 11 and "FLAG ONE - LOGIN" in b, f"buttons={len(b)}"; return f"{len(b)} buttons"
    def s3():
        e = find(els(), "FLAG ONE - LOGIN"); assert e, "button missing"
        T.run("tap_flag_one", lambda: tap(e)); time.sleep(1.2); es = T.run("list_elements", els)
        assert not any(label(x) == "InjuredAndroid" and "systemui" not in x["id"] for x in es), "still on main"
        assert any(x["type"] == "EditText" for x in es), "no input field"; shot(rep, "S3-flag-one"); press("BACK"); time.sleep(0.8)
    def s4():
        e = find(els(), "FLAG ONE - LOGIN"); tap(e); time.sleep(1.2)
        f = next(x for x in els() if x["type"] == "EditText"); T.run("tap_field", lambda: tap(f)); time.sleep(0.6)
        T.run("type", lambda: m.call("mobile_type_keys", {**D, "text": "me-test-123", "submit": False})); time.sleep(0.8)
        es = els(); assert any("me-test-123" in (x["text"] + x["label"]) for x in es), "typed text not found"; shot(rep, "S4-typed")
        backs = 0
        for _ in range(3):
            press("BACK"); backs += 1; time.sleep(0.8)
            if title_visible(): break
        assert title_visible(), "main not visible after back"; return f"{backs} BACK presses (keyboard)"
    def s5():
        tap(find(els(), "FLAG ONE - LOGIN")); time.sleep(1.2); T.run("back", lambda: press("BACK")); time.sleep(0.8); assert title_visible(), "main not visible"
    def s6():
        before = {label(e) for e in els() if e["type"] == "Button"}
        T.run("swipe", lambda: m.call("mobile_swipe_on_screen", {**D, "direction": "up", "x": 540, "y": 1500, "distance": 900})); time.sleep(1)
        after = {label(e) for e in els() if e["type"] == "Button"}; assert before != after, "visible set unchanged"; shot(rep, "S6-scrolled")
        m.call("mobile_swipe_on_screen", {**D, "direction": "down", "x": 540, "y": 600, "distance": 1500}); return f"{len(before)}->{len(after)} buttons"
    def s7():
        es = els(); o = next((e for e in es if "more options" in e["label"].lower()), None); assert o, "overflow not found in element list"
        T.run("open_menu", lambda: tap(o)); time.sleep(1); es = els(); items = [label(e) for e in es if label(e) in ("Settings", "Contact")]
        assert len(items) == 2, f"menu items={items}"; shot(rep, "S7-menu"); T.run("dismiss", lambda: press("BACK")); time.sleep(1); assert title_visible(), "main not visible"; return f"{len(items)} menu items"
    def s8():
        T.run("terminate", lambda: m.call("mobile_terminate_app", {**D, "packageName": PKG})); time.sleep(1)
        pid = ssh(f"{dev['adb']} shell pidof {PKG} </dev/null")[1].strip(); assert not pid, f"process still running pid={pid} (checked via adb)"
        T.run("launch", lambda: m.call("mobile_launch_app", {**D, "packageName": PKG})); time.sleep(2.5); assert title_visible(), "main not visible after relaunch"; shot(rep, "S8-relaunched")
    try:
        for sid, fn in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4), ("S5", s5), ("S6", s6), ("S7", s7), ("S8", s8)): scen(sid, fn)
    except Exception as e: r["fatal"] = str(e)[:300]; print("FATAL", r["fatal"])
    r["steps"] = T.rows; results.append(r)
m.close(); save(f"{TAG}/30-baseline-results.json", json.dumps(results, indent=1))
save(f"{TAG}/31-server-stderr.txt", "".join(m.err)[-4000:])
tot = sum(len(r["scenarios"]) for r in results); ok = sum(v["pass"] for r in results for v in r["scenarios"].values())
print(f"MOBILE-MCP TOTAL {ok}/{tot} scenario-runs passed")
