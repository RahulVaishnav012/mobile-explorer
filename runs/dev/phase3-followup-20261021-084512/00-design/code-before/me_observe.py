"""Controlled observation steps (Phase 3): capture, scroll, tap, focus, back. A short, explicit script of steps run against one
engine with a Recorder. It is not exploration: nothing is chosen automatically, no text is typed, and every gesture is recorded.

Step grammar (see reference/state-discovery.md):
  capture | scroll-down[:N|:end] | scroll-up[:N] | tap:<label> | focus:<label> | back
"""
import re, time
from me_engine import EngineError
from me_explorer import DESTRUCTIVE, RISKY
import me_state as S

STEP_RE = re.compile(r"^(capture|back|scroll-(?:down|up)(?::(?:\d+|end))?|tap:.+|focus:.+)$")


def parse_steps(steps):
    bad = [s for s in steps if not STEP_RE.match(s)]
    if bad:
        raise ValueError(f"unknown step(s): {bad}")
    return list(steps)


def _label(e):
    return " ".join(str(e.get(k) or "") for k in ("text", "desc", "label")).strip()


def _find(elements, wanted):
    w = wanted.strip().lower()
    hits = [e for e in elements if w in (e.get("text", "").lower(), e.get("desc", "").lower(), e.get("label", "").lower(),
                                         e.get("resource_id", "").lower(), e.get("resource_id", "").lower().split("/")[-1])]
    return hits[0] if hits else None


def run_steps(engine, rec, package, steps, deny_pattern=None, allow_focus=False, settle_s=1.0, sleep=time.sleep, log=lambda m: None):
    """Run the steps; return {"steps": [...], "stopped": reason|None}. Stops at the first failed or refused step."""
    deny = re.compile(deny_pattern, re.I) if deny_pattern else None
    out, state = [], {"obs": None, "cid": None, "gi": 0, "focus_used": False}

    def look(note=None, gesture=None):
        if settle_s:
            sleep(settle_s)
        obs = engine.observe()
        cid = rec.capture(obs, state["gi"], gesture, note)
        state["obs"], state["cid"] = obs, cid
        return obs, cid

    def snap():
        return rec.snaps[state["cid"]]

    def transition(action, before, after, outcome):
        return rec.transition(action, before, after, outcome)

    look("initial observation")
    out.append({"step": "initial", "capture": state["cid"]})
    for step in steps:
        r = {"step": step}
        try:
            kind = step.split(":")[0]
            if step == "capture":
                look("explicit capture"); r["capture"] = state["cid"]
            elif kind in ("scroll-down", "scroll-up"):
                direction = "down" if kind == "scroll-down" else "up"
                arg = step.split(":")[1] if ":" in step else "1"
                cont = max(snap()["containers"], key=lambda c: (c["bounds"][2] - c["bounds"][0]) * (c["bounds"][3] - c["bounds"][1]), default=None)
                if cont is None:
                    r.update(status="unsupported", reason="no scroll container detected in the current capture; position stays unknown")
                    out.append(r); continue
                r["gestures"], n = [], 0
                while True:
                    before = state["cid"]
                    res = engine.scroll(cont, direction)
                    n += 1
                    state["gi"] += 1 if direction == "down" else -1
                    g = {"index": state["gi"], "container": cont["id"], "container_resource_id": cont["resource_id"], "direction": direction,
                         "percent": 0.6, "engine_result": res}
                    look(f"scroll {direction} gesture {n}", g)
                    tid = transition({"type": "scroll", **g}, before, state["cid"], "performed")
                    cmp_ = S.classify(rec.snaps[before], snap())
                    r["gestures"].append({"capture": state["cid"], "transition": tid, "class": cmp_["class"], "can_scroll_more": res.get("can_scroll_more")})
                    if arg == "end":
                        if res.get("can_scroll_more") is False or cmp_["class"] == "equivalent":
                            break
                    elif n >= int(arg):
                        break
            elif kind == "tap":
                el = _find(state["obs"]["elements"], step[4:])
                label = _label(el) if el else ""
                if el is None:
                    r.update(status="refused", reason="no element with that label in the current capture"); out.append(r); return {"steps": out, "stopped": "element_not_found"}
                why = ("text input is never used" if el["editable"] else "state-changing control" if el.get("toggle") else
                       "destructive label" if DESTRUCTIVE.search(label) else "risky label" if RISKY.search(label) else
                       "matches the deny pattern" if deny and deny.search(label) else
                       "not clickable or disabled" if not (el["clickable"] and el["enabled"]) else None)
                if why:
                    r.update(status="refused", reason=why); out.append(r); return {"steps": out, "stopped": "refused"}
                before = state["cid"]
                engine.tap(el)
                state["gi"] = 0
                look(f"after tap {label!r}")
                r.update(capture=state["cid"], transition=transition({"type": "tap", "element": {k: el.get(k) for k in ("key", "class", "resource_id", "text", "desc", "label", "bounds")}},
                                                                     before, state["cid"], "performed"))
            elif kind == "focus":
                el = _find(state["obs"]["elements"], step[6:])
                if not allow_focus or state["focus_used"] or el is None or not el["editable"]:
                    why = "focus is not allowed (--allow-focus)" if not allow_focus else "only one focus per run" if state["focus_used"] else \
                        "no such element" if el is None else "not a text input"
                    r.update(status="refused", reason=why); out.append(r); return {"steps": out, "stopped": "refused"}
                state["focus_used"] = True
                before = state["cid"]
                engine.tap(el)                                           # focus only: nothing is typed, submitted or changed
                look("after focusing a text field (nothing typed)")
                r.update(capture=state["cid"], keyboard=snap()["keyboard"], transition=transition(
                    {"type": "focus", "element": {k: el.get(k) for k in ("key", "class", "resource_id", "desc", "bounds")}}, before, state["cid"], "performed"))
            elif step == "back":
                before = state["cid"]
                engine.back()
                state["gi"] = 0
                look("after BACK")
                r.update(capture=state["cid"], transition=transition({"type": "back"}, before, state["cid"], "performed"))
            r["status"] = r.get("status", "ok")
        except EngineError as e:
            r.update(status="failed", error=str(e)[:300]); out.append(r)
            return {"steps": out, "stopped": "engine_failure"}
        out.append(r)
    return {"steps": out, "stopped": None}
