#!/usr/bin/env python3
"""Phase 11 offline tests: static APK analysis (me_static.py, me_static_scan.py, `static`, `static-analyze`). The tests run the REAL installed tools (aapt2, baksmali, smali, strings, and dexdump or apksigner when an Android SDK is found)
on synthetic APKs: our own netlab fixture APK (a valid manifest, a network-security config) re-packed with a DEX that `smali` assembles from known source, plus synthetic assets, native files and version files. Nothing contacts a
device, a host or a network; no application is run; no WTCrew input is used. All hosts, values and package names below are made-up constants (`.invalid` names, sentinel strings).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase11/test_static_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import glob, hashlib, json, os, re, shutil, subprocess, traceback, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
for t in ("aapt2", "baksmali", "smali", "strings"):
    if not shutil.which(t):
        print(f"required tool missing: {t}"); sys.exit(2)
import me_static as S, me_static_scan as SC, me_export as X                     # noqa: E402

SDK = next(iter(glob.glob("/home/kali/Android/Sdk")), None)
BASE_APK = os.path.join(ROOT, "runs", "dev", "phase9-network-20261117", "fixture", "build", "base.apk")        # our own netlab fixture build (manifest, network-security config)
SIGS = os.path.join(ROOT, "setup", "policies", "static-library-signatures.generic.json")
SENT = {"query": "SECRETQUERYVALUE77", "pass": "HUNTER2PASSWORD", "asset": "ASSETSECRET99", "key": "AIzaSyA" + "12345678901234567890123456789012", "native": "NATIVESECRET55"}
RESULTS = []

SMALI = {
    "com/example/test/Strings.smali": """.class public Lcom/example/test/Strings;
.super Ljava/lang/Object;
.field public static final A:Ljava/lang/String; = "https://api.example.invalid/v1/items?token=%(query)s&page=1"
.field public static final B:Ljava/lang/String; = "/api/orders/{id}/lines"
.field public static final C:Ljava/lang/String; = "/internal/report?mode=full"
.field public static final D:Ljava/lang/String; = "10.0.0.5"
.field public static final E:Ljava/lang/String; = "files.example.invalid"
.field public static final F:Ljava/lang/String; = "/system/bin/sh"
.field public static final G:Ljava/lang/String; = "http://schemas.android.com/apk/res/android"
.field public static final H:Ljava/lang/String; = "https://user:%(pass)s@host.example.invalid/path#frag"
.field public static final I:Ljava/lang/String; = "kotlin.io"
.field public static final J:Ljava/lang/String; = "com.example.app.settings"
""" % SENT,
    "okhttp3/OkHttpClient.smali": ".class public Lokhttp3/OkHttpClient;\n.super Ljava/lang/Object;\n",
    "retrofit2/Retrofit.smali": ".class public Lretrofit2/Retrofit;\n.super Ljava/lang/Object;\n",
    "androidx/room/RoomDatabase.smali": ".class public Landroidx/room/RoomDatabase;\n.super Ljava/lang/Object;\n",
    "com/google/firebase/crashlytics/Core.smali": ".class public Lcom/google/firebase/crashlytics/Core;\n.super Ljava/lang/Object;\n",
    "a/b/c.smali": ".class public La/b/c;\n.super Ljava/lang/Object;\n",
}


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


_dex_cache = {}


def assemble_dex():
    if "dex" not in _dex_cache:
        d = os.path.join(OUT, "smali-src")
        for rel, text in SMALI.items():
            os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True); open(os.path.join(d, rel), "w").write(text)
        out = os.path.join(OUT, "good.dex")
        r = subprocess.run(["smali", "assemble", d, "-o", out], capture_output=True, text=True)
        assert r.returncode == 0 and os.path.getsize(out) > 200, r.stderr[-300:]
        _dex_cache["dex"] = open(out, "rb").read()
    return _dex_cache["dex"]


def build_apk(dirname, name="base.apk", extra_dex=True, with_assets=True, with_native=True, with_version_files=True, extra_entries=None):
    d = os.path.join(OUT, dirname); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name)
    with zipfile.ZipFile(BASE_APK) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for i in zin.infolist():
            if i.filename.startswith("META-INF/") or i.filename.endswith(".dex"):
                continue
            zout.writestr(i, zin.read(i.filename))
        zout.writestr("classes.dex", assemble_dex())
        if extra_dex:
            zout.writestr("classes2.dex", b"this is not a dex file at all")                          # malformed: no DEX magic
            zout.writestr("classes3.dex", assemble_dex()[:300])                                       # DEX header, cut short: baksmali cannot read it
        if with_assets:
            zout.writestr("assets/app.json", f'{{"a": 1}}\nline two\nhttps://assets.example.invalid/cfg?key={SENT["asset"]}\n')
            zout.writestr("assets/blob.bin", b"\x00\x01\x02" * 50)
        if with_native:
            zout.writestr("lib/arm64-v8a/libcrypto_demo.so", b"\x7fELF" + b"\x00" * 60 + f"\x00https://native.example.invalid/ep?x={SENT['native']}\x00".encode() + b"\x00" * 20)
        if with_version_files:
            zout.writestr("META-INF/androidx.room_room-runtime.version", "2.6.1\n")
            zout.writestr("META-INF/some.library_other-lib.version", "task ':x:writeVersionFile' property 'version'\n")
            zout.writestr("META-INF/com/android/build/gradle/app-metadata.properties", "appMetadataVersion=1.1\n")
        for n, data in (extra_entries or {}).items():
            zout.writestr(n, data)
    return d, path


_scan_cache = {}


def scan(dirname="syn", **kw):
    key = (dirname, tuple(sorted(kw.items())))
    if key not in _scan_cache:
        d, _ = build_apk(dirname, **kw)
        _scan_cache[key] = (d, SC.scan_dir(d, SDK, None, True))
    return _scan_cache[key]


def inventory(dirname="syn", label="t", **kw):
    d, sc = scan(dirname, **kw)
    return d, sc, S.build_inventory(json.loads(json.dumps(sc)), {"label": label, "created": "t"}, S.load_signatures(SIGS))


def text_of(o):
    return json.dumps(o, sort_keys=True)


# ============================================================ tests ====================================================================
def t_identity_hashes_and_coverage():
    d, sc, inv = inventory()
    f = sc["files"][0]
    assert f["sha256"] == hashlib.sha256(open(os.path.join(d, "base.apk"), "rb").read()).hexdigest() and f["package"] == "me.fixture.netlab" and f["zip_ok"] is True
    ident = inv["identity"]
    assert ident["package"] == "me.fixture.netlab" and ident["base_apk_sha256"] == f["sha256"] and ident["files"][0]["split"] is None
    assert inv["coverage"]["base_present"] and not inv["coverage"]["splits_analyzed"] and "base APK only" in inv["coverage"]["note"], "base-only analysis is labelled as such"
    # a second APK with the same package and no split name is a second base: reported, not hidden
    d2 = os.path.join(OUT, "two-bases"); shutil.copytree(d, d2); shutil.copy(os.path.join(d, "base.apk"), os.path.join(d2, "other.apk"))
    sc2 = SC.scan_dir(d2, SDK, {"dex_workers": 2}, False)
    assert any("exactly one base APK" in p for p in sc2["problems"]), sc2["problems"]
    # empty directory, not-a-zip, truncated zip
    e = os.path.join(OUT, "empty"); os.makedirs(e)
    assert "no .apk files" in SC.scan_dir(e, SDK)["problems"][0]
    bad = os.path.join(OUT, "notzip"); os.makedirs(bad); open(os.path.join(bad, "base.apk"), "wb").write(b"PK\x03\x04 broken")
    r = SC.scan_dir(bad, SDK, None, False)
    assert any("not a readable zip" in p for p in r["problems"]) and r["files"][0]["zip_ok"] is False
    tr = os.path.join(OUT, "trunc"); os.makedirs(tr); data = open(os.path.join(d, "base.apk"), "rb").read(); open(os.path.join(tr, "base.apk"), "wb").write(data[:len(data) // 2])
    r = SC.scan_dir(tr, SDK, None, False)
    assert r["problems"], "a truncated APK is reported"


def t_manifest_components_and_refs():
    d, sc, inv = inventory()
    m = inv["manifest"]
    comps = {c["name"]: c for c in m["components"]}
    assert set(comps) == {"me.fixture.netlab.MainActivity"} and comps["me.fixture.netlab.MainActivity"]["exported"] is True and comps["me.fixture.netlab.MainActivity"]["entry_point"] == "launcher"
    assert [p["name"] for p in m["uses_permissions"]] == ["android.permission.INTERNET"]
    parsed = S.P.parse_manifest(sc["files"][0]["manifest_text"])                      # the Phase 6 parser on the same text: same structure
    assert [c["name"] for c in parsed["components"]] == list(comps) and parsed["uses_permissions"] == [p["name"] for p in m["uses_permissions"]]
    assert all(c["ref"] and c["ref"]["kind"] == "manifest" and re.fullmatch(r"line:\d+:activity", c["ref"]["locator"]) for c in m["components"])
    n = inv["network_security_config"][0]
    assert n["base_cleartext_permitted"] is False and n["trust_anchor_sources"] == ["system", "user"] and n["pin_sets"] == 0
    assert [(x["domain"], x["include_subdomains"]) for x in n["domain_configs"][0]["domains"]] == [("netlab.test", False), ("127.0.0.1", False)] and n["domain_configs"][0]["cleartext_permitted"] is True
    # meta-data values: shapes only, key-like names masked
    text = "N: android=http://schemas.android.com/apk/res/android (line=1)\n  E: manifest (line=2)\n    A: package=\"p.q\" (Raw: \"p.q\")\n      E: application (line=5)\n        E: meta-data (line=6)\n          A: http://schemas.android.com/apk/res/android:name(0x01010003)=\"com.vendor.API_KEY\" (Raw: \"x\")\n          A: http://schemas.android.com/apk/res/android:value(0x01010024)=\"%s\" (Raw: \"x\")\n        E: meta-data (line=9)\n          A: http://schemas.android.com/apk/res/android:name(0x01010003)=\"analytics_off\" (Raw: \"x\")\n          A: http://schemas.android.com/apk/res/android:value(0x01010024)=true\n" % SENT["key"]
    comps2, perms2, meta2, hosts2 = S.manifest_observations("x.apk", text, {"package": "p.q", "components": [], "uses_permissions": []})
    assert meta2[0]["value_masked"] is True and meta2[0]["value_shape"] == "google_api_key_shape" and "value" not in meta2[0] and SENT["key"] not in text_of(meta2), "a key-like value is masked"
    assert meta2[1]["value"] is True and meta2[1]["owner"] == "application"


def t_dex_strings_classification_and_independent_check():
    d, sc, inv = inventory()
    dex = {x["entry"]: x for x in sc["files"][0]["dex"]}
    good = dex["classes.dex"]
    assert good["status"] == "ok" and good["strings_total"] > 10 and good["classes_total"] == 6
    kinds = {}
    for f in good["findings"]:
        kinds.setdefault(f["kind"], []).append(f)
    urls = {(u["host"], u["evidence"]): u for u in kinds["url"]}
    assert ("api.example.invalid", "exact_string") in urls and urls[("api.example.invalid", "exact_string")]["query_names"] == ["page", "token"] and urls[("api.example.invalid", "exact_string")]["path"] == "/v1/items"
    assert urls[("host.example.invalid", "exact_string")]["userinfo_present"] is True and urls[("host.example.invalid", "exact_string")]["fragment_dropped"] is True
    assert urls[("schemas.android.com", "exact_string")]["well_known_namespace"] is True
    assert [p["pattern"] for p in kinds["endpoint_pattern"]] == ["/api/orders/{id}/lines"] and kinds["endpoint_pattern"][0]["evidence"] == "inferred_pattern"
    assert [p["path"] for p in kinds["path_string"]] == ["/internal/report"] and kinds["path_string"][0]["query_names"] == ["mode"], "an exact path string; OS paths are not listed"
    assert SC.classify_string("https://%s/v2/x") == [{"kind": "endpoint_pattern", "evidence": "inferred_pattern", "pattern": "https://{host}/v2/x", "digest": SC.digest16("https://%s/v2/x")}], "a templated host is an inferred pattern, not a host"
    assert [h["host"] for h in kinds["host_candidate"]] == ["files.example.invalid"], "kotlin.io and com.example.app.settings are not host candidates"
    assert kinds["ip_literal"][0]["ip_class"] == "private" and kinds["ip_literal"][0]["evidence"] == "heuristic_candidate"
    refs = inv["references"]
    assert refs["exact_urls"] and all(u["evidence"] in ("exact_string", "embedded_in_text") for u in refs["exact_urls"]) and refs["well_known_namespace_urls_omitted"] >= 1
    assert "definitions" in refs and "not APIs" in refs["definitions"]["exact_urls"]
    cc = good.get("cross_check")
    if cc:                                                                            # an Android SDK with dexdump was found: an independent tool must agree with baksmali on the string table
        assert cc["status"] == "ok" and cc["count_equal"] and cc["mismatches"] == 0 and cc["printable_compared"] > 5, cc
    return {"independent_dexdump_check": bool(cc)}


def t_classifier_rules():
    """The string classifier, unit level: path strings must be word-like (random printable runs from binaries are not), OS and build paths are excluded, templates and hosts follow the rules."""
    paths = lambda s: [f for f in SC.classify_string(s) if f["kind"] in ("path_string", "endpoint_pattern")]
    for good in ("/oauth2/v4/token", "/api/v1/user_profile.json", "/api/items/42?token=x&page=1", "/internal/report"):
        assert paths(good), good
    for junk in ("/hn80hm8/h-80h.8", "/H/IxD/JyD", "/system/bin/sh", "/buildbot/src/x/y.cpp", "/a/b/../c/d", "/proc/self/maps", "//double/slash", "/one", "/x1y2z3q/aa9bb8", "/data/data/app/files"):
        assert not paths(junk), junk
    assert SC.classify_string("/api/lessons/{id}/files")[0]["kind"] == "endpoint_pattern" and not [f for f in SC.classify_string("{Bitrate}") if f["kind"] == "endpoint_pattern"] and not SC.classify_string("{vtable}wuffs_base__image_decoder")
    assert SC.classify_string("https://api.example.invalid:8443/v2/x?token=SECRET&a=1#f")[0]["query_names"] == ["a", "token"] and SC.classify_string("ftp://files.example.invalid/x")[0]["scheme"] == "ftp"
    assert not SC.classify_string("content://com.example.provider/x") and not SC.classify_string("x" * 5000)


def t_malformed_and_unsupported_dex():
    d, sc, inv = inventory()
    dex = {x["entry"]: x for x in sc["files"][0]["dex"]}
    assert dex["classes2.dex"]["status"] == "malformed" and "magic" in dex["classes2.dex"]["reason"]
    assert dex["classes3.dex"]["status"] == "unreadable" and "baksmali could not read" in dex["classes3.dex"]["reason"] and dex["classes3.dex"]["findings"] == []
    assert dex["classes.dex"]["status"] == "ok", "one bad DEX does not stop the others"
    assert inv["counts"]["complete_scan"] is False and inv["counts"]["dex_analysed"] == 1 and inv["counts"]["dex_files"] == 3
    assert any("classes2.dex" in p for p in inv["scan_problems"]) and any("classes3.dex" in p for p in inv["scan_problems"])
    assert any("could not be analysed" in l for l in inv["limitations"])
    assert not os.path.exists(os.path.join(SC.tempfile.gettempdir(), "me-static-x")) and sc["temp_removed"] is True, "temporary files are removed"


def t_resources_assets_native_and_masking():
    sample = 'Binary APK\nPackage name=x id=7f\n  type string id=0e entryCount=3\n    resource 0x7f0e0001 string/google_api_key\n      () "%s"\n    resource 0x7f0e0002 string/app_name\n      () "My App"\n    resource 0x7f0e0003 string/privacy_url\n      () "https://privacy.example.invalid/policy?user=SECRETUSERQ"\n      (de) "Datenschutz"\n' % SENT["key"]
    r = SC.parse_resources(sample, 50)
    k = r["config_keys"][0]
    assert k["name"] == "google_api_key" and k["value_shape"] == "google_api_key_shape" and k["value_length"] == 39 and set(k) == {"kind", "evidence", "name", "config", "value_shape", "value_length", "ref"} and k["config"] == "default"
    assert SENT["key"] not in text_of(r) and "SECRETUSERQ" not in text_of(r) and r["urls"][0]["host"] == "privacy.example.invalid" and r["urls"][0]["ref"]["kind"] == "resource"
    d, sc, inv = inventory()
    f = sc["files"][0]
    a = {x["entry"]: x for x in f["assets"]}
    assert a["assets/app.json"]["text"] is True and a["assets/app.json"]["findings"][0]["ref"]["locator"] == "line:3" and a["assets/blob.bin"]["status"] == "binary_strings_scanned" and a["assets/blob.bin"]["findings"] == []
    n = f["native"][0]
    assert n["status"] == "ok" and n["findings"][0]["host"] == "native.example.invalid" and n["findings"][0]["ref"]["locator"].startswith("offset:0x")
    # nothing secret anywhere in the inventory or its report
    blob = text_of(inv) + S.render_report(inv) + text_of(S.shareable_summary(inv))
    for k2, v in SENT.items():
        assert v not in blob, f"sentinel {k2} reached an output"
    assert "HUNTER2" not in blob and "frag" not in text_of(inv["references"]["exact_urls"]).replace("fragment_dropped", "")
    assert not S.validate_inventory(inv), S.validate_inventory(inv)
    bad = json.loads(text_of(inv)); bad["references"]["exact_urls"][0]["host"] = "AKIA" + "A" * 40 + "9" + "b" * 10
    assert any("secret-shaped" in p for p in S.validate_inventory(bad)), "the validator catches a leaked secret shape"
    bad = json.loads(text_of(inv)); bad["references"]["config_keys"] = [{"kind": "config_key", "name": "k", "value": "x", "ref": {}}]
    assert any("unexpected fields" in p for p in S.validate_inventory(bad))
    bad = json.loads(text_of(inv)); bad["references"]["exact_urls"][0]["query"] = "a=b"
    assert any("query values" in p for p in S.validate_inventory(bad))


def t_libraries_are_evidence_not_proof():
    d, sc, inv = inventory()
    libs = {l["name"]: l for l in inv["libraries"]["identified"]}
    assert libs["OkHttp / Okio"]["confidence"] == "prefix_only" and libs["Retrofit"]["confidence"] == "prefix_only" and libs["Firebase Crashlytics"]["confidence"] == "prefix_only"
    assert libs["AndroidX Room"]["confidence"] == "corroborated" and {e["kind"] for e in libs["AndroidX Room"]["evidence"]} == {"class_prefix", "version_file"}
    assert any(x["version"] == "2.6.1" for e in libs["AndroidX Room"]["evidence"] if e["kind"] == "version_file" for x in e["files"])
    assert all("not a verified dependency" in l["caveat"] for l in libs.values()) and "verified" not in " ".join(l["confidence"] for l in libs.values())
    unv = {v["id"]: v for v in inv["libraries"]["unmatched_version_files"]}
    assert unv["some.library_other-lib"]["version"] is None, "a version file that holds something else is listed without a version"
    assert inv["libraries"]["unmatched_native_libraries"] == [{"file": "libcrypto_demo.so", "abi": "arm64-v8a"}]
    assert any(g["group"] in ("a/b", "com/example/test") for g in inv["libraries"]["unmatched_package_groups_top"]) and inv["libraries"]["obfuscation_hint"]["defined_classes"] == 6
    for bad in ({"libraries": "x"}, {"libraries": [{}]}, {"libraries": [{"name": "n", "package_prefixes": ["a/b/c/d/e"]}]}, {"libraries": [{"name": "n", "version_file_patterns": ["("]}]}):
        p = os.path.join(OUT, "bad-sig.json"); json.dump(bad, open(p, "w"))
        try:
            S.load_signatures(p); raise AssertionError(bad)
        except (ValueError, re.error):
            pass
    sig = json.load(open(SIGS)); assert len(sig["libraries"]) > 30 and "no application" in sig["written"]


def t_source_references_resolve():
    d, sc, inv = inventory()
    refs = S.all_refs(inv)
    assert {r["kind"] for r in refs} >= {"manifest", "dex_string", "native_string", "asset_text"}, {r["kind"] for r in refs}
    res = SC.resolve_refs(d, refs, SDK)
    assert all(x["resolved"] for x in res), [(r["kind"], r["locator"], x) for r, x in zip(refs, res) if not x["resolved"]][:3]
    sample = S.select_refs(refs, 5)
    assert {r["kind"] for r in sample} == {r["kind"] for r in refs}, "a sample covers every reference kind"
    # a reference whose digest, locator, entry or file is wrong does not resolve, and the reason never contains observed content
    dexr = next(r for r in refs if r["kind"] == "dex_string")
    cases = [dict(dexr, digest="0" * 16), dict(dexr, locator="string_ids[99999]"), dict(dexr, entry="classes9.dex"), dict(dexr, apk="gone.apk"), dict(dexr, kind="nonsense"),
             dict(next(r for r in refs if r["kind"] == "manifest"), digest="1" * 16), dict(next(r for r in refs if r["kind"] == "asset_text"), locator="line:99"), dict(next(r for r in refs if r["kind"] == "native_string"), locator="offset:0xdead")]
    res = SC.resolve_refs(d, cases, SDK)
    assert not any(x["resolved"] for x in res), res
    blob = text_of(res)
    for v in SENT.values():
        assert v not in blob
    # a modified APK breaks the reference
    d2 = os.path.join(OUT, "modified"); os.makedirs(d2)
    with zipfile.ZipFile(os.path.join(d, "base.apk")) as zin, zipfile.ZipFile(os.path.join(d2, "base.apk"), "w") as zout:
        for i in zin.infolist():
            zout.writestr(i, zin.read(i.filename).replace(b"line two", b"line 2!!") if i.filename == "assets/app.json" else zin.read(i.filename))
    a = next(r for r in refs if r["kind"] == "asset_text")
    assert SC.resolve_refs(d2, [a], SDK)[0]["resolved"] is True, "the referenced line (3) is unchanged"
    zin = zipfile.ZipFile(os.path.join(d2, "base.apk")); zin.close()
    with zipfile.ZipFile(os.path.join(d, "base.apk")) as zin, zipfile.ZipFile(os.path.join(d2, "base2.apk"), "w") as zout:
        for i in zin.infolist():
            zout.writestr(i, zin.read(i.filename).replace(b"assets.example.invalid", b"assets.example.altered") if i.filename == "assets/app.json" else zin.read(i.filename))
    os.replace(os.path.join(d2, "base2.apk"), os.path.join(d2, "base.apk"))
    assert SC.resolve_refs(d2, [a], SDK)[0]["resolved"] is False, "a changed string no longer matches its digest"


def _plat(sha, version=1, signer=None, paths=1, package="me.fixture.netlab", comps=None, perms=None):
    return {"package": package, "package_info": {"version_code": version, "version_name": "1.0", "target_sdk": 29, "install_location": {"apk_paths": [f"/data/app/x/{i}.apk" for i in range(paths)]}},
            "apk": {"sha256": sha, "signer_sha256": signer or []}, "components": comps if comps is not None else [{"kind": "activity", "name": "me.fixture.netlab.MainActivity"}, {"kind": "service", "name": "me.fixture.netlab.RuntimeOnly"}],
            "permissions": {"declared_by_manifest": perms if perms is not None else ["android.permission.INTERNET", "android.permission.CAMERA"], "runtime_granted": {"android.permission.INTERNET": True}}}


def t_comparison_identity_and_states():
    d, sc, inv = inventory()
    sha = inv["identity"]["base_apk_sha256"]
    c = S.compare(inv, {"platform": _plat(sha)})
    assert c["identity"]["relation"] == "verified_same_build" and c["overall_state"] == "comparable" and c["qualified"] is False and c["coverage"]["state"] == "complete_as_supplied"
    comp = {i["item"]: i["state"] for i in c["sections"]["components_vs_platform_inventory"]["items"]}
    assert comp == {"me.fixture.netlab.MainActivity": "static_and_runtime", "me.fixture.netlab.RuntimeOnly": "runtime_only"}
    perm = {i["item"]: i["state"] for i in c["sections"]["permissions_vs_platform_inventory"]["items"]}
    assert perm == {"android.permission.INTERNET": "static_and_runtime", "android.permission.CAMERA": "runtime_only"}
    assert not S.validate_comparison(c) and "does not mean unused" in c["interpretation"] and "does not mean absent" in c["interpretation"]
    # a different build is not compared, whatever else matches
    c2 = S.compare(inv, {"platform": _plat("f" * 64, signer=inv["identity"]["signer_sha256"])})
    assert c2["identity"]["relation"] == "different_build" and c2["overall_state"] == "not_comparable" and list(c2["sections"]) == ["not_comparable"] and "counts_by_state" not in c2
    assert S.compare(inv, {"platform": _plat(None, version=2)})["identity"]["relation"] == "different_build"
    assert S.compare(inv, {"platform": _plat(sha, package="other.pkg")})["identity"]["relation"] == "package_mismatch"
    assert S.compare(inv, {"identity": {}})["identity"]["relation"] == "unknown"
    # version and signer only, version only, package name only: qualified, never silently comparable
    signer = ["ab" * 32]; inv_s = json.loads(text_of(inv)); inv_s["identity"]["signer_sha256"] = signer
    q1 = S.compare(inv_s, {"platform": dict(_plat(None, signer=signer), apk={"sha256": None, "signer_sha256": signer})})
    assert q1["identity"]["relation"] == "qualified_same_version_and_signer" and q1["qualified"] is True and q1["overall_state"] == "qualified"
    q2 = S.compare(inv, {"platform": dict(_plat(None), apk={"sha256": None, "signer_sha256": []})})
    assert q2["identity"]["relation"] == "qualified_same_version_only" and q2["qualified"]
    q3 = S.compare(inv, {"identity": {"package": "me.fixture.netlab", "basis": "package name recorded by a runtime record that carries no build identity"}, "activities": {"names": ["me.fixture.netlab.MainActivity", "android.app.Other"], "source": "x"}})
    assert q3["identity"]["relation"] == "qualified_package_name_only" and q3["qualified"] and q3["sections"]["activities_vs_exploration"]["items"][0]["state"] in STATES_OK
    # split coverage: the installed application lists more APK paths than were supplied
    c3 = S.compare(inv, {"platform": _plat(sha, paths=3)})
    assert c3["coverage"]["state"] == "incomplete" and c3["qualified"] is True and c3["overall_state"] == "qualified" and "not covered" in c3["coverage"]["note"]
    assert S.compare(inv, {"platform": dict(_plat(sha), package_info={"version_code": 1})})["coverage"]["state"] == "unknown"
    # network hosts and paths: exact URL strings are not APIs; runtime-only does not mean absent
    net = {"hosts": {"api.example.invalid": {"events": 3, "attribution": {"verified": 3}}, "elsewhere.example.invalid": {"events": 1, "attribution": {"verified": 1}}}, "endpoints": [{"host": "api.example.invalid", "method": "GET", "path": "/internal/report", "attribution": {"verified": 1}}, {"host": "x", "method": "GET", "path": "/never/seen/{id}", "attribution": {"declared_by_request": 1}}], "source": "a network record"}
    c4 = S.compare(inv, {"platform": _plat(sha), "network": net})
    hosts = {i["item"]: i for i in c4["sections"]["hosts_vs_runtime_network"]["items"]}
    assert hosts["api.example.invalid"]["state"] == "static_and_runtime" and hosts["api.example.invalid"]["static_basis"] == "exact_url_string" and hosts["elsewhere.example.invalid"]["state"] == "runtime_only"
    assert hosts["files.example.invalid"]["state"] == "static_only" and hosts["files.example.invalid"]["static_basis"] == "heuristic_candidate" and hosts["netlab.test"]["static_basis"] == "declared_in_manifest_or_config"
    paths = {i["item"]: i["state"] for i in c4["sections"]["paths_vs_runtime_endpoints"]["items"]}
    assert paths["/internal/report"] == "static_and_runtime" and paths["/never/seen/{}"] == "runtime_only" and paths["/api/orders/{}/lines"] == "static_only"
    assert {i["item"]: i["static_basis"] for i in c4["sections"]["paths_vs_runtime_endpoints"]["items"]}["/api/orders/{}/lines"] == "inferred_pattern" and {i["item"]: i["static_basis"] for i in c4["sections"]["paths_vs_runtime_endpoints"]["items"]}["/internal/report"] == "exact_path_string"
    assert "path-level correspondence" in c4["sections"]["paths_vs_runtime_endpoints"]["note"]
    net2 = {"hosts": {}, "endpoints": [{"host": "h", "method": "GET", "path": "/api/orders/77/lines", "attribution": {"verified": 1}}, {"host": "h", "method": "POST", "path": "/internal/report", "attribution": {"verified": 1}}], "source": "x"}
    p2 = {i["item"]: i["state"] for i in S.compare(inv, {"platform": _plat(sha), "network": net2})["sections"]["paths_vs_runtime_endpoints"]["items"]}
    assert p2["/api/orders/{}/lines"] == "static_and_runtime" and p2["/internal/report"] == "static_and_runtime" and "/api/orders/77/lines" not in p2, "a placeholder segment matches a concrete runtime segment (and the runtime path is not also listed as runtime_only)"
    # an output that claims 'unused' is refused by the validator
    bad = json.loads(text_of(c4)); bad["sections"]["hosts_vs_runtime_network"]["note"] = "this host is unused"
    assert any("unused" in p for p in S.validate_comparison(bad))
    bad = json.loads(text_of(c2)); bad["sections"]["x"] = {"items": [{"item": "a", "state": "static_only"}]}
    assert any("not comparable" in p for p in S.validate_comparison(bad))
    # permissions record and storage hints
    c5 = S.compare(inv, {"platform": _plat(sha), "permissions": {"permissions": [{"name": "android.permission.INTERNET", "state": "granted"}]}, "storage": {"entries": [{"path": "files/crashlytics.v3/x"}], "preferences": []}})
    assert c5["sections"]["permissions_vs_permission_inventory"]["items"][0]["runtime_state"] == "granted" and c5["sections"]["library_storage_vs_runtime_storage"]["items"]


STATES_OK = ("static_and_runtime", "static_only", "runtime_only")


def t_reports_outputs_and_integrity():
    d, sc, inv = inventory()
    sha = inv["identity"]["base_apk_sha256"]
    c = S.compare(inv, {"platform": _plat(sha)})
    out = os.path.join(OUT, "out-files"); files = S.write_outputs(out, inv, c)
    man = json.load(open(os.path.join(out, "integrity.json")))["files_sha256"]
    assert set(files) == {"inventory.json", "summary.json", "report.md", "comparison.json", "integrity.json"} and all(hashlib.sha256(open(os.path.join(out, n), "rb").read()).hexdigest() == h for n, h in man.items())
    rep = open(os.path.join(out, "report.md")).read()
    for must in ("Privacy", "not a verified dependency list", "Limitations", "exact observed strings versus inferred", "static_only means", "base APK only", "Comparison with runtime evidence"):
        assert must in rep, must
    summ = json.load(open(os.path.join(out, "summary.json")))
    assert "api.example.invalid" not in text_of(summ) and "review first" in summ["note"] and summ["counts"]["exact_urls"] >= 1
    try:
        S.write_outputs(out, inv); raise AssertionError("an existing output directory must be refused")
    except FileExistsError:
        pass
    assert "unused" not in rep.lower().replace("does not mean unused", "").replace("never means unused", "").replace("may be unused", ""), "the report never claims unused"
    assert S.parse_scan_output("noise")[0] is None and "incomplete" in S.parse_scan_output("noise")[1] and "corrupted" in S.parse_scan_output("RESULT_SHA=" + "0" * 64 + "\n{}")[1]


def t_application_independence():
    for f in ("me_static.py", "me_static_scan.py"):
        src = open(os.path.join(SCRIPTS, f)).read().lower()
        for banned in ("nowinandroid", "crewhub", "wtcrew", "wdiodemo", "me.fixture", "netlab", "statelab", "authlab", "com.google.samples", "actbi"):
            assert banned not in src, f"{f}: application-specific text {banned!r}"
        assert not re.search(r"import (socket|urllib\.request|http\.client|requests|ssl)", src), "no network access"
    sig = open(SIGS).read().lower()
    assert not any(b in sig for b in ("nowinandroid", "crewhub", "netlab", "me.fixture")), "the signature file names libraries only"
    ref = os.path.join(ROOT, "mobile-explorer", "reference", "static-analysis.md")
    assert os.path.exists(ref) and "static_only" in open(ref).read() and len(open(os.path.join(ROOT, "mobile-explorer", "SKILL.md")).read().splitlines()) <= 100
    # the scanner never writes into the APK directory
    d, _ = build_apk("ro-check"); before = sorted(os.listdir(d)); SC.scan_dir(d, SDK, {"dex_workers": 1}, False)
    assert sorted(os.listdir(d)) == before and open(os.path.join(d, "base.apk"), "rb").read(4) == b"PK\x03\x04"


def t_cli_end_to_end():
    d, _ = build_apk("cli", extra_dex=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    if SDK:
        env["ME_ANDROID_SDK_ROOT"] = SDK
    me = [sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "static"]
    run = lambda *a, code=0: (lambda r: (r.returncode == code or (_ for _ in ()).throw(AssertionError((a, r.returncode, r.stdout[-300:], r.stderr[-300:]))), json.loads(r.stdout.strip().splitlines()[-1]))[1])(subprocess.run(me + list(a), capture_output=True, text=True, env=env))
    out = os.path.join(OUT, "cli-out")
    r = run("analyze", "--apk-dir", d, "--label", "cli", "--signatures", SIGS, "--out", out)
    assert r["ok"] and r["counts"]["complete_scan"] and os.path.isfile(out + "/inventory.json")
    run("analyze", "--apk-dir", d, "--out", out, code=64)
    run("analyze", "--apk-dir", d, code=64); run("analyze", "--apk-dir", os.path.join(OUT, "nope"), "--out", out + "2", code=64)
    assert run("validate", "--inventory", out + "/inventory.json")["ok"]
    rc = run("refs-check", "--inventory", out + "/inventory.json", "--apk-dir", d, "--sample", "5")
    assert rc["ok"] and rc["checked"] == 5 < rc["total_references"] and rc["resolved"] == 5 and rc["unresolved"] == 0 and rc["not_checked"] == rc["total_references"] - 5 and "NOT verified" in rc["sampling"] and set(rc["checked_by_kind"]) == set(rc["total_by_kind"])
    ra = run("refs-check", "--inventory", out + "/inventory.json", "--apk-dir", d, "--all")
    assert ra["ok"] and ra["checked"] == ra["total_references"] and ra["resolved"] == ra["total_references"] and ra["not_checked"] == 0 and ra["sampling"] == "every reference was looked up again"
    sha = json.load(open(out + "/inventory.json"))["identity"]["base_apk_sha256"]
    plat = os.path.join(OUT, "plat.json"); json.dump(_plat(sha), open(plat, "w"))
    cmp_dir = os.path.join(OUT, "cli-cmp")
    r = run("compare", "--inventory", out + "/inventory.json", "--platform", plat, "--out", cmp_dir)
    assert r["identity"]["relation"] == "verified_same_build" and r["overall_state"] == "comparable" and os.path.isfile(cmp_dir + "/comparison.md")
    assert run("validate", "--inventory", out + "/inventory.json", "--comparison", cmp_dir + "/comparison.json")["ok"]
    rp = os.path.join(OUT, "plat-other.json"); json.dump(_plat("e" * 64), open(rp, "w"))
    r = run("compare", "--inventory", out + "/inventory.json", "--platform", rp)
    assert r["overall_state"] == "not_comparable" and r["identity"]["relation"] == "different_build"
    run("compare", "--inventory", out + "/inventory.json", code=64); run("compare", "--platform", plat, code=64); run("report", code=64)
    r = run("report", "--inventory", out + "/inventory.json", "--comparison", cmp_dir + "/comparison.json", "--out", os.path.join(OUT, "cli-rep"))
    assert os.path.isfile(os.path.join(OUT, "cli-rep", "report.md"))
    # a tampered inventory fails validation
    inv = json.load(open(out + "/inventory.json")); inv["references"]["exact_urls"][0].pop("refs"); json.dump(inv, open(out + "/bad.json", "w"))
    assert not run("validate", "--inventory", out + "/bad.json", code=70)["ok"]


def _jar():
    j = sorted(glob.glob("/home/kali/Android/Sdk/platforms/android-*/android.jar"))
    assert j, "NOT RUN: no android.jar found for aapt2 link (an Android SDK platform is needed to build the shortened-resource APK)"
    return j[-1]


def build_link_apk(dirname, shorten=True):
    """A small APK built with aapt2 (compile, link, and optimize --shorten-resource-paths): a network-security config reached through a manifest reference, strings in the default and a German configuration, uses-library and application flags."""
    d = os.path.join(OUT, dirname); os.makedirs(os.path.join(d, "src", "res", "xml")); os.makedirs(os.path.join(d, "src", "res", "values")); os.makedirs(os.path.join(d, "src", "res", "values-de")); os.makedirs(os.path.join(d, "src", "res", "values-en-rGB"))
    src = os.path.join(d, "src")
    open(os.path.join(src, "AndroidManifest.xml"), "w").write('<?xml version="1.0" encoding="utf-8"?>\n<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.sample.linktest"><uses-permission android:name="android.permission.INTERNET"/>'
                                                              '<application android:label="@string/app_name" android:networkSecurityConfig="@xml/nsc" android:extractNativeLibs="false"><uses-library android:name="org.apache.http.legacy" android:required="false"/>'
                                                              '<activity android:name=".Main" android:exported="true"/></application></manifest>')
    open(os.path.join(src, "res", "xml", "nsc.xml"), "w").write('<?xml version="1.0" encoding="utf-8"?><network-security-config><base-config cleartextTrafficPermitted="false"/><domain-config cleartextTrafficPermitted="true"><domain includeSubdomains="false">sample.invalid</domain></domain-config></network-security-config>')
    open(os.path.join(src, "res", "values", "strings.xml"), "w").write('<resources><string name="app_name">Sample</string><string name="my_api_key">KEYVALUEDEFAULT123</string><string name="help_url">https://help.example.invalid/en</string></resources>')
    open(os.path.join(src, "res", "values-de", "strings.xml"), "w").write('<resources><string name="help_url">https://hilfe.example.invalid/de?lang=de</string><string name="my_api_key">KEYVALUEGERMAN4567</string></resources>')
    open(os.path.join(src, "res", "values-en-rGB", "strings.xml"), "w").write('<resources><string name="app_name">Sample</string></resources>')                       # same text as the default: not a new observation
    for cmd in (["aapt2", "compile", "--dir", os.path.join(src, "res"), "-o", os.path.join(d, "compiled.zip")],
                ["aapt2", "link", "-o", os.path.join(d, "linked.apk"), "--manifest", os.path.join(src, "AndroidManifest.xml"), "-I", _jar(), os.path.join(d, "compiled.zip")]):
        r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]
    apkdir = os.path.join(d, "apk"); os.makedirs(apkdir)
    if shorten:
        r = subprocess.run(["aapt2", "optimize", "-o", os.path.join(apkdir, "base.apk"), "--shorten-resource-paths", os.path.join(d, "linked.apk")], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]
    else:
        shutil.copy(os.path.join(d, "linked.apk"), os.path.join(apkdir, "base.apk"))
    return apkdir


def t_resource_table_alternate_configs_and_shortened_paths():
    apkdir = build_link_apk("linkapk")
    names = zipfile.ZipFile(os.path.join(apkdir, "base.apk")).namelist()
    assert not any(n.startswith("res/xml") for n in names) and any(re.fullmatch(r"res/[A-Za-z0-9_\-]{1,3}\.xml", n) for n in names), names          # the paths really are shortened
    sc = SC.scan_dir(apkdir, SDK, {"dex_workers": 1}, False)
    inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "link", "created": "t"}, None)
    n = inv["network_security_config"]
    assert inv["identity"]["package"] == "org.sample.linktest" and inv["identity"]["version_code"] is None, "a manifest without versionCode or versionName is still analysed"
    assert len(n) == 1 and n[0]["resource_name"] == "nsc" and not n[0]["entry"].startswith("res/xml") and n[0]["domain_configs"][0]["domains"][0]["domain"] == "sample.invalid" and n[0]["domain_configs"][0]["cleartext_permitted"] is True
    assert inv["network_security_reference"]["state"] == "resolved_and_decoded" and inv["network_security_reference"]["resource"] == "xml/nsc" and inv["network_security_reference"]["decoded_entries"] == [n[0]["entry"]]
    assert [x["name"] for x in inv["resources"]["xml_resources"]] == ["nsc"] and inv["resources"]["xml_resources"][0]["decoded"] is True
    m = inv["manifest"]
    assert m["uses_libraries"] == [{"name": "org.apache.http.legacy", "required": False}] and m["application_flags_extra"]["extractNativeLibs"] is False and "networkSecurityConfig" in m["application_flags_extra"]
    r = inv["references"]
    urls = {(u["host"], u["path"]): u for u in r["exact_urls"]}
    assert ("help.example.invalid", "/en") in urls and ("hilfe.example.invalid", "/de") in urls, "a URL that exists only in an alternate configuration is found"
    de = urls[("hilfe.example.invalid", "/de")]
    assert de["query_names"] == ["lang"] and de["refs"][0]["locator"] == "string/help_url@de" and urls[("help.example.invalid", "/en")]["refs"][0]["locator"] == "string/help_url"
    keys = {(k["name"], k["config"]): k for k in r["config_keys"]}
    assert ("my_api_key", "default") in keys and ("my_api_key", "de") in keys and ("app_name", "en-rGB") not in keys
    per = inv["resources"]["per_apk"]["base.apk"]
    assert per["configs_with_string_values"] == 3 and per["config_values_scanned"] == "all configurations" and per["string_values_total"] == 6       # default 3, de 2, en-rGB 1
    blob = text_of(inv) + S.render_report(inv)
    assert "KEYVALUEGERMAN4567" not in blob and "KEYVALUEDEFAULT123" not in blob
    assert any("counted but not decoded" in l for l in inv["limitations"]) or inv["resources"]["value_types_counted_not_decoded"] is not None
    res = SC.resolve_refs(apkdir, S.all_refs(inv), SDK)
    assert all(x["resolved"] for x in res) and any(x["locator"] == "string/help_url@de" for x in S.all_refs(inv)), "references to alternate-configuration values resolve"
    bad = dict(de["refs"][0], digest="9" * 16)
    assert SC.resolve_refs(apkdir, [bad], SDK)[0]["resolved"] is False


def t_bundle_formats_and_binary_assets():
    elf = lambda extra: b"\x7fELF" + b"\x00" * 60 + extra
    entries = {
        "lib/arm64-v8a/libflutter.so": elf(b"\x00https://engine.example.invalid/docs/page\x00/buildbot/src/android/ndk/external/libcxx/../../x/abort.cpp\x00{vtable}wuffs_base__image_decoder\x00"),
        "lib/arm64-v8a/libapp.so": elf(b"\x00https://api.app.example.invalid/api/courses\x00/api/lessons/{id}/files\x00"),
        "assets/flutter_assets/assets/lang/en.json": '{"help": "https://help.app.example.invalid/faq"}',
        "assets/flutter_assets/NOTICES.Z": b"\x78\x9c" + b"https://license.example.invalid/terms" + b"\x00" * 16,
        "assets/flutter_assets/fonts/Icons.otf": b"\x00\x01\x00\x00 https://font.example.invalid/x ",
        "assets/blob.dat": b"\x01\x02\x03\x00 https://binary.example.invalid/in/blob \x00" + b"\x05" * 64,
        "assets/big.txt": ("filler line\n" * 250000 + "see https://large.example.invalid/ok\n"),
    }
    d, _ = build_apk("flutterlike", extra_dex=False, with_assets=False, with_native=False, with_version_files=False, extra_entries=entries)
    sc = SC.scan_dir(d, SDK, {"dex_workers": 1}, False)
    inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "fl", "created": "t"}, S.load_signatures(SIGS))
    b = inv["bundles"]
    assert [x["format"] for x in b] == ["flutter"] and b[0]["app_code_files"] == ["lib/arm64-v8a/libapp.so"] and b[0]["engine_files"] == ["lib/arm64-v8a/libflutter.so"] and b[0]["assets_dir"] == "assets/flutter_assets/"
    assert b[0]["scan_status_by_file"] == {"lib/arm64-v8a/libflutter.so": "ok", "lib/arm64-v8a/libapp.so": "ok"} and b[0]["assets_by_scan_status"] == {"binary_strings_scanned": 1, "media_not_scanned": 1, "ok": 1}, b[0]
    assert "not decoded" in b[0]["supported_extraction"] and "string-scanned only" in b[0]["supported_extraction"] and any("bundle format flutter detected" in l for l in inv["limitations"]) and inv["counts"]["bundles"] == ["flutter"]
    urls = {(u["host"]): u for u in inv["references"]["exact_urls"]}
    assert urls["api.app.example.invalid"]["by_source"] == {"native:libapp.so": 1} and urls["engine.example.invalid"]["by_source"] == {"native:libflutter.so": 1} and urls["help.app.example.invalid"]["by_source"] == {"asset:en.json": 1}
    assert urls["license.example.invalid"]["by_source"] == {"binary_asset:NOTICES.Z": 1} and urls["binary.example.invalid"]["by_source"] == {"binary_asset:blob.dat": 1}, "binary assets are string-scanned"
    assert "font.example.invalid" not in urls and urls["large.example.invalid"]["by_source"] == {"asset:big.txt": 1}, "media is not scanned; a text asset over 2 MB is scanned (limit 20 MB)"
    nat = lambda lst: [e for e in lst if any(k.startswith("native:") for k in e["by_source"])]
    assert [p["pattern"] for p in nat(inv["references"]["inferred_endpoint_patterns"])] == ["/api/lessons/{id}/files"] and nat(inv["references"]["exact_path_strings"]) == [], "build paths and C++ names in native libraries are not endpoints"
    assert inv["references"]["entries_by_source_class"]["exact_urls"]["native"] == 2
    rep = S.render_report(inv)
    assert "Bundle and framework formats" in rep and "**flutter**" in rep and "exact URL strings found in native" in rep
    res = SC.resolve_refs(d, S.all_refs(inv), SDK)
    assert all(x["resolved"] for x in res), [(r["kind"], r["locator"]) for r, x in zip(S.all_refs(inv), res) if not x["resolved"]]
    # Hermes bytecode versus plain JavaScript, and an APK with no known format
    dh, _ = build_apk("hermes", extra_dex=False, with_assets=False, with_native=False, with_version_files=False, extra_entries={"assets/index.android.bundle": bytes.fromhex("c61fbc03c103191f") + b"\x00" * 40 + b" https://js.example.invalid/ep ", "lib/arm64-v8a/libhermes.so": elf(b"")})
    ih = S.build_inventory(json.loads(json.dumps(SC.scan_dir(dh, SDK, {"dex_workers": 1}, False))), {"label": "h", "created": "t"}, None)
    assert [x["format"] for x in ih["bundles"]] == ["react_native_hermes"] and ih["bundles"][0]["magic_bytes"] == "c61fbc03c103191f" and "not disassembled" in ih["bundles"][0]["supported_extraction"]
    dj, _ = build_apk("rnjs", extra_dex=False, with_assets=False, with_native=False, with_version_files=False, extra_entries={"assets/index.android.bundle": "var a=1; fetch('https://js.example.invalid/ep');"})
    assert [x["format"] for x in S.build_inventory(json.loads(json.dumps(SC.scan_dir(dj, SDK, {"dex_workers": 1}, False))), {"label": "j", "created": "t"}, None)["bundles"]] == ["react_native_javascript"]
    none = S.build_inventory(json.loads(json.dumps(SC.scan_dir(build_apk("nobundle", extra_dex=False)[0], SDK, {"dex_workers": 1}, False))), {"label": "n", "created": "t"}, None)
    assert none["bundles"] == [] and "untested" in S.render_report(none), "an absent format is not claimed as tested"


def t_root_version_files_and_library_evidence():
    entries = {"firebase-auth.properties": "version=21.0.1\nclient=firebase-auth\n", "play-services-base.properties": "version=18.0.1\nclient=play-services-base\n", "odd.properties": "text=nothing here\n", "kotlin-tooling-metadata.json": "{}"}
    d, _ = build_apk("rootprops", extra_dex=False, with_assets=False, with_native=False, extra_entries=entries)
    sc = SC.scan_dir(d, SDK, {"dex_workers": 1}, False)
    inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "rp", "created": "t"}, S.load_signatures(SIGS))
    libs = {l["name"]: l for l in inv["libraries"]["identified"]}
    fa = next(l for l in inv["libraries"]["identified"] if l["name"].startswith("Firebase Auth"))
    assert fa["confidence"] == "version_file_only" and fa["evidence"][0]["files"][0] == {"entry": "firebase-auth.properties", "version": "21.0.1", "apk": "base.apk"}
    unv = {v["id"]: v for v in inv["libraries"]["unmatched_version_files"]}
    assert unv["odd"]["version"] is None and unv["odd"]["location"] == "archive_root" and "kotlin-tooling-metadata" not in unv


def t_network_attribution_separation():
    d, sc, inv = inventory()
    sha = inv["identity"]["base_apk_sha256"]
    hosts = {"api.example.invalid": {"events": 2, "attribution": {"verified": 2}}, "files.example.invalid": {"events": 1, "attribution": {"unknown": 1}}, "clientservices.googleapis.com": {"events": 1, "attribution": {"unknown": 1}},
             "timing.example.invalid": {"events": 1, "attribution": {"inferred": 1}}, "www.google.com": {"events": 1, "attribution": {"verified": 1}}, "elsewhere.example.invalid": {"events": 1, "attribution": {}}}
    eps = [{"host": "api.example.invalid", "method": "GET", "path": "/internal/report", "attribution": {"verified": 2}}, {"host": "clientservices.googleapis.com", "method": "GET", "path": "/chrome-variations/seed", "attribution": {"unknown": 1}},
           {"host": "files.example.invalid", "method": "GET", "path": "/x/y", "attribution": {"unknown": 1}}]
    pol = ["^clientservices\\.googleapis\\.com$", "^www\\.google\\.com$"]
    c = S.compare(inv, {"platform": _plat(sha), "network": {"hosts": hosts, "endpoints": eps, "source": "a network record"}, "background_patterns": pol})
    sec = c["sections"]["runtime_network_not_attributed"]
    assert sec["target_attributed"] == ["api.example.invalid", "www.google.com"], "an observation attributed to the app stays attributed even when its host matches a background pattern"
    assert sec["target_inferred_by_timing_only"] == ["timing.example.invalid"] and sec["unattributed"] == ["elsewhere.example.invalid", "files.example.invalid"] and sec["known_background"] == ["clientservices.googleapis.com"]
    items = {i["item"]: i for i in c["sections"]["hosts_vs_runtime_network"]["items"]}
    assert items["api.example.invalid"]["state"] == "static_and_runtime" and items["files.example.invalid"]["state"] == "static_only" and items["files.example.invalid"]["seen_unattributed_in_runtime"] is True
    assert "clientservices.googleapis.com" not in items and "elsewhere.example.invalid" not in items and "timing.example.invalid" in items and items["timing.example.invalid"]["state"] == "runtime_only", "unattributed and background hosts are never runtime_only"
    paths = {i["item"]: i["state"] for i in c["sections"]["paths_vs_runtime_endpoints"]["items"]}
    assert paths["/internal/report"] == "static_and_runtime" and "/chrome-variations/seed" not in paths and "/x/y" not in paths and c["sections"]["runtime_network_not_attributed"]["endpoints_not_attributed"] == 2
    # without the policy the Chrome host is merely unattributed; it is still not a runtime_only reference
    c2 = S.compare(inv, {"platform": _plat(sha), "network": {"hosts": hosts, "endpoints": eps, "source": "x"}})
    assert "clientservices.googleapis.com" in c2["sections"]["runtime_network_not_attributed"]["unattributed"] and "clientservices.googleapis.com" not in {i["item"] for i in c2["sections"]["hosts_vs_runtime_network"]["items"]}
    assert not S.validate_comparison(c) and "rep" in S.render_report(inv, c).lower() and "known background" in S.render_report(inv, c)
    bgp = json.load(open(os.path.join(ROOT, "setup", "policies", "network-background-hosts.generic.json")))
    assert bgp["background_host_patterns"] and not any(b in text_of(bgp).lower() for b in ("nowinandroid", "crewhub", "netlab", "noorethiopia", "injured"))
    # the CLI loads the policy
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    inv_p = os.path.join(OUT, "inv-net.json"); json.dump(inv, open(inv_p, "w")); plat_p = os.path.join(OUT, "plat-net.json"); json.dump(_plat(sha), open(plat_p, "w"))
    nd = os.path.join(OUT, "netrec"); os.makedirs(nd + "/network")
    json.dump({"id": "n1", "package": "me.fixture.netlab", "summary": {"destinations": {f"{h}:443": {"events": v["events"], "methods": ["GET"]} for h, v in hosts.items()}}}, open(nd + "/network/network.json", "w"))
    json.dump({"endpoints": [dict(e, kind="observed", path_pattern=e["path"]) for e in eps]}, open(nd + "/network/api-inventory.json", "w"))
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "static", "compare", "--inventory", inv_p, "--platform", plat_p, "--network", nd, "--background-policy", os.path.join(ROOT, "setup", "policies", "network-background-hosts.generic.json")], capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stdout[-300:] + r.stderr[-300:]


TESTS = [("F1 identity, hashes, split coverage; two bases, empty directory, not a zip and a truncated zip are reported", t_identity_hashes_and_coverage),
         ("F2 manifest components, permissions, intent filters, network-security config and meta-data: parity with the Phase 6 parser, resolvable references, masked values", t_manifest_components_and_refs),
         ("F3 DEX strings: exact URLs, path strings, inferred patterns and heuristic candidates are kept apart; queries, user information and fragments dropped; independent dexdump agreement", t_dex_strings_classification_and_independent_check),
         ("F4a string classifier rules: word-like path segments, OS and build paths, templates, schemes", t_classifier_rules),
         ("F4 malformed and unreadable DEX files are reported explicitly and do not stop the scan", t_malformed_and_unsupported_dex),
         ("F5 resources, assets and native strings; no secret value in any output; the validator catches a leak", t_resources_assets_native_and_masking),
         ("F6 libraries: prefix-only candidates, corroborated evidence, version files, never 'verified'; signature file validation", t_libraries_are_evidence_not_proof),
         ("F7 source references resolve against the APK; wrong digests, locators, entries, files and kinds do not, with content-free reasons", t_source_references_resolve),
         ("F8 comparison: identity gate (verified, qualified, different build, package mismatch, unknown), split coverage, states, never 'unused'", t_comparison_identity_and_states),
         ("F9 reports, outputs, integrity hashes, counts-only summary", t_reports_outputs_and_integrity),
         ("F10 application independence, no network access, the APK directory is never written", t_application_independence),
         ("F11 the offline CLI end to end with exit codes (sampled and complete reference checks)", t_cli_end_to_end),
         ("F12 resource table: alternate configurations, shortened resource paths, manifest-referenced network-security config, uses-library and application flags", t_resource_table_alternate_configs_and_shortened_paths),
         ("F13 bundle formats (Flutter, Hermes, JavaScript, none), binary and large text assets, native string noise filtering, per-source grouping", t_bundle_formats_and_binary_assets),
         ("F14 archive-root version files and library evidence", t_root_version_files_and_library_evidence),
         ("F15 network attribution: target-attributed, timing-only, unattributed and known background are kept apart; never runtime_only", t_network_attribution_separation)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
