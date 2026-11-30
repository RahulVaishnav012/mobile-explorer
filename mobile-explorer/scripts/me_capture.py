"""Writes Phase 3 evidence for a run: one capture (own screenshot + hierarchy + record) per observation and one transition
record per action. Used by the explorer and the controlled `observe` command; adds nothing to the exploration decisions."""
import time
import os
from me_engine import EngineError
from me_run import iso
import me_state as S


class Recorder:
    def __init__(self, run, engine, package, source):
        self.run, self.engine, self.package, self.source = run, engine, package, source
        for d in ("captures", "transitions"):
            os.makedirs(run.p(d), exist_ok=True)
        self.snaps, self.records, self.n_cap, self.n_tr = {}, {}, 0, 0
        try:
            self.device = {**engine.device_info(), "engine": engine.name}
        except Exception:
            self.device = {"engine": engine.name}

    def capture(self, obs, gesture_index=None, gesture=None, note=None, previous=None, snap=None):
        """Record one observation. Always writes its own evidence, even when it equals an earlier capture."""
        xml = obs.get("hierarchy_xml")
        if xml is None:
            raise EngineError("the engine returned no hierarchy; a capture needs one")
        if snap is None:
            try:
                wi = self.engine.window_info()
            except EngineError:
                wi = {}
            snap = S.snapshot(xml, self.package, obs.get("activity"), wi.get("keyboard"), gesture_index, wi.get("keyboard_check"))
        else:
            snap["gesture_index"] = gesture_index                  # history only; never part of a fingerprint
        self.n_cap += 1
        cid = f"C{self.n_cap:04d}"
        try:
            shot = S.evidence(self.run, f"captures/{cid}.png", self.engine.screenshot())
        except Exception as e:                                   # a missing screenshot is recorded, not hidden
            shot = {"path": None, "error": f"{type(e).__name__}: {e}"[:200]}
        hier = S.evidence(self.run, f"captures/{cid}.xml", xml.encode())
        rec = S.capture_record(cid, snap, iso(), self.source, self.device, shot, hier, gesture, note,
                               self.snaps.get(previous) if previous else None)
        rec["ts_epoch"] = round(time.time(), 3)                  # precise capture time (the iso ts has second resolution): lets a later reader bracket an action by its captures
        self.run.write_json(f"captures/{cid}.json", rec)
        self.snaps[cid], self.records[cid] = snap, rec
        return cid

    def transition(self, action, frm, to, outcome):
        self.n_tr += 1
        tid = f"T{self.n_tr:04d}"
        a, b = self.snaps.get(frm), self.snaps.get(to)
        cmp_ = S.classify(a, b) if a and b else None
        kind = S.transition_kind(a, b) if a and b else None
        rec = S.transition_record(tid, action, frm, to, outcome, iso(), cmp_, kind)
        self.run.write_json(f"transitions/{tid}.json", rec)
        return tid
