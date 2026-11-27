#!/usr/bin/env python3
"""Independent tracing of the NEW relationship kinds (R4 run_of_build, R3 static_reference_matches_endpoint, timing import) to their SOURCE files.
Does not import me_model. Usage: trace_new_relationships.py MODELDIR (from the project root)."""
import json, os, re, sys, datetime
M = sys.argv[1]
rows = lambda n: [json.loads(l) for l in open(f"{M}/{n}.jsonl")]
E = {e["id"]: e for e in rows("entities")}; R = rows("relationships"); O = {o["id"]: o for o in rows("observations")}; EV = {v["id"]: v for v in rows("evidence")}
fails = []
def chk(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok: fails.append(name)
J = lambda p: json.load(open(p))
def ptr(doc, loc):
    cur = doc
    for t in loc[len("json:"):].strip("/").split("/"):
        if t == "": continue
        cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur
T = lambda x: datetime.datetime.fromisoformat(x)
tok = lambda ap: (re.findall(r"~~([^/]+)/", json.dumps(ap)) or [None])[0]
inputs = [l.strip().split("=", 1) for l in open("runs/dev/phase12-model-20261126/inputs-v3.txt") if l.strip()]

# ---- R4: run_of_build
for r in [x for x in R if x["type"] == "run_of_build"]:
    run = E[r["from"]]; rid = run["key"]["run_id"]
    rd = [p for k, p in inputs if k == "run" and os.path.basename(p) == rid][0]
    man = J(rd + "/manifest.json"); s, f = T(man["started_at"]), T(man["finished_at"]); serial = man["config"]["device_serial"] if "config" in man else J(rd + "/device/device.json")["serial"]
    recs = []
    for k, p in inputs:
        if k == "platform":
            d = J(p)
            if d["serial"] == serial:
                recs.append((T(d["collected_at"]), d["apk"]["sha256"], tok((d["package_info"].get("install_location") or {}).get("apk_paths")), d["package_info"]["last_update_time"], p))
        if k == "lifecycle":
            d = J(p)
            if d["serial"] == serial:
                st = d.get("post_state") or d.get("pre_state"); mp = os.path.join(os.path.dirname(os.path.dirname(p)), "manifest.json")
                recs.append((T(J(mp)["started_at"]), None, tok(st.get("apk_paths")), st.get("last_update"), p))
    recs.sort(key=lambda x: x[0])
    before = [x for x in recs if x[0] <= s and x[1]]; after = [x for x in recs if x[0] >= f]
    ok = bool(before and after)
    if ok:
        P, Q = before[-1], after[0]
        ok = P[3] is not None and P[3] == Q[3] and (P[2] is None or Q[2] is None or P[2] == Q[2]) and all((x[3] in (None, P[3])) and (x[2] is None or P[2] is None or x[2] == P[2]) for x in recs if P[0] <= x[0] <= Q[0])
        sha = P[1]; build = E[r["to"]]["key"]["apk_sha256"]
        chk(f"R4 {rid}: bracket recomputed from the source files", ok, f"before={P[4]} after={Q[4]}")
        chk(f"R4 {rid}: the build is the one with the apk hash of the earlier record", sha == build)
        chk(f"R4 {rid}: strength statement matches the recorded tokens", (r["claim"]["marker_strength"] == "install_token_and_last_update") == (P[2] is not None and Q[2] is not None))
        chk(f"R4 {rid}: the model's before/after times are the records' times", r["claim"]["before"][:19] == P[0].isoformat()[:19] and r["claim"]["after"][:19] == Q[0].isoformat()[:19])
    else:
        chk(f"R4 {rid}: bracket", False, "no bracketing records found independently")
    chk(f"R4 {rid}: a version-only identity was not enough (build has an apk hash)", E[r["to"]]["key"]["apk_sha256"] is not None)
    chk(f"R4 {rid}: stated as inferred and not a direct verification, with the unobserved states named", r["state"] == "inferred" and r["claim"]["verification"] == "not_directly_verified" and any("NOT a direct verification" in u for u in r["uncertainty"]) and any("not observed" in u for u in r["uncertainty"]))
    weak_ = (r["claim"]["marker_strength"] == "last_update_only")
    chk(f"R4 {rid}: a last-update-only chain is qualified and labelled weaker; a token chain is labelled stronger", (r["qualified"] and r["claim"]["relative_strength"] == "weaker") if weak_ else ((not r["qualified"]) and r["claim"]["relative_strength"] == "stronger"))
    mp = os.path.join(rd, "manifest.json")
    chk(f"R4 {rid}: the stated unobserved gaps equal the recomputed time differences", abs(r["claim"]["unobserved_gaps"]["before_run_to_start_s"] - (s - P[0]).total_seconds()) < 1.0 and abs(r["claim"]["unobserved_gaps"]["run_end_to_after_s"] - (Q[0] - f).total_seconds()) < 1.0)
    chk(f"R4 {rid}: the wording does not claim a verified build", "is consistent with having used" in r["text"] and "not a verification" in r["text"])
# runs that did NOT get a chain: confirm independently that a record is missing
chained = {E[r["from"]]["key"]["run_id"] for r in R if r["type"] == "run_of_build"}
for r in [x for x in R if x["type"] == "run_possibly_of_build"]:
    rid = E[r["from"]]["key"]["run_id"]
    if rid in chained: continue
    rd = [p for k, p in inputs if k == "run" and os.path.basename(p) == rid][0]; man = J(rd + "/manifest.json")
    f = T(man["finished_at"]); serial = J(rd + "/device/device.json")["serial"]
    later = []
    for k, p in inputs:
        if k in ("platform", "lifecycle"):
            d = J(p)
            if d["serial"] == serial:
                t = T(d["collected_at"]) if k == "platform" else T(J(os.path.join(os.path.dirname(os.path.dirname(p)), "manifest.json"))["started_at"])
                if t >= f: later.append(p)
    chk(f"R4 not established for {rid}: no later identity record among the inputs", not later, str(later[:2]))
# ---- R3
for r in [x for x in R if x["type"] == "static_reference_matches_endpoint"]:
    sr, ep = E[r["from"]], E[r["to"]]
    refs = {x["e"] + x["loc"]: x for x in r["evidence"]}
    stat = None; epd = None
    for x in r["evidence"]:
        f = EV[x["e"]]["file"]
        if f.endswith("inventory.json") and x["loc"].startswith("json:/references/"): stat = ptr(J(f), x["loc"])
        if f.endswith("api-inventory.json") and x["loc"].startswith("json:/endpoints/"): epd = ptr(J(f), x["loc"])
    k = sr["key"]; cls = r["claim"]["match_class"]
    chk(f"R3 {cls}: the static reference exists in the inventory row it cites", stat is not None and (stat.get("host") == k["host"] if k["ref_kind"] == "url" else stat.get("path") == k["path"]))
    chk(f"R3 {cls}: the endpoint exists in the API inventory row it cites", epd is not None and epd["host"] == ep["key"]["host"] and epd["path_pattern"] == ep["key"]["path_pattern"])
    segs = lambda p: [x for x in (p or "").split("/") if x]
    sp, pp = segs(k["path"]), segs(ep["key"]["path_pattern"]); hostok = k["host"] is None or k["host"] == ep["key"]["host"]
    same_len = len(sp) == len(pp) and sp
    lit_eq = same_len and all(a == b or (a.startswith("{") and a.endswith("}")) for a, b in zip(sp, pp))
    exp = ("host_only" if (k["ref_kind"] == "url" and (not sp or not lit_eq)) else ("path_only" if k["ref_kind"] == "path_string" else ("exact" if sp == pp else "pattern")))
    chk(f"R3 {cls}: class recomputed independently", exp == cls and hostok, f"expected {exp}")
    chk(f"R3 {cls}: static presence and runtime kept separate and uncertainty stated", r["claim"]["static_presence_only"] and r["claim"]["observed_runtime"] and any("code location" in u for u in r["uncertainty"]))
    pk = E[sr["key"]["build"]]["key"]["package"]
    chk(f"R3 {cls}: the observing runs are runs of the same package", all(E[x["from"]]["attributes"]["package"] == pk for x in R if x["type"] == "run_observed_endpoint" and x["to"] == ep["id"] and E[x["from"]]["key"]["run_id"] in [o["run"] for o in r["claim"]["observing_runs"]]))
# ---- timing import
for r in [x for x in R if x["type"] == "action_timing_overlaps_endpoint"]:
    cl = r["claim"]; cref = [x for x in r["evidence"] if EV[x["e"]]["file"].endswith("correlation.json")][0]
    src = J(EV[cref["e"]]["file"]); act = ptr(src, cref["loc"])
    classes = {}
    for l in act["links"]: classes[l["class"]] = classes.get(l["class"], 0) + 1
    chk("timing: the source class survives import", all(c in classes for c in cl["source_classes"]))
    ev = {e["event"]: e for e in src["events"]}
    reasons = sorted({x for l in act["links"] for x in (ev.get(l["event"]) or {}).get("reasons", [])})
    chk("timing: the source reasons survive", set(cl["source_reasons"]) <= set(reasons))
    chk("timing: clock basis, interval and uncertainty survive", cl["clock_basis"]["uncertainty_s"] == src["parameters"]["uncertainty_s"] and cl["interval"] == act["interval"])
    chk("timing: source meaning survives, association stays timing_only and causation not_established", cl["source_meaning"] == src["meaning"] and cl["association"] == "timing_only" and cl["causation"] == "not_established")
    chk("timing: no confidence is invented", cl["confidence"] == "not_recorded_by_source" and '"confidence"' not in json.dumps(src))
print("SUMMARY: failures =", len(fails), fails)
