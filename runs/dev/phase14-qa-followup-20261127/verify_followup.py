#!/usr/bin/env python3
"""Independent verification of the Phase 14 follow-up (own code: does not import me_qa). Reads run directories, captures, contract files and the plans.
Usage: verify_followup.py ROOT"""
import sys, json, os, re, glob, hashlib, datetime, subprocess
root = sys.argv[1]; F = "runs/dev/phase14-qa-followup-20261127/"
res, errs = {}, []
def J(p): return json.load(open(os.path.join(root, p)))
def sha(p): return hashlib.sha256(open(os.path.join(root, p), "rb").read()).hexdigest()
def ep(ts):
    try: return datetime.datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except Exception: return None
def plan(d): return [json.loads(l) for l in open(os.path.join(root, F + d, "test-cases.jsonl"))]

def run_dirs(model_dir):
    ev = [json.loads(l) for l in open(os.path.join(root, model_dir, "evidence.jsonl"))]
    return sorted({os.path.dirname(os.path.dirname(e["file"])) for e in ev if e["file"].endswith("actions/actions.jsonl")})

def signature(rdir, aid, acts, caps):
    a = acts[aid]; t0 = a.get("t_start") if isinstance(a.get("t_start"), (int, float)) else ep(a.get("t")); t1 = a.get("t_end") if isinstance(a.get("t_end"), (int, float)) else t0
    if t0 is None or not caps: return None, "nd"
    if any(int(t0) <= c[0] <= int(t1) for c in caps): return None, "nd"
    b = [c for c in caps if c[0] < int(t0)]; f = [c for c in caps if c[0] > int(t1)]
    if not b or not f: return None, "nd"
    b, f = b[-1], f[0]
    for oid, o in acts.items():
        if oid == aid: continue
        ot = o.get("t_start") if isinstance(o.get("t_start"), (int, float)) else ep(o.get("t"))
        if ot is not None and b[0] <= ot <= f[0] + 1: return None, "nd"
    fb, ff = b[2].get("fingerprints") or {}, f[2].get("fingerprints") or {}
    return [fb.get("l1"), fb.get("l2"), fb.get("l3"), ff.get("l1"), ff.get("l2"), ff.get("l3")], "ok"

def transitions(model_dir):
    groups, total, nd = {}, 0, 0
    for r in run_dirs(model_dir):
        R = os.path.join(root, r)
        serial = J(r + "/device/device.json").get("serial") if os.path.isfile(R + "/device/device.json") else None
        st = {}
        for p in glob.glob(R + "/states/S*.json"):
            s = json.load(open(p)); st[s["id"]] = s
        caps = []
        for p in sorted(glob.glob(R + "/captures/C*.json")):
            c = json.load(open(p)); e = ep(c.get("ts"))
            if e is not None: caps.append((e, c.get("id"), c))
        caps.sort(key=lambda c: (c[0], c[1]))
        acts = {}
        for l in open(R + "/actions/actions.jsonl"):
            if l.strip(): a = json.loads(l); acts[a["id"]] = a
        for aid, a in acts.items():
            fs, ts = st.get(a.get("from")), st.get(a.get("to"))
            if not fs: continue
            total += 1
            sig, s = signature(R, aid, acts, caps); nd += (s == "nd")
            key = json.dumps([fs["package"], serial, fs["family"], a["type"], (a.get("element") or {}).get("key"), a.get("outcome"), ts["family"] if ts else None, sig], sort_keys=True)
            groups.setdefault(key, 0); groups[key] += 1
    return len(groups), total, nd

for name, model, plan_dir in (("nia", "runs/dev/phase12-model-20261126/08-model-v4", "10-nia-qa"), ("fixtures", "runs/dev/phase13-surface-20261127/03-fixtures-model", "11-fixtures-qa-baseline")):
    g, total, nd = transitions(model); cs = plan(plan_dir); nav = [c for c in cs if c["kind"] == "navigation_transition"]
    res[name] = {"source_actions": total, "source_distinct_transitions": g, "plan_transition_cases": len(nav), "plan_occurrences": sum(c["scope"]["occurrences"] for c in nav), "visible_comparison_not_determinable": nd}
    if g != len(nav) or total != res[name]["plan_occurrences"]: errs.append(name + ": transition counts differ")

# the NOT FOLLOWING case, read from the raw captures (own code)
R = "runs/dev/phase10-storage-20261124/05-follow-unfollow-B/me-20261124T013704-ab7d7d6f/"
def texts(c): return sorted((e.get("text") or e.get("desc") or "").strip() for e in J(R + f"captures/{c}.json")["elements"] if not e.get("editable") and len((e.get("text") or e.get("desc") or "")) <= 40 and (e.get("text") or e.get("desc")))
d1 = (set(texts("C0004")) - set(texts("C0005")), set(texts("C0005")) - set(texts("C0004"))); d2 = (set(texts("C0006")) - set(texts("C0007")), set(texts("C0007")) - set(texts("C0006")))
cs = plan("10-nia-qa"); nf = [c for c in cs if c["kind"] == "navigation_transition" and "tap 'NOT FOLLOWING'" in c["title"] and c["scope"]["runs"] == ["me-20261124T013704-ab7d7d6f"]]
res["not_following"] = {"cases": len(nf), "raw_capture_diff_A0002": [sorted(d1[0]), sorted(d1[1])], "raw_capture_diff_A0003": [sorted(d2[0]), sorted(d2[1])]}
if len(nf) != 2 or d1 != ({"NOT FOLLOWING"}, {"FOLLOWING"}) or d2 != ({"FOLLOWING"}, {"NOT FOLLOWING"}): errs.append("NOT FOLLOWING: raw diff or case count differs")
for c in nf:
    v = c["outcome_semantics"]["visible_change"][0]; a = v["action"]
    exp = d1 if a == "A0002" else d2
    if (set(v["removed_short_labels"]), set(v["added_short_labels"])) != exp: errs.append(f"NOT FOLLOWING {a}: plan labels differ from the raw captures")
    if c["outcome_semantics"]["explorer_state_family"]["explorer_outcome"] != "no_change" or any("nothing changed" in t.lower() for t in [c["title"]] + c["then"] + [e["text"] for e in c["expected_results"]]): errs.append("NOT FOLLOWING wording")
    if c["cleanup"]["source"] != "observed" or not c["cleanup"]["applies_to"]["run"]: errs.append("NOT FOLLOWING cleanup not bound")
    fp = {k: J(R + f"captures/{k}.json")["fingerprints"] for k in ("C0004", "C0005", "C0006", "C0007")}
if not (fp["C0004"]["l3"] == fp["C0007"]["l3"] and fp["C0005"]["l3"] == fp["C0006"]["l3"] and fp["C0004"]["l3"] != fp["C0005"]["l3"]): errs.append("inverse relation not confirmed in raw fingerprints")
res["not_following"]["inverse_confirmed_in_raw_fingerprints"] = True

# specification-derived cases: provenance, contract text, separation from the observed outcome, no approvals
contract = J("runs/dev/phase8-fixture-20261113/expected-states.json"); T = {t["id"]: t for t in contract["transitions"]}
spec = plan("13-fixtures-qa-spec"); ready = [c for c in spec if c["status"] == "ready_for_review"]
res["spec"] = {"ready_for_review": len(ready), "approved": sum(1 for c in spec if c["status"] == "approved"), "authorized_or_ready_for_execution": sum(1 for c in spec if c["execution_readiness"]["authorized"] or c["execution_readiness"]["ready_for_execution"])}
if res["spec"]["approved"] or res["spec"]["authorized_or_ready_for_execution"]: errs.append("an approved or authorized case exists")
for c in ready:
    e = [x for x in c["expected_results"] if x["source"] == "specification_supplied"][0]
    for f in e["provenance"]["files"]:
        if sha(f["path"]) != f["sha256"]: errs.append(f"{c['id']}: provenance file changed")
    tid = re.search(r"id '([a-z_]+)'", e["reference"]).group(1)
    for t in (T[tid].get("postcondition_visible") or []):
        if t not in e["text"]: errs.append(f"{c['id']}: contract text '{t}' missing from the expectation")
    obs = [x["text"] for x in c["expected_results"] if x["source"] == "observed"]
    if any(o == e["text"] for o in obs): errs.append(f"{c['id']}: observed relabelled as specification")
    if e["proposal_status"] != "proposed_not_owner_reviewed" or not c["expectation_review"]["required"]: errs.append(f"{c['id']}: proposal status")
    if c["cleanup"]["source"] != "specification_supplied" or not c["cleanup"]["applies_to"]["package"]: errs.append(f"{c['id']}: cleanup")
# cases not named in the spec file keep their baseline status
base = {c["id"]: c for c in plan("11-fixtures-qa-baseline")}; changed = [c["id"] for c in spec if c["id"] in base and c["status"] != base[c["id"]]["status"]]
res["spec"]["status_changed_vs_baseline"] = len(changed)
if len(changed) != len(ready): errs.append("status changed for a case that is not ready_for_review")

# cleanup via the relationship note (QC3)
note = J("runs/dev/phase8-validation-20261113/live/workflows/nia-workflow-relationships.json")
wf = [c for c in cs if c["kind"] == "workflow_replay"][0]
undo = [o for o in note["order"] if "undo" in o["record"]]
pk = {J("runs/dev/phase8-validation-20261113/live/workflows/" + o["record"] + "/workflow.json")["package"] for o in undo}
res["cleanup_note"] = {"undo_records": [o["record"] for o in undo], "packages": sorted(pk), "case_cleanup_source": wf["cleanup"]["source"], "case_package": wf["scope"]["package"]}
if wf["cleanup"]["source"] != "observed" or pk != {wf["scope"]["package"]}: errs.append("note cleanup binding differs")
res["cleanup_by_source"] = {d: json.load(open(os.path.join(root, F + d + "/qa.json")))["counts"]["cleanup_by_source"] for d in ("10-nia-qa", "13-fixtures-qa-spec", "22-combined-qa", "23-permissions-qa")}

# combined = NIA plan + permission plan, exactly
ids = lambda d: {c["id"] for c in plan(d)}
a, b, p = ids("10-nia-qa"), ids("22-combined-qa"), ids("23-permissions-qa")
res["combined"] = {"nia": len(a), "permissions": len(p), "combined": len(b), "union_equal": (a | p) == b, "overlap_nia_permissions": len(a & p)}
if (a | p) != b: errs.append("combined plan is not the union")
# permission scopes
for c in plan("22-combined-qa"):
    if c["rule"] == "Q4" and not (c["scope"].get("android_sdk") and c["scope"]["package"] and c["scope"]["device"] and any("historical" in q for q in c["qualifications"])): errs.append(c["id"] + ": permission scope incomplete")
# secrets
blob = "".join(open(os.path.join(root, F + d, f)).read() for d in ("10-nia-qa", "13-fixtures-qa-spec", "22-combined-qa") for f in ("test-cases.jsonl", "plan.md"))
for pat in (r"Bearer\s+[A-Za-z0-9._-]{12,}", r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"):
    if re.search(pat, blob): errs.append("secret-shaped string: " + pat[:18])
# trace representative cases through the normal interface
def trace(d, i):
    r = subprocess.run([sys.executable, "-B", os.path.join(root, "mobile-explorer/scripts/me.py"), "qa", "trace", "--qa", os.path.join(root, F + d), "--root", root, "--id", i], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return json.loads(r.stdout)
tr = {}
for d, c in (("13-fixtures-qa-spec", ready[0]), ("10-nia-qa", nf[0]), ("10-nia-qa", wf)):
    t = trace(d, c["id"]); tr[c["id"]] = {"evidence_resolved": t.get("evidence_resolved"), "status": t.get("status"), "cleanup_source": (t.get("cleanup") or {}).get("source")}
    if not t.get("evidence_resolved"): errs.append("trace not resolved " + c["id"])
res["trace"] = tr; res["differences"] = errs
print(json.dumps(res, indent=1)); sys.exit(1 if errs else 0)
