#!/usr/bin/env python3
"""Independent verification of S4 (does not import me_model or me_surface). Recomputes every S4 result from the SOURCE inventories and operation records and checks: state, decision, flags,
event labelling (configuration change versus answered dialog versus inspected dialog), integrity cross-checks against later inventories, scope separation, missing as unknown, evidence integrity.
Usage: verify_permissions.py SURFACEDIR (from the project root)."""
import json, os, re, sys, hashlib
S = sys.argv[1]; D = "runs/dev/phase13-surface-20261127/"
inv_files = [l.strip().split("=", 1)[1] for l in open(D + "inputs-permissions.txt") if l.strip()]
ev_files = [l.strip() for l in open(D + "permission-events.txt") if l.strip()]
pol = json.load(open("setup/policies/surface-rules.generic.json"))["sensitive_permission_categories"]
J = lambda p: json.load(open(p)); rows = lambda n: [json.loads(l) for l in open(f"{S}/{n}.jsonl")]
items = [r for r in rows("surface-items") if r["rule"] == "S4"]; evs = {e["id"]: e for e in rows("evidence")}
fails = []
def chk(n, a, b):
    ok = a == b; print(("OK   " if ok else "DIFF ") + f"{n}: output={a} independent={b}")
    if not ok: fails.append(n)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
d16 = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()[:16]
def ptr(doc, loc):
    cur = doc
    for t in loc[5:].strip("/").split("/"):
        if t == "": continue
        cur = cur[int(t)] if isinstance(cur, list) else cur[t]
    return cur
# ---- inventories
exp_inv = {}
inv_by = {}
for f in inv_files:
    d = J(f)
    for e in d["permissions"]:
        inv_by.setdefault((d["package"], d["serial"], e["name"]), []).append((d["collected_at"], e["state"], e["decision"], f))
        if e.get("protection") == "dangerous" or e.get("category") in pol:
            exp_inv[(d["package"], d["serial"], d["collected_at"], e["name"])] = (e["state"], e["decision"], e.get("flags") or [], e.get("declared_in_manifest"))
fact_inv = [r for r in items if r["facts"]["kind_of_record"] == "inventory"]
chk("inventory facts (one per record and sensitive permission)", len(fact_inv), len(exp_inv))
got = {(r["identity_scope"]["package"], r["identity_scope"]["device"].split()[-1], r["facts"]["collected"], r["facts"]["permission"]): r for r in fact_inv}
chk("no two facts share package, device, time and permission (nothing merged)", len(got), len(fact_inv))
chk("every fact corresponds to a source record", set(got) == set(exp_inv), True)
chk("state, decision and flags equal the source for every fact", all((got[k]["facts"]["state"], got[k]["facts"]["decision"], got[k]["facts"]["flags"]) == (v[0], v[1], v[2]) for k, v in exp_inv.items() if k in got), True)
chk("a missing declaration is 'unknown', never true or false", all((got[k]["facts"]["declared_in_manifest"] == "unknown") == (v[3] is None) for k, v in exp_inv.items() if k in got), True)
chk("every inventory fact says it is a recorded state and not current", all("not a current state" in r["statement"] for r in fact_inv), True)
chk("every inventory fact carries the build/installation qualification", all(any("does not record the build or the installation" in q for q in r["qualifications"]) for r in fact_inv), True)
# ---- events
exp_ev = []
for f in ev_files:
    d = J(f)
    if d.get("dry_run"): continue
    exp_ev.append((f, d))
fact_ev = [r for r in items if r["facts"]["kind_of_record"] == "operation"]
chk("event facts (performed operations; dry-run plans excluded)", len(fact_ev), len(exp_ev))
chk("dry-run plans counted and not reported as changes", json.load(open(S + "/surface.json"))["counts"]["rule_notes"]["S4_event_records_dry_run_not_performed"], sum(1 for f in ev_files if J(f).get("dry_run")))
by_file = {}
for r in fact_ev:
    loc = [x for x in r["evidence"]][0]; by_file[evs[loc["e"]]["file"]] = r
ok_label = ok_vals = ok_nxt = True
for f, d in exp_ev:
    r = by_file.get(f); res = d.get("result") or {}
    if r is None: ok_label = False; continue
    op = d["operation"]; ev = r["facts"]["event"]
    if op == "permission-set": ok_label &= ev == "configuration_change" and "not behaviour of the application" in r["statement"] and "answered" not in r["statement"]; ok_vals &= r["facts"]["before"] == res.get("before", "unknown") and r["facts"]["after"] == res.get("after", "unknown")
    elif op == "permission-prompt": ok_label &= ev == "prompt_response" and "answered" in r["statement"] and "not by a user in normal use" in r["statement"] and "not behaviour of the application" not in r["statement"]; ok_vals &= r["facts"]["choice"] == res.get("choice") and r["facts"]["before"] == res.get("before", "unknown") and r["facts"]["after"] == res.get("after", "unknown")
    else: ok_label &= ev in ("prompt_observed", "prompt_absent_at_inspection") and "answered" not in r["statement"].replace("not answered", "") and (ev == "prompt_observed") == bool(res.get("prompt_present"))
    # next inventory check recomputed
    perm = res.get("permission") or (d.get("intended") or {}).get("permission")
    if op != "permission-prompt-inspect" and perm and res.get("after"):
        rd = os.path.dirname(os.path.dirname(f)); ts = J(rd + "/manifest.json")["started_at"]
        later = sorted(x for x in inv_by.get((d["package"], d["serial"], perm), []) if x[0] >= ts)
        exp = {"status": "unknown_no_later_inventory_among_the_inputs"} if not later else {"status": "consistent" if (later[0][1], later[0][2]) == (res["after"]["state"], res["after"]["decision"]) else "differs"}
        ok_nxt &= r["next_inventory_check"]["status"] == exp["status"]
chk("event labels: configuration change, answered dialog and inspected dialog stay different", ok_label, True)
chk("event states, decisions and choices equal the source", ok_vals, True)
chk("integrity cross-check against the next inventory recomputed", ok_nxt, True)
chk("no event fact has a model link (record type not imported by Phase 12) and says so", all(r["model_link"] == "none" and any("no link to the Phase 12 model" in q for q in r["qualifications"]) for r in fact_ev), True)
chk("event identity is version-only and says so", all(any("version only" in q for q in r["qualifications"]) for r in fact_ev), True)
chk("dialog text is not copied", not any(w in json.dumps(fact_ev) for w in ("Allow Now in Android to send you notifications", "Allow WebdriverIO")), True)
# ---- scope separation
scopes = {(r["identity_scope"]["package"], (r["identity_scope"].get("device") or "").split()[-1]) for r in items}
exp_scopes = {(k[0], k[1]) for k in exp_inv} | {(J(f)["package"], J(f)["serial"]) for f, _ in exp_ev}
chk("package and device scopes present and separate (scopes with a sensitive permission or an event)", sorted(scopes), sorted(exp_scopes))
no_fact = sorted({(J(f)["package"][-18:], J(f)["serial"]) for f in inv_files} - {(a[-18:], b) for a, b in exp_scopes})
print("   (inventories with no sensitive permission produce no S4 fact, e.g.", no_fact, ": the notification permission is not dangerous on that Android version)")
src_tok = lambda d: bool(re.findall(r"~~([^/]+)/", json.dumps((d.get("pre_state") or {}).get("apk_paths") or [])))
ok_tok = True
for f, d in exp_ev:
    r = by_file[f]; dg = r["identity_scope"]["installation"]["install_token_digest"]
    ok_tok &= (dg is not None) == src_tok(d)                            # recorded where the source has it, unknown (null) where it has not: never invented
chk("installation identity: a digest only where the source records an install token, unknown otherwise", ok_tok, True)
nia = {r["identity_scope"]["installation"]["install_token_digest"] for r in fact_ev if r["identity_scope"]["package"].endswith("demo.debug")}
chk("events of the Android 14 installation share one install-token digest and it is recorded", len(nia) == 1 and None not in nia, True)
# ---- evidence integrity
bad = n = 0
for r in items:
    for x in r["evidence"]:
        n += 1; v = evs[x["e"]]; p = v["file"]
        if not os.path.isfile(p) or sha(p) != v["sha256"] or d16(ptr(J(p), x["loc"])) != x["digest"] or v["seal"]["state"] != "sealed_verified": bad += 1
chk("evidence references resolve to sealed source files", (n, bad), (n, 0))
chk("no hypothesis, no reproduced behaviour from permission evidence", sum(1 for r in rows("concern-hypotheses")), 0)
# ---- timelines for the report (a VIEW over separate records: not a merge)
def tl(pkg, serial, perm):
    t = [(a, "inventory", b, c) for (a, b, c, f) in inv_by.get((pkg, serial, perm), [])]
    for f, d in exp_ev:
        if d["package"] == pkg and d["serial"] == serial:
            ts = J(os.path.dirname(os.path.dirname(f)) + "/manifest.json")["started_at"]; res = d.get("result") or {}
            if d["operation"] == "permission-prompt-inspect": t.append((ts, "dialog inspected", "present" if res.get("prompt_present") else "none", ""))
            elif (res.get("permission") == perm): t.append((ts, {"permission-set": "CONFIG CHANGE (" + str(res.get("action")) + ")", "permission-prompt": "DIALOG ANSWERED (" + str(res.get("choice")) + ")"}[d["operation"]], (res["before"]["state"] + "/" + res["before"]["decision"] + " -> " + res["after"]["state"] + "/" + res["after"]["decision"]), ""))
    return sorted(t)
print("\nTIMELINE (view over separate records) com.wdiodemoapp CAMERA on emulator-5554:")
for x in tl("com.wdiodemoapp", "emulator-5554", "android.permission.CAMERA"): print("  ", x[0][5:19], x[1].ljust(26), x[2], x[3])
print("TIMELINE Now in Android POST_NOTIFICATIONS on emulator-5556 (Android 14):")
for x in tl("com.google.samples.apps.nowinandroid.demo.debug", "emulator-5556", "android.permission.POST_NOTIFICATIONS"): print("  ", x[0][5:19], x[1].ljust(26), x[2], x[3])
print("SUMMARY: differences =", len(fails), fails)
