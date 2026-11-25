"""Phase 6: Android platform intelligence. Parsers for what the device and the installed APK report (package, components, runtime context),
the inventory record (`me.platform/1`) with the source of every observation, and the correlation of an inventory with a recorded exploration.
Standard library only; nothing here touches a device (the collector lives in me_lifecycle.Ops.platform)."""
import glob, json, os, re

SCHEMA = "me.platform/1"
KINDS = ("activity", "activity-alias", "service", "receiver", "provider")
SCOPE_NOTES = ("Empty limitations means no source failed or disagreed; it is not a claim that the platform inventory is complete.",
               "Components are the ones declared in the manifest of the installed base APK; receivers, services and providers registered at runtime, and components of split or dynamic-feature APKs, are not enumerated.",
               "`exported` follows the manifest and the target-SDK defaults; the effective access also depends on permissions and the platform release, and was not tested.",
               "Declared is not observed and observed is not reachable: reachability of a component was not tested, and an exported component is not a finding without separate evidence.")
PROP_KEYS = ("ro.build.version.release", "ro.build.version.sdk", "ro.product.model", "ro.product.manufacturer", "ro.product.cpu.abi",
             "ro.kernel.qemu", "ro.hardware", "ro.build.characteristics", "ro.build.fingerprint")


# ---- AndroidManifest.xml (aapt2 dump xmltree) -----------------------------------------------------------------------
_ATTR = re.compile(r'^A: (?:[^\s(=]*:)?([A-Za-z_][\w.\-]*)(?:\(0x[0-9a-fA-F]+\))?=(.*)$')


def _value(raw):
    raw = raw.strip()
    if raw.startswith('"'):
        end = raw.find('"', 1)
        while end != -1 and raw[end - 1] == "\\":
            end = raw.find('"', end + 1)
        return raw[1:end] if end != -1 else raw[1:]
    if raw in ("true", "false"):
        return raw == "true"
    m = re.match(r"^\(type 0x12\)(0x[0-9a-fA-F]+)$", raw)             # boolean encoded as a typed integer
    if m:
        return int(m.group(1), 16) != 0
    if re.match(r"^-?\d+$", raw):
        return int(raw)
    return raw


def parse_xmltree(text):
    """The element tree of an `aapt2 dump xmltree` text: [{'tag', 'attrs', 'children'}]. Namespace prefixes are dropped from attribute names."""
    root = {"tag": "#root", "attrs": {}, "children": [], "indent": -1}
    stack = [root]
    for line in text.splitlines():
        s = line.lstrip(" ")
        indent = len(line) - len(s)
        if s.startswith("E: "):
            node = {"tag": s[3:].split(" (line=")[0].strip(), "attrs": {}, "children": [], "indent": indent}
            while stack and stack[-1]["indent"] >= indent:
                stack.pop()
            stack[-1]["children"].append(node)
            stack.append(node)
        elif s.startswith("A: ") and len(stack) > 1:
            m = _ATTR.match(s)
            if m:
                stack[-1]["attrs"][m.group(1)] = _value(m.group(2))
    return root["children"]


def _qualify(pkg, name):
    if not name:
        return name
    if name.startswith("."):
        return pkg + name
    return name if "." in name else pkg + "." + name


def _filters(node):
    out = []
    for f in node["children"]:
        if f["tag"] != "intent-filter":
            continue
        e = {"actions": [], "categories": [], "data": []}
        for c in f["children"]:
            if c["tag"] == "action":
                e["actions"].append(c["attrs"].get("name"))
            elif c["tag"] == "category":
                e["categories"].append(c["attrs"].get("name"))
            elif c["tag"] == "data":
                e["data"].append({k: v for k, v in c["attrs"].items() if k in ("scheme", "host", "port", "path", "pathPrefix", "pathPattern", "mimeType")})
        out.append(e)
    return out


def _exported(node, target_sdk, filters):
    """(exported, basis). An explicit attribute wins; without one the platform default of the manifest's target SDK applies."""
    if "exported" in node["attrs"]:
        return bool(node["attrs"]["exported"]), "explicit"
    if node["tag"] == "provider":
        return (False, "default_false_target_sdk_17_or_later") if (target_sdk or 0) >= 17 else (True, "default_true_target_sdk_below_17")
    if filters:
        return True, "implied_by_intent_filter"
    return False, "default_false_no_intent_filter"


def parse_manifest(text):
    """The declared structure of an app: identity, SDK levels, permissions, application flags and every component with its exported state,
    intent filters and entry-point role. Raises ValueError when the text holds no manifest."""
    tree = parse_xmltree(text)
    man = next((n for n in tree if n["tag"] == "manifest"), None)
    if man is None:
        raise ValueError("no manifest element")
    pkg = man["attrs"].get("package")
    sdk = next((c for c in man["children"] if c["tag"] == "uses-sdk"), {"attrs": {}})["attrs"]
    target = sdk.get("targetSdkVersion")
    app = next((c for c in man["children"] if c["tag"] == "application"), {"attrs": {}, "children": []})
    out = {"package": pkg, "version_code": man["attrs"].get("versionCode"), "version_name": man["attrs"].get("versionName"),
           "min_sdk": sdk.get("minSdkVersion"), "target_sdk": target, "compile_sdk": man["attrs"].get("compileSdkVersion"),
           "uses_permissions": sorted({c["attrs"].get("name") for c in man["children"] if c["tag"] in ("uses-permission", "uses-permission-sdk-23") and c["attrs"].get("name")}),
           "declared_permissions": sorted({c["attrs"].get("name") for c in man["children"] if c["tag"] == "permission" and c["attrs"].get("name")}),
           "application": {k: app["attrs"].get(k) for k in ("label", "name", "debuggable", "allowBackup", "usesCleartextTraffic", "networkSecurityConfig", "largeHeap") if k in app["attrs"]},
           "components": []}
    for n in app["children"]:
        if n["tag"] not in KINDS:
            continue
        flt = _filters(n)
        exp, basis = _exported(n, target if isinstance(target, int) else None, flt)
        launcher = any("android.intent.action.MAIN" in f["actions"] and "android.intent.category.LAUNCHER" in f["categories"] for f in flt)
        deeplinks = sorted({d["scheme"] for f in flt if "android.intent.action.VIEW" in f["actions"] for d in f["data"] if d.get("scheme")})
        c = {"kind": n["tag"], "name": _qualify(pkg, n["attrs"].get("name")), "exported": exp, "exported_basis": basis,
             "enabled": n["attrs"].get("enabled", True), "permission": n["attrs"].get("permission"), "intent_filters": flt,
             "entry_point": "launcher" if launcher else ("deep_link" if deeplinks else None)}
        if deeplinks:
            c["deep_link_schemes"] = deeplinks
        if n["tag"] == "activity-alias":
            c["target_activity"] = _qualify(pkg, n["attrs"].get("targetActivity"))
        if n["tag"] == "provider":
            c["authorities"] = n["attrs"].get("authorities")
            c["read_permission"], c["write_permission"] = n["attrs"].get("readPermission"), n["attrs"].get("writePermission")
            c["grant_uri_permissions"] = bool(n["attrs"].get("grantUriPermissions", False))
            c["path_permissions"] = sum(1 for x in n["children"] if x["tag"] == "path-permission")
        out["components"].append(c)
    return out


# ---- dumpsys package ------------------------------------------------------------------------------------------------
def _kv(line, key):
    m = re.search(r"(?<![\w.])" + re.escape(key) + r"=(\S*)", line)
    return m.group(1) if m else None


def parse_dumpsys_package(text, package):
    """Installed-package metadata and the resolver tables of `dumpsys package <pkg>` (the device's own view of the app)."""
    out = {"found": False, "resolver_components": {"activity": [], "receiver": [], "service": []}}
    section, tables = None, {"Activity Resolver Table:": "activity", "Receiver Resolver Table:": "receiver", "Service Resolver Table:": "service"}
    seen = {k: set() for k in tables.values()}
    for line in text.splitlines():
        if line.strip() in tables and not line.startswith(" "):
            section = tables[line.strip()]
            continue
        if section and line and not line.startswith(" "):
            section = None
        if section:
            for m in re.finditer(r"\s" + re.escape(package) + r"/(\S+) filter", line):
                seen[section].add(_qualify(package, m.group(1)))
    out["resolver_components"] = {k: sorted(v) for k, v in seen.items()}
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith(f"  Package [{package}]")), None)
    if start is None:
        return out
    block = []
    for l in lines[start + 1:]:
        if re.match(r"^  \S", l):                                         # the next two-space entry ends the package block
            break
        block.append(l)
    out["found"] = True
    text_b = "\n".join(block)
    for key, name in (("userId", "uid"), ("codePath", "code_path"), ("resourcePath", "resource_path"), ("dataDir", "data_dir"), ("primaryCpuAbi", "primary_cpu_abi"),
                      ("versionName", "version_name"), ("firstInstallTime", None), ("lastUpdateTime", None), ("installerPackageName", "installer"),
                      ("timeStamp", "package_timestamp")):
        m = re.search(r"^\s*" + key + r"=(.*)$", text_b, re.M)
        if m:
            out[name or re.sub(r"([A-Z])", lambda x: "_" + x.group(1).lower(), key)] = m.group(1).strip()
    m = re.search(r"versionCode=(\d+)(?: minSdk=(\d+))?(?: targetSdk=(\d+))?", text_b)
    if m:
        out["version_code"] = int(m.group(1))
        out["min_sdk"] = int(m.group(2)) if m.group(2) else None
        out["target_sdk"] = int(m.group(3)) if m.group(3) else None
    if "uid" not in out:                                                    # Android 14 package dumps print appId= instead of userId=
        m = re.search(r"^\s*appId=(\d+)", text_b, re.M)
        if m:
            out["uid"] = m.group(1)
    if "uid" in out and out["uid"].isdigit():
        out["uid"] = int(out["uid"])
    m = re.search(r"^\s*pkgFlags=\[(.*?)\]", text_b, re.M)
    out["package_flags"] = m.group(1).split() if m else []
    out["system"] = "SYSTEM" in out["package_flags"]

    def perm_list(title):
        m = re.search(r"^\s*" + title + r":\n((?:\s{6,}.*\n?)*)", text_b, re.M)
        return [x.strip().split(":")[0] for x in m.group(1).splitlines() if x.strip()] if m else []
    out["requested_permissions"] = perm_list("requested permissions")
    out["install_permissions_granted"] = [x for x in perm_list("install permissions")]
    out["runtime_permissions"] = {}
    for m in re.finditer(r"^\s+([\w.]+): granted=(true|false)", text_b, re.M):
        out["runtime_permissions"][m.group(1)] = m.group(2) == "true"
    m = re.search(r"User 0: (.*)", text_b)
    if m:
        u = m.group(1)
        out["user0"] = {k: _kv(u, k) for k in ("installed", "hidden", "suspended", "stopped", "notLaunched", "enabled")}
    return out


def parse_resumed(text, package):
    """Activities of `package` reported as resumed by `dumpsys activity activities` (qualified class names, no repeats)."""
    seen = []
    for m in re.finditer(r"ActivityRecord\{[0-9a-f]+ u\d+ ([\w.]+)/(\S+) t\d+", text):
        if m.group(1) == package:
            q = _qualify(package, m.group(2))
            if q not in seen:
                seen.append(q)
    return seen


def parse_resumed_any(text):
    """Every resumed activity `dumpsys activity activities` lists, in order, as {'package', 'activity'} (no repeats). The first is the focused one."""
    out, seen = [], set()
    for m in re.finditer(r"ActivityRecord\{[0-9a-f]+ u\d+ ([\w.]+)/(\S+) t\d+", text):
        q = (m.group(1), _qualify(m.group(1), m.group(2)))
        if q not in seen:
            seen.add(q)
            out.append({"package": q[0], "activity": q[1]})
    return out


def parse_sections(text):
    """Split the collector output at its `@@name` markers."""
    out, cur = {}, None
    for line in text.splitlines():
        if line.startswith("@@"):
            cur = line[2:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip("\n") for k, v in out.items()}


def runtime_context(props, serial):
    """Android release, SDK, model, ABI and whether the device is an emulator, each with the property it came from."""
    qemu, hw, chars = props.get("ro.kernel.qemu"), props.get("ro.hardware") or "", props.get("ro.build.characteristics") or ""
    basis = []
    if qemu == "1":
        basis.append("ro.kernel.qemu=1")
    if hw in ("ranchu", "goldfish"):
        basis.append(f"ro.hardware={hw}")
    if "emulator" in chars:
        basis.append(f"ro.build.characteristics={chars}")
    if (serial or "").startswith("emulator-"):
        basis.append(f"serial={serial}")
    sdk = props.get("ro.build.version.sdk")
    return {"android_release": props.get("ro.build.version.release") or None, "sdk_level": int(sdk) if (sdk or "").isdigit() else None,
            "model": props.get("ro.product.model") or None, "manufacturer": props.get("ro.product.manufacturer") or None,
            "abi": props.get("ro.product.cpu.abi") or None, "build_fingerprint": props.get("ro.build.fingerprint") or None,
            "device_kind": "emulator" if basis else ("physical" if props else "unknown"), "device_kind_basis": basis or ["no emulator property present"]}


def parse_props(text):
    out = {}
    for l in text.splitlines():
        if "=" in l:
            k, v = l.split("=", 1)
            out[k.strip()] = v.strip()
    return out


# ---- the inventory --------------------------------------------------------------------------------------------------
def build_inventory(package, serial, sections, manifest_text, apk, collected_at):
    """Combine the device sections and the manifest text into one record. Every group names where it came from; a source that failed is listed under
    `limitations` and its group is left empty rather than guessed."""
    lim, src = [], {}
    props = parse_props(sections.get("props", ""))
    ctx = runtime_context(props, serial)
    dp = parse_dumpsys_package(sections.get("dumpsys_package", ""), package)
    if not dp["found"]:
        lim.append("dumpsys package did not list the package: installed-package metadata is missing")
    paths = [l[len("package:"):] for l in sections.get("pm_path", "").splitlines() if l.startswith("package:")]
    man = None
    if manifest_text:
        try:
            man = parse_manifest(manifest_text)
        except ValueError as e:
            lim.append(f"the manifest could not be parsed ({e}): declared components are missing")
    else:
        lim.append("the installed APK's manifest was not read: declared components are missing")
    src.update(runtime_context="device:getprop", installed_package="device:dumpsys package", install_location="device:pm path + dumpsys package codePath",
               declared="manifest:" + ((apk or {}).get("sha256") or "unknown apk"), foreground="device:dumpsys activity activities", process="device:pidof")
    pids = [int(x) for x in sections.get("pids", "").split() if x.isdigit()]
    resumed = parse_resumed(sections.get("resumed", ""), package)
    any_resumed = parse_resumed_any(sections.get("resumed", ""))
    focus = any_resumed[0] if any_resumed else None
    package_block = {"name": package, "version_name": dp.get("version_name") or (man or {}).get("version_name"),
                     "version_code": dp.get("version_code") if dp.get("version_code") is not None else (man or {}).get("version_code"),
                     "min_sdk": dp.get("min_sdk") if dp.get("min_sdk") is not None else (man or {}).get("min_sdk"),
                     "target_sdk": dp.get("target_sdk") if dp.get("target_sdk") is not None else (man or {}).get("target_sdk"),
                     "compile_sdk": (man or {}).get("compile_sdk"), "uid": dp.get("uid"), "installer": dp.get("installer"),
                     "first_install_time": dp.get("firstInstallTime") or dp.get("first_install_time"), "last_update_time": dp.get("lastUpdateTime") or dp.get("last_update_time"),
                     "system_package": dp.get("system"), "flags": dp.get("package_flags", []),
                     "install_location": {"apk_paths": paths, "code_path": dp.get("code_path"), "data_dir": dp.get("data_dir"), "primary_cpu_abi": dp.get("primary_cpu_abi")}}
    if man and dp.get("version_code") is not None and man.get("version_code") is not None and dp["version_code"] != man["version_code"]:
        lim.append(f"version code differs between the device ({dp['version_code']}) and the manifest ({man['version_code']})")
    comps = (man or {}).get("components", [])
    resolver = dp.get("resolver_components", {})
    declared_names = {c["name"] for c in comps}
    for kind, names in resolver.items():
        for n in names:
            if man and n not in declared_names:
                lim.append(f"the device resolver lists {kind} {n} which the manifest does not declare")
    if man:
        for kind, key in (("min_sdk", "min_sdk"), ("target_sdk", "target_sdk")):
            if dp.get(key) is not None and man.get(key) is not None and dp[key] != man[key]:
                lim.append(f"{kind} differs between the device ({dp[key]}) and the manifest ({man[key]})")
        listed = {n for names in resolver.values() for n in names}
        for c in comps:
            if c["kind"] in ("activity", "activity-alias", "service", "receiver") and c["intent_filters"] and c["enabled"] is not False and c["name"] not in listed:
                lim.append(f"the manifest declares {c['kind']} {c['name']} with an intent filter but the device resolver does not list it (disabled, or a different build)")
    if not focus:
        lim.append("the device reported no resumed activity: the current foreground activity is unknown")
    return {"schema": SCHEMA, "package": package, "serial": serial, "collected_at": collected_at, "sources": src, "limitations": lim, "scope_notes": list(SCOPE_NOTES),
            "runtime_context": ctx, "package_info": package_block, "apk": {k: (apk or {}).get(k) for k in ("sha256", "name", "signer_sha256")},
            "permissions": {"declared_by_manifest": (man or {}).get("uses_permissions", []), "requested_on_device": dp.get("requested_permissions", []),
                            "runtime_granted": dp.get("runtime_permissions", {}), "declared_permissions": (man or {}).get("declared_permissions", [])},
            "application_flags": (man or {}).get("application", {}),
            "components": comps, "resolver_components": resolver,
            "runtime": {"foreground": ({**focus, "is_target_app": focus["package"] == package} if focus else None), "foreground_activities": resumed, "pids": pids, "process_running": bool(pids), "stopped": (dp.get("user0") or {}).get("stopped"),
                        "user0": dp.get("user0")}}


def summarize(inv):
    comps = inv.get("components", [])
    by = {}
    for c in comps:
        by.setdefault(c["kind"], []).append(c)
    return {"package": inv["package"], "version": f"{inv['package_info'].get('version_name')} ({inv['package_info'].get('version_code')})",
            "sdk": {"min": inv["package_info"].get("min_sdk"), "target": inv["package_info"].get("target_sdk")},
            "components": {k: len(v) for k, v in by.items()}, "exported": sorted(c["name"] for c in comps if c["exported"]),
            "launcher": [c["name"] for c in comps if c["entry_point"] == "launcher"], "limitations": inv.get("limitations", [])}


# ---- correlation with a recorded exploration -------------------------------------------------------------------------
def _read_json(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return json.loads(fh.read().replace("\x00", ""))
    except (OSError, ValueError):
        return None


def observed_activities(run_dir):
    """{activity: [state ids]} from the states of a run, plus the engines' limitation when no state names an activity."""
    obs, nostate = {}, 0
    for p in sorted(glob.glob(os.path.join(run_dir, "states", "S*.json"))):
        st = _read_json(p)
        if not st:
            continue
        act = st.get("activity")
        if act:
            obs.setdefault(act, []).append(st.get("id") or os.path.basename(p)[:-5])
        else:
            nostate += 1
    return obs, nostate


def _canon(pkg, name):
    return _qualify(pkg, name) if name else name


def correlate(inv, run_dir):
    """Connect the declared platform inventory to the screens of an exploration run. Each row names its sources. Observed activities come from
    `states/*.json`; an engine that does not report the activity gives an explicit limitation, never a guess."""
    pkg = inv["package"]
    man = _read_json(os.path.join(run_dir, "manifest.json")) or {}
    run_pkg = (man.get("target") or {}).get("package")
    obs_raw, unnamed = observed_activities(run_dir)
    obs = {}
    for a, ids in obs_raw.items():
        obs.setdefault(_canon(pkg, a), []).extend(ids)
    declared = {c["name"]: c for c in inv.get("components", []) if c["kind"] in ("activity", "activity-alias")}
    sources = {"declared": inv["sources"].get("declared"), "observed": f"runs/{man.get('run_id')}/states/*.json"}
    rows, disc = [], []
    for name, c in sorted(declared.items()):
        ids = sorted(set(obs.get(name, [])))
        rows.append({"activity": name, "declared": True, "exported": c["exported"], "exported_basis": c["exported_basis"], "entry_point": c["entry_point"],
                     "observed": bool(ids), "states": ids, "sources": [sources["declared"], sources["observed"]]})
        if not ids and obs_raw:
            disc.append({"kind": "declared_not_observed", "activity": name, "exported": c["exported"], "entry_point": c["entry_point"],
                         "note": "declared in the manifest, no recorded state names it (not evidence that it is unreachable)"})
    for name, ids in sorted(obs.items()):
        if name not in declared:
            disc.append({"kind": "observed_not_declared", "activity": name, "states": sorted(set(ids)),
                         "note": "a recorded state names this activity but the manifest of the installed APK does not declare it (check that the state belongs to this package)"})
    launcher = [c["name"] for c in declared.values() if c["entry_point"] == "launcher"]
    first = (run_dir and _read_json(os.path.join(run_dir, "states", "S0001.json")) or {}).get("activity")
    out = {"schema": "me.platform-correlation/1", "package": pkg, "run": man.get("run_id"), "run_package": run_pkg, "sources": sources,
           "activities": rows, "discrepancies": disc, "launcher_activities": launcher,
           "first_screen_activity": _canon(pkg, first), "limitations": [],
           "meaning": "Declared means the manifest of the installed APK lists the activity. Observed means a recorded state names it. Reachability was not tested: an activity not observed may still be reachable, and one observed was reached only by this run's actions."}
    if run_pkg and run_pkg != pkg:
        out["limitations"].append(f"the run explored {run_pkg}, the inventory describes {pkg}: nothing was correlated")
        out["activities"], out["discrepancies"] = [], []
    if len(obs_raw) == 1 and len(set(sum(obs_raw.values(), []))) > 1:
        out["limitations"].append("every recorded screen belongs to one activity (a single-activity app): activities cannot tell its screens apart")
    if not obs_raw:
        out["limitations"].append("no recorded state names an activity (the engine of this run does not report it): declared and observed activities cannot be compared")
    elif unnamed:
        out["limitations"].append(f"{unnamed} recorded state(s) name no activity; they are not counted as observed activities")
    if first and launcher and _canon(pkg, first) not in launcher:
        out["discrepancies"].append({"kind": "first_screen_not_launcher", "activity": _canon(pkg, first), "launcher": launcher,
                                     "note": "the first recorded screen is not a declared launcher activity (the app may have been started elsewhere)"})
    out["counts"] = {"declared_activities": len(declared), "observed_activities": len(obs), "declared_and_observed": sum(1 for r in rows if r["observed"]),
                     "discrepancies": len(out["discrepancies"])}
    return out


def render_correlation(co):
    L = [f"# Platform correlation: {co['package']}", "", f"Run: {co.get('run')}. Declared source: {co['sources']['declared']}. Observed source: {co['sources']['observed']}.", "",
         co.get("meaning", ""), "",
         f"Declared activities {co['counts']['declared_activities']}, observed {co['counts']['observed_activities']}, declared and observed {co['counts']['declared_and_observed']}, discrepancies {co['counts']['discrepancies']}.", ""]
    if co["activities"]:
        L += ["| Activity | Exported | Entry point | Observed in |", "|---|---|---|---|"]
        L += [f"| {r['activity']} | {r['exported']} ({r['exported_basis']}) | {r['entry_point'] or ''} | {', '.join(r['states']) or 'not observed'} |" for r in co["activities"]]
        L.append("")
    if co["discrepancies"]:
        L += ["## Discrepancies", ""] + [f"- {d['kind']}: {d.get('activity')}. {d['note']}" for d in co["discrepancies"]] + [""]
    if co["limitations"]:
        L += ["## Limitations", ""] + [f"- {x}" for x in co["limitations"]] + [""]
    return "\n".join(L)
