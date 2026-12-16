"""Phase 4 graph exploration: depth-first search over SCREEN FAMILIES using the Phase 3 comparison model.

Differences from the Phase 1 core (`me_explorer.Explorer`, kept as `--strategy v1`):
- identity: a state is a screen family (package, activity, window kind, observed keyboard, element structure and the digit-masked labels of the
  controls outside scroll containers). Counters and other changing values give content VARIANTS of one family, never new branches;
- off-screen controls: every detected scroll container is scrolled (vertical, then horizontal) until the engine reports the end, a gesture
  changes nothing, or discovery stalls for K effective gestures without a new element (a heuristic, never proof of full exploration:
  the stop reason and unresolved coverage are recorded and the run is reported partial);
- stable action identity: controls outside containers are identified by class, resource id and ordinal, so a changing label does not make a
  new action; repeated rows are told apart by position in their viewport; an off-screen tap first restores the recorded viewport and verifies
  the target before tapping;
- qualified or unknown comparisons are never merged silently and cannot create endless branches (families are keyed by a stable digest).
Safety is unchanged: taps, BACK, activation and scrolling only; no typing; permission dialogs are never operated.
"""
import hashlib, json, os, random, re, shutil, time
from me_engine import EngineError
from me_explorer import Explorer, DESTRUCTIVE, RISKY
from me_run import iso
import me_state as S

DIGITS = re.compile(r"\d+")
from me_constants import PERMISSION_PACKAGES                     # one list of system permission-controller packages for the whole tool
DIALOG_KINDS = ("dialog", "bottom_sheet", "partial_window")
DIALOG_SAFE = re.compile(r"^\s*(ok|okay|cancel|close|dismiss|got it|not now|later|maybe later|no thanks|done|skip)\s*$", re.I)
DIALOG_CONSEQUENTIAL = re.compile(r"(are you sure|permanent|cannot be undone|irreversible|discard|overwrite|exit|quit|allow|grant|accept|agree|continue|install|update|"
                                  r"enable|turn on|permit|sign|log ?in|log ?out|purchase|subscribe)", re.I)
NON_LATIN = re.compile(r"[^\x00-\u024f\u2000-\u206f\u20a0-\u20cf\u2190-\u21ff\u2600-\u27bf]")   # any character beyond Latin, general punctuation, currency, arrows and symbols
ROW_TOL = 30                  # px: rows of one label whose absolute positions differ by less than this are the same row seen in two viewports
REWIND_SAFETY = 2000          # internal guard so a rewind can never loop forever on a broken engine; reaching it is recorded


def mask(text):
    return DIGITS.sub("#", text or "")


def _h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]


class GraphExplorer(Explorer):
    strategy = "family"

    def __init__(self, engine, run, package, budget=None, allow_risky=False, deny_pattern=None, settle_s=1.0, max_back=3,
                 sleep=time.sleep, clock=time.monotonic, log=None, recorder=None, scroll=True, scroll_k=3, variant_sample=20,
                 variant_digest_limit=1000, gesture_limit=None, permission_packages=PERMISSION_PACKAGES, input_policy=None, max_retries=1, back_actions=True, dialog_exceptions=None):
        super().__init__(engine, run, package, budget, allow_risky, deny_pattern, settle_s, max_back, sleep, clock, log, recorder)
        if recorder is None:
            raise ValueError("the family strategy needs a Recorder (snapshots and evidence)")
        self.scroll_on, self.k, self.sample_n, self.digest_limit, self.gesture_limit = scroll, int(scroll_k), int(variant_sample), int(variant_digest_limit), gesture_limit
        self.permission_packages = tuple(permission_packages)
        self.fams = {}                       # family key -> {"state": id, "rep": snapshot, "labs": [...], "variants": {...}, "uncertain": [...]}
        self.n_gestures = 0
        self.coverage = []                   # one entry per scanned container: {"state", "container", "axis", "stop", "viewports", "gestures", "resolved", ...}
        self.blocked = []                    # permission dialogs and other windows that blocked a frontier
        self.qualified_merges, self.uncertain = [], []
        self._pos = None                     # (state id, None) when the UI is known to be at that state
        self._frames_ref = []
        self.input_policy, self.max_retries, self.back_actions = input_policy, int(max_retries), back_actions
        self.tab = {}                        # state id -> action table (every candidate with its status, attempts and outcome)
        self.dead_ends, self.ineffective, self.repeated, self.retry_total = [], [], [], 0
        self.edge_counts = {}
        self._resume = None                  # prepared by resume_from()
        self._inflight_entry = None          # the action-table entry of the action in progress
        self.inputs = []                     # every typing attempt: field identity, rule, value, observed result
        self.positional = {}                 # state id -> labels (container, class, id, masked label) that occur in several viewports: identified by position, not label
        self.recovery = {"restores": 0, "back_presses": 0, "replays": 0, "app_exits": 0, "activations": 0}
        self.recovery_log = []               # per-step trace of every position restore (bounded): what was seen, what was done, what came of it
        self._screen_changed = False         # a gesture changed the screen itself (a modal drawer closed, a container disappeared): container information is stale
        self.dialog_exceptions = list(dialog_exceptions or [])
        self._axis_ambiguous = False

    # ---- observation and identity -------------------------------------------------------------------------------------
    def _snap(self, obs, deep=True):
        try:
            wi = self.engine.window_info(deep=deep)
        except EngineError:
            wi = {}
        return S.snapshot(obs["hierarchy_xml"], self.package, obs.get("activity"), wi.get("keyboard"), None, wi.get("keyboard_check"))

    def _look(self, capture=False, gesture_index=None, gesture=None, previous=None, note=None):
        if self.settle_s:
            self._sleep(self.settle_s)
        obs = self.engine.observe()
        snap = self._snap(obs, deep=capture)        # the independent system keyboard check runs for recorded captures; routine looks use the engine query only
        obs["snap"] = snap
        known = self._family(snap)[0]
        if known in self.fams:
            self._note_variant(known, snap)                    # every observation of a known family updates its (bounded) variant memory
        if capture:
            obs["capture"] = self.recorder.capture(obs, gesture_index, gesture, note, previous, snap=snap)
        return obs, snap

    def _observe(self, capture=False):          # kept for the inherited helpers
        obs, snap = self._look(capture)
        return obs, self._family(snap)[0]

    @staticmethod
    def _family(snap):
        """Family key. Editable fields count by class and id only (what a user typed is content, not structure). For dialogs and sheets the visible text is
        part of the identity too: the message decides whether a dialog is understood, so two dialogs with the same buttons are different families."""
        labs = sorted(f"{e['class']}|{e['resource_id']}|{'' if 'editable' in e['flags'] else mask(e['text'] or e['desc'])}"
                      for e in snap["elements"] if e["interactive"] and e["container"] is None)
        if snap["window"]["kind"] in DIALOG_KINDS:
            labs += sorted("text|" + mask(e["text"] or e["desc"]) for e in snap["elements"] if not e["interactive"] and (e["text"] or e["desc"]))
        return _h([snap["fingerprints"]["l1"], labs]), labs

    def _resolve(self, snap):
        """-> (family key, decision, detail). decision: exact | new | qualified_merge | uncertain_new."""
        key, labs = self._family(snap)
        if key in self.fams:
            return key, "exact", None
        unknown_with = []
        for k, f in self.fams.items():
            c = S.classify(f["rep"], snap)
            if c["class"] in ("equivalent", "content-only", "viewport-only") and c["qualified"] and f["labs"] == labs:
                return k, "qualified_merge", {"with": k, "class": c["class"], "missing": c["missing"]}
            if c["class"] == "unknown":
                unknown_with.append(k)
        return key, ("uncertain_new" if unknown_with else "new"), {"unknown_with": unknown_with}

    def _note_variant(self, fam, snap):
        """Variant bookkeeping with bounded memory: an exact digest set up to `digest_limit` (beyond it the count is a disclosed lower bound),
        first and last values and a reservoir sample of the changed values."""
        f = self.fams[fam]
        v = f["variants"]
        v["observations"] += 1
        dig = snap["fingerprints"]["content_outside"]
        new = dig not in v["digests"]
        if new and len(v["digests"]) < self.digest_limit:
            v["digests"].add(dig)
        elif new:
            v["approximate"] = True
        if dig == f["rep_digest"]:
            return
        rep = {i: e for i, e in enumerate(e for e in f["rep"]["elements"] if e["container"] is None)}
        cur = [e for e in snap["elements"] if e["container"] is None]
        changed = {}
        for i, e in enumerate(cur):
            r = rep.get(i)
            if r is not None and (r["text"], r["desc"]) != (e["text"], e["desc"]) and r["class"] == e["class"] and r["resource_id"] == e["resource_id"]:
                changed[f"{e['class'].split('.')[-1]}#{e['resource_id'].split('/')[-1] or i}"] = e["text"] or e["desc"]
        if not changed:
            return
        item = {"t": iso(), "values": dict(list(changed.items())[:6])}
        v["last"] = item
        if v["first"] is None:
            v["first"] = item
        v["seen_changes"] += 1
        if len(v["sample"]) < self.sample_n:
            v["sample"].append(item)
        else:
            j = v["rng"].randrange(v["seen_changes"])
            if j < self.sample_n:
                v["sample"][j] = item

    def _variant_summary(self, f):
        v = f["variants"]
        n = len(v["digests"])
        return {"distinct_content_variants": n if not v["approximate"] else f">= {n} (digest limit {self.digest_limit} reached; lower bound)",
                "observations": v["observations"], "changed_observations": v["seen_changes"], "first": v["first"], "last": v["last"],
                "sample": v["sample"], "sample_limit": self.sample_n, "discarded_samples": max(0, v["seen_changes"] - len(v["sample"])),
                "counts_exact": not v["approximate"]}

    # ---- action identity and policy -----------------------------------------------------------------------------------
    @staticmethod
    def _cref(snap):
        seen, out = {}, []
        for c in snap["containers"]:
            k = (c["class"], c["resource_id"])
            out.append(f"{c['class']}|{c['resource_id']}|{seen.get(k, 0)}")
            seen[k] = seen.get(k, 0) + 1
        return out

    def _keys(self, snap, obs, n=0, positional=frozenset()):
        """Stable keys for the interactive elements of the current viewport -> list of candidate dicts (reading order).
        A row whose (container, class, id, masked label) is in `positional` (it occurs in several viewports) is identified by its position in the viewport."""
        v2 = {(e["class"], e["resource_id"], tuple(e["bounds"])): e for e in snap["elements"]}
        crefs = self._cref(snap)
        ord_out, texts = {}, {}
        rows = []
        for el in obs["elements"]:
            e2 = v2.get((el["class"], el["resource_id"], tuple(el["bounds"])))
            ci = e2["container"] if e2 else None
            rows.append((el, ci))
            if ci is not None:
                kk = (ci, el["class"], el["resource_id"], "" if el["editable"] else mask(el["text"] or el["desc"]))
                texts[kk] = texts.get(kk, 0) + 1
        out, seen_t = [], {}
        for el, ci in rows:
            if ci is None:
                kk = (el["class"], el["resource_id"])
                o = ord_out.get(kk, 0); ord_out[kk] = o + 1
                key = _h(["o", el["class"], el["resource_id"], o])
            else:
                label = "" if el["editable"] else mask(el["text"] or el["desc"])   # digits masked: a counter in a row label does not change its identity;
                kk = (ci, el["class"], el["resource_id"], label)                    # rows that differ only by digits, and editable fields (what is typed is content),
                nth = seen_t.get(kk, 0); seen_t[kk] = nth + 1                       # fall back to their position in the viewport
                unique = texts[kk] == 1 and label != "" and (crefs[ci], el["class"], el["resource_id"], label) not in positional
                key = _h(["c", crefs[ci], el["class"], el["resource_id"], label] + ([] if unique else [n, nth]))
            out.append({**el, "key": key, "container": crefs[ci] if ci is not None else None})
        return out

    def _policy(self, el):
        """The exploration safety policy (same rules as the Phase 1 core; text fields are handled separately by the opt-in input policy).
        -> None when the element may be tapped, else (outcome, reason)."""
        label = " ".join(str(el.get(k) or "") for k in ("text", "desc", "label")).strip()
        if el["editable"]:
            return "skipped_input", "text input is off unless an input policy allows this field"
        if not (el["clickable"] and el["enabled"]):
            return "not_actionable", ""
        if DESTRUCTIVE.search(label) or (self.deny and self.deny.search(label)):
            return "skipped_destructive", "label matches the destructive/deny pattern"
        if el.get("toggle"):
            return "skipped_state_change", "switch/checkbox/toggle (or a row holding one) changes a setting; never changed"
        if RISKY.search(label) and not self.allow_risky:
            return "skipped_risky", "label suggests submit/send/spend; needs --allow-risky"
        return None

    # ---- scrolling ----------------------------------------------------------------------------------------------------
    def _gesture_line(self, **kw):
        self.run.append_jsonl("actions/scroll.jsonl", {"t": iso(), **kw})

    def _scroll(self, cref, direction, cur, why, state_id=None):
        """One gesture on the container `cref`. cur = (obs, snap) of the UI before. -> (obs, snap, moved, result)."""
        obs, snap = cur
        crefs = self._cref(snap)
        if cref not in crefs:
            raise EngineError(f"container {cref!r} not present")
        ci = crefs.index(cref)
        res = self.engine.scroll(snap["containers"][ci], direction)
        self.n_gestures += 1
        obs2, snap2 = self._look()
        screen_changed = self._family(snap2)[0] != self._family(snap)[0]
        c2 = self._cref(snap2)
        cj = c2.index(cref) if cref in c2 else None
        screen_changed = screen_changed or cj is None
        moved = S.scroll_motion(snap, snap2, ci, cj) if cj is not None else {"moved": True, "basis": "container no longer present"}
        ambiguous = False
        if cj is not None:
            b0, b1 = snap["containers"][ci]["bounds"], snap2["containers"][cj]["bounds"]
            if max(abs(b0[k] - b1[k]) for k in range(4)) > 4:
                # the container itself moved or resized (a drawer, a pager, a collapsing header): its content did not scroll
                moved = {**moved, "moved": False, "basis": f"the container's own bounds changed {b0} -> {b1}; not a scroll of its content"}
                ambiguous = True
        if not moved["moved"] and not ambiguous and moved["basis"].startswith("no shared anchor") and res.get("can_scroll_more") is True:
            # identical or unreadable rows make the viewport indistinguishable, but the engine reports more content in this direction
            moved = {**moved, "moved": True, "basis": "engine reports more content; viewport indistinguishable (motion inferred)"}
        self._gesture_line(state=state_id, container=cref, direction=direction, why=why, moved=moved["moved"], basis=moved["basis"], engine_result=res,
                           ambiguous=ambiguous, dy=moved.get("dy"), dx=moved.get("dx"), screen_changed=screen_changed)
        res = {**res, "_basis": moved["basis"], "_dy": moved.get("dy"), "_dx": moved.get("dx"), "_ambiguous": ambiguous, "_screen_changed": screen_changed}
        return obs2, snap2, bool(moved["moved"]), res

    def _rewind(self, cref, back, cur, state_id=None):
        """Scroll back to the start of the container (until a gesture changes nothing). -> (cur, effective gestures, hit_safety)."""
        n = 0
        while n < REWIND_SAFETY:
            obs, snap, moved, res = self._scroll(cref, back, cur, "rewind", state_id)
            cur = (obs, snap)
            if res.get("_screen_changed"):
                self._screen_changed = True                      # the screen is no longer the one being scanned: stop, nothing below is trusted
                return cur, n, False
            if res.get("_ambiguous"):
                self._axis_ambiguous = True
            if not moved:
                return cur, n, False
            n += 1
        return cur, n, True

    def _axis(self, cref, cur, state_id):
        self._axis_ambiguous = False
        for back, fwd in (("up", "down"), ("left", "right")):
            cur, moved, hit = self._rewind(cref, back, cur, state_id)
            if self._screen_changed:
                return None, None, cur
            if moved:
                return back, fwd, cur
            obs, snap, eff, res = self._scroll(cref, fwd, cur, "axis probe", state_id)
            cur = (obs, snap)
            if res.get("_screen_changed"):
                self._screen_changed = True
                return None, None, cur
            self._axis_ambiguous = self._axis_ambiguous or bool(res.get("_ambiguous"))
            if eff:
                cur, _, _ = self._rewind(cref, back, cur, state_id)
                return back, fwd, cur
        return None, None, cur

    def _scan(self, state, cref, cur):
        """Scan one container from its start to its end. -> (list of viewports, coverage record, cur). A viewport is (n, obs, snap)."""
        cov = {"state": state["id"], "container": cref, "axis": None, "stop": None, "resolved": True, "viewports": 1, "gestures": 0, "stall_k": self.k}
        self._screen_changed = False
        start = cur
        back, fwd, cur = self._axis(cref, cur, state["id"])
        if back is None:
            if self._screen_changed:
                cov.update(stop="screen_changed", axis="none", resolved=False,
                           note="a gesture changed the screen itself (for example a modal drawer closed); the container is no longer there and nothing found after that gesture is attributed to this screen")
                return [(0, start[0], start[1])], cov, cur         # only what was seen on this screen before the gesture belongs to it
            elif self._axis_ambiguous:
                cov.update(stop="ambiguous_motion", axis="none", resolved=False,
                           note="a gesture moved the container's own bounds (a drawer, pager or header) instead of scrolling its content; no scroll axis could be established")
            else:
                cov.update(stop="static", axis="none", note="no gesture changed the container's items on either axis (content fits, or the container is not gesture-scrollable)")
            return [(0, cur[0], cur[1])], cov, cur
        cov["axis"] = "vertical" if fwd == "down" else "horizontal"
        obs0, snap0 = cur
        views = [(0, obs0, snap0)]
        ci0 = self._cref(snap0).index(cref)
        seen = {self._itemkey(e) for e in snap0["elements"] if e["container"] == ci0}
        stall, g, prev_more = 0, 0, True
        offs = [0]                                   # cumulative scroll distance per viewport from anchors (px); None once a step is unknown
        try:
            while True:
                if self.gesture_limit is not None and g >= self.gesture_limit:
                    cov.update(stop="gesture_limit", resolved=False, note=f"operator gesture limit {self.gesture_limit}")
                    break
                obs, snap, moved, res = self._scroll(cref, fwd, cur, "discovery", state["id"])
                g += 1
                cur = (obs, snap)
                if (not moved and res.get("can_scroll_more") is False and prev_more is True and res["_basis"].startswith("no shared anchor")
                        and not [e for e in snap["elements"] if e["container"] is not None and e["key"] not in {x["key"] for x in snap0["elements"]}]):
                    moved = True            # the previous gesture reported more content and the rows are indistinguishable: this one reached the end
                if res.get("_screen_changed"):
                    self._screen_changed = True
                    cov.update(stop="screen_changed", resolved=False, note="a gesture changed the screen itself; discovery stopped here and the viewport it produced is not attributed to this screen")
                    break
                if res.get("_ambiguous"):
                    cov.update(stop="ambiguous_motion", resolved=False, note="a gesture moved the container's own bounds instead of scrolling its content; discovery stopped here")
                    break
                if not moved:
                    if res.get("can_scroll_more") is False:
                        cov.update(stop="engine_end")
                    else:
                        cov.update(stop="repeated_viewport", resolved=False,
                                   note="a gesture changed nothing and the engine did not confirm the end (it reported " + repr(res.get("can_scroll_more")) + "); not proof that nothing lies further")
                    break
                d = res.get("_dy") if fwd == "down" else res.get("_dx")
                offs.append(None if (d is None or offs[-1] is None or "inferred" in res.get("_basis", "")) else offs[-1] + d)
                views.append((g, obs, snap))
                cov["viewports"] += 1
                ci = self._cref(snap).index(cref)
                items = {self._itemkey(e) for e in snap["elements"] if e["container"] == ci}
                new = items - seen
                seen |= items
                stall = 0 if new else stall + 1
                prev_more = res.get("can_scroll_more")
                if res.get("can_scroll_more") is False:
                    cov.update(stop="engine_end")
                    break
                if stall >= self.k:
                    cov.update(stop="stalled_discovery", resolved=False,
                               note=f"{self.k} consecutive effective gestures revealed no new element; this is a heuristic, not proof that nothing lies further")
                    break
        except EngineError as e:
            cov.update(stop="failure", resolved=False, note=str(e)[:200])
        cov["gestures"] = g
        if self._screen_changed:
            cov["back"], cov["fwd"] = back, fwd
            cov["offsets"] = offs[:len(views)]
            return views, cov, cur                               # no rewind: the container is gone; the next action re-verifies the screen and recovers
        try:
            cur, _, hit = self._rewind(cref, back, cur, state["id"])
            if hit:
                cov.update(resolved=False, note=(cov.get("note") or "") + " rewind safety limit reached")
        except EngineError as e:
            cov.update(resolved=False, note=(cov.get("note") or "") + f" rewind failed: {str(e)[:120]}")
        cov["back"], cov["fwd"] = back, fwd
        cov["offsets"] = offs[:len(views)]
        return views, cov, cur

    @staticmethod
    def _itemkey(e):
        return (e["class"], e["resource_id"], e["text"], e["desc"])

    # ---- discovery of the candidate actions of a state --------------------------------------------------------------
    def _entry(self, state, typ, key, label, ref, el, status="pending", outcome=None, reason=None, inp=None):
        e = {"n": len(self.tab.setdefault(state["id"], [])) + 1, "type": typ, "key": key, "label": label, "ref": ref, "status": status, "attempts": 0,
             "outcome": outcome, "reason": reason, "aid": None, "to": None, "effect": None,
             "el": {k: el.get(k) for k in ("key", "class", "resource_id", "text", "label", "desc", "bounds")} if el else None}
        if inp:
            e["input"] = inp
        self.tab[state["id"]].append(e)
        return e

    def _dialog_assess(self, snap, obs):
        """Supported in-app dialogs: only clearly understood, non-consequential local choices. -> {"supported", "reason", "texts"}."""
        texts = [e["text"] or e["desc"] for e in snap["elements"] if not e["interactive"] and (e["text"] or e["desc"])]
        labels = [(e["text"] or e["desc"] or "") for e in obs["elements"] if e["clickable"] and e["enabled"]]
        if any(el["editable"] for el in obs["elements"]):
            return {"supported": False, "reason": "the dialog contains a text field", "texts": texts[:6]}
        body = " ".join(texts)
        if NON_LATIN.search(body):                                      # the safety wording below is English: text in another script cannot be judged, so it is never assumed harmless
            return {"supported": False, "reason": "the dialog text is outside the supported language scope (English): a non-Latin script was found and cannot be judged (language_unsupported); text in Latin script is judged with English wording and its language is not verified", "texts": texts[:6], "language_coverage": "unsupported"}
        if DESTRUCTIVE.search(body) or RISKY.search(body) or DIALOG_CONSEQUENTIAL.search(body):
            return {"supported": False, "reason": "the dialog text suggests a consequential or unclear choice", "texts": texts[:6]}
        kind = snap["window"]["kind"]
        if not any(self._dialog_safe(l, kind) for l in labels):
            return {"supported": False, "reason": "no clearly understood, non-consequential action is offered", "texts": texts[:6]}
        used = [l for l in labels if not DIALOG_SAFE.match(l) and self._dialog_safe(l, kind)]
        return {"supported": True, "reason": "dialog text and actions are understood and local", "texts": texts[:6],
                "policy_exceptions_used": used or None}

    def _dialog_safe(self, label, kind):
        """A button label that is a clearly understood, non-consequential dismissal: the generic list, or an explicit target-specific policy exception
        (exact anchored label and window kind; never a broad pattern)."""
        if DIALOG_SAFE.match(label):
            return True
        return any(x["label"].fullmatch(label.strip()) and (not x["kinds"] or kind in x["kinds"]) for x in self.dialog_exceptions)

    def _discover(self, state, cur):
        """The action table of a state: every candidate over every viewport of every scroll container, with its status. Coverage recorded; the UI is
        left at the start position. Returns (pending entries, coverage)."""
        obs, snap = cur
        seen = set()
        is_dialog = snap["window"]["kind"] in DIALOG_KINDS
        dlg = self._dialog_assess(snap, obs) if is_dialog else None
        state["dialog"] = dlg
        if dlg and not dlg["supported"]:
            self.blocked.append({"state": state["id"], "where": "dialog", "reason": dlg["reason"], "window_kind": snap["window"]["kind"], "texts": dlg["texts"],
                                 "permission_dialog": False, "t": iso()})

        def add(rows, ref):
            for el in rows:
                if el["key"] in seen:
                    continue
                seen.add(el["key"])
                el["ref"] = ref
                label = (el.get("text") or el.get("desc") or el.get("label") or "").strip()
                if el["editable"]:
                    flags = ("password",) if self._is_password(snap, el) else ()
                    dec, det = (self.input_policy.decide(el, flags) if self.input_policy else ("skip", {"reason": "text input is off (no input policy)"}))
                    if dlg is not None:
                        dec, det = "skip", {"reason": "text input inside a dialog is not supported"}
                    if dec == "type":
                        self._entry(state, "input", el["key"], label, ref, el, inp={"value": det["value"], "rule": det["rule"], "note": det.get("note"),
                                                                                     "field": {k: el.get(k) for k in ("class", "resource_id", "desc", "text", "label")}})
                    else:
                        self._skip(state, el, "skipped_input", det["reason"])
                        self._entry(state, "tap", el["key"], label, ref, el, "skipped", "skipped_input", det["reason"])
                    continue
                why = self._policy(el)
                if why is None and dlg is not None:
                    if not dlg["supported"]:
                        why = ("skipped_dialog_unsupported", "unsupported or ambiguous dialog: " + dlg["reason"])
                    elif not self._dialog_safe(label, snap["window"]["kind"]):
                        why = ("skipped_dialog_unsupported", "dialog control is not a clearly understood, non-consequential action")
                if why is None:
                    self._entry(state, "tap", el["key"], label, ref, el)
                elif why[0] != "not_actionable":
                    self._skip(state, el, why[0], why[1])
                    blocked_whole = why[0] == "skipped_dialog_unsupported" and dlg is not None and not dlg["supported"]
                    self._entry(state, "tap", el["key"], label, ref, el, "blocked" if blocked_whole else "skipped", why[0], why[1])
        self.tab.setdefault(state["id"], [])
        crefs = self._cref(snap)
        containers = list(zip(crefs, snap["containers"]))
        add([r for r in self._keys(snap, obs, 0) if r["container"] is None], None)
        cov_all = []
        if not self.scroll_on:
            add([r for r in self._keys(snap, obs, 0) if r["container"] is not None], None)
            cov_all = [{"state": state["id"], "container": c, "stop": "scrolling_disabled", "resolved": False,
                        "note": "automatic scrolling disabled: off-screen controls are not discovered"} for c, _ in containers]
        else:
            order = sorted(containers, key=lambda cb: -((cb[1]["bounds"][2] - cb[1]["bounds"][0]) * (cb[1]["bounds"][3] - cb[1]["bounds"][1])))
            for cref, c in order:
                nested = any(o is not c and o["bounds"][0] <= c["bounds"][0] and o["bounds"][1] <= c["bounds"][1] and o["bounds"][2] >= c["bounds"][2]
                             and o["bounds"][3] >= c["bounds"][3] for _, o in containers)
                if self._screen_changed:
                    cov_all.append({"state": state["id"], "container": cref, "axis": None, "stop": "screen_changed_before_scan", "resolved": False, "viewports": 0, "gestures": 0,
                                    "stall_k": self.k, "note": "an earlier gesture changed the screen; this container was not scanned"})
                    continue
                try:
                    views, cov, cur = self._scan(state, cref, cur)
                except EngineError as e:           # a failing scroll is unresolved coverage; the exploration continues with what is visible
                    views, cov = [(0, cur[0], cur[1])], {"state": state["id"], "container": cref, "axis": None, "stop": "failure", "resolved": False,
                                                        "viewports": 1, "gestures": 0, "stall_k": self.k, "note": str(e)[:200]}
                if nested:
                    cov.update(resolved=False, nested=True, note=((cov.get("note") or "") + " nested inside another scroll container: scanned only at the outer container's start position").strip())
                known_axis = cov.get("axis") in ("vertical", "horizontal")
                for n, vobs, vsnap in views:
                    if n > 0:
                        cid = self.recorder.capture(vobs, n, {"container": cref, "direction": cov.get("fwd"), "why": "discovery viewport"}, f"{state['id']} viewport {n}", None, snap=vsnap)
                        state["captures"].append(cid)
                self._collect_rows(state, cref, views, cov, known_axis, add)
                cov_all.append(cov)
        if self.back_actions and state["depth"] > 0:
            self._entry(state, "back", "back", "BACK", None, None)
        pend = [e for e in self.tab[state["id"]] if e["status"] == "pending"]
        if not [e for e in pend if e["type"] != "back"]:
            self.dead_ends.append({"state": state["id"], "reason": "no eligible action (all skipped or blocked)" if self.tab[state["id"]] else "no actionable control"})
        return pend, cov_all

    def _collect_rows(self, state, cref, views, cov, known_axis, add):
        """Candidate rows of one container over all its viewports, with identity decided from evidence:
        - a row whose label occurs once in the whole scan is identified by its label;
        - rows that share a label across viewports are identified by position: when the scroll distance between the viewports is known (anchors)
          rows seen at the same absolute position are the same row, rows at different positions are different rows even if never visible together;
          when the distance is unknown they cannot be told apart reliably, so every occurrence is kept as its own candidate and the coverage is
          marked unresolved (`identity_ambiguous`) instead of claiming that they were all explored."""
        offs = cov.get("offsets") or [0] * len(views)
        axis_i = 1 if cov.get("axis") == "vertical" else 0
        occ, groups = [], {}
        for n, vobs, vsnap in views:
            for r in self._keys(vsnap, vobs, n):
                if r["container"] != cref:
                    continue
                label = "" if r["editable"] else mask(r["text"] or r["desc"])
                gk = (cref, r["class"], r["resource_id"], label)
                o = offs[n] if n < len(offs) else None
                a = (r["bounds"][axis_i] + o) if (o is not None and known_axis) else None
                item = {"n": n, "row": r, "abs": a, "gk": gk, "vobs": vobs, "vsnap": vsnap}
                occ.append(item)
                groups.setdefault(gk, []).append(item)
        multi = {gk for gk, items in groups.items() if len(items) > 1 and gk[3] != ""}
        self.positional.setdefault(state["id"], set()).update(multi)
        ident = {"multi_label_groups": len([g for g in multi if len({i["n"] for i in groups[g]}) > 1]), "ambiguous_groups": 0, "merged_same_row": 0}
        keep = []
        for gk, items in groups.items():
            if gk not in multi:
                keep.extend(items)
                continue
            if len({i["n"] for i in items}) == 1:
                keep.extend(items)                               # all in one viewport: told apart by position in it, nothing to merge or doubt
                continue
            if known_axis and all(i["abs"] is not None for i in items):
                clusters = []
                for i in sorted(items, key=lambda x: (x["abs"], x["n"])):
                    for c in clusters:
                        if abs(c["abs"] - i["abs"]) <= ROW_TOL and i["n"] not in c["views"]:
                            c["views"].add(i["n"]); ident["merged_same_row"] += 1
                            break
                    else:
                        clusters.append({"abs": i["abs"], "views": {i["n"]}, "first": i})
                keep.extend(c["first"] for c in clusters)
            else:
                ident["ambiguous_groups"] += 1
                keep.extend(items)
        cov["identity"] = ident
        if ident["ambiguous_groups"]:
            cov["resolved"] = False
            cov["note"] = ((cov.get("note") or "") + f" {ident['ambiguous_groups']} label(s) occur in several viewports and the scroll distance between them is unknown: "
                           "the rows cannot be told apart reliably (they may be one row seen twice or different rows); every occurrence is kept as its own candidate").strip()
        pos = self.positional[state["id"]]
        for item in sorted(keep, key=lambda x: (x["n"], x["row"]["bounds"][1], x["row"]["bounds"][0])):
            n = item["n"]
            ref = {"c": cref, "n": n, "back": cov.get("back"), "fwd": cov.get("fwd")} if known_axis else None
            rows = [r for r in self._keys(item["vsnap"], item["vobs"], n, pos) if r["container"] == cref and r["bounds"] == item["row"]["bounds"]
                    and r["class"] == item["row"]["class"] and r["resource_id"] == item["row"]["resource_id"]]
            add(rows, ref)

    @staticmethod
    def _is_password(snap, el):
        return any(e["bounds"] == el["bounds"] and "password" in e["flags"] for e in snap["elements"])

    # ---- positioning and recovery -------------------------------------------------------------------------------------
    def _goto(self, ref, cur, state_id):
        cur, _, _ = self._rewind(ref["c"], ref["back"], cur, state_id)
        for _ in range(ref["n"]):
            obs, snap, moved, res = self._scroll(ref["c"], ref["fwd"], cur, "restore viewport", state_id)
            cur = (obs, snap)
            if not moved:
                break
        return cur

    # ---- recovery routes and their trace (shared with the agent-led mode) ---------------------------------------------
    def _rtrace(self, target, **kw):
        if len(self.recovery_log) < 800:
            self.recovery_log.append({"t": iso(), "target": target, **kw})

    def _state_of(self, snap):
        st = self.states.get(self._family(snap)[0])
        return st["id"] if st else None

    def _back_hop_ok(self, child, parent):
        """Is BACK from `child` trusted to land on `parent`? Not when a recorded BACK from the child led somewhere else, and not for a tab-like screen
        (the control that opened it is still on it, so navigation is global and BACK need not return to the parent). -> (ok, reason)."""
        for e in self.edges:
            if e.get("kind") == "back" and e["from"] == child["id"] and e["to"] != parent["id"]:
                return False, f"a recorded BACK from {child['id']} led to {e['to']}, not {parent['id']}"
        via = next((e for e in self.edges if e["to"] == child["id"] and e["from"] == parent["id"] and e.get("kind") == "tap"), None)
        if via is not None and any(t["key"] == via["key"] for t in self.tab.get(child["id"], [])):
            return False, f"the control that opened {child['id']} is still on it (a tab bar or similar), so BACK is not trusted to return to {parent['id']}"
        return True, None

    def _tap_step(self, frm, key, to_id, inferred=False):
        entry = next((e for e in self.tab.get(frm, []) if e["key"] == key), None)
        label = (entry or {}).get("label")
        return {"kind": "tap", "type": "tap", "from_state": frm, "key": key, "label": label, "ref": (entry or {}).get("ref"), "expect_state": to_id,
                "expect_family": self.by_id[to_id]["family"], "to_family": self.by_id[to_id]["family"], "inferred": inferred,
                "describe": f"tap {label!r} in {frm}" + (" (the same control is on this screen; assumed to be global navigation)" if inferred else "")}

    def _tap_route(self, cur, target_id):
        """Shortest route over RECORDED tap transitions from `cur` to the target (never typing). -> steps or None."""
        adj = {}
        for e in self.edges:
            if e.get("kind") != "tap" or e["to"] == e["from"]:
                continue
            entry = next((x for x in self.tab.get(e["from"], []) if x["key"] == e.get("key")), None)
            ref = (entry or {}).get("ref")
            if ref is not None and ref.get("offset") not in (None, [0, 0], (0, 0)):
                continue
            adj.setdefault(e["from"], []).append(e)
        prev, queue, seen = {}, [cur["id"]], {cur["id"]}
        while queue:
            x = queue.pop(0)
            if x == target_id:
                break
            for e in adj.get(x, []):
                if e["to"] not in seen:
                    seen.add(e["to"]); prev[e["to"]] = e; queue.append(e["to"])
        if target_id not in prev:
            return None
        route, x = [], target_id
        while x != cur["id"]:
            e = prev[x]
            route.append(e); x = e["from"]
        return [self._tap_step(e["from"], e["key"], e["to"]) for e in reversed(route)]

    def _inferred_control(self, cur, target):
        """The control that last opened the destination, when the same control (same stable key) is on the current screen: one inferred step, verified when run."""
        path = target.get("path") or []
        if not path or path[-1].get("type", "tap") != "tap":
            return None
        last = path[-1]
        ref = last.get("ref")
        if ref is not None and ref.get("offset") not in (None, [0, 0], (0, 0)) and "offset" in ref:
            return None
        here = next((e for e in self.tab.get(cur["id"], []) if e["key"] == last["key"] and e["status"] not in ("skipped", "blocked") and e["type"] == "tap"), None)
        if here is None:
            return None
        return self._tap_step(cur["id"], last["key"], target["id"], inferred=True)

    def _back_chain_trusted(self, cur, target):
        """Walk the recorded parents from `cur` towards the target; -> (trusted, reason). Untrusted when a hop is tab-like or contradicted, or no chain reaches the target or the root."""
        s, why_not = cur, None
        while s["parent"] is not None and s["depth"] > 0 and s["id"] != target["id"]:
            p = self.by_id.get(s["parent"])
            if p is None:
                break
            ok, why = self._back_hop_ok(s, p)
            if not ok:
                why_not = why_not or why
            s = p
        reached = s["id"] == target["id"] or (self.order and s["id"] == self.order[0])
        return (why_not is None and bool(reached)), (why_not or ("no recorded BACK chain reaches the destination" if not reached else None))

    def _route_recovery(self, state, cur, fam, info):
        """When BACK is not trusted from the current known screen, return to `state` along a verified recorded tap route (or one inferred global control). -> (cur, info) or None."""
        here = self.states.get(fam)
        if here is None or here["id"] == state["id"]:
            return None
        trusted, why = self._back_chain_trusted(here, state)
        if trusted:
            return None
        route = self._tap_route(here, state["id"])
        kind = "route"
        if not route:
            inf = self._inferred_control(here, state)
            route, kind = ([inf] if inf else None), "inferred"
        self._rtrace(state["id"], event="route_planned", at=here["id"], back_untrusted=why, kind=kind if route else None,
                     steps=[(x["from_state"], x["label"], x["expect_state"]) for x in (route or [])])
        if not route:
            return None
        self.recovery["routes"] = self.recovery.get("routes", 0) + 1
        res, rinfo = self._follow(state, route, cur, {"method": f"tap-{kind}", "back_presses": info["back_presses"], "ok": False})
        self._rtrace(state["id"], event="route_result", ok=res is not None, reason=rinfo.get("reason"))
        return (res, rinfo) if res is not None else None

    def _restore(self, state):
        """-> ((obs, snap) or None, info). Records the recovery decision (Phase 16) when a recovery context is attached; the behaviour is the one of `_restore_core`."""
        got, info = self._restore_core(state)
        self._rdecide("position_lost", {"class": "restore_to_known_state"}, ["back", "activate_app", "replay_recorded_path", "stop"], info.get("method"),
                      "exploration restore (verified by screen family; no process kill, data clearing or reset)", "restored_verified" if info.get("ok") else "restore_failed",
                      state=state.get("id"), back_presses=info.get("back_presses"), scope="screen_only")
        return got, info

    def _restore_core(self, state):
        """-> ((obs, snap) or None, info). The UI is verified to be in the state's family (not content-equal)."""
        info = {"method": "none", "back_presses": 0, "ok": False}
        activated, direct_tried = False, False
        self.recovery["restores"] += 1
        route_tried = False
        for it in range(self.max_back + 1):
            obs, snap = self._look()
            fam, dec, _ = self._resolve(snap)
            self._rtrace(state["id"], event="look", it=it, screen=self._state_of(snap), window=snap["window"]["kind"], keyboard=snap["keyboard"]["state"])
            if fam == state["family"]:
                info["ok"] = True
                return (obs, snap), info
            if not route_tried and snap["window"]["kind"] != "other_package":
                route_tried = True
                got = self._route_recovery(state, (obs, snap), fam, info)
                if got is not None:
                    return got
            k = self._ancestor_index(state, fam)
            if k is not None and not direct_tried and snap["window"]["kind"] != "other_package":
                # the UI is at a screen on the recorded path to the target: continue the recorded path from here instead of pressing BACK
                # (pressing BACK from an ancestor would only leave the app); uses recorded graph data only
                direct_tried = True
                self.recovery["direct"] = self.recovery.get("direct", 0) + 1
                res, dinfo = self._follow(state, state["path"][k:], (obs, snap), {"method": "path-from-ancestor", "back_presses": 0, "ok": False})
                if res is not None:
                    dinfo["back_presses"] = info["back_presses"]
                    return res, dinfo
            if snap["window"]["kind"] == "other_package":
                self.recovery["app_exits"] += 1                    # BACK (or a window of another app) took the UI out of the target app
                if not activated:
                    if snap["window"].get("package") in self.permission_packages:
                        self._note_blocked(state, snap, "restore")
                    self.engine.activate(self.package)
                    self.recovery["activations"] += 1
                    activated = True
                    info["method"] = "back+activate"
                    continue
            self._rtrace(state["id"], event="back", it=it, from_screen=self._state_of(snap))
            self.engine.back()
            self.recovery["back_presses"] += 1
            info["back_presses"] += 1
            info["method"] = info["method"] if info["method"] != "none" else "back"
        obs, snap = self._look()
        if self._resolve(snap)[0] == state["family"]:
            info["ok"] = True
            return (obs, snap), info
        self._rtrace(state["id"], event="replay_from", screen=self._state_of(snap), window=snap["window"]["kind"])
        return self._replay(state, info)

    def _ancestor_index(self, state, fam):
        """Index k such that `fam` is the screen reached after the first k recorded steps of the path to `state` (0 = the root), else None."""
        if not self.order:
            return None
        path = state["path"]
        if fam == self.by_id[self.order[0]]["family"] and path:
            return 0
        for i, st in enumerate(path):
            if st.get("to_family") == fam and i + 1 < len(path):
                return i + 1
        return None

    def _replay(self, state, info):
        """Last resort and the resume path: return to the root family, then replay the recorded navigation path. Every step is verified; a step that
        cannot be replayed safely (typing) or whose result differs stops the replay. Nothing consequential is replayed blindly."""
        info["method"] = "replay"
        self.recovery["replays"] += 1
        root = self.by_id[self.order[0]]
        cur = None
        for i in range(state["depth"] + 3):
            obs, snap = self._look()
            self._rtrace(state["id"], event="replay_look", i=i, screen=self._state_of(snap), window=snap["window"]["kind"])
            if self._resolve(snap)[0] == root["family"]:
                cur = (obs, snap)
                break
            if snap["window"]["kind"] == "other_package":
                self.recovery["app_exits"] += 1
                self.recovery["activations"] += 1
                self.engine.activate(self.package)
            else:
                self.engine.back()
                self.recovery["back_presses"] += 1
            info["back_presses"] += 1
        if cur is None:
            info["reason"] = "the root screen could not be reached"
            return None, info
        return self._follow(state, state["path"], cur, info)

    def _follow(self, state, steps, cur, info):
        """Replay recorded navigation steps from the current (verified) position; every step is checked against the recorded family."""
        for step in steps:
            if step.get("type", "tap") != "tap":
                info["reason"] = f"the path contains a {step.get('type')} step that is not replayed"
                return None, info
            if step.get("ref"):
                cur = self._goto(step["ref"], cur, state["id"])
            cands = self._keys(cur[1], cur[0], (step.get("ref") or {}).get("n", 0), self.positional.get(step.get("from_state"), frozenset()))
            el = next((e for e in cands if e["key"] == step["key"]), None)
            if el is None:
                self._rtrace(state["id"], event="step_control_missing", frm=step.get("from_state"), key=step["key"][:12], screen=self._state_of(cur[1]))
                info["reason"] = "a path step's control was not found"
                return None, info
            self.engine.tap(el)
            cur = self._look()
            got = self._resolve(cur[1])[0]
            self._rtrace(state["id"], event="step", frm=step.get("from_state"), key=step["key"][:12], ok=got == step["to_family"], arrived=self._state_of(cur[1]), window=cur[1]["window"]["kind"])
            if got != step["to_family"]:
                info["reason"] = "a path step led to a different screen than recorded"
                return None, info
        ok = self._resolve(cur[1])[0] == state["family"]
        info["ok"] = ok
        return (cur if ok else None), info

    def _note_blocked(self, state, snap, where, action=None):
        w = snap["window"]
        entry = {"state": state["id"], "where": where, "window_package": w.get("package"), "permission_dialog": w.get("package") in self.permission_packages,
                 "action": action, "t": iso()}
        if not self.blocked or {k: self.blocked[-1].get(k) for k in ("state", "where", "window_package", "action")} != {k: entry[k] for k in ("state", "where", "window_package", "action")}:
            self.blocked.append(entry)

    # ---- states -------------------------------------------------------------------------------------------------------
    def _new_state(self, obs, snap, fam, decision, detail, depth, parent, via, path):
        sid = f"S{len(self.order) + 1:04d}"
        cid = obs.get("capture")
        st = {"schema": "me.state/2", "id": sid, "family": fam, "fingerprint": fam, "dfs_identity": {"scheme": "family/1", "key": fam},
              "package": self.package, "activity": obs.get("activity"), "depth": depth, "parent": parent, "via_action": via,
              "path": path, "elements": obs["elements"], "captures": [cid] if cid else [], "fingerprints": snap["fingerprints"],
              "window": snap["window"], "keyboard": snap["keyboard"], "decision": decision, "uncertain_with": (detail or {}).get("unknown_with") or [],
              "screenshot": self._save_screenshot(f"screenshots/{sid}.png"), "hierarchy": None, "coverage": [], "variants": None, "dialog": None, "status": "open"}
        self.run.write_bytes(f"hierarchy/{sid}.xml", obs["hierarchy_xml"].encode())
        st["hierarchy"] = f"hierarchy/{sid}.xml"
        _, labs = self._family(snap)
        self.fams[fam] = {"state": sid, "rep": snap, "labs": labs, "rep_digest": snap["fingerprints"]["content_outside"], "uncertain": st["uncertain_with"],
                          "variants": {"digests": {snap["fingerprints"]["content_outside"]}, "observations": 1, "approximate": False, "first": None, "last": None,
                                       "sample": [], "seen_changes": 0, "rng": random.Random(fam)}}
        if st["uncertain_with"]:
            self.uncertain.append({"state": sid, "unknown_with": st["uncertain_with"]})
        self.states[fam], self.by_id[sid] = st, st
        self.order.append(sid)
        self.tab[sid] = []
        self.max_depth_seen = max(self.max_depth_seen, depth)
        self.trace.append({"event": "discover", "state": sid, "depth": depth, "family": fam})
        self._write_state(st)
        return st

    def _write_state(self, st):
        st["variants"] = self._variant_summary(self.fams[st["family"]])
        st["actions"] = self.tab.get(st["id"], [])
        tab = st["actions"]
        pending = [e for e in tab if e["status"] == "pending"]
        active = [e for e in tab if e["type"] != "back" and e["status"] in ("pending", "done", "failed", "in_flight", "unknown_delivery")]
        if st.get("dialog") and not st["dialog"]["supported"]:
            st["status"] = "blocked_dialog"
        elif st.get("discovered") and not active:
            st["status"] = "dead_end"
        else:
            st["status"] = "open" if pending else "exhausted"
        self.run.write_json(f"states/{st['id']}.json", {k: v for k, v in st.items() if k != "path"} | {"path": st["path"]})

    def _attach(self, state, cid):
        if cid and cid not in state["captures"]:
            state["captures"].append(cid)

    # ---- memory ---------------------------------------------------------------------------------------------------------
    def _frontier(self):
        out = []
        for sid in self.order:
            for e in self.tab.get(sid, []):
                if e["status"] in ("pending", "in_flight", "unknown_delivery", "blocked"):
                    out.append({"state": sid, "action": e["key"], "type": e["type"], "label": e["label"], "status": e["status"], "reason": e.get("reason")})
        return out

    def _persist(self, final=False):
        """Atomically write the whole exploration memory (me.memory/1): states with their action tables, stack, edges, counters, frontier."""
        states = {}
        for sid in self.order:
            st = self.by_id[sid]
            states[sid] = {"id": sid, "family": st["family"], "depth": st["depth"], "parent": st["parent"], "via_action": st["via_action"], "path": st["path"],
                           "status": st.get("status"), "hierarchy": st["hierarchy"], "screenshot": st["screenshot"], "activity": st["activity"],
                           "keyboard": st["keyboard"], "window": st["window"], "actions": self.tab.get(sid, []), "coverage": st["coverage"], "dialog": st.get("dialog"),
                           "positional_labels": sorted(list(x) for x in self.positional.get(sid, []))}
        self.run.write_json("memory.json", {
            "schema": "me.memory/1", "run_id": self.run.run_id, "package": self.package, "updated": iso(), "final": final, "order": list(self.order),
            "stack": [fr["state"]["id"] for fr in self._frames_ref] or (list((self._resume or {}).get("memory", {}).get("stack", [])) if self._resume and not self._resume.get("started") else []), "states": states, "edges": self.edges, "outcomes": self.outcomes,
            "counters": {"actions_attempted": self.n_actions, "backtracks": self.backtracks, "restores": self.restores, "retries": self.retry_total,
                         "scroll_gestures": self.n_gestures}, "frontier": self._frontier(), "termination": self.termination,
            "unresolved_coverage": self._unresolved(), "blocked_frontiers": self.blocked, "inputs": self.inputs,
            "recovery_log": self.recovery_log[-200:], "resumed_from": (self._resume or {}).get("from")})

    def resume_from(self, prev_run_dir):
        """Prepare a resumption from the memory of an interrupted or failed `family` run. The memory is loaded; the device is NOT touched here.
        explore() then validates the current device/app state and restores the navigation context before continuing."""
        p = os.path.join(prev_run_dir, "memory.json")
        try:
            with open(p, encoding="utf-8") as fh:
                m = json.load(fh)
        except (OSError, ValueError) as e:
            raise EngineError(f"cannot read {p}: {e}")
        if m.get("schema") != "me.memory/1" or m.get("package") != self.package:
            raise EngineError("memory.json is not a me.memory/1 record of this package")
        self._resume = {"from": os.path.basename(prev_run_dir.rstrip("/")), "dir": prev_run_dir, "memory": m, "status": "prepared"}
        return m

    def _load_memory(self):
        m, prev = self._resume["memory"], self._resume["dir"]
        for sid in m["order"]:
            ms = m["states"][sid]
            hp = os.path.join(prev, ms["hierarchy"]) if ms.get("hierarchy") else None
            xml = open(hp, encoding="utf-8").read() if hp and os.path.exists(hp) else None
            if xml is None:
                raise EngineError(f"evidence of {sid} is missing in the previous run; resumption is not safe")
            src = (ms.get("keyboard") or {}).get("sources") or {}
            rep = S.snapshot(xml, self.package, ms.get("activity"), src.get("engine_query"), None, src.get("independent_check"))
            key, labs = self._family(rep)
            fam = ms["family"]
            if key != fam:
                self._resume.setdefault("family_rebuilt_differs", []).append(sid)
            if hp:
                self.run.write_bytes(f"hierarchy/{sid}.xml", xml.encode())
                sp = os.path.join(prev, ms["screenshot"]) if ms.get("screenshot") else None
                if sp and os.path.exists(sp):
                    shutil.copyfile(sp, self.run.p(f"screenshots/{sid}.png"))
            st = {"schema": "me.state/2", "id": sid, "family": fam, "fingerprint": fam, "dfs_identity": {"scheme": "family/1", "key": fam}, "package": self.package,
                  "activity": ms.get("activity"), "depth": ms["depth"], "parent": ms["parent"], "via_action": ms["via_action"], "path": ms["path"], "elements": [],
                  "captures": [], "fingerprints": rep["fingerprints"], "window": ms["window"], "keyboard": ms["keyboard"], "decision": "resumed",
                  "uncertain_with": [], "screenshot": f"screenshots/{sid}.png", "hierarchy": f"hierarchy/{sid}.xml", "coverage": ms.get("coverage") or [],
                  "variants": None, "dialog": ms.get("dialog"), "status": ms.get("status"), "carried_over_from": self._resume["from"]}
            self.fams[fam] = {"state": sid, "rep": rep, "labs": labs, "rep_digest": rep["fingerprints"]["content_outside"], "uncertain": [],
                              "variants": {"digests": {rep["fingerprints"]["content_outside"]}, "observations": 0, "approximate": False, "first": None, "last": None,
                                           "sample": [], "seen_changes": 0, "rng": random.Random(fam)}}
            self.states[fam], self.by_id[sid] = st, st
            self.order.append(sid)
            self.tab[sid] = ms["actions"]
            self.positional[sid] = {tuple(x) for x in ms.get("positional_labels", [])}
            for e in self.tab[sid]:
                if e["status"] == "in_flight":                # the tap may or may not have been delivered: never replayed
                    e["status"] = "unknown_delivery"
                    e["reason"] = "interrupted after the tap was sent; delivery unknown, not repeated"
            self.coverage.extend(ms.get("coverage") or [])
            self.max_depth_seen = max(self.max_depth_seen, ms["depth"])
        self.edges = [{**e, "action": f"prev:{e['action']}", "carried_over": True} for e in m.get("edges", [])]
        self.blocked = list(m.get("blocked_frontiers", []))
        self.inputs = list(m.get("inputs", []))
        return [self.by_id[sid] for sid in m["stack"] if sid in self.by_id]

    # ---- the DFS ------------------------------------------------------------------------------------------------------
    def explore(self):
        self._t0 = self._clock()
        try:
            cur = self._look(capture=True)
            if cur[1]["window"]["kind"] == "other_package":
                self.engine.activate(self.package)
                cur = self._look(capture=True)
                if cur[1]["window"]["kind"] == "other_package":
                    raise EngineError("target app is not in the foreground after activation")
            if self._resume:
                frames = self._start_resumed(cur)
            else:
                fam, dec, det = self._resolve(cur[1])
                root = self._new_state(cur[0], cur[1], fam, dec, det, 0, None, None, [])
                pend, cov = self._discover(root, cur)
                self._finish_discovery(root, cov)
                frames = [{"state": root, "acts": pend, "i": 0}]
                self.trace.append({"event": "descend", "state": root["id"], "depth": 0})
            self._frames_ref = frames
            self._persist()
            while frames:
                reason = self._budget_reason()
                if reason:
                    self._skip_remaining(frames, "skipped_budget", reason)
                    self.termination = {"reason": reason, "detail": f"budget {self.budget}"}
                    break
                fr = frames[-1]
                if fr["i"] >= len(fr["acts"]):
                    frames.pop()
                    self._write_state(fr["state"])
                    if not frames and self._resume:
                        frames.extend(self._resume_next_frames())
                    if frames:
                        res, rinfo = self._restore(frames[-1]["state"])
                        self.trace.append({"event": "backtrack", "state": frames[-1]["state"]["id"], "depth": len(frames) - 1, "restore": rinfo})
                        self.restores += 1
                        if res is None:
                            self._skip_remaining(frames, "skipped_unrestorable", "recovery_failed")
                            self.termination = {"reason": "recovery_failed", "detail": f"could not return to {frames[-1]['state']['id']}"}
                            break
                        self.backtracks += 1
                        self._pos = (frames[-1]["state"]["id"], None)
                    self._persist()
                    continue
                entry = fr["acts"][fr["i"]]
                fr["i"] += 1
                res = self._act(fr, entry, len(frames))
                self._persist()
                if isinstance(res, dict):
                    frames.append(res)
                    self.trace.append({"event": "descend", "state": res["state"]["id"], "depth": len(frames) - 1})
                elif res == "abort":
                    self._skip_remaining(frames, "skipped_unrestorable", "recovery_failed")
                    break
            else:
                if self._resume and any(e["status"] == "pending" for sid in self.order for e in self.tab.get(sid, [])):
                    raise _ResumeStop("resume_pending_unattempted", "the resumed run ended with eligible pending actions it did not attempt; the frontier is preserved")
                self.termination = {"reason": "completed", "detail": "eligible actions exhausted for the observed state graph; this is not complete application coverage"
                                    + ("; scroll coverage is unresolved for some containers" if self._unresolved() else "")}
            if self.termination["reason"] is None:
                self.termination = {"reason": "recovery_failed", "detail": "position could not be restored"}
        except _ResumeStop as e:
            self.termination = {"reason": e.reason, "detail": e.detail}
            self._say(f"resume stopped: {e.reason}: {e.detail}")
        except EngineError as e:
            self.termination = {"reason": "engine_failure", "detail": str(e)[:300]}
            self.run.add_error("engine_failure", e)
            self._say(f"engine failure: {e}")
        except BaseException as e:
            self.termination = {"reason": "interrupted", "detail": type(e).__name__}
            stage = (self._inflight or {}).get("stage")
            self._flush_inflight(f"interrupted ({type(e).__name__})")
            self._settle_inflight_entries(stage)
            self._write_traversal()
            self._persist(final=True)
            raise
        self._write_traversal()
        self._persist(final=True)
        return self.summary()

    def _settle_inflight_entries(self, stage):
        """After an interruption: what is known about the action that was in progress. A tap that was never sent is pending again; one that was sent
        has an unknown delivery and is never repeated automatically."""
        fl = self._inflight_entry
        if not fl:
            return
        if fl["status"] == "in_flight":
            sent = stage not in (None, "pre_tap")
            fl["status"] = "unknown_delivery" if sent else "pending"
            fl["reason"] = "interrupted after the tap was sent; delivery unknown, not repeated" if sent else "interrupted before the tap was sent"

    def _start_resumed(self, cur):
        """Validate the current device/app state and restore the navigation context of the frontier; never replays typing or unverified steps."""
        stack = self._load_memory()
        self._resume["started"] = True
        if not stack:                       # the previous run ended before it had a stack: rebuild one from the pending frontier it recorded
            stack = self._pending_chain()
        frames = []
        for st in stack:
            frames.append({"state": st, "acts": [e for e in self.tab[st["id"]] if e["status"] == "pending"], "i": 0})
        info = {"validated_root": False, "replayed": None}
        root = self.by_id[self.order[0]]
        fam = self._resolve(cur[1])[0]
        if fam != root["family"]:
            res, rinfo = self._restore(root)
            if res is None:
                self._resume["status"] = "context_mismatch"
                raise _ResumeStop("resume_context_mismatch", "the app is not at the recorded root screen and could not be returned to it; the pending frontier is preserved")
        info["validated_root"] = True
        target = stack[-1] if stack else root
        if target["id"] != root["id"]:
            res, rinfo = self._replay(target, {"method": "replay", "back_presses": 0, "ok": False})
            if res is None:
                self._resume["status"] = "context_unrestorable"
                raise _ResumeStop("resume_failed", f"could not restore the navigation context of {target['id']}: {rinfo.get('reason')}; pending frontier preserved")
            info["replayed"] = len(target["path"])
        self._resume.update(status="restored", **info)
        for sid in self.order:
            self._write_state(self.by_id[sid])
        return frames

    def _pending_chain(self):
        """The states from the root down to the first state that still has pending actions ([] when nothing is pending)."""
        for sid in self.order:
            if any(e["status"] == "pending" for e in self.tab.get(sid, [])):
                chain, st = [], self.by_id[sid]
                while st is not None:
                    chain.insert(0, st)
                    st = self.by_id.get(st["parent"]) if st["parent"] else None
                return chain
        return []

    def _resume_next_frames(self):
        """A resumed run must not end while eligible actions are still pending in states outside the saved stack."""
        frames = [{"state": st, "acts": [e for e in self.tab[st["id"]] if e["status"] == "pending"], "i": 0} for st in self._pending_chain()]
        seen = self._resume.setdefault("refilled", set())
        keys = {(f["state"]["id"], e["key"]) for f in frames for e in f["acts"]}
        if not keys or keys <= seen:         # nothing new to attempt: never loop on an entry that stays pending
            return []
        seen |= keys
        return frames

    def _finish_discovery(self, state, cov):
        state["coverage"] = cov
        state["discovered"] = True
        self.coverage.extend(cov)
        self._write_state(state)

    def _unresolved(self):
        return [c for c in self.coverage if not c.get("resolved", True)]

    def _skip_remaining(self, frames, outcome, reason):
        for fr in frames:
            for e in fr["acts"][fr["i"]:]:
                if e["el"]:
                    self._skip(fr["state"], e["el"], outcome, reason)
                e["reason"] = reason
            fr["i"] = len(fr["acts"])

    # ---- one action -----------------------------------------------------------------------------------------------------
    def _act(self, fr, entry, stack_depth):
        state = fr["state"]
        self.n_actions += 1
        aid = self._next_aid()
        entry["aid"] = aid
        el_rec = entry["el"] or {"key": entry["key"], "class": "", "resource_id": "", "text": entry["label"], "label": entry["label"], "desc": "", "bounds": None}
        rec = dict(id=aid, seq=self.n_actions, depth=state["depth"], element=self._el(el_rec), to=None, error=None, restore=None, stack_depth=stack_depth,
                   reason=None, action_key=entry["key"], viewport=entry["ref"], type=entry["type"], **{"from": state["id"]})
        if entry["type"] == "input":
            rec["input"] = {"rule": entry["input"]["rule"], "value": entry["input"]["value"], "field": entry["input"]["field"]}
        self._inflight = {"rec": rec, "stage": "pre_tap"}
        self._inflight_entry = entry
        after = {"cid": None}

        def finish(outcome, restore_needed, status="done", effect=None, **extra):
            info = None
            self._inflight = {"rec": rec, "stage": ("outcome", outcome, extra)}
            entry.update(status=status, outcome=outcome, effect=effect, reason=extra.get("reason") or extra.get("error"), to=extra.get("to"))
            self._transition(rec, state, after["cid"], outcome, extra.get("to"))
            if restore_needed:
                res, info = self._restore(state)
                self.restores += 1
                self._pos = (state["id"], None) if res is not None else None
            self._record_final(outcome=outcome, **{**rec, **extra, "restore": info})
            self._inflight_entry = None
            self._write_state(state)
            if restore_needed and self._pos is None:
                self._say(f"recovery failed returning to {state['id']} ({info})")
                self.termination = {"reason": "recovery_failed", "detail": f"could not return to {state['id']}: {info}"}
                return "abort"
            return "stay"

        # position: right family, right viewport, target verified before acting; positioning failures (nothing sent yet) are retried a bounded number of times
        el, cur = None, None
        for attempt in range(1 + self.max_retries):
            entry["attempts"] += 1
            try:
                cur = self._look()
                if self._resolve(cur[1])[0] != state["family"]:
                    res, info = self._restore(state)
                    self.restores += 1
                    if res is None:
                        if attempt < self.max_retries:
                            self.retry_total += 1
                            continue
                        return self._abort_unrestorable(rec, info, entry)
                    cur = res
                if entry["type"] == "back":
                    el = {"key": "back"}
                    break
                if entry["ref"]:
                    cur = self._goto(entry["ref"], cur, state["id"])
                els = self._keys(cur[1], cur[0], (entry["ref"] or {}).get("n", 0), self.positional.get(state["id"], frozenset()))
                el = next((e for e in els if e["key"] == entry["key"]), None)
            except EngineError as e:
                self._save_screenshot(f"errors/{aid}-failure.png")
                if attempt < self.max_retries:
                    self.retry_total += 1
                    continue
                return finish("failed", True, status="failed", error=str(e)[:300])
            if el is not None:
                break
            if attempt < self.max_retries:
                self.retry_total += 1
                self._say(f"{aid} target not found after restoring the viewport; retry {attempt + 1}")
        rec["attempts"] = entry["attempts"]
        if el is None:
            return finish("failed", True, status="failed", error="target element not found after restoring the viewport; not tapped", reason="viewport_verify_failed")
        try:
            entry["status"] = "in_flight"
            self._persist()
            self._inflight["stage"] = "tap_sent"
            rec["t_start"] = round(time.time(), 3)                      # gesture start and end (epoch seconds): action boundaries for network correlation; `t` stays the record time
            if entry["type"] == "back":
                self.engine.back()
            elif entry["type"] == "input":
                self.engine.input_text(el, entry["input"]["value"])
            else:
                self.engine.tap(el)
            rec["t_end"] = round(time.time(), 3)
            nobs, nsnap = self._look(capture=True)
            after["cid"] = nobs.get("capture")
            self._link_captures(rec, state, after["cid"])
            typed = None
            if entry["type"] == "input":
                typed = self._input_result(entry, nobs, nsnap, state)
                if nsnap["keyboard"]["state"] == "shown" and nsnap["window"]["kind"] != "other_package":
                    self.engine.back()                                  # hide the keyboard (nothing is submitted)
                    nobs, nsnap = self._look(capture=True)
                    after["cid"] = nobs.get("capture")
                    typed["keyboard_hidden_by_back"] = nsnap["keyboard"]["state"] != "shown"
        except EngineError as e:
            self._save_screenshot(f"errors/{aid}-failure.png")
            self._rdecide("action_failed", {"class": "delivery_unknown", "error": e.__class__.__name__}, ["resend", "record_and_continue", "stop"], "record_and_continue",
                          "delivery ledger: an action that may have been sent is never resent", "not_resent", action=aid)
            return finish("failed", True, status="unknown_delivery", error=str(e)[:300], reason="the action may or may not have been delivered; not repeated")
        fam, dec, det = self._resolve(nsnap)
        step = {"type": "input" if entry["type"] == "input" else "tap", "key": entry["key"], "ref": entry["ref"], "to_family": fam, "from_state": state["id"]}
        if nsnap["window"]["kind"] == "other_package":
            self._note_blocked(state, nsnap, "after_tap", aid)
            self._say(f"{aid} {state['id']} -> left app ({nsnap['window'].get('package')})")
            return finish("left_app", True, effect="left_app", reason=f"foreground became {nsnap['window'].get('package')}"
                          + (" (permission dialog; not operated)" if nsnap["window"].get("package") in self.permission_packages else ""))
        if dec == "qualified_merge":
            self.qualified_merges.append({"action": aid, **det})
        key3 = (state["family"], entry["key"], fam)
        self.edge_counts[key3] = self.edge_counts.get(key3, 0) + 1
        if self.edge_counts[key3] > 1:
            self.repeated.append({"action": aid, "from": state["id"], "key": entry["key"], "count": self.edge_counts[key3]})
        if entry["type"] == "input" and fam == state["family"]:
            local = S.classify(self.fams[fam]["rep"], nsnap)
            self._attach(state, after["cid"])
            self.inputs.append({"action": aid, "state": state["id"], **typed})
            self._pos = (state["id"], None)
            oc = "input_done" if typed["typed_ok"] else "input_unverified"
            self._say(f"{aid} {state['id']} -> typed into {typed['field'].get('label') or typed['field'].get('resource_id')} ({oc})")
            return finish(oc, False, effect="input", reason=f"typed {typed['value']!r}; observed field text {typed['observed_field_text']!r}", input_result=typed)
        if fam == state["family"]:
            local = S.classify(self.fams[fam]["rep"], nsnap)
            self._attach(state, after["cid"])
            self._pos = (state["id"], None)
            if entry["type"] == "back":
                return finish("no_change", False, effect="none", reason="BACK did not leave the screen (for example it closed the keyboard)")
            if local["differs_in"]:
                self._say(f"{aid} {state['id']} -> no navigation (local content effect)")
                return finish("no_change", False, effect="local_content", reason="local content effect: " + ",".join(local["differs_in"]))
            self.ineffective.append({"action": aid, "state": state["id"], "key": entry["key"], "label": entry["label"]})
            self._say(f"{aid} {state['id']} -> ineffective")
            return finish("no_change", False, effect="none", reason="ineffective: the screen did not change", ineffective=True)
        known = self.states.get(fam)
        if known is not None:
            self._attach(known, after["cid"])
            loop = any(f["state"]["id"] == known["id"] for f in self._frames_ref)
            self.edges.append({"from": state["id"], "action": aid, "to": known["id"], "outcome": "known_state", "decision": dec, "loop": loop, "count": self.edge_counts[key3],
                               "kind": entry["type"], "key": entry["key"]})
            self._say(f"{aid} {state['id']} -> known {known['id']}")
            return finish("known_state", True, effect="navigation", to=known["id"])
        new = self._new_state(nobs, nsnap, fam, dec, det, stack_depth, state["id"], aid, state["path"] + [step])
        self.edges.append({"from": state["id"], "action": aid, "to": new["id"], "outcome": "new_state", "decision": dec, "count": 1, "kind": entry["type"], "key": entry["key"]})
        self._say(f"{aid} {state['id']} -> new {new['id']} depth {new['depth']}")
        if self.budget["max_depth"] is not None and new["depth"] >= self.budget["max_depth"]:
            self.skipped.append({"state": new["id"], "element": None, "reason": "max_depth"})
            return finish("new_state", True, effect="navigation", to=new["id"], reason="max_depth reached; not explored further")
        entry.update(status="done", outcome="new_state", effect="navigation", to=new["id"])
        self._transition(rec, state, after["cid"], "new_state", new["id"])
        self._record_final(outcome="new_state", **{**rec, "to": new["id"]})      # the action line first, then the new state's own skip lines
        self._inflight_entry = None
        try:
            pend, cov = self._discover(new, (nobs, nsnap))
        except EngineError as e:
            pend, cov = [], [{"state": new["id"], "container": None, "stop": "failure", "resolved": False, "note": str(e)[:200]}]
        self._finish_discovery(new, cov)
        self._write_state(state)
        self._pos = (new["id"], None)
        return {"state": new, "acts": pend, "i": 0}

    def _input_result(self, entry, nobs, nsnap, state):
        """What the field shows after typing (observed), with its identity and the policy rule that allowed it."""
        el2 = next((e for e in self._keys(nsnap, nobs, (entry["ref"] or {}).get("n", 0), self.positional.get(state["id"], frozenset())) if e["key"] == entry["key"]), None)
        shown = (el2["text"] if el2 else None)
        value = entry["input"]["value"]
        return {"field": entry["input"]["field"], "rule": entry["input"]["rule"], "value": value, "observed_field_text": shown,
                "typed_ok": bool(shown) and value in shown, "keyboard": nsnap["keyboard"], "t": iso()}

    def _abort_unrestorable(self, rec, info, entry=None):
        if entry is not None:
            entry.update(status="failed", outcome="failed", reason="could not return to the state before the action")
        self._record_final(outcome="failed", **{**rec, "error": "could not return to the state before the action", "restore": info})
        self.termination = {"reason": "recovery_failed", "detail": f"could not return before {rec['id']}: {info}"}
        self._inflight_entry = None
        return "abort"

    # ---- output -------------------------------------------------------------------------------------------------------
    def summary(self):
        base = super().summary()
        un = self._unresolved()
        fr = self._frontier()
        base.update({"strategy": self.strategy, "families": len(self.fams), "scroll_gestures": self.n_gestures,
                     "containers_scanned": len(self.coverage), "unresolved_coverage": len(un), "coverage_complete": not un,
                     "blocked_frontiers": len(self.blocked), "qualified_merges": len(self.qualified_merges), "uncertain_families": len(self.uncertain),
                     "content_variants": sum(len(f["variants"]["digests"]) for f in self.fams.values()), "retries": self.retry_total,
                     "dead_ends": len(self.dead_ends), "ineffective_actions": len(self.ineffective), "repeated_transitions": len(self.repeated),
                     "inputs_typed": len(self.inputs), "pending_frontier": len([f for f in fr if f["status"] == "pending"]),
                     "frontier_needs_review": len([f for f in fr if f["status"] in ("in_flight", "unknown_delivery")]),
                     "exploration_complete": self._exploration_complete(), "result_class": self._result_class(), "eligible_traversal_finished": self._finished(),
                     "recovery": dict(self.recovery)})
        return base

    def _write_traversal(self):
        fam = {k: {"state": f["state"], "labels": f["labs"], "variants": self._variant_summary(f), "uncertain_with": f["uncertain"]} for k, f in self.fams.items()}
        for sid in self.order:
            self._write_state(self.by_id[sid])
        parallel = {}
        for e in self.edges:
            parallel.setdefault((e["from"], e["to"]), []).append(e["action"])
        self.run.write_json("traversal.json", {
            "schema": "me.traversal/2", "strategy": "dfs-family", "root": self.order[0] if self.order else None, "visit_order": list(self.order),
            "edges": self.edges, "trace": self.trace, "backtracks": self.backtracks, "restores": self.restores, "max_depth_seen": self.max_depth_seen,
            "skipped": self.skipped, "counts": self.summary(), "termination": self.termination, "budget": self.budget,
            "families": fam, "coverage": self.coverage, "unresolved_coverage": self._unresolved(), "blocked_frontiers": self.blocked,
            "qualified_merges": self.qualified_merges, "uncertain_families": self.uncertain, "dead_ends": self.dead_ends,
            "ineffective_actions": self.ineffective, "repeated_transitions": self.repeated, "retries": self.retry_total,
            "parallel_actions": {f"{a}->{b}": v for (a, b), v in parallel.items() if len(v) > 1}, "inputs": self.inputs,
            "frontier": self._frontier(), "resume": ({k: v for k, v in self._resume.items() if k not in ("memory", "dir", "refilled")} if self._resume else None),
            "settings": {"scroll": self.scroll_on, "scroll_stall_k": self.k, "variant_sample": self.sample_n, "variant_digest_limit": self.digest_limit,
                         "scroll_gesture_limit": self.gesture_limit, "max_retries": self.max_retries, "back_actions": self.back_actions,
                         "input_policy": self.input_policy.public() if self.input_policy else None,
                         "dialog_exceptions": [{"label": x["src"], "window_kinds": x["kinds"], "note": x.get("note")} for x in self.dialog_exceptions]},
            "completeness": "graph_exhausted" if self._exploration_complete() else "partial", "result_class": self._result_class(),
            "eligible_traversal_finished": self._finished(), "recovery": dict(self.recovery), "recovery_log": self.recovery_log,
            "engine_capabilities": getattr(self.engine, "capabilities", None),
            "note": "an exhausted graph is not complete application coverage"})

    def _frontier_open(self):
        return any(f["status"] in ("pending", "in_flight", "unknown_delivery") for f in self._frontier())

    def _finished(self):
        return (self.termination or {}).get("reason") == "completed"

    def _result_class(self):
        """The three report classes: `complete_no_unresolved` (traversal finished, nothing unresolved), `partial_unresolved_or_blocked` (the eligible traversal
        finished but coverage is unresolved, a frontier is blocked or an action needs review) and `incomplete_stopped` (the run stopped before finishing)."""
        if not self._finished():
            return "incomplete_stopped"
        return "complete_no_unresolved" if self._exploration_complete() else "partial_unresolved_or_blocked"

    def _exploration_complete(self):
        """False when anything is unresolved: scroll coverage, a blocked frontier (unsupported dialog, permission dialog) or pending/uncertain actions. Leaving for another app is recorded but is not a block."""
        blocking = [b for b in self.blocked if b.get("where") == "dialog" or b.get("permission_dialog")]      # an external app that was left is excluded scope, not a block
        return not (self._unresolved() or blocking or self._frontier_open())


class _ResumeStop(Exception):
    def __init__(self, reason, detail):
        super().__init__(reason)
        self.reason, self.detail = reason, detail
