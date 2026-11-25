#!/usr/bin/env python3
"""Mobile Explorer Phase 0 runner PROTOTYPE (validation tooling, NOT the ME skill).

Purpose (Phase 0 AC-0.1): remote command execution over SSH with
  * an enforced runner-level timeout that also terminates the REMOTE process tree,
  * stdout / stderr / exit status / elapsed capture and a distinct result status,
  * run-scoped ownership (env marker ME_RUN_ID) so cleanup touches only this run's processes,
  * an exclusive, device-scoped session lock on the execution host (lease based),
  * cleanup of run-owned port forwards, daemons and local tunnels on every exit path.

Standard library only. No global configuration is touched. Nothing here hardcodes a serial,
AVD, Android version or SDK path: values come from arguments or ME_* environment variables.

Environment: ME_SSH_ALIAS (required), ME_ANDROID_SDK_ROOT (required for adb helpers).
"""
import argparse, base64, contextlib, json, os, re, secrets, signal, subprocess, sys, time

RUN_ID_RE = re.compile(r"^me-\d{8}T\d{6}-[0-9a-f]{8}$")
SERIAL_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
ENGINE_RE = re.compile(r"^[a-z0-9_]{1,32}$")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MAX_CMD_BYTES = 64 * 1024
DEADMAN_GRACE_S = 5          # remote limit = runner timeout + this (bounds the command if the runner dies)
KILL_GRACE_S = 3

SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=3",
            "-o", "ServerAliveCountMax=2", "-o", "LogLevel=ERROR"]

# ---- remote scripts (static text; only validated tokens are passed as arguments) ---------------------
LAUNCHER = r'''
RID="$1"; IDX="$2"; LIMIT="$3"; B64="$4"
case "$RID" in me-*) ;; *) echo "bad run id" >&2; exit 97;; esac
D="$HOME/.me-runs/$RID"; mkdir -p "$D" || exit 98
export ME_RUN_ID="$RID"
CMD="$(printf %s "$B64" | base64 -d)" || exit 96
setsid timeout -k 3 "$LIMIT" bash -c "$CMD" </dev/null &
child=$!
echo "$child" > "$D/pid.$IDX"
wait "$child"; rc=$?
echo "$rc" > "$D/rc.$IDX"
exit "$rc"
'''

REAP = r'''
RID="$1"; GRACE="${2:-3}"
case "$RID" in me-*) ;; *) echo "bad run id"; exit 97;; esac
me=$$
alive(){ [ -r "/proc/$1/status" ] && ! grep -q '^State:.*Z' "/proc/$1/status" 2>/dev/null; }
P=""
for e in /proc/[0-9]*/environ; do
  p=${e#/proc/}; p=${p%%/*}; [ "$p" = "$me" ] && continue
  grep -qazx "ME_RUN_ID=$RID" "$e" 2>/dev/null && P="$P $p"
done
n=0; for p in $P; do n=$((n+1)); done
if [ "$n" -eq 0 ]; then echo "reap run=$RID found=0 survivors=0"; exit 0; fi
kill -TERM $P 2>/dev/null
i=0; while [ $i -lt $((GRACE*5)) ]; do a=""; for p in $P; do alive $p && a="$a $p"; done; [ -z "$a" ] && break; sleep 0.2; i=$((i+1)); done
if [ -n "$a" ]; then kill -KILL $a 2>/dev/null; sleep 0.4; fi
s=0; for p in $P; do alive $p && s=$((s+1)); done
echo "reap run=$RID found=$n survivors=$s"
[ "$s" -eq 0 ]
'''

LOCK_ACQUIRE = r'''
SER="$1"; RID="$2"; ENG="$3"; TTL="$4"
L="$HOME/.me-locks/$SER"; mkdir -p "$HOME/.me-locks" || exit 98
now=$(date +%s)
if mkdir "$L" 2>/dev/null; then echo "$RID $ENG $((now+TTL))" > "$L/meta"; echo "ACQUIRED"; exit 0; fi
read orid oeng oexp _ < "$L/meta" 2>/dev/null
if [ -n "$oexp" ] && [ "$now" -gt "$oexp" ]; then
  mv "$L" "$L.stale.$RID" 2>/dev/null && rm -rf "$L.stale.$RID"
  if mkdir "$L" 2>/dev/null; then echo "$RID $ENG $((now+TTL))" > "$L/meta"; echo "ACQUIRED_AFTER_STALE $orid $oeng"; exit 0; fi
fi
echo "BUSY $orid $oeng $oexp"; exit 10
'''

LOCK_RELEASE = r'''
SER="$1"; RID="$2"; L="$HOME/.me-locks/$SER"
[ -d "$L" ] || { echo "NOT_HELD"; exit 0; }
read orid _ < "$L/meta" 2>/dev/null
if [ "$orid" = "$RID" ]; then rm -rf "$L"; echo "RELEASED"; else echo "NOT_OWNER $orid"; exit 11; fi
'''


def classify_exit(rc, elapsed_s, remote_limit_s):
    """Classify a finished remote command from its exit status. Pure function (unit-tested without a device).

    The remote `timeout` can only fire once the remote limit has elapsed, and the locally measured elapsed time
    always includes the remote lifetime. So elapsed < limit PROVES the exit status is the command's own, even if it
    is 124 or 137. At or beyond the limit, 124/137 is genuinely ambiguous (timeout vs. the command's own status)
    and is reported as such instead of being silently called a timeout.
    Returns (status, ambiguous).
    """
    if rc == 0:
        return "ok", False
    if rc in (124, 137):
        if elapsed_s < remote_limit_s:
            return "nonzero_exit", False
        return "remote_timeout_ambiguous", True
    return "nonzero_exit", False


class RunnerError(Exception):
    pass


class DeviceBusy(RunnerError):
    pass


class Cancelled(BaseException):
    """Raised from the SIGINT/SIGTERM handler. BaseException so ordinary `except Exception` cannot swallow it."""


def _cfg():
    host = os.environ.get("ME_SSH_ALIAS")
    if not host:
        raise RunnerError("ME_SSH_ALIAS is not set (no host is assumed)")
    return host


def new_run_id():
    return time.strftime("me-%Y%m%dT%H%M%S") + "-" + secrets.token_hex(4)


def _ssh_argv(host, remote_cmd):
    return ["ssh"] + SSH_OPTS + [host, remote_cmd]


def _q(token):
    """Quote a validated token for a remote single-quoted word."""
    if "'" in token or "\n" in token:
        raise RunnerError("unsafe token")
    return "'" + token + "'"


def _quick(host, script, args, timeout=30):
    """Run a short static script on the host (stdin = script). Returns (rc, out, err)."""
    cmd = "bash -s -- " + " ".join(_q(str(a)) for a in args)
    p = subprocess.run(_ssh_argv(host, cmd), input=script.encode(), capture_output=True, timeout=timeout)
    return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")


class RunScope:
    """Everything one run owns: remote processes (by env marker), forwards, local tunnels, device lock."""

    def __init__(self, host=None, run_id=None):
        self.host = host or _cfg()
        self.run_id = run_id or new_run_id()
        assert RUN_ID_RE.match(self.run_id)
        self.idx = 0
        self.forwards = []         # (serial, local_spec, remote_spec): runner-created (after success) or engine-expected (declared)
        self.tunnels = []          # subprocess.Popen objects we started
        self.lock = None           # (serial, engine, ttl)
        self.cleanup_hooks = []    # (name, callable) run after reap, before forwards/lock; failures are logged, not raised
        self.events = []           # ordered audit trail
        self.cleanup_done = False
        self._old_handlers = {}

    # ---- audit -------------------------------------------------------------------------------------
    def log(self, kind, **kw):
        self.events.append(dict(t=round(time.time(), 3), kind=kind, **kw))

    # ---- command execution -------------------------------------------------------------------------
    def exec(self, command, timeout_s, input_check=True):
        """Run `command` (a bash string) on the host. Enforces timeout_s locally AND remotely.

        status: ok | nonzero_exit | timeout | remote_timeout_ambiguous | ssh_disconnect | cancelled | spawn_error
        """
        if input_check and (not isinstance(command, str) or not command.strip() or len(command.encode()) > MAX_CMD_BYTES):
            raise RunnerError("invalid command")
        if not (0 < timeout_s <= 3600):
            raise RunnerError("timeout_s must be in (0, 3600]")
        self.idx += 1
        idx = self.idx
        remote_limit = int(timeout_s) + DEADMAN_GRACE_S
        b64 = base64.b64encode(command.encode()).decode()
        argv = _ssh_argv(self.host, "bash -s -- " + " ".join(_q(str(a)) for a in (self.run_id, idx, remote_limit, b64)))
        res = dict(run_id=self.run_id, exec_index=idx, status=None, exit_code=None, stdout="", stderr="",
                   elapsed_s=None, timeout_s=timeout_s, remote_limit_s=remote_limit, cleanup=None)
        t0 = time.monotonic()
        self.log("exec_start", idx=idx, timeout_s=timeout_s)
        try:
            proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError as e:
            res.update(status="spawn_error", stderr=str(e), elapsed_s=0.0)
            return res
        out = err = b""
        try:
            try:
                out, err = proc.communicate(input=LAUNCHER.encode(), timeout=timeout_s)
            except subprocess.TimeoutExpired as te:
                res["status"] = "timeout"
                res["timed_out"] = True
                part_out, part_err = te.stdout or b"", te.stderr or b""
                res["cleanup"] = self.reap()                     # kill the REMOTE tree first
                proc.kill()
                o2, e2 = proc.communicate()                      # returns everything read so far INCLUDING the partial data
                out, err = (o2 if o2 else part_out), (e2 if e2 else part_err)
        except BaseException as ex:                              # Cancelled / KeyboardInterrupt / anything else
            res["status"] = "cancelled" if isinstance(ex, (Cancelled, KeyboardInterrupt)) else "error"
            res["cleanup"] = self.reap()
            with contextlib.suppress(Exception):
                proc.kill(); proc.communicate(timeout=5)
            res.update(elapsed_s=round(time.monotonic() - t0, 3))
            self.log("exec_end", idx=idx, status=res["status"])
            raise
        rc = proc.returncode
        res["stdout"], res["stderr"] = out.decode(errors="replace"), err.decode(errors="replace")
        if res["status"] is None:
            if rc is not None and rc < 0:                         # local ssh client killed by a signal
                res["status"] = "ssh_disconnect"
            elif rc == 255:                                       # ssh error OR remote exit 255: ask the host
                remote_rc = self._remote_rc(idx)
                if remote_rc is None:
                    res["status"] = "ssh_disconnect"
                else:
                    rc = remote_rc
            if res["status"] is None:
                res["status"], res["ambiguous"] = classify_exit(rc, time.monotonic() - t0, remote_limit)
            if res["status"] == "ssh_disconnect":
                res["cleanup"] = self.reap()
        res["ssh_exit_code"] = rc                                 # raw local ssh client status (diagnostic only)
        res["exit_code"] = None if res["status"] in ("timeout", "ssh_disconnect") else rc   # no remote status exists for these
        res["elapsed_s"] = round(time.monotonic() - t0, 3)
        self.log("exec_end", idx=idx, status=res["status"], exit_code=rc)
        return res

    def _remote_rc(self, idx):
        with contextlib.suppress(Exception):
            rc, out, _ = _quick(self.host, 'cat "$HOME/.me-runs/$1/rc.$2" 2>/dev/null', [self.run_id, idx], timeout=20)
            if out.strip().isdigit():
                return int(out.strip())
        return None

    def reap(self, grace=KILL_GRACE_S):
        """Terminate every remote process carrying THIS run's ME_RUN_ID (TERM, then KILL). Nothing else."""
        try:
            rc, out, err = _quick(self.host, REAP, [self.run_id, grace], timeout=grace * 3 + 30)
            info = dict(rc=rc, out=out.strip(), err=err.strip()[:200])
        except Exception as e:                                    # host unreachable etc.: dead-man timer + lease still bound it
            info = dict(rc=None, out="", err=f"reap failed: {type(e).__name__}: {e}"[:200], incomplete=True)
        self.log("reap", **info)
        return info

    # ---- daemons / forwards / tunnels ----------------------------------------------------------------
    def start_daemon(self, name, command, wait_s=20):
        """Start a detached, run-owned background process on the host; returns its pid."""
        if not NAME_RE.match(name):
            raise RunnerError("bad daemon name")
        log = f"$HOME/.me-runs/{self.run_id}/{name}.log"
        wrapped = f"setsid nohup bash -c {_shq(command)} >{log} 2>&1 </dev/null & echo $!"
        r = self.exec(wrapped, wait_s)
        if r["status"] != "ok" or not r["stdout"].strip().isdigit():
            raise RunnerError(f"daemon start failed: {r['status']} {r['stderr'][:200]}")
        pid = int(r["stdout"].strip().splitlines()[-1])
        self.log("daemon_started", name=name, pid=pid)
        return pid

    def adb_forward(self, serial, port, abstract_name):
        if not SERIAL_RE.match(serial) or not NAME_RE.match(abstract_name) or not (1024 <= port <= 65535):
            raise RunnerError("bad forward parameters")
        adb = _adb()
        r = self.exec(f"{adb} -s {serial} forward tcp:{port} localabstract:{abstract_name} </dev/null", 20)
        if r["status"] != "ok":
            raise RunnerError(f"forward failed: {r['stderr'][:200]}")
        self.forwards.append((serial, f"tcp:{port}", f"localabstract:{abstract_name}"))   # only after success
        self.log("forward_added", serial=serial, port=port, name=abstract_name)

    def own_forward(self, serial, local_spec, remote_spec):
        """Declare a forward that an ENGINE will create on this run's behalf (e.g. UiAutomator2 systemPort).
        Cleanup removes it only if that exact `serial local remote` line is still listed, so another tool's
        forward on a different port/target is never touched."""
        if not SERIAL_RE.match(serial) or not re.match(r"^tcp:\d{4,5}$", local_spec) or not re.match(r"^(tcp:\d{2,5}|localabstract:[A-Za-z0-9._-]{1,64})$", remote_spec):
            raise RunnerError("bad forward spec")
        self.forwards.append((serial, local_spec, remote_spec))
        self.log("forward_declared", serial=serial, local=local_spec, remote=remote_spec)

    def local_tunnel(self, local_port, remote_port):
        argv = ["ssh"] + SSH_OPTS + ["-N", "-o", "ExitOnForwardFailure=yes", "-L",
                                       f"{int(local_port)}:127.0.0.1:{int(remote_port)}", self.host]
        p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.tunnels.append(p)
        time.sleep(1.0)
        if p.poll() is not None:
            raise RunnerError("ssh tunnel failed to start")
        self.log("tunnel_started", local=local_port, remote=remote_port, pid=p.pid)
        return p

    # ---- device lock -----------------------------------------------------------------------------------
    def acquire_device(self, serial, engine, ttl_s):
        if not SERIAL_RE.match(serial) or not ENGINE_RE.match(engine):
            raise RunnerError("invalid serial or engine name")
        rc, out, err = _quick(self.host, LOCK_ACQUIRE, [serial, self.run_id, engine, int(ttl_s)])
        out = out.strip()
        self.log("lock_acquire", serial=serial, engine=engine, result=out)
        if out.startswith("ACQUIRED"):
            self.lock = (serial, engine, ttl_s)
            return out
        if out.startswith("BUSY"):
            raise DeviceBusy(f"device {serial} is locked: {out}")
        raise RunnerError(f"lock acquire failed rc={rc}: {out} {err[:200]}")

    def release_device(self):
        if not self.lock:
            return "NO_LOCK"
        serial = self.lock[0]
        try:
            rc, out, err = _quick(self.host, LOCK_RELEASE, [serial, self.run_id], timeout=30)
            out = out.strip()
        except Exception as e:
            out = f"release failed: {type(e).__name__}: {e}"[:200]
        else:
            if out.startswith("RELEASED") or out.startswith("NOT_HELD"):
                self.lock = None
        self.log("lock_release", serial=serial, result=out)
        return out

    def add_cleanup(self, name, fn):
        """Engine adapters register device-side cleanup (e.g. stop their helper server). Runs under the device lock."""
        self.cleanup_hooks.append((name, fn))

    def device_shell(self, serial, command, timeout_s=20):
        if not SERIAL_RE.match(serial) or not re.match(r"^[A-Za-z0-9 ._:=/-]+$", command):
            raise RunnerError("unsafe device shell command")
        return self.exec(f"{_adb()} -s {serial} shell {command} </dev/null", timeout_s)

    # ---- cleanup (every exit path) ----------------------------------------------------------------------
    def cleanup(self):
        """Idempotent. Order: local tunnels -> remote forwards we created -> remote run-owned processes -> lock."""
        if self.cleanup_done:
            return
        self.cleanup_done = True
        for p in self.tunnels:                                    # our own Popen handles only
            with contextlib.suppress(Exception):
                p.terminate(); p.wait(timeout=5)
            if p.poll() is None:
                with contextlib.suppress(Exception):
                    p.kill(); p.wait(timeout=5)
            self.log("tunnel_closed", pid=p.pid, returncode=p.returncode)
        self.reap()                                               # stop run-owned engine/daemons first (they may manage forwards)
        for name, fn in self.cleanup_hooks:
            try:
                r = fn()
                self.log("cleanup_hook", name=name, status=(r or {}).get("status") if isinstance(r, dict) else "done")
            except BaseException as e:                            # never let one hook block the lock release
                self.log("cleanup_hook", name=name, status="failed", error=f"{type(e).__name__}: {e}"[:160])
        for serial, local, remote in self.forwards:
            with contextlib.suppress(Exception):
                adb = _adb()
                # remove only if the exact forward line is still listed
                script = (f'L="$({adb} forward --list </dev/null)"; '
                          f'echo "$L" | grep -qxF "{serial} {local} {remote}" && '
                          f'{adb} -s {serial} forward --remove {local} </dev/null && echo REMOVED || echo NOT_PRESENT')
                rc, out, _ = _quick(self.host, script, [], timeout=30)
                self.log("forward_removed", serial=serial, local=local, remote=remote, result=out.strip())
        self.release_device()

    @contextlib.contextmanager
    def session(self, serial, engine, ttl_s):
        """Exclusive device session. Releases everything on normal exit, exception, SIGINT/SIGTERM."""
        self._install_signal_handlers()
        try:
            self.acquire_device(serial, engine, ttl_s)
            yield self
        finally:
            try:
                self.cleanup()
            finally:
                self._restore_signal_handlers()

    def _install_signal_handlers(self):
        def handler(signum, frame):
            raise Cancelled(f"signal {signum}")
        for s in (signal.SIGINT, signal.SIGTERM):
            with contextlib.suppress(ValueError):                 # not main thread -> skip
                self._old_handlers[s] = signal.signal(s, handler)

    def _restore_signal_handlers(self):
        for s, h in self._old_handlers.items():
            with contextlib.suppress(Exception):
                signal.signal(s, h)
        self._old_handlers = {}


def _shq(s):
    return "'" + s.replace("'", "'\"'\"'") + "'"


def _adb():
    sdk = os.environ.get("ME_ANDROID_SDK_ROOT")
    if not sdk or not re.match(r"^[A-Za-z0-9_./~-]+$", sdk):
        raise RunnerError("ME_ANDROID_SDK_ROOT is not set or has unsafe characters")
    return f"{sdk}/platform-tools/adb"


# ---- CLI ---------------------------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="ME Phase 0 runner prototype")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run one remote command with enforced timeout")
    r.add_argument("--timeout", type=float, required=True)
    r.add_argument("--out", help="directory for result.json / stdout.txt / stderr.txt")
    r.add_argument("--lock-serial"); r.add_argument("--engine", default="runner_test")
    r.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    cmd = " ".join(a.command[1:] if a.command[:1] == ["--"] else a.command)
    scope = RunScope()
    scope._install_signal_handlers()
    res = None
    try:
        ctx = scope.session(a.lock_serial, a.engine, a.timeout + 10) if a.lock_serial else contextlib.nullcontext(scope)
        with ctx:
            res = scope.exec(cmd, a.timeout)
    except DeviceBusy as e:
        res = dict(run_id=scope.run_id, status="device_busy", exit_code=None, stdout="", stderr=str(e), elapsed_s=0.0)
    except Cancelled as e:
        res = dict(run_id=scope.run_id, status="cancelled", exit_code=None, stdout="", stderr=str(e), elapsed_s=None)
    except RunnerError as e:
        res = dict(run_id=scope.run_id, status="runner_error", exit_code=None, stdout="", stderr=str(e), elapsed_s=None)
    finally:
        scope.cleanup()
    res["events"] = scope.events
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        open(os.path.join(a.out, "result.json"), "w").write(json.dumps(res, indent=1))
        open(os.path.join(a.out, "stdout.txt"), "w").write(res.get("stdout", ""))
        open(os.path.join(a.out, "stderr.txt"), "w").write(res.get("stderr", ""))
    print(json.dumps({k: v for k, v in res.items() if k not in ("events",)}))
    return {"ok": 0, "nonzero_exit": 1, "timeout": 124, "cancelled": 130, "device_busy": 75}.get(res["status"], 2)


if __name__ == "__main__":
    sys.exit(main())
