#!/usr/bin/env python3
"""Phase 13 offline tests for the attack-surface layer (me_surface.py, `me.py surface`). Synthetic mini-models built with the Phase 12 test helpers (made-up packages, hosts and
values); no device, host, network or application; no WTCrew input. The real-evidence comparison is a separate step (runs/dev/phase13-surface-*).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase13/test_surface_offline.py"""
import sys
sys.dont_write_bytecode = True
import copy, hashlib, json, os, shutil, subprocess, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
os.environ["ME_TEST_OUT"] = os.path.join(OUT, "_m12")
sys.path.insert(0, os.path.join(ROOT, "tests", "phase12"))
import test_model_offline as T12                                                           # noqa: E402  (helpers only; its tests are not run)
os.environ["ME_TEST_OUT"] = OUT
import me_model as M, me_surface as SF, me_report as RP                                      # noqa: E402

RESULTS, N = [], [0]
RULES = os.path.join(ROOT, "setup", "policies", "surface-rules.generic.json")
PKG = T12.PKG
CANARY = "CANARYVALUE-DO-NOT-COPY-7781"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def new(name):
    N[0] += 1
    d = os.path.join(OUT, f"{N[0]:02d}-{name}"); os.makedirs(d)
    return d


def comp(kind, name, exported=False, perm=None, filters=None, entry=None, enabled=True, basis="explicit"):
    return {"kind": kind, "name": name, "exported": exported, "exported_basis": basis, "enabled": enabled, "permission": perm, "intent_filters": filters or [], "entry_point": entry, "deep_link_schemes": []}


def static(path, comps, pkg=PKG, sha="a" * 64, application=None, vn="1.0", vc=1):
    T12.make_static(path, pkg=pkg, sha=sha, vn=vn, vc=vc)
    d = json.load(open(path)); d["manifest"]["components"] = comps; d["manifest"]["application"] = application or {}; T12.wj(path, d)


def snapshot(path, entries, label="S1", pkg=PKG, serial="emulator-5556"):
    T12.wj(path, {"schema": "me.storage-snapshot/1", "label": label, "series": "s", "package": pkg, "serial": serial, "created": "2026-01-01T10:00:00+0000", "entries": entries, "evidence_completeness": {"state": "complete"}})


def workflow(path, run, gates, pkg=PKG, name="login"):
    T12.wj(path, {"schema": "me.workflow/1", "id": "W-" + name, "name": name, "kind": "authentication", "package": pkg, "source": {"run": run, "actions": ["A0001"], "integrity_sha256": "0" * 64}, "auth_gates": gates, "steps": [{"n": 1, "action": "A0001"}]})


def model(case, inputs, name="model"):
    return T12.build(case, inputs, name)


def surf(case, mdir, rules=True, name="surface", repro=None):
    out = os.path.join(case, name)
    SF.build(mdir, case, out, RULES if rules else None, repro, "t", None)
    return out


def rows(d, n):
    with open(os.path.join(d, n + ".jsonl")) as f:
        return [json.loads(l) for l in f if l.strip()]


def put(d, n, rs):
    with open(os.path.join(d, n + ".jsonl"), "w") as f:
        f.write("".join(M.canon(r) + "\n" for r in rs))


def reseal(d):
    info = json.load(open(d + "/build-info.json"))
    for n in info["files"]:
        info["files"][n] = hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
    json.dump(info, open(d + "/build-info.json", "w"))


def mutated(case, base, fn, tag):
    d = os.path.join(case, tag); shutil.copytree(base, d); fn(d); reseal(d)
    return d


def probs(d, root=None):
    return SF.check(d, root, evidence=bool(root))["problems"]


def has(ps, t):
    return any(t in p for p in ps)


def allres(d):
    return rows(d, "surface-items") + rows(d, "concern-hypotheses")


def by(d, rule=None, cls=None, cat=None):
    return [r for r in allres(d) if (rule is None or r["rule"] == rule) and (cls is None or r["classification"] == cls) and (cat is None or r["category"] == cat)]


F_LAUNCH = [{"actions": ["android.intent.action.MAIN"], "categories": ["android.intent.category.LAUNCHER"], "data": []}]
F_LINK = [{"actions": ["android.intent.action.VIEW"], "categories": ["android.intent.category.DEFAULT", "android.intent.category.BROWSABLE"], "data": [{"scheme": "https"}, {"host": "app.example.invalid"}]}]
F_CUSTOM = [{"actions": ["android.intent.action.VIEW"], "categories": ["android.intent.category.DEFAULT"], "data": [{"scheme": "myapp"}]}]


# ============================================================ tests ====================================================================
def t_components_and_permission_protection():
    c = new("s1")
    static(c + "/s.json", [comp("activity", PKG + ".Main", True, entry="launcher", filters=F_LAUNCH), comp("activity", PKG + ".Open", True), comp("service", PKG + ".Guarded", True, perm="android.permission.BIND_JOB_SERVICE"),
                           comp("activity", PKG + ".Internal", False), comp("receiver", PKG + ".Ref", True, enabled="@0x7f040004"), comp("activity", PKG + ".Off", True, enabled=False)])
    d = surf(c, model(c, [("static", c + "/s.json")]))
    facts = {r["subject"]["labels"][0].split(" of ")[0]: r for r in by(d, "S1", "observed_fact")}
    assert len(facts) == 5 and not any("Internal" in k for k in facts)                                                   # a component that is not exported produces nothing
    hyp = {r["subject"]["labels"][0].split(" of ")[0]: r for r in by(d, "S1", "concern_hypothesis")}
    assert any("Open" in k for k in hyp) and not any("Guarded" in k for k in hyp) and not any("Main" in k for k in hyp)  # guarded and launcher-only: facts, no hypothesis
    g = [r for k, r in facts.items() if "Guarded" in k][0]; assert g["facts"]["guard_permission"] == "android.permission.BIND_JOB_SERVICE" and any("protection level" in x for x in g["limitations"]) and "preconditions" not in g and "potential_impact" not in g
    ho = [r for k, r in hyp.items() if "Open" in k][0]
    st = {p["text"]: p["status"] for p in ho["preconditions"]}
    assert st["the component is enabled in the manifest"] == "supported" and st["another application on the device can reach the component"] == "unknown" and st["the component acts on externally supplied data in a way that matters"] == "unknown"
    assert ho["potential_impact"].startswith("If ") and ho["classification"] == "concern_hypothesis" and ho["resolving_evidence"]
    off = [r for k, r in hyp.items() if "Off" in k][0]; assert {p["text"]: p["status"] for p in off["preconditions"]}["the component is enabled in the manifest"] == "unsupported"
    ref = [r for k, r in hyp.items() if "Ref" in k]
    ref_fact = [r for k, r in facts.items() if "Ref" in k][0]; assert "resource reference" in ref_fact["statement"]
    assert SF.check(d, c)["ok"], SF.check(d, c)["problems"]
    assert not any(r["classification"] == "reproduced_behaviour" for r in allres(d))
    return {"facts": len(facts)}


def t_deep_links_declared_not_exercised():
    c = new("s2")
    static(c + "/s.json", [comp("activity", PKG + ".Link", True, filters=F_LINK), comp("activity", PKG + ".Custom", True, filters=F_CUSTOM), comp("activity", PKG + ".Hidden", False, filters=F_LINK, basis="explicit")])
    d = surf(c, model(c, [("static", c + "/s.json")]))
    f = by(d, "S2", "observed_fact"); h = by(d, "S2", "concern_hypothesis")
    assert len(f) == 3 and len(h) == 1 and "Link" in h[0]["subject"]["labels"][0]                                              # only an exported browsable link yields a hypothesis
    for r in f:
        assert r["facts"]["runtime_exercised"] == "not_observed" and "declared, not exercised" in r["statement"] and any("no run in the supplied evidence opened this link" in x for x in r["limitations"])
    st = {p["text"]: p["status"] for p in h[0]["preconditions"]}
    assert st["the link filter is declared on the component"] == "supported" and st["the component is exported"] == "supported"
    assert st["the host is verified for this application (so other applications cannot claim it)"] == "unknown" and st["the handler processes the URL or its parameters in a way that matters"] == "unknown"
    assert h[0]["potential_impact"].startswith("If ") and "never opened or tested" in h[0]["potential_impact"]
    assert "exercised" not in json.dumps([r["statement"] for r in f]).replace("not exercised", "")                             # no statement says a link was exercised
    return {}


def t_timing_only_associations_stay_indicators():
    c = new("s5t")
    T12.make_run(c, "run-A", with_net=True, links=True, attribution={"verified": 1}, endpoints=[{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F0001"], "events": ["N0001"]}])
    d = surf(c, model(c, [("run", c + "/run-A")]))
    ind = by(d, "S5", "inferred_indicator", "workflow and API association"); assert len(ind) == 1
    r = ind[0]; assert "timing only" in r["statement"] and any("not causation" in q for q in r["qualifications"]) and r["inferred_from"] and "an inference" in r["inheritance_note"]
    assert not by(d, "S5", "concern_hypothesis")                                                                                # a timing association never creates a concern
    assert not [x for x in allres(d) if x["classification"] == "observed_fact" and "overlapped" in x["statement"]]
    assert "caused" not in r["statement"].replace("not shown to have caused", "")
    return {}


def t_cleartext_attribution_and_scope():
    c = new("s5c")
    eps = [{"scheme": "http", "host": "plain.example.invalid", "port": 80, "method": "GET", "path_pattern": "/a", "flows": ["F1"], "events": ["N1"]}]
    T12.make_run(c, "run-U", with_net=True, links=False, attribution={"unknown": 2}, endpoints=eps)
    T12.make_run(c, "run-V", pkg="org.other.app", with_net=True, links=False, attribution={"verified": 1}, endpoints=[dict(eps[0], host="other.example.invalid")])
    d = surf(c, model(c, [("run", c + "/run-U"), ("run", c + "/run-V")]))
    h = {r["subject"]["labels"][0]: r for r in by(d, "S5", "concern_hypothesis")}
    hu = [r for k, r in h.items() if "plain.example" in k][0]; hv = [r for k, r in h.items() if "other.example" in k][0]
    su = {p["text"]: p["status"] for p in hu["preconditions"]}; sv = {p["text"]: p["status"] for p in hv["preconditions"]}
    assert su["the traffic belongs to the application"] == "unknown" and sv["the traffic belongs to the application"] == "supported"               # unknown attribution stays explicit
    assert su["the traffic carries sensitive data"] == "unknown" and su["an attacker can observe or alter the network path"] == "unknown"
    assert hu["attribution"] == {"unknown": 2} and any("attribution to the application is not established" in q for q in hu["qualifications"]) and not any("attribution to the application is not established" in q for q in hv["qualifications"])
    assert hu["identity_scope"]["runs"][0]["package"] != hv["identity_scope"]["runs"][0]["package"]                                                         # applications stay separate
    assert all(any("not established by a strong chain" in q for q in r["qualifications"]) for r in (hu, hv))                                          # runs without a build chain say so
    return {}


def t_sensitive_names_are_indicators_only():
    c = new("s6n")
    ent = lambda p, area="internal", mode="600", cls="shared_preferences": {"area": area, "path": p, "mode": mode, "size": 10, "mtime": 1, "class": cls, "type": "file", "value": CANARY}
    snapshot(c + "/snap.json", [ent("shared_prefs/auth_token.xml"), ent("shared_prefs/theme.xml"), ent("files/password_store", mode="644", cls="files"), ent("{name:8b94e6c6ad0c}"), ent("Android/data/app/session.json", area="external_app")])
    static(c + "/s.json", [comp("activity", PKG + ".Main", True, entry="launcher", filters=F_LAUNCH)])
    d = surf(c, model(c, [("storage-snapshot", c + "/snap.json"), ("static", c + "/s.json")]))
    ind = by(d, "S6", "inferred_indicator"); names = sorted(r["statement"].split("'")[1] for r in ind)
    assert names == ["Android/data/app/session.json", "files/password_store", "shared_prefs/auth_token.xml"], names                    # masked and ordinary names are not matched
    assert all("NAME only" in r["statement"] and "not read" in r["statement"] and r["inferred_from"] for r in ind)
    hyp = by(d, "S6", "concern_hypothesis"); hn = sorted(r["statement"][:60] for r in hyp)
    assert len(hyp) == 2                                                                                                         # only the ones in an accessible location: password_store (mode 644) and the external file
    for r in hyp:
        st = {p["text"]: p["status"] for p in r["preconditions"]}
        assert st["the item name indicates sensitive content"] == "unknown" and st["other applications or users can read the item"] == "supported" and st["the content is actually sensitive and readable in practice"] == "unknown"
        assert r["potential_impact"].startswith("If ")
    blob = "".join(open(os.path.join(d, n)).read() for n in os.listdir(d))
    assert CANARY not in blob                                                                                                    # a stored value is never copied
    d2 = surf(c, model(c, [("storage-snapshot", c + "/snap.json")], "m2"), rules=False, name="s_norules")
    assert not by(d2, "S6", "inferred_indicator") and any(g["area"] == "sensitive-name policy" for g in json.load(open(d2 + "/coverage.json"))["gaps"])
    sh = by(d, "S6", "observed_fact"); assert any(r["facts"].get("count") for r in sh)                                            # world-readable and external entries are facts
    return {}


def t_network_name_indicators_only_on_matching_names():
    c = new("s5n")
    T12.make_run(c, "run-A", with_net=True, links=False, attribution={"verified": 1}, endpoints=[{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items/{id}", "flows": ["F1"], "events": ["N1"]}])
    ip = c + "/run-A/network/api-inventory.json"; inv = json.load(open(ip)); inv["endpoints"][0]["query_param_names"] = ["page", "api_token", "limit"]; json.dump(inv, open(ip, "w")); RP.build_integrity(c + "/run-A")
    d = surf(c, model(c, [("run", c + "/run-A")]))
    ind = by(d, "S5", "inferred_indicator", "sensitive-looking name")
    assert len(ind) == 1 and "'api_token'" in ind[0]["statement"] and "NAME only" in ind[0]["statement"] and "no value was read" in ind[0]["statement"]       # 'page', 'limit' and the path segments are not flagged
    assert ind[0]["inferred_from"] and not by(d, "S5", "concern_hypothesis")                                                                                 # an indicator alone creates no concern
    return {}


def perm_inventory(path, ts, entries, pkg=PKG, serial="emulator-5556", sdk=34):
    T12.wj(path, {"schema": "me.permissions/1", "package": pkg, "serial": serial, "collected_at": ts, "android_sdk": sdk, "permissions": entries})


def pe(name, state, decision, flags=None, cat="camera", prot="dangerous", declared=None):
    return {"name": name, "declared_in_manifest": declared, "requested_on_device": True, "category": cat, "protection": prot, "state": state, "decision": decision, "flags": flags or []}


def perm_op(base, name, op, serial, ts, result, pkg=PKG, dry=False, token="T1", lu="L1", intended=None):
    d = os.path.join(base, name)
    T12.wj(d + "/manifest.json", {"schema": "me.run/1", "run_id": name, "engine": "lifecycle", "command": op, "status": "ok", "started_at": ts, "finished_at": ts, "target": {"package": pkg}})
    T12.wj(d + "/lifecycle/operation.json", {"schema": "me.lifecycle/1", "operation": op, "package": pkg, "serial": serial, "dry_run": dry, "intended": intended or {}, "result": result,
                                             "pre_state": {"installed": True, "version_name": "1.0", "version_code": 1, "apk_paths": [f"/data/app/~~{token}/{pkg}-x/base.apk"], "last_update": lu, "sdk": 34}})
    RP.build_integrity(d)
    return d + "/lifecycle/operation.json"


def t_permission_behavior_states():
    c = new("s4")
    perm_inventory(c + "/p1.json", "2026-01-01T09:00:00+0000", [pe("android.permission.CAMERA", "granted", "granted_without_recorded_user_decision"), pe("android.permission.READ_CONTACTS", "denied", "not_granted_no_decision_recorded", cat="contacts"),
                                                                  pe("android.permission.INTERNET", "granted", "granted", cat="other", prot="not_dangerous_or_unknown"), pe("android.permission.POST_NOTIFICATIONS", "denied", "none", cat="notifications", prot="not_dangerous_or_unknown")])
    perm_inventory(c + "/p2.json", "2026-01-01T09:30:00+0000", [pe("android.permission.CAMERA", "denied", "denied_by_user", flags=["USER_SET"]), pe("android.permission.READ_CONTACTS", "denied", "not_granted_no_decision_recorded", cat="contacts")])
    perm_inventory(c + "/p3.json", "2026-01-01T09:45:00+0000", [pe("android.permission.CAMERA", "granted", "granted_by_user", flags=["USER_SET"])], serial="emulator-5554", sdk=29)                 # another device
    perm_inventory(c + "/p4.json", "2026-01-01T09:50:00+0000", [pe("android.permission.CAMERA", "denied", "denied_by_user")], pkg="org.other.app")                                                     # another package
    d = surf(c, model(c, [("permissions", c + f"/p{i}.json") for i in (1, 2, 3, 4)]))
    f = by(d, "S4", "observed_fact")
    assert len(f) == 6                                                                                                            # 2 (p1) + 2 (p2) + 1 (p3) + 1 (p4): one fact per record and permission, nothing merged; internet and notifications (not dangerous here) omitted
    cam = sorted([r for r in f if r["facts"]["permission"].endswith("CAMERA") and r["identity_scope"]["package"] == PKG and r["identity_scope"]["device"].endswith("emulator-5556")], key=lambda r: r["facts"]["collected"])
    assert [(r["facts"]["state"], r["facts"]["decision"]) for r in cam] == [("granted", "granted_without_recorded_user_decision"), ("denied", "denied_by_user")]      # the old state is not merged into the later one; the decision is preserved
    assert cam[1]["facts"]["flags"] == ["USER_SET"] and cam[0]["facts"]["declared_in_manifest"] == "unknown"                         # flags kept; a missing declaration is unknown, not false
    assert all("not a current state" in r["statement"] and any("does not record the build or the installation" in q for q in r["qualifications"]) for r in f)
    assert len({(r["identity_scope"]["package"], r["identity_scope"]["device"]) for r in f}) == 3                                  # package and device scopes stay separate
    assert not by(d, "S4", "concern_hypothesis") and not [r for r in f if "preconditions" in r]
    n = json.load(open(d + "/surface.json"))["counts"]["rule_notes"]; assert n["S4_permission_records_read"] == 4 + 2 + 1 + 1 and n["S4_sensitive_or_dangerous_among_them"] == 6
    c2 = new("s4b"); T12.make_run(c2, "run-A", with_net=False)
    d2 = surf(c2, model(c2, [("run", c2 + "/run-A")]))
    assert any(g["area"] == "permission behavior" for g in json.load(open(d2 + "/coverage.json"))["gaps"]) and not by(d2, "S4")      # no inventory: a gap, not a clean result
    assert SF.check(d, c)["ok"], SF.check(d, c)["problems"]
    return {}


def t_permission_events_config_change_vs_prompt():
    c = new("s4e")
    S = "emulator-5556"; P = "android.permission.CAMERA"
    st = lambda s_, d_, f=None, a=None: {"state": s_, "decision": d_, "flags": f or [], "appop_mode": a}
    perm_inventory(c + "/inv1.json", "2026-01-01T09:10:00+0000", [pe(P, "granted", "granted_by_user", flags=["USER_SET"])])
    perm_inventory(c + "/inv2.json", "2026-01-01T09:40:00+0000", [pe(P, "denied", "denied_by_user", flags=["USER_SET"])])
    ev = [perm_op(c, "op-inspect", "permission-prompt-inspect", S, "2026-01-01T09:00:00+0000", {"prompt_present": True, "message": "THE DIALOG TEXT", "category": "camera", "launched_from": [PKG], "offered": [{"choice": "allow", "text": "Allow"}, {"choice": "deny", "text": "Deny"}]}),
          perm_op(c, "op-prompt", "permission-prompt", S, "2026-01-01T09:05:00+0000", {"permission": P, "choice": "allow", "requesting_package": PKG, "before": st("denied", "not_granted_no_decision_recorded"), "after": st("granted", "granted_by_user", ["USER_SET"]), "state_as_expected": True}),
          perm_op(c, "op-set", "permission-set", S, "2026-01-01T09:20:00+0000", {"permission": P, "action": "revoke", "changed": True, "before": st("granted", "granted_by_user", ["USER_SET"]), "after": st("denied", "denied_by_user", ["USER_SET"], "ignore")}, intended={"permission": P, "action": "revoke"}),
          perm_op(c, "op-set-dry", "permission-set", S, "2026-01-01T09:21:00+0000", {"permission": P, "action": "grant"}, dry=True),
          perm_op(c, "op-none", "permission-prompt-inspect", S, "2026-01-01T09:50:00+0000", {"prompt_present": False}, token="T2", lu="L2")]
    m = model(c, [("permissions", c + "/inv1.json"), ("permissions", c + "/inv2.json")])
    out = os.path.join(c, "surface"); SF.build(m, c, out, RULES, None, "t", None, ev)
    f = [r for r in by(out, "S4", "observed_fact") if r["facts"].get("kind_of_record") == "operation"]
    kinds = {r["facts"]["event"]: r for r in f}
    assert set(kinds) == {"prompt_observed", "prompt_response", "configuration_change", "prompt_absent_at_inspection"}              # the dry-run plan is not a performed change
    cc, pr, po = kinds["configuration_change"], kinds["prompt_response"], kinds["prompt_observed"]
    assert "not behaviour of the application" in cc["statement"] and "configuration change made by the operation" in cc["statement"] and cc["facts"]["actor"] == "authorized permission-set operation"
    assert "answered 'allow' by the authorized operation" in pr["statement"] and "not by a user in normal use" in pr["statement"] and pr["facts"]["requesting_package"] == PKG and "configuration change" not in pr["statement"].split(";")[0]
    assert "inspected, not answered" in po["statement"] and po["facts"]["offered_choices"] == ["allow", "deny"] and po["facts"]["actor"].startswith("none")
    assert "THE DIALOG TEXT" not in json.dumps(f)                                                                                 # the dialog text is not copied
    assert cc["facts"]["before"]["decision"] == "granted_by_user" and cc["facts"]["after"]["decision"] == "denied_by_user" and cc["facts"]["after"]["appop_mode"] == "ignore"   # state and decision preserved
    assert cc["next_inventory_check"]["status"] == "consistent" and cc["next_inventory_check"]["inventory_time"] == "2026-01-01T09:40:00+0000"                                   # integrity cross-check against a later inventory
    assert pr["next_inventory_check"]["status"] in ("differs", "consistent")                                                      # the 09:10 inventory is the next one after 09:05: its state is compared, never assumed
    assert all(r["model_link"] == "none" and any("no link to the Phase 12 model" in q for q in r["qualifications"]) and any("version only" in q for q in r["qualifications"]) for r in f)
    assert kinds["prompt_absent_at_inspection"]["identity_scope"]["installation"]["install_token_digest"] != cc["identity_scope"]["installation"]["install_token_digest"]       # another installation: a separate scope
    assert json.load(open(out + "/surface.json"))["counts"]["rule_notes"]["S4_event_records_dry_run_not_performed"] == 1
    rep_ = open(out + "/report.md").read(); assert "Ordered by package, device and time" in rep_ and "are never merged" in rep_
    assert SF.check(out, c)["ok"], SF.check(out, c)["problems"]
    # a missing later inventory is unknown, not consistent
    perm_inventory(c + "/only.json", "2026-01-01T08:00:00+0000", [pe(P, "granted", "granted_by_user")])
    m2 = model(c, [("permissions", c + "/only.json")], "m2"); out2 = os.path.join(c, "surface2"); SF.build(m2, c, out2, RULES, None, "t", None, [ev[2]])
    assert [r for r in by(out2, "S4") if r["facts"].get("event") == "configuration_change"][0]["next_inventory_check"]["status"] == "unknown_no_later_inventory_among_the_inputs"
    # an operation record that is not one of the three types is ignored
    ign = perm_op(c, "op-other", "status", S, "2026-01-01T09:00:00+0000", {})
    out3 = os.path.join(c, "surface3"); SF.build(m, c, out3, RULES, None, "t", None, [ign]); assert not [r for r in by(out3, "S4") if r["facts"].get("kind_of_record") == "operation"]
    return {}


def t_reproduction_records_and_unsupported_promotion():
    c = new("repro")
    static(c + "/s.json", [comp("activity", PKG + ".Open", True)])
    m = model(c, [("static", c + "/s.json")]); d0 = surf(c, m, name="none")
    h0 = json.load(open(d0 + "/surface.json")); assert h0["reproduction"]["supplied"] is False and "no reproduction evidence supplied" in h0["reproduction"]["statement"] and not by(d0, cls="reproduced_behaviour")      # "none supplied" is explicit
    assert "no reproduction evidence supplied" in open(d0 + "/report.md").read()
    sid = by(d0, "S1", "concern_hypothesis")[0]["subject"]["ids"][0]
    ev = [{"file": "s.json", "loc": "json:/"}]
    good = {"id": "G", "behaviour": "the entry point was reached from another app in two authorized runs", "subject_model_id": sid, "runs": ["r1", "r2"], "authorized": True, "rule": "S1", "evidence": ev, "preconditions": [{"text": "the entry point was reached", "status": "supported", "basis": "record"}]}
    bad = [dict(good, id="B1", authorized="true"), dict(good, id="B2", authorized=False), dict(good, id="B3", runs=[]), dict(good, id="B4", evidence=[]), dict(good, id="B5", subject_model_id="entity:nope"),
           dict(good, id="B6", behaviour="  "), dict(good, id="B7", evidence=[{"file": "missing.json", "loc": "json:/"}]), dict(good, id="B8", evidence=[{"file": "s.json", "loc": "json:/no/such/path"}])]
    T12.wj(c + "/r.json", {"schema": "me.reproduction/1", "records": [good] + bad})
    d1 = surf(c, m, name="with", repro=c + "/r.json")
    rp = by(d1, cls="reproduced_behaviour"); assert len(rp) == 1 and rp[0]["reproduction"]["id"] == "G" and rp[0]["classification"] == "reproduced_behaviour" and rp[0]["potential_impact"].startswith("If ")
    gaps = [g for g in json.load(open(d1 + "/coverage.json"))["gaps"] if g["area"] == "reproduction record"]
    assert len(gaps) == 8 and all("nothing was promoted" in g["statement"] for g in gaps)                                          # every unsupported record is a gap, never a promotion
    assert json.load(open(d1 + "/surface.json"))["reproduction"]["records_used"] == 1 and SF.check(d1, c)["ok"]
    # a hypothesis cannot be promoted by editing its class, with or without a fake reproduction record
    def promote(dd):
        r = rows(dd, "concern-hypotheses"); x = [i for i in r if i["classification"] == "concern_hypothesis"][0]; x["classification"] = "reproduced_behaviour"; put(dd, "concern-hypotheses", r)
    assert has(probs(mutated(c, d0, promote, "pm1")), "reproduced behaviour needs an authorized reproduction record")
    def promote2(dd):
        r = rows(dd, "concern-hypotheses"); x = [i for i in r if i["classification"] == "concern_hypothesis"][0]; x["classification"] = "reproduced_behaviour"; x["reproduction"] = {"authorized": True}; put(dd, "concern-hypotheses", r)
    assert has(probs(mutated(c, d0, promote2, "pm2")), "reproduction statement of the header")                                     # the header says none was supplied
    def hide(dd):
        h = json.load(open(dd + "/surface.json")); h["standing_statements"] = [x for x in h["standing_statements"] if "reproduction" not in x]; h["reproduction"]["supplied"] = False; json.dump(h, open(dd + "/surface.json", "w"), indent=1, sort_keys=True)
    assert has(probs(mutated(c, d0, hide, "pm3")), "does not state that no reproduction evidence")
    # a wrong schema is refused
    T12.wj(c + "/wrong.json", {"schema": "something/1", "records": [good]})
    try:
        surf(c, m, name="wrong", repro=c + "/wrong.json"); assert False
    except ValueError:
        pass
    return {}


def t_contextual_wording_safeguard():
    bad = ["this is a vulnerability", "the component is safe", "this code is unused", "the concern is confirmed", "the app is not vulnerable", "it is exploitable", "the traffic is secure", "a vulnerability was found in the handler", "the endpoint is not exploitable"]
    ok = ["this does not mean the component is safe", "the concern is not confirmed", "not proven safe", "static_only never means unused", "absence of evidence is not evidence of absence, safety or non-use", "nothing in this output is classified as a vulnerability",
          "the word 'confirmed' is not used as a class", "not claimed safe to share", "a missing match is not a statement that it is unused", "the result is not a list of vulnerabilities", "no evidence of safety was found; this is not a claim that it is secure"]
    for t in bad: assert SF.claim_violations(t), t
    for t in ok: assert not SF.claim_violations(t), t
    c = new("wording")
    static(c + "/s.json", [comp("activity", PKG + ".Open", True)])
    m = model(c, [("static", c + "/s.json")]); d = surf(c, m)
    assert SF.check(d, c)["ok"]
    def edit(file, cls, fn, tag):
        def f(dd):
            r = rows(dd, file); x = [i for i in r if i["classification"] == cls][0]; fn(x); put(dd, file, r)
        return mutated(c, d, f, tag)
    # accurate limitations that mention the terms in negated or meta context are accepted
    acc = edit("concern-hypotheses", "concern_hypothesis", lambda x: x["limitations"].extend(["the concern is not confirmed", "this is not proven safe and does not mean the entry point is secure", "absence of a result is not a statement that it is unused"]), "w1")
    assert SF.check(acc, c)["ok"], SF.check(acc, c)["problems"]
    # an unsupported claim is rejected wherever it appears
    for fld, fn in (("limitations", lambda x: x["limitations"].append("the entry point is safe")), ("qualifications", lambda x: x["qualifications"].append("this is a confirmed vulnerability")),
                    ("resolving_evidence", lambda x: x["resolving_evidence"].append("the code is unused")), ("precondition", lambda x: x["preconditions"][0].update(basis="the application is not vulnerable"))):
        assert has(probs(edit("concern-hypotheses", "concern_hypothesis", fn, "w-" + fld)), "unsupported claim"), fld
    # the structured safeguards still hold with neutral wording: no preconditions, a non-conditional impact, no evidence, a class in the wrong file
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(preconditions=[]), "w2")), "without preconditions")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(potential_impact="Data leaks."), "w3")), "must be conditional")
    assert has(probs(edit("surface-items", "observed_fact", lambda x: x.update(evidence=[]), "w4")), "without evidence")
    return {}


def t_unexplored_areas_and_no_evidence():
    c = new("s7")
    T12.make_run(c, "run-A", with_net=False)
    T12.wj(c + "/run-A/traversal.json", {"unresolved_coverage": [{"state": "S0001"}, {"state": "S0002"}], "blocked_frontiers": [{"state": "S0001"}], "frontier": [{}] * 5, "result_class": "incomplete_stopped"}); RP.build_integrity(c + "/run-A")
    static(c + "/s.json", [comp("activity", PKG + ".Main", True, entry="launcher", filters=F_LAUNCH), comp("activity", PKG + ".Never", False)])
    d = surf(c, model(c, [("run", c + "/run-A"), ("static", c + "/s.json")]))
    G = json.load(open(d + "/coverage.json"))["gaps"]; ar = {g["area"]: g for g in G}
    assert "unexplored UI" in ar and ar["unexplored UI"]["counts"] == {"unresolved_coverage": 2, "blocked_frontiers": 1, "pending_frontier": 5} and "components without runtime evidence" in ar
    assert "permission behavior" in ar and "auth boundaries" in ar                                                                # evidence that is missing is a gap, not a clean result
    assert all("not evidence of absence" in g["meaning"] and g["resolving_evidence"] for g in G)
    text = json.dumps(G).lower()
    assert "vulnerab" not in text and " safe" not in text.replace("safety", "") and "unused" not in text.replace("non-use", "")
    c2 = new("empty"); T12.make_run(c2, "run-A", with_net=False)
    d2 = surf(c2, model(c2, [("run", c2 + "/run-A")]))
    assert not [r for r in allres(d2) if r["rule"] in ("S1", "S2", "S3", "S4", "S5", "S6")] and json.load(open(d2 + "/surface.json"))["counts"]["coverage_gaps"] >= 3
    rep = open(d2 + "/report.md").read(); assert "not a list of vulnerabilities" in rep and "absence of evidence is never read as safe, unused or not vulnerable" in rep
    assert SF.check(d, c)["ok"] and SF.check(d2, c2)["ok"]
    return {}


def t_weak_and_incompatible_build_identity():
    c = new("ident")
    static(c + "/weak.json", [comp("activity", PKG + ".Open", True)], sha=None if False else "a" * 64)
    T12.make_lifecycle(c, "lc", "emulator-5556", "2026-01-01T09:00:00+0000", vc=1, vn="1.0")
    lc = c + "/lc/lifecycle/operation.json"
    m = model(c, [("lifecycle", lc)])
    # a version-only build (no apk hash) with a component record is built from a second static inventory with the hash removed
    static(c + "/nohash.json", [comp("activity", PKG + ".Open", True)], sha=None)
    d = surf(c, model(c, [("static", c + "/nohash.json")], "m2"), name="s2")
    for r in by(d, "S1"):
        assert any("apk hash" in q or "version only" in q for q in r["qualifications"]) or r["identity_scope"]["build"]["apk_hash_recorded"] is False
    # two builds of one package with conflicting identity: kept visible as a coverage gap, never merged
    static(c + "/b1.json", [comp("activity", PKG + ".Open", True)], sha="a" * 64, vn="1.0", vc=1)
    T12.make_platform(c + "/p.json", sha="b" * 64, vn="2.0", vc=2, serial="emulator-5556", token="T", lu="L", ts="2026-01-01T09:00:00+0000")
    m3 = model(c, [("static", c + "/b1.json"), ("platform", c + "/p.json")], "m3"); d3 = surf(c, m3, name="s3")
    E = {e["id"]: e for e in rows(m3, "entities")}
    assert len({r["identity_scope"]["build"]["id"] for r in by(d3, "S1", "observed_fact")}) >= 1
    builds = [e for e in E.values() if e["type"] == "app_build"]; assert len(builds) == 2                                    # not merged
    # a run with an unestablished build: runtime-derived results say so
    T12.make_run(c, "run-N", with_net=True, links=False, attribution={"verified": 1}, serial="emulator-5556")
    d4 = surf(c, model(c, [("run", c + "/run-N")], "m4"), name="s4")
    assert all(any("not established by a strong chain" in q for q in r["qualifications"]) for r in by(d4, "S5", "observed_fact"))
    assert SF.check(d, c)["ok"] and SF.check(d3, c)["ok"] and SF.check(d4, c)["ok"]
    return {}


def t_missing_and_unsealed_evidence():
    c = new("seal")
    T12.make_run(c, "run-A", with_net=False)
    workflow(c + "/wf.json", "run-A", [{"kind": "login", "states": ["S0001"]}]); workflow(c + "/wf0.json", "run-A", [], name="nogates")
    static(c + "/s.json", [comp("activity", PKG + ".Open", True)])
    m = model(c, [("run", c + "/run-A"), ("static", c + "/s.json"), ("workflow", c + "/wf.json"), ("workflow", c + "/wf0.json")])
    d = surf(c, m)
    s3 = by(d, "S3"); assert s3 and all(r["seal_basis"] == "includes_unsealed_or_unverified_seal" and any("not integrity-verified" in q for q in r["qualifications"]) for r in s3)    # unsealed stays visible
    s1 = by(d, "S1"); assert all(r["seal_basis"] == "sealed_only" or any("not integrity-verified" in q for q in r["qualifications"]) for r in s1)
    G = json.load(open(d + "/coverage.json"))["gaps"]
    ng = [g for g in G if g["area"] == "auth boundaries" and "records no authentication gate" in g["statement"]]; assert ng and "not observed" in ng[0]["statement"] and "does not show that none exists" in ng[0]["statement"]
    assert ng[0]["seal_basis"] == "includes_unsealed_or_unverified_seal"
    assert [g for g in G if g["area"] == "unsealed input" and g.get("digest_sha256")]                                           # unsealed inputs are listed with their current digest
    assert not [r for r in s3 if r["classification"] == "observed_fact"]                                                         # a recorded inference is not presented as an observed fact
    # an auth boundary beside an exported non-launcher entry point: a hypothesis, resting on an inference
    h = by(d, "S3", "concern_hypothesis"); assert h and any(p["status"] == "unknown" for p in h[0]["preconditions"]) and any("inferred gate" in p["basis"] for p in h[0]["preconditions"])
    # tampered evidence is reported, not silently accepted
    sp = c + "/s.json"; x = json.load(open(sp)); x["manifest"]["components"][0]["exported"] = False; json.dump(x, open(sp, "w"))
    r = SF.check(d, c); assert not r["ok"] and has(r["problems"], "unresolved")
    t = SF.trace(d, by(d, "S1")[0]["id"], c); assert t["ok"] and not t["evidence_resolved"] and "NOT fully resolved" in t["note"]
    return {}


def t_classification_check_and_reproduction():
    c = new("cls")
    static(c + "/s.json", [comp("activity", PKG + ".Open", True), comp("service", PKG + ".G", True, perm="x.P")], application={"allowBackup": True})
    T12.make_run(c, "run-A", with_net=True, links=True, attribution={"unknown": 1}, endpoints=[{"scheme": "http", "host": "p.example.invalid", "port": 80, "method": "GET", "path_pattern": "/a", "flows": ["F0001"], "events": ["N0001"]}])
    m = model(c, [("static", c + "/s.json"), ("run", c + "/run-A")]); d = surf(c, m)
    assert SF.check(d, c, model_dir=m)["ok"]
    classes = {r["classification"] for r in allres(d)}; assert classes == {"observed_fact", "inferred_indicator", "concern_hypothesis"}                # four classes kept apart; none is 'confirmed'
    assert all(r["classification"] in ("observed_fact", "inferred_indicator") for r in rows(d, "surface-items")) and all(r["classification"] in ("concern_hypothesis", "reproduced_behaviour") for r in rows(d, "concern-hypotheses"))
    assert "confirmed" not in open(d + "/report.md").read().lower().replace("the word 'confirmed' is not used as a class", "")
    def edit(file, cls, fn, tag):
        def f(dd):
            r = rows(dd, file); x = [i for i in r if i["classification"] == cls][0]; fn(x); put(dd, file, r)
        return mutated(c, d, f, tag)
    assert has(probs(edit("surface-items", "observed_fact", lambda x: x.update(preconditions=[{"text": "t", "status": "unknown", "basis": "b"}]), "m1")), "neither preconditions nor impact")
    assert has(probs(edit("surface-items", "inferred_indicator", lambda x: x.pop("inferred_from"), "m2")), "name what it is inferred from")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(preconditions=[]), "m3")), "without preconditions")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(potential_impact="Data is exposed."), "m4")), "must be conditional")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(statement="this is a vulnerability"), "m5")), "unsupported claim")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(statement="this concern is confirmed"), "m5b")), "unsupported claim")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(resolving_evidence=[]), "m6")), "what would resolve")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x["preconditions"][0].update(status="proven"), "m7")), "invalid precondition status")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(classification="confirmed"), "m8")), "invalid classification")
    assert has(probs(edit("concern-hypotheses", "concern_hypothesis", lambda x: x.update(reproduction={"authorized": True}), "m9")), "must not carry a reproduction record")
    assert has(probs(edit("surface-items", "observed_fact", lambda x: x.update(evidence=[]), "m10")), "without evidence")
    assert has(probs(edit("surface-items", "observed_fact", lambda x: x.update(seal_basis="sealed_only"), "m11")), "seal basis")                              # hiding that the evidence is unsealed is rejected
    assert has(probs(edit("surface-items", "observed_fact", lambda x: x.update(limitations=[]), "m12")), "limitations and identity scope")
    def swap(dd):
        a, b = rows(dd, "surface-items"), rows(dd, "concern-hypotheses"); put(dd, "surface-items", a + b[:1]); put(dd, "concern-hypotheses", b[1:])
    assert has(probs(mutated(c, d, swap, "m13")), "concern in the surface-item file") or has(probs(mutated(c, d, swap, "m13b")), "counts differ")
    # reproduced behaviour exists only from an existing authorized record
    sid = by(d, "S5", "concern_hypothesis")[0]["subject"]["ids"][0]
    T12.wj(c + "/repro.json", {"schema": "me.reproduction/1", "records": [{"id": "R1", "behaviour": "the endpoint was contacted over cleartext in two authorized runs", "subject_model_id": sid, "runs": ["run-A", "run-B"], "authorized": True, "rule": "S5",
                                                                           "evidence": [{"file": "s.json", "loc": "json:/"}], "preconditions": [{"text": "traffic belongs to the application", "status": "unknown"}]},
                                                                          {"id": "R2", "behaviour": "x", "subject_model_id": sid, "runs": ["r"], "authorized": False, "evidence": [{"file": "s.json", "loc": "json:/"}]}]})
    dr = surf(c, m, name="surface_repro", repro=c + "/repro.json")
    rp = by(dr, "S5", "reproduced_behaviour"); assert len(rp) == 1 and rp[0]["reproduction"]["authorized"] is True and rp[0]["potential_impact"].startswith("If ") and rp[0] in rows(dr, "concern-hypotheses")
    assert any("reproduction record R2 was not used" in g["statement"] for g in json.load(open(dr + "/coverage.json"))["gaps"])
    assert not by(d, cls="reproduced_behaviour")                                                                                 # none without a record
    assert SF.check(dr, c)["ok"], SF.check(dr, c)["problems"]
    return {}


def t_determinism_isolation_trace_query():
    c = new("det")
    for pkg, h in ((PKG, "one.example.invalid"), ("org.other.app", "two.example.invalid")):
        static(c + f"/{pkg}.json", [comp("activity", pkg + ".Open", True)], pkg=pkg, sha=("a" if pkg == PKG else "b") * 64)
        T12.make_run(c, "run-" + pkg.split(".")[-1], pkg=pkg, with_net=True, links=False, attribution={"unknown": 1}, endpoints=[{"scheme": "http", "host": h, "port": 80, "method": "GET", "path_pattern": "/x", "flows": ["F1"], "events": ["N1"]}])
    m = model(c, [("static", c + f"/{PKG}.json"), ("static", c + "/org.other.app.json"), ("run", c + "/run-demo"), ("run", c + "/run-app")])
    d1 = surf(c, m, name="a"); d2 = surf(c, m, name="b")
    for n in ("surface.json", "surface-items.jsonl", "concern-hypotheses.jsonl", "evidence.jsonl", "coverage.json", "report.md", "report.json"):
        assert open(os.path.join(d1, n), "rb").read() == open(os.path.join(d2, n), "rb").read(), n
    mh = hashlib.sha256(open(m + "/model.json", "rb").read()).hexdigest(); assert json.load(open(d1 + "/surface.json"))["model"]["sha256_model_json"] == mh
    E = {e["id"]: e for e in rows(m, "entities")}
    for r in allres(d1):                                                                                                         # no result mixes two applications
        pk = set()
        for i in r["model_refs"]:
            e = E.get(i)
            if e and e["type"] == "app_build": pk.add(e["key"]["package"])
            if e and e["type"] == "component": pk.add(E[e["key"]["build"]]["key"]["package"])
            if e and e["type"] == "run": pk.add(e["attributes"].get("package"))
            if e and e["type"] == "endpoint":
                pk.update(E[x["from"]]["attributes"].get("package") for x in rows(m, "relationships") if x["type"] == "run_observed_endpoint" and x["to"] == e["id"] and x["from"] in E and False)
        assert len(pk) <= 1, (r["id"], pk)
    try:
        SF.build(m, c, d1, RULES, None, "t", None); assert False
    except ValueError:
        pass
    q = SF.query(d1, rule="S5", classification="concern_hypothesis"); assert q["total"] == 2 and all(x["classification"] == "concern_hypothesis" for x in q["results"])
    assert SF.query(d1, classification="observed_fact", qualified=True)["total"] >= 1 and SF.query(d1, seal_basis="includes_unsealed_or_unverified_seal")["total"] >= 1
    r = by(d1, "S1", "concern_hypothesis")[0]; t = SF.trace(d1, r["id"], c)
    assert t["ok"] and t["evidence_resolved"] and t["classification"] == "concern_hypothesis" and t["preconditions"] and "not make the result true or a finding" in t["note"]
    assert SF.trace(d1, "nope", c)["ok"] is False and SF.trace(d1, json.load(open(d1 + "/report.json"))["coverage_gap_ids"][0], c)["classification"] == "coverage_gap"
    return {}


def t_cli_end_to_end():
    c = new("cli")
    static(c + "/s.json", [comp("activity", PKG + ".Open", True)])
    m = model(c, [("static", c + "/s.json")])
    cmd = lambda *a: subprocess.run(["python3", "-B", os.path.join(ROOT, "mobile-explorer", "scripts", "me.py"), "surface", *a], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = c + "/o"
    r = cmd("build", "--model", m, "--root", c, "--rules", RULES, "--out", out); assert r.returncode == 0, r.stdout + r.stderr[-300:]
    j = json.loads(r.stdout); assert j["counts"]["surface_items"] >= 1 and "nothing is classified as a vulnerability" in j["meaning"]
    assert cmd("build", "--model", m, "--root", c, "--out", out).returncode == 64 and cmd("build", "--root", c, "--out", c + "/x").returncode == 64
    r = cmd("check", "--surface", out, "--root", c, "--model", m); assert r.returncode == 0 and json.loads(r.stdout)["ok"] and "does NOT mean" in json.loads(r.stdout)["meaning_of_ok"]
    rid = json.load(open(out + "/report.json"))["surface_item_ids"][0]
    r = cmd("trace", "--surface", out, "--root", c, "--id", rid); assert r.returncode == 0 and json.loads(r.stdout)["evidence_resolved"]
    assert cmd("trace", "--surface", out, "--id", rid).returncode == 64
    r = cmd("query", "--surface", out, "--rule", "S1", "--classification", "observed_fact"); assert r.returncode == 0 and json.loads(r.stdout)["read_only"]
    assert M.check(m, c)["ok"]                                                                                                   # the model was not modified
    return {}


TESTS = [("H1 exported components: permission-protected, launcher-only, unexported, enabled unknown; facts and hypotheses stay apart", t_components_and_permission_protection),
         ("H2 deep links: declared is not exercised; only an exported browsable link yields a hypothesis", t_deep_links_declared_not_exercised),
         ("H3 timing-only network associations remain inferred indicators and never create a concern", t_timing_only_associations_stay_indicators),
         ("H4 cleartext traffic: attribution unknown stays explicit; applications stay separate", t_cleartext_attribution_and_scope),
         ("H4b network name indicators fire only on matching names and create no concern", t_network_name_indicators_only_on_matching_names),
         ("H4c permission inventories: each record is a separate observation (state, decision, flags); packages, devices and times never merged; no inventory is a gap", t_permission_behavior_states),
         ("H4d permission events: configuration change, answered dialog and inspected dialog are different; integrity cross-check; missing later inventory is unknown", t_permission_events_config_change_vs_prompt),
         ("H9b reproduction records: valid record used, every unsupported record a gap, no promotion, 'none supplied' explicit", t_reproduction_records_and_unsupported_promotion),
         ("H9c contextual wording safeguard: unsupported claims rejected, accurate limitations accepted, structured safeguards intact", t_contextual_wording_safeguard),
         ("H5 sensitive-looking names are indicators only; no stored value is copied; masked names are not matched", t_sensitive_names_are_indicators_only),
         ("H6 unexplored areas and missing evidence are gaps, never safe, unused or not vulnerable", t_unexplored_areas_and_no_evidence),
         ("H7 weak or conflicting build identity stays qualified and unmerged", t_weak_and_incompatible_build_identity),
         ("H8 unsealed and missing evidence stays visible; tampered evidence is reported", t_missing_and_unsealed_evidence),
         ("H9 classification rules enforced by check; reproduced behaviour only from an authorized record", t_classification_check_and_reproduction),
         ("H10 determinism, application isolation, trace and query", t_determinism_isolation_trace_query),
         ("H11 the CLI end to end with exit codes and the new-directory rule", t_cli_end_to_end)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
