import sys, json, time
from me_common import *; from appium_client import Appium
dev = discover(); print(json.dumps(dev["props"]), dev["serial"], dev["package"], dev["activity"])
save("appium/10-discovery-device.json", json.dumps({k: v for k, v in dev.items() if k != "adb"}, indent=1))
a = Appium(); T = Timer()
caps = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:udid": dev["serial"],
        "appium:appPackage": dev["package"], "appium:appActivity": dev["activity"], "appium:noReset": True,
        "appium:newCommandTimeout": 120, "appium:adbExecTimeout": 60000}
T.run("session_start", lambda: a.start(caps))
src = T.run("page_source", a.source); save("appium/11-main-screen-source.xml", src)
png = T.run("screenshot", a.screenshot); save("appium/12-main-screen.png", png, True)
T.run("session_stop", a.stop)
save("appium/13-discovery-timing.json", json.dumps(T.rows, indent=1))
