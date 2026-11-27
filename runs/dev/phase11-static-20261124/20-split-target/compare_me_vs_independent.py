import json,subprocess,re,glob,os,sys
BT="/home/kali/Android/Sdk/build-tools/36.1.0/"
W="analysis3/"; me=json.load(open(W+"set-complete/inventory.json")); ind=json.load(open(W+"independent-set-complete.json"))
fails=[]
def chk(name,a,b):
    ok=(a==b); print(("OK   " if ok else "DIFF ")+name, "" if ok else f"me={a} independent={b}")
    if not ok: fails.append(name)
mf={f["name"]:f for f in me["identity"]["files"]}; rows={r["name"]:r for r in me["split_set"]["files"]}
chk("file list",sorted(mf),sorted(ind))
for n,v in ind.items():
    r=rows[n]; f=mf[n]
    vc=re.search(r"versionCode='(\d+)'",subprocess.run([BT+"aapt2","dump","badging","out/set-complete/"+n],capture_output=True,text=True,stdin=subprocess.DEVNULL).stdout).group(1)
    chk(n+" sha256",f["sha256"],v["sha256"]); chk(n+" package",f["package"],v["package"]); chk(n+" split",f["split"],v["split"])
    chk(n+" versionCode",str(f["version_code"]),vc)
    chk(n+" configForSplit",r["config_for_split"] or None,v["configForSplit"] or None); chk(n+" isFeatureSplit",bool(r["is_feature_split"]),bool(v["isFeatureSplit"]))
    chk(n+" signer",r["signer_sha256"],v["signer_sha256"]); chk(n+" dex files",r["dex_files"],len(v["dex"]))
indcomp={}
for n,v in ind.items():
    for k,c in v["components"]: indcomp.setdefault((k,c),[]).append(n)
mecomp={(c["kind"],c["name"]):sorted(d["apk"] for d in c["declared_in"]) for c in me["manifest"]["components"]}
chk("components and where declared",mecomp,{k:sorted(v) for k,v in indcomp.items()})
# DEX class descriptors per file, independent (dexdump -f)
for n in ("ondemand-master.apk","included-master.apk"):
    import zipfile,tempfile
    cls=set()
    with tempfile.TemporaryDirectory() as t:
        z=zipfile.ZipFile("out/set-complete/"+n)
        for e in z.namelist():
            if re.match(r"classes\d*\.dex$",e):
                z.extract(e,t); out=subprocess.run([BT+"dexdump","-f",os.path.join(t,e)],capture_output=True,text=True,stdin=subprocess.DEVNULL).stdout
                cls|={m for m in re.findall(r"Class descriptor\s+:\s+'L([^;]+);'",out) if "/R" not in m and "BuildConfig" not in m}
    print(n,"classes (independent, excluding R/BuildConfig):",sorted(c.split("/")[-1] for c in cls))
print("SUMMARY: differences =",len(fails),fails)
