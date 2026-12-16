"""Phase 16: verified cleanup of resources that an interrupted run left on THIS machine, and verified signals for owner-authorized faults. Standard library only.

A recorded process id is never enough (ids are reused). A resource is touched only when its CURRENT identity equals the identity recorded by the run when it created the resource:
same boot, same process start time, same command line, same user, still alive and not a zombie, and (for children started with the run marker) the environment still carries
ME_RUN_ID=<the run id>; the record itself must belong to the run directory it is read from. Anything that cannot be established is REFUSED with its reason; nothing is guessed.
Remote resources (device lock, remote processes marked ME_RUN_ID, adb forwards) are not handled here: they are cleaned only by the run scope's own ownership-checked takeover
(lock names the dead run, lease expired, exact forward line, marker-based process scan)."""
import json, os, signal, time

from me_recovery import durable_append, read_jsonl

RES_FILE = "recovery/resources.jsonl"
CLEANUP_FILE = "recovery/cleanup.jsonl"
SIGNALS = {"TERM": signal.SIGTERM, "KILL": signal.SIGKILL, "STOP": signal.SIGSTOP, "CONT": signal.SIGCONT}


def _read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def boot_id():
    b = _read("/proc/sys/kernel/random/boot_id")
    return b.decode().strip() if b else None


def proc_identity(pid):
    """The current identity of a process, or None when it does not exist / cannot be read. Fields: boot_id, start_ticks, cmdline (list), uid, state, marker (ME_RUN_ID value or None)."""
    pid = int(pid)
    stat = _read(f"/proc/{pid}/stat")
    if not stat:
        return None
    try:
        rest = stat.decode(errors="replace").rsplit(")", 1)[1].split()
        state, start_ticks = rest[0], int(rest[19])
        uid = os.stat(f"/proc/{pid}").st_uid
    except (IndexError, ValueError, OSError):
        return None
    cmd = _read(f"/proc/{pid}/cmdline")
    env = _read(f"/proc/{pid}/environ")
    marker = None
    if env is not None:
        for kv in env.split(b"\0"):
            if kv.startswith(b"ME_RUN_ID="):
                marker = kv[len(b"ME_RUN_ID="):].decode(errors="replace")
    return {"boot_id": boot_id(), "start_ticks": start_ticks, "cmdline": (cmd or b"").decode(errors="replace").split("\0")[:-1] if cmd else [], "uid": uid, "state": state,
            "marker": marker, "marker_readable": env is not None}


def record_process(run_dir, role, pid, run_id, marker=False):
    """Written by the run itself, at the moment it creates or becomes the resource. `marker=True` for children started with ME_RUN_ID in their environment."""
    ident = proc_identity(pid)
    if ident is None:
        return None
    rec = {"event": "resource", "kind": "local_process", "role": role, "pid": int(pid), "run_id": run_id, "run_dir_name": os.path.basename(os.path.abspath(run_dir)), "expects_marker": bool(marker),
           "t": round(time.time(), 3)}
    rec.update({k: ident[k] for k in ("boot_id", "start_ticks", "cmdline", "uid")})
    durable_append(os.path.join(run_dir, RES_FILE), rec)
    return rec


def verify(rec, run_dir):
    """-> (ok, reason). Every check must hold; any doubt refuses."""
    if rec.get("kind") != "local_process":
        return False, "not a local process record"
    name = os.path.basename(os.path.abspath(run_dir))
    if not rec.get("run_id") or rec.get("run_dir_name") != name or rec.get("run_id") != name:       # a run directory is named by its run id
        return False, "the record does not belong to this run directory"
    pid = rec.get("pid")
    if not isinstance(pid, int) or pid <= 1 or pid == os.getpid():
        return False, "refused pid"
    cur = proc_identity(pid)
    if cur is None:
        return False, "the process no longer exists"
    if cur["state"] in ("Z", "X"):
        return False, "the process has ended (zombie)"
    if cur["boot_id"] != rec.get("boot_id") or not cur["boot_id"]:
        return False, "boot id differs: the machine restarted since the record"
    if cur["start_ticks"] != rec.get("start_ticks"):
        return False, "start time differs: the process id was reused by another process"
    if cur["cmdline"] != rec.get("cmdline") or not cur["cmdline"]:
        return False, "command line differs from the recorded one"
    if cur["uid"] != os.getuid() or cur["uid"] != rec.get("uid"):
        return False, "the process is not owned by this user"
    if rec.get("expects_marker"):
        if not cur["marker_readable"]:
            return False, "the run marker cannot be read"
        if cur["marker"] != rec.get("run_id"):
            return False, "the process does not carry this run's marker (ME_RUN_ID)"
    return True, "identity and ownership verified"


def resources(run_dir):
    return [r for r in read_jsonl(os.path.join(run_dir, RES_FILE)) if r.get("event") == "resource"]


def plan(run_dir):
    """Read-only: every recorded local resource with the verdict of verification NOW, and whether the run itself still looks alive."""
    items, runner_alive = [], False
    for r in resources(run_dir):
        ok, why = verify(r, run_dir)
        items.append({"role": r["role"], "pid": r["pid"], "verified": ok, "reason": why})
        if r["role"] == "runner" and ok:
            runner_alive = True
    return {"run_dir": run_dir, "resources": items, "runner_alive": runner_alive,
            "remote_resources": "device lock, remote processes (marker ME_RUN_ID) and adb forwards of a dead run are cleaned only by the next run's ownership-checked takeover (lock names the dead run, lease expired, exact forward line, marker scan); this tool never touches them",
            "note": "a refused resource is reported and left alone"}


def _log(run_dir, rec):
    durable_append(os.path.join(run_dir, CLEANUP_FILE), dict(rec, t=round(time.time(), 3)))


def cleanup(run_dir, execute=False, grace_s=3.0, sleep=time.sleep, clock=time.time):
    """Stop the VERIFIED local children of an interrupted run (TERM, then KILL after the grace period, re-verifying before KILL). Refused when the run's own process still verifies as alive
    (the run is not interrupted), and for every resource whose identity or ownership cannot be established. Without execute=True nothing is signalled."""
    p = plan(run_dir)
    out = {"run_dir": run_dir, "executed": bool(execute), "actions": [], "plan": p}
    if p["runner_alive"]:
        out["refused"] = "the run's own process is still alive with its recorded identity: it is not an interrupted run"
        _log(run_dir, {"event": "cleanup_refused", "reason": out["refused"]})
        return out
    for r in resources(run_dir):
        if r["role"] == "runner":
            continue
        ok, why = verify(r, run_dir)
        act = {"role": r["role"], "pid": r["pid"], "verified": ok, "reason": why, "signalled": []}
        if ok and execute:
            os.kill(r["pid"], signal.SIGTERM); act["signalled"].append("TERM")
            t0 = clock()
            while clock() - t0 < grace_s:
                ok2, _ = verify(r, run_dir)
                if not ok2:
                    break
                sleep(0.1)
            ok2, why2 = verify(r, run_dir)
            if ok2:                                                       # still the same process: only then KILL
                os.kill(r["pid"], signal.SIGKILL); act["signalled"].append("KILL")
            act["ended"] = not verify(r, run_dir)[0]
        out["actions"].append(act)
        _log(run_dir, dict(event="cleanup_action", **{k: act[k] for k in ("role", "pid", "verified", "reason", "signalled")}, executed=bool(execute)))
    return out


def signal_resource(run_dir, role, sig, permitted):
    """One audited signal to one verified local resource, for an owner-authorized fault. `permitted` = [{"role":..,"signal":..}] from the fault authorization; anything else is refused.
    Identity and ownership are verified immediately before the signal."""
    if sig not in SIGNALS:
        return {"sent": False, "reason": f"unknown signal {sig!r}"}
    if not any(x.get("role") == role and x.get("signal") == sig for x in permitted or []):
        return {"sent": False, "reason": "the fault authorization does not permit this role and signal"}
    recs = [r for r in resources(run_dir) if r["role"] == role]
    if len(recs) != 1:
        return {"sent": False, "reason": f"{len(recs)} records for role {role!r}; exactly one is required"}
    ok, why = verify(recs[0], run_dir)
    if not ok:
        _log(run_dir, {"event": "signal_refused", "role": role, "signal": sig, "reason": why})
        return {"sent": False, "reason": why}
    os.kill(recs[0]["pid"], SIGNALS[sig])
    _log(run_dir, {"event": "signal_sent", "role": role, "signal": sig, "pid": recs[0]["pid"]})
    return {"sent": True, "role": role, "signal": sig, "pid": recs[0]["pid"], "reason": why}
