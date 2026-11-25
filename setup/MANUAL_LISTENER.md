# Manual capture listener (execution host)

`setup/manual_listener.sh` (deployed to `~/me-manual-listener/manual_listener.sh` on the execution host) starts, checks and stops the private `mitmdump` that serves MANUAL capture. It is not the ME-managed capture: an ME capture session (`--network-policy`) starts its own proxy on its own port, creates and restores its own route, and is never started, stopped or adopted by this script.

Commands: `manual_listener.sh start | status | stop` (exit codes in the script header).

## Behavior
- Does nothing unless `ME_MANUAL_LISTENER=1` in the external configuration (`$HOME/.me-emulator/emulator.env`, or the environment).
- `start` checks, in order: configuration; loopback bind (a non-loopback address needs `ME_MANUAL_ALLOW_NONLOOPBACK=1`); the PUBLIC fingerprint of the CA in the ME confdir equals `ME_MANUAL_CA_SHA256` (the private key is never opened); the port. A port held by any process it did not start is reported and left alone (no replacement, no duplicate). It then starts the private `mitmdump` with the ME confdir, waits until that same pid holds the port, and records the pid.
- Ownership is proven by the exact command line plus an environment marker set at start; a pid file alone is not trusted. `stop` ends only a listener that passes that proof (SIGTERM, never SIGKILL) and says so when the port is held by something else.
- A failed start leaves no pid file and no process. `start_me_emulator.sh` (step 6) calls `start` when enabled, never sets the device proxy unless the device can reach the endpoint afterwards, and clears an owned proxy that nothing answers on. Another operator's proxy value is never overwritten or cleared.
- Keys: `ME_MANUAL_PROXY` (host:port the device uses, e.g. `10.0.2.2:8080`), `ME_MANUAL_LISTEN_PORT`, `ME_MANUAL_LISTEN_HOST`, `ME_MANUAL_CA_SHA256`, `ME_MANUAL_CA_CONFDIR`, `ME_MANUAL_MITMDUMP`, `ME_MANUAL_STATE_DIR`. No value is baked into the scripts.
- It adds no certificate mechanism: the CA stays with the owner's Magisk Cert-Fixer setup.

## Operator notes
- Live view needs the same CA and port: stop this listener (`manual_listener.sh stop`), then run `~/me-engines/mitmproxy/bin/mitmproxy --mode regular@127.0.0.1:8080 --set confdir=$HOME/me-engines/mitmproxy-conf` (or `mitmweb`). While nothing listens on that port the device has no connectivity; the next emulator start clears an owned dead proxy.
- Host connectivity is separate: a network that answers with another site's certificate makes upstream verification fail (502); verification is never disabled.
