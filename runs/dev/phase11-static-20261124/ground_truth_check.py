#!/usr/bin/env python3
"""Independent ground-truth check (dev evidence): each fixture's SOURCE (AndroidManifest.xml and Java string literals, parsed here with ElementTree and regular expressions, not with ME code) against the static inventory of its APK."""
import glob, json, os, re, sys, xml.etree.ElementTree as ET
ROOT = "/home/kali/Desktop/Mobile Exploration"; D = ROOT + "/runs/dev/phase11-static-20261124"
SRC = {"netlab": ROOT + "/runs/dev/phase9-network-20261117/fixture/source", "statelab": ROOT + "/runs/dev/phase3-fixture-20261022-023106/fixture", "authlab": ROOT + "/runs/dev/phase8-fixture-20261113/source"}
A = "{http://schemas.android.com/apk/res/android}"
res, ok_all = {}, True
for name, src in SRC.items():
    inv = json.load(open(f"{D}/04-final-analysis/{name}/inventory.json"))
    root = ET.parse(src + "/AndroidManifest.xml").getroot(); pkg = root.get("package")
    perms = sorted(p.get(A + "name") for p in root.findall("uses-permission"))
    comps = {}
    for tag in ("activity", "service", "receiver", "provider"):
        for c in root.iter(tag):
            n = c.get(A + "name"); n = pkg + n if n.startswith(".") else n
            launcher = any(a.get(A + "name") == "android.intent.action.MAIN" for a in c.iter("action")) and any(a.get(A + "name") == "android.intent.category.LAUNCHER" for a in c.iter("category"))
            comps[n] = {"kind": tag, "exported": c.get(A + "exported") == "true" if c.get(A + "exported") else None, "launcher": launcher}
    ic = {c["name"]: c for c in inv["manifest"]["components"]}
    checks = {"package": inv["identity"]["package"] == pkg, "permissions": sorted(p["name"] for p in inv["manifest"]["uses_permissions"]) == perms,
              "components": set(ic) == set(comps) and all(ic[n]["kind"] == v["kind"] and (v["exported"] is None or ic[n]["exported"] == v["exported"]) and ((ic[n]["entry_point"] == "launcher") == v["launcher"]) for n, v in comps.items())}
    java = "\n".join(open(f).read() for f in glob.glob(src + "/**/*.java", recursive=True))
    lit = set(re.findall(r'"((?:[^"\\\n]|\\.)*)"', java))
    urls = sorted({re.sub(r"[?#].*$", "", s) for s in lit if re.match(r"^https?://", s)})
    got = sorted({f"{u['scheme']}://{u['host']}" + (f":{u['port']}" if u.get("port") else "") + u["path"] for u in inv["references"]["exact_urls"]})
    paths = sorted({re.sub(r"\d+", "{num}", s.split("?")[0]) for s in lit if re.match(r"^/[A-Za-z]", s) and "/" in s[1:]})
    gp = sorted({e["path"] for e in inv["references"]["exact_path_strings"]})
    checks["exact_urls_equal_source_literals"] = got == urls
    checks["path_strings_equal_source_literals"] = gp == paths
    nsc_src = src + "/res/xml/network_security_config.xml"
    if os.path.exists(nsc_src):
        r = ET.parse(nsc_src).getroot(); doms = sorted((d.text, d.get("includeSubdomains") == "true") for d in r.iter("domain"))
        n = inv["network_security_config"][0]
        checks["network_security_config"] = (n["base_cleartext_permitted"] == (r.find("base-config").get("cleartextTrafficPermitted") == "true") and sorted((d["domain"], d["include_subdomains"]) for dc in n["domain_configs"] for d in dc["domains"]) == doms
                                             and sorted(n["trust_anchor_sources"]) == sorted(c.get("src") for c in r.iter("certificates")))
    res[name] = {"checks": checks, "source_urls": urls, "source_paths": paths}
    ok_all &= all(checks.values())
json.dump({"all_ok": ok_all, "results": res}, open(D + "/04-final-analysis/ground-truth-check.json", "w"), indent=1)
for n, r in res.items():
    print(n, {k: v for k, v in r["checks"].items()}, "| source urls", len(r["source_urls"]), "paths", len(r["source_paths"]))
print("ALL OK" if ok_all else "MISMATCH")
sys.exit(0 if ok_all else 1)
