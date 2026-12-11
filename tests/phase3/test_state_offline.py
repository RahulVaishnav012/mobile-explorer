#!/usr/bin/env python3
"""Phase 3 offline tests: state model v2, fingerprint levels, labelled-pair validation, overlay/keyboard detection, records,
observe steps, compare command, portability replay and safety. No host, device or network is used.

Datasets: archived real hierarchies from earlier runs (read-only), synthetic variants derived from them or written by hand
(each labelled with its provenance) and the simulated engine (marked source=simulated).

Run:  ME_TEST_OUT=<fresh absolute dir> python3 -B tests/phase3/test_state_offline.py
"""
import sys
sys.dont_write_bytecode = True
import ast, contextlib, glob, hashlib, io, json, os, re, shutil, subprocess, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL, SCRIPTS = os.path.join(ROOT, "mobile-explorer"), os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_state as S, me_observe as O                                            # noqa: E402
from me_capture import Recorder                                                       # noqa: E402
from me_engine import parse_hierarchy, fingerprint                                    # noqa: E402
from me_explorer import Explorer                                                      # noqa: E402
from me_run import RunDir                                                             # noqa: E402
from me_sim import SimulatedEngine                                                    # noqa: E402

PKG = "b3nac.injuredandroid"
RUN1 = os.path.join(ROOT, "runs/phase1-2026-10-15/live-run-injuredandroid/runs/me-20261015T063513-24f8a40e")
PROBE_SCROLLED = os.path.join(ROOT, "runs/dev/phase2-followup-20261021-050020/03-live/probe2-ui-after-scroll.xml")
RESULTS = []


def rd(path):
    return open(path, encoding="utf-8").read()


def hier(i):
    return rd(os.path.join(RUN1, "hierarchy", f"S{i:04d}.xml"))


def act(i):
    return json.load(open(os.path.join(RUN1, "states", f"S{i:04d}.json")))["activity"]


def real(i, activity=True):
    return S.snapshot(hier(i), PKG, act(i) if activity else None)


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def shift(xml, d):
    """Move every node's bounds by d pixels (a layout jitter / different offset); bounds are volatile and excluded."""
    return re.sub(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', lambda m: 'bounds="[%d,%d][%d,%d]"' % tuple(int(g) + d for g in m.groups()), xml)


def sim_run(scenario="rich", settle=0.0):
    d = tempfile.mkdtemp(dir=OUT)
    run = RunDir(d, "r")
    e = SimulatedEngine(scenario); e.open("com.sim.app", ".Home")
    return e, run, Recorder(run, e, "com.sim.app", "simulated")


# ---- T1 levels: what each includes and excludes -------------------------------------------------------------------------
def t_levels():
    base = hier(1)
    a = S.snapshot(base, PKG, ".MainActivity")
    fa = a["fingerprints"]
    # volatile fields excluded everywhere: window ids, bounds jitter, focus, selection
    v = re.sub(r'window-id="\d+"', 'window-id="99"', base)
    v = shift(v, 5)
    v = v.replace('focused="false"', 'focused="true"', 3).replace('selected="false"', 'selected="true"', 3)
    assert S.snapshot(v, PKG, ".MainActivity")["fingerprints"] == fa, "window id / focus / selection must not matter"
    # other-package window (status bar) never enters a fingerprint
    sb = base.replace("</hierarchy>", '<android.widget.FrameLayout package="com.android.systemui" class="android.widget.FrameLayout" text="12:34" bounds="[0,0][1080,66]" displayed="true" clickable="false" scrollable="false"/></hierarchy>')
    assert S.snapshot(sb, PKG, ".MainActivity")["fingerprints"] == fa, "other-package windows excluded"
    # a text change outside the scroll container: L1 equal, L2 differs
    t_out = base.replace('text="InjuredAndroid"', 'text="Renamed"', 1)
    assert t_out != base
    b = S.snapshot(t_out, PKG, ".MainActivity")["fingerprints"]
    assert b["l1"] == fa["l1"] and b["l2"] != fa["l2"] and b["content_outside"] != fa["content_outside"]
    # a text change INSIDE the scroll container: L1 and outside content equal, viewport differs
    t_in = base.replace('text="FLAG ONE - LOGIN"', 'text="FLAG ONE - RENAMED"', 1)
    assert t_in != base
    c = S.snapshot(t_in, PKG, ".MainActivity")["fingerprints"]
    assert c["l1"] == fa["l1"] and c["content_outside"] == fa["content_outside"] and c["viewport"] != fa["viewport"] and c["l2"] != fa["l2"]
    # resource id / clickable change is structural
    t_id = base.replace('resource-id="b3nac.injuredandroid:id/fab"', 'resource-id="b3nac.injuredandroid:id/other"', 1) if 'id/fab"' in base else base.replace('clickable="true"', 'clickable="false"', 1)
    assert S.snapshot(t_id, PKG, ".MainActivity")["fingerprints"]["l1"] != fa["l1"]
    # keyboard: observed shown changes L1; unknown or hidden does not
    k_unknown, k_hidden, k_shown = (S.snapshot(base, PKG, ".MainActivity", k)["fingerprints"]["l1"] for k in (None, False, True))
    assert k_unknown == k_hidden == fa["l1"] and k_shown != fa["l1"]
    # gesture history is evidence, not identity (follow-up correction): it changes no level
    g = S.snapshot(base, PKG, ".MainActivity", None, 2)["fingerprints"]
    assert g == fa, "gesture index must not enter any fingerprint level"
    # a changing counter stays in L2 (documented limitation: it splits L2, not L1)
    cnt = base.replace('text="InjuredAndroid"', 'text="Flags 3/18"', 1)
    d = S.snapshot(cnt, PKG, ".MainActivity")["fingerprints"]
    assert d["l1"] == fa["l1"] and d["l2"] != fa["l2"]
    # activity is part of L1
    assert S.snapshot(base, PKG, ".Other")["fingerprints"]["l1"] != fa["l1"]
    return {"included_in_L1": "package, activity, window kind, observed keyboard, structural fields", "excluded": "window ids, bounds, focus, selection, other-package windows, text"}


# ---- T2 pair classes ------------------------------------------------------------------------------------------------------
def t_pair_classes():
    a, same = real(1), real(1)
    assert S.classify(a, same)["class"] == "equivalent"
    assert S.classify(real(1), real(3))["class"] == "structural"
    assert S.classify(real(5, False), real(7, False))["class"] == "content-only", "FlagOne vs FlagThree share layout without activity"
    assert S.classify(real(5), real(7))["class"] == "structural", "with activities they are structurally distinct"
    assert S.classify({"fingerprints": None}, a)["class"] == "unknown"
    assert S.classify({"fingerprints": {"scheme": "me.fp/1"}}, a)["class"] == "unknown"
    return {}


# ---- T3 labelled-pair validation ----------------------------------------------------------------------------------------
def labelled_pairs():
    """(name, snapshot a, snapshot b, label, provenance). Labels come from how the pair was made or what the screens are, not from
    the classifier under test."""
    pairs = []
    main = hier(1)
    # equivalent recaptures
    for i in range(1, 9):
        pairs.append((f"recapture-jitter-S{i:04d}", real(i), S.snapshot(re.sub(r'window-id="\d+"', 'window-id="77"', hier(i)), PKG, act(i)),
                      "equivalent", "same archived hierarchy, window ids changed (volatile field)"))
    pairs.append(("recapture-with-status-bar", real(1), S.snapshot(main.replace("</hierarchy>", '<android.widget.FrameLayout package="com.android.systemui" class="android.widget.FrameLayout" text="09:41" bounds="[0,0][1080,66]" displayed="true"/></hierarchy>'), PKG, act(1)),
                  "equivalent", "same screen, a status bar clock window added (other package)"))
    # structural differences (different real screens)
    for i, j in ((1, 2), (1, 3), (1, 4), (2, 3), (3, 4), (4, 5), (5, 6), (6, 8), (5, 7), (7, 8)):
        pairs.append((f"distinct-S{i:04d}-S{j:04d}", real(i), real(j), "structural", f"different real screens ({act(i)} vs {act(j)})"))
    pairs.append(("structural-synthetic-flag", real(5), S.snapshot(hier(5).replace('clickable="true"', 'clickable="false"', 1), PKG, act(5)), "structural", "a control's clickable flag removed"))
    # content-only differences (synthetic, derived from real)
    for i, old, new in ((1, 'text="InjuredAndroid"', 'text="Other title"'), (4, 'text="Enter text"', 'text="Enter other text"'), (5, 'text="SUBMIT"', 'text="SEND"'), (3, 'text="CLEAR FLAGS"', 'text="OTHER LABEL"')):
        if old in hier(i):
            pairs.append((f"content-S{i:04d}", real(i), S.snapshot(hier(i).replace(old, new, 1), PKG, act(i)), "content-only", f"real hierarchy with {old} -> {new}"))
    # a value (counter) change in a visible control
    pairs.append(("content-counter", real(3), S.snapshot(hier(3).replace('text="Dark Mode OFF"', 'text="Dark Mode ON"', 1) if 'Dark Mode OFF' in hier(3) else hier(3).replace('text="CLEAR FLAGS"', 'text="CLEAR FLAGS (3)"', 1), PKG, act(3)),
                  "content-only", "a visible value changed"))
    # viewport-only differences (list items changed inside the scroll container; same layout outside)
    for old, new in (('text="FLAG ONE - LOGIN"', 'text="FLAG ELEVEN"'), ('text="FLAG TWO - EXPORTED AC', 'text="FLAG TWELVE - X')):
        if old in main:
            pairs.append(("viewport-" + new[6:20], real(1), S.snapshot(main.replace(old, new, 1), PKG, act(1)), "viewport-only", f"main list item changed as after a scroll: {old} -> {new}"))
    pairs.append(("equivalent-gesture-history", S.snapshot(main, PKG, act(1), None, 0), S.snapshot(main, PKG, act(1), None, 2), "equivalent", "same items reached through a different gesture history (follow-up correction)"))
    # the real scrolled capture (uiautomator dump format, no root display size/window ids)
    pairs.append(("viewport-real-scroll-dump", real(1), S.snapshot(rd(PROBE_SCROLLED), PKG, act(1)), "viewport-only", "real main list after one scroll (different dump format: no display size)"))
    return pairs


def t_labelled_pairs():
    pairs = labelled_pairs()
    classes = ("equivalent", "structural", "content-only", "viewport-only")
    conf = {l: {c: 0 for c in classes + ("unknown",)} for l in classes}
    rows, false_merges, false_splits, other = [], [], [], []
    for name, a, b, label, prov in pairs:
        got = S.classify(a, b)["class"]
        conf[label][got] += 1
        rows.append({"pair": name, "label": label, "got": got, "provenance": prov})
        if got != label:
            (false_merges if got == "equivalent" else false_splits if label == "equivalent" else other).append(rows[-1])
    # archived real runs: every real (activity starts with '.') state with its preserved hierarchy
    states = []
    for f in sorted(glob.glob(os.path.join(ROOT, "runs/**/states/S*.json"), recursive=True)):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        hp = os.path.join(os.path.dirname(os.path.dirname(f)), d.get("hierarchy") or "x")
        if d.get("package") == PKG and str(d.get("activity", "")).startswith(".") and os.path.exists(hp):
            try:
                # the stored v1 fingerprint may come from an earlier fingerprint algorithm, so it is recomputed from the preserved hierarchy
                d = {**d, "fingerprint": fingerprint(PKG, d["activity"], parse_hierarchy(rd(hp), PKG)[1])}
                states.append((f, d, S.snapshot(rd(hp), PKG, d["activity"])))
            except Exception:
                pass
    big = {"states": len(states), "same_activity_same_v1_fp_pairs": 0, "false_splits": [], "different_activity_pairs": 0, "false_merges": [],
           "same_activity_different_v1_fp_pairs": 0, "v2_equivalent_among_them": 0}
    import itertools, random
    rnd = random.Random(7)
    allp = list(itertools.combinations(range(len(states)), 2))
    rnd.shuffle(allp)
    for i, j in allp[:6000]:
        (fa, da, sa), (fb, db, sb) = states[i], states[j]
        got = S.classify(sa, sb)["class"]
        if da["activity"] == db["activity"] and da["fingerprint"] == db["fingerprint"]:
            big["same_activity_same_v1_fp_pairs"] += 1
            if got != "equivalent":
                big["false_splits"].append({"a": fa, "b": fb, "got": got})
        elif da["activity"] != db["activity"]:
            big["different_activity_pairs"] += 1
            if got == "equivalent":
                big["false_merges"].append({"a": fa, "b": fb})
        else:
            big["same_activity_different_v1_fp_pairs"] += 1
            big["v2_equivalent_among_them"] += got == "equivalent"
    big["false_splits"], big["false_merges"] = big["false_splits"][:20], big["false_merges"][:20]
    res = {"curated_pairs": len(pairs), "confusion_matrix(label->got)": conf, "false_merges": false_merges, "false_splits": false_splits,
           "other_misclassifications": other, "archived_real_runs": big, "rows": rows,
           "note": "labels come from construction/provenance, not from the classifier; no claim of collision freedom"}
    json.dump(res, open(os.path.join(OUT, "labelled-pairs.json"), "w"), indent=1)
    assert len(pairs) >= 25
    assert not false_merges, false_merges
    assert not big["false_merges"], big["false_merges"]
    # false splits and other misclassifications are REPORTED; the known one is the real scroll dump with a different format
    return {"curated": len(pairs), "false_merges": len(false_merges), "false_splits": len(false_splits), "other": [o["pair"] for o in other],
            "archived_states": big["states"], "archived_false_splits": len(big["false_splits"]), "archived_false_merges": len(big["false_merges"])}


# ---- T4 overlays, keyboard, other package -------------------------------------------------------------------------------
def t_overlays():
    menu = S.snapshot(hier(2), PKG, act(2))
    assert menu["window"]["kind"] == "popup_menu" and menu["window"]["marking"] == "inferred" and menu["window"]["basis"]
    assert S.snapshot(hier(1), PKG)["window"]["kind"] == "main"

    def win(bounds, inner, h=2028):
        return (f'<hierarchy rotation="0" width="1080" height="{h}"><android.widget.FrameLayout package="{PKG}" class="android.widget.FrameLayout" bounds="{bounds}" displayed="true" clickable="false" scrollable="false" window-id="5">{inner}</android.widget.FrameLayout></hierarchy>')
    btn = f'<android.widget.Button package="{PKG}" class="android.widget.Button" text="OK" resource-id="android:id/button1" bounds="[200,1000][500,1100]" displayed="true" clickable="true" scrollable="false"/>'
    dlg = S.snapshot(win("[150,700][930,1200]", btn), PKG)["window"]
    assert dlg["kind"] == "dialog" and dlg["marking"] == "inferred", dlg
    sheet = S.snapshot(win("[0,1500][1080,2028]", btn.replace("android:id/button1", "id/x")), PKG)["window"]
    assert sheet["kind"] == "bottom_sheet", sheet
    odd = S.snapshot(win("[100,100][500,500]", btn.replace("android:id/button1", "id/x")), PKG)["window"]
    assert odd["kind"] == "partial_window"
    other = S.snapshot(f'<hierarchy rotation="0" width="1080" height="2028"><android.widget.FrameLayout package="com.other.app" class="android.widget.FrameLayout" bounds="[0,0][1080,2028]" displayed="true"/></hierarchy>', PKG)
    assert other["window"]["kind"] == "other_package" and other["window"]["marking"] == "observed" and other["window"]["package"] == "com.other.app"
    nodim = S.snapshot(rd(PROBE_SCROLLED), PKG)["window"]
    assert nodim["kind"] == "unknown" and nodim["marking"] == "unknown", "no display size -> unknown, not guessed"
    # keyboard: unsupported -> unknown; observed -> observed
    assert S.snapshot(hier(1), PKG)["keyboard"]["state"] == "unknown"
    k = S.snapshot(hier(1), PKG, None, True)["keyboard"]
    assert k["state"] == "shown" and k["marking"] == "observed" and k["basis"] == "engine keyboard query"
    # activity change in a transition kind
    assert "activity_changed" in S.transition_kind(real(1), real(3))
    return {"dialog": dlg, "bottom_sheet": sheet["kind"], "unknown_window_when_display_missing": True}


# ---- T5 records and evidence --------------------------------------------------------------------------------------------
def check_capture(run_dir, cid):
    rec = json.load(open(os.path.join(run_dir, "captures", cid + ".json")))
    assert rec["schema"] == "me.capture/1" and rec["source"] in ("device", "simulated")
    for k in ("device", "display", "window", "keyboard", "scroll", "elements", "fingerprints", "evidence", "activity", "package"):
        assert k in rec, (cid, k)
    for kind in ("screenshot", "hierarchy"):
        ev = rec["evidence"][kind]
        data = open(os.path.join(run_dir, ev["path"]), "rb").read()
        assert hashlib.sha256(data).hexdigest() == ev["sha256"] and len(data) == ev["bytes"], (cid, kind)
    return rec


def t_records_and_recaptures():
    e, run, rec = sim_run()
    r = O.run_steps(e, rec, "com.sim.app", ["capture", "capture", "capture"], settle_s=0)
    caps = sorted(os.listdir(run.p("captures")))
    n = len([c for c in caps if c.endswith(".json")])
    assert n == 4 and len([c for c in caps if c.endswith(".png")]) == 4 and len([c for c in caps if c.endswith(".xml")]) == 4, caps
    recs = [check_capture(run.path, f"C{i:04d}") for i in range(1, 5)]
    assert len({x["fingerprints"]["l3"] for x in recs}) == 1, "the four recaptures are equivalent"
    assert len({x["evidence"]["hierarchy"]["path"] for x in recs}) == 4, "each keeps its own evidence"
    assert recs[0]["source"] == "simulated" and recs[0]["device"]["model"] == "simulated"
    return {"captures": n, "all_equivalent": True}


def t_explore_v2_records():
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "x")
    e = SimulatedEngine("rich"); e.open("com.sim.app", ".Home")
    ex = Explorer(e, run, "com.sim.app", settle_s=0, recorder=Recorder(run, e, "com.sim.app", "simulated"))
    ex.explore()
    states = [json.load(open(f)) for f in sorted(glob.glob(run.p("states", "*.json")))]
    assert states and all(s["schema"] == "me.state/2" and s["fingerprint"] == s["dfs_identity"] and s["captures"] for s in states)
    for s in states:                                          # DFS identity is exactly the Phase 1 fingerprint of the same elements
        assert s["fingerprint"] == fingerprint(s["package"], s["activity"], s["elements"])
        for c in s["captures"]:
            check_capture(run.path, c)
    trs = [json.load(open(f)) for f in sorted(glob.glob(run.p("transitions", "*.json")))]
    assert trs and all(t["schema"] == "me.transition/1" and t["from_capture"] for t in trs)
    assert any(t["comparison"] and t["comparison"]["class"] == "equivalent" for t in trs), "no-change taps recorded as equivalent"
    nc = len(glob.glob(run.p("captures", "*.json")))
    assert nc == len(glob.glob(run.p("captures", "*.png"))) == len(glob.glob(run.p("captures", "*.xml")))
    # captures listed by states + transitions' after-captures cover every capture file
    seen = {c for s in states for c in s["captures"]} | {t["to_capture"] for t in trs if t["to_capture"]}
    assert seen == {os.path.basename(f)[:-5] for f in glob.glob(run.p("captures", "*.json"))}, "every capture is referenced"
    # the same exploration without a recorder behaves identically (decisions unchanged)
    d2 = tempfile.mkdtemp(dir=OUT); run2 = RunDir(d2, "y"); e2 = SimulatedEngine("rich"); e2.open("com.sim.app", ".Home")
    ex2 = Explorer(e2, run2, "com.sim.app", settle_s=0); ex2.explore()
    assert ex.order == ex2.order and ex.summary()["outcomes"] == ex2.summary()["outcomes"] and ex.edges == ex2.edges
    assert [s["fingerprint"] for s in map(lambda i: ex.by_id[i], ex.order)] == [ex2.by_id[i]["fingerprint"] for i in ex2.order]
    return {"states": len(states), "captures": nc, "transitions": len(trs)}


def t_dfs_default_uncapped():
    assert all(v is None for v in __import__("me_explorer").DEFAULT_BUDGET.values())
    src = rd(os.path.join(SCRIPTS, "me_observe.py")) + rd(os.path.join(SCRIPTS, "me_capture.py"))
    assert "max_depth" not in src and "DEFAULT_BUDGET" not in src
    return {}


# ---- T6 observe steps: scroll, focus, safety ----------------------------------------------------------------------------
def t_observe_scroll_focus():
    e, run, rec = sim_run()
    r = O.run_steps(e, rec, "com.sim.app", ["scroll-down:end", "scroll-up:2", "tap:Menu", "back", "focus:field", "back"], allow_focus=True, settle_s=0)
    assert r["stopped"] is None, r
    sd = r["steps"][1]["gestures"]
    assert len(sd) == 3 and sd[-1]["can_scroll_more"] is False
    caps = {c: json.load(open(run.p("captures", c + ".json"))) for c in rec.records}
    g = [c["scroll"]["gesture"] for c in caps.values() if c["scroll"]["gesture"]]
    assert len(g) == 5 and all(x["direction"] in ("down", "up") and "engine_result" in x and x["index"] is not None for x in g), "each gesture recorded"
    assert [x["index"] for x in g] == [1, 2, 3, 2, 1]
    for c in caps.values():
        assert c["scroll"]["position"]["exact_offset"] == "unknown"
    focus = next(s for s in r["steps"] if s["step"] == "focus:field")
    assert focus["keyboard"]["state"] == "shown" and focus["keyboard"]["marking"] == "observed"
    after_back = caps[r["steps"][-1]["capture"]]
    assert after_back["keyboard"]["state"] == "hidden"
    typed = [c for c in e.log if c[0] not in ("open", "observe", "tap", "back", "scroll", "activate", "close")]
    assert not typed, typed
    # gesture counts are explicit; there is no default
    assert re.match(O.STEP_RE, "scroll-down") and "default" not in rd(os.path.join(SCRIPTS, "me_observe.py")).lower().split("step grammar")[0]
    return {"gestures": len(g), "keyboard_after_focus": focus["keyboard"]["state"]}


def t_observe_scroll_unsupported():
    e, run, rec = sim_run()
    O.run_steps(e, rec, "com.sim.app", ["tap:Menu"], settle_s=0)
    r = O.run_steps(e, rec, "com.sim.app", ["scroll-down:3"], settle_s=0)
    assert r["steps"][1]["status"] == "unsupported" and "unknown" in r["steps"][1]["reason"], r
    from me_engine import UIEngine
    class Bare(UIEngine):
        name = "bare"
    b = Bare()
    assert b.window_info() == {"keyboard": None} and b.device_info() == {}
    try:
        b.scroll({"bounds": [0, 0, 1, 1]}); raise AssertionError("should raise")
    except Exception as ex:
        assert "does not support scrolling" in str(ex)
    return {}


def t_observe_safety():
    for step, why in (("tap:Delete account", None),):
        pass
    # refusals on the real policy: destructive, toggle, risky, input, deny pattern, focus without permission
    e, run, rec = sim_run("demo")
    O.run_steps(e, rec, "com.sim.app", ["tap:Gamma"], settle_s=0)
    for step, expect in (("tap:Delete account", "destructive"), ("tap:Send report", "risky"), ("tap:input", None), ("focus:<input>", "not allowed")):
        e2, run2, rec2 = sim_run("demo")
        O.run_steps(e2, rec2, "com.sim.app", ["tap:Gamma"], settle_s=0)
        r = O.run_steps(e2, rec2, "com.sim.app", [step], settle_s=0)
        last = r["steps"][-1]
        assert last["status"] == "refused" and r["stopped"] == "refused", (step, last)
        if expect:
            assert expect in last["reason"], last
        assert ("tap", "Delete account") not in e2.log and ("tap", "Send report") not in e2.log
    e3, run3, rec3 = sim_run("demo")
    O.run_steps(e3, rec3, "com.sim.app", ["tap:Gamma"], settle_s=0)
    r = O.run_steps(e3, rec3, "com.sim.app", ["tap:Gamma Next"], deny_pattern="next", settle_s=0)
    assert r["steps"][-1]["status"] == "refused" and "deny" in r["steps"][-1]["reason"]
    # one focus per run
    e4, run4, rec4 = sim_run("rich")
    r = O.run_steps(e4, rec4, "com.sim.app", ["focus:field", "back", "focus:field"], allow_focus=True, settle_s=0)
    assert r["stopped"] == "refused" and "only one focus" in r["steps"][-1]["reason"]
    # steps grammar rejects unknown steps (no typing step exists)
    # Phase 4 (owner scope correction, DEC-068): `type:` exists but is opt-in; without an input policy it is refused and nothing is typed
    assert O.parse_steps(["type:field"]) == ["type:field"]
    e5, run5, rec5 = sim_run("rich")
    r5 = O.run_steps(e5, rec5, "com.sim.app", ["type:field"], settle_s=0)
    assert r5["steps"][-1]["status"] == "refused" and "off" in r5["steps"][-1]["reason"]
    try:
        O.parse_steps(["send:abc"]); raise AssertionError
    except ValueError:
        pass
    src = rd(os.path.join(SCRIPTS, "me_observe.py")) + rd(os.path.join(SCRIPTS, "me_capture.py")) + rd(os.path.join(SCRIPTS, "me_state.py"))
    for bad in ("send_keys", "setValue", "mobile: type", "force-stop", "pm clear", "uninstall", "input text"):
        assert bad not in src, bad
    return {}


# ---- T7 CLI -------------------------------------------------------------------------------------------------------------
def cli(argv, env=None):
    out = io.StringIO()
    old = {k: os.environ.get(k) for k in (env or {})}
    os.environ.update(env or {})
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return rc, json.loads(out.getvalue())


def t_cli_observe_compare():
    runs = tempfile.mkdtemp(dir=OUT)
    rc, b = cli(["--runs-dir", runs, "observe", "--engine", "simulated", "--step", "scroll-down:end", "--step", "tap:Menu", "--step", "back", "--settle-seconds", "0"])
    assert rc == 0 and b["counts"]["captures"] == 6 and b["counts"]["transitions"] == 5, b
    rc, b2 = cli(["--runs-dir", runs, "observe", "--engine", "simulated", "--step", "bogus"])
    assert rc == 64
    rc, b3 = cli(["--runs-dir", runs, "observe", "--package", PKG, "--step", "capture"])            # appium without --authorized
    assert rc == 64 and b3["error"]["code"] == "authorization_required"
    rd_ = b["run_dir"]
    # compare: v2 capture records (pair and matrix), no configuration or host is read
    env = {"ME_SSH_ALIAS": "", "ME_RUNS_DIR": ""}
    rc, c = cli(["compare-states", rd_ + "/captures/C0001.json", rd_ + "/captures/C0002.json"], env)
    assert rc == 0 and c["read_only"] and c["comparison"]["class"] == "viewport-only", c["comparison"]
    rc, c = cli(["compare-states"] + [f"{rd_}/captures/C000{i}.json" for i in range(1, 5)])
    assert rc == 0 and len(c["matrix"]) == 4 and c["matrix"][0][0] == "equivalent"
    # v1 historical state records through their preserved hierarchy
    rc, c = cli(["compare-states", f"{RUN1}/states/S0005.json", f"{RUN1}/states/S0007.json"])
    assert rc == 0 and c["comparison"]["class"] == "structural"
    rc, c = cli(["compare-states", f"{RUN1}/hierarchy/S0005.xml", f"{RUN1}/hierarchy/S0007.xml", "--package", PKG])
    assert rc == 0 and c["comparison"]["class"] == "content-only", "bare XML without activity: same layout, different content"
    rc, c = cli(["compare-states", f"{RUN1}/hierarchy/S0005.xml", f"{RUN1}/hierarchy/S0007.xml"])
    assert rc == 70 and c["error"]["code"] == "unreadable_record"
    rc, c = cli(["compare-states", f"{RUN1}/states/S0005.json"])
    assert rc == 64
    # read-only: nothing under the compared directories changed and no device or host module was imported by the command
    src = rd(os.path.join(SCRIPTS, "me.py")).split("def cmd_compare")[1].split("\nLIFECYCLE_OPS")[0]
    for bad in ("load_cfg", "scope_for", "remote(", "me_runner", "RunDir", "write_", "open(" + "'w'"):
        assert bad not in src, bad
    return {"compare_v1": "structural", "compare_xml": "content-only"}


def t_v1_compat():
    # a v1 state record is read through its preserved hierarchy; a v1 record without one is refused clearly
    s = S.load_snapshot(f"{RUN1}/states/S0001.json")
    assert s["window"]["kind"] == "main" and s["source_record"]["schema"] == "me.state/1"
    d = tempfile.mkdtemp(dir=OUT); os.makedirs(d + "/states")
    json.dump({"id": "S1", "package": PKG, "activity": ".X", "hierarchy": None}, open(d + "/states/S0001.json", "w"))
    try:
        S.load_snapshot(d + "/states/S0001.json"); raise AssertionError
    except Exception as e:
        assert "preserved hierarchy" in str(e)
    return {}


# ---- T8 portability (offline) -------------------------------------------------------------------------------------------
def t_portability_replay():
    base = hier(1)
    ref = S.snapshot(base, PKG, act(1))
    # replay the same screen as a different (synthetic) display: layout scaled, window ids changed; classes must hold
    def scale(xml, f):
        xml = re.sub(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', lambda m: 'bounds="[%d,%d][%d,%d]"' % tuple(int(int(g) * f) for g in m.groups()), xml)
        return re.sub(r'(width|height)="(\d+)"', lambda m: f'{m.group(1)}="{int(int(m.group(2)) * f)}"', xml, count=2)
    rows = []
    for f in (0.67, 1.0, 1.33):
        sc = S.snapshot(scale(re.sub(r'window-id="\d+"', 'window-id="3"', base), f), PKG, act(1))
        cls = S.classify(ref, sc)["class"]
        rows.append({"scale": f, "display": sc["display"], "class": cls})
        assert cls == "equivalent", rows[-1]
    # metadata fields present and nothing device-specific hardcoded in the skill
    e, run, rec = sim_run()
    O.run_steps(e, rec, "com.sim.app", ["capture"], settle_s=0)
    c = json.load(open(run.p("captures/C0001.json")))
    assert {"model", "android_release", "sdk", "abi"} <= set(c["device"]) and c["display"] == [1080, 2028]
    for f in glob.glob(SCRIPTS + "/me_state.py") + glob.glob(SCRIPTS + "/me_observe.py") + glob.glob(SCRIPTS + "/me_capture.py"):
        t = rd(f)
        assert not re.search(r"emulator-\d+|b3nac|10\.\d+\.\d+\.\d+|192\.168\.", t), f
    return {"offline_replays": rows, "note": "offline validation only; no second device or AVD (D6)"}


def t_appium_adapter_shapes():
    """The Appium adapter's new methods build the right W3C/UiAutomator2 commands (checked against a recording stub, offline)."""
    import ui_appium
    calls = []
    class Stub(ui_appium.AppiumUI):
        def __init__(self):
            self.scope = type("S", (), {"device": {"props": {"ro.product.model": "M", "ro.build.version.release": "14", "ro.build.version.sdk": "34", "ro.product.cpu.abi": "x86_64"}}})()
        def _script(self, name, args):
            calls.append((name, args))
            return {"mobile: isKeyboardShown": True, "mobile: scrollGesture": False}.get(name)
    s = Stub()
    assert s.window_info() == {"keyboard": True, "keyboard_check": None}
    from me_engine import EngineError as _EE
    n0 = len(calls)
    try:                                                   # the default is the element-origin form; without a unique scrollable element it is unavailable, and the area-only form is NOT used silently
        s.scroll({"bounds": [0, 220, 1080, 2028]}, "down", 0.6); raise AssertionError("expected capability_unavailable")
    except _EE as ex:
        assert "capability_unavailable" in str(ex) and not [c for c in calls[n0:] if c[0] == "mobile: scrollGesture"], str(ex)
    r = s.scroll({"bounds": [0, 220, 1080, 2028]}, "down", 0.6, area_fallback=True)       # the area form only when explicitly requested
    assert calls[-1] == ("mobile: scrollGesture", {"left": 0, "top": 220, "width": 1080, "height": 1808, "direction": "down", "percent": 0.6}) and r["can_scroll_more"] is False
    assert s.device_info() == {"model": "M", "android_release": "14", "sdk": "34", "abi": "x86_64"}
    class Bad(Stub):
        def _script(self, name, args):
            from me_engine import EngineError
            raise EngineError("unsupported")
    assert Bad().window_info() == {"keyboard": None, "keyboard_check": None}
    class Shell:
        def __init__(self, out): self.out = out
        def device_shell(self, serial, cmd, t=20):
            assert cmd == "dumpsys input_method"           # read-only system query
            return {"status": "ok", "stdout": self.out}
    s2 = Stub(); s2.serial = "emulator-5554"; s2.scope = Shell("  mShowRequested=true\n  mInputShown=true\n")
    assert s2.window_info() == {"keyboard": True, "keyboard_check": True}
    s2.scope = Shell("mInputShown=false"); assert s2.window_info()["keyboard_check"] is False
    s2.scope = Shell("nothing useful"); assert s2.window_info()["keyboard_check"] is None
    return {}


def t_mutation_checks():
    """Break the implementation in targeted ways and prove the tests above notice (run in a sandbox copy of me_state)."""
    src = rd(os.path.join(SCRIPTS, "me_state.py"))
    muts = {
        "bounds_in_L1": ('(e["class"], e["resource_id"], tuple(sorted(e["flags"])))', '(e["class"], e["resource_id"], tuple(sorted(e["flags"])), tuple(e["bounds"]))'),
        "text_in_L1": ('return (e["class"], e["resource_id"], tuple(sorted(e["flags"])))', 'return (e["class"], e["resource_id"], tuple(sorted(e["flags"])), e["text"])'),
        "window_id_in_L1": ('l1 = _h([s["package"],', 'l1 = _h([s["windows_ids"] if "windows_ids" in s else str(id(s)), s["package"],'),
        "keyboard_unknown_as_shown": ('kb = "shown" if kbs == "shown" else "not_shown"', 'kb = "not_shown" if kbs == "hidden" else "shown"'),
        "no_activity": ('s["activity"] or "", win', '"", win'),
    }
    caught = {}
    for name, (old, new) in muts.items():
        assert old in src, name
        ns = {"__name__": "me_state_mut"}
        code = compile(src.replace(old, new, 1), "me_state_mut", "exec")
        exec(code, ns)
        try:
            base = hier(1)
            a = ns["snapshot"](base, PKG, ".MainActivity")["fingerprints"]
            checks = [
                ns["snapshot"](re.sub(r'window-id="\d+"', 'window-id="99"', base), PKG, ".MainActivity")["fingerprints"] == a,       # volatile excluded
                ns["snapshot"](base.replace('text="InjuredAndroid"', 'text="Renamed"', 1), PKG, ".MainActivity")["fingerprints"]["l1"] == a["l1"],
                ns["snapshot"](base, PKG, ".MainActivity", None)["fingerprints"]["l1"] == ns["snapshot"](base, PKG, ".MainActivity", False)["fingerprints"]["l1"],
                ns["snapshot"](base, PKG, ".Other")["fingerprints"]["l1"] != a["l1"],
                ns["snapshot"](shift(base, 5), PKG, ".MainActivity")["fingerprints"]["l1"] == a["l1"],
            ]
        except Exception:
            checks = [False]
        caught[name] = not all(checks)
    assert all(caught.values()), caught
    return caught


TESTS = [("Q1 fingerprint levels include and exclude exactly what is documented", t_levels),
         ("Q2 pair classes on real screens (structural, content-only, equivalent, unknown)", t_pair_classes),
         ("Q3 labelled-pair validation; false merges and false splits reported", t_labelled_pairs),
         ("Q4 overlay, keyboard, other-package detection with basis and observed/inferred marking; unknown when unsupported", t_overlays),
         ("Q5 captures keep their own evidence, even when equivalent", t_records_and_recaptures),
         ("Q6 explore writes me.state/2, captures and transitions; DFS decisions unchanged", t_explore_v2_records),
         ("Q7 default exploration stays uncapped; no cap introduced by the new modules", t_dfs_default_uncapped),
         ("Q8 observe: scroll gestures, keyboard focus, every gesture recorded; nothing typed", t_observe_scroll_focus),
         ("Q9 observe: no scroll container or unsupported engine -> unknown, never invented", t_observe_scroll_unsupported),
         ("Q10 observe safety: destructive, risky, input, deny pattern, focus permission, one focus, no typing step", t_observe_safety),
         ("Q11 CLI observe and read-only compare-states (v2, v1, bare XML)", t_cli_observe_compare),
         ("Q12 historical v1 records readable through their preserved hierarchy", t_v1_compat),
         ("Q13 portability: replay on other display sizes; metadata; nothing hardcoded (offline only)", t_portability_replay),
         ("Q14 Appium adapter commands for keyboard, scroll and device info (recording stub)", t_appium_adapter_shapes),
         ("Q15 mutation checks: broken fingerprint rules are caught", t_mutation_checks)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
