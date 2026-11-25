#!/usr/bin/env python3
"""Offline stand-in for the redaction validation (the host was unreachable): a SIMULATED login run (g-login, made-up constants as the account) whose screenshots are replaced,
in a COPY, by rendered images that show the typed e-mail and a masked password at the hierarchy's rectangles. It exercises the real export path; it is NOT a screenshot of the
fixture and does not replace the live validation. Run: python3 redaction-offline.py OUTDIR (a new directory)."""
import hashlib, json, os, shutil, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
out = os.path.abspath(sys.argv[1]); os.makedirs(out)
os.environ["ME_TEST_OUT"] = tempfile.mkdtemp()
import importlib.util
spec = importlib.util.spec_from_file_location("t", os.path.join(ROOT, "tests", "phase8", "test_workflow_offline.py")); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
import me_workflow as W, me_redact as R
from PIL import Image, ImageDraw, ImageFont
s, e, run = t.login_run()
raw = os.path.join(out, "RAW-SENSITIVE-run"); shutil.copytree(run.path, raw)
open(os.path.join(out, "README.txt"), "w").write("RAW-SENSITIVE-run/ is a simulated run copy whose screenshots show the synthetic test values: raw sensitive evidence, never to be shared. The redacted export is in export/.\n")
import xml.etree.ElementTree as ET
font = ImageFont.load_default(size=34)
for sid in ("S0001", "S0002", "S0003"):
    st = json.load(open(os.path.join(raw, "states", f"{sid}.json"))); xml = open(os.path.join(raw, st["hierarchy"])).read()
    im = Image.new("RGB", (1080, 2160), (245, 245, 245)); d = ImageDraw.Draw(im)
    for n in ET.fromstring(xml).iter():
        b = n.get("bounds"); txt = n.get("text") or n.get("content-desc") or ""
        if not b or not txt: continue
        l, tp, r, bt = [int(x) for x in b.replace("][", ",").strip("[]").split(",")]
        d.rectangle([l, tp, r, bt], outline=(120, 120, 120), width=2); d.text((l + 12, tp + 38), txt[:40], fill=(0, 0, 0), font=font)
    im.save(os.path.join(raw, st["screenshot"]), "PNG")
env = dict(t.ENV)
rec = W.build(raw, "login with the synthetic account", "login", ["A0001", "A0002", "A0003"], t.ANN, env)
rep = W.export(rec, raw, os.path.join(out, "export"), env, ["env:ME_T_USER", "env:ME_T_PW"])
json.dump(rep, open(os.path.join(out, "export-report.json"), "w"), indent=1)
# checks
res = {"known_values": [t.USER, t.PW], "string_search": {}, "structured_files": {}, "images": {}}
for rt, _, fs in os.walk(os.path.join(out, "export")):
    for f in fs:
        p = os.path.join(rt, f); rel = os.path.relpath(p, os.path.join(out, "export"))
        if f.endswith(".png"):
            res["images"][rel] = {"size": Image.open(p).size}
            continue
        txt = open(p, encoding="utf-8").read()
        res["string_search"][rel] = [v for v in (t.USER, t.PW) if v in txt]
        try:
            if f.endswith(".json"): json.loads(txt)
            elif f.endswith(".jsonl"): [json.loads(l) for l in txt.splitlines() if l.strip()]
            elif f.endswith(".xml"): ET.fromstring(txt)
            res["structured_files"][rel] = "parses"
        except Exception as ex:
            res["structured_files"][rel] = f"DOES NOT PARSE: {ex}"
res["leaks_in_text_files"] = {k: v for k, v in res["string_search"].items() if v}
res["unparsable"] = {k: v for k, v in res["structured_files"].items() if v != "parses"}
res["workflow_validate"] = W.validate(json.load(open(os.path.join(out, "export", "workflow.json"))))
# compare each exported image with the raw one: the typed-value rectangles must be black in the export
rows = {}
for sid in ("S0001", "S0002", "S0003"):
    a = Image.open(os.path.join(raw, "screenshots", f"{sid}.png")).convert("RGB"); b = Image.open(os.path.join(out, "export", "screenshots", f"{sid}.png")).convert("RGB")
    xml = open(os.path.join(out, "RAW-SENSITIVE-run", "hierarchy", f"{sid}.xml")).read()
    rects = R.Redactor(secrets=[t.USER, t.PW]).rects(xml)
    rows[sid] = {"rectangles_hidden": len(rects), "all_black": all(b.getpixel(((l + r) // 2, (tp + bt) // 2)) == (0, 0, 0) for l, tp, r, bt in rects) if rects else None,
                 "pixels_changed": sum(1 for x in range(0, 1080, 6) for y in range(0, 2160, 6) if a.getpixel((x, y)) != b.getpixel((x, y)))}
res["image_rectangles"] = rows
json.dump(res, open(os.path.join(out, "redaction-check.json"), "w"), indent=1)
print(json.dumps({k: res[k] for k in ("leaks_in_text_files", "unparsable", "workflow_validate", "image_rectangles")}, indent=1))
