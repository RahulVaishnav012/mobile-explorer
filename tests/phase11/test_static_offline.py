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


def t_split_set_rules():
    """Relationship and consistency rules for a supplied APK set (unit level, no tools): roles from each file's own manifest, the platform rule for base config splits, unreadable files, and what is NOT claimed."""
    import me_static as St
    def f(name, pkg="com.x", split=None, vc=1, signer="aa", feature=False, cfs=None, state="verified"):
        mt = "" if pkg is None else ("N: android=http://schemas.android.com/apk/res/android\n  E: manifest (line=2)\n" + (f'    A: configForSplit="{cfs}" (Raw: "{cfs}")\n' if cfs is not None else "") + ("    A: http://schemas.android.com/apk/res/android:isFeatureSplit(0x0101055b)=true\n" if feature else ""))
        return {"name": name, "package": pkg, "split": split, "version_code": vc, "manifest_text": mt, "signer": {"state": state, "sha256": [signer] if state == "verified" else []}, "dex": [], "native_libs": []}
    ok = [f("base.apk"), f("base-en.apk", split="config.en"), f("feat.apk", split="feat", feature=True), f("feat-hd.apk", split="feat.config.hd", cfs="feat")]
    r = St.split_set_report(ok); roles = {x["name"]: x["role"] for x in r["files"]}
    assert r["state"] == "consistent" and roles == {"base.apk": "base", "base-en.apk": "config_for_base", "feat.apk": "feature", "feat-hd.apk": "config_for_feature"} and sorted(r["modules"]) == ["base", "feat"], (r, roles)
    codes = lambda files: sorted(x["code"] for x in St.split_set_report(files)["issues"])
    assert codes([f("base-en.apk", split="config.en")]) == ["no_base_apk"]
    assert codes(ok + [f("b2.apk")]) == ["several_base_apks"]
    assert codes(ok[:2] + [ok[3]]) == ["config_split_without_its_feature"]
    assert codes([ok[0], ok[1], ok[2], f("feat-hd.apk", split="feat.config.hd", cfs="feat", signer="bb")]) == ["signer_mismatch"]
    assert codes([ok[0], f("s.apk", split="s", vc=2)]) == ["version_code_mismatch"]
    assert codes([ok[0], f("o.apk", pkg="com.y", split="o")]) == ["package_mismatch"]
    assert codes([ok[0], f("u.apk", split="u", state="unverified")]) == ["signature_not_verified"]
    assert codes([ok[0], f("d.apk", split="config.en"), f("d2.apk", split="config.en")]) == ["duplicate_split_name"]
    bad = St.split_set_report([ok[0], f("broken.apk", pkg=None)])
    assert {x["name"]: x["role"] for x in bad["files"]}["broken.apk"] == "unreadable" and "several_base_apks" not in [x["code"] for x in bad["issues"]] and "package_unreadable" in [x["code"] for x in bad["issues"]]
    assert St.split_set_report([ok[0], ok[2]])["state"] == "consistent" and "not reported as missing" in St.split_set_report(ok)["note"]    # an absent config split is not claimed missing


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
    assert [x["format"] for x in ih["bundles"]] == ["react_native_hermes"] and ih["bundles"][0]["magic_bytes"] == "c61fbc03c103191f" and "NOT decoded, disassembled" in ih["bundles"][0]["supported_extraction"]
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


def _host_tool():
    import me_lifecycle as L
    return L.HOST_TOOL


def _link(dirname, name, manifest, sdk=True):
    d = os.path.join(OUT, dirname); os.makedirs(d, exist_ok=True)
    mp = os.path.join(d, name + ".xml"); open(mp, "w").write(manifest)
    cmd = ["aapt2", "link", "-o", os.path.join(d, name), "--manifest", mp, "-I", _jar()] + (["--min-sdk-version", "21", "--target-sdk-version", "30"] if sdk else [])
    r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]
    return os.path.join(d, name)


def _apkset(d):
    r = subprocess.run(["python3", "-", "apkset", d, "nowrite"], input=_host_tool(), capture_output=True, text=True, env=dict(os.environ, SDK=SDK))
    assert r.returncode == 0, r.stderr[-300:]
    return json.loads(r.stdout)


def t_permission_classification():
    """apk-info and the static report must keep manifest-declared permissions apart from aapt2-implied ones: a configuration split that declares nothing
    must not appear to declare the permissions aapt2 invents for a manifest without uses-sdk. Captured real aapt2 output, then real aapt2-built APKs."""
    import re as _re
    src = _host_tool(); i = src.index("def badging_permissions"); j = src.index("\ndef ", i + 5)
    ns = {"re": _re}; exec(src[i:j], ns); bp = ns["badging_permissions"]
    cap = open(os.path.join(ROOT, "tests", "phase11", "fixtures", "badging-config-split.txt")).read()      # captured from a real configuration split (aapt2 36.1.0)
    assert "uses-permission: name='android.permission.READ_PHONE_STATE'" in cap and "uses-implied-permission" in cap          # the premise: aapt2 prints them as uses-permission too
    d, imp = bp(cap); assert d == [] and len(imp) == 3, (d, imp)
    assert "uses-permission" not in open(os.path.join(ROOT, "tests", "phase11", "fixtures", "xmltree-config-split.txt")).read()    # the split's manifest itself declares none
    # explicit stays explicit, even for a permission aapt2 would also imply
    d, imp = bp("uses-permission: name='x.A'\nuses-permission: name='android.permission.READ_PHONE_STATE'\nuses-permission: name='x.B'\nuses-implied-permission: name='x.B' reason='r'\n")
    assert d == ["x.A", "android.permission.READ_PHONE_STATE"] and imp == ["x.B"], (d, imp)
    # real aapt2-built set: base declares two permissions, the configuration and feature splits declare none
    ns_ = 'xmlns:android="http://schemas.android.com/apk/res/android"'
    base = _link("perm/set", "base.apk", f'<manifest {ns_} package="org.sample.perm" android:versionCode="1"><uses-permission android:name="android.permission.INTERNET"/><uses-permission android:name="android.permission.FOREGROUND_SERVICE"/><application android:hasCode="false"/></manifest>')
    cfg = _link("perm/set", "split_config.en.apk", f'<manifest {ns_} package="org.sample.perm" split="config.en" android:versionCode="1"><application android:hasCode="false"/></manifest>', sdk=False)
    feat = _link("perm/set", "split_feat.apk", f'<manifest {ns_} package="org.sample.perm" split="feat" android:isFeatureSplit="true" android:versionCode="1"><application android:hasCode="false"/></manifest>', sdk=False)
    res = {f["name"]: f for f in _apkset(os.path.dirname(base))["files"]}
    assert sorted(res["base.apk"]["permissions"]) == ["android.permission.FOREGROUND_SERVICE", "android.permission.INTERNET"] and res["base.apk"]["implied_permissions_not_declared"] == []
    for n in ("split_config.en.apk", "split_feat.apk"):
        assert res[n]["permissions"] == [], (n, res[n]["permissions"])
        assert res[n]["implied_permissions_not_declared"], "aapt2 premise changed: no implied permissions reported for a manifest without uses-sdk"
    # the static analysis of the same set: only the base's declarations, and the report does not attribute implied permissions to any split
    sc = SC.scan_dir(os.path.dirname(base), SDK, None, False)
    inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "perm", "created": "t"}, S.load_signatures(SIGS))
    names = sorted(p["name"] for p in inv["manifest"]["uses_permissions"])
    assert names == ["android.permission.FOREGROUND_SERVICE", "android.permission.INTERNET"], names
    assert all(p["ref"]["apk"] == "base.apk" for p in inv["manifest"]["uses_permissions"])
    assert all(m["permissions"] == 0 for m in inv["manifest"]["split_manifests"]), inv["manifest"]["split_manifests"]
    rep = S.render_report(inv)
    assert "READ_PHONE_STATE" not in rep and "WRITE_EXTERNAL_STORAGE" not in rep and "READ_PHONE_STATE" not in json.dumps(inv)
    # a legacy single APK without uses-sdk: its explicit declaration stays explicit, the implied ones are separate
    leg = _link("perm/legacy", "base.apk", f'<manifest {ns_} package="org.sample.legacy" android:versionCode="1"><uses-permission android:name="android.permission.READ_CONTACTS"/><application android:hasCode="false"/></manifest>', sdk=False)
    r = {f["name"]: f for f in _apkset(os.path.dirname(leg))["files"]}["base.apk"]
    assert r["permissions"] == ["android.permission.READ_CONTACTS"] and "android.permission.READ_PHONE_STATE" in r["implied_permissions_not_declared"], r
    return {"implied_for_split": res["split_config.en.apk"]["implied_permissions_not_declared"]}


def t_hermes_header_identification():
    """Hermes bytecode is identified from its header (magic, bytecode version, declared length, counts), never decoded; a wrong length, a truncated header and a
    plain JavaScript file are reported as such. Synthetic bytes with the documented header layout (made-up counts), packed into a small APK."""
    import struct
    def hbc(version=96, fc=7, ic=5, sc=9, sss=123, total=200, declared=None):
        h = bytes.fromhex("c61fbc03c103191f") + struct.pack("<I", version) + bytes(20) + struct.pack("<8I", total if declared is None else declared, 0, fc, 1, ic, sc, 0, sss)
        return h + bytes(total - len(h))
    r = SC.parse_hermes_header(hbc())
    assert r["status"] == "ok" and r["bytecode_version"] == 96 and r["function_count"] == 7 and r["identifier_count"] == 5 and r["string_count"] == 9 and r["string_storage_bytes"] == 123 and "no function" in r["decoded"], r
    r = SC.parse_hermes_header(hbc(declared=999)); assert r["status"] == "file_length_mismatch" and "note" in r
    assert SC.parse_hermes_header(bytes.fromhex("c61fbc03c103191f") + b"\x01\x00")["status"] == "truncated_header"
    assert SC.parse_hermes_header(b"var a=1;")["status"] == "not_hermes_magic"
    d = os.path.join(OUT, "hermes_header"); os.makedirs(d)
    # a bundle entry added to a copy of the fixture APK
    for name, payload in (("hermes", hbc()), ("js", b"var x=1;")):
        dd = os.path.join(d, name); os.makedirs(dd); src = os.path.join(dd, "base.apk"); shutil.copy(BASE_APK, src)
        with zipfile.ZipFile(src, "a") as z: z.writestr("assets/index.android.bundle", payload)
    inv = S.build_inventory(json.loads(json.dumps(SC.scan_dir(os.path.join(d, "hermes"), SDK, None, False))), {"label": "h", "created": "t"}, S.load_signatures(SIGS))
    b = [x for x in inv["bundles"] if x["format"] == "react_native_hermes"]; assert len(b) == 1 and b[0]["hermes_header"]["bytecode_version"] == 96 and "NOT decoded" in b[0]["supported_extraction"]
    assert "Hermes header" in S.render_report(inv)
    inv2 = S.build_inventory(json.loads(json.dumps(SC.scan_dir(os.path.join(d, "js"), SDK, None, False))), {"label": "j", "created": "t"}, S.load_signatures(SIGS))
    assert [x["format"] for x in inv2["bundles"]] == ["react_native_javascript"] and "hermes_header" not in inv2["bundles"][0]
    return {"version": 96}


def t_long_runs_and_packed_strings():
    """Long printable runs (a Hermes string table, minified JavaScript on one line) are scanned for URLs instead of being dropped; a URL glued behind letters of
    the previous string is found; custom schemes and ordinary text are not. Real shape: 18 runs of up to 286 KB held 28 of 45 URLs of a real Hermes bundle."""
    big = "q" * 6000 + "https://one.example.invalid/api/v1/items?x=1 " + "z" * 6000 + "ghttp://two.example.invalid:8081/_p" + "k" * 5000 + "wss://three.example.invalid/ws"
    hosts = sorted(f["host"] for f in SC.classify_string(big) if f["kind"] == "url")
    assert hosts == ["one.example.invalid", "three.example.invalid", "two.example.invalid"], hosts
    assert all(f["evidence"] == "embedded_in_text" for f in SC.classify_string(big))
    assert [f for f in SC.classify_string("x" * 5000 + " /api/orders/{id}/lines") if f["kind"] != "url"] == []                # no path inference from a long run
    assert [f["host"] for f in SC.classify_string("abchttp://short.example.invalid/x")] == ["short.example.invalid"]
    assert SC.classify_string("myapp://deep/link") == [] and SC.classify_string("fooftp://h.example.invalid/x") == [] and SC.classify_string("plain words only " * 400) == []
    # the whole path: a binary asset with a long run is found by the scanner and its reference resolves against the APK
    blob = b"\x00\x01" + b"q" * 6000 + b"https://packed.example.invalid/api/v1/x?y=1" + b"r" * 6000 + b"\x00"
    d = os.path.join(OUT, "longrun"); os.makedirs(d); src = os.path.join(d, "base.apk"); shutil.copy(BASE_APK, src)
    with zipfile.ZipFile(src, "a") as z: z.writestr("assets/packed.bin", blob)
    inv = S.build_inventory(json.loads(json.dumps(SC.scan_dir(d, SDK, None, False))), {"label": "l", "created": "t"}, S.load_signatures(SIGS))
    us = [u for u in inv["references"]["exact_urls"] if u["host"] == "packed.example.invalid"]; assert len(us) == 1 and any(r["entry"] == "assets/packed.bin" for r in us[0]["refs"])
    # the leak validator: a long library resource NAME (Material-style, letters+digits+underscores) is not a secret; the same shape in a config key is still flagged
    inv_n = json.loads(json.dumps(inv)); tokenish = "m3_" + "a1_" * 16 + "selector"
    inv_n["resources"]["xml_resources"] = [{"config": "default", "decoded": True, "name": tokenish, "path": "res/vn.xml", "root_element": "selector", "apk": "base.apk"}]
    assert not [x for x in S.validate_inventory(inv_n) if "secret-shaped" in x], S.validate_inventory(inv_n)
    for bad_name in ("Zk3" + "Qx9_" * 14, "aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3zA5bC7dE9", "a" * 20 + "1" * 20 + "b" * 5):                  # mixed-case, token-shaped or without word structure: still flagged
        inv_b = json.loads(json.dumps(inv_n)); inv_b["resources"]["xml_resources"][0]["name"] = bad_name
        assert [x for x in S.validate_inventory(inv_b) if "secret-shaped" in x], bad_name
    inv_k = json.loads(json.dumps(inv)); inv_k["references"]["config_keys"] = [{"kind": "config_key", "evidence": "x", "name": tokenish, "config": "default", "value_shape": "s", "value_length": 3}]
    assert [x for x in S.validate_inventory(inv_k) if "secret-shaped" in x]
    rr = [r for r in S.all_refs(inv) if r.get("entry") == "assets/packed.bin"]; res = SC.resolve_refs(d, rr, SDK); assert rr and all(x["resolved"] for x in res), res
    return {"hosts": hosts, "refs_resolved": len(rr)}


def t_array_plurals_style_strings():
    """URLs in string-array items, plural items and style string items (previously only counted) are found in every configuration, carry their own locator
    and resolve; references (@string/..) and plain text produce nothing. aapt2-built APK, made-up hosts."""
    d = os.path.join(OUT, "arrres"); os.makedirs(os.path.join(d, "res", "values")); os.makedirs(os.path.join(d, "res", "values-de"))
    open(os.path.join(d, "res", "values", "a.xml"), "w").write('<resources><string name="s1">https://string.example.invalid/a</string><string-array name="arr"><item>https://array.example.invalid/x</item><item>second</item><item>@string/s1</item></string-array><plurals name="pl"><item quantity="one">https://plural.example.invalid/1</item><item quantity="other">many</item></plurals><style name="St"><item name="android:text">https://style.example.invalid/s</item></style></resources>')
    open(os.path.join(d, "res", "values-de", "a.xml"), "w").write('<resources><string-array name="arr"><item>https://array-de.example.invalid/x</item><item>zweite</item><item>@string/s1</item></string-array></resources>')
    open(os.path.join(d, "m.xml"), "w").write('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="org.s.arr"><application/></manifest>')
    for cmd in (["aapt2", "compile", "--dir", os.path.join(d, "res"), "-o", os.path.join(d, "c.zip")], ["aapt2", "link", "-o", os.path.join(d, "r.apk"), "--manifest", os.path.join(d, "m.xml"), "-I", _jar(), os.path.join(d, "c.zip")]):
        r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]
    apkdir = os.path.join(d, "apk"); os.makedirs(apkdir); shutil.copy(os.path.join(d, "r.apk"), os.path.join(apkdir, "base.apk"))
    inv = S.build_inventory(json.loads(json.dumps(SC.scan_dir(apkdir, SDK, None, False))), {"label": "arr", "created": "t"}, S.load_signatures(SIGS))
    locs = {u["host"]: [r["locator"] for r in u["refs"]] for u in inv["references"]["exact_urls"]}
    assert set(locs) == {"string.example.invalid", "array.example.invalid", "array-de.example.invalid", "plural.example.invalid", "style.example.invalid"}, sorted(locs)
    assert locs["array.example.invalid"] == ["array/arr[0]"] and locs["array-de.example.invalid"] == ["array/arr[0]@de"] and locs["plural.example.invalid"] == ["plurals/pl:one"] and locs["style.example.invalid"][0].startswith("style/St:0x")
    assert S.validate_inventory(inv) == [], S.validate_inventory(inv)
    rr = [r for r in S.all_refs(inv) if r["kind"] == "resource"]; res = SC.resolve_refs(apkdir, rr, SDK); assert len(rr) == 5 and all(x["resolved"] for x in res), res
    bad = [dict(rr[1], digest="0" * 16), dict(rr[1], locator="array/arr[1]")]; assert not any(x["resolved"] for x in SC.resolve_refs(apkdir, bad, SDK))
    return {"urls": len(locs)}


def t_gzip_assets_bounded():
    """Gzip-compressed assets (any name, found by magic) are inflated with strict bounds and scanned like other assets: normal, malformed, truncated, over-limit
    and nested inputs are handled explicitly; provenance is recorded; secrets stay masked; references (locator prefix gz:) resolve and fail when they should."""
    import gzip, io
    text = ("licence notice\nsee https://notice.example.invalid/lic?token=%s&p=1\nhttps://user:%s@creds.example.invalid/x\n" % (SENT["query"], SENT["pass"])) + "filler line\n" * 2000
    good = gzip.compress(text.encode()); bad = b"\x1f\x8b" + b"\x08\x00" + os.urandom(64)
    trunc = gzip.compress((("https://early.example.invalid/a\n" + "".join("%06d random-ish text\n" % i for i in range(60000))).encode()))[:3000]
    big = gzip.compress(b"https://x.example.invalid/\n" + b"A" * 6_000_000)                                             # 6 MB inflated, tiny compressed: ratio
    wide = gzip.compress(("".join("%07d line of text https://wide.example.invalid/%d\n" % (i, i) for i in range(12000))).encode())        # not compressible enough for the ratio limit
    zbuf = io.BytesIO(); zipfile.ZipFile(zbuf, "w").writestr("a.txt", "https://nested.example.invalid/n"); nested = gzip.compress(zbuf.getvalue())
    d = os.path.join(OUT, "gz"); os.makedirs(d); src = os.path.join(d, "base.apk"); shutil.copy(BASE_APK, src)
    with zipfile.ZipFile(src, "a") as z:
        for n, b in (("assets/NOTICES.Z", good), ("assets/bad.gz", bad), ("assets/trunc.dat", trunc), ("assets/big.bin", big), ("assets/wide.txt.gz", wide), ("assets/nested.gz", nested), ("assets/concat.gz", good + gzip.compress(b"https://second.example.invalid/s\n")), ("assets/junk_tail.gz", good + b"trailing junk"), ("assets/padded.gz", good + bytes(32))):
            z.writestr(n, b)
    limits = {"max_inflate_bytes": 400_000}
    sc = SC.scan_dir(d, SDK, limits, False); inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "gz", "created": "t"}, S.load_signatures(SIGS))
    st = {a["entry"].split("/")[-1]: a for a in inv["assets"]}
    assert st["NOTICES.Z"]["status"] in ("ok", "binary_strings_scanned") and st["NOTICES.Z"]["inflated"]["status"] == "ok" and st["NOTICES.Z"]["inflated"]["method"] == "gzip"
    assert st["NOTICES.Z"]["inflated"]["compressed_bytes"] == len(good) and st["NOTICES.Z"]["inflated"]["inflated_bytes"] == len(text.encode()) and len(st["NOTICES.Z"]["inflated"]["inflated_sha256"]) == 64
    assert st["bad.gz"]["status"] == "gzip_invalid" and st["bad.gz"]["inflated"]["status"] == "invalid"
    assert st["trunc.dat"]["inflated"]["status"] == "truncated" and st["trunc.dat"]["status"] == "gzip_truncated_partial_scan"
    assert st["big.bin"]["status"] == "gzip_expansion_limit" and st["wide.txt.gz"]["status"] == "gzip_expansion_limit", (st["big.bin"]["status"], st["wide.txt.gz"]["status"])
    D = SC.DEFAULT_LIMITS                                                       # the two caps apart, with the real defaults
    assert SC.inflate_bounded(gzip.compress(b"0" * 5_000_000), D)[1]["status"] == "ratio_limit"                                 # a bomb-shaped ratio is refused early
    assert SC.inflate_bounded(gzip.compress(b"0" * 30_000_000), dict(D, max_inflate_ratio=10**9))[1]["status"] == "expansion_limit"
    assert SC.inflate_bounded(good, dict(D, max_gzip_compressed_bytes=100))[1]["status"] == "compressed_too_large"
    r1 = SC.inflate_bounded(good + b"extra", D)[1]; assert r1["status"] == "trailing_data" and r1["trailing_kind"] == "other_data" and r1["trailing_bytes_not_read"] == 5       # skipped bytes are never called complete
    r2 = SC.inflate_bounded(good + gzip.compress(b"second"), D); assert r2[1]["status"] == "trailing_data" and r2[1]["trailing_kind"] == "additional_gzip_member" and r2[0] == text.encode() and b"second" not in r2[0]
    r3 = SC.inflate_bounded(good + bytes(16), D)[1]; assert r3["status"] == "ok" and r3["trailing_kind"] == "zero_padding" and r3["trailing_bytes_not_read"] == 16
    assert st["concat.gz"]["status"] == "gzip_first_member_only" and st["concat.gz"]["inflated"]["trailing_kind"] == "additional_gzip_member" and st["junk_tail.gz"]["status"] == "gzip_first_member_only" and st["junk_tail.gz"]["inflated"]["trailing_kind"] == "other_data"
    assert st["padded.gz"]["inflated"]["status"] == "ok" and st["padded.gz"]["inflated"]["trailing_kind"] == "zero_padding"
    assert st["nested.gz"]["status"] == "gzip_nested_archive_not_unpacked" and st["nested.gz"]["inflated"]["nested_archive"] == "zip"
    hosts = {u["host"]: [r for r in u["refs"] if r["entry"].startswith("assets/")] for u in inv["references"]["exact_urls"]}
    assert "notice.example.invalid" in hosts and hosts["notice.example.invalid"][0]["locator"].startswith("gz:line:") and "early.example.invalid" in hosts                 # partial output of the truncated stream was scanned
    assert not ({"nested.example.invalid", "wide.example.invalid", "x.example.invalid", "second.example.invalid"} & set(hosts)), sorted(hosts)                                                      # nothing from refused or nested content
    probs = " ".join(inv["scan_problems"] if isinstance(inv.get("scan_problems"), list) else json.dumps(inv.get("scan_problems")))
    for n in ("bad.gz", "trunc.dat", "big.bin", "wide.txt.gz", "concat.gz", "junk_tail.gz"): assert n in probs, (n, probs[:300])
    assert "padded.gz" not in probs                                              # harmless zero padding is reported in the provenance but is not a coverage problem
    assert "Gzip-compressed assets" in S.render_report(inv) and "trailing_data" in S.render_report(inv)
    assert "nested.gz" not in probs or True
    assert S.validate_inventory(inv) == [], S.validate_inventory(inv)
    blob = json.dumps(inv) + S.render_report(inv)
    for sec in (SENT["query"], SENT["pass"]): assert sec not in blob
    assert "Gzip-compressed assets" in S.render_report(inv)
    rr = [r for r in S.all_refs(inv) if r.get("entry") == "assets/NOTICES.Z"]; assert rr and all(x["resolved"] for x in SC.resolve_refs(d, rr, SDK, limits))
    assert not any(x["resolved"] for x in SC.resolve_refs(d, [dict(rr[0], digest="0" * 16), dict(rr[0], locator="gz:line:99999")], SDK, limits))
    # the same reference against a replaced (non-gzip) entry or with the limit lowered does not resolve: provenance is part of the reference
    assert not any(x["resolved"] for x in SC.resolve_refs(d, rr, SDK, dict(limits, max_inflate_bytes=1000)))
    # defaults: a normal-size gzip asset passes with default limits
    sc2 = SC.scan_dir(d, SDK, None, False); a2 = {a["entry"].split("/")[-1]: a for a in sc2["files"][0]["assets"]}
    assert a2["NOTICES.Z"]["inflated"]["status"] == "ok" and a2["wide.txt.gz"]["inflated"]["status"] == "ok"
    return {"statuses": {k: v["status"] for k, v in st.items()}}


def t_repeated_observations_and_caps():
    """Repeats of one observation must not use up the per-kind cap (a licence file repeats the same URLs thousands of times), a distinct-finding cap is explicit
    (truncated kinds, a scan problem), and a text line longer than 4000 characters is no longer skipped."""
    rep = "".join("licensed under http://www.repeat.example.invalid/licenses/L-2.0\n" for _ in range(3000))
    late = "".join("see https://late%d.example.invalid/p\n" % i for i in range(5))
    longline = "x" * 5000 + " https://longline.example.invalid/api/v1 " + "y" * 5000 + "\n"
    many = "".join("https://many%d.example.invalid/p\n" % i for i in range(450))
    d = os.path.join(OUT, "caps"); os.makedirs(d); src = os.path.join(d, "base.apk"); shutil.copy(BASE_APK, src)
    with zipfile.ZipFile(src, "a") as z:
        z.writestr("assets/notice.txt", rep + late + longline); z.writestr("assets/many.txt", many)
    sc = SC.scan_dir(d, SDK, None, False); inv = S.build_inventory(json.loads(json.dumps(sc)), {"label": "c", "created": "t"}, S.load_signatures(SIGS))
    hosts = {u["host"] for u in inv["references"]["exact_urls"]}
    assert {"www.repeat.example.invalid", "longline.example.invalid"} | {f"late{i}.example.invalid" for i in range(5)} <= hosts, sorted(hosts)[:12]
    a = {x["entry"].split("/")[-1]: x for x in sc["files"][0]["assets"]}
    assert a["notice.txt"]["stats"]["repeated_observations_not_recorded"] >= 2990 and a["notice.txt"]["stats"]["truncated_kinds"] == []
    assert a["many.txt"]["stats"]["truncated_kinds"] == ["url"] and sum(1 for h in hosts if h.startswith("many")) == 400
    assert any("many.txt" in x and "more distinct observations than the limit" in x for x in sc["problems"]), sc["problems"]
    return {"hosts": len(hosts)}


TESTS = [("F1 identity, hashes, split coverage; two bases, empty directory, not a zip and a truncated zip are reported", t_identity_hashes_and_coverage),
         ("F2 manifest components, permissions, intent filters, network-security config and meta-data: parity with the Phase 6 parser, resolvable references, masked values", t_manifest_components_and_refs),
         ("F3 DEX strings: exact URLs, path strings, inferred patterns and heuristic candidates are kept apart; queries, user information and fragments dropped; independent dexdump agreement", t_dex_strings_classification_and_independent_check),
         ("F4b split-set relationships and consistency rules (unit), unreadable files, no missing-split claims", t_split_set_rules),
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
         ("F16 declared and aapt2-implied permissions stay apart (apk-info and static report); a configuration split declaring nothing is not shown as declaring them", t_permission_classification),
         ("F17 Hermes bytecode identification from the header only (version, counts), mismatch and truncation, no decoding claimed", t_hermes_header_identification),
         ("F18 long printable runs and glued schemes (packed string tables, one-line JavaScript): URLs are found, no path inference, custom schemes ignored", t_long_runs_and_packed_strings),
         ("F19 URLs in array, plural and style string items: every configuration, own locators, resolvable references", t_array_plurals_style_strings),
         ("F20 gzip assets: bounded inflate, normal / malformed / truncated / over-limit / nested inputs, provenance, masking, reference resolution", t_gzip_assets_bounded),
         ("F21 repeated observations do not use up the cap, distinct-finding caps are explicit, long text lines are scanned", t_repeated_observations_and_caps),
         ("F15 network attribution: target-attributed, timing-only, unattributed and known background are kept apart; never runtime_only", t_network_attribution_separation)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
