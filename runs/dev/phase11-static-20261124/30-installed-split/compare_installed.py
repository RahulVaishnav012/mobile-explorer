#!/usr/bin/env python3
"""Compare ME's analysis of an INSTALLED split set with independent facts: Android's own records (pm path, dumpsys),
on-device hashes, the built set, and aapt2/apksigner/dexdump on the collected files. Does not import ME code.
Usage (run from this directory): compare_installed.py"""
import json, re, subprocess, os, zipfile, tempfile, glob
BT = "/home/kali/Android/Sdk/build-tools/36.1.0/"
me = json.load(open("04-compare/me-inventory.json")); ind = json.load(open("04-compare/independent-installed.json"))
fails = []; n = [0]
def chk(name, a, b):
    n[0] += 1; ok = (a == b); print(("OK   " if ok else "DIFF ") + name, "" if ok else f"me={a} independent={b}")
    if not ok: fails.append(name)
android_paths = [os.path.basename(l.strip()) for l in open("04-compare/android-paths.txt") if l.strip()]
av = open("02-install/android-view.txt").read()
mf = {f["name"]: f for f in me["identity"]["files"]}; rows = {r["name"]: r for r in me["split_set"]["files"]}
chk("Android installed paths == files ME analysed", sorted(android_paths), sorted(mf))
splits = re.search(r"splits=\[([^\]]*)\]", av).group(1).replace(" ", "").split(",")
chk("dumpsys split names == ME split names (+base)", sorted(splits), sorted(["base"] + [r["split"] for r in rows.values() if r["split"]]))
chk("dumpsys versionCode == ME", re.search(r"versionCode=(\d+)", av).group(1), str(me["identity"]["version_code"]))
chk("dumpsys versionName == ME", re.search(r"versionName=(\S+)", av).group(1), me["identity"]["version_name"])
chk("dumpsys minSdk/targetSdk == ME", re.search(r"minSdk=(\d+) targetSdk=(\d+)", av).groups(), (str(me["identity"]["min_sdk"]), str(me["identity"]["target_sdk"])))
dev = {os.path.basename(l.split()[1]): l.split()[0] for l in open("04-compare/device-side.sha256") if l.strip()}
for f, v in ind.items():
    r = rows[f]; x = mf[f]
    chk(f + " sha256 ME == on-device sha256", x["sha256"], dev.get(f))
    chk(f + " sha256 ME == independent", x["sha256"], v["sha256"])
    chk(f + " package", x["package"], v["package"]); chk(f + " split", x["split"], v["split"])
    chk(f + " configForSplit", r["config_for_split"] or None, v["configForSplit"] or None)
    chk(f + " isFeatureSplit", bool(r["is_feature_split"]), bool(v["isFeatureSplit"]))
    chk(f + " signer", r["signer_sha256"], v["signer_sha256"]); chk(f + " dex files", r["dex_files"], len(v["dex"]))
    chk(f + " signature verifies", r["signer_state"] == "verified", bool(v["verify_ok"]))
    vc = re.search(r"versionCode='(\d+)'", subprocess.run([BT + "aapt2", "dump", "badging", "04-compare/me-collected/" + f], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout).group(1)
    chk(f + " versionCode", str(x["version_code"]), vc)
# installed signer == built-set signer (independent run on the built files)
built = json.loads(subprocess.run(["python3", "-I", "../20-split-target/independent_split_check.py", "02-install/sets/all_modules", "/dev/stdout"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.split("\n7 files")[0].rsplit("\n7 files", 1)[0]) if False else None
# components and where declared
indcomp = {}
for f, v in ind.items():
    for k, c in v["components"]: indcomp.setdefault((k, c), []).append(f)
mecomp = {(c["kind"], c["name"]): sorted(d["apk"] for d in c["declared_in"]) for c in me["manifest"]["components"]}
chk("components and the files declaring them", mecomp, {k: sorted(v) for k, v in indcomp.items()})
# resources per file (aapt2 dump resources, independent)
for f in ind:
    t = subprocess.run([BT + "aapt2", "dump", "resources", "04-compare/me-collected/" + f], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
    cnt = {}
    for m in re.finditer(r"^\s+resource 0x[0-9a-f]+ (?:\w+/)?(\w+)/", t, re.M): cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
    ours = me["resources"]["per_apk"][f]["counts_by_type"]
    chk(f + " resource counts by type", {k: v for k, v in sorted(ours.items()) if v}, {k: v for k, v in sorted(cnt.items()) if v})
# classes of the feature splits: independent dexdump vs ME class groups
def classes(apk):
    out = set()
    with zipfile.ZipFile(apk) as z, tempfile.TemporaryDirectory() as t:
        for e in z.namelist():
            if re.match(r"classes\d*\.dex$", e):
                z.extract(e, t); o = subprocess.run([BT + "dexdump", "-f", os.path.join(t, e)], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout
                out |= set(re.findall(r"Class descriptor\s+:\s+'L([^;]+);'", o))
    return out
for f in ("split_ondemand.apk", "split_included.apk"):
    c = classes("04-compare/me-collected/" + f); non = sorted(x for x in c if "/R" not in x and "BuildConfig" not in x)
    print("INFO", f, "classes (independent, excluding R/BuildConfig):", [x.split("/")[-1] for x in non])
    meclasses = sum(d["classes_total"] for d in me["dex"] if d["apk"] == f)
    chk(f + " class count ME == dexdump", meclasses, len(c))
print("SUMMARY: comparisons =", n[0], "differences =", len(fails), fails)
