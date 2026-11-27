"""Phase 11: static APK analysis for ONE application (a base APK or a base plus split set). Standard library only; the tool work (aapt2, baksmali, dexdump, apksigner, strings, zipfile) is in me_static_scan.py, which runs where the APK is.

What this module does: builds the static inventory from a scan (identity and hashes, manifest structure, permissions, components, intent filters, resources and assets, native libraries, evidence-based library identification with an
EXTERNAL generic signature file, configuration and endpoint references), gives every observation a source reference that can be looked up again, compares the inventory with existing runtime evidence only after establishing that both refer to
the same package and build, and writes the report, the validation and the structure-only summary.

Honesty rules (also printed in every output): static presence is not runtime use, so `static_only` never means unused and `runtime_only` never means absent from the app; a URL string is not an API, an inferred endpoint pattern is not an observed
request, a package prefix is a candidate and not a verified dependency; base-APK analysis is never presented as the whole installed application when splits exist or may exist; values of configuration keys and query strings are never output
(names and shapes only); the output can still hold sensitive names, hosts and paths and is not claimed safe to share. Package names and paths of any application arrive as arguments; none is built into this code."""
from collections import Counter
import hashlib, json, os, re, time
import me_platform as P
import me_redact as R
import me_static_scan as SC

SCHEMA = "me.static-analysis/1"
SCHEMA_COMPARISON = "me.static-comparison/1"
STATES = ("static_and_runtime", "static_only", "runtime_only", "not_comparable")
IDENTITY_RELATIONS = ("verified_same_build", "qualified_same_version_and_signer", "qualified_same_version_only", "qualified_package_name_only", "different_build", "package_mismatch", "unknown")
COMPARABLE = ("verified_same_build",)
QUALIFIED = ("qualified_same_version_and_signer", "qualified_same_version_only", "qualified_package_name_only")
CONFIDENCE = ("corroborated", "version_file_only", "native_library_only", "prefix_only")
PRIVACY = ("Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); "
           "observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.")
LIMITATIONS = (
    "Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.",
    "A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).",
    "A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.",
    "Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.",
    "The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).",
    "Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.")
SECRET_SCAN_EXCLUDED = ("identity", "files_summary")


# ---- running the scanner ----------------------------------------------------------------------------------------------------------------
def scan_local(apk_dir, sdk=None, limits=None, cross_check=True):
    return SC.scan_dir(apk_dir, sdk, limits, cross_check)


def parse_scan_output(text):
    lines = [l for l in text.splitlines() if l.strip()]
    sha = next((l.split("=", 1)[1] for l in lines if l.startswith("RESULT_SHA=")), None)
    body = next((l for l in reversed(lines) if l.startswith("{")), None)
    if not sha or not body:
        return None, "scanner output incomplete (no result line)"
    if hashlib.sha256(body.encode()).hexdigest() != sha:
        return None, "scanner output corrupted in transfer (digest mismatch)"
    return json.loads(body), None


def scan_on_host(ops, host_dir, sdk, limits=None, cross_check=True, mode="scan", refs=None):
    """Run the scanner on the execution host (next to the APK) through a lifecycle Ops. Read-only on the APK directory."""
    import base64, shlex
    src = open(SC.__file__, encoding="utf-8").read()
    args = {"dir": host_dir, "sdk": sdk, "limits": limits or {}, "cross_check": cross_check, "mode": mode, "refs": refs or []}
    b64 = base64.b64encode(json.dumps(args).encode()).decode()
    script = f"export ME_STATIC_ARGS={shlex.quote(b64)}\npython3 - \"$ME_STATIC_ARGS\" <<'ME_STATIC_PY'\n{src}\nME_STATIC_PY\n"
    r = ops._exec("static_scan" if mode == "scan" else "static_resolve", script, 1800)
    return parse_scan_output(r.get("stdout") or "")


# ---- manifest-derived observations --------------------------------------------------------------------------------------------------------
def _digest(s):
    return SC.digest16(s or "")


def _walk(nodes, owner=None):
    for n in nodes:
        yield owner, n
        yield from _walk(n["children"], n["attrs"].get("name") if n["tag"] in P.KINDS else owner)


def manifest_observations(apk_name, text, parsed):
    """Components, permissions, meta-data and declared hosts of one manifest, each with a resolvable reference (line, tag, digest of the name)."""
    idx = SC.manifest_index(text)
    by_line = {(x["tag"], x["name"]): x for x in idx if x["name"]}
    pkg = parsed.get("package")

    def ref(tag, name):
        x = by_line.get((tag, name))
        return {"apk": apk_name, "kind": "manifest", "entry": "AndroidManifest.xml", "locator": f"line:{x['line']}:{tag}", "digest": _digest(name)} if x else None
    comps = []
    for c in parsed["components"]:
        raw = next((k[1] for k in by_line if k[0] == c["kind"] and P._qualify(pkg, k[1]) == c["name"]), None)
        comps.append(dict(c, ref=ref(c["kind"], raw) if raw else None))
    perms = [{"name": n, "ref": ref("uses-permission", n) or ref("uses-permission-sdk-23", n)} for n in parsed["uses_permissions"]]
    meta = []
    tree = P.parse_xmltree(text)
    man = next((n for n in tree if n["tag"] == "manifest"), None)
    app = next((c for c in (man["children"] if man else []) if c["tag"] == "application"), None)
    if app:
        for owner, n in _walk([app]):
            if n["tag"] != "meta-data":
                continue
            name, val = n["attrs"].get("name"), n["attrs"].get("value", n["attrs"].get("resource"))
            if not isinstance(name, str):
                continue
            item = {"name": name, "owner": owner or "application", "ref": ref("meta-data", name)}
            if isinstance(val, bool) or isinstance(val, int):
                item.update(value=val, value_shape="boolean_or_number")
            elif isinstance(val, str):
                item.update(value_shape=SC.shape_of(val), value_length=len(val))
                if SC.KEY_NAME_RE.search(name):
                    item["value_masked"] = True
                for f in SC.classify_string(val):
                    if f["kind"] == "url":
                        item["url_host"] = f["host"]
            meta.append(item)
    hosts = []
    for c in comps:
        for flt in c.get("intent_filters") or []:
            for d in flt.get("data") or []:
                if d.get("host"):
                    hosts.append({"host": d["host"], "scheme": d.get("scheme"), "source": f"intent filter of {c['kind']}", "ref": c.get("ref")})
    return comps, perms, meta, hosts


def network_security(config_xml, apk_name):
    """The declared network-security configuration read from the `aapt2 dump xmltree` text of a `res/xml` file: cleartext flags, trust-anchor sources, domains, whether pin sets exist (pin values are never output)."""
    out = []
    for entry, d in (config_xml or {}).items():
        text = d["text"] if isinstance(d, dict) else d
        if "network-security-config" not in text:
            continue
        cfg = {"entry": entry, "apk": apk_name, "resource_name": d.get("name") if isinstance(d, dict) else None, "config": d.get("config") if isinstance(d, dict) else None, "base_cleartext_permitted": None, "domain_configs": [], "pin_sets": 0, "trust_anchor_sources": []}
        cur_dc, cur_dom, last = None, None, None
        for line in text.splitlines():
            t = line.strip()
            if t.startswith("E: "):
                last = t[3:].split(" (line=")[0].strip()
                if last == "domain-config":
                    cur_dc = {"cleartext_permitted": None, "domains": [], "has_pin_set": False}; cfg["domain_configs"].append(cur_dc)
                elif last == "domain" and cur_dc is not None:
                    cur_dom = {"domain": None, "include_subdomains": None}; cur_dc["domains"].append(cur_dom)
                elif last == "pin-set":
                    cfg["pin_sets"] += 1
                    if cur_dc is not None:
                        cur_dc["has_pin_set"] = True
            elif t.startswith("A: cleartextTrafficPermitted="):
                v = t.split("=", 1)[1].strip().lower() == "true"
                if last == "base-config":
                    cfg["base_cleartext_permitted"] = v
                elif last == "domain-config" and cur_dc is not None:
                    cur_dc["cleartext_permitted"] = v
            elif t.startswith("A: includeSubdomains=") and cur_dom is not None:
                cur_dom["include_subdomains"] = t.split("=", 1)[1].strip().lower() == "true"
            elif t.startswith("A: src=") and last == "certificates":
                m = re.search(r'"([^"]*)"', t)
                cfg["trust_anchor_sources"].append(m.group(1) if m else "resource")
            elif t.startswith("T: '") and last == "domain" and cur_dom is not None and cur_dom["domain"] is None:
                cur_dom["domain"] = t[4:-1]
        out.append(cfg)
    return out


def _flat(node, tag):
    for c in node["children"]:
        if c["tag"] == tag:
            yield c
        yield from _flat(c, tag)


# ---- libraries (external generic signatures; evidence, not proof) -------------------------------------------------------------------------------
def load_signatures(path):
    d = json.load(open(path, encoding="utf-8"))
    libs = d.get("libraries")
    if not isinstance(libs, list) or len(libs) > 2000:
        raise ValueError("signature file: libraries must be a list of at most 2000 entries")
    for l in libs:
        if not isinstance(l.get("name"), str):
            raise ValueError("signature file: every library needs a name")
        for k in ("package_prefixes", "version_file_patterns", "native_lib_patterns", "storage_name_patterns"):
            for x in l.get(k) or []:
                if not isinstance(x, str) or len(x) > 200:
                    raise ValueError(f"signature file: {k} entries must be short strings")
                if k != "package_prefixes":
                    re.compile(x)
                elif x.count("/") > 3:
                    raise ValueError("signature file: package prefixes may have at most four segments (the scanner groups classes to four)")
    return {"libraries": libs, "source": os.path.basename(path)}


def _version_id(entry):
    m = re.match(r"^META-INF/(.+)\.version$", entry)
    if m:
        return m.group(1)
    m = re.match(r"^([^/]+)\.(properties|version)$", entry)                              # library build metadata at the archive root
    return m.group(1) if m else None


def detect_libraries(files, signatures):
    """Three kinds of evidence: exact version files, native libraries and defined-class package groups. The strongest honest label is `corroborated` (two kinds agree); a prefix alone is `prefix_only`."""
    sigs = (signatures or {}).get("libraries", [])
    groups = {}
    for f in files:
        for d in f.get("dex", []):
            for g, n in d.get("package_groups", []):
                groups[g] = groups.get(g, 0) + n
    def _ver(t):
        m = re.search(r"(?m)^version\s*=\s*(\S+)\s*$", t)
        first = m.group(1) if m else (t.splitlines() or [""])[0].strip()
        return first if re.fullmatch(r"[0-9][0-9A-Za-z.\-+_]{0,40}", first) else None          # a version file that holds anything else is listed without a version
    vfiles = [{"apk": f["name"], "entry": v["entry"], "id": _version_id(v["entry"]), "version": _ver(v["text"] or ""), "location": v.get("location", "meta_inf")}
              for f in files for v in f.get("version_files", []) if _version_id(v["entry"]) and not v["entry"].endswith(("app-metadata.properties", "kotlin-tooling-metadata.json"))]
    natives = [dict(n, apk=f["name"]) for f in files for n in f.get("native_libs", [])]
    out, used_groups, used_vf, used_nat = [], set(), set(), set()
    for s in sigs:
        ev = []
        gm = [(g, n) for g, n in groups.items() if any(g == p or g.startswith(p + "/") for p in s.get("package_prefixes") or [])]
        if gm:
            used_groups.update(g for g, _ in gm)
            ev.append({"kind": "class_prefix", "classes": sum(n for _, n in gm), "groups": sorted(g for g, _ in gm)[:8]})
        vm = [v for v in vfiles if any(re.search(p, v["id"] or "") for p in s.get("version_file_patterns") or [])]
        if vm:
            used_vf.update(v["entry"] for v in vm)
            ev.append({"kind": "version_file", "files": [{"entry": v["entry"], "version": v["version"], "apk": v["apk"]} for v in vm[:6]]})
        nm = [n for n in natives if any(re.search(p, n["file"]) for p in s.get("native_lib_patterns") or [])]
        if nm:
            used_nat.update(n["entry"] for n in nm)
            ev.append({"kind": "native_library", "files": sorted({n["file"] for n in nm})[:6]})
        if not ev:
            continue
        kinds = {e["kind"] for e in ev}
        conf = "corroborated" if "class_prefix" in kinds and len(kinds) > 1 else "version_file_only" if kinds == {"version_file"} else "native_library_only" if kinds == {"native_library"} else \
               "prefix_only" if kinds == {"class_prefix"} else "corroborated"
        out.append({"name": s["name"], "confidence": conf, "evidence": ev, "note": s.get("notes"), "storage_name_patterns": s.get("storage_name_patterns") or [], "caveat": "evidence from the APK, not a verified dependency" if conf != "corroborated" else "two kinds of evidence agree; still not a verified dependency list"})
    unmatched_vf = [v for v in vfiles if v["entry"] not in used_vf]
    unmatched_nat = [n for n in natives if n["entry"] not in used_nat]
    top = sorted(((g, n) for g, n in groups.items() if g not in used_groups), key=lambda kv: -kv[1])[:25]
    short = sum(n for g, n in groups.items() if any(len(seg) <= 2 for seg in g.split("/")))
    total = sum(groups.values())
    return {"signature_source": (signatures or {}).get("source"), "identified": out, "by_confidence": _count(out, "confidence"),
            "unmatched_version_files": unmatched_vf[:200], "unmatched_version_files_total": len(unmatched_vf),
            "unmatched_native_libraries": [{"file": n["file"], "abi": n["abi"]} for n in unmatched_nat][:50],
            "unmatched_package_groups_top": [{"group": g, "classes": n} for g, n in top],
            "obfuscation_hint": {"defined_classes": total, "classes_in_short_name_groups": short, "note": "a high share suggests shrinking or renaming; names may then say little"}}


def _count(rows, key):
    out = {}
    for r in rows:
        out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
    return dict(sorted(out.items()))


# ---- references ----------------------------------------------------------------------------------------------------------------------------
LICENSE_NAME = re.compile(r"(?i)^(notices?|licen[cs]es?|copying|third[_-]?party)")


def source_class(ref):
    """Where an observation came from, as a short label: dex, native:<file>, binary_asset:<file>, asset:<file>, license_notice_asset:<file>, raw_resource, resource, manifest."""
    k, e = ref.get("kind"), (ref.get("entry") or "")
    base = e.rsplit("/", 1)[-1]
    if k == "dex_string":
        return "dex:" + base
    if k == "native_string":
        return "native:" + base
    if k == "binary_string":
        return "binary_asset:" + base
    if k == "asset_text":
        return ("license_notice_asset:" if LICENSE_NAME.match(base) else ("raw_resource:" if e.startswith("res/") else "asset:")) + base
    return k or "unknown"


def collect_references(files):
    urls, patterns, hosts, ips, keys, ns_count, other_uri, paths = {}, {}, {}, {}, [], 0, 0, {}

    def add(table, key, f, apk):
        r = dict(f["ref"], apk=apk)
        e = table.setdefault(key, {k: v for k, v in f.items() if k not in ("ref", "digest", "config")} | {"occurrences": 0, "refs": [], "by_source": {}})
        e["occurrences"] += 1
        sc = source_class(r)
        e["by_source"][sc] = e["by_source"].get(sc, 0) + 1
        if len(e["refs"]) < 5 or (sc not in {source_class(x) for x in e["refs"]} and len(e["refs"]) < 12):          # keep a reference of every source class, up to a small limit
            e["refs"].append(r)
    for fl in files:
        nm = fl["name"]
        srcs = [d.get("findings", []) for d in fl.get("dex", [])] + [n.get("findings", []) for n in fl.get("native", [])] + [a.get("findings", []) for a in fl.get("assets", [])] + [(fl.get("resources") or {}).get("urls", [])]
        for fs in srcs:
            for f in fs:
                k = f["kind"]
                if k == "url":
                    if f.get("well_known_namespace"):
                        ns_count += 1; continue
                    add(urls, (f["scheme"], f["host"], f.get("port"), f["path"]), f, nm)
                elif k == "endpoint_pattern":
                    add(patterns, f["pattern"], f, nm)
                elif k == "path_string":
                    add(paths, (f["path"], tuple(f["query_names"])), f, nm)
                elif k == "host_candidate":
                    add(hosts, f["host"], f, nm)
                elif k == "ip_literal":
                    add(ips, f["address"], f, nm)
        for k in (fl.get("resources") or {}).get("config_keys", []):
            keys.append(dict(k, ref=dict(k["ref"], apk=nm)))
        other_uri += sum(d.get("other_uri_strings", 0) for d in fl.get("dex", []))
    ranked = lambda t: sorted(t.values(), key=lambda e: (-e["occurrences"], str(e.get("host") or e.get("pattern") or e.get("address"))))
    def by_class(t):
        c = {}
        for e in t.values():
            for sc in e["by_source"]:
                c[sc.split(":")[0]] = c.get(sc.split(":")[0], 0) + 1
        return dict(sorted(c.items()))
    return {"entries_by_source_class": {"exact_urls": by_class(urls), "exact_path_strings": by_class(paths), "inferred_endpoint_patterns": by_class(patterns), "heuristic_host_candidates": by_class(hosts), "heuristic_ip_candidates": by_class(ips)},
            "exact_urls": ranked(urls), "exact_path_strings": ranked(paths), "inferred_endpoint_patterns": ranked(patterns), "heuristic_host_candidates": ranked(hosts), "heuristic_ip_candidates": ranked(ips), "config_keys": keys,
            "well_known_namespace_urls_omitted": ns_count, "other_uri_strings_not_network": other_uri,
            "definitions": {"exact_path_strings": "path-like strings starting with a slash (exact observed text, masked, OS paths excluded); the host and the role are not known, so they are not endpoints without further evidence", "exact_urls": "complete URL strings found in the APK (exact observed text, masked); not APIs and not requests that were made",
                            "inferred_endpoint_patterns": "strings shaped like path templates (placeholders or a version segment); inferred, low confidence",
                            "heuristic_host_candidates": "dotted names with a common top-level label; may be class names or text", "heuristic_ip_candidates": "four dotted numbers; may be version strings",
                            "config_keys": "resource names that look like keys, ids or endpoints; the value is never output, only its shape and length"}}


APP_FLAG_KEYS = ("extractNativeLibs", "testOnly", "requestLegacyExternalStorage", "allowBackup", "fullBackupContent", "dataExtractionRules", "usesCleartextTraffic", "debuggable", "hasCode", "supportsRtl", "largeHeap", "networkSecurityConfig", "appComponentFactory")


def manifest_extras(text):
    """Uses-library, uses-feature and further application flags that the Phase 6 parser does not return."""
    tree = P.parse_xmltree(text)
    man = next((n for n in tree if n["tag"] == "manifest"), None)
    if man is None:
        return {}
    app = next((c for c in man["children"] if c["tag"] == "application"), {"attrs": {}, "children": []})
    return {"uses_libraries": [{"name": c["attrs"].get("name"), "required": c["attrs"].get("required", True)} for c in app["children"] if c["tag"] == "uses-library" and c["attrs"].get("name")],
            "uses_features": [{"name": c["attrs"].get("name"), "required": c["attrs"].get("required", True), "glEsVersion": c["attrs"].get("glEsVersion")} for c in man["children"] if c["tag"] == "uses-feature"],
            "application_flags_extra": {k: app["attrs"][k] for k in APP_FLAG_KEYS if k in app["attrs"]}}


# ---- the inventory ---------------------------------------------------------------------------------------------------------------------------
def _manifest_flags(text):
    """configForSplit and isFeatureSplit from an aapt2 xmltree manifest dump (None when absent)."""
    text = text or ""
    cfs = re.search(r'A: configForSplit(?:\(0x[0-9a-f]+\))?="([^"]*)"', text)
    fs = re.search(r"isFeatureSplit(?:\(0x[0-9a-f]+\))?=(?:\(type [^)]*\))?(true|0xffffffff|false|0x0)", text)
    return (cfs.group(1) if cfs else None), (None if not fs else fs.group(1) in ("true", "0xffffffff"))


def split_set_report(files):
    """Relationships and consistency of the supplied APK files. Facts come from each file's own manifest and signature; nothing is inferred about files that were not supplied."""
    rows = []
    for f in files:
        cfs, feat = _manifest_flags(f.get("manifest_text"))
        sp = f.get("split")
        if not f.get("package"):
            role = "unreadable"               # no package could be read (damaged or not an APK): it is neither a base nor a split
        elif not sp:
            role = "base"
        elif feat:
            role = "feature"
        elif cfs:
            role = "config_for_feature"
        else:
            role = "config_for_base"          # the platform's rule: a split that is not a feature split and names no other split (attribute absent or empty) targets the base
        rows.append({"name": f["name"], "role": role, "split": sp, "config_for_split": cfs, "is_feature_split": feat, "package": f.get("package"), "version_code": f.get("version_code"),
                     "signer_sha256": (f.get("signer") or {}).get("sha256") or [], "signer_state": (f.get("signer") or {}).get("state", "unknown"), "dex_files": len(f.get("dex") or []), "native_libraries": len(f.get("native_libs") or [])})
    issues = []
    def add(code, detail):
        issues.append({"code": code, "detail": detail})
    bases = [r for r in rows if r["role"] == "base"]
    if not bases:
        add("no_base_apk", "no file without a split name carries a package; the application cannot be described from its base")
    if len(bases) > 1:
        add("several_base_apks", "files without a split name: " + ", ".join(r["name"] for r in bases))
    if len({r["package"] for r in rows if r["package"]}) > 1:
        add("package_mismatch", "files declare different packages")
    if any(not r["package"] for r in rows):
        add("package_unreadable", "no package could be read from: " + ", ".join(r["name"] for r in rows if not r["package"]))
    vcs = {r["version_code"] for r in rows if r["package"]}
    if len(vcs) > 1:
        add("version_code_mismatch", "version codes differ across files: " + ", ".join(sorted(str(v) for v in vcs)))
    sig_sets = {tuple(r["signer_sha256"]) for r in rows if r["signer_state"] == "verified"}
    if len(sig_sets) > 1:
        add("signer_mismatch", "files are signed with different certificates (the platform refuses to install such a set)")
    for r in rows:
        if r["signer_state"] not in ("verified",):
            add("signature_not_verified", f"{r['name']}: signature state {r['signer_state']}")
    names = [r["split"] for r in rows if r["split"]]
    for n in {n for n in names if names.count(n) > 1}:
        add("duplicate_split_name", f"split name {n} appears in more than one file")
    features = {r["split"] for r in rows if r["role"] == "feature"}
    for r in rows:
        if r["role"] == "config_for_feature" and r["config_for_split"] not in features:
            add("config_split_without_its_feature", f"{r['name']} configures split {r['config_for_split']}, which was not supplied")
        if r["role"] == "feature" and r["split"] and not r["split"].replace("_", "").replace(".", "").isalnum():
            add("feature_split_name_unusual", f"{r['name']}: unusual split name")
    modules = {"base": [r["name"] for r in rows if r["role"] in ("base", "config_for_base")]}
    for fsp in sorted(features):
        modules[fsp] = [r["name"] for r in rows if r["split"] == fsp or (r["role"] == "config_for_feature" and r["config_for_split"] == fsp)]
    return {"files": rows, "modules": modules, "issues": issues, "state": "consistent" if not issues else "inconsistent",
            "note": "Checks only what the supplied files themselves state. Which configuration splits a device needs, and whether an on-demand module is installed on it, cannot be known from these files; a split that was not supplied is not reported as missing unless a supplied file refers to it."}


def build_inventory(scan, meta, signatures=None):
    files = scan.get("files") or []
    problems = list(scan.get("problems") or [])
    base = next((f for f in files if f.get("package") and not f.get("split")), None)
    for f in files:
        for d in f.get("dex", []):
            for fnd in d.get("findings", []):
                fnd["ref"]["apk"] = f["name"]
        for coll in ("native", "assets"):
            for x in f.get(coll, []):
                for fnd in x.get("findings", []):
                    fnd["ref"]["apk"] = f["name"]
    signers = sorted({s for f in files for s in (f.get("signer") or {}).get("sha256", [])})
    identity = {"package": (base or {}).get("package"), "version_code": (base or {}).get("version_code"), "version_name": (base or {}).get("version_name"), "min_sdk": (base or {}).get("min_sdk"),
                "target_sdk": (base or {}).get("target_sdk"), "launchable_activity": (base or {}).get("launchable_activity"), "base_apk_sha256": (base or {}).get("sha256"), "signer_sha256": signers,
                "signer_state": sorted({(f.get("signer") or {}).get("state", "unknown") for f in files}),
                "signing_schemes_verified": sorted({sc for f in files for sc in (f.get("signer") or {}).get("schemes_verified", [])}), "signer_counts": sorted({(f.get("signer") or {}).get("signer_count") for f in files} - {None}),
                "files": [{"name": f["name"], "bytes": f["bytes"], "sha256": f["sha256"], "split": f.get("split"), "zip_ok": f.get("zip_ok"), "version_code": f.get("version_code"), "package": f.get("package")} for f in files]}
    splits = [f["name"] for f in files if f.get("split")]
    coverage = {"files_analyzed": [f["name"] for f in files], "base_present": base is not None, "splits_analyzed": splits,
                "note": ("a base APK only: split APKs of the installed application, if any, were not supplied and are not covered" if base and not splits else "base and splits as supplied; installed splits that were not supplied are not covered"),
                "installed_coverage": "unknown until compared with a runtime inventory"}
    manifest = {"parsed": False}
    comps, perms, meta_data, hosts_declared, nsc = [], [], [], [], []
    if base and base.get("manifest_text"):
        try:
            parsed = P.parse_manifest(base["manifest_text"])
            comps, perms, meta_data, hosts_declared = manifest_observations(base["name"], base["manifest_text"], parsed)
            manifest = {"parsed": True, "source_apk": base["name"], "application": parsed["application"], "declared_permissions": parsed["declared_permissions"], "compile_sdk": parsed["compile_sdk"], **manifest_extras(base["manifest_text"])}
        except ValueError:
            problems.append("the base manifest could not be parsed")
    split_manifests = []
    for f in files:
        if f.get("split") and f.get("manifest_text"):
            try:
                pm = P.parse_manifest(f["manifest_text"]); split_manifests.append({"apk": f["name"], "split": f["split"], "components": len(pm["components"]), "permissions": len(pm["uses_permissions"])})
            except ValueError:
                problems.append(f"the manifest of {f['name']} could not be parsed")
    for c in comps:
        c["declared_in"] = [{"apk": base["name"], "ref": c.get("ref")}] if base else []
    for f in files:
        if f.get("split") and f.get("manifest_text"):
            try:
                pf = P.parse_manifest(f["manifest_text"]); sc, sp_, sm, sh = manifest_observations(f["name"], f["manifest_text"], pf)
            except ValueError:
                continue
            also = only = 0
            for c in sc:
                hit = next((x for x in comps if x["kind"] == c["kind"] and x["name"] == c["name"]), None)
                if hit:
                    hit["declared_in"].append({"apk": f["name"], "ref": c.get("ref")}); also += 1
                else:
                    comps.append(dict(c, declared_in=[{"apk": f["name"], "ref": c.get("ref")}])); only += 1
            for sm_ in split_manifests:
                if sm_["apk"] == f["name"]:
                    sm_["components_also_declared_in_base"] = also; sm_["components_only_in_this_split"] = only
    for f in files:
        nsc += network_security(f.get("config_xml"), f["name"])
    nsc_hosts = [{"host": d["domain"], "source": "network-security-config", "ref": {"apk": c["apk"], "kind": "resource_xml", "entry": c["entry"], "locator": "domain-config", "digest": _digest(c["entry"])}}
                 for c in nsc for dc in c["domain_configs"] for d in dc["domains"] if d.get("domain")]
    nsc_reference = {"state": "none_declared", "manifest_value": None}
    app_nsc = (manifest.get("application") or {}).get("networkSecurityConfig") if manifest.get("parsed") else None
    if app_nsc:
        ids = ((base or {}).get("resources") or {}).get("ids_xml_raw") or {}
        rid = re.sub(r"^@", "", str(app_nsc)); rn = ids.get(rid)
        decoded = [c["entry"] for c in nsc if rn and c.get("resource_name") == rn.split("/", 1)[1]]
        nsc_reference = {"manifest_value": "<resource reference>", "resource": rn, "decoded_entries": decoded,
                         "state": "resolved_and_decoded" if decoded else ("resolved_not_decoded" if rn else "unresolved"),
                         "note": "the manifest points at this resource; configuration variants (for example a version-specific file) are listed in decoded_entries with their configuration"}
    refs = collect_references(files)
    refs["declared_hosts"] = [dict(h, kind="declared_host", evidence="exact_declared") for h in hosts_declared + nsc_hosts]
    refs["config_keys"] = refs["config_keys"] + [{"kind": "config_key", "evidence": "exact_declared", "name": m["name"], "value_shape": m.get("value_shape"), "value_length": m.get("value_length"), "source": "manifest meta-data", "ref": m["ref"]}
                                               for m in meta_data if m.get("value_masked")]
    libs = detect_libraries(files, signatures)
    res_counts, res_vals, per_apk_res, not_decoded, xml_res = {}, 0, {}, {}, []
    for f in files:
        r = f.get("resources") or {}
        for k, v in (r.get("counts_by_type") or {}).items():
            res_counts[k] = res_counts.get(k, 0) + v
        res_vals += r.get("string_values_default_config", 0)
        for k, v in (r.get("value_types_counted_not_decoded") or {}).items():
            not_decoded[k] = not_decoded.get(k, 0) + v
        if r:
            per_apk_res[f["name"]] = {"string_values_total": r.get("string_values_total"), "string_values_default_config": r.get("string_values_default_config"), "configs_with_string_values": r.get("configs_with_string_values"),
                                      "string_values_by_config_top": r.get("string_values_by_config_top"), "config_values_scanned": r.get("config_values_scanned"),
                                      "counts_by_type": r.get("counts_by_type")}
        xml_res += [dict(x, apk=f["name"]) for x in f.get("xml_resources", [])]
    zip_summary = {f["name"]: {"entries_total": f["zip"]["entries_total"], "by_class": f["zip"]["by_class"]} for f in files if f.get("zip")}
    assets = [dict(a, apk=f["name"]) for f in files for a in f.get("assets", [])]
    dex = [{"apk": f["name"], "entry": d["entry"], "status": d["status"], "reason": d.get("reason"), "dex_version": d.get("dex_version"), "strings_total": d.get("strings_total"), "classes_total": d.get("classes_total"),
            "truncated": d.get("truncated"), "cross_check": d.get("cross_check")} for f in files for d in f.get("dex", [])]
    for d in dex:
        if d["status"] != "ok":
            problems.append(f"DEX {d['apk']}/{d['entry']} could not be analysed: {d['status']} ({d['reason']})")
        cc = d.get("cross_check")
        if cc and cc.get("status") == "ok" and (not cc.get("count_equal") or cc.get("mismatches")):
            problems.append(f"the independent dexdump check disagrees with baksmali for {d['apk']}/{d['entry']}")
    bundles = []
    status_by = {}
    for f in files:
        for n in f.get("native", []):
            status_by[(f["name"], n["entry"])] = n["status"]
        for a in f.get("assets", []):
            status_by[(f["name"], a["entry"])] = a["status"]
    for f in files:
        for b in f.get("bundles", []):
            b = dict(b, apk=f["name"])
            b["scan_status_by_file"] = {e: status_by.get((f["name"], e), "not_scanned") for e in (b.get("engine_files", []) + b.get("app_code_files", []))}
            if b.get("assets_dir"):
                c = {}
                for (apk, ent), st in status_by.items():
                    if apk == f["name"] and ent.startswith(b["assets_dir"]):
                        c[st] = c.get(st, 0) + 1
                b["assets_by_scan_status"] = dict(sorted(c.items()))
            bundles.append(b)
    lim = list(LIMITATIONS)
    for b in bundles:
        lim.append(f"bundle format {b['format']} detected ({b['detection_basis']}): {b['supported_extraction']}")
    if res_vals and not_decoded:
        lim.append("resource value types counted but not decoded: " + ", ".join(sorted(not_decoded)) + "; string values are decoded in every configuration")
    if any(a["status"] in ("skipped_large", "skipped_large_text", "tool_missing") for a in assets):
        lim.append("at least one asset was not scanned (size limit or missing tool); see the asset inventory for its status")
    if any(a["status"] == "binary_strings_scanned" for a in assets):
        lim.append("binary assets are string-scanned only (printable runs); compressed or encrypted assets are not decoded")
    if any(a["status"] == "media_not_scanned" for a in assets):
        lim.append("images, fonts and media assets are not scanned")
    if any(f.get("signer", {}).get("state") == "verification_failed" for f in files):
        lim.append("apksigner could not verify the signature of at least one file (unsigned or invalid): the signer is then not evidence of identity")
    if any(f.get("signer", {}).get("state") == "unavailable" for f in files):
        lim.append("the signer could not be checked here (apksigner not installed): identity then rests on the APK hash and the version")
    if any(d["status"] != "ok" for d in dex):
        lim.append("at least one DEX file could not be analysed: its strings, classes and library evidence are missing")
    if not any((d.get("cross_check") or {}).get("status") == "ok" for d in dex):
        lim.append("the independent dexdump cross-check of the DEX string table was not run")
    if any(n.get("status") not in ("ok",) for f in files for n in f.get("native", [])):
        lim.append("at least one native library was skipped or unreadable")
    inv = {"schema": SCHEMA, "label": meta["label"], "created": meta["created"], "identity": identity, "coverage": coverage,
           "split_set": split_set_report(files),
           "manifest": dict(manifest, uses_permissions=perms, components=comps, meta_data=meta_data, split_manifests=split_manifests),
           "network_security_config": nsc, "network_security_reference": nsc_reference, "bundles": bundles,
           "resources": {"counts_by_type": res_counts, "counts_note": "counts_by_type is the SUM of each file's own resource table: an entry that exists in several files (for example one per density or language split) is counted once per file; per_apk shows each file's own counts", "default_string_values": res_vals, "per_apk": per_apk_res, "value_types_counted_not_decoded": dict(sorted(not_decoded.items())), "xml_resources": xml_res[:300],
                         "xml_resources_total": len(xml_res)}, "zip": zip_summary,
           "assets": [{k: v for k, v in a.items() if k != "findings"} for a in assets], "native_libraries": [{"apk": f["name"], "entry": n["entry"], "abi": n["abi"], "file": n["file"], "size": n["size"]} for f in files for n in f.get("native_libs", [])],
           "dex": dex, "libraries": libs, "references": refs, "tools": {"available": scan.get("tools"), "versions": scan.get("tool_versions")}, "scan_problems": problems,
           "limitations": lim, "privacy": PRIVACY, "evidence_states": list(STATES)}
    inv["counts"] = {"apk_files": len(files), "components": len(comps), "permissions": len(perms), "exact_urls": len(refs["exact_urls"]), "exact_path_strings": len(refs["exact_path_strings"]), "inferred_endpoint_patterns": len(refs["inferred_endpoint_patterns"]),
                     "host_candidates": len(refs["heuristic_host_candidates"]), "ip_candidates": len(refs["heuristic_ip_candidates"]), "declared_hosts": len(refs["declared_hosts"]), "config_keys": len(refs["config_keys"]),
                     "libraries_identified": len(libs["identified"]), "libraries_by_confidence": libs["by_confidence"], "dex_files": len(dex), "dex_analysed": sum(1 for d in dex if d["status"] == "ok"),
                     "native_libraries": len(inv["native_libraries"]), "assets": len(assets), "bundles": [b["format"] for b in bundles], "complete_scan": not problems}
    return inv


def all_refs(inv):
    """Every source reference in an inventory (for resolution)."""
    out = []
    m = inv["manifest"]
    for c in m.get("components", []):
        if c.get("ref"):
            out.append(c["ref"])
        for d in c.get("declared_in") or []:                       # the same component declared in another split's manifest: its own source reference
            if d.get("ref") and d["ref"] != c.get("ref"):
                out.append(d["ref"])
    for p in m.get("uses_permissions", []):
        if p.get("ref"):
            out.append(p["ref"])
    for x in m.get("meta_data", []):
        if x.get("ref"):
            out.append(x["ref"])
    r = inv["references"]
    for key in ("exact_urls", "exact_path_strings", "inferred_endpoint_patterns", "heuristic_host_candidates", "heuristic_ip_candidates"):
        for e in r.get(key) or []:
            out += e.get("refs") or []
    out += [k["ref"] for k in r.get("config_keys") or [] if k.get("ref")]
    return out


def select_refs(refs, sample):
    """A spread sample that covers every reference kind: the first of each kind, then evenly spaced others."""
    if sample is None or sample >= len(refs):
        return list(refs)
    by_kind = {}
    for r in refs:
        by_kind.setdefault(r["kind"], []).append(r)
    chosen = [v[0] for v in by_kind.values()]
    rest = [r for r in refs if r not in chosen]
    step = max(1, len(rest) // max(1, sample - len(chosen)))
    return chosen + rest[::step][:max(0, sample - len(chosen))]


# ---- validation (structure and masking) -----------------------------------------------------------------------------------------------------
REF_KINDS = ("manifest", "resource", "dex_string", "native_string", "binary_string", "asset_text", "zip_entry", "resource_xml")
REF_LOC = {"manifest": r"line:\d+:[A-Za-z\-]+", "resource": r"(string/[A-Za-z0-9_.]+|array/[A-Za-z0-9_.]+\[\d+\]|(plurals|style)/[A-Za-z0-9_.]+:[A-Za-z0-9_]+)(@[A-Za-z0-9_+\-]+)?", "dex_string": r"string_ids\[\d+\]", "native_string": r"offset:0x[0-9a-f]+", "binary_string": r"(gz:)?offset:0x[0-9a-f]+", "asset_text": r"(gz:)?line:\d+", "zip_entry": r".+", "resource_xml": r".+"}


# VALIDATOR HEURISTIC, not a privacy guarantee: names matching this are left out of the secret-shape scan only. Passing the scan never proves the output is free of sensitive data.
IDENT_LIKE = re.compile(r"(?=(?:[^_]*_){3})[a-z0-9_.]+")      # lowercase words joined by underscores or dots (at least three underscores): a resource identifier, not a token; mixed-case or other shapes stay in the scan


def validate_inventory(inv):
    p = []
    if not isinstance(inv, dict) or inv.get("schema") != SCHEMA:
        return ["not a static-analysis inventory"]
    for r in all_refs(inv):
        if r.get("kind") not in REF_KINDS or not re.fullmatch(REF_LOC[r["kind"]], r.get("locator") or "") or not re.fullmatch(r"[0-9a-f]{16}|[0-9a-f]{8}:\d+", r.get("digest") or ""):
            p.append(f"malformed source reference ({r.get('kind')})"); break
    for k in inv["references"]["config_keys"]:
        if set(k) - {"kind", "evidence", "name", "config", "value_shape", "value_length", "ref", "source"}:
            p.append("a configuration key carries unexpected fields (values are never output)"); break
    for m in inv["manifest"].get("meta_data", []):
        if m.get("value_masked") and "value" in m:
            p.append("a masked meta-data value is present"); break
    scan_inv = {k: v for k, v in inv.items() if k not in SECRET_SCAN_EXCLUDED}
    if isinstance(scan_inv.get("resources"), dict) and scan_inv["resources"].get("xml_resources"):
        # the NAME of an XML resource is a structural identifier (library resources such as Material's have names of 40-60 characters with letters, digits
        # and underscores that look like tokens); resource VALUES are never output, so the names are not part of the secret-shape scan
        scan_inv["resources"] = dict(scan_inv["resources"], xml_resources=[dict(x, name="n") if IDENT_LIKE.fullmatch(str(x.get("name", ""))) else x for x in scan_inv["resources"]["xml_resources"]])
    probe = json.dumps(scan_inv, sort_keys=True)
    probe = re.sub(r'"(sha256|signer_sha256|base_apk_sha256|inflated_sha256|crc|digest)": ("[0-9a-f:]+"|\[[^\]]*\])', '"\\1": 0', probe)
    for kind, rx in R.TOKEN_PATTERNS:
        if kind != "masked_password" and rx.search(probe):
            p.append(f"the output contains a secret-shaped string ({kind})"); break
    if R.EMAIL_RE.search(probe):
        p.append("the output contains an e-mail address")
    for u in inv["references"]["exact_urls"]:
        if "query" in u or "userinfo" in u or u.get("fragment"):
            p.append("a URL entry carries query values, user information or a fragment"); break
    for key in ("exact_urls", "exact_path_strings", "inferred_endpoint_patterns", "heuristic_host_candidates", "heuristic_ip_candidates"):
        for e in inv["references"][key]:
            if not e.get("refs"):
                p.append(f"an entry of {key} has no source reference"); break
    if not inv.get("privacy") or not inv.get("limitations"):
        p.append("privacy label or limitations missing")
    return p


# ---- comparison with runtime evidence -----------------------------------------------------------------------------------------------------------
def identity_relation(static_identity, runtime):
    """runtime: {package, version_code, apk_sha256 (or None), signer_sha256 (list), apk_paths (list or None), basis}. The comparison only proceeds as full when the APK hash proves the same build."""
    sp, rp = static_identity.get("package"), runtime.get("package")
    if not rp or not sp:
        return {"relation": "unknown", "basis": "package identity missing on one side"}
    if sp != rp:
        return {"relation": "package_mismatch", "basis": f"static package and runtime package differ"}
    hashes = {f["sha256"] for f in static_identity["files"]}
    if runtime.get("apk_sha256"):
        if runtime["apk_sha256"] in hashes:
            if runtime.get("signer_sha256") and static_identity.get("signer_sha256") and not set(runtime["signer_sha256"]) & set(static_identity["signer_sha256"]):
                return {"relation": "different_build", "basis": "the APK hash matches but the signer differs (inconsistent evidence)"}
            return {"relation": "verified_same_build", "basis": "the runtime inventory's APK sha256 equals the sha256 of a supplied APK file" + (" and the signers agree" if runtime.get("signer_sha256") and static_identity.get("signer_sha256") else "")}
        return {"relation": "different_build", "basis": "the runtime inventory's APK sha256 is not the sha256 of any supplied APK file"}
    vc = runtime.get("version_code")
    if vc is not None and static_identity.get("version_code") is not None and str(vc) != str(static_identity["version_code"]):
        return {"relation": "different_build", "basis": "version codes differ"}
    if vc is not None and runtime.get("signer_sha256") and static_identity.get("signer_sha256") and set(runtime["signer_sha256"]) & set(static_identity["signer_sha256"]):
        return {"relation": "qualified_same_version_and_signer", "basis": "package, version code and signer agree; no APK hash on the runtime side"}
    if vc is not None:
        return {"relation": "qualified_same_version_only", "basis": "package and version code agree; no hash or signer evidence on the runtime side"}
    return {"relation": "qualified_package_name_only", "basis": "only the package name is recorded on the runtime side; the build is not identified"}


def runtime_identity_from_platform(plat):
    pk, apk = plat.get("package_info") or {}, plat.get("apk") or {}
    paths = (pk.get("install_location") or {}).get("apk_paths")
    return {"package": plat.get("package"), "version_code": pk.get("version_code"), "apk_sha256": apk.get("sha256"), "signer_sha256": apk.get("signer_sha256") or [], "apk_paths": paths, "basis": "platform inventory (me.platform/1)"}


def split_coverage(inv, runtime):
    paths = runtime.get("apk_paths")
    n_static = len(inv["identity"]["files"])
    if paths is None:
        return {"state": "unknown", "note": "the runtime record does not list the installed APK paths", "analysed": n_static}
    if len(paths) > n_static:
        return {"state": "incomplete", "note": f"the installed application has {len(paths)} APK path(s) and {n_static} file(s) were analysed: the rest is not covered", "analysed": n_static, "installed": len(paths)}
    return {"state": "complete_as_supplied", "note": "as many files were analysed as the runtime record lists", "analysed": n_static, "installed": len(paths)}


def _state(s, r):
    return "static_and_runtime" if s and r else "static_only" if s else "runtime_only"


def compare(inv, runtime):
    """runtime keys (all optional): platform (me.platform/1), permissions (me.permissions record), network ({hosts: {...}, source}), storage (snapshot), activities (list of observed activity names, source), identity_override.
    Item states are produced only when the identity is `verified_same_build` or qualified; `different_build`, `package_mismatch` and `unknown` give `not_comparable` and no item states."""
    plat = runtime.get("platform")
    rid = runtime_identity_from_platform(plat) if plat else dict(runtime.get("identity") or {}, basis=(runtime.get("identity") or {}).get("basis", "package name from the runtime record"))
    for k in ("signer_sha256", "apk_paths"):
        rid.setdefault(k, [] if k == "signer_sha256" else None)
    idr = identity_relation(inv["identity"], rid)
    cov = split_coverage(inv, rid)
    rel = idr["relation"]
    qualified = rel in QUALIFIED or (rel == "verified_same_build" and cov["state"] in ("incomplete", "unknown"))
    out = {"schema": SCHEMA_COMPARISON, "package": inv["identity"]["package"], "identity": dict(idr, runtime_basis=rid.get("basis")), "coverage": cov, "qualified": qualified, "sections": {}, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "interpretation": "static_only means the APK contains it and this runtime evidence does not show it; it does not mean unused. runtime_only means this runtime evidence shows it and the supplied APK files do not contain it; it does not mean absent from the app (other APKs, other apps, system components, run-time construction). A qualified comparison is only as good as its stated basis.",
           "limitations": list(LIMITATIONS), "privacy": PRIVACY}
    if rel not in COMPARABLE + QUALIFIED:
        out["sections"] = {"not_comparable": {"reason": idr["basis"], "state": "not_comparable"}}
        out["overall_state"] = "not_comparable"; return out
    out["overall_state"] = "qualified" if qualified else "comparable"
    secs = out["sections"]
    static_comps = {c["name"]: c for c in inv["manifest"]["components"]}
    if plat:
        rc = {c["name"]: c for c in plat.get("components") or []}
        secs["components_vs_platform_inventory"] = {"basis": "the platform inventory is derived from the installed base manifest; agreement is expected, differences point at splits or a different build", "items": [
            {"item": n, "kind": (static_comps.get(n) or rc.get(n))["kind"], "state": _state(n in static_comps, n in rc), "static_ref": (static_comps.get(n) or {}).get("ref")} for n in sorted(set(static_comps) | set(rc))]}
        sp = {p["name"] for p in inv["manifest"]["uses_permissions"]}
        rp = set((plat.get("permissions") or {}).get("declared_by_manifest") or [])
        granted = (plat.get("permissions") or {}).get("runtime_granted") or {}
        secs["permissions_vs_platform_inventory"] = {"items": [{"item": n, "state": _state(n in sp, n in rp), "runtime_granted": granted.get(n)} for n in sorted(sp | rp)]}
        pk = plat.get("package_info") or {}
        secs["version"] = {"static": {"version_code": inv["identity"]["version_code"], "version_name": inv["identity"]["version_name"], "target_sdk": inv["identity"]["target_sdk"]},
                           "runtime": {"version_code": pk.get("version_code"), "version_name": pk.get("version_name"), "target_sdk": pk.get("target_sdk")}}
    perm = runtime.get("permissions")
    if perm:
        sp = {p["name"] for p in inv["manifest"]["uses_permissions"]}
        rp = {x["name"]: x for x in perm.get("permissions") or []}
        secs["permissions_vs_permission_inventory"] = {"basis": "permission inventory (me.permissions); it records the package name only, so the build comes from the identity above", "items": [
            {"item": n, "state": _state(n in sp, n in rp), "runtime_state": (rp.get(n) or {}).get("state")} for n in sorted(sp | set(rp))]}
    acts = runtime.get("activities")
    if acts is not None:
        sa = {n for n, c in static_comps.items() if c["kind"] in ("activity", "activity-alias")}
        secs["activities_vs_exploration"] = {"basis": acts.get("source", "an exploration run's observed activities") if isinstance(acts, dict) else "observed activities", "note": "only the activities this exploration reached; not a coverage claim", "items": [
            {"item": n, "state": _state(n in sa, n in set(acts["names"] if isinstance(acts, dict) else acts))} for n in sorted(sa | set(acts["names"] if isinstance(acts, dict) else acts))]}
    net = runtime.get("network")
    if net:
        bg = [re.compile(x) for x in (runtime.get("background_patterns") or [])]

        def klass(host, att):
            if (att.get("verified", 0) + att.get("declared_by_request", 0)) > 0:
                return "target_attributed"
            if bg and any(r.search(host or "") for r in bg):
                return "known_background"
            return "target_inferred" if att.get("inferred", 0) else "unattributed"
        for h, v in net["hosts"].items():
            v["class"] = klass(h, v.get("attribution") or {})
        for e in net.get("endpoints") or []:
            e["class"] = klass(e.get("host"), e.get("attribution") or {})
        attributed_hosts = {h: v for h, v in net["hosts"].items() if v["class"] in ("target_attributed", "target_inferred")}
        net = dict(net, hosts=attributed_hosts, endpoints=[e for e in (net.get("endpoints") or []) if e["class"] in ("target_attributed", "target_inferred")])
        other_h = {h: v for h, v in runtime["network"]["hosts"].items() if v["class"] not in ("target_attributed", "target_inferred")}
        secs["runtime_network_not_attributed"] = {"basis": runtime["network"].get("source", "a network record"), "note": "the capture proxy is device-wide: observations that ME's attribution evidence does not tie to the application are NOT runtime evidence about it and are not compared as runtime_only; `known_background` matches an external pattern file of well-known device, browser and platform hosts (a pattern, not proof)",
                                                  "target_attributed": sorted(h for h, v in net["hosts"].items() if v["class"] == "target_attributed"), "target_inferred_by_timing_only": sorted(h for h, v in net["hosts"].items() if v["class"] == "target_inferred"),
                                                  "unattributed": sorted(h for h, v in other_h.items() if v["class"] == "unattributed"), "known_background": sorted(h for h, v in other_h.items() if v["class"] == "known_background"),
                                                  "endpoints_not_attributed": len([e for e in runtime["network"].get("endpoints") or [] if e["class"] not in ("target_attributed", "target_inferred")]), "items": []}
        unattr_seen = {h for h, v in other_h.items() if v["class"] == "unattributed"}
        refs = inv["references"]
        exact = {u["host"] for u in refs["exact_urls"]}
        declared = {h["host"] for h in refs["declared_hosts"] if h.get("host")}
        cand = {h["host"] for h in refs["heuristic_host_candidates"]}
        rt = set(net["hosts"])
        items = []
        for h in sorted(exact | declared | cand | rt):
            basis = "exact_url_string" if h in exact else "declared_in_manifest_or_config" if h in declared else "heuristic_candidate" if h in cand else None
            if h not in rt and not basis:
                continue
            it = {"item": h, "state": _state(bool(basis), h in rt), "static_basis": basis, "runtime_events": (net["hosts"].get(h) or {}).get("events") if h in rt else None}
            if h in unattr_seen and h not in rt:
                it["seen_unattributed_in_runtime"] = True                           # the host appears in the capture but nothing ties it to the app: not counted as runtime evidence
            items.append(it)
        if net.get("endpoints"):
            norm = lambda x: re.sub(r"%\d*\$?[sd]|\{[^}]*\}", "{}", (x or "").split("?")[0]).rstrip("/") or "/"
            sp = {}
            for e in refs["exact_path_strings"]:
                sp.setdefault(norm(e["path"]), (e, "exact_path_string"))
            for u in refs["exact_urls"]:
                if u["path"] not in ("", "/"):
                    sp.setdefault(norm(u["path"]), (u, "path_of_exact_url"))
            for e in refs["inferred_endpoint_patterns"]:
                sp.setdefault(norm(e["pattern"]), (e, "inferred_pattern"))
            rp = {}
            for e in net["endpoints"]:
                rp.setdefault(norm(e["path"]), e)

            def match(a, b):                                                          # same number of segments; a segment equal, or a placeholder on either side
                x, y = a.strip("/").split("/"), b.strip("/").split("/")
                return len(x) == len(y) and all(p == q or p == "{}" or q == "{}" for p, q in zip(x, y))
            hit_rt = {p for p in rp if any(match(p, s) for s in sp)}
            secs["paths_vs_runtime_endpoints"] = {"basis": net.get("source", "a network record") + " (observed endpoints of the API inventory)", "note": "path-level correspondence only: a static path string carries no host or method; a match shows that the path text exists in the APK and was requested at runtime, not that this code made the request",
                                                  "items": [{"item": p, "state": _state(True, any(match(p, r) for r in rp)), "static_basis": sp[p][1], "runtime_methods": sorted({e["method"] for e in net["endpoints"] if match(norm(e["path"]), p) and e.get("method")}) or None} for p in sorted(sp)]
                                                  + [{"item": p, "state": "runtime_only", "static_basis": None, "runtime_methods": sorted({e["method"] for e in net["endpoints"] if norm(e["path"]) == p and e.get("method")}) or None} for p in sorted(rp) if p not in hit_rt]}
        secs["hosts_vs_runtime_network"] = {"basis": net.get("source", "a network record"), "note": "a runtime host may belong to another app, the system or a component outside the supplied files (the capture proxy is device-wide); a static host may be unused, conditional or built from parts; exact URL strings are not APIs", "items": items}
    sto = runtime.get("storage")
    if sto:
        names = [e["path"].lower() for e in sto.get("entries") or []] + [p["path"].lower() for p in sto.get("preferences") or []]
        items = []
        for l in inv["libraries"]["identified"]:
            pats = (l.get("storage_name_patterns") or [])
            items.append({"item": l["name"], "static_confidence": l["confidence"], "storage_patterns": len(pats), "state": "static_and_runtime" if pats and any(re.search(p, n, re.I) for p in pats for n in names) else "static_only"})
        secs["library_storage_vs_runtime_storage"] = {"basis": "storage snapshot names matched against the library signatures' storage patterns", "note": "a name match shows a storage artifact consistent with the library; not proof", "items": items}
    counts = {}
    for s in secs.values():
        for i in s.get("items", []):
            counts[i["state"]] = counts.get(i["state"], 0) + 1
    out["counts_by_state"] = dict(sorted(counts.items()))
    return out


def validate_comparison(c):
    p = []
    if not isinstance(c, dict) or c.get("schema") != SCHEMA_COMPARISON:
        return ["not a static comparison"]
    if c["identity"]["relation"] not in IDENTITY_RELATIONS:
        p.append("unknown identity relation")
    if c["identity"]["relation"] not in COMPARABLE + QUALIFIED and any(k != "not_comparable" for k in c["sections"]):
        p.append("item states were produced for a build that is not comparable")
    for s in c["sections"].values():
        for i in s.get("items", []):
            if i["state"] not in STATES:
                p.append(f"state {i['state']!r} is outside the vocabulary"); break
    text = json.dumps(c).lower()
    if re.search(r"\b(is|are|was|were|appears to be|remains?)\s+(unused|dead code|not used)\b|\bnever used\b", text):
        p.append("the comparison claims that something is unused")
    return p


# ---- loading runtime evidence ---------------------------------------------------------------------------------------------------------------
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_network(path):
    """A network run directory or its network.json: hosts with event counts, from destinations in the record's summary."""
    p = path
    if os.path.isdir(p):
        p = os.path.join(p, "network", "network.json") if os.path.isfile(os.path.join(p, "network", "network.json")) else os.path.join(p, "network.json")
    n = load_json(p)
    hosts = {}
    for dest, v in ((n.get("summary") or {}).get("destinations") or {}).items():
        h = dest.rsplit(":", 1)[0]
        if re.match(r"^\d+\.\d+\.\d+\.\d+$", h) or h in ("localhost",):
            continue
        hosts[h] = {"events": v.get("events"), "methods": v.get("methods"), "attribution": {}}
    endpoints = []
    inv_path = os.path.join(os.path.dirname(p), "api-inventory.json")
    if os.path.isfile(inv_path):
        for e in load_json(inv_path).get("endpoints") or []:
            if e.get("kind") == "observed" and e.get("path_pattern"):
                att = e.get("attribution") or {}
                endpoints.append({"host": e.get("host"), "method": e.get("method"), "path": e.get("path_pattern"), "attribution": att})
                if e.get("host") in hosts:
                    for k, v in att.items():
                        hosts[e["host"]]["attribution"][k] = hosts[e["host"]]["attribution"].get(k, 0) + v
    return {"hosts": hosts, "endpoints": endpoints, "source": f"network record {n.get('id') or os.path.basename(os.path.dirname(p))}", "package": n.get("package")}


# ---- reports ------------------------------------------------------------------------------------------------------------------------------
def shareable_summary(inv):
    c = inv["counts"]
    return {"schema": "me.static-summary/1", "label": inv["label"], "counts": {k: v for k, v in c.items()}, "scan_complete": c["complete_scan"], "coverage": {k: inv["coverage"][k] for k in ("base_present",)},
            "split_set": ({"state": inv["split_set"]["state"], "issues": [x["code"] for x in inv["split_set"]["issues"]]} if inv.get("split_set") else None),
            "libraries_by_confidence": inv["libraries"]["by_confidence"], "note": "Counts only; names are omitted. Not a claim that sharing is safe: review first."}


def render_report(inv, comp=None):
    i, c, r = inv["identity"], inv["counts"], inv["references"]
    L = [f"# Static analysis `{inv['label']}` ({i['package']} {i['version_name']} / {i['version_code']})", "", f"**Privacy:** {inv['privacy']}", "",
         "## Identity and coverage", f"- Files: {', '.join(f['name'] + ' (' + f['sha256'][:12] + ')' for f in i['files'])}; signer {', '.join(s[:12] for s in i['signer_sha256']) or 'not checked'} ({', '.join(i['signer_state'])}).",
         f"- Signing: schemes verified {', '.join(i.get('signing_schemes_verified') or []) or 'not reported'}; signers {i.get('signer_counts')}.", f"- Coverage: {inv['coverage']['note']}.", *( [f"- Split set: {inv['split_set']['state']}; modules {json.dumps({k: len(v) for k, v in inv['split_set']['modules'].items()}, sort_keys=True)}" + "".join(f"\n  - {x['code']}: {x['detail']}" for x in inv['split_set']['issues'])] if inv.get("split_set") and len(inv["split_set"]["files"]) > 1 else [] ), f"- Scan complete: {c['complete_scan']}; problems: {len(inv['scan_problems'])}." + "".join(f"\n  - {p}" for p in inv["scan_problems"][:12]), "",
         "## Bundle and framework formats"] + ([f"- **{b['format']}** ({b['detection_basis']}): {b['supported_extraction']}{(chr(10) + '  - Hermes header: ' + json.dumps(b['hermes_header'], sort_keys=True)) if b.get('hermes_header') else ''}\n  - engine files: {json.dumps(b.get('scan_status_by_file', {}), sort_keys=True)}; assets by scan status: {json.dumps(b.get('assets_by_scan_status', {}), sort_keys=True)}" for b in inv.get("bundles", [])] or ["- none of the known formats (Flutter, React Native, Cordova, Unity, Xamarin) detected by file names or magic bytes (detection of formats not present in an APK is untested for that format)"]) + ["",
         "## Manifest", f"- {c['components']} components, {c['permissions']} requested permissions, {len(inv['manifest'].get('meta_data', []))} meta-data entries, target SDK {i['target_sdk']}.",
         f"- Uses-library: {len(inv['manifest'].get('uses_libraries', []))}; uses-feature: {len(inv['manifest'].get('uses_features', []))}; further application flags: {json.dumps(inv['manifest'].get('application_flags_extra', {}), sort_keys=True)}.",
         f"- Network-security reference: {inv.get('network_security_reference', {}).get('state')} (resource {inv.get('network_security_reference', {}).get('resource')}).",
         f"- Network-security configuration: {len(inv['network_security_config'])} file(s)." + "".join(f" Domains declared: {sum(len(dc['domains']) for dc in n['domain_configs'])}; pin sets: {n['pin_sets']}; base cleartext permitted: {n['base_cleartext_permitted']}." for n in inv["network_security_config"]), "",
         "## Resources and assets", f"- Resource entries by type: {json.dumps(inv['resources']['counts_by_type'], sort_keys=True)}; assets: {c['assets']}; native libraries: {c['native_libraries']}.",
         "- Gzip-compressed assets (single member, bounded; content never executed, nested archives never unpacked): " + (", ".join(f"{k}: {v}" for k, v in sorted(Counter((a['inflated']['status']) for a in inv['assets'] if a.get('inflated')).items())) or "none found") + ". Observations from inflated content carry the locator prefix `gz:`.",
         f"- String values: decoded in EVERY configuration ({json.dumps({k: {x: v.get(x) for x in ('string_values_total', 'configs_with_string_values')} for k, v in inv['resources'].get('per_apk', {}).items()}, sort_keys=True)}); value types counted but not decoded: {json.dumps(inv['resources'].get('value_types_counted_not_decoded', {}), sort_keys=True)}; XML resources listed: {inv['resources'].get('xml_resources_total')}.", "",
         "## Libraries (evidence, not a verified dependency list)", f"- Identified by the signature file: {c['libraries_identified']} {json.dumps(c['libraries_by_confidence'], sort_keys=True)}; version files not matched: {inv['libraries']['unmatched_version_files_total']}."]
    L += [f"  - {l['name']}: {l['confidence']} ({', '.join(e['kind'] for e in l['evidence'])})" for l in inv["libraries"]["identified"][:40]]
    L += ["", "## References (exact observed strings versus inferred patterns)", f"- Exact URL strings: {c['exact_urls']} (not APIs); exact path strings: {c['exact_path_strings']} (host and role unknown); inferred endpoint patterns: {c['inferred_endpoint_patterns']}; host-like candidates: {c['host_candidates']}; IP-like candidates: {c['ip_candidates']}; declared hosts: {c['declared_hosts']}; configuration keys (values never shown): {c['config_keys']}."]
    L += ["- Entries by source class: " + json.dumps(r.get("entries_by_source_class", {}), sort_keys=True), "  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)"]
    for cls in ("dex", "native", "binary_asset", "asset", "resource", "raw_resource", "license_notice_asset"):
        sub = [u for u in r["exact_urls"] if any(k.split(":")[0] == cls for k in u.get("by_source", {}))]
        if sub:
            L.append(f"  - exact URL strings found in {cls}: {len(sub)}" + "".join(f"\n    - {u['scheme']}://{u['host']}{u['path']} (x{u['by_source'].get(next(k for k in u['by_source'] if k.split(':')[0] == cls))})" for u in sub[:12]))
    L += ["", "## DEX", f"- {c['dex_analysed']} of {c['dex_files']} DEX files analysed." + "".join(f"\n  - {d['entry']}: {d['status']}, {d['strings_total']} strings, independent check: {(d.get('cross_check') or {}).get('status', 'not run')}" for d in inv["dex"][:20])]
    if comp:
        L += ["", "## Comparison with runtime evidence", f"- Identity: **{comp['identity']['relation']}** ({comp['identity']['basis']}); overall: **{comp['overall_state']}**; coverage: {comp['coverage']['state']} ({comp['coverage']['note']}).", f"- {comp['interpretation']}",
              f"- Item states: {json.dumps(comp.get('counts_by_state', {}), sort_keys=True)}"]
        for k, s in comp["sections"].items():
            L.append(f"  - {k}: " + (s.get("reason") or f"{len(s.get('items', []))} item(s). {s.get('note') or s.get('basis') or ''}"))
            if k == "runtime_network_not_attributed":
                L.append(f"    - attributed to the target: {s['target_attributed']}; by timing only: {s['target_inferred_by_timing_only']}; unattributed: {s['unattributed']}; known background (pattern): {s['known_background']}")
    L += ["", "## Limitations"] + [f"- {x}" for x in inv["limitations"]]
    return "\n".join(L) + "\n"


# ---- the lifecycle operation (APK set on the execution host) and the output writer -----------------------------------------------------------------
def write_outputs(out_dir, inv, comp=None, write_json=None, write_text=None):
    """inventory.json, report.md, summary.json (and comparison.json) into `out_dir` (a NEW directory), or through the given writers (a run's `static-analysis/` folder)."""
    files = {"inventory.json": json.dumps(inv, indent=1, sort_keys=True), "summary.json": json.dumps(shareable_summary(inv), indent=1), "report.md": render_report(inv, comp)}
    if comp:
        files["comparison.json"] = json.dumps(comp, indent=1, sort_keys=True)
    if write_text:
        for n, t in files.items():
            write_text(n, t)
        return sorted(files)
    os.makedirs(out_dir)
    for n, t in files.items():
        with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
            f.write(t)
    man = {n: hashlib.sha256(t.encode()).hexdigest() for n, t in files.items()}
    json.dump({"schema": "me.static-integrity/1", "files_sha256": man}, open(os.path.join(out_dir, "integrity.json"), "w"), indent=1)
    return sorted(files) + ["integrity.json"]


def op_analyze(ops, args):
    """Read-only: analyse the APK set in a run-owned host directory (for example the one `apk-info --from-installed` made). The APK files are never modified and the application is never run."""
    from me_lifecycle import LifecycleError, host_path_ok
    d = args.get("apk_set")
    if not d or not host_path_ok(d.rstrip("/") + "/x"):
        raise LifecycleError("usage_error", "--apk-set must be a run-owned host directory (~/.me-runs/me-.../...)", 64)
    sig = load_signatures(args["signatures"]) if args.get("signatures") else None
    scan, err = scan_on_host(ops, d, ops.sdk, cross_check=not args.get("no_cross_check"))
    if scan is None:
        raise LifecycleError("static_scan_failed", err, 70)
    label = args.get("label") or "static"
    inv = build_inventory(scan, {"label": label, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, sig)
    if inv["identity"]["package"] and inv["identity"]["package"] != ops.package:
        raise LifecycleError("package_mismatch", "the APK set belongs to a different package than --package: nothing was recorded", 64)
    probs = validate_inventory(inv)
    if probs:
        inv["validation_problems"] = probs
    sink = getattr(ops, "sink", None)
    extra = []
    if sink is not None:
        extra = write_outputs(None, {k: v for k, v in inv.items()}, None, write_text=lambda n, t: sink.write_bytes("static-analysis/" + n, t.encode()) if n != "inventory.json" else None)
    return {"summary": {"label": label, "package": inv["identity"]["package"], **inv["counts"], "scan_problems": len(inv["scan_problems"]), "validation_problems": len(probs), "split_set_state": inv["split_set"]["state"], "split_set_issues": [x["code"] for x in inv["split_set"]["issues"]], "privacy": PRIVACY}, "artifact": {"path": "static-analysis/inventory.json", "data": inv}}
