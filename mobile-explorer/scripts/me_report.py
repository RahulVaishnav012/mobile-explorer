"""Phase 5: evidence integrity and the basic exploration report. Everything here reads the files of a run directory only (no device, no host), so a report
can be rebuilt from the evidence alone, also for interrupted or failed runs. Standard library only.

Outputs of one run (all inside its own directory):
  report.md             plain-language report, the file to open first
  reports/report.json   the same facts for tools (me.report/1)
  integrity.json        sha256 of every evidence file, written last (me.integrity/1); `verify-run` re-checks it
"""
import glob, hashlib, json, os, time

SCHEMA_REPORT = "me.report/1"
SCHEMA_INTEGRITY = "me.integrity/1"
DONE_OUTCOMES = {"new_state", "known_state", "no_change", "input_done", "left_app"}
FAILED_OUTCOMES = {"failed"}
UNKNOWN_OUTCOMES = {"interrupted_unknown", "unknown_delivery", "in_flight"}
SKIP_WORDS = {"skipped_destructive": "held back by the safety policy (labels that look destructive or consequential)",
              "skipped_risky": "held back as risky", "skipped_input": "text fields not typed into (no input permission for them)",
              "skipped_dialog_unsupported": "belong to a dialog the explorer does not operate",
              "skipped_budget": "not tried because an explicit limit stopped the run", "skipped_unrestorable": "not tried because the explorer could not return to that screen",
              "skipped_state_change": "not tried because the screen changed", "skipped_out_of_scope": "outside the authorized scope"}
LAYOUT = [("report.md", "this report"), ("reports/report.json", "the same facts for tools"), ("integrity.json", "sha256 of every evidence file"),
          ("manifest.json", "run identity, device, settings, final status"), ("traversal.json", "visit order, edges, backtracks, coverage"),
          ("states/", "one record per screen found"), ("screenshots/", "one picture per screen (S0001.png ...)"), ("hierarchy/", "the UI tree of each screen"),
          ("captures/", "every observation with its own picture and tree"), ("transitions/", "one record per action taken"),
          ("actions/", "every action tried or skipped, scroll gestures"), ("logs/", "run log, runner events, device logs (device-logcat.txt)"),
          ("errors/", "failures and failure pictures"), ("network/", "network capture: flows, API inventory, correlation, HTTPS capability, proxy journal (sensitive: see the network section)"), ("device/", "device identity and platform inventory when collected")]


LANGUAGE_SCOPE = ("Language scope: English is the supported language. Safety wording, dialog judgement and workflow signals are written for English text; the language of the app's text is not verified, and Latin-script text is not assumed to be English.")


def _iso_to_epoch(s):
    try:
        return time.mktime(time.strptime(s, "%Y-%m-%dT%H:%M:%S%z")) if s and s[-5] in "+-" and ":" not in s[-5:] else None
    except ValueError:
        return None


def read_json(path):
    """(object, problem). Tolerates NUL padding left by an abrupt stop; a file that still cannot be read is reported, never skipped silently."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            raw = fh.read()
    except OSError as e:
        return None, f"{os.path.basename(path)}: {type(e).__name__}"
    try:
        return json.loads(raw.replace("\x00", "")), None
    except ValueError:
        return None, f"{os.path.relpath(path)}: not valid JSON (empty, truncated or damaged)"


def read_jsonl(path):
    rows, bad = [], 0
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.replace("\x00", "").strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    bad += 1
    except OSError:
        return [], 0
    return rows, bad


def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _evidence_files(run_dir):
    out = []
    for root, _, files in os.walk(run_dir):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, run_dir)
            if rel == "integrity.json" or f.endswith(".tmp") or os.path.islink(full) or not os.path.isfile(full):
                continue
            out.append(rel)
    return sorted(out)


# ---- integrity ------------------------------------------------------------------------------------------------------
def seal_files(directory, rels):
    """Seal ONLY the files this tool has just written (me.static-integrity/1: files_sha256). Other files in the directory stay unlisted, so nothing older is sealed as if its past were verified.
    An existing integrity record is never overwritten. The seal detects later change; it is not a signature and says nothing about the content's truth."""
    ip = os.path.join(directory, "integrity.json")
    if os.path.exists(ip):
        return {"sealed": False, "why": "an integrity record already exists in this directory and is not overwritten"}
    man = {}
    for rel in sorted(set(rels)):
        full = os.path.join(directory, rel)
        if rel != "integrity.json" and os.path.isfile(full):
            man[rel] = _sha256(full)
    with open(ip, "w") as fh:
        json.dump({"schema": "me.static-integrity/1", "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "files_sha256": man,
                   "purpose": "detect later change to the files this tool wrote; files not listed are not covered; not a signature"}, fh, indent=1)
    return {"sealed": True, "files": len(man)}


def build_integrity(run_dir, out_path=None):
    """Hash every evidence file of the run. Written last, so it covers the final manifest and the report."""
    files = []
    for rel in _evidence_files(run_dir):
        full = os.path.join(run_dir, rel)
        try:
            files.append({"path": rel, "bytes": os.path.getsize(full), "sha256": _sha256(full)})
        except OSError as e:
            files.append({"path": rel, "error": type(e).__name__})
    rec = {"schema": SCHEMA_INTEGRITY, "run_id": os.path.basename(os.path.abspath(run_dir)), "algorithm": "sha256",
           "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "purpose": "detect accidental modification; it is not a signature and does not prove who wrote the files",
           "files": files}
    tmp = (out_path or os.path.join(run_dir, "integrity.json")) + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, indent=1)
    os.replace(tmp, out_path or os.path.join(run_dir, "integrity.json"))
    return rec


def verify_run(run_dir):
    """Re-check a run against its integrity.json: changed, missing and unlisted files. Read-only."""
    rec, problem = read_json(os.path.join(run_dir, "integrity.json"))
    if rec is None or rec.get("schema") != SCHEMA_INTEGRITY:
        return {"ok": False, "verified": False, "reason": problem or "integrity.json is missing or not a me.integrity/1 record", "changed": [], "missing": [], "unlisted": []}
    listed = {f["path"]: f for f in rec.get("files", [])}
    changed, missing = [], []
    for rel, f in listed.items():
        full = os.path.join(run_dir, rel)
        if not os.path.isfile(full):
            missing.append(rel)
        elif "sha256" in f and _sha256(full) != f["sha256"]:
            changed.append(rel)
    unlisted = [r for r in _evidence_files(run_dir) if r not in listed]
    return {"ok": not (changed or missing), "verified": True, "files_checked": len(listed), "changed": changed, "missing": missing, "unlisted": unlisted,
            "note": "unlisted files were added after the run was sealed" if unlisted else None}


# ---- facts from the evidence ----------------------------------------------------------------------------------------
def _secret_fields(run_dir):
    """Identities (resource id, description) of fields that received an account value by reference: the report never prints what such a field shows."""
    out = set()
    p = os.path.join(run_dir, "actions", "actions.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                a = json.loads(line)
            except ValueError:
                continue
            inp = a.get("input") or {}
            if inp.get("secret"):
                f = inp.get("field") or {}
                out.add((f.get("resource_id") or "", f.get("desc") or ""))
    return out


def _field_label(e, secret_fields):
    if (e.get("class") or "").endswith("EditText") and ((e.get("resource_id") or "", e.get("desc") or "") in secret_fields):
        return f"<value of the field '{e.get('desc') or e.get('resource_id')}' not shown: an account value was typed>"
    return e.get("label") or e.get("text") or e.get("desc")


def _states(run_dir, problems):
    secret_fields = _secret_fields(run_dir)
    out = []
    for p in sorted(glob.glob(os.path.join(run_dir, "states", "S*.json"))):
        st, prob = read_json(p)
        if st is None:
            problems.append(prob)
            continue
        sid = st.get("id") or os.path.basename(p)[:-5]
        shot = st.get("screenshot")
        if not shot and os.path.isfile(os.path.join(run_dir, "screenshots", sid + ".png")):
            shot = f"screenshots/{sid}.png"
        labels = [_field_label(e, secret_fields) for e in st.get("elements", []) if e.get("clickable")][:6]
        out.append({"id": sid, "depth": st.get("depth"), "parent": st.get("parent"), "via_action": st.get("via_action"), "activity": st.get("activity"),
                    "window": (st.get("window") or {}).get("kind"), "screenshot": shot if shot and os.path.isfile(os.path.join(run_dir, shot)) else None,
                    "state_file": f"states/{sid}.json", "hierarchy": st.get("hierarchy") if st.get("hierarchy") and os.path.isfile(os.path.join(run_dir, st["hierarchy"])) else None,
                    "clickable_labels": [l for l in labels if l]})
    return out


def _actions(run_dir):
    rows, bad = read_jsonl(os.path.join(run_dir, "actions", "actions.jsonl"))
    attempted = [r for r in rows if r.get("seq") is not None]
    skipped = [r for r in rows if r.get("seq") is None]
    by = {}
    for r in rows:
        by[r.get("outcome")] = by.get(r.get("outcome"), 0) + 1
    failed = [r for r in attempted if r.get("outcome") in FAILED_OUTCOMES]
    unknown = [r for r in attempted if r.get("outcome") in UNKNOWN_OUTCOMES]
    done = [r for r in attempted if r.get("outcome") in DONE_OUTCOMES]
    def brief(r):
        e = r.get("element") or {}
        return {"id": r.get("id"), "from": r.get("from"), "label": e.get("label") or e.get("text") or e.get("desc"), "outcome": r.get("outcome"), "to": r.get("to"),
                "error": r.get("error"), "reason": r.get("reason"), "t": r.get("t")}
    skip_reasons = {}
    for r in skipped:
        skip_reasons[r.get("outcome")] = skip_reasons.get(r.get("outcome"), 0) + 1
    return {"lines": len(rows), "unreadable_lines": bad, "attempted": len(attempted), "completed": len(done), "failed": len(failed), "unknown_delivery": len(unknown),
            "skipped": len(skipped), "outcomes": by, "skipped_by_outcome": skip_reasons, "failed_list": [brief(r) for r in failed][:50],
            "unknown_list": [brief(r) for r in unknown][:50], "retries_recorded": sum(max(0, (r.get("attempts") or 1) - 1) for r in attempted)}


def _network_facts(run_dir):
    d = os.path.join(run_dir, "network")
    summ, _ = read_json(os.path.join(d, "capture-summary.json"))
    if not summ:
        return None
    inv, _ = read_json(os.path.join(d, "api-inventory.json"))
    cap, _ = read_json(os.path.join(d, "https-capability.json"))
    corr, _ = read_json(os.path.join(d, "correlation.json"))
    return {"summary": summ, "inventory": inv, "capability": cap, "correlation": corr, "guide": os.path.isfile(os.path.join(d, "https-setup-guide.md"))}


def collect_facts(run_dir, platform=None):
    run_dir = os.path.abspath(run_dir)
    problems = []
    man, prob = read_json(os.path.join(run_dir, "manifest.json"))
    if prob:
        problems.append(prob)
    man = man or {}
    trav, prob = read_json(os.path.join(run_dir, "traversal.json"))
    if prob and os.path.exists(os.path.join(run_dir, "traversal.json")):
        problems.append(prob)
    mem, prob = read_json(os.path.join(run_dir, "memory.json"))
    if prob and os.path.exists(os.path.join(run_dir, "memory.json")):
        problems.append(prob)
    plat, _ = read_json(os.path.join(run_dir, "device", "platform.json"))
    plat_src = "device/platform.json"
    if plat is None and platform:                           # an inventory collected by `platform` in its own run, attached on request
        pp = os.path.join(platform, "device", "platform.json") if os.path.isdir(platform) else platform
        plat, _ = read_json(pp)
        plat_src = pp
    dev, _ = read_json(os.path.join(run_dir, "device", "device.json"))
    src = trav or {}
    target = man.get("target") or {}
    device = man.get("device") or dev or {}
    props = device.get("props") or {}
    states = _states(run_dir, problems)
    acts = _actions(run_dir)
    counts = man.get("counts") or {}
    if not isinstance(counts, dict):
        counts = {}
    t0, t1 = _iso_to_epoch(man.get("started_at")), _iso_to_epoch(man.get("finished_at"))
    status = man.get("status") or "unknown (no readable manifest)"
    is_expl = man.get("engine") not in ("lifecycle", None) and bool(target.get("package"))
    term = (src.get("termination") or (mem or {}).get("termination") or counts.get("termination") or {})
    frontier = src.get("frontier") or (mem or {}).get("frontier") or []
    open_frontier = [f for f in frontier if f.get("status") in ("pending", "unknown_delivery", "in_flight", "blocked")]
    unresolved = src.get("unresolved_coverage") or (mem or {}).get("unresolved_coverage") or []
    blocked = src.get("blocked_frontiers") or (mem or {}).get("blocked_frontiers") or []
    rec = src.get("recovery") or {}
    errors = []
    for p in sorted(glob.glob(os.path.join(run_dir, "errors", "error-*.json"))):
        e, pr = read_json(p)
        errors.append({"file": os.path.relpath(p, run_dir), **({"code": e.get("code"), "message": e.get("message"), "t": e.get("t")} if e else {"unreadable": True})})
    for e in (man.get("errors") or []):
        if not any(x.get("code") == e.get("code") and x.get("t") == e.get("t") for x in errors):
            errors.append({"file": "manifest.json", "code": e.get("code"), "message": e.get("message"), "t": e.get("t")})
    logs = {os.path.basename(p): os.path.getsize(p) for p in sorted(glob.glob(os.path.join(run_dir, "logs", "*"))) if os.path.isfile(p)}
    device_run = bool(device.get("serial")) and man.get("engine") not in ("simulated", "lifecycle")
    frontier_by_status = {}
    for fr in open_frontier:
        frontier_by_status[fr.get("status")] = frontier_by_status.get(fr.get("status"), 0) + 1
    ident = {"package": target.get("package"), "launch_activity": target.get("activity"), "version_name": None, "version_code": None, "source": None}
    if plat:
        pi = plat.get("package_info") or {}
        ident.update(version_name=pi.get("version_name"), version_code=pi.get("version_code"), source=plat_src)
    limits = [LANGUAGE_SCOPE]
    note_complete = "A finished run does not mean the whole application was explored: only the controls this explorer could reach and was allowed to use were tried."
    limits.append(note_complete)
    if (term or {}).get("reason") not in (None, "completed", "agent_stop", "client_end", "interrupted", "engine_failure", "recovery_failed", "runner_error"):
        limits.append(f"The run was stopped by: {(term or {}).get('reason')}" + (f" ({(term or {}).get('detail')})" if (term or {}).get("detail") else "") + ". Eligible actions remain.")
    if status in ("interrupted", "failed") or (term or {}).get("reason") in ("interrupted", "engine_failure", "recovery_failed", "runner_error"):
        limits.append(f"The run did not finish normally ({(term or {}).get('reason') or status}); everything recorded before it stopped is kept.")
    if unresolved:
        limits.append(f"{len(unresolved)} scrolling area(s) could not be fully scanned: " + ", ".join(sorted({f"{u.get('state')} ({u.get('stop')})" for u in unresolved})) + ".")
    if blocked:
        limits.append(f"{len(blocked)} frontier(s) blocked by a dialog, permission prompt or similar.")
    if acts["unknown_delivery"]:
        limits.append(f"{acts['unknown_delivery']} action(s) were sent but their result is unknown (the run was cut); they were not repeated.")
    if open_frontier:
        limits.append(f"{len(open_frontier)} candidate action(s) were left open: " + ", ".join(sorted({f.get('status') for f in open_frontier})) + ".")
    if (man.get("exploration_settings") or {}).get("resume_from"):
        limits.append("This run continued an earlier run; the app's in-screen state (typed text, open forms) is not restored by a resume.")
    if is_expl and device_run and "device-logcat.txt" not in logs:
        limits.append("Device logs were not collected for this run (the log capture failed or the run ended before it; see logs/run.log).")
    se = man.get("sensitive_evidence") or {}
    if se.get("credentials_entered"):
        limits.append("Account values were typed by reference during this run (accounts: " + ", ".join(se.get("accounts") or ["unnamed"]) + "). The screens showed them where the app does not mask them, so the raw screenshots, hierarchy and state files of this run are sensitive: share a redacted `workflow export`, not this run.")
    if not plat:
        limits.append("No platform inventory is attached (package version, components); run `platform` to collect it.")
    if problems:
        limits.append("Some evidence files could not be read: " + "; ".join(problems[:5]) + ".")
    if acts["unreadable_lines"]:
        limits.append(f"{acts['unreadable_lines']} action line(s) were unreadable and are not counted.")
    for k, v in (src.get("engine_capabilities") or {}).items():
        if v in (False, "unsupported", "not_provided"):
            limits.append(f"The engine does not provide: {k}.")
    agent = None
    sm, _ = read_json(os.path.join(run_dir, "agent", "summary.json"))
    if sm is not None or os.path.isdir(os.path.join(run_dir, "agent")):
        dec, _bad = read_jsonl(os.path.join(run_dir, "agent", "decisions.jsonl"))
        agent = {"decisions": len(dec), "images_acknowledged": sum(1 for d in dec if d.get("image_ack") == "image_code"), "summary": sm}
    return {"schema": SCHEMA_REPORT, "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "run_id": man.get("run_id") or os.path.basename(run_dir),
            "run_dir": run_dir, "is_exploration": is_expl, "kind": man.get("command") or ("agent-led exploration" if agent else ("exploration" if is_expl else "other")),
            "mode": "agent-led" if agent else ("runtime-led depth-first search" if (src.get("strategy") or man.get("strategy")) else "unknown"), "engine": man.get("engine"), "status": status,
            "termination": term, "result_class": src.get("result_class"), "completeness": src.get("completeness"),
            "application": ident, "device": {"serial": device.get("serial"), "android_release": props.get("ro.build.version.release"), "sdk_level": props.get("ro.build.version.sdk"),
                                             "model": props.get("ro.product.model"), "abi": props.get("ro.product.cpu.abi"),
                                             "kind": (plat or {}).get("runtime_context", {}).get("device_kind")},
            "times": {"started_at": man.get("started_at"), "finished_at": man.get("finished_at"), "duration_s": round(t1 - t0) if t0 and t1 else None},
            "numbers": {"states_discovered": len(states) or counts.get("states"), "transitions_attempted": acts["attempted"], "transitions_completed": acts["completed"],
                        "failed": acts["failed"], "unknown_delivery": acts["unknown_delivery"], "skipped": acts["skipped"], "retries": (src.get("retries") if src.get("retries") is not None else counts.get("retries")),
                        "retries_recorded_on_actions": acts["retries_recorded"], "scroll_gestures": counts.get("scroll_gestures"), "containers_scanned": counts.get("containers_scanned")},
            "outcomes": acts["outcomes"], "skipped_by_outcome": acts["skipped_by_outcome"], "recovery": {k: rec.get(k) for k in ("restores", "back_presses", "replays", "app_exits", "activations", "routes", "direct") if k in rec},
            "coverage": {"graph": (src.get("completeness") or {}) if isinstance(src.get("completeness"), dict) else {"completeness": src.get("completeness")},
                         "unresolved": [{"state": u.get("state"), "stop": u.get("stop")} for u in unresolved], "open_frontier": len(open_frontier), "open_frontier_by_status": frontier_by_status,
                         "blocked": len(blocked), "containers_scanned": counts.get("containers_scanned"), "scroll_gestures": counts.get("scroll_gestures"),
                         "eligible_traversal_finished": src.get("eligible_traversal_finished")},
            "states": states, "failed_actions": acts["failed_list"], "unknown_actions": acts["unknown_list"], "errors": errors, "logs": logs,
            "limitations": limits, "agent": agent, "unreadable_evidence": problems, "network": _network_facts(run_dir),
            "platform_attached": bool(plat), "integrity": "integrity.json" if os.path.isfile(os.path.join(run_dir, "integrity.json")) else None}


# ---- the plain-language report --------------------------------------------------------------------------------------
def _v(x, none="not recorded"):
    return none if x is None or x == "" else str(x)


def _dur(s):
    if s is None:
        return "not recorded"
    return f"{s // 3600} h {s % 3600 // 60} min" if s >= 3600 else (f"{s // 60} min {s % 60} s" if s >= 60 else f"{s} s")


def render_network(nf, lk):
    """The network section: what was captured, the HTTPS capability, the observed endpoints, the correlation, and four separate completeness lines. Sensitive: bodies, if enabled, are redacted but not removed."""
    s, inv, cap, corr = nf["summary"], nf["inventory"] or {"endpoints": []}, nf["capability"] or {}, nf["correlation"] or {}
    c = s.get("counts", {})
    L = ["## Network", "", f"- Capture mode requested: {s.get('requested_mode')}; at the end: {s.get('active_mode_at_end')}. Exchanges seen by the proxy: {c.get('proxy_flows')}; decrypted HTTPS: {c.get('decrypted_https')}; plain HTTP: {c.get('plain_http')}; "
         f"TLS failures: {c.get('tls_failures')}; metadata-only connections: {c.get('metadata_only_connections')}.", ""]
    alt = s.get("capture_altered_application_behavior") or []
    if alt:
        L += ["- **Capture may have altered the application's behavior** in " + str(len(alt)) + " interval(s): " + "; ".join(f"{a.get('reason')} (restoration: {(s.get('proxy_restore') or {}).get('status')})" for a in alt) + ".", ""]
    sr = (s.get("state") or {}).get("setup_required") or []
    if sr:
        L += ["### Setup required", ""] + [f"- {n['id']}: {n['message']}" for n in sr] + ([f"- A device-specific setup guide is saved: [{lk('network/https-setup-guide.md')}]({lk('network/https-setup-guide.md')})."] if nf["guide"] else []) + [""]
    L += ["### HTTPS capability", "",
          f"- Proxy CA: {((cap.get('proxy_ca') or {}).get('subject'))}, SHA-256 {((cap.get('proxy_ca') or {}).get('sha256'))} ({(cap.get('proxy_ca') or {}).get('state')}).",
          f"- Device proxy: journal {((cap.get('device_proxy') or {}).get('journal'))}; device to proxy: {((cap.get('device_proxy') or {}).get('device_to_proxy') or {}).get('state')}.",
          f"- CA installed on the device (where observable): {(cap.get('device_ca') or {}).get('state')} ({(cap.get('device_ca') or {}).get('basis')}).",
          f"- Controlled HTTPS test: {(cap.get('controlled_https_test') or {}).get('state')}. Target application HTTPS capture: {(cap.get('target_app_https') or {}).get('state')}.",
          f"- Target trust of user CAs: {(cap.get('target_trust_assessment') or {}).get('user_ca_trust')} ({'; '.join((cap.get('target_trust_assessment') or {}).get('basis', []))}).",
          f"- Possible pinning or custom trust: {'TLS failures seen; they do not by themselves show pinning' if cap.get('possible_pinning_or_custom_trust') else 'no TLS failures recorded'}. Possible proxy bypass: {((cap.get('possible_proxy_bypass') or {}).get('direct_public_connections_seen')) or 'none seen'}.", ""]
    eps = inv.get("endpoints", [])
    ic = inv.get("counts") or {}
    L += [f"### Observed inventory entries ({len(eps)})", ""]
    if ic:
        L += [f"- {ic.get('observation_rows')} observation row(s) reconcile to {ic.get('exchanges')} exchange(s) ({ic.get('proxy_exchanges')} proxy, {ic.get('app_log_only')} app-log only; {ic.get('app_log_paired_with_a_proxy_exchange')} app-log row(s) corroborate a proxy exchange), {ic.get('distinct_resources')} distinct resource(s) and {len(eps)} entr(ies) (by class {ic.get('endpoint_entries_by_class')}). Entries are method + host + path patterns; they are not a count of business APIs.", ""]
    if eps:
        L += ["| Endpoint | Method | Host | Path | Requests | Statuses | Attribution |", "|---|---|---|---|---:|---|---|"]
        for e in eps[:100]:
            L.append(f"| {e['endpoint']} | {e['method']} | {e['host']} | `{e['path_pattern']}` | {e['request_count']} | {', '.join(f'{k} x{v}' for k, v in e['status_codes'].items())} | {', '.join(f'{k} {v}' for k, v in e['attribution'].items()) or 'not assessed'} |")
        if len(eps) > 100:
            L.append(f"| ... | {len(eps) - 100} more in `network/api-inventory.json` | | | | | |")
    else:
        L.append("No endpoint was observed in captured exchanges.")
    L += ["", "### Correlation with actions (inferred from timing; never a proven cause)", "", f"- Event classes: {corr.get('counts')}."]
    for a in (corr.get("actions") or [])[:60]:
        L.append(f"- {a['action']} \"{a.get('label') or ''}\" ({a['source_state']} -> {a['destination_state']}): " + (", ".join(f"{x['event']} [{x['class']}]" for x in a["links"]) or "no event observed in its interval"))
    L += ["", "### Completeness (reported separately)", ""] + [f"- {k.replace('_', ' ')}: {v}" for k, v in (s.get("completeness") or {}).items()]
    L += ["", "### Limits of the network evidence", ""] + [f"- {x}" for x in (s.get("limitations") or [])[:12]]
    b = s.get("bodies") or {}
    L += ["", f"Bodies: {(b.get('policy') or {}).get('enabled')}; outcomes {b.get('addon')}. Raw retention: {(s.get('raw_retention') or {}).get('note')}. The files under `network/` can contain sensitive data even after redaction; do not share them without review.", ""]
    fcs = s.get("full_capture") or {}
    if fcs.get("enabled"):
        L += ["### Full exchange capture (sensitive evidence kept apart)", "",
              f"- Complete exchanges: {fcs.get('exchanges')}; body states {fcs.get('body_states')}; largest body {fcs.get('largest_body')}; capture-incomplete: {fcs.get('capture_incomplete')} {fcs.get('incomplete_reasons') or ''}; open at shutdown: {fcs.get('open_at_shutdown')}.",
              f"- Meaning of complete: {fcs.get('meaning_of_complete')}.",
              f"- The unredacted exchanges are in a protected owner-only directory on the capture host (`{fcs.get('protected_dir_on_capture_host')}`, manifest SHA-256 {fcs.get('manifest_sha256')}). They are not copied into this report; the redacted records link to them by flow id.", ""]
    return L


def render_md(f, link_prefix=""):
    n, a, d, t = f["numbers"], f["application"], f["device"], f["times"]
    lk = lambda rel: f"{link_prefix}{rel}"
    L = [f"# Exploration report: {_v(a['package'], 'unknown application')}", "", f"Run `{f['run_id']}`. Result: **{f['status']}**"
         + (f" ({f['termination'].get('reason')})" if f.get("termination", {}).get("reason") not in (None, f["status"]) else "") + (f", class `{f['result_class']}`" if f.get("result_class") else "") + ".", ""]
    if not f["is_exploration"]:
        L += ["This directory is not an exploration run (it holds a lifecycle or other operation); the exploration figures below are empty.", ""]
    L += ["## In short", "",
          f"- {_v(n['states_discovered'], '0')} screen(s) found; {n['transitions_attempted']} action(s) tried, {n['transitions_completed']} completed, {n['failed']} failed"
          + (f", {n['unknown_delivery']} with an unknown result" if n["unknown_delivery"] else "") + f"; {n['skipped']} skipped (reasons under Coverage).",
          f"- Mode: {f['mode']}; engine: {_v(f['engine'])}. Took {_dur(t['duration_s'])}.",
          "- " + ("Coverage is partial: see the limits below." if f["coverage"]["unresolved"] or f["coverage"]["open_frontier"] or f["status"] != "completed" else "All actions the explorer was allowed to take were tried; this is not full coverage of the app."), "",
          "## Facts", "", "| | |", "|---|---|",
          f"| Application | {_v(a['package'])}, version {_v(a['version_name'])} ({_v(a['version_code'])}) |", f"| Launch activity | {_v(a['launch_activity'])} |",
          f"| Device | {_v(d['model'])}, Android {_v(d['android_release'])} (API {_v(d['sdk_level'])}), {_v(d['abi'])}, {_v(d['kind'], 'device type not recorded')}{(', ' + d['serial']) if d['serial'] else ''} |",
          f"| Started | {_v(t['started_at'])} |", f"| Ended | {_v(t['finished_at'], 'not recorded (the run did not close normally)')} |",
          f"| Failures / retries | {n['failed']} failed action(s); {_v(n['retries'], '0')} retry(ies) |",
          f"| Recovery | " + (", ".join(f"{k} {v}" for k, v in f["recovery"].items()) or "none recorded") + " |", ""]
    if not a["version_name"] and not a["version_code"]:
        L += ["The application version is not part of this run's evidence (`platform` records it).", ""]
    if f["states"]:
        L += ["## Screens found", "", "| Screen | Reached from | Via action | Evidence | Some clickable labels |", "|---|---|---|---|---|"]
        for s in f["states"][:200]:
            pic = f"[{os.path.basename(s['screenshot'])}]({lk(s['screenshot'])})" if s["screenshot"] else "none"
            rec = f"[record]({lk(s['state_file'])})" + (f", [tree]({lk(s['hierarchy'])})" if s["hierarchy"] else "")
            L.append(f"| {s['id']} | {_v(s['parent'], 'start')} | {_v(s['via_action'], '')} | {pic}; {rec} | {', '.join(s['clickable_labels'])} |")
        if len(f["states"]) > 200:
            L.append(f"| ... | {len(f['states']) - 200} more in `states/` | | | |")
        L.append("")
    if f["outcomes"]:
        L += ["## What the actions did", "", "| Outcome | Count |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in sorted(f["outcomes"].items(), key=lambda kv: -kv[1])] + [""]
    if f["failed_actions"] or f["unknown_actions"]:
        L += ["## Failed or unknown actions (kept as evidence)", ""]
        for r in f["failed_actions"] + f["unknown_actions"]:
            L.append(f"- {r['id']} on {r['from']} \"{_v(r['label'], 'unnamed control')}\": {r['outcome']}" + (f" ({r['error']})" if r.get("error") else "") + f" at {_v(r['t'])}")
        L.append("")
    cv = f["coverage"]
    L += ["## Coverage", "",
          f"- Graph: {_v((cv.get('graph') or {}).get('completeness') or f.get('completeness'), 'not recorded')}"
          + ("; eligible actions were left open." if cv["open_frontier"] else ("; the explorer exhausted the eligible actions of the screens it reached." if cv.get("eligible_traversal_finished") else ".")),
          f"- Scrolling areas scanned: {_v(cv.get('containers_scanned'), 'not recorded')}; scroll gestures: {_v(cv.get('scroll_gestures'), 'not recorded')}; areas not fully scanned: "
          + (", ".join(f"{u['state']} ({u['stop']})" for u in cv["unresolved"]) or "none") + ".",
          f"- Candidate actions left open: {cv['open_frontier']}" + (" (" + ", ".join(f"{k} {v}" for k, v in sorted(cv["open_frontier_by_status"].items())) + ")" if cv["open_frontier_by_status"] else "") + f"; blocked by a dialog or prompt: {cv['blocked']}."]
    for k, v in sorted(f["skipped_by_outcome"].items(), key=lambda kv: -kv[1]):
        L.append(f"- {v} candidate action(s) {SKIP_WORDS.get(k, k)}.")
    L += ["- This summarizes what this run reached; it is not a measure of how much of the application exists.", ""]
    if f.get("network"):
        L += render_network(f["network"], lk)
    L += ["## Limits of this result", ""] + [f"- {x}" for x in f["limitations"]] + [""]
    if f["errors"]:
        L += ["## Errors", ""] + [f"- {e.get('code') or 'unreadable'}: {_v(e.get('message'), '')} ({e['file']})" for e in f["errors"][:20]] + [""]
    if f["agent"]:
        L += ["## Agent-led details", "", f"{f['agent']['decisions']} recorded decision(s), {f['agent']['images_acknowledged']} made after reading the screen image. Details: `agent/decisions.jsonl`.", ""]
    if f["logs"]:
        L += ["## Device logs", "", "- " + ", ".join(f"[{k}]({lk('logs/' + k)}) ({v} bytes)" for k, v in f["logs"].items() if k.startswith("device-")) + ". Lines that mention the app or its processes, plus fatal and ANR lines; they may contain app data." if any(k.startswith("device-") for k in f["logs"]) else "- No device logs were collected for this run.", ""]
    L += ["## Where things are", ""] + [f"- `{p}`: {w}" for p, w in LAYOUT if p.endswith("/") and os.path.isdir(os.path.join(f["run_dir"], p.rstrip("/"))) or not p.endswith("/") and p != "report.md"] + [
          "", "## Check this report", "",
          "Rebuild it from the evidence: `me.py report --run <this directory> --out <new directory>`. Check that nothing changed since the run ended: `me.py verify-run --run <this directory>` "
          "(compares every file with `integrity.json`; it detects accidental changes, it does not prove who made them).", ""]
    return "\n".join(L)


def write_report(run_dir, out_dir=None, seal=True, platform=None):
    """Write report.md and reports/report.json. Inside the run (out_dir None) the run is then sealed with integrity.json; with --out nothing in the run changes."""
    f = collect_facts(run_dir, platform)
    inside = out_dir is None
    base = os.path.abspath(run_dir) if inside else os.path.abspath(out_dir)
    if not inside:
        os.makedirs(base, exist_ok=False)
    os.makedirs(os.path.join(base, "reports"), exist_ok=True)
    prefix = "" if inside else os.path.relpath(os.path.abspath(run_dir), base) + "/"        # a rebuilt report links to the evidence where it really is
    f["evidence_base"] = "." if inside else os.path.abspath(run_dir)
    for rel, data in (("reports/report.json", json.dumps(f, indent=1)), ("report.md", render_md(f, prefix))):
        tmp = os.path.join(base, rel + ".tmp")
        with open(tmp, "w") as fh:
            fh.write(data)
        os.replace(tmp, os.path.join(base, rel))
    if inside and seal:
        build_integrity(base)
    return {"report": os.path.join(base, "report.md"), "report_json": os.path.join(base, "reports", "report.json"),
            "integrity": os.path.join(base, "integrity.json") if inside and seal else None}


# ---- logs -----------------------------------------------------------------------------------------------------------
def filter_logcat(text, package, pids, max_lines=3000):
    """Lines of a logcat dump that mention the package or one of its processes, plus fatal/ANR lines, capped at the most recent `max_lines`."""
    keep = []
    pidtok = tuple(f" {p} " for p in pids)
    for line in text.splitlines():
        if package in line or any(tk in line[:60] for tk in pidtok) or "FATAL EXCEPTION" in line or "ANR in" in line:
            keep.append(line)
    return keep[-max_lines:], len(keep)
