#!/usr/bin/env python3
"""Run the offline test suites with one command. No device, no host, no network.

    python3 -B tests/run_offline.py              # the Phase 4 suites (default)
    python3 -B tests/run_offline.py --all        # every offline suite, Phase 1 to Phase 16
    python3 -B tests/run_offline.py --only agent # one suite by name (see --list)
    python3 -B tests/run_offline.py --out DIR    # evidence directory (must not exist); default: a fresh directory under the system temp dir

It sets ME_TEST_OUT (a fresh directory per suite) and the reference-code variables the regression-guard suites need (ME_BEFORE_SCRIPTS, ME_BEFORE_CODE),
drops every other ME_* variable from the environment (so a shell that holds live-run settings cannot change the result) and runs from any directory.
A suite whose reference code is missing is reported as NOT RUN and makes the exit code non-zero: it is never reported as a failure of the code or as a pass.
Exit code 0 only when every selected suite ran and passed.
"""
import sys
sys.dont_write_bytecode = True
import argparse, json, os, re, subprocess, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEFORE_SCRIPTS = os.path.join(ROOT, "runs/dev/phase4-followup-20261023-022241/00-design/scripts-before-followup")
BEFORE_CODE = os.path.join(ROOT, "runs/dev/phase3-followup-20261021-084512/00-design/code-before")
BEFORE_RECOVERY = os.path.join(ROOT, "runs/dev/phase4b-continuation-20261027-084147/02-recovery-fix/scripts-before/scripts")

# name, phase, path, reference variable and the directory it must point to (None when the suite needs none), what it guards
SUITES = [
    ("skill", 1, "tests/phase1/test_skill_offline.py", None, None, "skill structure, runner and promoted-adapter identity, CLI behaviour"),
    ("lifecycle", 2, "tests/phase2/test_lifecycle_offline.py", None, None, "lifecycle commands, authorization, backup and restore logic"),
    ("state", 3, "tests/phase3/test_state_offline.py", None, None, "state model, fingerprints, observation steps"),
    ("state-followup", 3, "tests/phase3/test_followup_offline.py", "ME_BEFORE_CODE", BEFORE_CODE, "Phase 3 corrections (reproduces the old defects on the pre-correction code)"),
    ("dfs", 4, "tests/phase4/test_dfs_offline.py", None, None, "family DFS: scrolling, identity, variants, dialogs, memory"),
    ("requirements", 4, "tests/phase4/test_requirements_offline.py", None, None, "original roadmap 4.1-4.5: input, dialogs, memory, resume, limits"),
    ("followup", 4, "tests/phase4/test_followup_offline.py", "ME_BEFORE_SCRIPTS", BEFORE_SCRIPTS, "result classes, row identity, ambiguous motion (reproduces the old defects)"),
    ("engines", 4, "tests/phase4/test_engines_offline.py", None, None, "Maestro and Mobile MCP adapters against a fake MCP server"),
    ("recovery", 4, "tests/phase4/test_recovery_offline.py", "ME_BEFORE_RECOVERY", BEFORE_RECOVERY, "runtime-led recovery after screen-changing gestures and along verified tap routes (reproduces the old defects)"),
    ("agent", 4, "tests/phase4/test_agent_offline.py", None, None, "agent-led session service: one action per request, image gate, safety, recovery, audit"),
    ("report", 5, "tests/phase5/test_report_offline.py", None, None, "evidence integrity, the plain-language report, output layout"),
    ("platform", 6, "tests/phase6/test_platform_offline.py", None, None, "platform inventory parsers, read-only collector, correlation with recorded exploration"),
    ("permissions", 7, "tests/phase7/test_permissions_offline.py", None, None, "permission inventory, recorded prompts, device state, guarded permission and device-behavior operations"),
    ("workflow", 8, "tests/phase8/test_workflow_offline.py", None, None, "workflow records, scoped account policy, redaction, authentication gates, replay comparison, redacted export"),
    ("network", 9, "tests/phase9/test_network_offline.py", None, None, "network observation parsers, records, redaction, correlation with actions, expectations, read-only collector"),
    ("capture", 9, "tests/phase9/test_capture_offline.py", None, None, "capture policy, body limits and redaction, device proxy journal, CA and trust, managed mitmdump, manager scenarios, attribution, correlation, inventory, report section"),
    ("export", 9, "tests/phase9/test_export_offline.py", None, None, "metadata-only shareable export: whitelist, no values, honest completeness, refusals"),
    ("storage", 10, "tests/phase10/test_storage_offline.py", None, None, "storage intelligence: snapshots (run-as and root), schemas, preference structure, keyed digests, diffs, persistence, evidence completeness, sensitivity rules"),
    ("static", 11, "tests/phase11/test_static_offline.py", None, None, "static APK analysis: identity, manifest, DEX strings with an independent check, libraries as evidence, source references, identity-gated comparison, masking, malformed input"),
    ("model", 12, "tests/phase12/test_model_offline.py", None, None, "relationship model: deterministic output, identity scoping, qualified links, consistency and evidence checks, query and trace, privacy"),
    ("surface", 13, "tests/phase13/test_surface_offline.py", None, None, "attack surface layer: classes kept apart, preconditions, conditional impact, name indicators only, coverage gaps, unsealed evidence visible, determinism, trace"),
    ("qa", 14, "tests/phase14/test_qa_offline.py", None, None, "QA planning layer: expectation sources kept apart, statuses and approvals, reconciliation without merging distinct outcomes, privacy, separate priority/confidence/risk, check rejects invalid plans, determinism, trace, query"),
    ("qa-exec", 15, "tests/phase15/test_exec_offline.py", None, None, "Phase 15: approved cases to declarative specifications, authorization, interpreter, outcomes and causes, cleanup, negative controls, repeatability (simulated engine only)"),
    ("recovery16", 16, "tests/phase16/test_recovery_offline.py", None, None, "Phase 16: delivery ledger, hard-termination recovery, persistent and concurrent budgets, late effects, verified re-entry, exploration integration (graph and v1), reliability reports, mutants (simulated engine and local worker processes only)"),
    ("cleanup16", 16, "tests/phase16/test_cleanup_offline.py", None, None, "Phase 16: identity-verified cleanup of interrupted-run resources, audited fault signals, and the real device-lock, reap and forward scripts run locally under a temporary HOME with a fake adb (no device, no host, no network)"),
    ("lifecycle16", 16, "tests/phase16/test_lifecycle_offline.py", None, None, "Phase 16: delivery protection of mutating lifecycle steps (durable intent, delivered / proven not dispatched / unknown, no automatic replay, restart, single-use owner replay token, read-only verification of the desired state)"),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--all", action="store_true", help="every offline suite (Phase 1 to 7)")
    g.add_argument("--phase4", action="store_true", help="the Phase 4 suites (default)")
    g.add_argument("--only", metavar="NAME", action="append", help="one suite by name (repeatable)")
    ap.add_argument("--list", action="store_true", help="list the suites and what they guard")
    ap.add_argument("--out", help="evidence directory (must not exist)")
    a = ap.parse_args(argv)
    if a.list:
        for n, ph, path, var, ref, why in SUITES:
            print(f"{n:15s} phase {ph}  {path}  [{why}]")
        return 0
    if a.only:
        names = {s[0] for s in SUITES}
        bad = [x for x in a.only if x not in names]
        if bad:
            print("unknown suite(s):", ", ".join(bad), "- see --list")
            return 2
        chosen = [s for s in SUITES if s[0] in a.only]
    elif a.all:
        chosen = SUITES
    else:
        chosen = [s for s in SUITES if s[1] == 4]
    out = os.path.abspath(a.out) if a.out else os.path.join(tempfile.gettempdir(), f"me-offline-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}")
    if os.path.exists(out):
        print(f"{out} already exists: pass a fresh directory (the suites refuse to reuse evidence)")
        return 2
    os.makedirs(out)
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("ME_")}
    rows, bad = [], False
    for name, ph, path, var, ref, why in chosen:
        row = {"suite": name, "phase": ph, "path": path}
        if var and not os.path.isdir(ref):
            row.update(status="NOT RUN", detail=f"reference code for {var} is missing: {ref}")
            bad = True
            rows.append(row); print(f"NOT RUN  {name:15s} {row['detail']}")
            continue
        env = dict(base_env, ME_TEST_OUT=os.path.join(out, name), PYTHONDONTWRITEBYTECODE="1")
        if var:
            env[var] = ref
        t0 = time.time()
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, path)], cwd=ROOT, env=env, capture_output=True, text=True)
        m = re.findall(r"SUMMARY: (\d+) passed, (\d+) failed", r.stdout)
        if not m:
            row.update(status="NOT RUN", detail=f"no summary line (exit {r.returncode}): {(r.stdout + r.stderr).strip()[-300:]}")
            bad = True
        else:
            ok, fail = int(m[-1][0]), int(m[-1][1])
            row.update(status="PASS" if fail == 0 and r.returncode == 0 else "FAIL", passed=ok, failed=fail, seconds=round(time.time() - t0, 1))
            bad = bad or row["status"] != "PASS"
            if fail:
                row["failures"] = [l.strip() for l in r.stdout.splitlines() if l.startswith("FAIL")]
        rows.append(row)
        print(f"{row['status']:8s} {name:15s} " + (f"{row.get('passed')} passed, {row.get('failed')} failed ({row.get('seconds')} s)" if "passed" in row else row["detail"]))
        for f in row.get("failures", []):
            print("         ", f)
    json.dump({"out": out, "suites": rows}, open(os.path.join(out, "summary.json"), "w"), indent=1)
    total = sum(r.get("passed", 0) for r in rows)
    print(f"\n{'ALL SELECTED SUITES PASSED' if not bad else 'NOT ALL SELECTED SUITES PASSED'}: {total} tests passed in {sum(1 for r in rows if r['status'] == 'PASS')}/{len(rows)} suites; evidence {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
