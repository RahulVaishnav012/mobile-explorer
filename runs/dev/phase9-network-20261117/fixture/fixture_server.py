#!/usr/bin/env python3
"""NetLab fixture server (development evidence, not part of the skill). Synthetic data only. Binds the loopback address only. `route()` is pure, so its behavior is tested without sockets.

    python3 fixture_server.py --http-port 18081 [--https-port 18443 --cert C.pem --key K.pem] --log server-log.jsonl

The server writes its OWN log (independent validation evidence): method, path, query parameter names (values are hashed), request header names, body length and sha256, status, response size.
It never opens a connection to anything. It is NOT started by any ME code; starting it is a Gate C step."""
import argparse, gzip, hashlib, http.server, json, ssl, sys, threading, time, urllib.parse

SYNTH = {"password": "synthetic-password-9", "api_key": "synthetic-key-9", "token": "SYNTH-TOKEN-0001", "email": "synthetic.user@example.invalid"}


def route(method, path, headers, body):
    """-> (status, response headers dict, body bytes). Deterministic."""
    u = urllib.parse.urlsplit(path)
    q = dict(urllib.parse.parse_qsl(u.query))
    p = u.path
    H = {"Content-Type": "application/json"}
    if method == "GET" and p.startswith("/api/items/") and p.rsplit("/", 1)[1].isdigit():
        n = int(p.rsplit("/", 1)[1])
        H["Set-Cookie"] = "session=synthetic-session-value; Path=/"
        return 200, H, json.dumps({"id": n, "name": f"item-{n}", "email": SYNTH["email"], "api_key": SYNTH["api_key"]}).encode()
    if method == "POST" and p == "/api/items":
        try:
            keys = sorted(json.loads(body or b"{}").keys())
        except ValueError:
            return 400, H, b'{"error": "bad json"}'
        return 201, H, json.dumps({"created": True, "received_keys": keys, "id": 1001}).encode()
    if method == "GET" and p == "/api/sensitive":
        H["Set-Cookie"] = "auth=synthetic-auth-cookie; Path=/; HttpOnly"
        return 200, H, json.dumps({"user": "synthetic", "password": SYNTH["password"], "token": SYNTH["token"], "nested": {"api_key": SYNTH["api_key"]}, "email": SYNTH["email"]}).encode()
    if method == "GET" and p == "/api/large":
        kb = max(1, min(int(q.get("kb", "1")), 16384))
        data = (("line of synthetic text 0123456789 abcdefghijklmnopqrstuvwxyz\n" * 20)[:1024] * kb).encode()
        H["Content-Type"] = "text/plain"
        if q.get("gzip") == "1" and "gzip" in (headers.get("Accept-Encoding") or ""):
            data = gzip.compress(data)
            H["Content-Encoding"] = "gzip"
        return 200, H, data
    if method == "GET" and p == "/api/binary":                      # deterministic opaque bytes (not text, not compressed): ground truth is recomputable from kb and seed
        import random
        kb = max(1, min(int(q.get("kb", "1")), 16384))
        H["Content-Type"] = "application/octet-stream"
        return 200, H, random.Random(int(q.get("seed", "1"))).randbytes(kb * 1024)
    if method == "POST" and p == "/api/upload":                    # accepts any bytes; the reply states what the server received (independent of the capture)
        return 200, H, json.dumps({"received_bytes": len(body), "received_sha256": hashlib.sha256(body).hexdigest()}).encode()
    if method == "GET" and p == "/api/slow":
        time.sleep(min(int(q.get("ms", "500")), 5000) / 1000.0)
        return 200, H, b'{"slow": true}'
    if method == "GET" and p == "/api/redirect":
        H["Location"] = "/api/items/1"
        return 302, H, b""
    return 404, H, b'{"error": "not found"}'


class Handler(http.server.BaseHTTPRequestHandler):
    log_path = None
    protocol_version = "HTTP/1.1"

    def _do(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        st, hd, out = route(self.command, self.path, self.headers, body)
        self.send_response(st)
        for k, v in hd.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)
        u = urllib.parse.urlsplit(self.path)
        rec = {"t": round(time.time(), 6), "scheme": "https" if isinstance(self.connection, ssl.SSLSocket) else "http", "method": self.command, "path": u.path,
               "query": {k: hashlib.sha256(v.encode()).hexdigest()[:12] for k, v in urllib.parse.parse_qsl(u.query)}, "request_header_names": sorted(k.lower() for k in self.headers.keys()), "request_id": self.headers.get("X-Netlab-Request-Id"), "host_header": self.headers.get("Host"),
               "request_bytes": len(body), "request_sha256": hashlib.sha256(body).hexdigest(), "status": st, "response_bytes": len(out), "response_sha256": hashlib.sha256(out).hexdigest(),
               "client": list(self.client_address)[:2]}
        with open(self.log_path, "a") as fh:
            fh.write(json.dumps(rec) + "\n")

    do_GET = do_POST = do_PUT = do_DELETE = _do

    def log_message(self, *a):
        pass


def serve(port, log_path, cert=None, key=None):
    class H(Handler):
        pass
    H.log_path = log_path
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    if cert:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    return srv


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--http-port", type=int, default=18081); ap.add_argument("--https-port", type=int); ap.add_argument("--cert"); ap.add_argument("--key"); ap.add_argument("--log", required=True)
    a = ap.parse_args()
    servers = [serve(a.http_port, a.log)] + ([serve(a.https_port, a.log, a.cert, a.key)] if a.https_port else [])
    for s in servers[1:]:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    print("listening on 127.0.0.1", [s.server_address[1] for s in servers], flush=True)
    try:
        servers[0].serve_forever()
    except KeyboardInterrupt:
        pass
