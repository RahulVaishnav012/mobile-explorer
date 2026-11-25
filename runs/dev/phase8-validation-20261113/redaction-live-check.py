#!/usr/bin/env python3
"""Independent check of the live redacted exports against the known synthetic values (read from the private file; never printed). Positive control: the raw runs must contain
them. Also: structured files parse, partial values (e-mail local part, first 6 characters of each password, the last character of a password in a masked label) are searched."""
import glob, json, os, re, sys
import xml.etree.ElementTree as ET
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
V = os.path.join(ROOT, "runs", "dev", "phase8-validation-20261113", "live")
env = {}
for l in open(os.path.expanduser("~/.me-private/authlab-env-20261113.sh")):
    m = re.match(r"export (\w+)='(.*)'", l.strip())
    if m: env[m.group(1)] = m.group(2)
needles = {k: v for k, v in env.items()}
partial = {"email_local_part": env["ME_FIX_EMAIL"].split("@")[0], "email_domain": "example.invalid"}
for k in ("ME_FIX_PW", "ME_FIX_PW2", "ME_FIX_PW_WRONG"):
    partial[k + "_first6"] = env[k][:6]
res = {"exports": {}, "raw_positive_control": {}, "findings": []}
def files(d, exts):
    return [p for p in glob.glob(os.path.join(d, "**", "*"), recursive=True) if os.path.isfile(p) and p.endswith(exts)]
for exp in sorted(glob.glob(os.path.join(V, "exports", "*"))):
    if not os.path.isdir(exp): continue
    row = {"text_files": 0, "full_value_hits": {}, "partial_hits": {}, "unparsable": [], "png": len(files(exp, (".png",)))}
    for p in files(exp, (".json", ".jsonl", ".xml", ".txt", ".md")):
        t = open(p, encoding="utf-8", errors="ignore").read(); row["text_files"] += 1; rel = os.path.relpath(p, exp)
        for k, v in needles.items():
            if v in t: row["full_value_hits"].setdefault(k, []).append(rel)
        for k, v in partial.items():
            if v in t: row["partial_hits"].setdefault(k, []).append(rel)
        try:
            if p.endswith(".json"): json.loads(t)
            elif p.endswith(".jsonl"): [json.loads(x) for x in t.splitlines() if x.strip()]
            elif p.endswith(".xml"): ET.fromstring(t)
        except Exception as e: row["unparsable"].append(rel + ": " + str(e)[:60])
    res["exports"][os.path.basename(exp)] = row
raw = {}
for run in glob.glob(os.path.join(V, "runs", "me-*")):
    for p in files(run, (".json", ".jsonl", ".xml")):
        t = open(p, encoding="utf-8", errors="ignore").read()
        for k, v in needles.items():
            if v in t: raw.setdefault(k, set()).add(os.path.relpath(p, V).split(os.sep)[1] + "/" + os.path.relpath(p, run).split(os.sep)[0])
res["raw_positive_control"] = {k: sorted(v)[:6] for k, v in raw.items()}
res["raw_values_found"] = sorted(raw)
res["raw_run_masked_label_last_char_visible"] = any(re.search("•{10,}[^•\\s\"<]", open(p, encoding="utf-8", errors="ignore").read()) for p in files(os.path.join(V, "runs"), (".xml",)))
res["findings"] = [f"{e}: full value {k} in {v}" for e, r in res["exports"].items() for k, v in r["full_value_hits"].items()] + [f"{e}: partial {k} in {v}" for e, r in res["exports"].items() for k, v in r["partial_hits"].items()] + [f"{e}: unparsable {u}" for e, r in res["exports"].items() for u in r["unparsable"]]
json.dump(res, open(os.path.join(V, "exports", "redaction-live-check.json"), "w"), indent=1)
print(json.dumps({"exports": {e: {k: r[k] for k in ("text_files", "png", "unparsable")} | {"full_value_hits": len(r["full_value_hits"]), "partial_hits": len(r["partial_hits"])} for e, r in res["exports"].items()},
                  "raw_values_found_in_raw_runs": res["raw_values_found"], "raw_masked_label_last_char_visible": res["raw_run_masked_label_last_char_visible"], "findings": res["findings"]}, indent=1))
