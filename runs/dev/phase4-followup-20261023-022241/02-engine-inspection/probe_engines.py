"""Read-only engine probe (test-only): inside one exclusive device session, start ONE engine's MCP server, list its tools and call only
read-only tools (devices, foreground app, screen size, element list / inspect_screen, screenshot). No tap, no launch, no input.
Usage: python3 -B probe_engines.py <mobilemcp|maestro> <out-dir>   (env: ME_SSH_ALIAS ME_ANDROID_SDK_ROOT ME_JAVA_HOME ME_DEVICE_SERIAL)"""
import sys, os, json
sys.path.insert(0, "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts")
import me_runner, engine_mcp
which, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
serial, sdk = os.environ["ME_DEVICE_SERIAL"], os.environ["ME_ANDROID_SDK_ROOT"]
eng = os.environ.get("ME_ENGINES_DIR", "$HOME/me-engines")
scope = me_runner.RunScope(host=os.environ["ME_SSH_ALIAS"])
with scope.session(serial, f"probe_{which}"):
    if which == "mobilemcp":
        cmd = f"ANDROID_HOME={sdk} ANDROID_SDK_ROOT={sdk} PATH={sdk}/platform-tools:$PATH exec node {eng}/mobile-mcp/node_modules/.bin/mcp-server-mobile"
        allowed = ["mobile_list_available_devices", "mobile_get_foreground_app", "mobile_get_screen_size", "mobile_list_elements_on_screen", "mobile_take_screenshot"]
    else:
        java = os.environ["ME_JAVA_HOME"]
        cmd = (f"JAVA_HOME={java} MAESTRO_CLI_NO_ANALYTICS=1 MAESTRO_CLI_ANALYSIS_NOTIFICATION_DISABLED=true ANDROID_HOME={sdk} PATH={sdk}/platform-tools:$PATH "
               f"exec {eng}/maestro/maestro/bin/maestro mcp")
        allowed = ["list_devices", "inspect_screen", "take_screenshot"]
    m = engine_mcp.McpStdio(scope, cmd, allowed, which, serial)
    try:
        m.start()
        tools = m.tools(); open(out + "/tools.json", "w").write(json.dumps(tools, indent=1))
        print("tools:", len(tools))
        D = {"device": serial} if which == "mobilemcp" else {"device_id": serial}
        calls = [("mobile_list_available_devices", {}), ("mobile_get_foreground_app", D), ("mobile_get_screen_size", D), ("mobile_list_elements_on_screen", D)] if which == "mobilemcp" \
            else [("list_devices", {}), ("inspect_screen", D)]
        for name, args in calls:
            r = m.call(name, args, timeout=120)
            t = m.text(r); open(f"{out}/{name}.txt", "w").write(t); print(name, len(t), t[:300].replace("\n", " | "))
        shot = "mobile_take_screenshot" if which == "mobilemcp" else "take_screenshot"
        img = m.image(m.call(shot, D, timeout=120)); open(out + "/screenshot.png", "wb").write(img); print("screenshot bytes", len(img))
    finally:
        m.close()
