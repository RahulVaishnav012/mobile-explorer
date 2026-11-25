# COPY of phase0-tools/test_helper_orphan.py with the import path pointing at the promoted code.
#!/usr/bin/env python3
"""Test helper (Phase 0): starts harmless run-owned daemons, then SIGKILLs ITS OWN PROCESS to simulate a runner crash.
Usage: test_helper_orphan.py l1 <serial> <marker1>
       test_helper_orphan.py l3 <serial> <marker1> <marker2> <fwd_port>
Daemons are `sleep <marker>` only. Nothing else is touched except one test-owned adb forward in mode l3."""
import os, signal, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "mobile-explorer", "scripts"))
from me_runner import RunScope

mode, serial = sys.argv[1], sys.argv[2]
if mode == "l1":
    s = RunScope()
    with s.session(serial, "runner_test"):
        s.start_daemon("own", f"exec sleep {sys.argv[3]}")            # lease-bound (layer 1)
        print("RUN_ID", s.run_id, "READY", flush=True)
        os.kill(os.getpid(), signal.SIGKILL)
elif mode == "l3":
    s = RunScope(lease_s=15, heartbeat_s=5)
    with s.session(serial, "runner_test"):
        s.start_daemon("nolease", f"exec sleep {sys.argv[3]}", lease_bound=False, max_s=600)   # layer 1 disabled on purpose
        s.start_daemon("lease", f"exec sleep {sys.argv[4]}")                                    # layer 1 enabled
        s.adb_forward(serial, int(sys.argv[5]), "me-stale-test")                                # persisted descriptor
        s.add_cleanup("noop", lambda: None, descriptor=dict(kind="device_shell", serial=serial, command="am force-stop com.me.test.absent"))
        print("RUN_ID", s.run_id, "READY", flush=True)
        os.kill(os.getpid(), signal.SIGKILL)
