import json
from mcp_client import *; from me_common import save
m = MCP(); m.init(); D = {"device": "emulator-5554"}
r = m.call("mobile_launch_app", {**D, "packageName": "b3nac.injuredandroid"}); print("launch:", text_of(r)[:200])
r = m.call("mobile_list_elements_on_screen", D); t = text_of(r); save("mobilemcp/01-list-elements-sample.json", t); print(t[:900])
r = m.call("mobile_get_foreground_app", D); print("fg:", text_of(r)[:200])
r = m.call("mobile_take_screenshot", D); print("shot content types:", [c.get("type") for c in r.get("content", [])], [len(c.get("data", "")) for c in r.get("content", [])])
m.close()
