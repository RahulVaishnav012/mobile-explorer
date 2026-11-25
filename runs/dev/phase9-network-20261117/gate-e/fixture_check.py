#!/usr/bin/env python3
"""Gate E focused fixture check (development evidence, not part of the skill). Drives a managed full-capture proxy (me_netcap.MitmproxyEngine) on the execution host, sends large, compressed and binary
bodies through it with curl, then compares the protected bodies with three independent truths: the fixture server's own log, the bytes curl received, and a local recomputation of the fixture's deterministic response."""
import base64, hashlib, json, os, random, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../../mobile-explorer/scripts")); sys.path.insert(0, os.path.join(HERE, "../fixture"))
sys.dont_write_bytecode = True
import me_netcap as C, fixture_server as F
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "mobile-explorer-host"]
OUT = os.path.join(HERE, "fixture-check")
os.makedirs(OUT, exist_ok=True)


def ssh(script, timeout=120, inp=None):
    r = subprocess.run(SSH + ["bash -s"], input=script, capture_output=True, text=True, timeout=timeout)
    return {"status": "ok", "stdout": r.stdout, "stderr": r.stderr, "exit_code": r.returncode}


class SshHost:
    def __init__(self, run_id):
        self.run_id, self.events = run_id, []
    def log(self, kind, **kw): self.events.append(dict(t=round(time.time(), 3), kind=kind, **kw))
    def exec(self, command, timeout_s): return ssh(command, timeout_s)
    def start_daemon(self, name, command, wait_s=20, max_s=86400, lease_bound=True):
        b = base64.b64encode(command.encode()).decode()
        r = ssh(f'mkdir -p ~/.me-runs/{self.run_id}; echo {b} | base64 -d > ~/.me-runs/{self.run_id}/{name}.sh; setsid nohup bash ~/.me-runs/{self.run_id}/{name}.sh > ~/.me-runs/{self.run_id}/{name}.log 2>&1 < /dev/null & echo $!')
        return int(r["stdout"].strip().splitlines()[-1])
    def close(self): pass


def main():
    run_id = "me-gatee-fixture-" + time.strftime("%Y%m%dT%H%M%S")
    pol = C.load_policy(os.path.join(HERE, "policy-fixture.json"))
    pol["full_capture"]["dir"] = pol["full_capture"]["dir"]
    host = SshHost(run_id)
    res = {"run_id": run_id, "checks": [], "requests": []}
    chk = lambda name, ok, detail=None: (res["checks"].append({"check": name, "pass": bool(ok), "detail": detail}), print(("PASS " if ok else "FAIL ") + name, detail if not ok else ""))
    # fixture server on the execution host (loopback only; a Gate E step, never started by ME code)
    ssh("mkdir -p ~/me-engines/gate-e")
    subprocess.run(["scp", "-q", os.path.join(HERE, "../fixture/fixture_server.py"), "mobile-explorer-host:me-engines/gate-e/fixture_server.py"], check=True, timeout=60)
    ssh("cd ~/me-engines/gate-e && rm -f server-log.jsonl && (setsid nohup python3 fixture_server.py --http-port 18081 --https-port 18443 --cert ~/me-engines/netlab-server/server-cert.pem --key ~/me-engines/netlab-server/server-key.pem --log ~/me-engines/gate-e/server-log.jsonl > server.out 2>&1 < /dev/null & echo $! > server.pid); sleep 1; cat server.pid")
    eng = C.MitmproxyEngine(host, pol, run_id)
    try:
        caps = eng.check_capabilities()
        chk("mitmdump available and listen port free", caps["mitmdump"]["state"] == "available" and caps["listen_port"]["free"], caps["listen_port"])
        eng.initialize()
        st = eng.start_capture("intercept")
        chk("managed proxy started", st["ready"], st)
        cadir = "$HOME/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem"
        W = "~/me-engines/gate-e/work"
        ssh(f"rm -rf {W}; mkdir -p {W}")
        up = random.Random(11).randbytes(2 * 1024 * 1024)
        ssh(f"cat > {W}/upload.bin", inp=None) if False else None
        subprocess.run(SSH + [f"cat > {W[2:] if False else 'me-engines/gate-e/work/upload.bin'}"], input=up, timeout=60, check=True)
        px = "-x http://127.0.0.1:18095"
        reqs = [
            ("large_text_http", f"curl -sS {px} -o {W}/r1.out 'http://netlab.test:18081/api/large?kb=4096'", "GET", "/api/large?kb=4096"),
            ("large_gzip_http", f"curl -sS {px} -H 'Accept-Encoding: gzip' -o {W}/r2.out 'http://netlab.test:18081/api/large?kb=4096&gzip=1'", "GET", "/api/large?kb=4096&gzip=1"),
            ("binary_http", f"curl -sS {px} -o {W}/r3.out 'http://netlab.test:18081/api/binary?kb=3072&seed=5'", "GET", "/api/binary?kb=3072&seed=5"),
            ("binary_upload_http", f"curl -sS {px} -H 'Content-Type: application/octet-stream' --data-binary @$HOME/me-engines/gate-e/work/upload.bin -o {W}/r4.out 'http://netlab.test:18081/api/upload'", "POST", "/api/upload"),
            ("large_gzip_https", f"curl -sS {px} --cacert {cadir} -H 'Accept-Encoding: gzip' -o {W}/r5.out 'https://netlab.test:18443/api/large?kb=2048&gzip=1'", "GET", "/api/large?kb=2048&gzip=1"),
            ("binary_https", f"curl -sS {px} --cacert {cadir} -o {W}/r6.out 'https://netlab.test:18443/api/binary?kb=1024&seed=9'", "GET", "/api/binary?kb=1024&seed=9"),
            ("sensitive_http", f"curl -sS {px} -H 'Authorization: Bearer SYNTHETIC-BEARER-0001' -H 'Cookie: sid=SYNTHETIC-COOKIE' -o {W}/r7.out 'http://netlab.test:18081/api/sensitive?token=synthetic-query-token'", "GET", "/api/sensitive?token=synthetic-query-token"),
            ("redirect_followed", f"curl -sS -L {px} -o {W}/r8.out 'http://netlab.test:18081/api/redirect'", "GET", "/api/redirect"),
        ]
        for name, cmd, m, path in reqs:
            r = ssh(cmd, 120)
            res["requests"].append({"name": name, "method": m, "path": path, "curl_exit": r["exit_code"], "curl_err": r["stderr"][:160]})
            chk("curl " + name, r["exit_code"] == 0, r["stderr"][:160])
        # an interrupted download: the client leaves after 2 s; the exchange is partial and must be reported as such
        r = ssh(f"curl -sS {px} --limit-rate 300k --max-time 3 -o {W}/r9.out 'http://netlab.test:18081/api/large?kb=16384'; echo rc=$?", 30)
        res["requests"].append({"name": "client_leaves_early", "method": "GET", "path": "/api/large?kb=16384", "curl_exit": None, "note": r["stdout"].strip()[-20:]})
        time.sleep(3)
        sm = ssh(f"cd {W} && sha256sum r*.out upload.bin; wc -c r*.out")["stdout"]
        res["client_side"] = sm
        stop = eng.stop_capture()
        res["stop"] = stop
        time.sleep(1)
        got = eng.export_evidence(os.path.join(OUT, "redacted-export"))
        res["export"] = got
        base = f"/home/kali/me-protected-evidence/phase9-gate-e-fixture/{run_id}/{eng.sid}"
        res["protected_dir"] = base
        ls = ssh(f"cd {base} && ls -la --time-style=+ . F*/ | head -120; stat -c '%a %n' . {base}/.. F*/* | sort | uniq -c | head -50")["stdout"]
        open(os.path.join(OUT, "protected-listing.txt"), "w").write(ls)
        summ = json.load(open(os.path.join(OUT, "redacted-export", "addon-capture-summary.json")))
        res["addon_summary"] = summ
        # compare
        slog = [json.loads(l) for l in ssh("cat ~/me-engines/gate-e/server-log.jsonl")["stdout"].splitlines() if l.strip()]
        ex = {}
        for fid in sorted({r["flow_id"] for r in (json.loads(l) for l in open(os.path.join(OUT, "redacted-export", "flows.jsonl")))}):
            ex[fid] = json.loads(ssh(f"cat {base}/{fid}/exchange.json")["stdout"])
        # independent hashes of the protected files (computed on the host, not read from the record)
        hs = ssh(f"cd {base} && sha256sum F*/*.body F*/*.decoded 2>/dev/null; wc -c F*/*.body F*/*.decoded 2>/dev/null")["stdout"]
        files = {}
        for line in hs.splitlines():
            p = line.split()
            if len(p) == 2 and len(p[0]) == 64: files[p[1]] = {"sha256": p[0]}
            elif len(p) == 2 and p[0].isdigit(): files.setdefault(p[1], {})["bytes"] = int(p[0])
        res["protected_files"] = files
        by_path = {}
        for fid, e in ex.items(): by_path.setdefault(e["request"]["url"].split("netlab.test")[-1].split(":", 1)[-1] if False else e["request"]["url"], []).append((fid, e))
        res["exchanges"] = {fid: {"url": e["request"]["url"].replace("token=synthetic-query-token", "token=<q>"), "status": (e["response"] or {}).get("status"), "state": e["exchange_state"], "req": {k: e["request"]["body"].get(k) for k in ("state", "bytes_stored", "sha256")}, "res": {k: ((e["response"] or {}).get("body") or {}).get(k) for k in ("state", "bytes_stored", "sha256", "reason", "content_encoding")}, "decoded": (((e["response"] or {}).get("body") or {}).get("decoded") or {})} for fid, e in ex.items()}
        # expected values recomputed from the fixture's deterministic route(), independent of server and capture
        def expect(method, path, hdr=None, body=b""):
            return F.route(method, path, hdr or {}, body)
        def find(path_part, method="GET", scheme="http"):
            return next(((fid, e) for fid, e in ex.items() if path_part in e["request"]["url"] and e["request"]["method"] == method and e["request"]["url"].startswith(scheme)), (None, None))
        client_sha = {l.split()[1]: l.split()[0] for l in sm.splitlines() if len(l.split()) == 2 and len(l.split()[0]) == 64}
        client_file = {"large_text_http": "r1.out", "large_gzip_http": "r2.out", "binary_http": "r3.out", "large_gzip_https": "r5.out", "binary_https": "r6.out"}
        def check_get(label, path, scheme, gz):
            fid, e = find(path.split("?")[0] + "?" + path.split("?")[1], "GET", scheme)
            if not e: return chk(label + ": exchange found", False)
            st_, h_, exp = expect("GET", path, {"Accept-Encoding": "gzip"})
            body = e["response"]["body"]
            fsha = files.get(f"{fid}/response.body", {}).get("sha256")
            body_len = body["bytes_stored"]
            qh = {k: hashlib.sha256(v.encode()).hexdigest()[:12] for k, v in __import__("urllib.parse", fromlist=["x"]).parse_qsl(path.split("?", 1)[1])}
            srv = next((x for x in slog if x["path"] == path.split("?")[0] and x["scheme"] == scheme and x["response_bytes"] == body_len and x["status"] == 200 and x["query"] == qh), None)
            chk(label + ": state complete", body["state"] == "complete" and e["exchange_state"] == "complete", body["state"])
            chk(label + ": host-computed length equals the server's byte count", srv is not None and body["bytes_stored"] == srv["response_bytes"] == files.get(f"{fid}/response.body", {}).get("bytes"), [body["bytes_stored"], srv and srv["response_bytes"]])
            chk(label + ": host-computed file hash equals the fixture server's own logged hash", srv is not None and fsha == srv["response_sha256"], fsha)
            if not gz:
                chk(label + ": and equals the deterministic local recomputation", fsha == hashlib.sha256(exp).hexdigest())
            cs = client_sha.get(client_file[label])
            chk(label + ": and equals the bytes curl received", cs == fsha, cs)
            if gz:
                plain = F.route("GET", path.replace("&gzip=1", ""), {}, b"")[2]
                d = body["decoded"]
                chk(label + ": decoded copy separate and equals the uncompressed truth", d["state"] == "decoded" and files.get(f"{fid}/response.body.decoded", {}).get("sha256") == hashlib.sha256(plain).hexdigest() and d["bytes"] == len(plain), d)
                chk(label + ": content-encoding recorded", body["content_encoding"] == "gzip")
                res.setdefault("largest", []).append(len(plain))
            return fid
        check_get("large_text_http", "/api/large?kb=4096", "http", False)
        check_get("large_gzip_http", "/api/large?kb=4096&gzip=1", "http", True)
        check_get("binary_http", "/api/binary?kb=3072&seed=5", "http", False)
        check_get("large_gzip_https", "/api/large?kb=2048&gzip=1", "https", True)
        check_get("binary_https", "/api/binary?kb=1024&seed=9", "https", False)
        fid, e = find("/api/upload", "POST")
        if e:
            rb = e["request"]["body"]
            chk("binary upload: request body complete, length and hash equal what the server received", rb["state"] == "complete" and rb["bytes_stored"] == len(up) and rb["sha256"] == hashlib.sha256(up).hexdigest() and any(s["path"] == "/api/upload" and s["request_sha256"] == rb["sha256"] and s["request_bytes"] == len(up) for s in slog), rb)
            chk("binary upload: host-computed hash of protected request body", files.get(f"{fid}/request.body", {}).get("sha256") == hashlib.sha256(up).hexdigest())
        # redirects are separate exchanges
        reds = [x for x in ex.values() if x["request"]["url"].endswith("/api/redirect") or x["request"]["url"].endswith("/api/items/1")]
        chk("redirect and its target are two exchanges", len(reds) == 2 and sorted((x["response"] or {}).get("status") for x in reds) == [200, 302], [(x["request"]["url"][-20:], (x["response"] or {}).get("status")) for x in reds])
        r302 = next((x for x in reds if (x["response"] or {}).get("status") == 302), None)
        chk("empty redirect body recorded as empty, not omitted", r302 and r302["response"]["body"]["state"] == "empty")
        # sensitive values: in the protected exchange, not in the redacted export
        fidS, eS = find("/api/sensitive", "GET")
        prot = json.dumps(eS)
        shareable = open(os.path.join(OUT, "redacted-export", "flows.jsonl")).read() + open(os.path.join(OUT, "redacted-export", "addon-capture-summary.json")).read()
        chk("protected exchange keeps the credentials and the query value", "SYNTHETIC-BEARER-0001" in prot and "SYNTHETIC-COOKIE" in prot and "synthetic-query-token" in prot)
        chk("redacted export holds none of the synthetic secrets", not any(x in shareable for x in ("SYNTHETIC-BEARER-0001", "SYNTHETIC-COOKIE", "synthetic-query-token", "synthetic-password-9", "SYNTH-TOKEN-0001", "synthetic-key-9")))
        rb = open(os.path.join(OUT, "redacted-export", "flows.jsonl")).read()
        # partial exchange from the client leaving
        part = [x for x in ex.values() if "kb=16384" in x["request"]["url"]]
        res["client_left_early_exchange"] = [{"state": x["exchange_state"], "res": (x["response"] or {}).get("body"), "error": x.get("error")} for x in part]
        chk("client-left-early exchange is not labelled complete", all(x["exchange_state"] != "complete" for x in part) and bool(part), res["client_left_early_exchange"])
        chk("addon summary: capture not incomplete, manifest hash present", summ["full_capture"]["capture_incomplete"] is False and bool(summ["full_capture"]["manifest_sha256"]), {k: summ["full_capture"].get(k) for k in ("capture_incomplete", "incomplete_reasons")})
        mh = ssh(f"sha256sum {base}/manifest.json")["stdout"].split()[0]
        chk("manifest hash in the redacted summary equals the host-computed hash", mh == summ["full_capture"]["manifest_sha256"])
        perms = ssh(f"find {base} -type f ! -perm 600 | wc -l; find /home/kali/me-protected-evidence -type d ! -perm 700 | wc -l")["stdout"].split()
        chk("protected files are 0600 and directories 0700", perms == ["0", "0"], perms)
        chk("no CA private key in the protected evidence", ssh(f"grep -rl 'BEGIN .*PRIVATE KEY' {base} | wc -l")["stdout"].strip() == "0")
        res["largest_body_bytes"] = summ["full_capture"]["largest_body"]
    finally:
        try:
            eng.stop_capture()
        except Exception as e:                                                          # noqa: BLE001
            res["stop_error"] = str(e)
        res["session_cleanup"] = eng.cleanup()
        ssh("kill $(cat ~/me-engines/gate-e/server.pid) 2>/dev/null; sleep 1; pgrep -af fixture_server | wc -l")
        json.dump(res, open(os.path.join(OUT, "fixture-check.json"), "w"), indent=1)
    fails = [c for c in res["checks"] if not c["pass"]]
    print(f"{len(res['checks']) - len(fails)} passed, {len(fails)} failed")


main()
