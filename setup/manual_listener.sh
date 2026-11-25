#!/usr/bin/env bash
# ME manual capture listener manager. Run ON THE EXECUTION HOST.   Usage: manual_listener.sh start | status | stop
#
# Starts the PRIVATE mitmdump with the dedicated ME CA, only when explicitly enabled in external configuration
# (ME_MANUAL_LISTENER=1). It never starts a duplicate, never replaces or kills a process it did not start, and never
# touches an ME-managed capture session (those use their own ports and their own lifecycle).
#
# Configuration (environment wins over the file; no value is baked in here):
#   ME_EMULATOR_CONFIG      KEY=VALUE file (default: $HOME/.me-emulator/emulator.env)
#   ME_MANUAL_LISTENER      1 = enabled; anything else = this script does nothing (default 0)
#   ME_MANUAL_PROXY         host:port the DEVICE uses (e.g. 10.0.2.2:8080); its port is the listen port
#   ME_MANUAL_LISTEN_PORT   listen port if different from the port of ME_MANUAL_PROXY
#   ME_MANUAL_LISTEN_HOST   bind address (default 127.0.0.1; a non-loopback address also needs ME_MANUAL_ALLOW_NONLOOPBACK=1)
#   ME_MANUAL_CA_SHA256     REQUIRED: expected sha256 of the PUBLIC CA certificate (colons optional)
#   ME_MANUAL_CA_CONFDIR    mitmproxy directory with the dedicated CA (default $HOME/me-engines/mitmproxy-conf)
#   ME_MANUAL_MITMDUMP      private executable (default $HOME/me-engines/mitmproxy/bin/mitmdump)
#   ME_MANUAL_STATE_DIR     pid file, log (default $HOME/me-manual-listener)
# Exit codes: 0 ok (or disabled), 1 status: not ready, 2 configuration problem, 3 port held by another process,
#             4 start or stop failed, 5 CA identity mismatch.
# Only the public certificate is read; the private key is never opened.
set -u
CONF="${ME_EMULATOR_CONFIG:-$HOME/.me-emulator/emulator.env}"
conf_get() { [ -r "$CONF" ] && sed -n "s/^$1=//p" "$CONF" | tail -n1 | tr -d "\r\"' "; }
cfg() { local v="${!1:-}"; [ -n "$v" ] || v="$(conf_get "$1")"; printf '%s' "${v:-${2:-}}"; }
ENABLED="$(cfg ME_MANUAL_LISTENER 0)"
PROXY="$(cfg ME_MANUAL_PROXY "")"
PORT="$(cfg ME_MANUAL_LISTEN_PORT "${PROXY##*:}")"
LHOST="$(cfg ME_MANUAL_LISTEN_HOST 127.0.0.1)"
MITM="$(cfg ME_MANUAL_MITMDUMP "$HOME/me-engines/mitmproxy/bin/mitmdump")"
CONFDIR="$(cfg ME_MANUAL_CA_CONFDIR "$HOME/me-engines/mitmproxy-conf")"
WANT_FP="$(cfg ME_MANUAL_CA_SHA256 "")"
STATE="$(cfg ME_MANUAL_STATE_DIR "$HOME/me-manual-listener")"
MARK="ME_MANUAL_LISTENER_OWNER=me-manual-listener"
PIDF="$STATE/listener.pid"; LOGF="$STATE/listener.log"
say() { echo "manual-listener: $*"; }
norm() { printf '%s' "$1" | tr -d ': \n' | tr 'A-F' 'a-f'; }
expected_tail() { printf '%s --mode regular --listen-host %s --listen-port %s --set confdir=%s' "$MITM" "$LHOST" "$PORT" "$CONFDIR"; }
cmd_of() { tr '\0' ' ' < "/proc/$1/cmdline" 2>/dev/null | sed 's/ $//'; }
is_owned() {   # pid: alive, exactly our command line, started by us (environment marker)
    [ -n "${1:-}" ] && [ -d "/proc/$1" ] || return 1
    case "$(cmd_of "$1")" in *"$(expected_tail)") ;; *) return 1 ;; esac
    tr '\0' '\n' < "/proc/$1/environ" 2>/dev/null | grep -qxF "$MARK"
}
owned_pid() { local p; p="$(cat "$PIDF" 2>/dev/null)"; is_owned "$p" && echo "$p"; }
port_pids() { ss -ltnp "sport = :$PORT" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u; }
ca_fp() { openssl x509 -in "$CONFDIR/mitmproxy-ca-cert.pem" -noout -fingerprint -sha256 2>/dev/null | cut -d= -f2; }

check_config() {
    [ "$ENABLED" = "1" ] || { say "disabled (ME_MANUAL_LISTENER is not 1); nothing done"; exit 0; }
    case "$PORT" in ''|*[!0-9]*) say "no valid listen port (set ME_MANUAL_PROXY or ME_MANUAL_LISTEN_PORT)"; exit 2 ;; esac
    [ "$PORT" -ge 1024 ] && [ "$PORT" -le 65535 ] || { say "port $PORT is outside 1024-65535"; exit 2; }
    case "$LHOST" in 127.0.0.1|::1) ;; *) [ "$(cfg ME_MANUAL_ALLOW_NONLOOPBACK 0)" = "1" ] || { say "bind address $LHOST is not loopback; refused (set ME_MANUAL_ALLOW_NONLOOPBACK=1 only if you really want LAN exposure)"; exit 2; } ;; esac
    [ -x "$MITM" ] || { say "private mitmdump not executable: $MITM"; exit 2; }
    [ -n "$WANT_FP" ] || { say "ME_MANUAL_CA_SHA256 is required (expected public CA fingerprint)"; exit 2; }
}
check_ca() {
    local got; got="$(ca_fp)"
    [ -n "$got" ] || { say "no readable public CA certificate in $CONFDIR"; exit 5; }
    [ "$(norm "$got")" = "$(norm "$WANT_FP")" ] || { say "CA identity mismatch: $CONFDIR has $got, configuration expects $WANT_FP; not starting"; exit 5; }
}

do_status() {
    check_config; local p rc=0; p="$(owned_pid)"
    say "expected: $(expected_tail)"
    if [ -n "$p" ]; then say "owned listener: pid $p"; else say "owned listener: none"; rc=1; fi
    local pids; pids="$(port_pids | tr '\n' ' ')"; say "port $PORT held by: ${pids:-nobody}"
    [ -n "$p" ] && case " $pids " in *" $p "*) ;; *) say "owned pid does not hold the port"; rc=1 ;; esac
    [ -z "$p" ] && [ -n "$pids" ] && say "the port is held by a process this script did not start (not ours)"
    local got; got="$(ca_fp)"; if [ "$(norm "$got")" = "$(norm "$WANT_FP")" ]; then say "CA in $CONFDIR: $got (matches the expected identity)"; else say "CA in $CONFDIR: ${got:-unreadable} (DOES NOT match)"; rc=1; fi
    [ $rc -eq 0 ] && say "RESULT: ready pid=$p bind=$LHOST:$PORT"; [ $rc -ne 0 ] && say "RESULT: not ready"; exit $rc
}

do_start() {
    check_config; check_ca
    local p; p="$(owned_pid)"
    if [ -n "$p" ]; then
        case " $(port_pids | tr '\n' ' ') " in *" $p "*) say "already running (owned pid $p); no second listener started"; say "RESULT: ready pid=$p bind=$LHOST:$PORT"; exit 0 ;; esac
        say "owned pid $p is alive but does not hold port $PORT; not starting another"; exit 4
    fi
    local holders; holders="$(port_pids | tr '\n' ' ')"
    if [ -n "$holders" ]; then say "port $PORT is held by pid(s) $holders ($(cmd_of "${holders%% *}" | cut -c1-110)): not started by this script, not replaced"; exit 3; fi
    umask 077; mkdir -p "$STATE"; chmod 700 "$STATE"
    env "$MARK" nohup setsid "$MITM" --mode regular --listen-host "$LHOST" --listen-port "$PORT" --set "confdir=$CONFDIR" > "$LOGF" 2>&1 < /dev/null &
    local child=$! i
    for i in $(seq 1 30); do
        sleep 0.5
        kill -0 "$child" 2>/dev/null || { say "mitmdump exited during startup; last log lines:"; tail -n 4 "$LOGF" | cut -c1-160 | sed 's/^/    /'; rm -f "$PIDF"; exit 4; }
        case " $(port_pids | tr '\n' ' ') " in *" $child "*) break ;; esac
    done
    if is_owned "$child" && case " $(port_pids | tr '\n' ' ') " in *" $child "*) true ;; *) false ;; esac; then
        echo "$child" > "$PIDF"; say "started pid $child, listening on $LHOST:$PORT, CA $(ca_fp)"; say "RESULT: ready pid=$child bind=$LHOST:$PORT"; exit 0
    fi
    say "startup not ready after 15 s; stopping only the process I started (pid $child)"
    is_owned "$child" && kill -TERM "$child" 2>/dev/null; rm -f "$PIDF"; exit 4
}

do_stop() {
    [ "$ENABLED" = "1" ] || { say "disabled; nothing done"; exit 0; }
    local p i; p="$(owned_pid)"
    if [ -z "$p" ]; then
        local holders; holders="$(port_pids | tr '\n' ' ')"
        [ -n "$holders" ] && say "nothing owned to stop; port $PORT is held by pid(s) $holders, which this script did not start and will not touch" || say "nothing owned to stop; the port is free"
        rm -f "$PIDF"; exit 0
    fi
    kill -TERM "$p"; for i in $(seq 1 20); do kill -0 "$p" 2>/dev/null || break; sleep 0.5; done
    if kill -0 "$p" 2>/dev/null; then say "pid $p did not exit after SIGTERM; not escalating"; exit 4; fi
    rm -f "$PIDF"; say "stopped owned listener (pid $p); port $PORT is free"; exit 0
}

case "${1:-}" in start) do_start ;; status) do_status ;; stop) do_stop ;; *) echo "usage: $0 start|status|stop" >&2; exit 2 ;; esac
