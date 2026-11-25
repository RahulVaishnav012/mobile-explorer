#!/usr/bin/env python3
"""Live regression check for the `route_upstream` routing aid and persistent client connections (not part of the offline suites).

Run it ON THE EXECUTION HOST (it starts a throwaway fixture server and a throwaway capture proxy on its own loopback ports; it never touches a device, the owner's listener or an ME session):

    python3 live_route_keepalive_check.py --addon-dir DIR_WITH_me_mitm_addon.py_AND_me_redact.py --fixture fixture_server.py \
        --mitmdump ~/me-engines/mitmproxy/bin/mitmdump --confdir ~/me-engines/mitmproxy-conf --upstream-ca server-cert.pem [--requests 60]

It reproduces the old failure (the 6th request on a persistent client connection through a routed origin waited forever) and goes well beyond that count. Checks: every request answered, each
response matches its own request, the server received the requests in the order sent, the proxy recorded each exchange as the client sent it (original destination) with the actual upstream
separately, upstream connections were reused (not one per request), routed HTTPS is still verified against the name the client asked for (a wrong name fails and never reaches the server),
and the throwaway processes and ports are gone at the end. Exit code 0 only if every check passed. Values are synthetic; nothing external is contacted.
"""
import argparse, http.client, json, os, shutil, socket, ssl, subprocess, sys, tempfile, threading, time

OK = []


def check(name, cond, detail=""):
    OK.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(detail)) if detail else ""), flush=True)


def wait_port(port, tries=40):
    for _ in range(tries):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
            return True
        except OSError:
            time.sleep(0.25)
    return False


def read_log(path):
    try:
        return [json.loads(l) for l in open(path) if l.strip()]
    except OSError:
        return []


def estab_to(port):
    r = subprocess.run(["ss", "-tan"], capture_output=True, text=True)
    return sum(1 for l in r.stdout.splitlines() if "ESTAB" in l and l.split()[4].endswith(f":{port}"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--addon-dir", required=True); ap.add_argument("--fixture", required=True); ap.add_argument("--mitmdump", required=True)
    ap.add_argument("--confdir", required=True); ap.add_argument("--upstream-ca", required=True); ap.add_argument("--requests", type=int, default=60)
    ap.add_argument("--proxy-port", type=int, default=18972); ap.add_argument("--http-port", type=int, default=18981); ap.add_argument("--https-port", type=int, default=18943)
    ap.add_argument("--out", help="keep the evidence (flows, server log) in this NEW directory instead of a temp directory")
    a = ap.parse_args()
    T = a.out or tempfile.mkdtemp(prefix="me-route-check-")
    if a.out:
        os.makedirs(a.out, mode=0o700)
    srv_key = os.path.join(os.path.dirname(os.path.abspath(a.upstream_ca)), "server-key.pem")
    procs = []
    try:
        slog = os.path.join(T, "server.jsonl")
        fx = subprocess.Popen([sys.executable, a.fixture, "--http-port", str(a.http_port), "--https-port", str(a.https_port), "--cert", a.upstream_ca, "--key", srv_key, "--log", slog],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); procs.append(fx)
        cfg = {"out_dir": os.path.join(T, "out"), "run_id": "route-check", "session_id": "s1", "bodies": True, "allowed_upstream": ["^127\\.0\\.0\\.1$"],
               "route_upstream": [{"from_host": "netlab.test", "from_port": a.http_port, "to_host": "127.0.0.1", "to_port": a.http_port},
                                  {"from_host": "netlab.test", "from_port": a.https_port, "to_host": "127.0.0.1", "to_port": a.https_port},
                                  {"from_host": "wrong.test", "from_port": a.https_port, "to_host": "127.0.0.1", "to_port": a.https_port}]}
        json.dump(cfg, open(os.path.join(T, "cfg.json"), "w"))
        for f in ("me_mitm_addon.py", "me_redact.py"):
            shutil.copy(os.path.join(a.addon_dir, f), T)
        env = dict(os.environ, ME_CAPTURE_CONFIG=os.path.join(T, "cfg.json"), ME_CAPTURE_SESSION="s1")
        px = subprocess.Popen([a.mitmdump, "--listen-host", "127.0.0.1", "--listen-port", str(a.proxy_port), "--set", "confdir=" + a.confdir, "-s", os.path.join(T, "me_mitm_addon.py"),
                               "--set", "termlog_verbosity=warn", "--set", "flow_detail=0", "--set", "connection_strategy=lazy", "--set", "upstream_cert=false",
                               "--set", "ssl_verify_upstream_trusted_ca=" + a.upstream_ca], env=env, stdout=open(os.path.join(T, "proxy.log"), "w"), stderr=subprocess.STDOUT); procs.append(px)
        check("fixture and proxy started", wait_port(a.http_port) and wait_port(a.proxy_port) and wait_port(a.https_port))
        N = a.requests

        def conn(timeout=8):
            return http.client.HTTPConnection("127.0.0.1", a.proxy_port, timeout=timeout)

        def get(c, host, port, path, rid):
            c.request("GET", f"http://{host}:{port}{path}", headers={"Host": f"{host}:{port}", "X-Netlab-Request-Id": rid})
            r = c.getresponse()
            return r.status, r.read()

        # A: one persistent client connection, routed origin only, far beyond the old failure count (6)
        c, bad, order = conn(), [], []
        peak = 0
        for i in range(N):
            rid = f"A-{i}"
            try:
                st, body = get(c, "netlab.test", a.http_port, f"/api/items/{i}", rid)
                order.append(rid)
                if st != 200 or json.loads(body).get("id") != i:
                    bad.append((i, st))
            except Exception as e:
                bad.append((i, type(e).__name__)); break
            peak = max(peak, estab_to(a.http_port))
        c.close()
        check(f"A routed keep-alive: {N} requests on one connection, all answered, each response matches its request (old failure: 6th stalled)", not bad and len(order) == N, bad[:3])
        check("A upstream connections were reused (peak open upstream connections <= 2, not one per request)", peak <= 2, f"peak={peak}")
        # B: routed and direct origins alternating on one connection
        c, bad, sent = conn(), [], []
        for i in range(N):
            rid = f"B-{i}"
            host = "netlab.test" if i % 2 == 0 else "127.0.0.1"
            try:
                st, body = get(c, host, a.http_port, f"/api/items/{1000 + i}", rid); sent.append(rid)
                if st != 200 or json.loads(body).get("id") != 1000 + i:
                    bad.append((i, st))
            except Exception as e:
                bad.append((i, type(e).__name__)); break
        c.close()
        check(f"B routed and direct alternating on one connection: {N} requests, all matched", not bad and len(sent) == N, bad[:3])
        # C: four concurrent persistent connections
        res = {}
        def worker(w):
            cc, ok = conn(), True
            for i in range(N // 2):
                try:
                    st, body = get(cc, "netlab.test", a.http_port, f"/api/items/{w * 100000 + i}", f"C{w}-{i}")
                    ok = ok and st == 200 and json.loads(body).get("id") == w * 100000 + i
                except Exception:
                    ok = False; break
            res[w] = ok; cc.close()
        ts = [threading.Thread(target=worker, args=(w,)) for w in range(4)]
        [t.start() for t in ts]; [t.join() for t in ts]
        check("C four concurrent persistent connections through the routed origin, all matched", len(res) == 4 and all(res.values()), res)
        # D: routed HTTPS keep-alive, verified against the name the client asked for
        ctx = ssl.create_default_context(cafile=os.path.join(a.confdir, "mitmproxy-ca-cert.pem"))
        dbad, dn = [], max(12, N // 3)
        try:
            hc = http.client.HTTPSConnection("127.0.0.1", a.proxy_port, context=ctx, timeout=8)
            hc.set_tunnel("netlab.test", a.https_port)
            for i in range(dn):
                hc.request("GET", f"/api/items/{5000 + i}", headers={"X-Netlab-Request-Id": f"D-{i}"})
                r = hc.getresponse(); body = r.read()
                if r.status != 200 or json.loads(body).get("id") != 5000 + i:
                    dbad.append((i, r.status))
            hc.close()
        except Exception as e:
            dbad.append(("exc", type(e).__name__, str(e)[:80]))
        check(f"D routed HTTPS keep-alive: {dn} requests on one tunnel, upstream verified, all matched", not dbad, dbad[:3])
        # E: a different name routed to the same server must fail upstream verification and never reach the server
        ebad = None
        try:
            ec = http.client.HTTPSConnection("127.0.0.1", a.proxy_port, context=ctx, timeout=8)
            ec.set_tunnel("wrong.test", a.https_port)
            ec.request("GET", "/api/items/9", headers={"X-Netlab-Request-Id": "E-wrong-name"})
            r = ec.getresponse(); r.read(); ebad = r.status
            ec.close()
        except Exception as e:
            ebad = "error:" + type(e).__name__
        check("E wrong name routed to the fixture: upstream verification fails (no 200)", ebad != 200, f"result={ebad}")
        time.sleep(1.5)
        # evidence and ordering
        srv = read_log(slog)
        ids = [r.get("request_id") for r in srv]
        a_sent = [f"A-{i}" for i in range(N)]
        check("ordered server receipt: scenario A requests arrived in the order sent, none missing, none duplicated", [x for x in ids if x and x.startswith("A-")] == a_sent)
        check("scenario B and D requests reached the server exactly once each", sum(1 for x in ids if x and x.startswith("B-")) == N and sum(1 for x in ids if x and x.startswith("D-")) == dn)
        check("the wrong-name request never reached the server", "E-wrong-name" not in ids)
        px.terminate(); px.wait(timeout=15)
        flows = read_log(os.path.join(T, "out", "flows.jsonl"))
        routed = [f for f in flows if f["request"]["host"] == "netlab.test"]
        check("evidence: routed exchanges are recorded with the client's original destination and a separate actual upstream",
              routed and all(f.get("routed_to", {}).get("host") == "127.0.0.1" and f["server"]["address"][0] == "127.0.0.1" for f in routed if f.get("response")), f"routed flows={len(routed)}")
        check("evidence: the client's Host header is recorded as sent", all(any(k.lower() == "host" and v.startswith("netlab.test") for k, v in f["request"]["headers"]) for f in routed if f.get("response")))
        complete = [f for f in flows if f.get("response")]
        check("evidence: every answered request is a complete recorded exchange (none left incomplete)", len(complete) == len([x for x in ids if x]) and not [f for f in flows if (f.get("error") or {}).get("incomplete") and f.get("request", {}).get("host") == "netlab.test"],
              f"complete={len(complete)} server={len(ids)}")
        errs = os.path.join(T, "out", "errors.jsonl")
        check("no addon errors", not os.path.exists(errs) or not open(errs).read().strip())
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=15)
            except Exception:
                p.kill()
        time.sleep(0.5)
        gone = all(not wait_port(pt, 2) for pt in (a.proxy_port, a.http_port, a.https_port))
        check("cleanup: throwaway proxy and fixture stopped, ports free", gone and all(p.poll() is not None for p in procs))
        if not a.out:
            shutil.rmtree(T, ignore_errors=True)
    print(f"{sum(OK)} passed, {len(OK) - sum(OK)} failed")
    return 0 if all(OK) else 1


if __name__ == "__main__":
    sys.exit(main())
