import json, time, sys
from me_common import *; from appium_client import Appium
dev = discover(); PKG = dev["package"]; TAG = "appium"
EL = "element-6066-11e4-a52e-4f735466cecf"
caps = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:udid": dev["serial"],
        "appium:appPackage": PKG, "appium:appActivity": dev["activity"], "appium:noReset": True, "appium:newCommandTimeout": 180}
def ids(l): return [e[EL] for e in l]
def texts(a, cls="android.widget.Button"): return [a.text(i) for i in ids(a.find("class name", cls))]
def title_visible(a): return len(a.find("xpath", "//android.widget.TextView[@text='InjuredAndroid']")) > 0
def shot(a, rep, name):
    if rep == 1: save(f"{TAG}/shots/{name}.png", a.screenshot(), True)
results = []
for rep in (1, 2, 3):
    T = Timer(); a = Appium(); r = {"rep": rep, "scenarios": {}}
    def scen(sid, fn):
        t0 = len(T.rows); ok = True; note = ""
        try: note = fn() or ""
        except Exception as e: ok = False; note = f"{type(e).__name__}: {e}"[:300]
        r["scenarios"][sid] = {"pass": ok, "note": note, "seconds": round(sum(x["seconds"] for x in T.rows[t0:]), 2)}
        print(f"rep{rep} {sid} {'PASS' if ok else 'FAIL'} {note[:110]}", flush=True)
    try:
        T.run("session_start", lambda: a.start(caps))
        def s1():
            T.run("activateApp", lambda: a.script("mobile: activateApp", [{"appId": PKG}])); time.sleep(1.5)
            assert title_visible(a), "title not visible"; shot(a, rep, "S1-main")
        def s2():
            t = T.run("find_buttons", lambda: texts(a)); assert len(t) >= 11 and "FLAG ONE - LOGIN" in t, f"buttons={len(t)}"; return f"{len(t)} buttons"
        def s3():
            e = a.find("xpath", "//android.widget.Button[@text='FLAG ONE - LOGIN']"); assert e, "button missing"
            T.run("tap_flag_one", lambda: a.click(e[0][EL])); time.sleep(1.2)
            assert not title_visible(a), "still on main"; assert a.find("class name", "android.widget.EditText"), "no input field"; shot(a, rep, "S3-flag-one")
        def s4():
            f = a.find("class name", "android.widget.EditText")[0][EL]; T.run("type", lambda: a.send_keys(f, "me-test-123"))
            got = a.text(f); assert got == "me-test-123", f"read back {got!r}"; shot(a, rep, "S4-typed")
        def s5():
            T.run("back", a.back); time.sleep(1); assert title_visible(a), "main not visible after back"
        def s6():
            before = texts(a)
            T.run("scroll", lambda: a.script("mobile: scrollGesture", [{"left": 100, "top": 400, "width": 800, "height": 1200, "direction": "down", "percent": 0.8}])); time.sleep(1)
            after = texts(a); assert set(before) != set(after), "visible set unchanged"; shot(a, rep, "S6-scrolled")
            a.script("mobile: scrollGesture", [{"left": 100, "top": 400, "width": 800, "height": 1200, "direction": "up", "percent": 1.0}]); return f"{len(before)}->{len(after)} visible"
        def s7():
            o = a.find("xpath", "//android.widget.ImageView[@clickable='true']"); assert o, "overflow icon missing"
            T.run("open_menu", lambda: a.click(o[-1][EL])); time.sleep(1)
            items = a.find("class name", "android.widget.TextView"); popup = [i for i in items if a.text(i[EL]) not in ("InjuredAndroid", "")]
            shot(a, rep, "S7-menu"); n = len(a.find("xpath", "//*[contains(@resource-id,'title')]"))
            assert n >= 1, "no menu item"; T.run("dismiss", a.back); time.sleep(1); assert title_visible(a), "main not visible after dismiss"; return f"{n} menu items"
        def s8():
            T.run("terminate", lambda: a.script("mobile: terminateApp", [{"appId": PKG}])); time.sleep(1)
            st = a.script("mobile: queryAppState", [{"appId": PKG}]); assert st == 1, f"state after terminate={st} (1=not running)"
            T.run("launch", lambda: a.script("mobile: activateApp", [{"appId": PKG}])); time.sleep(2.5)
            assert title_visible(a), "main not visible after relaunch"; shot(a, rep, "S8-relaunched")
        for sid, fn in (("S1", s1), ("S2", s2), ("S3", s3), ("S4", s4), ("S5", s5), ("S6", s6), ("S7", s7), ("S8", s8)): scen(sid, fn)
    except Exception as e:
        r["fatal"] = f"{type(e).__name__}: {e}"[:300]; print("FATAL", r["fatal"], flush=True)
    finally:
        try: a.stop()
        except Exception as e: r["stop_error"] = str(e)[:200]
    r["steps"] = T.rows; results.append(r)
save(f"{TAG}/30-baseline-results.json", json.dumps(results, indent=1))
tot = sum(len(r["scenarios"]) for r in results); ok = sum(v["pass"] for r in results for v in r["scenarios"].values())
print(f"APPIUM TOTAL {ok}/{tot} scenario-runs passed")
