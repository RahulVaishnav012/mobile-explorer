import json
from mcp_client import *; from me_common import save
m = MCP(); info = m.init(); print(json.dumps(info.get("serverInfo")), info.get("protocolVersion"))
tools = m.tools(); save("mobilemcp/00-tools.json", json.dumps([{"name": t["name"], "description": t.get("description", "")[:160], "params": list(t.get("inputSchema", {}).get("properties", {}))} for t in tools], indent=1))
for t in tools: print(t["name"], list(t.get("inputSchema", {}).get("properties", {})))
r = m.call("mobile_list_available_devices"); print("DEVICES:", text_of(r)[:400])
m.close(); print("stderr:", "".join(m.err)[-300:])
