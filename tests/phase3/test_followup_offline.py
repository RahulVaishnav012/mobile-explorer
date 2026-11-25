#!/usr/bin/env python3
"""Phase 3 follow-up offline tests: missing-metadata classification, gesture-history independence, overlay/dialog/keyboard
detection (with negatives), dynamic content, v2-record re-reading. Archived real hierarchies, synthetic variants and the
simulated engine; no host or device. The reproduction test shows that the pre-correction code (saved under the evidence
directory) has the defects these tests check.

Run:  ME_TEST_OUT=<fresh absolute dir> ME_BEFORE_CODE=<dir with the pre-correction me_state.py> python3 -B tests/phase3/test_followup_offline.py
"""
import sys
sys.dont_write_bytecode = True
import collections, glob, json, os, re, tempfile, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "mobile-explorer", "scripts")
sys.path.insert(0, SCRIPTS)
OUT = os.environ.get("ME_TEST_OUT")
if not OUT or not os.path.isabs(OUT) or os.path.exists(os.path.join(OUT, "results.json")):
    print("set ME_TEST_OUT to a fresh absolute directory"); sys.exit(2)
os.makedirs(OUT, exist_ok=True)
import me, me_state as S, me_observe as O                                            # noqa: E402
from me_capture import Recorder                                                       # noqa: E402
from me_run import RunDir                                                             # noqa: E402
from me_sim import SimulatedEngine                                                    # noqa: E402

PKG = "b3nac.injuredandroid"
RUN1 = os.path.join(ROOT, "runs/phase1-2026-10-15/live-run-injuredandroid/runs/me-20261015T063513-24f8a40e")
DUMP = os.path.join(ROOT, "runs/dev/phase2-followup-20261021-050020/03-live/probe2-ui-after-scroll.xml")
P3LIVE = os.path.join(ROOT, "runs/dev/phase3-20261021-063550/02-live/runs")
RESULTS = []


def rd(p):
    return open(p, encoding="utf-8").read()


def hier(i):
    return rd(os.path.join(RUN1, "hierarchy", f"S{i:04d}.xml"))


def act(i):
    return json.load(open(os.path.join(RUN1, "states", f"S{i:04d}.json")))["activity"]


def real(i, activity=True, xml=None):
    return S.snapshot(xml if xml is not None else hier(i), PKG, act(i) if activity else None)


def nometa(xml):
    """What a plain uiautomator dump lacks: display size on the root and window ids."""
    return re.sub(r' window-id="\d+"', "", re.sub(r' (width|height)="\d+"', "", xml))


def record(name, fn):
    try:
        info = fn() or {}
        RESULTS.append({"name": name, "passed": True, "info": info}); print("PASS", name)
    except Exception as e:
        RESULTS.append({"name": name, "passed": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}); print("FAIL", name, type(e).__name__, str(e)[:300])


def sim(**kw):
    d = tempfile.mkdtemp(dir=OUT); run = RunDir(d, "r")
    e = SimulatedEngine("rich", **kw); e.open("com.sim.app", ".Home")
    return e, run, Recorder(run, e, "com.sim.app", "simulated")


def snap_of(e, kb=None):
    o = e.observe()
    wi = e.window_info()
    return S.snapshot(o["hierarchy_xml"], "com.sim.app", o["activity"], wi.get("keyboard"), None, wi.get("keyboard_check"))


# ---- F0 reproduction against the pre-correction code ---------------------------------------------------------------------
def t_defects_in_old_code():
    before = os.environ.get("ME_BEFORE_CODE")
    assert before and os.path.exists(os.path.join(before, "me_state.py")), "ME_BEFORE_CODE must hold the pre-correction me_state.py"
    ns = {"__name__": "me_state_before"}
    exec(compile(rd(os.path.join(before, "me_state.py")), "me_state_before", "exec"), ns)
    main = hier(1)
    old = ns["classify"](ns["snapshot"](main, PKG, ".MainActivity"), ns["snapshot"](rd(DUMP), PKG, ".MainActivity"))["class"]
    assert old == "structural", old                                          # defect 1: missing metadata read as a structural difference
    x, y = (ns["snapshot"](main, PKG, ".MainActivity", None, g) for g in (0, 2))
    assert ns["classify"](x, y)["class"] == "viewport-only"                  # defect 2: gesture history split identical viewports
    popup = f'<hierarchy rotation="0" width="1080" height="2028"><android.widget.FrameLayout package="{PKG}" class="android.widget.FrameLayout" bounds="[530,77][981,253]" displayed="true"><android.widget.TextView package="{PKG}" class="android.widget.TextView" text="Row" resource-id="id/open_dialog_row" bounds="[530,77][981,165]" displayed="true" clickable="true"/></android.widget.FrameLayout></hierarchy>'
    assert ns["snapshot"](popup, PKG)["window"]["kind"] == "dialog"          # defect 3: a weak id signal reported as a dialog
    # the corrected code does not have them (the same three inputs)
    assert S.classify(S.snapshot(main, PKG, ".MainActivity"), S.snapshot(rd(DUMP), PKG, ".MainActivity"))["class"] == "viewport-only"
    assert S.classify(S.snapshot(main, PKG, ".MainActivity", None, 0), S.snapshot(main, PKG, ".MainActivity", None, 2))["class"] == "equivalent"
    assert S.snapshot(popup, PKG)["window"]["kind"] != "dialog"
    return {"old": {"dump_vs_main": old, "gesture_0_vs_2": "viewport-only", "weak_dialog_id": "dialog"}}


# ---- F1 missing metadata --------------------------------------------------------------------------------------------------
def t_missing_metadata():
    full = real(1)
    dump = S.snapshot(rd(DUMP), PKG, act(1))
    r = S.classify(full, dump)
    assert dump["window"]["kind"] == "unknown" and dump["window"]["missing"] == ["display size"], dump["window"]
    assert r["class"] == "viewport-only" and r["qualified"] and any("window kind" in m for m in r["missing"]), r
    # same screen, metadata stripped: equivalent, qualified, with the reason recorded
    r = S.classify(full, real(1, xml=nometa(hier(1))))
    assert r["class"] == "equivalent" and r["qualified"] and r["missing"], r
    # genuinely different screens stay different with missing metadata (observed structure/activity), on one or both sides
    for i, j in ((1, 3), (3, 4), (5, 6), (1, 4)):
        for fa, fb in ((real(i), real(j, xml=nometa(hier(j)))), (real(i, xml=nometa(hier(i))), real(j, xml=nometa(hier(j))))):
            assert S.classify(fa, fb)["class"] == "structural", (i, j)
    # content-only with missing metadata on both sides
    ch = hier(4).replace('text="Enter text"', 'text="Enter other text"', 1)
    assert ch != hier(4)
    r = S.classify(real(4, xml=nometa(hier(4))), real(4, xml=nometa(ch)))
    assert r["class"] == "content-only" and r["qualified"], r
    # structural difference caused ONLY by metadata is not reported: same screen with and without metadata is never structural
    for i in range(1, 9):
        want = "unknown" if i == 2 else "equivalent"          # the overflow popup (known overlay) cannot be compared with an unknown window
        assert S.classify(real(i), real(i, xml=nometa(hier(i))))["class"] == want, i
    # activity unavailable on one side: compared without it, qualified; a different structure is still structural
    a = S.snapshot(hier(5), PKG, None)
    r = S.classify(real(5), a)
    assert r["class"] == "equivalent" and any("activity" in m for m in r["missing"]), r
    assert S.classify(S.snapshot(hier(5), PKG, None), real(6))["class"] == "structural"
    # an overlay against an unknown window cannot be compared: unknown, with the reason
    menu_known, menu_meta = real(2), real(2, xml=nometa(hier(2)))
    assert menu_known["window"]["kind"] == "popup_menu" and menu_meta["window"]["kind"] == "unknown"
    r = S.classify(menu_known, menu_meta)
    assert r["class"] == "unknown" and r["qualified"] and "overlay" in " ".join(r["reasons"]), r
    # nothing is exposed in the scroll containers on both sides: viewport undecidable
    empty = hier(1)
    empty_snap = S.snapshot(re.sub(r'(<android.widget.ScrollView[^>]*>).*?(</android.widget.ScrollView>)', r'\1\2', empty, flags=re.S), PKG, act(1))
    if empty_snap["containers"]:
        assert S.classify(empty_snap, empty_snap)["class"] == "unknown"
        assert S.classify(empty_snap, full)["class"] in ("viewport-only", "structural", "content-only")
    # a side without me.fp/3 fingerprints is unknown
    assert S.classify({"fingerprints": {"scheme": "me.fp/2"}}, full)["class"] == "unknown"
    return {"dump_vs_main": "viewport-only (qualified)", "metadata_only_differences_reported": 0}


# ---- F2 gesture history ---------------------------------------------------------------------------------------------------
def t_gesture_independence():
    e, run, rec = sim()
    base = snap_of(e)
    c = base["containers"][0]
    seqs = {}
    # the list ends after 3 gestures: A: ddd  B: dddd (4th ineffective)  C: dddud (up then down again)
    for name, moves in (("A", "ddd"), ("B", "dddd"), ("C", "dddud")):
        e2, _, _ = sim()
        for m in moves:
            e2.scroll(c, "down" if m == "d" else "up")
        seqs[name] = snap_of(e2)
    assert S.classify(seqs["A"], seqs["B"])["class"] == "equivalent", "same viewport through different gesture sequences"
    assert S.classify(seqs["A"], seqs["C"])["class"] == "equivalent"
    # down and back to the original viewport
    e3, _, _ = sim()
    for m in "dddUUU":
        e3.scroll(c, "down" if m == "d" else "up")
    assert S.classify(base, snap_of(e3))["class"] == "equivalent"
    # different visible items stay distinguishable
    e4, _, _ = sim(); e4.scroll(c, "down")
    assert S.classify(base, snap_of(e4))["class"] == "viewport-only"
    assert S.classify(seqs["A"], snap_of(e4))["class"] == "viewport-only"
    # the gesture index, however large, changes no level
    for gi in (0, 1, 7, -3):
        s = S.snapshot(rd(os.path.join(RUN1, "hierarchy", "S0001.xml")), PKG, act(1), None, gi)
        assert s["fingerprints"] == real(1)["fingerprints"]
    # ineffective scroll through the observe path: recorded as ineffective, comparison says equivalent, no new class
    e5, run5, rec5 = sim()
    r = O.run_steps(e5, rec5, "com.sim.app", ["scroll-down:3", "scroll-down:3"], settle_s=0)
    g = [x for s in r["steps"] if "gestures" in s for x in s["gestures"]]
    assert [x["effective"] for x in g] == [True, True, True, False, False, False], g
    recs = [json.load(open(run5.p("captures", f"C{i:04d}.json"))) for i in range(1, 8)]   # C0001 initial, C0002.. one per gesture
    assert recs[3]["scroll"]["gesture_index"] == 3 and recs[5]["scroll"]["gesture_index"] == 5, "history keeps counting; comparison ignores it"
    ineffective = [x for x in g if not x["effective"]]
    assert all(x["class"] == "equivalent" for x in ineffective)
    # insufficient viewport evidence: containers without items on both sides -> unknown (also asserted in F1); one side empty -> viewport-only
    # approximation guarantees
    a, b = base, snap_of(e4)
    pos = S.scroll_position(a, b, 1)
    assert pos["exact_offset"] == "unknown" and pos["status"] == "gesture_history" and pos["shift_px"] != "unknown", pos
    assert S.scroll_position(a, a, 0)["shift_px"] == 0
    # repeated labels are ambiguous -> unknown shift
    def clone(snap, dy, dup=False):
        x = json.loads(json.dumps(snap))
        for el in x["elements"]:
            if el["container"] is not None:
                el["bounds"][1] += dy; el["bounds"][3] += dy
                if dup:
                    el["key"] = "same"
        return x
    assert S.scroll_position(a, clone(a, 50, dup=True), 1)["shift_px"] == "unknown"
    wobbly = clone(a, 50)
    i = next(i for i, el in enumerate(wobbly["elements"]) if el["container"] is not None)
    wobbly["elements"][i]["bounds"][1] += 40
    assert S.scroll_position(a, wobbly, 1)["shift_px"] == "unknown" and "disagree" in S.scroll_position(a, wobbly, 1)["approximation"]
    only_other = json.loads(json.dumps(a)); [el.update(key="x" + el["key"]) for el in only_other["elements"]]
    assert S.scroll_position(a, only_other, 1)["shift_px"] == "unknown"
    # items clipped by the container edge are not anchors (their truncated height would corrupt the shift)
    cl = json.loads(json.dumps(a)); cb = cl["containers"][0]["bounds"]
    first = next(el for el in cl["elements"] if el["container"] is not None)
    first["bounds"][1] = cb[1]                                   # now touching the container's top edge
    shifted = clone(cl, 50); shifted_first = next(el for el in shifted["elements"] if el["container"] is not None); shifted_first["bounds"][1] += 30
    assert S.scroll_position(cl, shifted, 1)["shift_px"] == -50, "the clipped item is ignored, the others agree"
    assert S.scroll_position(None, None, None)["status"] == "unknown" and S.scroll_position(None, None, None)["exact_offset"] == "unknown"
    # recorded in captures: approximation relative to the previous capture
    caps = [json.load(open(run5.p("captures", f"C{i:04d}.json"))) for i in range(1, 4)]
    assert caps[1]["scroll"]["position"]["shift_px"] != "unknown" and caps[1]["scroll"]["position"]["exact_offset"] == "unknown"
    return {"equivalent_sequences": ["ddd", "dddd", "dddud", "dddUUU(back to start)"], "ineffective_gestures": len(ineffective)}


# ---- F3 overlays, dialogs, keyboard ---------------------------------------------------------------------------------------
def win(bounds, inner):
    return (f'<hierarchy rotation="0" width="1080" height="2028"><android.widget.FrameLayout package="{PKG}" class="android.widget.FrameLayout" bounds="{bounds}" displayed="true" clickable="false" scrollable="false" window-id="5">{inner}</android.widget.FrameLayout></hierarchy>')


def node(cls, text, rid, bounds, clickable=True):
    return f'<{cls} package="{PKG}" class="{cls}" text="{text}" resource-id="{rid}" bounds="{bounds}" displayed="true" clickable="{str(clickable).lower()}" scrollable="false"/>'


def t_overlay_negatives_and_basis():
    btn = lambda rid: node("android.widget.Button", "OK", rid, "[200,1000][500,1100]")
    # positives with strong signals
    d = S.snapshot(win("[150,700][930,1200]", node("android.widget.TextView", "Title", "android:id/alertTitle", "[200,720][800,800]", False) + btn("android:id/button1")), PKG)["window"]
    assert d["kind"] == "dialog" and d["confidence"] == "strong" and d["marking"] == "inferred" and any(x.startswith("alert_panel_ids") for x in d["signals"]), d
    sh = S.snapshot(win("[0,1500][1080,2028]", btn("com.google.android.material:id/design_bottom_sheet")), PKG)["window"]
    assert sh["kind"] == "bottom_sheet" and sh["confidence"] == "strong", sh
    wk = S.snapshot(win("[0,1500][1080,2028]", btn("id/x")), PKG)["window"]
    assert wk["kind"] == "bottom_sheet" and wk["confidence"] == "weak" and "no explicit sheet id" in wk["signals"], wk
    # negatives: ordinary screens must not become dialogs or sheets
    full_with_dialog_word = win("[0,0][1080,2160]", node("android.widget.Button", "Open dialog", "id/open_dialog_button", "[100,300][980,420]") + node("android.widget.Button", "Share", "id/bottom_sheet_toggle", "[100,1700][980,1820]"))
    assert S.snapshot(full_with_dialog_word, PKG)["window"]["kind"] == "main", "a full-screen window with 'dialog'/'sheet' in ids is a normal screen"
    popup_weak = S.snapshot(win("[530,77][981,253]", node("android.widget.TextView", "Row", "id/open_dialog_row", "[530,77][981,165]")), PKG)["window"]
    assert popup_weak["kind"] == "partial_window" and "weak_signal_dialog_in_id" in popup_weak["signals"] and popup_weak["confidence"] == "none", popup_weak
    top_partial = S.snapshot(win("[100,100][700,500]", btn("id/x")), PKG)["window"]
    assert top_partial["kind"] == "partial_window"
    # a bottom navigation bar inside a full-size window is not a sheet
    nav = win("[0,0][1080,2028]", node("android.widget.FrameLayout", "", "id/bottom_navigation", "[0,1850][1080,2028]"))
    assert S.snapshot(nav, PKG)["window"]["kind"] == "main"
    # every real archived hierarchy of the app: no false dialog / bottom_sheet; kinds and counts reported
    kinds = collections.Counter()
    for f in glob.glob(os.path.join(ROOT, "runs/**/hierarchy/*.xml"), recursive=True) + glob.glob(os.path.join(ROOT, "runs/**/captures/*.xml"), recursive=True):
        x = rd(f)
        if PKG not in x:
            continue
        w = S.snapshot(x, PKG)["window"]
        kinds[w["kind"]] += 1
    assert kinds["dialog"] == 0 and kinds["bottom_sheet"] == 0 and kinds["main"] > 100 and kinds["popup_menu"] > 10, kinds
    # every result states marking and basis
    for w in (d, sh, wk, popup_weak):
        assert w["marking"] in ("inferred", "observed", "unknown") and w["basis"] and "signals" in w
    return {"archived_real_hierarchies_by_kind": dict(kinds), "note": "no real dialog or bottom-sheet exists in the archived evidence: false-positive rate measured, detection recall NOT verified live"}


def t_keyboard_sources():
    xml = hier(1)
    one = S.snapshot(xml, PKG, None, True)["keyboard"]
    assert one["state"] == "shown" and one["basis"] == "engine keyboard query"
    both = S.snapshot(xml, PKG, None, True, None, True)["keyboard"]
    assert both["state"] == "shown" and "confirmed" in both["basis"]
    only_check = S.snapshot(xml, PKG, None, None, None, False)["keyboard"]
    assert only_check["state"] == "hidden" and "independent" in only_check["basis"]
    dis = S.snapshot(xml, PKG, None, True, None, False)["keyboard"]
    assert dis["state"] == "unknown" and dis["marking"] == "unknown" and "disagree" in dis["basis"] and dis["sources"] == {"engine_query": True, "independent_check": False}
    assert S.snapshot(xml, PKG)["keyboard"]["state"] == "unknown"
    # simulated end to end: two agreeing sources, a disagreeing pair, one source
    for mode, expect in (("agree", "shown"), ("disagree", "unknown"), ("none", "shown")):
        e, run, rec = sim(kb_check=mode)
        r = O.run_steps(e, rec, "com.sim.app", ["focus:field"], allow_focus=True, settle_s=0)
        c = json.load(open(run.p("captures", r["steps"][-1]["capture"] + ".json")))
        assert c["keyboard"]["state"] == expect, (mode, c["keyboard"])
    # a keyboard that is not reliably shown never splits screens on its own: unknown vs hidden is qualified, not structural
    a, b = S.snapshot(xml, PKG, act(1), False), S.snapshot(xml, PKG, act(1))
    r = S.classify(a, b)
    assert r["class"] == "equivalent" and r["qualified"], r
    assert S.classify(S.snapshot(xml, PKG, act(1), True), S.snapshot(xml, PKG, act(1), False))["class"] == "structural"
    return {}


# ---- F4 dynamic content ---------------------------------------------------------------------------------------------------
def t_dynamic_content():
    e, run, rec = sim(ticker=True)
    a = snap_of(e); b = snap_of(e)
    ta = [x["text"] for x in a["elements"] if x["resource_id"] == "id/ticker"]; tb = [x["text"] for x in b["elements"] if x["resource_id"] == "id/ticker"]
    assert ta != tb, "the counter really changes between observations"
    r = S.classify(a, b)
    assert r["class"] == "content-only" and a["fingerprints"]["l1"] == b["fingerprints"]["l1"] and a["fingerprints"]["l2"] != b["fingerprints"]["l2"], r
    # the changing value stays visible in the records (nothing discarded)
    O.run_steps(e, rec, "com.sim.app", ["capture", "capture"], settle_s=0)
    texts = []
    for c in sorted(glob.glob(run.p("captures", "*.json"))):
        texts += [x["text"] for x in json.load(open(c))["elements"] if x["resource_id"] == "id/ticker"]
    assert len(set(texts)) == len(texts) == 3, texts
    # the four distinctions on one screen family
    equiv = S.classify(real(1), real(1, xml=re.sub(r'window-id="\d+"', 'window-id="3"', hier(1))))["class"]
    content = S.classify(real(4), real(4, xml=hier(4).replace('text="Enter text"', 'text="Enter other text"', 1)))["class"]
    structure = S.classify(real(4), real(5))["class"]
    ec, _, _ = sim(); ec.scroll(snap_of(ec)["containers"][0], "down")
    viewport = S.classify(snap_of(sim()[0]), snap_of(ec))["class"]
    assert (equiv, content, structure, viewport) == ("equivalent", "content-only", "structural", "viewport-only")
    # the v1 identity used by DFS ignores a counter in a non-interactive element but not one in an interactive label
    from me_engine import fingerprint
    o1, o2 = SimulatedEngine("rich", ticker=True), SimulatedEngine("rich", ticker=True)
    for x in (o1, o2):
        x.open("com.sim.app", ".Home")
    q1, q2 = o1.observe(), o2.observe(); q2 = o2.observe()
    assert fingerprint(q1["package"], q1["activity"], q1["elements"]) == fingerprint(q2["package"], q2["activity"], q2["elements"])
    return {"equiv": equiv, "content": content, "structure": structure, "viewport": viewport}


# ---- F5 v2 records re-read after the scheme change; CLI qualification --------------------------------------------------------
def t_historical_phase3_records():
    runs = sorted(glob.glob(P3LIVE + "/me-*"))
    assert runs, "Phase 3 live evidence missing"
    found = 0
    for r in runs:
        cj = sorted(glob.glob(r + "/captures/C*.json"))
        if len(cj) < 2:
            continue
        a = S.load_snapshot(cj[0])
        old = json.load(open(cj[0]))["fingerprints"]
        assert old["scheme"] == "me.fp/2", "earlier records keep their own scheme"
        assert a["fingerprints"]["scheme"] == "me.fp/3"
        assert S.classify(a, S.load_snapshot(cj[0]))["class"] == "equivalent"
        found += 1
    assert found >= 5
    # the first Phase 3 live stage: recaptures, scroll, scroll back (history differs, viewport the same)
    r = [x for x in runs if os.path.exists(x + "/observation.json") and json.load(open(x + "/manifest.json"))["steps"][:4] == ["capture"] * 3 + ["scroll-down:end"]][0]
    c = lambda i: S.load_snapshot(f"{r}/captures/C{i:04d}.json")
    assert S.classify(c(1), c(9))["class"] == "equivalent" and S.classify(c(1), c(8))["class"] == "equivalent"
    assert S.classify(c(1), c(5))["class"] == "viewport-only" and S.classify(c(5), c(6))["class"] == "viewport-only"
    return {"records_reread": found}


def t_cli_qualified_output():
    import io, contextlib
    def cli(argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = me.main(argv)
        return rc, json.loads(out.getvalue())
    rc, b = cli(["compare-states", f"{RUN1}/hierarchy/S0001.xml", DUMP, "--package", PKG])
    assert rc == 0, b
    cmp_ = b["comparison"]
    assert cmp_["class"] == "viewport-only" and cmp_["qualified"] is True and cmp_["missing"], cmp_
    assert b["scheme"] == "me.fp/3"
    return {"comparison": {k: cmp_[k] for k in ("class", "qualified", "missing")}}


def t_docs():
    t = rd(os.path.join(ROOT, "mobile-explorer/reference/state-discovery.md"))
    for kw in ("me.fp/3", "gesture history", "qualified", "Phase 4", "unknown", "independent"):
        assert kw.lower() in t.lower(), kw
    assert t.count("\n") <= 200
    return {"lines": t.count("\n")}


def t_labelled_missing_metadata():
    """Labelled pairs with missing metadata (labels from construction/provenance). Reports the confusion matrix including unknown."""
    pairs = []
    for i in range(1, 9):
        pairs.append((f"recapture-nometa-S{i}", real(i), real(i, xml=nometa(hier(i))), "unknown" if i == 2 else "equivalent", "same archived hierarchy, display size and window ids removed; the popup (S2) is an overlay vs unknown window"))
        pairs.append((f"recapture-nometa-both-S{i}", real(i, xml=nometa(hier(i))), real(i, xml=nometa(re.sub(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', lambda m: m.group(0), hier(i)))), "equivalent", "metadata missing on both sides, identical content"))
    for i, j in ((1, 3), (3, 4), (5, 6), (4, 8), (6, 7), (1, 5)):
        pairs.append((f"distinct-nometa-S{i}-S{j}", real(i, xml=nometa(hier(i))), real(j, xml=nometa(hier(j))), "structural", "different real screens, metadata missing on both sides"))
    for i, old, new in ((4, 'text="Enter text"', 'text="Enter other text"'), (5, 'text="SUBMIT"', 'text="SEND"'), (1, 'text="InjuredAndroid"', 'text="Other title"')):
        pairs.append((f"content-nometa-S{i}", real(i, xml=nometa(hier(i))), real(i, xml=nometa(hier(i).replace(old, new, 1))), "content-only", f"content change {old}->{new}, metadata missing"))
    pairs.append(("viewport-dump-vs-appium", real(1), S.snapshot(rd(DUMP), PKG, act(1)), "viewport-only", "real main list at top (Appium source) vs real scrolled uiautomator dump"))
    pairs.append(("viewport-dump-vs-appium-nometa", real(1, xml=nometa(hier(1))), S.snapshot(rd(DUMP), PKG, act(1)), "viewport-only", "same, metadata missing on both sides"))
    pairs.append(("overlay-vs-unknown-window", real(2), real(2, xml=nometa(hier(2))), "unknown", "overlay against an unknown window"))
    pairs.append(("overlay-vs-main-nometa", real(2), real(1, xml=nometa(hier(1))), "structural", "popup vs main list: observed structure differs"))
    classes = ("equivalent", "structural", "content-only", "viewport-only", "unknown")
    conf = {l: {c: 0 for c in classes} for l in classes}
    rows, wrong = [], []
    for name, a, b, label, prov in pairs:
        r = S.classify(a, b)
        conf[label][r["class"]] += 1
        rows.append({"pair": name, "label": label, "got": r["class"], "qualified": r["qualified"], "missing": r["missing"], "provenance": prov})
        if r["class"] != label:
            wrong.append(rows[-1])
    fm = [w for w in wrong if w["got"] == "equivalent"]
    fs = [w for w in wrong if w["label"] == "equivalent"]
    json.dump({"pairs": len(pairs), "confusion_matrix(label->got)": conf, "false_merges": fm, "false_splits": fs, "other": [w for w in wrong if w not in fm and w not in fs],
               "rows": rows, "note": "labels from construction/provenance; one app; not a collision-freedom claim"}, open(os.path.join(OUT, "labelled-pairs-missing-metadata.json"), "w"), indent=1)
    assert not wrong, wrong
    return {"pairs": len(pairs), "false_merges": len(fm), "false_splits": len(fs), "unknown_results": sum(conf[l]["unknown"] for l in classes), "mismatches": len(wrong)}


def t_counter_does_not_mask_scroll():
    """A live counter outside the list changes content on every capture; scroll equivalence and effectiveness are still decided on the viewport."""
    e, run, rec = sim(ticker=True)
    c = snap_of(e)["containers"][0]
    top1 = snap_of(e)
    for m in "ddd":
        e.scroll(c, "down")
    bottom1 = snap_of(e)
    e.scroll(c, "down")                                           # ineffective: already at the end
    bottom2 = snap_of(e)
    for m in "uuu":
        e.scroll(c, "up")
    top2 = snap_of(e)
    vp = lambda a, b: bool({"viewport_items", "viewport_order"} & set(S.classify(a, b)["differs_in"]))
    assert S.classify(top1, top2)["class"] == "content-only" and not vp(top1, top2), "same viewport, counter differs"
    assert not vp(bottom1, bottom2) and vp(top1, bottom1)
    assert "outside_content" in S.classify(top1, bottom1)["differs_in"] and "viewport_items" in S.classify(top1, bottom1)["differs_in"]
    # the observe path: effectiveness follows the viewport, not the counter
    e2, run2, rec2 = sim(ticker=True)
    r = O.run_steps(e2, rec2, "com.sim.app", ["scroll-down:end", "scroll-down:2"], settle_s=0)
    g = [x["effective"] for s in r["steps"] if "gestures" in s for x in s["gestures"]]
    assert g[:3] == [True, True, True] and g[3:] == [False, False], g
    assert all(x["class"] == "content-only" for s in r["steps"] if "gestures" in s for x in s["gestures"][3:])
    # `:end` stops on an ineffective gesture even though a counter keeps changing the screen
    e3, run3, rec3 = sim(ticker=True)
    r = O.run_steps(e3, rec3, "com.sim.app", ["scroll-down:end", "scroll-up:end"], settle_s=0)
    assert len(r["steps"][1]["gestures"]) == 3 and len(r["steps"][2]["gestures"]) == 3
    return {"effective_flags": g}


TESTS = [("R0 the pre-correction code has the three defects; the corrected code does not", t_defects_in_old_code),
         ("R1 missing metadata: compare what both sides have; qualified or unknown, never a forced result", t_missing_metadata),
         ("R2 gesture history is not identity; ineffective scroll; anchor approximation guarantees", t_gesture_independence),
         ("R3 overlay/dialog/bottom-sheet rules: basis, confidence, negatives, real archived hierarchies", t_overlay_negatives_and_basis),
         ("R4 keyboard from two sources: agree, disagree -> unknown, single source", t_keyboard_sources),
         ("R5 dynamic content: counters stay visible; four distinctions", t_dynamic_content),
         ("R6 earlier Phase 3 live records re-read under the new scheme", t_historical_phase3_records),
         ("R7 compare-states reports qualified results and the missing information", t_cli_qualified_output),
         ("R8 documentation states the guarantees", t_docs),
         ("R9 labelled pairs with missing metadata: confusion matrix including unknown", t_labelled_missing_metadata),
         ("R10 a live counter does not mask scroll equivalence or effectiveness", t_counter_does_not_mask_scroll)]

if __name__ == "__main__":
    for name, fn in TESTS:
        record(name, fn)
    json.dump({"results": RESULTS}, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    ok = sum(1 for r in RESULTS if r["passed"]); bad = len(RESULTS) - ok
    print(f"\nSUMMARY: {ok} passed, {bad} failed (evidence: {OUT})")
    sys.exit(0 if bad == 0 else 1)
