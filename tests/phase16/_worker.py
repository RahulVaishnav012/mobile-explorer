#!/usr/bin/env python3
"""Worker processes of the Phase 16 suite (local only, simulated engine, never a device). Modes:
  ledger-kill RUNDIR KEY        begin a dispatch and terminate the process hard (os._exit) inside the simulated call
  ledger-begin RUNDIR KEY       try to begin the key once; prints 'won' or 'refused'
  budget RUNDIR SCOPE LIMIT     try to consume one unit; prints 'ok' or 'refused'
  runner-kill PARENT            run one simulated QA case whose tap terminates the process hard; the run directory is PARENT/r
"""
import sys
sys.dont_write_bytecode = True
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "mobile-explorer", "scripts"))
import me_recovery as RC

mode = sys.argv[1]
if mode == "ledger-kill":
    L = RC.DeliveryLedger(sys.argv[2])
    L.dispatch(sys.argv[3], "tap", lambda: os._exit(137))
elif mode == "ledger-begin":
    L = RC.DeliveryLedger(sys.argv[2])
    try:
        L.begin(sys.argv[3], "tap")
        print("won")
    except RC.ReplayRefused:
        print("refused")
elif mode == "budget":
    B = RC.Budgets(sys.argv[2])
    print("ok" if B.try_consume(sys.argv[3], "", int(sys.argv[4])) else "refused")
elif mode == "runner-kill":
    os.environ["ME_TEST_OUT"] = os.path.join(sys.argv[2], "_t15")
    sys.path.insert(0, os.path.join(ROOT, "tests", "phase15"))
    import test_exec_offline as X
    from me_run import RunDir
    import me_testrun as T

    class Killer(X.GraphSimEngine):
        def tap(self, element):
            os._exit(137)                                                  # the process dies inside the simulated device call
    ks, fam, _ = X.keys_of("g-basic")
    sp = X.mkg([X.gstep(1, "tap", {}, cls="android.widget.Button", label="Alpha", key=ks["Alpha"])], [], case="C-kill")
    json.dump({"spec": sp, "auth": X.auth_for([sp])}, open(os.path.join(sys.argv[2], "case.json"), "w"))
    run = RunDir(sys.argv[2], "r", subdirs=("device", "logs", "errors", "actions", "exec"))
    e = Killer("g-basic"); e.open(X.PKG, ".Home")
    T.ExecRunner(e, run, X.PKG, [sp], X.auth_for([sp]), X.IDENT, X.ENV, X.G.DEFAULT_RULES, settle_s=0).run_all()
    print("survived")                                                       # must never be reached
