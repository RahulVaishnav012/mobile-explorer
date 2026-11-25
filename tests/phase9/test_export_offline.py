#!/usr/bin/env python3
"""Phase 9 offline tests: the metadata-only shareable export (`network export-metadata`, me_export.py). Synthetic runs only (`.invalid` names, made-up values); no application, device, host or network is involved.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase9/test_export_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, subprocess, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_export as X                                                                               # noqa: E402

RESULTS = []
SEC = {"pw": "pw-Zx9-synthetic-77", "tok": "tok-synthetic-5c1d9a", "who": "Synthetic Person", "mail": "someone@example.invalid", "q": "qv-synthetic-31", "log": "log-synthetic-line-42", "err": "boom-synthetic-detail"}
ID, TOKSEG = "9f2c41d7a0b34e5c8d71", "Ab3dEf6hIj9kLm2NoP5qRs8"


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def body(state, text, full_state, seen, stored, lost=0, ctype="application/json"):
    return {"state": state, "kind": "json", "side": "x", "text": text, "text_bytes": len(text or ""), "content_type": ctype + "; charset=utf-8", "content_encoding": None, "encoded_bytes_total": seen, "encoded_bytes_stored": stored, "decoded_bytes_kept": 0, "reason": None,
            "full": {"state": full_state, "bytes_seen": seen, "bytes_stored": stored, "bytes_lost": lost, "sha256": "ab" * 32, "file": "F/x", "reason": None, "decoded": {"state": "identity", "bytes": 0, "sha256": None, "file": None, "reason": None},
                     "length_check": {"declared": seen, "observed": stored, "match": seen == stored}}}


def flow(i, method, host, path, status, st="complete", rb=None, qb=None, err=None, t=0.0, qn=("page",)):
    rq = {"method": method, "scheme": "https", "host": host, "port": 443, "path": path, "query_names": list(qn), "http_version": "HTTP/2.0",
          "headers": [["authorization", "Bearer " + SEC["tok"]], ["cookie", "sid=" + SEC["pw"]], ["x-user", SEC["who"]]], "body": qb or body("empty", "", "empty", 0, 0)}
    f = {"schema": "x", "flow_id": f"F{i:04d}", "full_ref": f"F{i:04d}", "request": rq, "decryption": "decrypted", "exchange_state": st, "capture_incomplete": st != "complete", "duration_ms": 12.5, "t_seen": 1_800_000_000.0 + t, "error": err,
         "client": {"tls_version": "TLSv1.3", "alpn": "h2", "address": ["127.0.0.1", 40000 + i]}, "server": {"ip": "203.0.113.5"}, "excluded_by_policy": False, "full_exchange_sha256": "cd" * 32, "raw_id_hash": "ef" * 6}
    if status:
        f["response"] = {"status": status, "reason": "OK", "http_version": "HTTP/2.0", "headers": [["set-cookie", "s=" + SEC["tok"]], ["content-type", "application/json"]], "body": rb}
    return f


def make(base, name, flows):
    run = os.path.join(base, name); os.makedirs(os.path.join(run, "network")); os.makedirs(os.path.join(run, "logs"))
    open(os.path.join(run, "network", "flows.jsonl"), "w").write("".join(json.dumps(f) + "\n" for f in flows))
    open(os.path.join(run, "network", "connections.jsonl"), "w").write(json.dumps({"t": 1.0, "event": "tls_failed_client", "server": ["tls.example.invalid", 443], "error": "handshake failed: " + SEC["err"]}) + "\n")
    open(os.path.join(run, "logs", "device-logcat.txt"), "w").write("app line " + SEC["log"] + "\n")
    return run


def snap(*paths):
    return {os.path.join(d, f): hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest() for d in paths for f in os.listdir(d)}


def t_whitelist_no_values_and_honest_completeness():
    base = os.path.join(OUT, "a"); os.makedirs(base)
    bodytxt = json.dumps({"name": SEC["who"], "password": SEC["pw"], "city": SEC["q"], "mail": SEC["mail"]})
    flows = [flow(1, "POST", "api.example.invalid", f"/v1/login/{ID}/item/{TOKSEG}/photo.jpg", 200, rb=body("captured", bodytxt, "complete", 90, 90), qb=body("captured", bodytxt, "complete", 90, 90), qn=("page", "q" + "z" * 60)),
             flow(2, "GET", "api.example.invalid", "/v1/users/12345/profile", 200, rb=body("omitted", None, "complete", 500, 500, ctype="image/png"), t=1.0),
             flow(3, "GET", "cdn.example.invalid", "/big", 200, st="partial_received", rb=body("partial", None, "partial", 900, 400), t=2.0, err={"message": "Client disconnected. " + SEC["err"], "incomplete": False}),
             flow(4, "POST", "api.example.invalid", "/v1/cancelled", None, st="partial_received", err={"message": "stream reset by client (CANCEL)"}, t=3.0, qb=body("captured", bodytxt, "complete", 90, 90)),
             flow(5, "GET", "api.example.invalid", "/v1/gone", 200, rb=body("unavailable", None, "unavailable", 0, 0), t=4.0)]
    run = make(base, "run-a", flows)
    prot = os.path.join(base, "protected-standin"); os.makedirs(prot); open(os.path.join(prot, "exchange.json"), "w").write("original " + SEC["pw"])
    before = snap(os.path.join(run, "network"), os.path.join(run, "logs"), prot)
    out = os.path.join(base, "out-a")
    res = X.build_export(run, out, "stand-in location", "ab" * 32)
    assert snap(os.path.join(run, "network"), os.path.join(run, "logs"), prot) == before, "run, device log and protected stand-in must be unchanged"
    alltext = "".join(open(os.path.join(out, n)).read() for n in sorted(os.listdir(out)))
    for k, v in SEC.items():
        assert v not in alltext, f"secret value {k} reached the metadata-only export"
    for x in (ID, TOKSEG, "cd" * 32, "Bearer", "device-logcat", "q" + "z" * 60):
        assert x not in alltext, f"{x!r} reached the export"
    assert alltext.count("ab" * 32) == 1, "the only long hash with this value is the deliberate run-level manifest hash given on the command line"
    rows = [json.loads(l) for l in open(os.path.join(out, "exchanges-metadata.jsonl"))]
    assert rows[0]["path"] == "/v1/login/{id}/item/{token}/photo.jpg" and rows[1]["path"] == "/v1/users/{num}/profile", [r["path"] for r in rows[:2]]
    assert "{name}" in rows[0]["query_names"] and "page" in rows[0]["query_names"] and "authorization" in rows[0]["request_header_names"], "names kept, odd names masked, values never"
    assert rows[2]["error_class"] == "client_disconnected" and rows[3]["error_class"] == "stream_reset" and rows[3]["status"] is None and rows[3]["response_body"] is None
    assert all("sha256" not in json.dumps(r["request_body"]) + json.dumps(r["response_body"]) for r in rows), "no per-body hashes"
    summ = json.load(open(os.path.join(out, "export-summary.json"))); sm = summ["summary"]
    assert sm["all_exchanges_and_bodies_complete"] is False and res["all_exchanges_and_bodies_complete"] is False
    assert set(sm["exchanges_not_fully_complete"]) == {"F0003", "F0004", "F0005"}, sm["exchanges_not_fully_complete"]
    assert "F0002" not in sm["exchanges_not_fully_complete"], "omitted shareable text with a complete full capture is not an incomplete capture"
    assert sm["body_capture_states"]["response"].get("partial") == 1 and sm["body_capture_states"]["response"].get("unavailable") == 1 and sm["body_shareable_text_states"]["response"].get("omitted") == 1
    assert sm["connections"]["failures"][0]["error_class"] == "tls_failure" and SEC["err"] not in json.dumps(sm)
    assert any("Not zero-risk" in x for x in summ["limitations"]) and "METADATA-ONLY" in summ["label"] and summ["evidence"]["protected_manifest_sha256"] == "ab" * 32
    man = json.load(open(os.path.join(out, "EXPORT_MANIFEST.json")))
    assert all(hashlib.sha256(open(os.path.join(out, n), "rb").read()).hexdigest() == h for n, h in man["files_sha256"].items())
    return {"rows": len(rows), "not_fully_complete": sm["exchanges_not_fully_complete"]}


def t_complete_only_when_true_and_unjudgeable_is_not_complete():
    base = os.path.join(OUT, "b"); os.makedirs(base)
    ok = make(base, "run-ok", [flow(1, "GET", "api.example.invalid", "/v1/ok", 200, rb=body("captured", "{}", "complete", 2, 2))])
    X.build_export(ok, os.path.join(base, "out-ok"))
    assert json.load(open(os.path.join(base, "out-ok", "export-summary.json")))["summary"]["all_exchanges_and_bodies_complete"] is True
    nofull = body("omitted", None, None, 0, 0); nofull.pop("full")                                   # a run without full capture: an omitted text cannot be judged
    nf = make(base, "run-nofull", [flow(1, "GET", "api.example.invalid", "/v1/x", 200, rb=nofull)])
    X.build_export(nf, os.path.join(base, "out-nf"))
    s = json.load(open(os.path.join(base, "out-nf", "export-summary.json")))["summary"]
    assert s["all_exchanges_and_bodies_complete"] is False and s["exchanges_whose_body_completeness_cannot_be_judged"] == ["F0001"], s


def t_refusals_and_cli():
    base = os.path.join(OUT, "c"); os.makedirs(base)
    run = make(base, "run", [flow(1, "GET", "api.example.invalid", "/v1/ok", 200, rb=body("captured", "{}", "complete", 2, 2))])
    out = os.path.join(base, "out"); X.build_export(run, out)
    for bad, why in ((out, "existing"), (os.path.join(run, "inside"), "nested")):
        try:
            X.build_export(run, bad); raise AssertionError("must refuse an " + why + " output")
        except ValueError:
            pass
    assert not os.path.exists(os.path.join(run, "inside"))
    try:
        X.build_export(os.path.join(base, "nope"), os.path.join(base, "out-nope")); raise AssertionError("a missing run must be refused")
    except ValueError:
        pass
    leak = make(base, "run-leak", [flow(1, "GET", "a" * 40 + ".example.invalid", "/x", 200, rb=body("captured", "{}", "complete", 2, 2))])
    try:
        X.build_export(leak, os.path.join(base, "out-leak")); raise AssertionError("a secret-shaped host must make the export refuse")
    except ValueError as e:
        assert "nothing was written" in str(e) and not os.path.exists(os.path.join(base, "out-leak"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("ME_") or k == "ME_TEST_OUT"}
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "network", "export-metadata", "--run", run, "--out", os.path.join(base, "out-cli")], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and json.loads(r.stdout.strip().splitlines()[-1])["ok"], r.stdout[-300:] + r.stderr[-300:]
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "network", "export-metadata", "--run", run, "--out", os.path.join(base, "out-cli")], capture_output=True, text=True, env=env)
    assert r.returncode == 64, "an existing output directory is a usage error"


def t_sanitizers_and_independence():
    cases = {"/crewapi/login": "/crewapi/login", "/a/12345/b": "/a/{num}/b", "/img/074eb672ed584ec59e06.jpg": "/img/{id}.jpg", "/u/someone@example.invalid": "/u/{email}", "/x/load_jsos_trips_stops": "/x/load_jsos_trips_stops",
             "/v1/550e8400-e29b-41d4-a716-446655440000/y": "/v1/{id}/y"}
    for k, v in cases.items():
        assert X.sanitize_path(k) == v, (k, X.sanitize_path(k))
    assert X.safe_name("page") == "page" and X.safe_name("q" * 80) == "{name}" and X.safe_name(None) == "{name}"
    assert X.error_class({"message": "weird"}) == "other" and X.error_class(None) is None
    src = open(os.path.join(SCRIPTS, "me_export.py")).read()
    assert "crewhub" not in src.lower() and "wtcrew" not in src.lower() and "import socket" not in src and "urllib" not in src, "generic: no target identifiers, no network access"


TESTS = [("E1 metadata-only export: whitelist, no body text, header or query values, no app log messages or body hashes; ids masked; partial/unavailable/failed exchanges reported; run and protected stand-in unchanged", t_whitelist_no_values_and_honest_completeness),
         ("E2 'all complete' only when the source shows it; an unjudgeable body is not called complete", t_complete_only_when_true_and_unjudgeable_is_not_complete),
         ("E3 refusals (existing, nested, missing, secret-shaped output) and the CLI", t_refusals_and_cli),
         ("E4 path and name sanitizers; the module is generic and does no network access", t_sanitizers_and_independence)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
