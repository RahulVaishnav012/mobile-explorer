#!/usr/bin/env python3
"""Phase 5 offline tests: evidence integrity, the plain-language exploration report and the output layout (ADR-ME-018). No device, no host.
The report is rebuilt from the files of a run only; interrupted, failed and damaged runs are covered.

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase5/test_report_offline.py     (tests/run_offline.py sets it)
"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, os, shutil, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me_report as M                                                       # noqa: E402
import me_dfs                                                               # noqa: E402
from me_sim import GraphSimEngine                                           # noqa: E402
from me_run import RunDir                                                   # noqa: E402
from me_capture import Recorder                                             # noqa: E402

PKG, RESULTS = "com.sim.app", []


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1800:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def me(*a, runs=None):
    r = subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py")] + (["--runs-dir", runs] if runs else []) + list(a), capture_output=True, text=True, timeout=180)
    return r.returncode, (json.loads(r.stdout) if r.stdout.strip().startswith("{") else r.stdout)


def explore_cli(scenario="g-basic"):
    runs = tempfile.mkdtemp(dir=OUT)
    rc, d = me("explore", "--engine", "simulated", "--scenario", scenario, "--package", PKG, "--settle-seconds", "0", runs=runs)
    assert rc in (0, 3), d
    return runs, d["run_dir"], d


def tree_hash(path):
    h = hashlib.sha256()
    for root, dirs, files in sorted(os.walk(path)):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, path).encode()); h.update(open(p, "rb").read())
    return h.hexdigest()


def t_report_and_layout():
    runs, run, d = explore_cli()
    assert os.listdir(runs) == [os.path.basename(run)], "an ordinary run creates only runs/<run-id>/ (ADR-ME-018)"
    for f in ("report.md", "reports/report.json", "integrity.json", "manifest.json"):
        assert os.path.isfile(os.path.join(run, f)), f
    man = json.load(open(os.path.join(run, "manifest.json")))
    assert man["report"] == "report.md" and man["integrity"] == "integrity.json"
    rep = json.load(open(os.path.join(run, "reports", "report.json")))
    acts = [json.loads(l) for l in open(os.path.join(run, "actions", "actions.jsonl"))]
    n = rep["numbers"]
    assert n["states_discovered"] == len(os.listdir(os.path.join(run, "states"))) == man["counts"]["states"]
    assert n["transitions_attempted"] == sum(1 for a in acts if a["seq"] is not None), "attempted counts are reconstructed from the action lines"
    assert n["transitions_completed"] + n["failed"] + n["unknown_delivery"] == n["transitions_attempted"]
    assert rep["application"]["package"] == PKG and rep["times"]["started_at"] and rep["times"]["finished_at"] and rep["status"] == man["status"]
    md = open(os.path.join(run, "report.md")).read()
    for needle in ("Exploration report", PKG, "Screens found", "Limits of this result", "Where things are", "Check this report", "screenshots/S0001.png"):
        assert needle in md, needle
    for s in rep["states"]:
        assert s["screenshot"] and os.path.isfile(os.path.join(run, s["screenshot"])), "every state reference points to an existing picture"
    assert M.verify_run(run)["ok"]
    rc, v = me("verify-run", "--run", run)
    assert rc == 0 and v["ok"] and v["files_checked"] > 20
    return {"states": n["states_discovered"], "attempted": n["transitions_attempted"]}


def t_integrity_detects_changes():
    _, run, _ = explore_cli()
    st = os.path.join(run, "states", "S0001.json")
    original = open(st).read()
    open(st, "a").write(" ")
    rc, v = me("verify-run", "--run", run)
    assert rc == 70 and not v["ok"] and v["changed"] == ["states/S0001.json"], v
    open(st, "w").write(original)
    assert M.verify_run(run)["ok"]
    os.remove(os.path.join(run, "screenshots", "S0001.png"))
    v = M.verify_run(run)
    assert not v["ok"] and v["missing"] == ["screenshots/S0001.png"], v
    open(os.path.join(run, "extra.txt"), "w").write("later")
    assert "extra.txt" in M.verify_run(run)["unlisted"]
    nodir = tempfile.mkdtemp(dir=OUT)
    open(os.path.join(nodir, "manifest.json"), "w").write("{}")
    rc, v = me("verify-run", "--run", nodir)
    assert rc == 64 and not v["verified"], "a run without integrity.json is reported as unverifiable, not as intact"
    return {}


class Interrupting(GraphSimEngine):
    n = 0
    def tap(self, element):
        Interrupting.n += 1
        if Interrupting.n == 3:
            raise KeyboardInterrupt()
        return super().tap(element)


def t_interrupted_run_report():
    d = tempfile.mkdtemp(dir=OUT)
    run = RunDir(d, "intr")
    e = Interrupting("g-basic"); e.open(PKG, ".Home")
    run.update_manifest(engine="simulated", target={"package": PKG, "activity": ".Home"}, strategy="family")
    ex = me_dfs.GraphExplorer(e, run, PKG, settle_s=0, recorder=Recorder(run, e, PKG, "simulated"), log=lambda m: None, sleep=lambda x: None)
    try:
        ex.explore(); raise AssertionError("expected an interruption")
    except KeyboardInterrupt:
        pass
    run.finish("interrupted", "interrupted", counts=ex.summary())
    out = os.path.join(OUT, "intr-report")
    w = M.write_report(run.path, out)
    rep = json.load(open(w["report_json"]))
    assert rep["status"] == "interrupted" and rep["numbers"]["states_discovered"] >= 2
    md = open(w["report"]).read()
    assert "did not finish normally" in md and "left open" in md or "unknown result" in md, md[-1500:]
    assert rep["numbers"]["transitions_attempted"] >= 1
    return {"limits": len(rep["limitations"])}


def t_damaged_and_failed_evidence():
    _, run, _ = explore_cli()
    copy = os.path.join(OUT, "damaged"); shutil.copytree(run, copy)
    with open(os.path.join(copy, "actions", "actions.jsonl"), "a") as fh:
        fh.write(json.dumps({"id": "A9001", "seq": 99, "from": "S0001", "element": {"label": "Broken button"}, "outcome": "failed", "to": None, "error": "tap raised EngineError", "t": "2026-10-28T00:00:00-0400"}) + "\n")
        fh.write("{\"id\": \"A9002\", \"seq\": 100, \"outc\x00\x00\n")                    # a line cut by an abrupt stop
    open(os.path.join(copy, "states", "S0002.json"), "wb").write(b"\x00" * 40)             # a state record lost
    m = json.load(open(os.path.join(copy, "manifest.json"))); m["finished_at"] = None; m["status"] = "running"
    json.dump(m, open(os.path.join(copy, "manifest.json"), "w"))
    os.remove(os.path.join(copy, "integrity.json"))
    out = os.path.join(OUT, "damaged-report")
    w = M.write_report(copy, out)
    rep = json.load(open(w["report_json"]))
    assert rep["numbers"]["failed"] == 1 and rep["failed_actions"][0]["label"] == "Broken button", "a failed action is preserved and listed"
    assert rep["unreadable_evidence"] and any("S0002" in x for x in rep["unreadable_evidence"]), "the damaged state is reported, not skipped silently"
    md = open(w["report"]).read()
    assert "Failed or unknown actions" in md and "Broken button" in md and "could not be read" in md and "unreadable and are not counted" in md
    assert "not recorded (the run did not close normally)" in md
    return {}


def t_report_cli_leaves_run_unchanged():
    runs, run, _ = explore_cli()
    before = tree_hash(run)
    out = os.path.join(OUT, "rebuilt")
    rc, d = me("report", "--run", run, "--out", out)
    assert rc == 0 and d["read_only_on_run"] and os.path.isfile(os.path.join(out, "report.md")) and os.path.isfile(os.path.join(out, "reports", "report.json"))
    assert tree_hash(run) == before, "rebuilding a report never modifies the run"
    assert not os.path.exists(os.path.join(out, "integrity.json")), "a rebuilt report does not seal anything"
    assert json.load(open(os.path.join(out, "reports", "report.json")))["numbers"] == json.load(open(os.path.join(run, "reports", "report.json")))["numbers"], "same facts from the evidence alone"
    for bad in (out, os.path.join(run, "reports2")):
        rc, d = me("report", "--run", run, "--out", bad)
        assert rc == 64, d
    assert tree_hash(run) == before
    rc, d = me("report", "--run", tempfile.mkdtemp(dir=OUT), "--out", os.path.join(OUT, "nothing"))
    assert rc == 64
    return {}


def t_agent_run_sealed():
    tmp = tempfile.mkdtemp(dir=OUT)
    cli = lambda *a: subprocess.run([sys.executable, "-B", os.path.join(SCRIPTS, "me.py"), "--runs-dir", tmp, *a], capture_output=True, text=True, timeout=120)
    d = json.loads(cli("agent", "start", "--engine", "simulated", "--scenario", "g-basic", "--package", PKG, "--settle-seconds", "0", "--idle-minutes", "10", "--allow-text-only").stdout)
    assert d["ok"], d
    run = d["run_dir"]
    r = json.loads(cli("agent", "end").stdout)
    assert r["ok"], r
    assert os.path.isfile(os.path.join(run, "report.md")) and M.verify_run(run)["ok"]
    rep = json.load(open(os.path.join(run, "reports", "report.json")))
    assert rep["mode"] == "agent-led" and rep["agent"] is not None
    return {}


def t_logcat_filter():
    text = "\n".join(["10-28 01:00:00.000  111  111 I Other: nothing", "10-28 01:00:01.000  222  222 D MyApp: com.sim.app started", "10-28 01:00:02.000  333  333 W X: pid line",
                      "10-28 01:00:03.000  444  444 E AndroidRuntime: FATAL EXCEPTION: main", "10-28 01:00:04.000  555  555 I ActivityManager: ANR in other.app"])
    kept, total = M.filter_logcat(text, "com.sim.app", [333])
    assert total == 4 and len(kept) == 4 and "nothing" not in "".join(kept)
    kept, total = M.filter_logcat("\n".join(f"x com.sim.app {i}" for i in range(5000)), "com.sim.app", [], max_lines=100)
    assert len(kept) == 100 and total == 5000 and kept[-1].endswith("4999"), "the most recent lines are kept"
    return {}


def t_ordinary_run_makes_no_dev_tree():
    runs, run, _ = explore_cli("g-dialogs")
    names = set()
    for root, dirs, files in os.walk(runs):
        names |= {os.path.relpath(os.path.join(root, x), runs).split(os.sep)[0] for x in dirs + files}
    assert names == {os.path.basename(run)}, names
    assert not any(x in ("dev", "validation", "evidence-dev") or x.startswith(("phase", "validation-")) for x in os.listdir(run)), os.listdir(run)
    return {}


def t_platform_attached_and_budget_limit():
    runs = tempfile.mkdtemp(dir=OUT)
    rc, d = me("explore", "--engine", "simulated", "--scenario", "g-basic", "--package", PKG, "--settle-seconds", "0", "--max-actions", "2", runs=runs)
    run = d["run_dir"]
    md = open(os.path.join(run, "report.md")).read()
    assert "was stopped by: budget_actions" in md and "No platform inventory is attached" in md and "not recorded" in md
    pl = tempfile.mkdtemp(dir=OUT); os.makedirs(os.path.join(pl, "device"))
    json.dump({"schema": "me.platform/1", "package": PKG, "package_info": {"version_name": "9.9", "version_code": 99}, "runtime_context": {"device_kind": "emulator"}}, open(os.path.join(pl, "device", "platform.json"), "w"))
    out = os.path.join(OUT, "with-platform")
    rc, r = me("report", "--run", run, "--out", out, "--platform", pl)
    assert rc == 0
    md2 = open(os.path.join(out, "report.md")).read()
    assert "version 9.9 (99)" in md2 and "No platform inventory is attached" not in md2 and "emulator" in md2
    return {}


def links_of(md):
    import re
    return [l for l in re.findall(r"\]\(([^)]+)\)", md) if not l.startswith(("http", "#"))]


def t_coverage_links_and_logs():
    runs = tempfile.mkdtemp(dir=OUT)
    rc, d = me("explore", "--engine", "simulated", "--scenario", "g-basic", "--package", PKG, "--settle-seconds", "0", "--max-actions", "2", runs=runs)
    run = d["run_dir"]
    md = open(os.path.join(run, "report.md")).read()
    assert "## Coverage" in md and "Candidate actions left open:" in md and "areas not fully scanned:" in md and "not a measure of how much of the application exists" in md
    assert "not tried because an explicit limit stopped the run" in md, "a budget skip is not described as a safety-policy skip"
    assert "skipped on purpose" not in md and "reasons under Coverage" in md
    rep = json.load(open(os.path.join(run, "reports", "report.json")))
    assert rep["coverage"]["open_frontier"] > 0 and rep["skipped_by_outcome"].get("skipped_budget"), rep["coverage"]
    for l in links_of(md):
        assert os.path.exists(os.path.join(run, l)), ("a link of the sealed report does not resolve", l)
    assert "[record](states/S0001.json)" in md and "[tree](hierarchy/S0001.xml)" in md
    out = os.path.join(OUT, "rebuilt-links")
    rc, r = me("report", "--run", run, "--out", out)
    assert rc == 0
    md2 = open(os.path.join(out, "report.md")).read()
    assert links_of(md2) and all(os.path.exists(os.path.join(out, l)) for l in links_of(md2)), "links of a rebuilt report resolve to the evidence in the run"
    assert "Device logs were not collected" not in md, "a simulated run has no device and no log limitation"
    # open candidates always win over the "exhausted" flag (an agent-led run can carry both): no contradiction in the coverage wording
    f0 = M.collect_facts(run)
    f0["coverage"]["open_frontier"], f0["coverage"]["eligible_traversal_finished"], f0["coverage"]["open_frontier_by_status"] = 11, True, {"pending": 11}
    cov = M.render_md(f0).split("## Coverage")[1].split("## Limits")[0]
    assert "eligible actions were left open" in cov and "exhausted" not in cov, cov
    f0["coverage"]["open_frontier"], f0["coverage"]["open_frontier_by_status"] = 0, {}
    assert "exhausted the eligible actions" in M.render_md(f0).split("## Coverage")[1]
    # a device run without logs says so; with logs it names them
    dev = os.path.join(OUT, "devrun"); shutil.copytree(run, dev)
    m = json.load(open(os.path.join(dev, "manifest.json"))); m["engine"] = "appium"; m["device"] = {"serial": "emulator-5554", "props": {}}
    json.dump(m, open(os.path.join(dev, "manifest.json"), "w"))
    f1 = M.collect_facts(dev)
    assert any("Device logs were not collected" in x for x in f1["limitations"]) and "No device logs were collected" in M.render_md(f1)
    os.makedirs(os.path.join(dev, "logs"), exist_ok=True)
    open(os.path.join(dev, "logs", "device-logcat.txt"), "w").write("# header\nline\n")
    f2 = M.collect_facts(dev)
    assert not any("Device logs were not collected" in x for x in f2["limitations"]) and "device-logcat.txt" in M.render_md(f2)
    return {}


TESTS = [("P5-1 an exploration produces report.md, report.json and integrity.json; the figures are reconstructed from the evidence; only runs/<run-id>/ is created", t_report_and_layout),
         ("P5-2 integrity: a changed, missing or added file is detected; a run without integrity.json is unverifiable, not intact", t_integrity_detects_changes),
         ("P5-3 an interrupted run still produces a report that says it did not finish and lists what is open", t_interrupted_run_report),
         ("P5-4 failed actions are preserved; damaged evidence is reported, not skipped silently", t_damaged_and_failed_evidence),
         ("P5-5 `report` rebuilds the report from the evidence into a new directory and never modifies the run", t_report_cli_leaves_run_unchanged),
         ("P5-6 an agent-led run is sealed with a report and integrity record when it ends", t_agent_run_sealed),
         ("P5-7 device log filtering keeps the app's lines, fatal and ANR lines, and the most recent ones", t_logcat_filter),
         ("P5-8 an ordinary run creates no development-validation tree (ADR-ME-018)", t_ordinary_run_makes_no_dev_tree),
         ("P5-9 an explicit limit is named in the report; a platform inventory can be attached to the report of a run", t_platform_attached_and_budget_limit),
         ("P5-10 the report has a coverage summary with the true reason for each skip; its links resolve (also when rebuilt elsewhere); device logs are reported present or absent", t_coverage_links_and_logs)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
