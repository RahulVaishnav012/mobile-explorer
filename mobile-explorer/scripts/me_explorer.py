"""Minimal depth-first exploration core (Phase 1).

Engine-agnostic: depends only on `me_engine.UIEngine`. Tap actions only; the only key pressed is BACK; the only app
control is `activate` (bring the target to the foreground). No typing, install, uninstall, force-stop or data clearing.
Phase 3 state records are written through the optional `recorder` and never influence decisions; Phase 4 (hardened DFS) is NOT implemented here.
"""
import datetime, re, time
from me_engine import EngineError, fingerprint, element_key
from me_run import iso

DESTRUCTIVE = re.compile(r"\b(delete|remove|erase|wipe|reset|clear|factory|uninstall|log ?out|sign ?out)\b", re.I)
RISKY = re.compile(r"\b(submit|send|pay|purchase|buy|confirm|order|checkout|donate)\b", re.I)
DEFAULT_BUDGET = {"max_depth": None, "max_actions": None, "max_states": None, "max_seconds": None}


class Explorer:
    def __init__(self, engine, run, package, budget=None, allow_risky=False, deny_pattern=None, settle_s=1.0,
                 max_back=3, sleep=time.sleep, clock=time.monotonic, log=None, recorder=None):
        self.engine, self.run, self.package = engine, run, package
        self.recorder = recorder                                 # Phase 3 evidence writer (optional; never changes decisions)
        self.budget = {**DEFAULT_BUDGET, **(budget or {})}
        self.allow_risky = allow_risky
        self.deny = re.compile(deny_pattern, re.I) if deny_pattern else None
        self.settle_s, self.max_back, self._sleep, self._clock = settle_s, max_back, sleep, clock
        self._log = log or (lambda m: None)
        self.states, self.by_id, self.order = {}, {}, []       # fingerprint -> state; id -> state; discovery order
        self.edges, self.skipped, self.trace = [], [], []
        self.n_actions = 0                                       # tap attempts (budget unit)
        self._aid = 0                                            # sequential id over ALL action lines (attempted or skipped)
        self.backtracks = self.restores = self.max_depth_seen = 0
        self.outcomes = {}
        self.termination = {"reason": None, "detail": None}
        self._t0 = None
        self._flushed = 0                                        # 1 when an interruption cut an action short
        self._inflight = None                                    # the action started but not yet written: {"rec", "stage"}

    # ---- helpers ---------------------------------------------------------------------------------------------------
    def _rdecide(self, trigger, classification, options, chosen, authority, result, **refs):
        """Phase 16: record a recovery decision when a recovery context is attached (v1 and graph explorer alike); no-op otherwise."""
        rcv = getattr(self, "recovery_ctx", None)
        if rcv is not None:
            rcv.decisions.record(trigger, classification, options, chosen, authority, result, **refs)

    def _say(self, msg):
        self.run.log(msg)
        self._log(msg)

    def _observe(self, capture=False):
        if self.settle_s:
            self._sleep(self.settle_s)
        obs = self.engine.observe()
        if capture and self.recorder:
            obs["capture"] = self.recorder.capture(obs)
        return obs, fingerprint(obs["package"], obs.get("activity"), obs["elements"])

    def _save_screenshot(self, rel):
        try:
            self.run.write_bytes(rel, self.engine.screenshot())
            return rel
        except Exception as e:                                   # a missing screenshot must not abort exploration
            self._say(f"screenshot failed ({rel}): {type(e).__name__}: {e}")
            return None

    def _new_state(self, obs, fp, depth, parent, via, path):
        sid = f"S{len(self.order) + 1:04d}"
        st = {"id": sid, "fingerprint": fp, "package": obs["package"], "activity": obs.get("activity"), "depth": depth,
              "parent": parent, "via_action": via, "elements": obs["elements"], "path": path,
              "screenshot": self._save_screenshot(f"screenshots/{sid}.png"), "hierarchy": None}
        if obs.get("hierarchy_xml") is not None:
            self.run.write_bytes(f"hierarchy/{sid}.xml", obs["hierarchy_xml"].encode())
            st["hierarchy"] = f"hierarchy/{sid}.xml"
        if self.recorder and obs.get("capture"):
            snap = self.recorder.snaps[obs["capture"]]
            st.update({"schema": "me.state/2", "dfs_identity": fp, "captures": [obs["capture"]], "fingerprints": snap["fingerprints"],
                       "window": snap["window"], "keyboard": snap["keyboard"]})
        self.run.write_json(f"states/{sid}.json", {k: v for k, v in st.items() if k != "path"})
        self.states[fp], self.by_id[sid] = st, st
        self.order.append(sid)
        self.max_depth_seen = max(self.max_depth_seen, depth)
        self.trace.append({"event": "discover", "state": sid, "depth": depth})
        return st

    def _attach(self, state, cid):
        """A recapture of an existing state keeps its own evidence; the state lists it."""
        if self.recorder and cid and cid not in state.setdefault("captures", []):
            state["captures"].append(cid)
            self.run.write_json(f"states/{state['id']}.json", {k: v for k, v in state.items() if k != "path"})

    def _transition(self, rec, state, after_cid, outcome, to_state):
        if self.recorder:
            frm = state["captures"][-1] if state.get("captures") else None
            to_state = to_state or (state["id"] if outcome == "no_change" else None)
            tid = self.recorder.transition({"action_id": rec["id"], "type": "tap", "element": rec["element"],
                                            "from_state": state["id"], "to_state": to_state}, frm, after_cid, outcome)
            self.trace.append({"event": "transition", "id": tid, "action": rec["id"]})
            return tid

    def _link_captures(self, rec, state, after_cid):
        """Explicit before_capture_id and after_capture_id on a PERFORMED action, with a check that both captures belong to this run and device and bracket the action by their precise time, or an explicit
        uncertainty. In-memory records only: no file or APK is read here. The cost of the check is recorded on the action (recording_overhead_ms)."""
        t0 = time.perf_counter()
        rc = getattr(self.recorder, "records", {}) if self.recorder else {}
        before = (state.get("captures") or [None])[-1] if state else None
        rec["before_capture_id"], rec["after_capture_id"] = before, after_cid
        b, a = rc.get(before), rc.get(after_cid)
        chk = {"before_in_run": (b is not None) if before else None, "after_in_run": (a is not None) if after_cid else None}
        chk["device_match"] = (b.get("device") == a.get("device") and b.get("device") == getattr(self.recorder, "device", b.get("device"))) if (b and a) else None
        def ep(r):
            return r.get("ts_epoch") if isinstance(r.get("ts_epoch"), (int, float)) else None
        if b and a and ep(b) is not None and ep(a) is not None and isinstance(rec.get("t_start"), (int, float)) and isinstance(rec.get("t_end"), (int, float)):
            ok = ep(b) <= rec["t_start"] and ep(a) >= rec["t_end"]
            prev = getattr(self, "_prev_t_end", None)
            stale = prev is not None and ep(b) < prev
            chk["brackets"] = ("no: a capture time does not bracket the action time" if not ok else
                               ("uncertain: another action ended after the before-capture was taken (the screen may have changed since: restored or navigated), so the before-capture may not show the state this action started from" if stale else "yes"))
        else:
            chk["brackets"] = "uncertain: a capture or an action time is missing"
        if b and ep(b) is not None and isinstance(rec.get("t_start"), (int, float)):
            chk["before_capture_age_s"] = round(rec["t_start"] - ep(b), 2)          # ordering is not freshness: this is how old the before-capture was when the action started
        fresh = getattr(self, "_fresh_pre", None); self._fresh_pre = None
        if fresh and b is not None:
            fb = b.get("fingerprints") or {}
            same = (all(fb.get(k) == fresh["fingerprints"].get(k) for k in ("l1", "l2", "l3")) if fb else None)
            chk["pre_action_observation"] = {"t_epoch": fresh["t_epoch"], "age_of_before_capture_at_check_s": round(fresh["t_epoch"] - ep(b), 2) if ep(b) is not None else None, "family_equals_digest": fresh.get("family_equals_digest"),
                                             "fingerprints_equal_to_before_capture": same, "fingerprint_layers_compared": ["l1", "l2", "l3"], "fresh_fingerprints": fresh["fingerprints"], "fingerprint_scheme": fresh.get("fingerprint_scheme"), "retained_as_capture": False,
                                             "meaning": "the service re-observed the screen immediately before acting (in memory, not stored as a capture) and refused if the family or the target had changed; equal fingerprints say the before-capture had the same screen-model fingerprints at that moment; they are hashes of the screen structure and text model, not a value-by-value comparison, so they do not prove that every visible value was unchanged"}
        else:
            chk["pre_action_observation"] = None                                    # no immediate pre-action observation was recorded for this action
        rec["capture_check"] = chk
        if isinstance(rec.get("t_end"), (int, float)):
            self._prev_t_end = rec["t_end"]
        rec["recording_overhead_ms"] = round((time.perf_counter() - t0) * 1000, 3)

    def _record(self, **kw):
        kw.setdefault("t", iso())
        self.outcomes[kw["outcome"]] = self.outcomes.get(kw["outcome"], 0) + 1
        self.run.append_jsonl("actions/actions.jsonl", kw)
        return kw

    def _record_final(self, **kw):
        self._inflight = None
        return self._record(**kw)

    def _flush_inflight(self, why):
        """Interrupted while an action was in progress: write exactly what is known, never a made-up outcome."""
        fl, self._inflight = self._inflight, None
        if not fl:
            return
        self._flushed = 1
        stage, rec = fl["stage"], fl["rec"]
        if stage == "pre_tap":
            self._record(**{**rec, "outcome": "interrupted_before_tap", "reason": f"{why} before the tap was sent; nothing was delivered"})
        elif stage == "tap_sent":
            self._record(**{**rec, "outcome": "interrupted_unknown",
                            "reason": f"{why} after the tap was sent and before its outcome was observed; the tap may or may not have been delivered"})
        else:                                                    # the outcome was already observed; only the position restore was cut short
            _, outcome, extra = stage
            self._record(**{**rec, **extra, "outcome": outcome, "restore": None, "reason": f"{why} while restoring the position; the restore did not finish"})

    def _next_aid(self):
        self._aid += 1
        return f"A{self._aid:04d}"

    def _skip(self, state, el, outcome, reason):
        aid = self._next_aid()
        self._record(id=aid, seq=None, **{"from": state["id"]}, depth=state["depth"], element=self._el(el), outcome=outcome,
                     to=None, error=None, restore=None, stack_depth=None, reason=reason)
        self.skipped.append({"state": state["id"], "element": el.get("key"), "reason": outcome})

    @staticmethod
    def _el(el):
        return {k: el.get(k) for k in ("key", "class", "resource_id", "text", "label", "desc", "bounds")}

    def _candidates(self, state):
        """Fixed-order tap candidates of a state; everything not tapped is recorded with its reason."""
        seen, out = set(), []
        for el in state["elements"]:
            if el["key"] in seen:
                continue
            seen.add(el["key"])
            label = " ".join(str(el.get(k) or "") for k in ("text", "desc", "label")).strip()
            if el["editable"]:
                self._skip(state, el, "skipped_input", "text input is never used")
            elif not (el["clickable"] and el["enabled"]):
                continue
            elif DESTRUCTIVE.search(label) or (self.deny and self.deny.search(label)):
                self._skip(state, el, "skipped_destructive", "label matches the destructive/deny pattern")
            elif el.get("toggle"):
                self._skip(state, el, "skipped_state_change", "switch/checkbox/toggle (or a row holding one) changes a setting; Phase 1 never changes settings")
            elif RISKY.search(label) and not self.allow_risky:
                self._skip(state, el, "skipped_risky", "label suggests submit/send/spend; needs --allow-risky")
            else:
                out.append(el)
        return out

    def _budget_reason(self):
        b = self.budget
        if b["max_actions"] is not None and self.n_actions >= b["max_actions"]:
            return "budget_actions"
        if b["max_states"] is not None and len(self.order) >= b["max_states"]:
            return "budget_states"
        if b["max_seconds"] is not None and self._clock() - self._t0 >= b["max_seconds"]:
            return "budget_time"
        return None

    # ---- navigation / recovery ---------------------------------------------------------------------------------------
    def _restore(self, state):
        """Return (observation, info). Records the recovery decision (Phase 16); the behaviour is the one of `_restore_core`."""
        got, info = self._restore_core(state)
        self._rdecide("position_lost", {"class": "restore_to_known_state"}, ["back", "activate_app", "replay_recorded_path", "stop"], info.get("method"),
                      "exploration restore (verified by screen fingerprint; no process kill, data clearing or reset)", "restored_verified" if info.get("ok") else "restore_failed",
                      state=state.get("id"), back_presses=info.get("back_presses"), scope="screen_only")
        return got, info

    def _restore_core(self, state):
        """Return (observation, info) once the UI is verified to be at `state`; (None, info) if it cannot be restored."""
        info = {"method": "none", "back_presses": 0, "ok": False}
        activated = False
        for _ in range(self.max_back + 1):
            obs, fp = self._observe()
            if fp == state["fingerprint"]:
                info["ok"] = True
                return obs, info
            if obs["package"] != self.package and not activated:
                self.engine.activate(self.package)
                activated = True
                info["method"] = "back+activate"
                continue
            self.engine.back()
            info["back_presses"] += 1
            info["method"] = info["method"] if info["method"] != "none" else "back"
        obs, fp = self._observe()
        if fp == state["fingerprint"]:
            info["ok"] = True
            return obs, info
        return self._replay(state, info)

    def _replay(self, state, info):
        """Last resort: return to the root state with BACK/activate, then replay the recorded path (taps only)."""
        info["method"] = "replay"
        root = self.by_id[self.order[0]]
        for _ in range(state["depth"] + 3):
            obs, fp = self._observe()
            if fp == root["fingerprint"]:
                break
            if obs["package"] != self.package:
                self.engine.activate(self.package)
            else:
                self.engine.back()
            info["back_presses"] += 1
        else:
            obs, fp = self._observe()
            if fp != root["fingerprint"]:
                return None, info
        for step in state["path"]:
            el = next((e for e in obs["elements"] if e["key"] == step["key"]), None)
            if el is None:
                return None, info
            self.engine.tap(el)
            obs, fp = self._observe()
            if fp != step["to_fp"]:
                return None, info
        info["ok"] = obs is not None and fp == state["fingerprint"]
        return (obs if info["ok"] else None), info

    # ---- the DFS -------------------------------------------------------------------------------------------------------
    def explore(self):
        self._t0 = self._clock()
        try:
            obs, fp = self._observe(capture=True)
            if obs["package"] != self.package:
                self.engine.activate(self.package)
                obs, fp = self._observe(capture=True)
                if obs["package"] != self.package:
                    raise EngineError("target app is not in the foreground after activation")
            root = self._new_state(obs, fp, 0, None, None, [])
            frames = [{"state": root, "cands": self._candidates(root), "i": 0, "obs": obs}]
            self.trace.append({"event": "descend", "state": root["id"], "depth": 0})
            while frames:
                reason = self._budget_reason()
                if reason:
                    self._skip_remaining(frames, "skipped_budget", reason)
                    self.termination = {"reason": reason, "detail": f"budget {self.budget}"}
                    break
                fr = frames[-1]
                if fr["i"] >= len(fr["cands"]):                  # state exhausted: backtrack to the parent
                    frames.pop()
                    if frames:
                        nobs, rinfo = self._restore(frames[-1]["state"])
                        self.trace.append({"event": "backtrack", "state": frames[-1]["state"]["id"], "depth": len(frames) - 1, "restore": rinfo})
                        self.restores += 1
                        if nobs is None:
                            self._skip_remaining(frames, "skipped_unrestorable", "recovery_failed")
                            self.termination = {"reason": "recovery_failed", "detail": f"could not return to {frames[-1]['state']['id']}"}
                            break
                        self.backtracks += 1
                        frames[-1]["obs"] = nobs
                    continue
                cand = fr["cands"][fr["i"]]
                fr["i"] += 1
                res = self._act(fr, cand, len(frames))
                if isinstance(res, dict):                         # new state to descend into
                    frames.append(res)
                    self.trace.append({"event": "descend", "state": res["state"]["id"], "depth": len(frames) - 1})
                elif res == "abort":
                    self._skip_remaining(frames, "skipped_unrestorable", "recovery_failed")
                    break
            else:
                self.termination = {"reason": "completed", "detail": "eligible actions exhausted for the observed state graph; unsupported or policy-excluded areas may remain"}
            if self.termination["reason"] is None:               # loop ended through `abort`
                self.termination = {"reason": "recovery_failed", "detail": "position could not be restored"}
        except EngineError as e:
            self.termination = {"reason": "engine_failure", "detail": str(e)[:300]}
            self.run.add_error("engine_failure", e)
            self._say(f"engine failure: {e}")
        except BaseException as e:                                # SIGINT/SIGTERM (Cancelled, KeyboardInterrupt) etc.
            self.termination = {"reason": "interrupted", "detail": type(e).__name__}
            self._flush_inflight(f"interrupted ({type(e).__name__})")
            self._write_traversal()
            raise
        self._write_traversal()
        return self.summary()

    def _skip_remaining(self, frames, outcome, reason):
        for fr in frames:
            for el in fr["cands"][fr["i"]:]:
                self._skip(fr["state"], el, outcome, reason)
            fr["i"] = len(fr["cands"])

    def _act(self, fr, cand, stack_depth):
        """Try one tap from frame `fr`. Returns a new frame (descend), 'stay' (position verified) or 'abort'."""
        state = fr["state"]
        el = next((e for e in fr["obs"]["elements"] if e["key"] == cand["key"]), None)
        self.n_actions += 1
        aid = self._next_aid()
        rec = dict(id=aid, seq=self.n_actions, depth=state["depth"], element=self._el(cand), to=None, error=None, restore=None,
                   stack_depth=stack_depth, reason=None, **{"from": state["id"]})

        self._inflight = {"rec": rec, "stage": "pre_tap"}
        after_cid = None

        def finish(outcome, restore_needed, **extra):
            """Verify/restore the position first, then write the action line including the restore details."""
            info = None
            self._transition(rec, state, after_cid, outcome, extra.get("to"))
            self._inflight = {"rec": rec, "stage": ("outcome", outcome, extra)}
            if restore_needed:
                nobs, info = self._restore(state)
                self.restores += 1
                if nobs is not None:
                    fr["obs"] = nobs
            self._record_final(outcome=outcome, **{**rec, **extra, "restore": info})
            if restore_needed and nobs is None:
                self._say(f"recovery failed returning to {state['id']} ({info})")
                self.termination = {"reason": "recovery_failed", "detail": f"could not return to {state['id']}: {info}"}
                return "abort"
            return "stay"

        if el is None:
            return finish("failed", False, error="element not found after restore")
        try:
            self._inflight["stage"] = "tap_sent"
            self.engine.tap(el)
            nobs, nfp = self._observe(capture=True)
            after_cid = nobs.get("capture")
        except EngineError as e:
            self._save_screenshot(f"errors/{aid}-failure.png")
            self._rdecide("action_failed", {"class": "delivery_unknown_or_observation_failed", "error": e.__class__.__name__}, ["resend", "record_and_continue", "stop"], "record_and_continue",
                          "delivery ledger: an action that was sent is never resent", "not_resent", action=aid)
            return finish("failed", True, error=str(e)[:300])
        step = {"key": cand["key"], "to_fp": nfp}
        if nobs["package"] != self.package:
            self._say(f"{aid} {state['id']} -> left app ({nobs['package']})")
            return finish("left_app", True, reason=f"foreground became {nobs['package']}")
        if nfp == state["fingerprint"]:
            self._say(f"{aid} {state['id']} -> no change")
            self._attach(state, after_cid)
            fr["obs"] = nobs
            return finish("no_change", False)
        known = self.states.get(nfp)
        if known is not None:
            self.edges.append({"from": state["id"], "action": aid, "to": known["id"], "outcome": "known_state"})
            self._say(f"{aid} {state['id']} -> known {known['id']}")
            self._attach(known, after_cid)
            return finish("known_state", True, to=known["id"])
        new = self._new_state(nobs, nfp, stack_depth, state["id"], aid, state["path"] + [step])
        self.edges.append({"from": state["id"], "action": aid, "to": new["id"], "outcome": "new_state"})
        self._say(f"{aid} {state['id']} -> new {new['id']} depth {new['depth']}")
        if self.budget["max_depth"] is not None and new["depth"] >= self.budget["max_depth"]:
            self.skipped.append({"state": new["id"], "element": None, "reason": "max_depth"})
            return finish("new_state", True, to=new["id"], reason="max_depth reached; not explored further")
        self._transition(rec, state, after_cid, "new_state", new["id"])
        self._record_final(outcome="new_state", **{**rec, "to": new["id"]})
        return {"state": new, "cands": self._candidates(new), "i": 0, "obs": nobs}

    # ---- output ---------------------------------------------------------------------------------------------------------
    def summary(self):
        in_flight = self._flushed
        return {"states": len(self.order), "actions_attempted": self.n_actions, "actions_skipped": len(self.skipped_lines()),
                "actions_in_flight_at_interruption": in_flight, "outcomes": dict(self.outcomes),
                "backtracks": self.backtracks, "restores": self.restores, "max_depth_seen": self.max_depth_seen,
                "termination": self.termination}

    def skipped_lines(self):
        return [k for k in self.skipped if k["reason"] not in ("max_depth",)]

    def _write_traversal(self):
        self.run.write_json("traversal.json", {
            "schema": "me.traversal/1", "strategy": "dfs", "root": self.order[0] if self.order else None,
            "visit_order": list(self.order), "edges": self.edges, "trace": self.trace, "backtracks": self.backtracks,
            "restores": self.restores, "max_depth_seen": self.max_depth_seen, "skipped": self.skipped,
            "counts": self.summary(), "termination": self.termination, "budget": self.budget})
