#!/usr/bin/env python3
"""Independent check of the Now in Android workflow records against their source runs (offline, read only)."""
import glob, json, os, re, sys
import xml.etree.ElementTree as ET
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), "live")
RUNS = {"nia-open-topic": "me-20261116T022123-dd953aa0", "nia-follow-bookmark-saved": "me-20261116T022257-94379497", "nia-undo-bookmark": "me-20261116T022519-cee087bc",
        "nia-undo-unfollow": "me-20261116T022519-cee087bc", "nia-final-condition": "me-20261116T022858-13794723"}
PRE = {"nia-open-topic": ["Interests", "Accessibility"], "nia-follow-bookmark-saved": ["NOT FOLLOWING", "Compose", "Bookmark"], "nia-undo-bookmark": ["Saved", "Unbookmark"],
       "nia-undo-unfollow": ["Saved", "No saved updates"], "nia-final-condition": ["NOT FOLLOWING", "Compose", "Bookmark"]}   # texts the observed screen before the first step must show
def texts(xml):
    out = set()
    for n in ET.fromstring(xml).iter():
        for k in ("text", "content-desc"):
            if n.attrib.get(k): out.add(n.attrib[k])
    return out
bad = []
for name, run in RUNS.items():
    w = json.load(open(f"{L}/workflows/{name}/workflow.json")); rd = f"{L}/runs/{run}"
    acts = [s["action"] for s in w["steps"]]
    trans = {json.loads(open(p).read())["action"]["action_id"]: json.loads(open(p).read()) for p in glob.glob(rd + "/transitions/T*.json")}
    first, last = trans[acts[0]], trans[acts[-1]]
    fc = first["from_capture"]
    if fc == first["to_capture"] and int(fc[1:]) > 1:
        fc = "C%04d" % (int(fc[1:]) - 1)     # no-change action: the recorder stores the after-action capture as from_capture; the one before it is the pre-action screen
    pre = texts(open(f"{rd}/captures/{fc}.xml").read())
    miss = [t for t in PRE[name] if t not in pre]
    post = w["postconditions"]; pc = post["observed_capture"]
    tx = texts(open(f"{rd}/captures/{last['to_capture']}.xml").read())
    chain = all(trans[a]["action"]["to_state"] == trans[b]["action"]["from_state"] or trans[a]["action"]["to_state"] is None and trans[a]["action"]["from_state"] == trans[b]["action"]["from_state"] for a, b in zip(acts, acts[1:]))
    # evidence links
    refs = set(); 
    def walk(o):
        if isinstance(o, str):
            if re.match(r"^(captures|screenshots|hierarchy|states|views|transitions|actions)/[\w./-]+$", o): refs.add(o)
        elif isinstance(o, list): [walk(x) for x in o]
        elif isinstance(o, dict): [walk(x) for x in o.values()]
    walk(w["evidence"])
    unresolved = [r for r in refs if not os.path.exists(f"{rd}/{r}")]
    exp = [t for t in post["expect_texts"] if not any(t in x for x in tx)]; absent = [t for t in post["expect_absent"] if any(t in x for x in tx)]
    row = dict(record=name, run=run, actions=acts, first_pre_capture=fc, pre_missing=miss, last_post_capture=last["to_capture"], recorded_observed_capture=pc,
               post_capture_matches=(pc == last["to_capture"]) or ("capture" in str(post) and pc), post_expect_missing=exp, post_absent_present=absent, chain_ok=chain, evidence_refs=len(refs), unresolved=unresolved)
    if miss or exp or absent or unresolved or not chain: bad.append(name)
    print(json.dumps(row))
sev = [v for v in ("ME_FIX_EMAIL", "ME_FIX_PW", "ME_FIX_PW2", "ME_FIX_PW_WRONG", "ME_FIX_RESET_CODE")]
env = {}
for l in open(os.path.expanduser("~/.me-private/authlab-env-20261113.sh")):
    m = re.match(r"export (\w+)='(.*)'", l.strip())
    if m: env[m.group(1)] = m.group(2)
hits = [(n, k) for n in RUNS for k, v in env.items() if v in open(f"{L}/workflows/{n}/workflow.json").read()]
print("known-value hits in records:", hits, "| problems:", bad)
