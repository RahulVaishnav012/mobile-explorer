"""Phase 13: an offline, read-only attack-surface analysis layer over a Phase 12 relationship model and the evidence it references. It performs no device,
host or network operation, never invokes a component, opens a link or reads a stored value, and never opens protected evidence. Output goes to a NEW directory.
Application-independent: no application, host or package name is built in; the only external parameter file holds generic sensitive-name patterns.

What it writes (JSON/JSONL; deterministic apart from build-info.json):
  surface-items.jsonl        OBSERVED SURFACE FACTS and INFERRED INDICATORS (an inventory: nothing here is a concern by itself)
  concern-hypotheses.jsonl   POTENTIAL-CONCERN HYPOTHESES (with preconditions marked supported / unsupported / unknown and a CONDITIONAL impact) and, only when an existing
                             authorized reproduction record is supplied, REPRODUCED BEHAVIOUR. Entries here are NOT proven security findings.
  coverage.json              what could not be assessed (rule S7); absence of evidence is never read as safe, unused or not vulnerable
  evidence.jsonl             one record per evidence file used: sha256, bytes, seal status
  report.md / report.json    readable and structured reports
  build-info.json           build time and the sha256 of every other file
Classification (four separate classes; the word 'confirmed' is not used for any of them and nothing is called a vulnerability):
  observed_fact        a declaration or measurement present in a source record (a declaration is NOT a verified behaviour)
  inferred_indicator   an inference or a name-shape indicator; inherited inference stays inference
  concern_hypothesis   a potential concern whose preconditions are not all evidenced; impact only conditional
  reproduced_behaviour independently reproduced behaviour, only from an existing, explicitly authorized reproduction record
Metadata can still be sensitive: reports are not claimed safe to share; no credentials, bodies or stored values are read or copied."""
import me_privacy as PV
import datetime, hashlib, json, os, re
import me_model as M
import me_redact as R

SCHEMA = "me.surface/1"
TOOL_VERSION = 1
CLASSES = ("observed_fact", "inferred_indicator", "concern_hypothesis", "reproduced_behaviour")
PRECOND = ("supported", "unsupported", "unknown")
# Wording safeguard (secondary to the structured classes and the evidence requirements): an UNSUPPORTED claim of vulnerability, exploitability, confirmation, proof, safety or non-use is
# rejected; accurate limitations that mention these terms in a negated, quoted or meta-statement context ("not confirmed", "not proven safe", "does not mean safe") are allowed.
TERMS = re.compile(r"(?i)\b(vulnerab\w*|exploitable|exploited|confirmed|proven|safe|secure|unused)\b")
NEG = re.compile(r"(?i)\b(not|no|never|nothing|none|neither|nor|cannot|can't|without|isn't|doesn't|don't|does n't|unless)\b")
META = re.compile(r"(?i)(mean|evidence|read as|claim|impl|show|prov|establish|statement|treat|interpret|equat|assess|conclude)")


def claim_violations(text):
    """Contextual check: each use of a claim term is allowed only when it is quoted, or negated in its clause; 'not vulnerable' and 'not exploitable' additionally need a meta-statement cue."""
    out = []
    if not isinstance(text, str):
        return out
    for m in TERMS.finditer(text):
        before = text[:m.start()]
        if before[-1:] in ("'", '"', "`") or text[m.end():m.end() + 1] in ("'", '"', "`"):
            continue                                                       # a quoted mention (the word itself), not a use
        clause = re.split(r"[;:.,(]", before)[-1]
        if not NEG.search(clause):
            out.append(m.group(0)); continue
        if m.group(0).lower().startswith(("vulnerab", "exploit")) and re.search(r"(?i)\bnot\s*$", clause) and not META.search(clause):
            out.append("not " + m.group(0))                                # an unsupported negative claim
    return out


def all_texts(r):
    for k in ("statement", "potential_impact", "inheritance_note"):
        if r.get(k):
            yield k, r[k]
    for k in ("qualifications", "limitations", "resolving_evidence", "inferred_from"):
        for t in r.get(k) or []:
            yield k, t
    for p in r.get("preconditions") or []:
        yield "precondition", p.get("text") or ""
        yield "precondition basis", p.get("basis") or ""
    for t in (r.get("facts") or {}).values():
        if isinstance(t, str):
            yield "facts", t
RULES = {
    "S1": "exported components and entry points (manifest declarations, guarding permission, intent filters)",
    "S2": "deep links and intent filters (declared schemes, hosts, browsable filters; declared is not exercised)",
    "S3": "authentication boundaries (Phase 8 inferred gates; none recorded is not evidence that none exist)",
    "S4": "permission behavior (recorded permission states, sensitive categories)",
    "S5": "API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations)",
    "S6": "storage and sensitive data (areas, modes, backup and debug flags, sensitive-looking NAMES only)",
    "S7": "unexplored areas and missing evidence (coverage gaps, identity limits, unsealed inputs)"}
STANDARD_LIMITS = ["a declaration in a record is not a verified behaviour", "no component was invoked, no link opened, no stored value read and no protected evidence opened: behaviour is not examined"]
RESOLVE_INVOKE = "an authorized, recorded invocation of the entry point from another application on an owner-controlled device, and review of how it handles the data it receives"


def canon(o):
    return M.canon(o)


def d16(o):
    return M.d16(o)


class Ctx:
    def __init__(self, model_dir, root, rules=None):
        self.model = M.load_model(model_dir); self.model_dir = model_dir; self.root = os.path.abspath(root)
        self.ents = {e["id"]: e for e in self.model["entities"]}; self.rels = self.model["relationships"]; self.obs = self.model["observations"]
        self.evs = {v["id"]: v for v in self.model["evidence"]}
        self.B = M.Builder(self.root); self.B.cur = "surface"
        self.items, self.concerns, self.gaps = {}, {}, {}
        self.rules = rules or {}
        self._docs = {}
        self.by_type = {}
        for e in self.ents.values():
            self.by_type.setdefault(e["type"], []).append(e)
        self.rel_by_type = {}
        for r in self.rels:
            self.rel_by_type.setdefault(r["type"], []).append(r)
        self.run_chain = {r["from"]: r for r in self.rel_by_type.get("run_of_build", [])}
        self.run_cand = {}
        for r in self.rel_by_type.get("run_possibly_of_build", []):
            self.run_cand.setdefault(r["from"], []).append(r["to"])

    # ---- reading sources through the model's evidence references (read-only; the same resolver as the model) ----
    def source(self, ref):
        """-> (value or None, status). Only files the model names are opened; protected references are never opened."""
        if ref.get("protected") or ref["loc"].startswith("flow:"):
            return None, "protected_not_opened"
        ev = self.evs.get(ref["e"])
        if ev is None:
            return None, "unknown_evidence"
        path = os.path.join(self.root, ev["file"])
        if not os.path.isfile(path):
            return None, "file_missing"
        if ev["file"] not in self._docs:
            self._docs[ev["file"]] = (M.sha256_file(path), None)
        sha, doc = self._docs[ev["file"]]
        if sha != ev["sha256"]:
            return None, "file_changed"
        if not ref["loc"].startswith("json:"):
            return None, "unsupported_locator"
        if doc is None:
            try:
                doc = M.read_json(path)
            except (OSError, ValueError):
                return None, "unreadable"
            self._docs[ev["file"]] = (sha, doc)
        ok, v = M.ptr_get(doc, ref["loc"][5:])
        if not ok:
            return None, "locator_unresolved"
        return (v, "resolved") if M.d16(v) == ref.get("digest") else (None, "digest_mismatch")

    def own_ref(self, file_rel, loc):
        """An evidence reference of THIS layer (own evidence registry, seal status computed here)."""
        return self.B.ref(os.path.join(self.root, file_rel), loc)

    def seal_of_ref(self, ref):
        return self.B.evidence[ref["e"]]["seal"]["state"] if ref["e"] in self.B.evidence else "unsealed"

    # ---- identity and scope helpers ----
    def build_label(self, bid):
        e = self.ents[bid]
        return {"id": bid, "label": e["label"], "apk_hash_recorded": e["key"]["apk_sha256"] is not None}

    def run_link(self, run_id):
        r = self.run_chain.get(run_id)
        if r:
            return "inferred_R4_weaker_last_update_only" if r["claim"].get("marker_strength") == "last_update_only" else "inferred_R4_install_token_and_last_update"
        return "unverified_candidate_only" if run_id in self.run_cand else "unresolved"

    def contradictions_for(self, ids):
        out = []
        for c in self.model["contradictions"]:
            subs = c["subject"] if isinstance(c["subject"], list) else [c["subject"]]
            if any(s in ids for s in subs):
                out.append(c["kind"])
        return sorted(set(out))


def _short(name):
    return (name or "").split(".")[-1] or name


def emit(ctx, rule, cls, category, statement, subject, evidence, model_refs, scope, inferred_from=None, qualifications=None, preconditions=None, impact=None, limitations=None, resolving=None, attribution=None, extra=None, key=None):
    seals = sorted({ctx.seal_of_ref(x) for x in evidence})
    unsealed = [s for s in seals if s != "sealed_verified"]
    quals = list(qualifications or [])
    if unsealed:
        quals.append("evidence includes input(s) that are not integrity-verified (" + ", ".join(unsealed) + "): their current digest does not verify them retrospectively")
    res = list(resolving or [])
    rec = {"rule": rule, "classification": cls, "category": category, "statement": statement, "subject": subject, "evidence": evidence, "model_refs": sorted(set(model_refs)), "identity_scope": scope,
           "attribution": attribution, "seal_basis": "sealed_only" if not unsealed else "includes_unsealed_or_unverified_seal", "qualifications": sorted(set(quals)), "limitations": STANDARD_LIMITS + list(limitations or [])}
    if cls == "inferred_indicator":
        rec["inferred_from"] = list(inferred_from or [])
        rec["inheritance_note"] = "an inference (including any inherited from an earlier phase) stays an inference"
    if cls in ("concern_hypothesis", "reproduced_behaviour"):
        rec["preconditions"] = preconditions or []; rec["potential_impact"] = impact
        if any(p["status"] != "supported" for p in rec["preconditions"]):
            res = res or [RESOLVE_INVOKE]
    if rec["qualifications"] and not res:
        res = ["the missing or qualified evidence named in the qualifications (a record of the build identity, an integrity record for the unsealed input, or an attribution record)"]
    if extra:
        rec.update(extra)
    rec["resolving_evidence"] = res
    rec["id"] = rule + ":" + d16([rule, key or sorted(subject.get("ids", [])), cls])
    store = ctx.items if cls in ("observed_fact", "inferred_indicator") else ctx.concerns
    store.setdefault(rec["id"], rec)
    return rec["id"]


# ================================ S1 / S2: components and deep links ================================
def _component_records(ctx, e):
    """The source records of one component entity (static inventory and/or platform record), each (ref, record, seal)."""
    out = []
    for ref in e["evidence"]:
        v, st = ctx.source(ref)
        if st == "resolved" and isinstance(v, dict):
            out.append((ref, v, ctx.evs[ref["e"]]["seal"]["state"]))
    out.sort(key=lambda x: (x[2] != "sealed_verified", x[0]["e"]))
    return out


def _filters(rec):
    fs = []
    for f in rec.get("intent_filters") or []:
        d = f.get("data") or []
        fs.append({"actions": sorted(f.get("actions") or []), "categories": sorted(f.get("categories") or []), "schemes": sorted({x["scheme"] for x in d if x.get("scheme")}), "hosts": sorted({x["host"] for x in d if x.get("host")}),
                   "path_keys": sorted({k for x in d for k in x if k.startswith("path")})})
    return fs


def rule_components(ctx):
    runtime_by_comp = {}
    for r in ctx.rel_by_type.get("activity_matches_component", []):
        runtime_by_comp[r["to"]] = r
    for e in sorted(ctx.by_type.get("component", []), key=lambda x: x["id"]):
        recs = _component_records(ctx, e)
        if not recs:
            continue
        ref, rec, seal = recs[0]
        build = ctx.ents[e["key"]["build"]]; bscope = {"build": ctx.build_label(build["id"]), "scope_note": "manifest-level facts about one build; runtime links are separate"}
        exported = rec.get("exported"); basis = rec.get("exported_basis"); perm = rec.get("permission"); enabled = rec.get("enabled", True)
        en_state = "supported" if enabled is True else ("unsupported" if enabled is False else "unknown")
        en_text = "true" if enabled is True else ("false" if enabled is False else "a resource reference that was not resolved")
        quals = []
        if len({x[1].get("exported") for x in recs}) > 1:
            quals.append("the supplied records disagree about the exported flag of this component")
        if not build["key"]["apk_sha256"]:
            quals += ["build identity is version only (no apk hash): a weaker identity"]
        own = [ctx.own_ref(ctx.evs[x[0]["e"]]["file"], x[0]["loc"]) for x in recs[:2]]
        mrefs = [e["id"], build["id"]]
        filters = _filters(rec); kind = e["key"]["kind"]; name = e["key"]["name"]
        rt = runtime_by_comp.get(e["id"])
        runtime = ("an activity of this class name was shown in supplied runs (R1 name match, inferred, qualified)" if rt else ("no runtime evidence in the supplied runs for this component (static presence only; not a statement about use)" if kind == "activity" else "services, receivers and providers are not visible to UI exploration: no runtime evidence either way"))
        if exported:
            guarded = bool(perm)
            stmt = f"{kind} {_short(name)} is declared exported ({basis}); " + (f"it is guarded by the permission {perm}" if guarded else "no permission is declared on it") + f"; {len(filters)} intent filter(s); enabled: {en_text}"
            emit(ctx, "S1", "observed_fact", "exported component", stmt, {"ids": [e["id"]], "labels": [e["label"]]}, own, mrefs, bscope,
                 qualifications=quals, limitations=(["the strength of a guarding permission depends on its protection level, which is not evaluated here"] if guarded else []) + ["the component's behavior when invoked was not examined"],
                 resolving=[], extra={"facts": {"kind": kind, "exported": True, "exported_basis": basis, "guard_permission": perm, "enabled": enabled, "entry_point": rec.get("entry_point"), "intent_filters": filters, "runtime_evidence": runtime}})
            launcher_only = rec.get("entry_point") == "launcher" and all(set(f["actions"]) <= {"android.intent.action.MAIN"} for f in filters if f["actions"]) and not any(f["schemes"] for f in filters)
            if not guarded and not launcher_only:
                pre = [{"text": "the component is enabled in the manifest", "status": en_state, "basis": "manifest declaration (enabled: %s)" % en_text},
                       {"text": "another application on the device can reach the component", "status": "unknown", "basis": "reachability was not tested; no component was invoked"},
                       {"text": "the component acts on externally supplied data in a way that matters", "status": "unknown", "basis": "its code was not examined"}]
                emit(ctx, "S1", "concern_hypothesis", "exported component", f"{kind} {_short(name)} is exported without a guarding permission: a potential concern to examine, not a finding",
                     {"ids": [e["id"]], "labels": [e["label"]]}, own, mrefs, bscope, qualifications=quals, preconditions=pre,
                     impact="If another application can reach it and it processes supplied data unsafely, this entry point could be a way into the application (conditional: behavior not examined).",
                     limitations=["a hypothesis, not a finding; a declaration is not a verified behaviour"], resolving=[RESOLVE_INVOKE], extra={"facts_basis": "S1 observed fact for the same component"})
        # deep links
        links = [f for f in filters if "android.intent.action.VIEW" in f["actions"] and (f["schemes"] or "android.intent.category.BROWSABLE" in f["categories"])]
        if links:
            sch = sorted({s for f in links for s in f["schemes"]}); hosts = sorted({h for f in links for h in f["hosts"]}); browsable = any("android.intent.category.BROWSABLE" in f["categories"] for f in links)
            emit(ctx, "S2", "observed_fact", "deep link", f"{kind} {_short(name)} declares a deep link filter (schemes: {', '.join(sch) or 'none'}; hosts: {', '.join(hosts) or 'none'}; browsable: {browsable}); declared, not exercised in the supplied evidence",
                 {"ids": [e["id"]], "labels": [e["label"]]}, own, mrefs, bscope, qualifications=quals, limitations=["no run in the supplied evidence opened this link: its behavior is unknown", "whether the host is verified for app links is not recorded"],
                 resolving=[], extra={"facts": {"schemes": sch, "hosts": hosts, "browsable": browsable, "exported": bool(exported), "runtime_exercised": "not_observed"}})
            if exported and browsable:
                pre = [{"text": "the link filter is declared on the component", "status": "supported", "basis": "manifest declaration"},
                       {"text": "the component is exported", "status": "supported" if exported else "unsupported", "basis": f"manifest declaration ({basis})"},
                       {"text": "the host is verified for this application (so other applications cannot claim it)", "status": "unknown", "basis": "no verification record is part of the inventory"},
                       {"text": "the handler processes the URL or its parameters in a way that matters", "status": "unknown", "basis": "its code was not examined and the link was not opened"}]
                emit(ctx, "S2", "concern_hypothesis", "deep link", f"a browsable deep link reaches {_short(name)}: a potential concern to examine, not a finding", {"ids": [e["id"]], "labels": [e["label"]]}, own, mrefs, bscope,
                     qualifications=quals, preconditions=pre, impact="If other applications or web pages can open it with attacker-influenced data and the handler trusts that data, the link could be a way into the application (conditional: never opened or tested).",
                     limitations=["declared is not exercised"], resolving=["an authorized, recorded opening of the link on an owner-controlled device and review of the handler", "a record of the link verification state"])


# ================================ S3: authentication boundaries ================================
def rule_auth(ctx):
    for w in sorted(ctx.by_type.get("workflow", []), key=lambda x: x["id"]):
        v, st = (None, "no_evidence")
        for ref in w["evidence"]:
            v, st = ctx.source(ref)
            if st == "resolved":
                break
        if st != "resolved" or not isinstance(v, dict):
            continue
        gates = v.get("auth_gates") or []
        own = [ctx.own_ref(ctx.evs[w["evidence"][0]["e"]]["file"], w["evidence"][0]["loc"])]
        pkg = v.get("package")
        if not gates:
            gap(ctx, "auth boundaries", f"workflow {w['attributes'].get('name')} records no authentication gate: not observed (this does not show that none exists)", own, [w["id"]],
                                                          ["a workflow recorded across the application's login and gated screens"])
            continue
        for n, g in enumerate(gates):
            emit(ctx, "S3", "inferred_indicator", "authentication boundary", f"workflow {w['attributes'].get('name')} records an authentication gate or auth-related screen ({g.get('kind') or g.get('type') or 'gate'}); recorded by an earlier phase as an inference from screen signals",
                 {"ids": [w["id"]], "labels": [w["label"]]}, own, [w["id"]], {"package": pkg, "scope_note": "run-scoped inference; build identity of the source run is not part of the workflow record"},
                 inferred_from=["the workflow record's auth_gates (an inference by the workflow phase from screen text, ids and navigation)"], qualifications=["inferred by the workflow phase; the source run's build link is not established by the workflow"],
                 limitations=["gates are inferred from screen signals, not from the application's logic"], resolving=["an owner-reviewed workflow with the gate annotated"], key=[w["id"], n])
        # an auth boundary beside exported, link-reachable entry points of the same package
        for e in ctx.by_type.get("component", []):
            b = ctx.ents[e["key"]["build"]]
            if b["key"]["package"] != pkg or e["key"]["kind"] != "activity":
                continue
            recs = _component_records(ctx, e)
            if not recs or not recs[0][1].get("exported") or recs[0][1].get("entry_point") == "launcher" and not any(f["schemes"] for f in _filters(recs[0][1])):
                continue
            pre = [{"text": "an authentication boundary exists in the application", "status": "supported", "basis": "inferred gate recorded by the workflow phase (an inference)"},
                   {"text": "the entry point is exported", "status": "supported", "basis": "manifest declaration"},
                   {"text": "the entry point reaches content behind the boundary", "status": "unknown", "basis": "not tested"},
                   {"text": "the content is not re-checked after entry", "status": "unknown", "basis": "code not examined"}]
            emit(ctx, "S3", "concern_hypothesis", "authentication boundary", f"an authentication boundary is recorded for the application and {_short(e['key']['name'])} is an exported entry point: whether it bypasses the boundary is unknown",
                 {"ids": [w["id"], e["id"]], "labels": [w["label"], e["label"]]}, own + [ctx.own_ref(ctx.evs[recs[0][0]["e"]]["file"], recs[0][0]["loc"])], [w["id"], e["id"]], {"build": ctx.build_label(b["id"]), "scope_note": "the gate is run-scoped; the component is build-scoped"},
                 qualifications=["the gate is an inference; the run and the build are not verified to match"], preconditions=pre,
                 impact="If the entry point reaches gated content without the boundary being enforced, the boundary could be bypassed (conditional: never exercised).", limitations=["a hypothesis resting on an inferred gate"], resolving=[RESOLVE_INVOKE])


# ================================ S4: permissions ================================
def _short_perm(n):
    return (n or "").split(".")[-1]


def rule_permissions(ctx):
    """Each permission INVENTORY record is a separate observation: its state, decision and flags at its own time, on its own device. States from different times, devices, installations or packages are never merged
    and no state is called current."""
    pol = ctx.rules.get("sensitive_permission_categories") or []
    read = 0
    obs_by_rel = {}
    for o in ctx.obs:
        if o["kind"] == "permission_state":
            obs_by_rel.setdefault(o["subject"], []).append(o)
    for r in sorted(ctx.rel_by_type.get("app_permission_state", []), key=lambda x: x["id"]):
        dev_ent = ctx.ents.get(r.get("scope", {}).get("device"))
        for o in sorted(obs_by_rel.get(r["id"], []), key=lambda x: (x["ts"] or "", x["id"])):
            ref = o["evidence"][0] if o["evidence"] else None
            if not ref:
                continue
            v, st = ctx.source(ref)
            if st != "resolved" or not isinstance(v, dict):
                continue
            read += 1
            if not (v.get("protection") == "dangerous" or v.get("category") in pol):
                continue
            ctx.counters["permission_sensitive_or_dangerous"] = ctx.counters.get("permission_sensitive_or_dangerous", 0) + 1
            dev = dev_ent["label"] if dev_ent else None
            val = o["value"]; decl = v.get("declared_in_manifest")
            emit(ctx, "S4", "observed_fact", "permission state", f"permission {_short_perm(v['name'])} (category {v.get('category')}, protection {v.get('protection')}) was recorded as {val.get('state')} with decision {val.get('decision')} on {dev} at {o['ts']}; a recorded state at that time, not a current state",
                 {"ids": [r["id"]], "labels": [v["name"]]}, [ctx.own_ref(ctx.evs[ref["e"]]["file"], ref["loc"])], [r["id"], r["from"], r["to"]],
                 {"package": ctx.ents[r["from"]]["key"]["package"], "device": dev, "device_sdk": dev_ent["key"]["sdk"] if dev_ent else None, "record_time": o["ts"], "scope_note": "one inventory record: the build and the installation are not recorded in it; states of other records are separate observations"},
                 qualifications=["the permission inventory does not record the build or the installation"], limitations=["a state at the collection time; states at other times are separate and not merged", "what the application does with the permission was not examined"],
                 resolving=[], key=[r["id"], o["id"]],
                 extra={"facts": {"permission": v["name"], "state": val.get("state"), "decision": val.get("decision"), "flags": v.get("flags"), "requested_on_device": val.get("requested_on_device"), "declared_in_manifest": "unknown" if decl is None else decl,
                                  "collected": o["ts"], "kind_of_record": "inventory", "timeline_key": [ctx.ents[r["from"]]["key"]["package"], dev, o["ts"]]}})
    ctx.counters["permission_records_read"] = read


def rule_permission_events(ctx, paths):
    """EXISTING operation records of permission-set, permission-prompt and permission-prompt-inspect, read directly (the Phase 12 model does not import this record type; results carry no model link).
    A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are three different things and are labelled as such."""
    skipped = 0
    inv = {}
    for o in ctx.obs:
        if o["kind"] == "permission_state":
            r = next((x for x in ctx.rel_by_type.get("app_permission_state", []) if x["id"] == o["subject"]), None)
            if r:
                ref = o["evidence"][0] if o["evidence"] else None
                v, st = ctx.source(ref) if ref else (None, "no_evidence")
                dev = ctx.ents.get(r["scope"].get("device"))
                if st == "resolved" and dev:
                    inv.setdefault((ctx.ents[r["from"]]["key"]["package"], dev["key"]["serial"], v["name"]), []).append((o["ts"], o["value"].get("state"), o["value"].get("decision")))
    for path in sorted(paths):
        doc = M.read_json(path)
        op = doc.get("operation")
        if op not in ("permission-set", "permission-prompt", "permission-prompt-inspect"):
            continue
        if doc.get("dry_run"):
            skipped += 1; continue                                           # a plan, not a performed change
        rel = os.path.relpath(os.path.abspath(path), ctx.root)
        rd = os.path.dirname(os.path.dirname(os.path.abspath(path))); man = {}
        if os.path.isfile(os.path.join(rd, "manifest.json")):
            man = M.read_json(os.path.join(rd, "manifest.json"))
        ts, run_id = man.get("started_at"), man.get("run_id")
        pre = doc.get("pre_state") or {}; res = doc.get("result") or {}
        tok = re.findall(r"~~([^/]+)/", json.dumps(pre.get("apk_paths") or []))
        pkg, serial = doc.get("package"), doc.get("serial")
        scope = {"package": pkg, "device": serial, "device_sdk": pre.get("sdk"), "run": run_id, "record_time": ts,
                 "installation": {"version": [pre.get("version_name"), pre.get("version_code")], "install_token_digest": d16(tok[0]) if tok else None, "last_update": pre.get("last_update")},
                 "scope_note": "one operation record of one run on one device and installation; records of other runs, installations, devices or packages are separate"}
        quals = ["build identity is version only (no apk hash): a weaker identity", "read directly from the operation record: no link to the Phase 12 model (that record type is not imported there)"]
        own = [ctx.own_ref(rel, "json:/result")]
        perm = res.get("permission") or (doc.get("intended") or {}).get("permission")
        nxt = None
        if perm:
            later = sorted(x for x in inv.get((pkg, serial, perm), []) if x[0] and ts and x[0] >= ts)
            after = res.get("after") or {}
            if later and after:
                t, stt, dec = later[0]
                nxt = {"status": "consistent" if (stt == after.get("state") and dec == after.get("decision")) else "differs", "inventory_time": t, "inventory_state": stt, "inventory_decision": dec}
            elif after:
                nxt = {"status": "unknown_no_later_inventory_among_the_inputs"}
        base_extra = {"model_link": "none", "next_inventory_check": nxt}
        if op == "permission-set":
            b, a_ = res.get("before") or {}, res.get("after") or {}
            emit(ctx, "S4", "observed_fact", "permission configuration change", f"{_short_perm(perm)} was changed ({res.get('action')}) by the authorized permission-set operation on {serial} at {ts}: {b.get('state', 'unknown')}/{b.get('decision', 'unknown')} to {a_.get('state', 'unknown')}/{a_.get('decision', 'unknown')}; a configuration change made by the operation, not behaviour of the application",
                 {"ids": [], "labels": [perm or "unknown permission"]}, own, [], scope, qualifications=quals, limitations=["a configuration change by the authorized operation: it shows what the platform recorded afterwards, not how the application behaves"], resolving=[],
                 key=["event", path, op], extra={"facts": {"event": "configuration_change", "actor": "authorized permission-set operation", "permission": perm, "action": res.get("action"), "changed": res.get("changed"), "before": b or "unknown", "after": a_ or "unknown", "kind_of_record": "operation"}, **base_extra})
        elif op == "permission-prompt":
            b, a_ = res.get("before") or {}, res.get("after") or {}
            emit(ctx, "S4", "observed_fact", "permission prompt response", f"the platform dialog for {_short_perm(perm)} requested by {res.get('requesting_package')} was answered '{res.get('choice')}' by the authorized operation on {serial} at {ts}: {b.get('state', 'unknown')}/{b.get('decision', 'unknown')} to {a_.get('state', 'unknown')}/{a_.get('decision', 'unknown')}; the decision was set through the dialog by the operation, not by a user in normal use",
                 {"ids": [], "labels": [perm or "unknown permission"]}, own, [], scope, qualifications=quals, limitations=["observed platform and application behaviour for one answered dialog on one device and Android version; the answer was given by the authorized operation", "the screen text of the dialog is not copied"],
                 resolving=[], key=["event", path, op], extra={"facts": {"event": "prompt_response", "actor": "authorized permission-prompt operation (answered the dialog)", "permission": perm, "choice": res.get("choice"), "requesting_package": res.get("requesting_package"), "state_as_expected": res.get("state_as_expected"),
                                                                       "before": b or "unknown", "after": a_ or "unknown", "kind_of_record": "operation"}, **base_extra})
        else:
            present = res.get("prompt_present")
            if present is True:
                emit(ctx, "S4", "observed_fact", "permission prompt observed", f"a permission dialog (category {res.get('category')}) attributed to {', '.join(res.get('launched_from') or []) or 'an unknown package'} was visible on {serial} at {ts}; choices offered: {', '.join(x.get('choice', '?') for x in res.get('offered') or [])}; the dialog was inspected, not answered",
                     {"ids": [], "labels": [perm or res.get("category") or "permission dialog"]}, own, [], scope, qualifications=quals, limitations=["a screen at one moment on one device and Android version", "what triggered the dialog is not recorded by an inspection", "the dialog text is not copied"],
                     resolving=[], key=["event", path, op], extra={"facts": {"event": "prompt_observed", "actor": "none (inspection only)", "category": res.get("category"), "offered_choices": [x.get("choice") for x in res.get("offered") or []], "launched_from": res.get("launched_from"), "kind_of_record": "operation"}, "model_link": "none", "next_inventory_check": None})
            else:
                emit(ctx, "S4", "observed_fact", "permission prompt observed", f"no permission dialog was visible on {serial} at {ts} when inspected; a screen at one moment: not evidence that the application never asks",
                     {"ids": [], "labels": [perm or "permission dialog"]}, own, [], scope, qualifications=quals, limitations=["a screen at one moment"], resolving=[], key=["event", path, op], extra={"facts": {"event": "prompt_absent_at_inspection", "actor": "none (inspection only)", "kind_of_record": "operation"}, "model_link": "none", "next_inventory_check": None})
    ctx.counters["permission_events_dry_run_not_performed"] = skipped


# ================================ S5: network ================================
def _name_hits(ctx, text):
    out = []
    for p in ctx.rules.get("sensitive_name_patterns") or []:
        try:
            if re.search(p["pattern"], text or ""):
                out.append(p["id"])
        except re.error:
            pass
    return out


def rule_network(ctx):
    obs_by_ep = {}
    for r in ctx.rel_by_type.get("run_observed_endpoint", []):
        obs_by_ep.setdefault(r["to"], []).append(r)
    for e in sorted(ctx.by_type.get("endpoint", []), key=lambda x: x["id"]):
        rels = obs_by_ep.get(e["id"], [])
        if not rels:
            continue
        k = e["key"]; recs, own, runs = [], [], []
        for r in rels:
            run = ctx.ents[r["from"]]; runs.append({"run": run["key"]["run_id"], "build_link": ctx.run_link(run["id"]), "package": run["attributes"].get("package")})
            for ref in r["evidence"]:
                if ref["loc"].startswith("json:/endpoints/"):
                    v, st = ctx.source(ref)
                    if st == "resolved":
                        recs.append(v); own.append(ctx.own_ref(ctx.evs[ref["e"]]["file"], ref["loc"]))
        if not recs:
            continue
        attr = {}; dec = {}
        for v in recs:
            for a_, n_ in (v.get("attribution") or {}).items(): attr[a_] = attr.get(a_, 0) + n_
            for a_, n_ in (v.get("decryption") or {}).items(): dec[a_] = dec.get(a_, 0) + n_
        attributed = "verified" in attr
        links = sorted({x["build_link"] for x in runs})
        scope = {"runs": runs, "scope_note": "device-wide capture: an observed endpoint may belong to another application unless attribution says otherwise"}
        quals = []
        if not attributed:
            quals.append("attribution to the application is not established (recorded: " + json.dumps(dict(sorted(attr.items()))) + ")")
        if all(l != "inferred_R4_install_token_and_last_update" for l in links):
            quals.append("the build of the observing run(s) is not established by a strong chain (" + ", ".join(links) + ")")
        cleartext = k["scheme"] == "http"
        names = []
        for v in recs:
            for q in v.get("query_param_names") or []:
                for h in _name_hits(ctx, q): names.append(("query name", q, h))
        for seg in [s for s in (k["path_pattern"] or "").split("/") if s]:
            for h in _name_hits(ctx, seg): names.append(("path segment", seg, h))
        fid = emit(ctx, "S5", "observed_fact", "observed endpoint", f"{k['method']} {k['scheme']}://{k['host']}:{k['port']}{k['path_pattern']} was observed in {len(runs)} run(s); transport: {'cleartext http' if cleartext else k['scheme']}; decryption recorded: {json.dumps(dict(sorted(dec.items())))}",
                   {"ids": [e["id"]], "labels": [e["label"]]}, own[:3], [e["id"]] + [r["id"] for r in rels], scope, attribution=dict(sorted(attr.items())), qualifications=quals,
                   limitations=["an observed endpoint is not a list of the application's APIs", "bodies and header values were not read"], resolving=[], extra={"facts": {"scheme": k["scheme"], "cleartext": cleartext, "decryption": dec}})
        for kind, name, h in sorted(set(names)):
            emit(ctx, "S5", "inferred_indicator", "sensitive-looking name", f"the {kind} '{name}' of an observed endpoint matches the name pattern {h}: an indicator from the NAME only; no value was read",
                 {"ids": [e["id"]], "labels": [e["label"]]}, own[:1], [e["id"]], scope, attribution=dict(sorted(attr.items())), inferred_from=[f"name-shape pattern {h} (external policy file)"], qualifications=quals,
                 limitations=["a name pattern says nothing about the value or about whether data is sensitive"], resolving=["review of the value in an authorized, protected context (not done here)"], key=[e["id"], kind, name])
        if cleartext:
            pre = [{"text": "the endpoint was observed over cleartext http", "status": "supported", "basis": "observed exchange metadata"},
                   {"text": "the traffic belongs to the application", "status": "supported" if attributed else "unknown", "basis": "attribution recorded: " + json.dumps(dict(sorted(attr.items())))},
                   {"text": "the traffic carries sensitive data", "status": "unknown", "basis": "bodies were not read"},
                   {"text": "an attacker can observe or alter the network path", "status": "unknown", "basis": "not assessed"}]
            emit(ctx, "S5", "concern_hypothesis", "cleartext traffic", f"cleartext http traffic to {k['host']} was observed: a potential concern to examine, not a finding", {"ids": [e["id"]], "labels": [e["label"]]}, own[:2], [e["id"]], scope,
                 attribution=dict(sorted(attr.items())), qualifications=quals, preconditions=pre, impact="If the traffic carries sensitive data and an attacker can observe or alter the path, that data could be exposed or changed (conditional: content and path not assessed).",
                 limitations=["a hypothesis; a test host or loopback address can be an intentional design"], resolving=["an owner-reviewed note of what this traffic carries (without copying it here)", "attribution of the exchange to the application"])
    # timing-only associations
    for r in sorted(ctx.rel_by_type.get("action_timing_overlaps_endpoint", []), key=lambda x: x["id"]):
        a, e = ctx.ents.get(r["from"]), ctx.ents.get(r["to"])
        run = a["key"]["run"] if a else None
        own = [ctx.own_ref(ctx.evs[x["e"]]["file"], x["loc"]) for x in r["evidence"][:1]]
        cl = r["claim"]
        emit(ctx, "S5", "inferred_indicator", "workflow and API association", f"an exchange with {e['label']} overlapped the time of {a['label']} (source label: {', '.join((cl.get('source_classes') or {}).keys())}; timing only: the action is not shown to have caused it)",
             {"ids": [a["id"], e["id"]], "labels": [a["label"], e["label"]]}, own, [r["id"], a["id"], e["id"]], {"run": run, "scope_note": "run-scoped timing association"}, attribution={"source_attribution": cl.get("source_attribution")},
             inferred_from=["the capture's own timing correlation (class and reasons as recorded; confidence: " + str(cl.get("confidence")) + ")"], qualifications=["timing association is not causation", "clock uncertainty " + str((cl.get("clock_basis") or {}).get("uncertainty_s")) + " s"],
             limitations=["the association does not show which action or screen needs this endpoint"], resolving=["an authorized, repeated, controlled action with the capture running"], key=[r["id"]])


# ================================ S6: storage and flags ================================
def _world_bits(mode):
    try:
        m = int(str(mode)[-3:], 8)
    except (TypeError, ValueError):
        return None
    return {"others_read": bool(m & 4), "others_write": bool(m & 2)}


def rule_storage(ctx):
    pats = ctx.rules.get("sensitive_name_patterns") or []
    masked_total = 0
    for s in sorted(ctx.by_type.get("storage_snapshot", []), key=lambda x: x["id"]):
        v, st = (None, "no_evidence")
        for ref in s["evidence"]:
            v, st = ctx.source(ref)
            if st == "resolved":
                break
        if st != "resolved" or not isinstance(v, dict):
            continue
        sref = [ctx.own_ref(ctx.evs[s["evidence"][0]["e"]]["file"], s["evidence"][0]["loc"])]
        entries = v.get("entries") or []
        scope = {"device": v.get("serial"), "series": v.get("series"), "label": v.get("label"), "scope_note": "a structural snapshot at one time; no stored value was retained by the collector or read here"}
        ext = [x for x in entries if str(x.get("area", "")).startswith("external")]
        wide = [x for x in entries if (_world_bits(x.get("mode")) or {}).get("others_read") or (_world_bits(x.get("mode")) or {}).get("others_write")]
        qual = ["the snapshot does not record the build"]
        if ext:
            emit(ctx, "S6", "observed_fact", "storage area", f"snapshot {v.get('label')} lists {len(ext)} entries in external (shared) storage areas", {"ids": [s["id"]], "labels": [s["label"]]}, sref, [s["id"]], scope, qualifications=qual,
                 limitations=["names only: contents were not read"], resolving=[], extra={"facts": {"count": len(ext), "areas": sorted({x['area'] for x in ext})}}, key=[s["id"], "external"])
        if wide:
            emit(ctx, "S6", "observed_fact", "file mode", f"snapshot {v.get('label')} lists {len(wide)} entries whose mode gives other users read or write permission", {"ids": [s["id"]], "labels": [s["label"]]}, sref, [s["id"]], scope, qualifications=qual,
                 limitations=["a mode is a declaration of permissions; access by another application depends on the platform's other controls"], resolving=[], extra={"facts": {"count": len(wide), "examples": [x.get("path") for x in wide[:5]]}}, key=[s["id"], "wide"])
        hits = []
        for n, x in enumerate(entries):
            nm = x.get("path") or ""
            if nm.startswith("{") or "{name:" in nm:
                masked_total += 1
            for p in pats:
                try:
                    if re.search(p["pattern"], nm):
                        hits.append((n, x, p["id"]))
                except re.error:
                    pass
        for n, x, pid in hits:
            ref = [ctx.own_ref(ctx.evs[s["evidence"][0]["e"]]["file"], f"json:/entries/{n}")]
            accessible = str(x.get("area", "")).startswith("external") or bool((_world_bits(x.get("mode")) or {}).get("others_read"))
            emit(ctx, "S6", "inferred_indicator", "sensitive-looking name", f"the stored item name '{x.get('path')}' matches the name pattern {pid}: an indicator from the NAME only; its value was not read and is not retained",
                 {"ids": [s["id"]], "labels": [s["label"]]}, ref, [s["id"]], scope, inferred_from=[f"name-shape pattern {pid} (external policy file)"], qualifications=qual,
                 limitations=["a name pattern says nothing about the content"], resolving=["review of the content in an authorized, protected context (not done here)"], key=[s["id"], n, pid])
            if accessible:
                pre = [{"text": "the item name indicates sensitive content", "status": "unknown", "basis": "name pattern only; the value was not read"},
                       {"text": "other applications or users can read the item", "status": "supported", "basis": "external storage area or others-read mode in the snapshot"},
                       {"text": "the content is actually sensitive and readable in practice", "status": "unknown", "basis": "content not read; platform access controls not evaluated"}]
                emit(ctx, "S6", "concern_hypothesis", "storage and sensitive data", f"an item with a sensitive-looking name is in a location other applications may read: a potential concern to examine, not a finding", {"ids": [s["id"]], "labels": [s["label"]]}, ref, [s["id"]], scope,
                     qualifications=qual, preconditions=pre, impact="If the content is sensitive and readable by others, it could be exposed (conditional: content never read).", limitations=["a hypothesis resting on a name pattern"], resolving=["review of the item in an authorized, protected context"], key=[s["id"], n, pid, "h"])
    ctx.counters["storage_names_masked_at_collection"] = masked_total
    # application flags per build
    for b in sorted(ctx.by_type.get("app_build", []), key=lambda x: x["id"]):
        for ref in b["evidence"]:
            v, st = ctx.source(ref)
            if st != "resolved" or not isinstance(v, dict):
                continue
            app = (v.get("manifest") or {}).get("application") or v.get("application_flags") or {}
            if not app and not v.get("package_info"):
                continue
            ref_ = [ctx.own_ref(ctx.evs[ref["e"]]["file"], ref["loc"])]
            for flag, rule_cat, imp in (("allowBackup", "backup allowed", "If an attacker can obtain a backup of the application's data, stored data could be read outside the application's protection (conditional: backup path and data not assessed)."),
                                        ("debuggable", "debuggable build", "If an attacker has debug access to a device where this build is installed, the application's data and process could be inspected (conditional: access and installation not assessed).")):
                if app.get(flag) is True:
                    bs = {"build": ctx.build_label(b["id"])}
                    emit(ctx, "S6", "observed_fact", "application flag", f"the manifest of {b['label']} declares {flag}=true" + (" (this flag usually marks a development build)" if flag == "debuggable" else ""), {"ids": [b["id"]], "labels": [b["label"]]}, ref_, [b["id"]], bs,
                         qualifications=([] if b["key"]["apk_sha256"] else ["build identity is version only (no apk hash): a weaker identity"]), limitations=["a declaration is not a verified behaviour"], resolving=[], extra={"facts": {flag: True}}, key=[b["id"], flag])
                    pre = [{"text": f"the flag {flag}=true is declared", "status": "supported", "basis": "manifest declaration"},
                           {"text": "a build with this flag is installed where an attacker has access", "status": "unknown", "basis": "not assessed"},
                           {"text": "the application stores data worth protecting", "status": "unknown", "basis": "stored values were not read"}]
                    emit(ctx, "S6", "concern_hypothesis", "application flag", f"{flag}=true is declared for {b['label']}: a potential concern to examine (often expected for a development build), not a finding", {"ids": [b["id"]], "labels": [b["label"]]}, ref_, [b["id"]], bs,
                         qualifications=([] if b["key"]["apk_sha256"] else ["build identity is version only (no apk hash): a weaker identity"]), preconditions=pre, impact=imp, limitations=["a hypothesis; the flag may be intentional for this build type"], resolving=["the intended build type and distribution of this build", "an authorized review of what the application stores"], key=[b["id"], flag, "h"])
            break


# ================================ S7: coverage gaps ================================
def gap(ctx, area, statement, evidence, model_refs, resolving, extra=None):
    g = {"area": area, "statement": statement, "evidence": evidence, "model_refs": sorted(set(model_refs)), "resolving_evidence": resolving,
         "meaning": "absence of evidence is not evidence of absence, safety or non-use"}
    if extra:
        g.update(extra)
    g["seal_basis"] = "sealed_only" if all(ctx.seal_of_ref(x) == "sealed_verified" for x in evidence) else "includes_unsealed_or_unverified_seal"
    g["id"] = "S7:" + d16([area, statement, g["model_refs"]])
    ctx.gaps[g["id"]] = g
    return g


def rule_coverage(ctx):
    for r in sorted(ctx.by_type.get("run", []), key=lambda x: x["id"]):
        ref = r["evidence"][0] if r["evidence"] else None
        if not ref:
            continue
        mf = ctx.evs[ref["e"]]["file"]
        tp = os.path.join(os.path.dirname(mf), "traversal.json")
        if not os.path.isfile(os.path.join(ctx.root, tp)):
            continue
        t = M.read_json(os.path.join(ctx.root, tp)); own = ctx.own_ref(tp, "json:/")
        unres = len(t.get("unresolved_coverage") or []); blocked = len(t.get("blocked_frontiers") or []); pending = len(t.get("frontier") or [])
        if unres or blocked or pending or t.get("result_class") not in ("complete",):
            gap(ctx, "unexplored UI", f"run {r['key']['run_id']}: result {t.get('result_class')}; {unres} unresolved scroll regions, {blocked} blocked frontiers, {pending} pending frontier actions: parts of the application were not explored", [own], [r["id"]],
                ["a further authorized exploration of the pending and blocked areas"], {"counts": {"unresolved_coverage": unres, "blocked_frontiers": blocked, "pending_frontier": pending}})
    exported_acts = [e for e in ctx.by_type.get("component", []) if e["key"]["kind"] == "activity"]
    shown = {r["to"] for r in ctx.rel_by_type.get("activity_matches_component", [])}
    unex = [e for e in exported_acts if e["id"] not in shown]
    if unex:
        gap(ctx, "components without runtime evidence", f"{len(unex)} of {len(exported_acts)} activities declared in supplied manifests have no matching runtime evidence; static presence only: this is not a statement about use", [], [e["id"] for e in unex[:50]],
            ["exploration that reaches them, or an authorized invocation"], {"counts": {"activities_declared": len(exported_acts), "without_runtime_evidence": len(unex)}})
    for u in ctx.model["unresolved"]:
        if u["kind"] in ("run_build", "run_build_chain"):
            gap(ctx, "build identity", f"a run's build is not established ({u['kind']}): {u['reason']}", [], [u["subject"]], [u.get("smallest_missing_evidence") or "a build identity record for the run"])
    uns = [i for i in ctx.model["header"]["inputs"] if i["seal"]["state"] != "sealed_verified"]
    for i in uns:
        gap(ctx, "unsealed input", f"input {i['input']} is {i['seal']['state']}: its current digest does not verify it retrospectively", [], [], ["an integrity record created when the input was written"], {"input": i["input"], "digest_sha256": i["sha256"]})
    for c in ctx.model["contradictions"]:
        gap(ctx, "contradiction", f"the model records a {c['kind']} that was kept visible", [], [c["subject"]] if isinstance(c["subject"], str) else c["subject"], ["review of the conflicting sources"])
    # https capture limits
    done = set()
    for r in ctx.rel_by_type.get("run_observed_endpoint", []):
        run = ctx.ents[r["from"]]
        for ref in r["evidence"][:1]:
            f = ctx.evs[ref["e"]]["file"]; hp = os.path.join(os.path.dirname(f), "https-capability.json")
            if hp in done or not os.path.isfile(os.path.join(ctx.root, hp)):
                continue
            done.add(hp); h = M.read_json(os.path.join(ctx.root, hp)); own = ctx.own_ref(hp, "json:/")
            byp = (h.get("possible_proxy_bypass") or {}).get("direct_public_connections_seen") or []
            pin = h.get("possible_pinning_or_custom_trust") or []
            tgt = (h.get("target_app_https") or {}).get("state")
            gap(ctx, "network capture limits", f"run {run['key']['run_id']}: target HTTPS state '{tgt}'; {len(byp)} direct connection(s) that may have bypassed the capture; {len(pin)} possible pinning indicator(s): traffic outside the capture is not observed", [own], [run["id"]],
                ["an authorized capture configuration that covers the remaining traffic"], {"counts": {"possible_bypass": len(byp), "possible_pinning": len(pin)}})
    if not ctx.rules.get("sensitive_name_patterns"):
        gap(ctx, "sensitive-name policy", "no sensitive-name pattern file was supplied: name indicators were not produced", [], [], ["a generic external pattern file"])
    srn = ctx.counters.get("storage_names_masked_at_collection", 0)
    if srn:
        gap(ctx, "storage names", f"{srn} storage entry names were masked at collection and cannot be evaluated by name patterns", [], [], ["none required; masking is a privacy measure of the collector"])
    if ctx.counters.get("permission_records_read", 0) == 0:
        gap(ctx, "permission behavior", "no permission inventory was among the supplied evidence: permission behavior was not assessed", [], [], ["a permission inventory collected with the application installed"])
    if not ctx.by_type.get("workflow"):
        gap(ctx, "auth boundaries", "no workflow evidence was supplied: authentication boundaries were not assessed", [], [], ["recorded workflows across the login and gated screens"])


# ================================ reproduction records (existing authorized evidence only) ================================
def rule_reproduced(ctx, rec_file):
    """Reproduced behaviour exists only from an EXISTING, explicitly authorized record. An incomplete, unauthorized, unresolvable or unsupported record is NOT promoted: it becomes a coverage gap."""
    if not rec_file:
        return 0
    d = M.read_json(rec_file); n = 0
    if d.get("schema") != "me.reproduction/1":
        raise ValueError("the reproduction file is not a me.reproduction/1 record")
    rel_ids = {x["id"] for x in ctx.rels}
    for r in d.get("records") or []:
        why = None
        if r.get("authorized") is not True:
            why = "authorized is not true"
        elif not isinstance(r.get("runs"), list) or not r["runs"]:
            why = "no runs are named"
        elif not isinstance(r.get("evidence"), list) or not r["evidence"]:
            why = "no evidence is named"
        elif r.get("subject_model_id") not in ctx.ents and r.get("subject_model_id") not in rel_ids:
            why = "the subject is not in the model"
        elif not str(r.get("behaviour") or "").strip():
            why = "the behaviour is not described"
        else:
            for e in r["evidence"]:
                pth = os.path.join(ctx.root, str(e.get("file")))
                st, _dg = M.resolve_locator(pth, str(e.get("loc"))) if os.path.isfile(pth) else ("file_missing", None)
                if st != "resolved":
                    why = f"an evidence reference does not resolve ({st})"; break
        if why:
            gap(ctx, "reproduction record", f"reproduction record {r.get('id')} was not used: {why}; nothing was promoted to reproduced behaviour", [], [], ["a complete, authorized reproduction record whose evidence resolves"])
            continue
        own = [ctx.own_ref(os.path.relpath(os.path.join(ctx.root, e["file"]), ctx.root), e["loc"]) for e in r["evidence"]]
        emit(ctx, r["rule"] if r.get("rule") in RULES and r.get("rule") != "S7" else "S5", "reproduced_behaviour", "reproduced behaviour", f"behaviour reproduced in {len(r['runs'])} authorized run(s) according to the supplied record: {r.get('behaviour')}",
             {"ids": [r["subject_model_id"]], "labels": [str(r.get("behaviour"))[:80]]}, own, [r["subject_model_id"]], {"runs": [str(x) for x in r["runs"]], "scope_note": "as recorded in the supplied reproduction record"},
             preconditions=[{"text": p.get("text"), "status": p.get("status", "unknown"), "basis": p.get("basis", "reproduction record")} for p in r.get("preconditions") or []],
             impact=r.get("potential_impact") or "If the reproduced behaviour occurs in a deployed build, its effect depends on the preconditions above (conditional).", limitations=["reproduced behaviour is not a classification of impact or severity"], resolving=r.get("resolving_evidence") or [],
             extra={"reproduction": {"id": r.get("id"), "authorized": True, "runs": [str(x) for x in r["runs"]]}}, key=[r.get("id")])
        n += 1
    return n


# ================================ build, write ================================
def load_rules(path):
    if not path:
        return {}
    d = M.read_json(path)
    if d.get("schema") != "me.surface-rules/1":
        raise ValueError("the rules file is not a me.surface-rules/1 file")
    for p in d.get("sensitive_name_patterns") or []:
        re.compile(p["pattern"])
    return d


def build(model_dir, root, out_dir, rules_path=None, reproduction=None, label=None, time_stamp=None, permission_events=None):
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    ctx = Ctx(model_dir, root, load_rules(rules_path)); ctx.counters = {}
    rule_components(ctx); rule_auth(ctx); rule_permissions(ctx); rule_permission_events(ctx, permission_events or []); rule_network(ctx); rule_storage(ctx); rule_coverage(ctx)
    nrep = rule_reproduced(ctx, reproduction)
    return write(ctx, out_dir, label, time_stamp, rules_path, nrep, reproduction)


def write(ctx, out_dir, label, time_stamp, rules_path, nrep, reproduction):
    items = [ctx.items[k] for k in sorted(ctx.items)]; conc = [ctx.concerns[k] for k in sorted(ctx.concerns)]; gaps = [ctx.gaps[k] for k in sorted(ctx.gaps)]
    evs = [ctx.B.evidence[k] for k in sorted(ctx.B.evidence)]
    for e in evs:
        e.pop("inputs", None)
    by_rule = {}
    for r in items + conc:
        by_rule.setdefault(r["rule"], {}).setdefault(r["classification"], 0)
        by_rule[r["rule"]][r["classification"]] += 1
    counts = {"surface_items": len(items), "concern_hypotheses": sum(1 for r in conc if r["classification"] == "concern_hypothesis"), "reproduced_behaviours": sum(1 for r in conc if r["classification"] == "reproduced_behaviour"),
              "coverage_gaps": len(gaps), "by_classification": M._count([{"c": r["classification"]} for r in items + conc], "c"), "by_rule_and_classification": {k: dict(sorted(v.items())) for k, v in sorted(by_rule.items())},
              "results_with_qualifications": sum(1 for r in items + conc if r["qualifications"]), "results_with_unsealed_evidence": sum(1 for r in items + conc if r["seal_basis"] != "sealed_only"),
              "preconditions_by_status": M._count([{"s": p["status"]} for r in conc for p in r.get("preconditions", [])], "s"), "evidence_files": len(evs), "inputs_model_inputs": len(ctx.model["header"]["inputs"]),
              "rule_notes": {"S4_permission_records_read": ctx.counters.get("permission_records_read", 0), "S4_sensitive_or_dangerous_among_them": ctx.counters.get("permission_sensitive_or_dangerous", 0), "S4_event_records_dry_run_not_performed": ctx.counters.get("permission_events_dry_run_not_performed", 0), "S6_storage_names_masked_at_collection": ctx.counters.get("storage_names_masked_at_collection", 0)}}
    header = {"schema": SCHEMA, "label": label, "model": {"label": ctx.model["header"].get("label"), "sha256_model_json": M.sha256_file(os.path.join(ctx.model_dir, "model.json")), "counts": ctx.model["header"]["counts"]}, "rules_file": os.path.basename(rules_path) if rules_path else None,
              "rules": RULES, "classes": {"observed_fact": "a declaration or measurement in a source record; a declaration is not a verified behaviour", "inferred_indicator": "an inference or a name-shape indicator; inherited inference stays inference",
                                          "concern_hypothesis": "a potential concern whose preconditions are not all evidenced; impact is conditional; NOT a proven security finding",
                                          "reproduced_behaviour": "behaviour reproduced in an existing, explicitly authorized reproduction record (none is created by this layer)"}, "counts": counts, "reproduction": {"supplied": bool(reproduction), "records_used": nrep, "statement": ("no reproduction evidence supplied: no result is reproduced behaviour" if not reproduction else f"{nrep} reproduction record(s) used; unusable records are listed as coverage gaps")}, "reproduction_records_used": nrep,
              "standing_statements": ["nothing in this output is classified as a vulnerability", ("no reproduction evidence supplied: no result is reproduced behaviour" if not reproduction else f"reproduction evidence supplied: {nrep} record(s) used"), "the word 'confirmed' is not used as a class: a declaration and a concern are different things", "absence of evidence is never read as safe, unused or not vulnerable",
                                      "no component was invoked, no link opened, no stored value read, no backup extracted and no protected evidence opened", "metadata can be sensitive: review before sharing; not claimed safe to share"]}
    old = os.umask(0o077)                                                  # owner-only: directory 700, files 600
    os.makedirs(out_dir)
    try:
        files = {"surface.json": json.dumps(header, indent=1, sort_keys=True) + "\n"}
        for n, rows in (("surface-items.jsonl", items), ("concern-hypotheses.jsonl", conc), ("evidence.jsonl", evs)):
            files[n] = "".join(canon(r) + "\n" for r in rows)
        files["coverage.json"] = json.dumps({"schema": SCHEMA + "-coverage", "meaning": "what could not be assessed; absence of evidence is not evidence of absence, safety or non-use", "gaps": gaps}, indent=1, sort_keys=True) + "\n"
        files["report.json"] = json.dumps({"schema": SCHEMA + "-report", "counts": counts, "standing_statements": header["standing_statements"], "classes": header["classes"], "surface_item_ids": [r["id"] for r in items], "concern_hypothesis_ids": [r["id"] for r in conc], "coverage_gap_ids": [g["id"] for g in gaps]}, indent=1, sort_keys=True) + "\n"
        files["report.md"] = render_report(header, items, conc, gaps)
        for n, t in files.items():
            with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
                f.write(t)
        info = {"schema": "me.surface-build-info/1", "built_at": time_stamp, "tool_version": TOOL_VERSION, "files": {n: hashlib.sha256(t.encode("utf-8")).hexdigest() for n, t in files.items()}, "note": "the only non-deterministic file"}
        with open(os.path.join(out_dir, "build-info.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(info, indent=1, sort_keys=True) + "\n")
    finally:
        os.umask(old)
    return counts


def _scope(r):
    sc = r.get("identity_scope") or {}
    if sc.get("build"):
        return "build: " + sc["build"]["label"]
    if sc.get("runs"):
        rs = sc["runs"]
        if all(isinstance(x, dict) for x in rs):
            return "runs of: " + ", ".join(sorted({x.get("package") or "unknown package" for x in rs})) + "; build links: " + ", ".join(sorted({x["build_link"] for x in rs}))
        return "runs named in the supplied reproduction record: " + ", ".join(str(x) for x in rs)
    return ", ".join(f"{k}: {v}" for k, v in sc.items() if k in ("package", "device", "run", "series") and v) or "see identity_scope"


def _card(r):
    lines = [f"- **{r['id']}** [{r['classification']}] {r['statement']}", f"  - scope: {_scope(r)}"]
    if r.get("preconditions"):
        lines.append("  - preconditions: " + "; ".join(f"{p['text']} ({p['status']})" for p in r["preconditions"]))
    if r.get("potential_impact"):
        lines.append("  - potential impact: " + r["potential_impact"])
    if r.get("qualifications"):
        lines.append("  - qualifications: " + " | ".join(r["qualifications"]))
    lines.append(f"  - evidence: {len(r['evidence'])} reference(s), {r['seal_basis']}; to resolve: " + "; ".join(r["resolving_evidence"]) if r["resolving_evidence"] else f"  - evidence: {len(r['evidence'])} reference(s), {r['seal_basis']}")
    return "\n".join(lines)


def render_report(header, items, conc, gaps):
    c = header["counts"]
    L = ["# Attack surface report (offline, read-only)", "", "This is an INVENTORY with labelled hypotheses. It is not a list of vulnerabilities and not a security assessment.", ""]
    L += ["## Read this first"] + [f"- {s}" for s in header["standing_statements"]] + [""]
    L += ["## Classes"] + [f"- **{k}**: {v}" for k, v in header["classes"].items()] + [""]
    L += ["## Counts", f"- surface items (observed facts and inferred indicators): {c['surface_items']}", f"- concern hypotheses: {c['concern_hypotheses']}", f"- reproduced behaviours (from supplied authorized records): {c['reproduced_behaviours']}",
          f"- coverage gaps: {c['coverage_gaps']}", f"- by classification: {json.dumps(c['by_classification'], sort_keys=True)}", f"- results with qualifications: {c['results_with_qualifications']}; with unsealed or unverified-seal evidence: {c['results_with_unsealed_evidence']}",
          f"- precondition statuses across hypotheses: {json.dumps(c['preconditions_by_status'], sort_keys=True)}", f"- rule notes: {json.dumps(c['rule_notes'], sort_keys=True)} (zero sensitive permissions among the records read means none was RECORDED, not that none exists)", ""]
    for rule, text in RULES.items():
        sec_i = [r for r in items if r["rule"] == rule]; sec_c = [r for r in conc if r["rule"] == rule]
        if rule == "S4":
            sec_i.sort(key=lambda r: (str(r["identity_scope"].get("package")), str(r["identity_scope"].get("device")), str(r["identity_scope"].get("record_time")), r["id"]))
        if rule == "S7":
            continue
        L += [f"## {rule}: {text}", f"(surface items: {len(sec_i)}; hypotheses: {len(sec_c)})", ""]
        if rule == "S4":
            L += ["Ordered by package, device and time. Each entry is a separate observation of one record: states from different times, devices, installations or packages are never merged and none is called current. A configuration change made by the authorized operation, an answered platform dialog and an inspected dialog are different things and are labelled as such.", ""]
        if sec_i:
            L += ["### Surface items (facts and indicators)"] + [_card(r) for r in sec_i[:40]] + ([f"- ... {len(sec_i) - 40} more in surface-items.jsonl"] if len(sec_i) > 40 else []) + [""]
        if sec_c:
            L += ["### Concern hypotheses (potential concerns to examine; not findings)"] + [_card(r) for r in sec_c[:40]] + [""]
    L += ["## S7: coverage gaps and missing evidence (nothing here means safe, unused or not vulnerable)"] + [f"- **{g['id']}** ({g['area']}) {g['statement']}; to resolve: {'; '.join(g['resolving_evidence'])}" for g in gaps[:80]] + [""]
    L += ["## Tracing", "Every result carries evidence references. `me.py surface trace --surface DIR --root ROOT --id ID` re-resolves them and shows the preconditions and qualifications.", ""]
    return "\n".join(L) + "\n"


# ================================ load, check, trace, query ================================
def load(d):
    out = {"header": M.read_json(os.path.join(d, "surface.json")), "coverage": M.read_json(os.path.join(d, "coverage.json"))}
    for n in ("surface-items", "concern-hypotheses", "evidence"):
        with open(os.path.join(d, n + ".jsonl"), encoding="utf-8") as f:
            out[n] = [json.loads(l) for l in f if l.strip()]
    return out


def check(surface_dir, root=None, evidence=True, model_dir=None):
    problems = []
    try:
        s = load(surface_dir); info = M.read_json(os.path.join(surface_dir, "build-info.json"))
    except (OSError, ValueError) as e:
        return {"ok": False, "problems": [f"cannot read the surface output ({type(e).__name__})"]}
    if s["header"].get("schema") != SCHEMA:
        problems.append("wrong or missing schema")
    for n, h in (info.get("files") or {}).items():
        p = os.path.join(surface_dir, n)
        if not os.path.isfile(p) or M.sha256_file(p) != h:
            problems.append(f"{n}: changed since the build")
    rows = s["surface-items"] + s["concern-hypotheses"]
    seen = set(); evs = {v["id"]: v for v in s["evidence"]}
    for r in rows:
        i = r.get("id")
        if i in seen:
            problems.append(f"duplicate id {i}")
        seen.add(i)
        cls = r.get("classification")
        if cls not in CLASSES:
            problems.append(f"{i}: invalid classification {cls}"); continue
        if r.get("rule") not in RULES or r["rule"] == "S7":
            problems.append(f"{i}: unknown rule")
        if cls in ("observed_fact", "inferred_indicator") and r in s["concern-hypotheses"]:
            problems.append(f"{i}: a surface item in the concern file")
        if cls in ("concern_hypothesis", "reproduced_behaviour") and r in s["surface-items"]:
            problems.append(f"{i}: a concern in the surface-item file")
        if not r.get("evidence"):
            problems.append(f"{i}: a result without evidence")
        for x in r.get("evidence") or []:
            if x.get("e") not in evs:
                problems.append(f"{i}: evidence reference to an unknown evidence record")
        if cls == "observed_fact" and (r.get("preconditions") or r.get("potential_impact")):
            problems.append(f"{i}: an observed fact must carry neither preconditions nor impact")
        if cls == "inferred_indicator" and not r.get("inferred_from"):
            problems.append(f"{i}: an inferred indicator must name what it is inferred from")
        if cls in ("concern_hypothesis", "reproduced_behaviour"):
            pre = r.get("preconditions") or []
            if cls == "concern_hypothesis" and not pre:
                problems.append(f"{i}: a concern hypothesis without preconditions")
            for p in pre:
                if p.get("status") not in PRECOND:
                    problems.append(f"{i}: invalid precondition status {p.get('status')}")
            imp = r.get("potential_impact") or ""
            if not re.match(r"(?i)^if\b", imp):
                problems.append(f"{i}: the potential impact must be conditional")
            if cls == "concern_hypothesis" and r.get("reproduction"):
                problems.append(f"{i}: a hypothesis must not carry a reproduction record")
            if cls == "reproduced_behaviour" and (r.get("reproduction") or {}).get("authorized") is not True:
                problems.append(f"{i}: reproduced behaviour needs an authorized reproduction record")
        for field, text in all_texts(r):
            v = claim_violations(text)
            if v:
                problems.append(f"{i}: the {field} makes an unsupported claim ({', '.join(sorted(set(v)))}): vulnerability, confirmation, proof, safety or non-use may be mentioned only as a limitation (negated or quoted)")
        if (r.get("qualifications") or any(p.get("status") != "supported" for p in r.get("preconditions") or [])) and not r.get("resolving_evidence"):
            problems.append(f"{i}: uncertainty without a statement of what would resolve it")
        seals = {evs[x["e"]]["seal"]["state"] for x in r.get("evidence") or [] if x.get("e") in evs}
        if (seals <= {"sealed_verified"}) != (r.get("seal_basis") == "sealed_only"):
            problems.append(f"{i}: the seal basis does not follow from the evidence seals")
        if r.get("seal_basis") != "sealed_only" and not any("not integrity-verified" in q for q in r.get("qualifications") or []):
            problems.append(f"{i}: unsealed evidence is not visible in the qualifications")
        if not r.get("limitations") or not r.get("identity_scope"):
            problems.append(f"{i}: limitations and identity scope are required")
    for g in s["coverage"]["gaps"]:
        for t in (g.get("statement"), g.get("meaning")):
            if claim_violations(t):
                problems.append(f"{g.get('id')}: a coverage gap makes an unsupported claim ({', '.join(claim_violations(t))})")
        if not g.get("resolving_evidence") or "not evidence of absence" not in (g.get("meaning") or ""):
            problems.append(f"{g.get('id')}: a coverage gap needs its resolving evidence and the absence statement")
    nrep = sum(1 for r in s["concern-hypotheses"] if r.get("classification") == "reproduced_behaviour")
    rp = s["header"].get("reproduction") or {}
    if nrep != rp.get("records_used") or (nrep and not rp.get("supplied")):
        problems.append("reproduced behaviour is not backed by the reproduction statement of the header (supplied, records used)")
    if not nrep and "no reproduction evidence supplied" not in " ".join(s["header"].get("standing_statements") or []) and not rp.get("supplied"):
        problems.append("the header does not state that no reproduction evidence was supplied")
    for r in rows:
        f = r.get("facts") or {}
        if f.get("kind_of_record") == "operation" and r.get("model_link") != "none":
            problems.append(f"{r['id']}: a result read directly from an operation record must state that it has no model link")
        if f.get("event") == "configuration_change" and "not behaviour of the application" not in r.get("statement", ""):
            problems.append(f"{r['id']}: a configuration change must say it is not behaviour of the application")
    c = s["header"]["counts"]
    if c["surface_items"] != len(s["surface-items"]) or c["concern_hypotheses"] + c["reproduced_behaviours"] != len(s["concern-hypotheses"]) or c["coverage_gaps"] != len(s["coverage"]["gaps"]):
        problems.append("the counts differ from the files")
    if M.sha256_file(os.path.join(surface_dir, "report.md")) != info["files"].get("report.md"):
        problems.append("report.md changed")
    blob = "\n".join(canon(r) for r in rows)
    for kind, rx in R.TOKEN_PATTERNS:
        if kind in ("long_hex", "masked_password", "long_b64"):
            continue
        if rx.search(blob):
            problems.append(f"a secret-shaped string ({kind}) in the results: heuristic check")
    for r in rows:
        for k in r:
            if k in M.FORBIDDEN_KEYS:
                problems.append(f"{r.get('id')}: field {k} is not allowed")
    if model_dir:
        try:
            mh = M.read_json(os.path.join(model_dir, "model.json"))
            if M.sha256_file(os.path.join(model_dir, "model.json")) != s["header"]["model"]["sha256_model_json"]:
                problems.append("the model differs from the one the output was built from")
            mids = {e["id"] for e in M.load_model(model_dir)["entities"]} | {r["id"] for r in M.load_model(model_dir)["relationships"]}
            for r in rows:
                for m_ in r.get("model_refs") or []:
                    if m_ not in mids:
                        problems.append(f"{r['id']}: model reference {m_} does not exist")
        except (OSError, ValueError):
            problems.append("the model could not be read")
    ev_stats = {}
    if evidence and root:
        ev_stats = {"references": 0, "resolved": 0, "unresolved": 0}
        fs = {}
        for i, v in evs.items():
            p = os.path.join(os.path.abspath(root), v["file"])
            fs[i] = os.path.isfile(p) and M.sha256_file(p) == v["sha256"]
        for r in rows:
            for x in r.get("evidence") or []:
                ev_stats["references"] += 1
                v = evs.get(x["e"])
                ok = False
                if v and fs.get(x["e"]):
                    st, dg = M.resolve_locator(os.path.join(os.path.abspath(root), v["file"]), x["loc"]); ok = st == "resolved" and dg == x.get("digest")
                ev_stats["resolved" if ok else "unresolved"] += 1
        if ev_stats["unresolved"]:
            problems.append(f"{ev_stats['unresolved']} evidence references are unresolved: the results that rely on them are not verified")
    if root and model_dir:
        try:
            mh = M.read_json(os.path.join(model_dir, "model.json")); vals = set()
            for inp in mh.get("inputs") or []:
                if inp.get("kind") == "run":
                    vals |= PV.typed_values_of_run_dir(os.path.join(os.path.abspath(root), inp["path"]))
            for fn_, c_ in PV.scan_dir(surface_dir, vals).items():
                problems.append(f"{fn_}: {c_} value(s) that a source run records as typed are present in this surface file")
        except (OSError, ValueError):
            pass
    return {"ok": not problems, "problems": problems[:100], "problem_count": len(problems), "counts": c, "evidence": ev_stats,
            "meaning_of_ok": "no consistency error was found: classes are separate, hypotheses carry conditional impact and statused preconditions, uncertainty names what would resolve it, no banned wording, unsealed evidence is visible. It does NOT mean the surface is complete, that any hypothesis is true, that identity is verified, or that anything is safe, unused or not vulnerable."}


def trace(surface_dir, target, root):
    s = load(surface_dir)
    rows = {r["id"]: r for r in s["surface-items"] + s["concern-hypotheses"]}; gaps = {g["id"]: g for g in s["coverage"]["gaps"]}
    evs = {v["id"]: v for v in s["evidence"]}
    r = rows.get(target) or gaps.get(target)
    if r is None:
        return {"ok": False, "error": "no result or coverage gap has that id"}
    out = []
    for x in r.get("evidence") or []:
        v = evs.get(x["e"])
        if v is None:
            out.append({"loc": x["loc"], "status": "unknown_evidence"}); continue
        p = os.path.join(os.path.abspath(root), v["file"])
        if not os.path.isfile(p): st = "file_missing"
        elif M.sha256_file(p) != v["sha256"]: st = "file_changed"
        else:
            s2, dg = M.resolve_locator(p, x["loc"]); st = s2 if s2 != "resolved" else ("resolved" if dg == x.get("digest") else "digest_mismatch")
        out.append({"file": v["file"], "loc": x["loc"], "status": st, "seal": v["seal"]["state"]})
    res = {"ok": True, "id": target, "evidence": out, "evidence_resolved": bool(out) and all(e["status"] == "resolved" for e in out)}
    if target in rows:
        res.update({"rule": r["rule"], "classification": r["classification"], "statement": r["statement"], "qualifications": r["qualifications"], "limitations": r["limitations"], "resolving_evidence": r["resolving_evidence"], "identity_scope": r["identity_scope"],
                    "attribution": r.get("attribution"), "seal_basis": r["seal_basis"], "model_refs": r["model_refs"], "preconditions": r.get("preconditions"), "potential_impact": r.get("potential_impact"), "inferred_from": r.get("inferred_from")})
    else:
        res.update({"rule": "S7", "classification": "coverage_gap", "statement": r["statement"], "resolving_evidence": r["resolving_evidence"], "meaning": r["meaning"]})
    res["note"] = ("the referenced records exist with the recorded digests; this does not make the result true or a finding: its class and preconditions say how far it is supported" if res["evidence_resolved"] else "evidence NOT fully resolved: the result must not be presented as supported")
    return res


def query(surface_dir, rule=None, classification=None, category=None, qualified=None, seal_basis=None, limit=50):
    s = load(surface_dir)
    rows = s["surface-items"] + s["concern-hypotheses"]
    if rule: rows = [r for r in rows if r["rule"] == rule]
    if classification: rows = [r for r in rows if r["classification"] == classification]
    if category: rows = [r for r in rows if r["category"] == category]
    if qualified is not None: rows = [r for r in rows if bool(r["qualifications"]) == qualified]
    if seal_basis: rows = [r for r in rows if r["seal_basis"] == seal_basis]
    return {"ok": True, "total": len(rows), "results": [{"id": r["id"], "rule": r["rule"], "classification": r["classification"], "category": r["category"], "statement": r["statement"], "qualified": bool(r["qualifications"]), "seal_basis": r["seal_basis"]} for r in rows[:limit]]}
