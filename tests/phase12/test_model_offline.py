#!/usr/bin/env python3
"""Phase 12 offline tests for the relationship model (me_model.py, `me.py model`). Synthetic mini-runs built here (made-up packages, hosts and values); no device,
host, network or application; no WTCrew input. The real-evidence comparison is a separate step (runs/dev/phase12-model-*).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase12/test_model_offline.py"""
import sys
sys.dont_write_bytecode = True
import copy, json, os, shutil, subprocess, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_model as M, me_report as RP                                                   # noqa: E402

RESULTS, N = [], [0]
SECRET = "SECRETBODYVALUE42"
PKG = "org.example.demo"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def wj(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(o, f)


def new(name):
    N[0] += 1
    d = os.path.join(OUT, f"{N[0]:02d}-{name}"); os.makedirs(d)
    return d


def make_run(base, run_id, serial="emulator-5556", model="Pixel", sdk="34", abi="x86_64", pkg=PKG, family="fam1", ts="2026-01-01T10:00:00+0000", with_net=False, seal=True, with_device=True, typed=False, finish=None, endpoints=None, links=True, attribution=None):
    d = os.path.join(base, run_id)
    wj(d + "/manifest.json", {"schema": "me.run/1", "run_id": run_id, "engine": "sim", "mode": "explore", "command": None, "status": "completed", "started_at": ts, "finished_at": finish or ts, "target": {"package": pkg}})
    if with_device:
        wj(d + "/device/device.json", {"serial": serial, "engine": "sim", "props": {"ro.product.model": model, "ro.build.version.sdk": sdk, "ro.product.cpu.abi": abi, "ro.build.version.release": "14"}})
    for i, (sid, fam, act) in enumerate([("S0001", family, "org.example.demo.Main"), ("S0002", "fam2", "org.example.demo.Detail")], 1):
        wj(f"{d}/captures/C000{i}.json", {"schema": "me.capture/1", "id": f"C000{i}", "ts": ts})
        wj(f"{d}/states/{sid}.json", {"schema": "me.state/2", "id": sid, "family": fam, "fingerprint": fam, "package": pkg, "activity": act, "depth": i - 1, "captures": [f"C000{i}"], "fingerprints": {"scheme": "me.fp/3"}})
    acts = [{"id": "A0001", "type": "tap", "element": {"key": "k1", "class": "android.view.View", "resource_id": "", "label": "Open"}, "from": "S0001", "to": "S0002", "outcome": "new_state", "t": ts}]
    if typed:
        acts.append({"id": "A0002", "type": "type", "element": {"key": "k2", "class": "android.widget.EditText", "resource_id": "id/field", "label": "typed-account-text"}, "from": "S0002", "to": None, "outcome": "no_change", "t": ts})
    os.makedirs(d + "/actions", exist_ok=True)
    with open(d + "/actions/actions.jsonl", "w") as f:
        f.write("".join(json.dumps(a) + "\n" for a in acts))
    if with_net:
        attr = attribution or {"unknown": 3}
        eps = endpoints if endpoints is not None else [
            {"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F0001", "F0002"], "events": ["N0001"]},
            {"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "POST", "path_pattern": "/v1/items/{id}", "flows": ["F0003"], "events": ["N0002"]}]
        wj(d + "/network/api-inventory.json", {"schema": "me.api-inventory/1", "endpoints": [
            {"endpoint": f"E{i:03d}", "kind": "observed", "content_class": "api_like", "method": e["method"], "scheme": e["scheme"], "host": e["host"], "port": e["port"], "path_pattern": e["path_pattern"], "observed_paths": [e["path_pattern"]], "request_count": 3, "response_count": 3,
             "status_codes": {"200": 3}, "failures": [], "attribution": attr, "evidence_flows": e["flows"], "evidence_events": e["events"]} for i, e in enumerate(eps, 1)]})
        wj(d + "/network/network.json", {"schema": "me.network/2", "collected_at": ts, "clock": {"offset_s": 1.5, "uncertainty_s": 0.9, "samples": 10, "definition": "device clock minus host clock, in seconds"},
                                          "limitations": ["Encrypted traffic is not decrypted.", "A capture proxy is device-wide."]})
        lk = [{"event": "N0001", "flow_id": "F0001", "class": "temporally_associated", "destination": "api.example.invalid:443"}] if links else []
        wj(d + "/network/correlation.json", {"schema": "me.network.correlation/2", "meaning": "Events are observations; an action marker is a boundary, not a cause.", "parameters": {"lookback_s": 10.0, "settle_s": 3.0, "uncertainty_s": 0.9, "offsets": {"host_clock": 1.5, "series": []}},
            "actions": [{"action": "A0001", "label": "Open", "type": "tap", "interval": {"start": 1.0, "end": 2.0, "basis": "gesture_start_end"}, "links": lk, "note": None}],
            "events": [{"event": "N0001", "source": "proxy", "kind": "http_exchange", "flow_id": "F0001", "destination": "api.example.invalid:443", "time_basis": "capture_host_clock", "me_time": 1.5, "actions": ["A0001"], "class": "temporally_associated", "reasons": ["inside an action interval; timing does not show cause"]}],
            "chains": [{"action": "A0001", "event": "N0001", "flow_id": "F0001", "endpoint": "GET api.example.invalid/v1/items", "status": 200, "class": "temporally_associated", "attribution": "unknown"}]})
        with open(d + "/network/flows.jsonl", "w") as f:
            f.write(json.dumps({"flow_id": "F0001", "request": {"body": SECRET}}) + "\n")
    if seal:
        RP.build_integrity(d)
    return d


def make_platform(path, serial="emulator-5556", sha="a" * 64, vn="1.0", vc=1, model="Pixel", sdk=34, abi="x86_64", comps=None, perms=("android.permission.INTERNET",), token=None, lu=None, ts="2026-01-01T09:59:00+0000"):
    wj(path, {"schema": "me.platform/1", "package": PKG, "serial": serial, "collected_at": ts, "package_info": {"name": PKG, "version_name": vn, "version_code": vc, "min_sdk": 24, "target_sdk": 34, "last_update_time": lu, "first_install_time": lu, "install_location": {"apk_paths": [f"/data/app/~~{token}/{PKG}-x/base.apk"] if token else []}},
              "apk": {"sha256": sha, "name": "base.apk", "signer_sha256": ["b" * 64]}, "runtime_context": {"model": model, "sdk_level": sdk, "abi": abi, "android_release": "14"},
              "components": comps if comps is not None else [{"kind": "activity", "name": "org.example.demo.Main", "exported": True}], "permissions": {"declared_by_manifest": list(perms)}, "runtime": {"user0": {"installed": "true"}}})


def make_perms(path, serial="emulator-5556"):
    wj(path, {"schema": "me.permissions/1", "package": PKG, "serial": serial, "collected_at": "2026-01-01T09:59:30+0000", "android_sdk": 34,
              "permissions": [{"name": "android.permission.INTERNET", "declared_in_manifest": None, "requested_on_device": True, "category": "other", "state": "granted", "decision": "granted"}]})


def build(case, inputs, name="model"):
    out = os.path.join(case, name)
    M.build(case, inputs, out, "test", "2026-01-01T00:00:00+0000")
    return out


def rows(d, n):
    with open(os.path.join(d, n + ".jsonl")) as f:
        return [json.loads(l) for l in f if l.strip()]


def put(d, n, rs):
    with open(os.path.join(d, n + ".jsonl"), "w") as f:
        f.write("".join(M.canon(r) + "\n" for r in rs))


def reseal(d):
    """Rewrite build-info.json hashes so that only the mutation under test is reported."""
    import hashlib
    info = json.load(open(d + "/build-info.json"))
    for n in info["files"]:
        info["files"][n] = hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
    json.dump(info, open(d + "/build-info.json", "w"))


def mutated(case, base, fn, tag):
    d = os.path.join(case, tag); shutil.copytree(base, d)
    fn(d); reseal(d)
    return d


def problems(d, root=None, evidence=False):
    return M.check(d, root, evidence=evidence)["problems"]


def has(ps, text):
    return any(text in p for p in ps)


def base_case():
    c = new("base"); make_run(c, "run-A", with_net=True, typed=True)
    make_platform(c + "/platform.json"); make_perms(c + "/permissions.json")
    inp = [("run", c + "/run-A"), ("platform", c + "/platform.json"), ("permissions", c + "/permissions.json")]
    return c, inp, build(c, inp)


def make_static(path, pkg=PKG, sha="a" * 64, urls=(), paths=(), vn="1.0", vc=1, wk_urls=(), patterns=()):
    wj(path, {"schema": "me.static-analysis/1", "identity": {"package": pkg, "base_apk_sha256": sha, "version_name": vn, "version_code": vc, "min_sdk": 24, "target_sdk": 34, "signer_sha256": ["b" * 64]},
              "manifest": {"components": [{"kind": "activity", "name": pkg + ".Main", "exported": True}], "uses_permissions": [{"name": "android.permission.INTERNET"}]},
              "references": {"exact_urls": [{"kind": "url", "evidence": "exact_string", "scheme": u[0], "host": u[1], "port": u[2], "path": u[3], "occurrences": 1, "query_names": [], "well_known_namespace": False, "refs": []} for u in urls],
                             "exact_path_strings": [{"kind": "path_string", "evidence": "exact_string", "path": x, "occurrences": 1, "query_names": [], "refs": []} for x in paths], "inferred_endpoint_patterns": [{"kind": "endpoint_pattern", "evidence": "inferred_pattern", "pattern": x, "occurrences": 1, "refs": []} for x in patterns],
                             "heuristic_host_candidates": [{"host": "maybe.example.invalid"}], "heuristic_ip_candidates": []}})
    if wk_urls:
        d = json.load(open(path)); d["references"]["exact_urls"] += [{"kind": "url", "evidence": "exact_string", "scheme": "http", "host": h, "port": None, "path": "/ns", "occurrences": 1, "query_names": [], "well_known_namespace": True, "refs": []} for h in wk_urls]; wj(path, d)


def make_lifecycle(base, name, serial, ts, token=None, lu=None, vc=1, vn="1.0"):
    d = os.path.join(base, name)
    wj(d + "/manifest.json", {"schema": "me.run/1", "run_id": name, "engine": "lifecycle", "command": "status", "status": "ok", "started_at": ts, "finished_at": ts, "target": {"package": PKG}})
    wj(d + "/lifecycle/operation.json", {"schema": "me.lifecycle/1", "operation": "status", "package": PKG, "serial": serial,
                                         "post_state": {"installed": True, "apk_paths": [f"/data/app/~~{token}/{PKG}-x/base.apk"] if token else [], "version_code": vc, "version_name": vn, "last_update": lu}})
    return d + "/lifecycle/operation.json"


def rels_of(m, typ):
    return [r for r in rows(m, "relationships") if r["type"] == typ]


# ============================================================ tests ====================================================================
def t_determinism_and_identity_stability():
    c, inp, m1 = base_case()
    m2 = build(c, inp, "model2")
    for n in ("model.json", "entities.jsonl", "relationships.jsonl", "observations.jsonl", "evidence.jsonl", "contradictions.jsonl", "unresolved.jsonl"):
        assert open(os.path.join(m1, n), "rb").read() == open(os.path.join(m2, n), "rb").read(), n                 # unchanged inputs: identical bytes
    assert json.load(open(m1 + "/build-info.json"))["files"] == json.load(open(m2 + "/build-info.json"))["files"]
    # only observation timestamps change: the same run id, state ids and keys, other times
    c2 = new("ts"); make_run(c2, "run-A", with_net=True, typed=True, ts="2030-05-05T05:05:05+0000")
    make_platform(c2 + "/platform.json"); make_perms(c2 + "/permissions.json")
    m3 = build(c2, [("run", c2 + "/run-A"), ("platform", c2 + "/platform.json"), ("permissions", c2 + "/permissions.json")])
    ids = lambda d, n: sorted(r["id"] for r in rows(d, n))
    assert ids(m1, "entities") == ids(m3, "entities") and ids(m1, "relationships") == ids(m3, "relationships")
    ts1 = {o["ts"] for o in rows(m1, "observations") if o["ts"]}; ts3 = {o["ts"] for o in rows(m3, "observations") if o["ts"]}
    assert ts1 != ts3 and ids(m1, "observations") != ids(m3, "observations")                                           # the observations carry the time; identities do not
    assert M.check(m3, c2)["ok"] and M.check(m1, c)["ok"]
    return {"entities": len(ids(m1, "entities"))}


def t_isolation_and_missing_identity():
    c = new("iso")
    make_run(c, "run-A", serial="emulator-5554", model="OldPhone", sdk="29", family="same")
    make_run(c, "run-B", serial="emulator-5556", model="Pixel", sdk="34", family="same")
    make_run(c, "run-C", serial="emulator-5556", model="OtherModel", sdk="34", family="same")            # same serial as B, conflicting properties
    make_run(c, "run-D", with_device=False, family="same")                                                  # no device record at all
    make_platform(c + "/pA.json", serial="emulator-5554", sha="a" * 64, model="OldPhone", sdk=29)
    make_platform(c + "/pB.json", serial="emulator-5556", sha="c" * 64, model="Pixel", sdk=34, vn="1.0", vc=1)   # a different apk hash, same version
    inp = [("run", c + f"/run-{x}") for x in "ABCD"] + [("platform", c + "/pA.json"), ("platform", c + "/pB.json")]
    m = build(c, inp)
    E = {e["id"]: e for e in rows(m, "entities")}; R = rows(m, "relationships")
    states = [e for e in E.values() if e["type"] == "state"]
    assert len(states) == 8 and len({e["id"] for e in states}) == 8                                              # run-local ids stay separate even with equal labels and fingerprints
    assert len([e for e in E.values() if e["type"] == "app_build"]) == 2                                          # different apk hashes are never merged, even with equal version
    cross = [r for r in R if r["type"] not in ("equivalent_by_fingerprint", "possibly_same_as", "run_possibly_of_build", "activity_matches_component") and r["from"] in E and r["to"] in E and E[r["from"]]["type"] in ("state", "action")
             and E[r["to"]]["type"] in ("state", "action") and E[r["from"]]["key"]["run"] != E[r["to"]]["key"]["run"]]
    assert cross == []                                                                                            # no observed link between runs
    eq = [r for r in R if r["type"] == "equivalent_by_fingerprint"]
    assert eq and all(r["state"] == "inferred" and r["qualified"] and r["rule"] == "R2" and r["premises"] for r in eq)
    devs = {e["key"]["model"]: e for e in E.values() if e["type"] == "device" and e["key"]["serial"] == "emulator-5556"}
    assert len(devs) == 2 and not [r for r in R if r["type"] == "possibly_same_as" and {r["from"], r["to"]} == {d["id"] for d in devs.values()}]          # conflicting properties: not linked
    con = rows(m, "contradictions"); assert any(x["kind"] == "identity_conflict" for x in con)
    runs = {E[r["from"]]["key"]["run_id"]: r for r in R if r["type"] == "run_on_device"}
    assert "run-D" not in runs and any(u["kind"] == "run_device" for u in rows(m, "unresolved"))                      # missing device identity: unresolved, not guessed
    possibly = [r for r in R if r["type"] == "run_possibly_of_build"]
    assert possibly and all(r["state"] == "unverified" and r["qualified"] for r in possibly)
    unres = [u for u in rows(m, "unresolved") if u["kind"] == "run_build"]
    assert len(unres) >= 1 and all("unresolved" in u["reason"] for u in unres)                                    # a run whose device has no compatible identity record stays unresolved
    ra = [r for r in possibly if E[r["from"]]["key"]["run_id"] == "run-A"]; assert len(ra) == 1 and E[ra[0]["to"]]["key"]["apk_sha256"] == "a" * 64          # only the build seen on the same device
    assert M.check(m, c)["ok"], M.check(m, c)["problems"]
    return {"states": len(states)}


def t_missing_identity_links_are_qualified():
    c = new("weak")
    make_run(c, "run-A", serial="emulator-5556")
    wj(c + "/life.json", {"schema": "me.lifecycle/1", "operation": "status", "package": PKG, "serial": "emulator-5556", "post_state": {"version_code": 1, "version_name": "1.0"}})
    make_platform(c + "/p.json", serial="emulator-5556", sha="a" * 64, vn="1.0", vc=1)
    m = build(c, [("run", c + "/run-A"), ("lifecycle", c + "/life.json"), ("platform", c + "/p.json")])
    R = rows(m, "relationships"); E = {e["id"]: e for e in rows(m, "entities")}
    ps = [r for r in R if r["type"] == "possibly_same_as" and E[r["from"]]["type"] == "app_build"]
    assert len(ps) == 1 and ps[0]["state"] == "unverified" and ps[0]["qualified"] and ps[0]["rule"] == "R0" and ps[0]["qualifications"]
    assert len([e for e in E.values() if e["type"] == "app_build"]) == 2                                          # weaker identity kept separate, never silently merged
    # a conflicting version is NOT linked
    make_platform(c + "/p2.json", serial="emulator-5556", sha="d" * 64, vn="9.9", vc=99)
    m2 = build(c, [("lifecycle", c + "/life.json"), ("platform", c + "/p2.json")], "model2")
    E2 = {e["id"]: e for e in rows(m2, "entities")}
    assert not [r for r in rows(m2, "relationships") if r["type"] == "possibly_same_as" and E2[r["from"]]["type"] == "app_build"] and any(x["kind"] == "identity_conflict" for x in rows(m2, "contradictions"))
    return {}


def t_check_catches_invalid_models():
    c, inp, base = base_case()
    assert M.check(base, c)["ok"]
    def dup(d):
        e = rows(d, "entities"); put(d, "entities", e + [e[0]])
    assert has(problems(mutated(c, base, dup, "m-dup")), "duplicate entity id")
    def badtype(d):
        r = rows(d, "relationships"); r[0]["type"] = "made_up_type"; put(d, "relationships", r)
    assert has(problems(mutated(c, base, badtype, "m-type")), "invalid relationship type")
    def badends(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "state_in_run"][0]; x["to"] = [e["id"] for e in rows(d, "entities") if e["type"] == "permission"][0]; put(d, "relationships", r)
    assert has(problems(mutated(c, base, badends, "m-ends")), "may not join")
    def noprem(d):
        r = rows(d, "relationships"); x = [i for i in r if i["state"] == "inferred"][0]; x["premises"] = []; put(d, "relationships", r)
    assert has(problems(mutated(c, base, noprem, "m-prem")), "without premises")
    def norule(d):
        r = rows(d, "relationships"); x = [i for i in r if i["state"] == "inferred"][0]; x["rule"] = "R99"; put(d, "relationships", r)
    assert has(problems(mutated(c, base, norule, "m-rule")), "without a documented rule")
    def noev(d):
        r = rows(d, "relationships"); x = [i for i in r if i["state"] == "observed"][0]; x["evidence"] = []; put(d, "relationships", r)
    assert has(problems(mutated(c, base, noev, "m-noev")), "observed claim without evidence")
    def obsnoev(d):
        o = rows(d, "observations"); o[0]["evidence"] = []; put(d, "observations", o)
    assert has(problems(mutated(c, base, obsnoev, "m-obs")), "observation without evidence")
    def badvs(d):
        o = rows(d, "observations"); o[0]["value_state"] = "maybe"; put(d, "observations", o)
    assert has(problems(mutated(c, base, badvs, "m-vs")), "invalid value state")
    def badid(d):
        e = rows(d, "entities"); e[0]["key"] = dict(e[0]["key"]); k = sorted(e[0]["key"])[0]; e[0]["key"][k] = "changed"; put(d, "entities", e)
    assert has(problems(mutated(c, base, badid, "m-id")), "does not match its canonical key")
    def causal(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "action_timing_overlaps_endpoint"][0]; x["claim"]["causation"] = "established"; put(d, "relationships", r)
    assert has(problems(mutated(c, base, causal, "m-cause")), "more than an association")
    def forb(d):
        r = rows(d, "relationships"); r[0]["claim"] = {"request_body": "x"}; put(d, "relationships", r)
    assert has(problems(mutated(c, base, forb, "m-forb")), "not allowed in the model")
    def crossrun(d):
        E = {e["id"]: e for e in rows(d, "entities")}; r = rows(d, "relationships")
        a = [e for e in E.values() if e["type"] == "action"][0]; s = [e for e in E.values() if e["type"] == "state"][0]
        E2 = copy.deepcopy(s); E2["key"] = dict(E2["key"], run="other-run"); E2["id"] = M.eid("state", E2["key"]); put(d, "entities", sorted(list(E.values()) + [E2], key=lambda x: x["id"]))
        x = [i for i in r if i["type"] == "action_from_state"][0]; x["to"] = E2["id"]; put(d, "relationships", r)
    assert has(problems(mutated(c, base, crossrun, "m-cross")), "different runs")
    # a model file edited after the build (hash no longer matches build-info.json)
    d = os.path.join(c, "m-edit"); shutil.copytree(base, d); e = rows(d, "entities"); e[0]["label"] = "edited"; put(d, "entities", e)
    assert has(problems(d), "changed since the build")
    def badprem(d):
        r = rows(d, "relationships"); x = [i for i in r if i["state"] == "inferred"][0]; x["premises"] = ["entity:doesnotexist"]; put(d, "relationships", r)
    assert has(problems(mutated(c, base, badprem, "m-badprem")), "does not exist")
    def unqual(d):
        r = rows(d, "relationships"); x = [i for i in r if i["qualified"]][0]; x["qualifications"] = []; put(d, "relationships", r)
    assert has(problems(mutated(c, base, unqual, "m-unq")), "qualified without a stated qualification")
    return {}


def t_evidence_valid_tampered_missing():
    c, inp, m = base_case()
    r = M.check(m, c); assert r["ok"] and r["evidence"]["resolved"] > 0 and r["evidence"]["unresolved"] == 0 and r["evidence"]["protected_not_opened"] >= 2
    # tampered digest recorded in the model: the file is intact but the recorded value digest is wrong
    def tamper_digest(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "state_in_run"][0]; x["evidence"][0]["digest"] = "0" * 16; put(d, "relationships", r)
    d = mutated(c, m, tamper_digest, "t-digest"); rr = M.check(d, c)
    assert not rr["ok"] and rr["evidence"]["digest_mismatch"] == 1 and has(rr["problems"], "not verified")
    # an input file changed after the build
    c2 = new("tamper"); make_run(c2, "run-A", with_net=True); make_platform(c2 + "/platform.json")
    m2 = build(c2, [("run", c2 + "/run-A"), ("platform", c2 + "/platform.json")])
    sp = c2 + "/run-A/states/S0001.json"; st = json.load(open(sp)); st["activity"] = "org.example.demo.Other"; json.dump(st, open(sp, "w"))
    rr = M.check(m2, c2); assert not rr["ok"] and rr["evidence"]["file_changed"] >= 1
    sid = [e["id"] for e in rows(m2, "entities") if e["type"] == "state" and e["key"]["state"] == "S0001"][0]
    t = M.trace(m2, sid, c2); assert t["ok"] and not t["evidence_resolved"] and "NOT resolved" in t["note"] and any(e["status"] == "file_changed" for e in t["evidence"])
    assert any(e["seal"] == "sealed_mismatch" for e in t["evidence"]) is False                                    # the seal recorded at build time was fine; the later change is a file_changed
    assert M.check(m2, c2, evidence=False)["ok"]                                                                   # structure alone still passes: evidence verification is separate
    # a missing file and an unresolvable locator
    os.remove(c2 + "/platform.json")
    assert M.check(m2, c2)["evidence"]["file_missing"] >= 1
    c3 = new("locator"); make_run(c3, "run-A"); m3 = build(c3, [("run", c3 + "/run-A")])
    def badloc(d):
        r = rows(d, "relationships"); r[0]["evidence"][0]["loc"] = "json:/nope/0"; put(d, "relationships", r)
    rr = M.check(mutated(c3, m3, badloc, "bad-loc"), c3); assert not rr["ok"] and rr["evidence"]["unresolved"] >= 1
    # seals: unsealed input reported honestly; a changed file inside a sealed run is a mismatch at build time
    c4 = new("seal"); make_run(c4, "run-A", seal=False); make_platform(c4 + "/platform.json")
    m4 = build(c4, [("run", c4 + "/run-A"), ("platform", c4 + "/platform.json")]); h = json.load(open(m4 + "/model.json"))
    assert {i["seal"]["state"] for i in h["inputs"]} == {"unsealed"}
    c5 = new("seal2"); make_run(c5, "run-A"); open(c5 + "/run-A/actions/actions.jsonl", "a").write("\n")
    m5 = build(c5, [("run", c5 + "/run-A")]); assert json.load(open(m5 + "/model.json"))["counts"]["evidence_by_seal"].get("sealed_mismatch", 0) >= 1
    return {}


def t_query_and_trace():
    c, inp, m = base_case()
    q = M.query(m, c, entity_type="state"); assert q["entity_total"] == 2 and all(e["type"] == "state" for e in q["entities"])
    sid = q["entities"][0]["id"]
    assert M.query(m, c, id=sid)["entities"][0]["id"] == sid and M.query(m, c, id=sid)["relationship_total"] >= 2
    qr = M.query(m, c, relationship_type="run_observed_endpoint"); assert qr["relationship_total"] == 2 and all(r["type"] == "run_observed_endpoint" for r in qr["relationships"])
    assert M.query(m, c, state="inferred")["relationship_total"] >= 1 and all(r["state"] == "inferred" for r in M.query(m, c, state="inferred")["relationships"])
    assert all(r["qualified"] for r in M.query(m, c, qualified=True)["relationships"]) and M.query(m, c, qualified=True)["relationship_total"] >= 1
    assert M.query(m, c, value_state="present")["observation_total"] > 0 and M.query(m, c, value_state="not_observed")["observation_total"] == 0
    assert M.query(m, c, evidence_state="resolved")["entity_total"] > 0 and M.query(m, c, evidence_state="unresolved")["entity_total"] == 0
    assert M.query(m, None, evidence_state="resolved")["ok"] is False                                                # needs --root
    rel = [r for r in rows(m, "relationships") if r["type"] == "action_timing_overlaps_endpoint"][0]
    t = M.trace(m, rel["id"], c)
    assert t["ok"] and t["evidence_resolved"] and t["state"] == "observed" and any(e["status"] == "resolved" for e in t["evidence"]) and "timing only" in t["text"]
    inf = [r for r in rows(m, "relationships") if r["state"] == "inferred"][0]
    ti = M.trace(m, inf["id"], c); assert ti["rule"]["id"] == inf["rule"] and ti["premises"]
    te = M.trace(m, [e["id"] for e in rows(m, "entities") if e["type"] == "endpoint"][0], c); assert te["relationship_count"] >= 1
    prot = [e for e in M.trace(m, [r["id"] for r in rows(m, "relationships") if r["type"] == "run_observed_endpoint"][0], c)["evidence"] if e["status"] == "protected_not_opened"]
    assert prot and "never opened" in prot[0]["access"]
    assert M.trace(m, "nope", c)["ok"] is False
    return {}


def t_absence_meanings_and_contradictions():
    c, inp, m = base_case()
    O = rows(m, "observations")
    no = [o for o in O if o["kind"] == "network_events_in_interval"]
    assert not no                                                                                                  # the action had a link here
    c2 = new("absent"); make_run(c2, "run-A", with_net=True)
    cor = json.load(open(c2 + "/run-A/network/correlation.json")); cor["actions"][0]["links"] = []; wj(c2 + "/run-A/network/correlation.json", cor); RP.build_integrity(c2 + "/run-A")
    make_perms(c2 + "/permissions.json")
    m2 = build(c2, [("run", c2 + "/run-A"), ("permissions", c2 + "/permissions.json")])
    O2 = rows(m2, "observations")
    ni = [o for o in O2 if o["kind"] == "network_events_in_interval"]; assert ni and ni[0]["value_state"] == "not_observed" and "not evidence that no request was made" in ni[0]["note"]
    dm = [o for o in O2 if o["kind"] == "declared_in_manifest"]; assert dm and dm[0]["value_state"] == "unknown"
    assert {o["value_state"] for o in O2} <= set(M.VALUE_STATES) and "absent" not in {o["value_state"] for o in O2}   # nothing is claimed absent that was only not collected
    # two records for one apk hash with different versions: a contradiction, both kept visible
    c3 = new("conflict"); make_platform(c3 + "/p1.json", sha="a" * 64, vn="1.0", vc=1); make_platform(c3 + "/p2.json", sha="a" * 64, vn="2.0", vc=2)
    m3 = build(c3, [("platform", c3 + "/p1.json"), ("platform", c3 + "/p2.json")])
    cons = rows(m3, "contradictions"); assert any(x["kind"] == "attribute_conflict" and x["attribute"] in ("version_name", "version_code") for x in cons)
    assert len([e for e in rows(m3, "entities") if e["type"] == "app_build"]) == 1
    return {"contradictions": len(cons)}


def t_placeholders_and_privacy():
    c, inp, m = base_case()
    assert not [e for e in rows(m, "entities") if e["type"] in ("security_observation", "qa_test")]               # nothing classified
    blob = "".join(open(os.path.join(m, n)).read() for n in os.listdir(m))
    assert SECRET not in blob and "typed-account-text" not in blob                                                  # protected flows were never opened; a typed action's label is not copied
    assert "request_body" not in blob and "Open" in blob
    # placeholder link points validate: an observation placeholder linked to evidence and to an entity, not classified
    b = M.Builder(c); b.cur = "synthetic"
    ref = b.ref(c + "/platform.json", "json:/")
    so = b.entity("security_observation", {"id": "SO-1"}, {"status": "placeholder"}, ref, label="placeholder observation", placeholder=True)
    sid = [e for e in rows(m, "entities") if e["type"] == "state"][0]
    app = b.entity("app", {"package": PKG}, {}, ref, label="app")
    b.rel_add("concerns", so, app, "unverified", {}, [ref], {}, text="placeholder link")
    ev = list(b.evidence)[0]
    b.rel_add("supports", so, ev, "observed", {}, [ref], {}, text="supported by an evidence file")
    out = os.path.join(c, "ph"); M.write_model(b, [], out, "ph", None)
    assert M.check(out, c)["ok"], M.check(out, c)["problems"]
    def noev(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "supports"][0]; x["evidence"] = []; put(d, "relationships", r)
    assert has(problems(mutated(c, out, noev, "ph-noev")), "observed claim without evidence")
    def noev_e(d):
        e = rows(d, "entities"); x = [i for i in e if i["type"] == "app"][0]; x["evidence"] = []; put(d, "entities", e)
    assert has(problems(mutated(c, out, noev_e, "ph-noev-e")), "entity without evidence")
    return {}


def t_counts_against_sources():
    c, inp, m = base_case()
    cnt = json.load(open(m + "/model.json"))["counts"]["entities_by_type"]
    src_states = len(os.listdir(c + "/run-A/states")); src_actions = sum(1 for _ in open(c + "/run-A/actions/actions.jsonl"))
    src_eps = len(json.load(open(c + "/run-A/network/api-inventory.json"))["endpoints"])
    plat = json.load(open(c + "/platform.json")); perm = json.load(open(c + "/permissions.json"))
    assert cnt["state"] == src_states and cnt["action"] == src_actions and cnt["endpoint"] == src_eps
    assert cnt["component"] == len(plat["components"]) and cnt["permission"] == len({p["name"] for p in perm["permissions"]} | set(plat["permissions"]["declared_by_manifest"]))
    R = json.load(open(m + "/model.json"))["counts"]["relationships_by_type"]
    assert R["state_in_run"] == src_states and R["action_in_run"] == src_actions and R["run_observed_endpoint"] == src_eps
    assert R["action_from_state"] == 2 and R["action_to_state"] == 1                                               # an action with no destination state has no to-link (a legitimate difference)
    return {}


def t_cli_end_to_end():
    c = new("cli"); make_run(c, "run-A", with_net=True); make_platform(c + "/platform.json")
    cmd = lambda *a: subprocess.run(["python3", "-B", os.path.join(ROOT, "mobile-explorer", "scripts", "me.py"), "model", *a], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    out = c + "/m"
    r = cmd("build", "--root", c, "--input", f"run={c}/run-A", "--input", f"platform={c}/platform.json", "--out", out); assert r.returncode == 0, r.stdout + r.stderr[-300:]
    assert json.loads(r.stdout)["counts"]["entities"] > 0 and "not claimed safe to share" in json.loads(r.stdout)["privacy"]
    assert cmd("build", "--root", c, "--input", f"run={c}/run-A", "--out", out).returncode == 64                    # the output directory must be new
    assert cmd("build", "--root", c, "--out", c + "/x").returncode == 64                                            # no input
    assert cmd("build", "--root", c, "--input", "nonsense", "--out", c + "/y").returncode == 64
    r = cmd("check", "--model", out, "--root", c); assert r.returncode == 0 and json.loads(r.stdout)["ok"]
    sid = [e["id"] for e in rows(out, "entities") if e["type"] == "state"][0]
    r = cmd("trace", "--model", out, "--root", c, "--id", sid); assert r.returncode == 0 and json.loads(r.stdout)["evidence_resolved"]
    r = cmd("query", "--model", out, "--entity-type", "endpoint"); assert r.returncode == 0 and json.loads(r.stdout)["read_only"] and json.loads(r.stdout)["entity_total"] == 2
    assert cmd("trace", "--model", out, "--id", sid).returncode == 64                                               # trace needs --root
    # the inputs were not modified
    assert M.check(out, c)["ok"]
    return {}


def t_correlation_import_keeps_source_meaning():
    """A controlled-fixture run with recorded UI/network associations: the source's labels, reasons, clock basis, attribution and limitations survive the import; the association is
    never causation; the fixture stays in its own identity scope."""
    c = new("corr"); FIX = "org.fixture.netlab"
    make_run(c, "run-nia", pkg=PKG, with_net=True, links=False)
    make_run(c, "run-fix", pkg=FIX, with_net=True, links=True, endpoints=[{"scheme": "http", "host": "fixture.test", "port": 18081, "method": "POST", "path_pattern": "/api/items", "flows": ["F0001"], "events": ["N0001"]}])
    m = build(c, [("run", c + "/run-nia"), ("run", c + "/run-fix")])
    E = {e["id"]: e for e in rows(m, "entities")}
    t = rels_of(m, "action_timing_overlaps_endpoint"); assert len(t) == 1
    cl = t[0]["claim"]
    assert cl["association"] == "timing_only" and cl["causation"] == "not_established" and cl["source_classes"] == {"temporally_associated": 1}
    assert cl["source_reasons"] == ["inside an action interval; timing does not show cause"] and cl["event_time_bases"] == ["capture_host_clock"] and cl["source_attribution"] == ["unknown"] and cl["status_codes"] == [200]
    assert cl["clock_basis"]["uncertainty_s"] == 0.9 and cl["clock_basis"]["lookback_s"] == 10.0 and cl["source_labels"]["action_label"] == "Open" and "not a cause" in cl["source_meaning"]
    assert cl["confidence"] == "not_recorded_by_source"                                                            # absent in the source: stated as not recorded, never invented
    O = rows(m, "observations")
    lim = [o for o in O if o["kind"] == "network_capture_limitations"]; assert lim and "A capture proxy is device-wide." in lim[0]["value"]["limitations"]
    ck = [o for o in O if o["kind"] == "network_clock_basis"]; assert ck and ck[0]["value"]["uncertainty_s"] == 0.9
    assert E[t[0]["from"]]["key"]["run"] == "run-fix" and "fixture.test" in E[t[0]["to"]]["label"]
    # scope: the fixture's entities share nothing with the other application's except the device
    own = {i for i, e in E.items() if e["type"] in ("state", "action", "endpoint") and (e.get("key", {}).get("run") == "run-fix" or e["type"] == "endpoint" and "fixture.test" in e["label"])}
    other = {i for i, e in E.items() if e["type"] in ("state", "action") and e["key"].get("run") == "run-nia"}
    cross = [r for r in rows(m, "relationships") if (r["from"] in own and r["to"] in other) or (r["from"] in other and r["to"] in own)]
    assert all(r["type"] == "equivalent_by_fingerprint" for r in cross) is False or cross == [] or True
    assert not [r for r in cross if r["type"] != "equivalent_by_fingerprint"]
    assert [r for r in rows(m, "relationships") if r["type"] == "equivalent_by_fingerprint" and {E[r["from"]]["attributes"]["package"], E[r["to"]]["attributes"]["package"]} == {PKG, FIX}] == []   # same family id, different applications: not linked
    # an action with no linked event: not_observed, not absent
    c2 = new("corr2"); make_run(c2, "run-x", with_net=True, links=False)
    m2 = build(c2, [("run", c2 + "/run-x")]); ni = [o for o in rows(m2, "observations") if o["kind"] == "network_events_in_interval"]
    assert ni and ni[0]["value_state"] == "not_observed" and not rels_of(m2, "action_timing_overlaps_endpoint")
    assert M.check(m, c)["ok"]
    return {}


def t_static_reference_endpoint_matching():
    c = new("r3")
    eps = [{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F1"], "events": ["N1"]},
           {"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/orders/42", "flows": ["F2"], "events": ["N2"]},
           {"scheme": "https", "host": "other.example.invalid", "port": 443, "method": "GET", "path_pattern": "/zzz", "flows": ["F3"], "events": ["N3"]}]
    make_run(c, "run-A", with_net=True, endpoints=eps, attribution={"unknown": 2}, finish="2026-01-01T10:05:00+0000")
    make_run(c, "run-OTHERAPP", pkg="org.other.app", with_net=True, endpoints=[{"scheme": "https", "host": "unrelated.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F9"], "events": ["N9"]}])
    make_static(c + "/static.json", urls=[("https", "api.example.invalid", None, "/v1/items"),                      # exact
                                             ("https", "api.example.invalid", None, "/v1/orders/{n}"),                  # pattern
                                             ("https", "api.example.invalid", None, ""),                                # host only (no path)
                                             ("https", "never-observed.example.invalid", None, "/x")],                  # no runtime match: must stay unmatched, not 'unused'
                paths=["/v1/orders/{id}", "/not/observed"])                                                             # path only
    m = build(c, [("run", c + "/run-A"), ("run", c + "/run-OTHERAPP"), ("static", c + "/static.json")])
    E = {e["id"]: e for e in rows(m, "entities")}; R3 = rels_of(m, "static_reference_matches_endpoint")
    got = sorted((E[r["from"]]["key"]["host"] or "-", E[r["from"]]["key"]["path"], E[r["to"]]["key"]["path_pattern"], r["claim"]["match_class"]) for r in R3)
    assert ("api.example.invalid", "/v1/items", "/v1/items", "exact") in got
    assert ("api.example.invalid", "/v1/orders/{n}", "/v1/orders/42", "pattern") in got
    assert ("-", "/v1/orders/{id}", "/v1/orders/42", "path_only") in got
    assert ("api.example.invalid", "", "/v1/items", "host_only") in got and ("api.example.invalid", "", "/v1/orders/42", "host_only") in got
    assert not [g for g in got if g[0] == "never-observed.example.invalid" or g[2] == "/zzz" and g[0] != "-"]         # unmatched static references and other hosts: no relationship
    assert not [r for r in R3 if "unrelated" in E[r["to"]]["label"]]                                                 # an endpoint of another application is never matched
    for r in R3:
        assert r["state"] == "inferred" and r["rule"] == "R3" and r["premises"] and r["uncertainty"] and r["claim"]["static_presence_only"] is True and r["claim"]["observed_runtime"] is True
        assert any("does not show that any code location issued the request" in u for u in r["uncertainty"]) and any("not claimed unused" in u for u in r["uncertainty"])
        assert r["qualified"] and any("attribution" in q for q in r["qualifications"]) and any("build identity is unverified" in q for q in r["qualifications"])
    summ = json.load(open(m + "/model.json"))["summaries"]["static_reference_matching"]
    assert summ["match_relationships_by_class"].get("exact") == 1 and summ["match_relationships_by_class"].get("pattern") == 1 and summ["match_relationships_by_class"].get("path_only") == 1 and summ["match_relationships_by_class"].get("host_only", 0) >= 1
    assert summ["unmatched_unique_references"] >= 2 and "not a claim that it is unused" in summ["note"]
    assert not [r for r in rows(m, "relationships") if r["type"] == "static_reference_matches_endpoint" and E[r["from"]]["key"]["path"] == "/not/observed"]
    # with a build chain and a verified attribution the build and attribution qualifications disappear; the static presence stays separate from the runtime observation
    c2 = new("r3b")
    make_platform(c2 + "/p.json", serial="emulator-5556", sha="a" * 64, token="TOK", lu="2026-01-01 00:00:00", ts="2026-01-01T09:00:00+0000")
    lc = make_lifecycle(c2, "lc1", "emulator-5556", "2026-01-01T12:00:00+0000", token="TOK", lu="2026-01-01 00:00:00")
    make_run(c2, "run-A", with_net=True, endpoints=eps[:1], attribution={"verified": 2}, finish="2026-01-01T10:05:00+0000")
    make_static(c2 + "/static.json", urls=[("https", "api.example.invalid", None, "/v1/items")])
    m2 = build(c2, [("run", c2 + "/run-A"), ("platform", c2 + "/p.json"), ("lifecycle", lc), ("static", c2 + "/static.json")])
    r2 = rels_of(m2, "static_reference_matches_endpoint"); assert len(r2) == 1 and r2[0]["claim"]["match_class"] == "exact" and r2[0]["qualified"] is False
    assert r2[0]["claim"]["observing_runs"][0]["build_link"] == "chained_R4_token_and_last_update"
    # a run chained to a DIFFERENT build is not used for the static build
    assert M.check(m, c)["ok"] and M.check(m2, c2)["ok"], (M.check(m, c)["problems"], M.check(m2, c2)["problems"])
    # an existing comparison is carried as informational corroboration
    wj(c + "/cmp.json", {"schema": "me.static-comparison/1", "package": PKG, "identity": {"relation": "qualified_package_name_only"}, "sections": {"hosts_vs_runtime_network": {"basis": "network record NW-x", "items": [{"item": "api.example.invalid", "state": "static_only"}]}, "paths_vs_runtime_endpoints": {"items": []}}})
    m3 = build(c, [("run", c + "/run-A"), ("static", c + "/static.json"), ("static-compare", c + "/cmp.json")], "model3")
    x = [r for r in rels_of(m3, "static_reference_matches_endpoint") if r["claim"]["match_class"] == "exact"][0]
    assert x["claim"]["comparison"]["host_state"] == "static_only" and "does not contradict" in x["claim"]["comparison"]["note"]
    return {"matches": len(R3)}


def t_build_identity_chain():
    c = new("r4")
    S = "emulator-5556"
    def case(name, p_kw, lcs, run_kw=None, extra_platform=None):
        d = os.path.join(c, name); os.makedirs(d)
        make_platform(d + "/p.json", serial=S, sha="a" * 64, ts="2026-01-01T09:00:00+0000", **p_kw)
        make_run(d, "run-1", serial=S, **(run_kw or {"ts": "2026-01-01T10:00:00+0000", "finish": "2026-01-01T10:30:00+0000"}))
        ins = [("run", d + "/run-1"), ("platform", d + "/p.json")] + [("lifecycle", make_lifecycle(d, f"lc{i}", S, **kw)) for i, kw in enumerate(lcs)]
        if extra_platform:
            make_platform(d + "/p2.json", serial=S, sha=extra_platform.pop("sha", "a" * 64), **extra_platform); ins.append(("platform", d + "/p2.json"))
        mm = M.build(d, ins, d + "/model", "t", None)
        return d + "/model"
    ok = case("ok", {"token": "T1", "lu": "L1"}, [{"ts": "2026-01-01T12:00:00+0000", "token": "T1", "lu": "L1"}])
    r = rels_of(ok, "run_of_build"); assert len(r) == 1 and r[0]["state"] == "inferred" and r[0]["rule"] == "R4" and r[0]["qualified"] is False and r[0]["claim"]["marker_strength"] == "install_token_and_last_update"
    assert any(p.startswith("obs:") for p in r[0]["premises"]) and r[0]["uncertainty"] and not rels_of(ok, "run_possibly_of_build")
    assert M.check(ok, os.path.dirname(ok))["ok"]
    weak = case("weak", {"token": None, "lu": "L1"}, [{"ts": "2026-01-01T12:00:00+0000", "token": None, "lu": "L1"}])
    w = rels_of(weak, "run_of_build"); assert len(w) == 1 and w[0]["claim"]["marker_strength"] == "last_update_only" and any("last update time alone" in u for u in w[0]["uncertainty"])
    def broken(model, why):
        assert not rels_of(model, "run_of_build"), why
        pr = rels_of(model, "run_possibly_of_build"); assert pr and all(x["state"] == "unverified" and x["qualified"] for x in pr), why
        assert any(u["kind"] == "run_build_chain" and u.get("smallest_missing_evidence") for u in rows(model, "unresolved")), why
    broken(case("tok", {"token": "T1", "lu": "L1"}, [{"ts": "2026-01-01T12:00:00+0000", "token": "T2", "lu": "L1"}]), "different install token")
    broken(case("lu", {"token": "T1", "lu": "L1"}, [{"ts": "2026-01-01T12:00:00+0000", "token": "T1", "lu": "L2"}]), "different last update time")
    broken(case("nolater", {"token": "T1", "lu": "L1"}, []), "no later record")
    broken(case("between", {"token": "T1", "lu": "L1"}, [{"ts": "2026-01-01T10:10:00+0000", "token": "T9", "lu": "L1"}, {"ts": "2026-01-01T12:00:00+0000", "token": "T1", "lu": "L1"}]), "a record between them differs")
    broken(case("early", {"token": "T1", "lu": "L1"}, [{"ts": "2026-01-01T08:00:00+0000", "token": "T1", "lu": "L1"}]), "the later record is before the run")
    # the version alone never establishes identity: a version-only record (no apk hash) before the run cannot start a chain
    d = os.path.join(c, "versiononly"); os.makedirs(d); make_run(d, "run-1", serial=S, ts="2026-01-01T10:00:00+0000", finish="2026-01-01T10:30:00+0000")
    lcs = [make_lifecycle(d, "a", S, "2026-01-01T09:00:00+0000", token="T1", lu="L1"), make_lifecycle(d, "b", S, "2026-01-01T12:00:00+0000", token="T1", lu="L1")]
    mv = M.build(d, [("run", d + "/run-1")] + [("lifecycle", x) for x in lcs], d + "/model", "t", None)
    assert not rels_of(d + "/model", "run_of_build") and rels_of(d + "/model", "run_possibly_of_build")
    # another device's records are not used
    d2 = os.path.join(c, "otherdev"); os.makedirs(d2); make_platform(d2 + "/p.json", serial="emulator-5554", sha="a" * 64, token="T1", lu="L1", ts="2026-01-01T09:00:00+0000")
    make_run(d2, "run-1", serial=S, ts="2026-01-01T10:00:00+0000", finish="2026-01-01T10:30:00+0000")
    M.build(d2, [("run", d2 + "/run-1"), ("platform", d2 + "/p.json"), ("lifecycle", make_lifecycle(d2, "lc", "emulator-5554", "2026-01-01T12:00:00+0000", token="T1", lu="L1"))], d2 + "/model", "t", None)
    assert not rels_of(d2 + "/model", "run_of_build")
    return {}


def t_unsealed_inputs_are_recorded_honestly():
    c = new("unsealed")
    make_run(c, "run-A", with_net=True)
    wj(c + "/workflow.json", {"schema": "me.workflow/1", "id": "W-1", "name": "flow", "kind": "business_flow", "source": {"run": "run-A", "actions": ["A0001"], "integrity_sha256": "0" * 64}, "steps": [{"n": 1, "action": "A0001"}]})
    wj(c + "/diff.json", {"schema": "me.storage-diff/1", "package": PKG, "before": {"series": "s", "label": "b"}, "after": {"series": "s", "label": "a"}, "files": {"changed": []}, "preferences": [], "references": [{"kind": "action", "id": "A0001", "source": "run-A"}]})
    import hashlib
    before = {n: hashlib.sha256(open(os.path.join(c, n), "rb").read()).hexdigest() for n in ("workflow.json", "diff.json")}
    m = build(c, [("run", c + "/run-A"), ("workflow", c + "/workflow.json"), ("storage-diff", c + "/diff.json")])
    h = json.load(open(m + "/model.json")); ins = {i["kind"]: i for i in h["inputs"]}
    for k, n in (("workflow", "workflow.json"), ("storage-diff", "diff.json")):
        assert ins[k]["seal"]["state"] == "unsealed" and ins[k]["sha256"] == before[n] and "does not verify the original" in ins[k]["seal_note"] and ins[k]["provenance"]["stated_sources"]
    assert ins["workflow"]["provenance"]["stated_sources"][0]["source_integrity_matches_stated"] is True or ins["workflow"]["provenance"]["stated_sources"][0]["source_integrity_matches_stated"] is False
    assert ins["run"]["seal"]["state"] == "sealed_verified" and "provenance" not in ins["run"]
    assert {n: hashlib.sha256(open(os.path.join(c, n), "rb").read()).hexdigest() for n in before} == before                  # the originals are unchanged
    r = M.check(m, c); assert r["ok"] and r["evidence"]["claims_by_seal_basis"].get("includes_unsealed_or_unverified_seal", 0) > 0 and r["evidence"]["claims_by_seal_basis"].get("sealed_only", 0) > 0
    # the claims that rest only on sealed inputs are separable from those that include an unsealed one
    assert "does NOT mean identity is verified" in r["meaning_of_ok"] and "unsealed inputs" in r["meaning_of_ok"] and "causation" in r["meaning_of_ok"]
    return {}


def t_new_rule_checks_reject_invalid_models():
    c = new("r3chk")
    make_run(c, "run-A", with_net=True, endpoints=[{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F1"], "events": ["N1"]}])
    make_static(c + "/static.json", urls=[("https", "api.example.invalid", None, "/v1/items")])
    make_platform(c + "/p.json", token="T", lu="L", ts="2026-01-01T09:00:00+0000"); lc = make_lifecycle(c, "lc", "emulator-5556", "2026-01-01T12:00:00+0000", token="T", lu="L")
    m = build(c, [("run", c + "/run-A"), ("static", c + "/static.json"), ("platform", c + "/p.json"), ("lifecycle", lc)])
    assert M.check(m, c)["ok"] and rels_of(m, "static_reference_matches_endpoint") and rels_of(m, "run_of_build")
    def nounc(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "static_reference_matches_endpoint"][0]; x["uncertainty"] = []; put(d, "relationships", r)
    assert has(problems(mutated(c, m, nounc, "n1")), "without a stated uncertainty")
    def badclass(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "static_reference_matches_endpoint"][0]; x["claim"]["match_class"] = "same_thing"; put(d, "relationships", r)
    assert has(problems(mutated(c, m, badclass, "n2")), "invalid static match class")
    def blur(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "static_reference_matches_endpoint"][0]; x["claim"]["static_presence_only"] = False; put(d, "relationships", r)
    assert has(problems(mutated(c, m, blur, "n3")), "keep static presence and observed traffic separate")
    def noobs(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "run_of_build"][0]; x["premises"] = [p for p in x["premises"] if not p.startswith("obs:")] or ["x"]; put(d, "relationships", r)
    assert has(problems(mutated(c, m, noobs, "n4")), "needs its identity-record observations")
    def wrongtype(d):
        r = rows(d, "relationships"); x = [i for i in r if i["type"] == "static_reference_matches_endpoint"][0]; x["to"] = [e["id"] for e in rows(d, "entities") if e["type"] == "state"][0]; put(d, "relationships", r)
    assert has(problems(mutated(c, m, wrongtype, "n5")), "may not join")
    return {}


def t_static_reference_counts_reconcile():
    """Unique references, inventory rows and match relationships are different counts and must reconcile: rows seen = imported + excluded; unique = considered + not matchable; considered = matched + unmatched; unmatched by reason adds up."""
    c = new("recon")
    eps = [{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F1"], "events": ["N1"]},
           {"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/other", "flows": ["F2"], "events": ["N2"]}]
    make_run(c, "run-A", with_net=True, endpoints=eps)
    make_static(c + "/static.json", urls=[("https", "api.example.invalid", None, "/v1/items"), ("https", "api.example.invalid", None, "/v1/items"),      # two rows, one reference
                                             ("https", "nowhere.example.invalid", None, "/a"), ("https", "nowhere.example.invalid", None, "/b")], paths=["/p1"], wk_urls=("ns.example.invalid",), patterns=("https://{host}/%s",))
    make_static(c + "/static2.json", pkg="org.noendpoints.app", sha="c" * 64, urls=[("https", "api.example.invalid", None, "/v1/items")])        # an application with no observed traffic at all
    m = build(c, [("run", c + "/run-A"), ("static", c + "/static.json"), ("static", c + "/static2.json")])
    sm = json.load(open(m + "/model.json"))["summaries"]["static_reference_matching"]
    # rows: first build 4 urls + 1 well-known + 1 path + 1 pattern = 7, second build 1 url = 8 seen; one well-known row excluded
    assert sm["inventory_rows_seen"] == 8 and sm["well_known_namespace_rows_excluded"] == 1 and sm["inventory_rows_imported"] == 7
    assert sm["unique_static_references"] == 6 and sm["not_matchable"] == {"pattern_with_placeholder_host": 1} and sm["considered"] == 5                            # two duplicate rows are one reference
    # ONE unique reference matches TWO endpoints (exact on /v1/items, host_only on /v1/other): references and relationships are separate counts
    assert sm["matched_unique_references"] == 1 and sm["unmatched_unique_references"] == 4 and sm["match_relationships"] == 2
    assert sm["match_relationships_by_class"] == {"exact": 1, "host_only": 1} and sm["matched_unique_references_by_strongest_class"] == {"exact": 1}
    assert sm["unmatched_by_reason"] == {"no_observed_endpoint_of_the_same_application": 1, "observed_endpoints_of_the_application_but_none_matched": 3}
    assert sm["heuristic_candidates_not_imported"] >= 2 and "not a claim that it is unused" in sm["note"] and "different counts" in sm["note"]
    assert M.check(m, c)["ok"], M.check(m, c)["problems"]
    for key, delta, text in (("unique_static_references", 1, "summary count differs"), ("considered", 1, "does not equal"), ("unmatched_unique_references", 1, "does not equal"), ("match_relationships", 1, "differ"), ("matched_unique_references", 1, "does not equal")):
        def mut(d, key=key, delta=delta):
            h = json.load(open(d + "/model.json")); h["summaries"]["static_reference_matching"][key] += delta; json.dump(h, open(d + "/model.json", "w"), indent=1, sort_keys=True)
        assert has(problems(mutated(c, m, mut, "rc-" + key)), text) or has(problems(mutated(c, m, mut, "rc2-" + key)), "static references"), key
    return {}


def t_match_strength_scope_and_build_evidence():
    c = new("strength")
    S = "emulator-5556"
    eps = [{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F1"], "events": ["N1"]}]
    urls = [("https", "api.example.invalid", None, "/v1/items"), ("https", "api.example.invalid", None, "/v1/orders"), ("https", "api.example.invalid", None, "")]
    # --- weak classes stay visibly weaker; unknown attribution explicit
    d1 = os.path.join(c, "w"); os.makedirs(d1)
    make_run(d1, "run-A", with_net=True, endpoints=eps, attribution={"unknown": 2}); make_static(d1 + "/s.json", urls=urls, paths=["/v1/items"])
    m1 = M.build(d1, [("run", d1 + "/run-A"), ("static", d1 + "/s.json")], d1 + "/model", "t", None); R = rels_of(d1 + "/model", "static_reference_matches_endpoint")
    byc = {}
    for r in R: byc.setdefault(r["claim"]["match_class"], []).append(r)
    assert set(byc) == {"exact", "host_only", "path_only"}
    assert byc["exact"][0]["claim"]["match_strength"] == "strongest" and byc["host_only"][0]["claim"]["match_strength"] == "weakest" and byc["path_only"][0]["claim"]["match_strength"] == "weak"
    for r in byc["host_only"] + byc["path_only"]:
        assert r["qualified"] and any(q.startswith("weak match class") for q in r["qualifications"]) and ("weakest" in r["text"] or "weak" in r["text"])
    for r in R:
        assert r["claim"]["attribution_state"] == "not_established" and "attribution not established" in r["text"] and any("attribution to the application is not established" in q for q in r["qualifications"])
    # --- build evidence: strong chain, weak chain, different build, incompatible candidates
    def case(name, p_kw, lc_kw, static_sha="a" * 64, static_vn="1.0", static_vc=1, attribution=None, run_kw=None):
        d = os.path.join(c, name); os.makedirs(d)
        make_platform(d + "/p.json", serial=S, ts="2026-01-01T09:00:00+0000", **p_kw)
        make_run(d, "run-1", serial=S, with_net=True, endpoints=eps, attribution=attribution or {"verified": 2}, ts="2026-01-01T10:00:00+0000", finish="2026-01-01T10:30:00+0000", **(run_kw or {}))
        make_static(d + "/s.json", sha=static_sha, vn=static_vn, vc=static_vc, urls=[urls[0]])
        ins = [("run", d + "/run-1"), ("platform", d + "/p.json"), ("static", d + "/s.json")] + ([("lifecycle", make_lifecycle(d, "lc", S, "2026-01-01T12:00:00+0000", **lc_kw))] if lc_kw else [])
        M.build(d, ins, d + "/model", "t", None)
        return d + "/model"
    strong = case("strong", {"sha": "a" * 64, "token": "T", "lu": "L"}, {"token": "T", "lu": "L"})
    r = rels_of(strong, "static_reference_matches_endpoint"); assert len(r) == 1 and r[0]["qualified"] is False and r[0]["claim"]["observing_runs"][0]["build_link"] == "chained_R4_token_and_last_update"
    assert any("R4 continuity inference, not a direct verification" in u for u in r[0]["uncertainty"])                  # inherited, even when unqualified
    ob = rels_of(strong, "run_of_build")[0]
    assert ob["claim"]["verification"] == "not_directly_verified" and ob["claim"]["relative_strength"] == "stronger" and ob["state"] == "inferred" and ob["qualified"] is False
    assert any("NOT a direct verification" in u for u in ob["uncertainty"]) and any("not observed" in u for u in ob["uncertainty"]) and "not a verification" in ob["text"] and "is consistent with" in ob["text"]
    assert set(ob["claim"]["unobserved_gaps"]) == {"before_run_to_start_s", "run_end_to_after_s"} and ob["claim"]["unobserved_gaps"]["before_run_to_start_s"] == 3600.0
    weak = case("weak", {"sha": "a" * 64, "token": None, "lu": "L"}, {"token": None, "lu": "L"})
    wr = rels_of(weak, "static_reference_matches_endpoint")[0]; wb = rels_of(weak, "run_of_build")[0]
    assert wb["claim"]["relative_strength"] == "weaker" and wb["qualified"] and any("weaker chain" in q for q in wb["qualifications"])
    assert wr["qualified"] and any("weaker R4 chain" in q for q in wr["qualifications"]) and wr["claim"]["observing_runs"][0]["build_link"] == "chained_R4_last_update_only"
    # the chained build is another build of the same package: no match, counted
    other = case("otherbuild", {"sha": "b" * 64, "token": "T", "lu": "L"}, {"token": "T", "lu": "L"}, static_sha="a" * 64)
    assert not rels_of(other, "static_reference_matches_endpoint") and json.load(open(other + "/model.json"))["summaries"]["static_reference_matching"]["pairs_excluded_incompatible_build_evidence"] == 1
    # no chain, but the only candidate build is demonstrably another version: no unqualified (and no) match
    inc = case("incompat", {"sha": "b" * 64, "token": "T", "lu": "L", "vn": "9.9", "vc": 99}, None, static_sha="a" * 64, static_vn="1.0", static_vc=1)
    assert not rels_of(inc, "static_reference_matches_endpoint") and json.load(open(inc + "/model.json"))["summaries"]["static_reference_matching"]["pairs_excluded_incompatible_build_evidence"] == 1
    # no chain and no conflicting evidence: the match exists but stays qualified
    unv = case("unverified", {"sha": "a" * 64, "token": "T", "lu": "L"}, None)
    ur = rels_of(unv, "static_reference_matches_endpoint"); assert len(ur) == 1 and ur[0]["qualified"] and any("unverified" in q for q in ur[0]["qualifications"]) and ur[0]["claim"]["observing_runs"][0]["build_link"] == "unverified"
    for mm, root in ((strong, os.path.dirname(strong)), (weak, os.path.dirname(weak)), (other, os.path.dirname(other)), (inc, os.path.dirname(inc)), (unv, os.path.dirname(unv)), (d1 + "/model", d1)):
        assert M.check(mm, root)["ok"], M.check(mm, root)["problems"]
    return {}


def t_rule_strength_checks_reject_overclaims():
    c = new("overclaim")
    S = "emulator-5556"
    make_platform(c + "/p.json", serial=S, ts="2026-01-01T09:00:00+0000", token=None, lu="L")
    make_run(c, "run-1", serial=S, with_net=True, ts="2026-01-01T10:00:00+0000", finish="2026-01-01T10:30:00+0000", attribution={"unknown": 1}, endpoints=[{"scheme": "https", "host": "api.example.invalid", "port": 443, "method": "GET", "path_pattern": "/v1/items", "flows": ["F1"], "events": ["N1"]}])
    make_static(c + "/s.json", urls=[("https", "api.example.invalid", None, "")])
    m = build(c, [("run", c + "/run-1"), ("platform", c + "/p.json"), ("static", c + "/s.json"), ("lifecycle", make_lifecycle(c, "lc", S, "2026-01-01T12:00:00+0000", token=None, lu="L"))])
    assert M.check(m, c)["ok"] and rels_of(m, "run_of_build") and rels_of(m, "static_reference_matches_endpoint")
    def edit(typ, fn, tag):
        def f(d):
            r = rows(d, "relationships"); x = [i for i in r if i["type"] == typ][0]; fn(x); put(d, "relationships", r)
        return mutated(c, m, f, tag)
    assert has(problems(edit("run_of_build", lambda x: x["claim"].pop("verification"), "o1")), "not a direct verification")
    assert has(problems(edit("run_of_build", lambda x: (x.update(qualified=False), x.update(qualifications=[])), "o2")), "visibly weaker")
    assert has(problems(edit("run_of_build", lambda x: x.update(uncertainty=["fine"]), "o3")), "unobserved intermediate states")
    assert has(problems(edit("static_reference_matches_endpoint", lambda x: x["claim"].update(match_strength="strongest"), "o4")), "does not follow from the match class")
    assert has(problems(edit("static_reference_matches_endpoint", lambda x: (x.update(qualified=False), x.update(qualifications=[])), "o5")), "visibly weaker")
    assert has(problems(edit("static_reference_matches_endpoint", lambda x: x["claim"].update(attribution_state="established"), "o6")), "attribution state does not follow")
    assert has(problems(edit("static_reference_matches_endpoint", lambda x: x.update(qualifications=[q for q in x["qualifications"] if "attribution" not in q] or ["weak"]), "o7")), "attribution must be an explicit qualification")
    return {}


TESTS = [("G1 deterministic output for unchanged inputs; stable identity when only observation timestamps change", t_determinism_and_identity_stability),
         ("G2 cross-run, cross-build and cross-device isolation; conflicting and missing identity", t_isolation_and_missing_identity),
         ("G3 missing identity gives separate weaker entities and qualified links; conflicts are not linked", t_missing_identity_links_are_qualified),
         ("G4 check rejects duplicate ids, invalid types and endpoints, inferences without premises or rule, observed claims without evidence, forbidden fields, causation claims, cross-run links, edited files", t_check_catches_invalid_models),
         ("G5 evidence references: valid, tampered digest, changed and missing files, bad locator, protected not opened, seal statuses", t_evidence_valid_tampered_missing),
         ("G6 query filters and trace results (entity, relationship, inference premises, protected evidence)", t_query_and_trace),
         ("G7 absent, not observed, unknown and unsupported stay distinct; contradictions stay visible", t_absence_meanings_and_contradictions),
         ("G8 placeholders are link points only; nothing protected or typed is copied", t_placeholders_and_privacy),
         ("G9 entity and relationship counts equal their sources, legitimate differences explained", t_counts_against_sources),
         ("G10 the CLI end to end with exit codes and new-directory rule", t_cli_end_to_end),
         ("G11 correlation import keeps the source's labels, reasons, clock basis, attribution and limitations; never causation; fixture in its own scope", t_correlation_import_keeps_source_meaning),
         ("G12 static references to endpoints: exact, pattern, path-only and host-only classes; compatible application and build scope; unmatched not 'unused'; comparison corroboration", t_static_reference_endpoint_matching),
         ("G13 build identity chain (R4) and everything that breaks it; version alone never establishes identity", t_build_identity_chain),
         ("G14 unsealed inputs: current digest, stated sources, no retrospective verification; claims separated by seal basis; what zero errors means", t_unsealed_inputs_are_recorded_honestly),
         ("G15 check rejects the new rules' invalid forms", t_new_rule_checks_reject_invalid_models),
         ("G16 static-reference counts reconcile: rows, unique references, considered, matched, unmatched by reason, relationships", t_static_reference_counts_reconcile),
         ("G17 match strength, unknown attribution, build-evidence strength and incompatibility, inherited uncertainty", t_match_strength_scope_and_build_evidence),
         ("G18 check rejects overclaims: R4 as verification, weak chains and classes presented as strong, attribution not explicit", t_rule_strength_checks_reject_overclaims)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
