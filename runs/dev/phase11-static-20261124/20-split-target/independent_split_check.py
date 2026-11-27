#!/usr/bin/env python3
"""Independent facts about a split set: aapt2 manifest attributes, apksigner signer, zip entries. Does NOT import ME code."""
import subprocess, sys, re, os, json, glob, hashlib
BT = glob.glob(os.path.expanduser("~/Android/Sdk/build-tools/*"))[-1]
def run(*a):
    p = subprocess.run(list(a), capture_output=True, text=True, stdin=subprocess.DEVNULL); return p.stdout + p.stderr
d = sys.argv[1]; out = {}
for f in sorted(os.listdir(d)):
    if not f.endswith(".apk"): continue
    p = os.path.join(d, f)
    t = run(BT + "/aapt2", "dump", "xmltree", "--file", "AndroidManifest.xml", p)
    def attr(n):
        m = re.search(r'A: (?:http://schemas.android.com/apk/res/android:)?%s\(0x[0-9a-f]+\)=("([^"]*)"|\(type[^)]*\)0x[0-9a-f]+|true|false)' % n, t) or re.search(r'A: %s(?:\(0x[0-9a-f]+\))?=("([^"]*)"|\(type[^)]*\)0x[0-9a-f]+)' % n, t)
        return (m.group(2) if m and m.group(2) is not None else (m.group(1) if m else None))
    pkg = re.search(r'A: package="([^"]*)"', t); sp = re.search(r'A: split="([^"]*)"', t); cfs = re.search(r'A: configForSplit="([^"]*)"', t)
    acts = []
    for m in re.finditer(r"E: (activity|service|receiver|provider)[^\n]*\n((?:\s+A: [^\n]*\n)+)", t):
        nm = re.search(r'android:name\(0x[0-9a-f]+\)="([^"]*)"', m.group(2))
        if nm: acts.append((m.group(1), nm.group(1)))
    s = run(BT + "/apksigner", "verify", "--verbose", "--print-certs", p)
    certs = sorted(set(re.findall(r"certificate SHA-256 digest: ([0-9a-f]+)", s)))
    schemes = re.findall(r"Verified using (v[0-9.]+) scheme[^:]*: (true|false)", s)
    z = run("unzip", "-Z1", p).split()
    out[f] = {"sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "package": pkg and pkg.group(1), "split": sp and sp.group(1), "configForSplit": cfs and cfs.group(1),
              "isFeatureSplit": "isFeatureSplit" in t and "true" in t.split("isFeatureSplit")[1][:60], "versionCode": attr("versionCode"),
              "components": acts, "signer_sha256": certs, "schemes_verified": [a for a, b in schemes if b == "true"], "verify_ok": "DOES NOT VERIFY" not in s and bool(certs),
              "dex": sorted(e for e in z if re.match(r"classes\d*\.dex$", e)), "native": [e for e in z if e.startswith("lib/")], "entries": len(z)}
json.dump(out, open(sys.argv[2], "w"), indent=1); print(len(out), "files ->", sys.argv[2])
