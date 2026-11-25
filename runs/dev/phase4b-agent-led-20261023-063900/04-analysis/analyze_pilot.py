"""Phase 4b pilot analysis (test-only): per-session metrics from the recorded traces. No model token usage is observable from these traces."""
import json, os, statistics, sys, datetime
sys.path.insert(0, "/home/kali/Desktop/Mobile Exploration/mobile-explorer/scripts")
import me_agent
P4B = sys.argv[1]
RUNS = [("fixture-1 (ended by link drop)", "me-20261023T063935-e5e0b00b"), ("fixture-2 (resumed)", "me-20261023T064300-f050c83d"),
        ("wdiodemoapp-1 (crashed on HTTP read)", "me-20261023T064608-28daa1ea"), ("wdiodemoapp-2 (resumed)", "me-20261023T065013-106a705d"),
        ("confirm-1 (old code, no action)", "me-20261023T065804-3e42a2f0"), ("confirm-2 (old typing lookup)", "me-20261023T065911-d7f4fcba"),
        ("confirm-3 (final code)", "me-20261023T070151-b8d29752")]
def jl(p): return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
def ts(s): return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z").timestamp()
out = []
for label, rid in RUNS:
    d = os.path.join(P4B, "runs", rid)
    req = jl(d + "/agent/requests.jsonl"); dec = jl(d + "/agent/decisions.jsonl"); calls = [c for c in jl(d + "/agent/device-calls.jsonl") if c.get("kind") != "link_recovery"]
    fin = [r for r in req if r.get("phase", "finished") == "finished"]
    acts = [r for r in fin if r["cmd"] == "act" and r["verdict"] == "performed"]
    looks = [r for r in fin if r["cmd"] == "look"]
    ms_act = [r["ms"] for r in acts if r.get("device_calls", 0) > 0]
    ms_look = [r["ms"] for r in looks]
    t0 = ts(req[0]["t"]) if req else None; t1 = ts(req[-1]["t"]) if req else None
    summ = json.load(open(d + "/agent/summary.json")) if os.path.exists(d + "/agent/summary.json") else None
    aud = me_agent.audit(d)
    views = len([f for f in os.listdir(d + "/views")]) if os.path.isdir(d + "/views") else 0
    gaps = []
    for a, b in zip(fin, fin[1:]):
        g = ts(b["t"]) - b["ms"] / 1000.0 - ts(a["t"])
        if g >= 0: gaps.append(g)
    kinds = {}
    for x in dec: kinds[(x["action"], x["verdict"])] = kinds.get((x["action"], x["verdict"]), 0) + 1
    out.append({"session": label, "run": rid, "requests": len(fin), "decisions": len(dec), "device_calls": len(calls), "views_written": views,
                "decision_kinds": {f"{a}:{v}": n for (a, v), n in sorted(kinds.items())},
                "act_with_device_ms_median": int(statistics.median(ms_act)) if ms_act else None, "act_with_device_ms_max": max(ms_act) if ms_act else None,
                "look_ms_median": int(statistics.median(ms_look)) if ms_look else None,
                "agent_turnaround_s_median": round(statistics.median(gaps), 1) if gaps else None, "agent_turnaround_s_max": round(max(gaps), 1) if gaps else None,
                "span_s": int(t1 - t0) if t0 else None, "ended": (summ or {}).get("termination", {}).get("reason") or "crash (no summary)",
                "result_class": (summ or {}).get("result_class"), "audit_ok": aud["ok"], "audit_problems": [p["kind"] for p in aud["problems"]], "incidents": [i["kind"] for i in aud["incidents"]],
                "image_acknowledged": aud["image_acknowledged"], "navigation_decisions": aud["navigation_decisions"]})
json.dump(out, open(P4B + "/04-analysis/pilot-metrics.json", "w"), indent=1)
for o in out: print(json.dumps(o))
