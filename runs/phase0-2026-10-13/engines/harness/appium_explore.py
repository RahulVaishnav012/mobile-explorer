import json, time
from me_common import *; from appium_client import Appium
dev = discover(); a = Appium(); T = Timer()
caps = {"platformName": "Android", "appium:automationName": "UiAutomator2", "appium:udid": dev["serial"],
        "appium:appPackage": dev["package"], "appium:appActivity": dev["activity"], "appium:noReset": True, "appium:newCommandTimeout": 120}
T.run("session_start", lambda: a.start(caps))
T.run("activateApp", lambda: a.script("mobile: activateApp", [{"appId": dev["package"]}])); time.sleep(2)
save("appium/20-main-source.xml", T.run("page_source", a.source))
save("appium/21-main.png", T.run("screenshot", a.screenshot), True)
a.stop()
