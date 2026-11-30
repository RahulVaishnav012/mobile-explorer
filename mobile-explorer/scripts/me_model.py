"""Phase 12: an application-independent relationship model that LINKS existing ME evidence (runs, platform, permission, storage, workflow, network and
static-analysis records). Offline and read-only on every input; writes only into a NEW directory. Standard library plus the existing me_report (integrity check)
and me_redact (secret shapes). No application, host or UI assumption is built in.

Files written (JSON / JSONL, deterministic: no timestamp, no absolute path):
  model.json            header: schema, documented identity keys and rules, the input manifest (every input with hash and seal status), counts, limitations, privacy
  entities.jsonl        stable identity only: id, type, key (the canonical identity key), label, attributes that do not change with observation, evidence references
  relationships.jsonl   typed links: state (observed | inferred | unverified), qualified + qualifications, scope, claim, evidence references, rule and premises when inferred
  observations.jsonl    what changes with time: values with timestamps and a value state (present | absent | not_observed | unknown | unsupported), always with evidence
  evidence.jsonl        one record per evidence FILE used: sha256, bytes, seal status (sealed_verified, sealed_mismatch, sealed_run_unlisted, unsealed, ...)
  contradictions.jsonl  conflicting statements kept visible (never resolved by dropping one)
  unresolved.jsonl      links that could not be made, with the reason (missing identity, missing input)
  build-info.json       the only non-deterministic file: build time and tool version, and the sha256 of every other file
Identity: ids are `type:` + sha256 of the canonical JSON of [type, key] (first 16 hex digits). Run-local identifiers (state, action) are keyed with their run. Nothing is
merged because names or labels look alike; two records are the same entity only when their documented canonical key is equal. A record with missing identity
information produces a SEPARATE weaker entity and a qualified `possibly_same_as` link, never a silent merge.
Privacy: the model holds identifiers, names, counts and evidence references. It never copies request or response bodies, headers, credentials, tokens, stored
values or keys, and it never opens protected evidence (protected flows are referenced by id only). Metadata can still be sensitive: nothing here is claimed safe to share."""
import me_privacy as PV
import datetime, hashlib, json, os, re
import me_report as RP
import me_redact as R

SCHEMA = "me.model/1"
TOOL_VERSION = 1
STATES = ("observed", "inferred", "unverified")
VALUE_STATES = ("present", "absent", "not_observed", "unknown", "unsupported")
ANY = "*"

# documented canonical identity keys: the fields of the key, in order; every other field is an attribute or an observation
ENTITY_TYPES = {
    "app": (("package",), "an application package name"),
    "app_build": (("package", "apk_sha256", "version_code", "version_name"), "one build: with an apk hash the hash identifies it; without one, package and version only (a weaker, separate identity)"),
    "device": (("serial", "model", "sdk", "abi"), "a device as identified by serial and the properties recorded; unknown properties are null (a weaker, separate identity)"),
    "run": (("run_id",), "one ME run (its own run id)"),
    "state": (("run", "state"), "a state of one run; run-local, never merged with another run's state"),
    "action": (("run", "action"), "an action of one run; run-local"),
    "activity": (("package", "class"), "a runtime activity class name of a package"),
    "component": (("build", "kind", "name"), "a component declared in the manifest of one build"),
    "permission": (("name",), "a permission name"),
    "endpoint": (("scheme", "host", "port", "method", "path_pattern"), "an endpoint exactly as observed (the normalized pattern is part of the key); not the application's API"),
    "static_reference": (("build", "ref_kind", "scheme", "host", "port", "path"), "a URL, path string or pattern found in the files of one build (static presence only: not a request, not an API, not proof of use)"),
    "storage_snapshot": (("package", "serial", "series", "label"), "one storage snapshot"),
    "storage_item": (("package", "area", "path"), "a stored file or directory entry (name and metadata only)"),
    "storage_diff": (("package", "before", "after"), "a comparison of two snapshots"),
    "workflow": (("workflow",), "a recorded workflow (its id)"),
    "security_observation": (("id",), "PLACEHOLDER (Phase 13): a link point only; nothing is classified here"),
    "qa_test": (("id",), "PLACEHOLDER (Phase 14): a link point only"),
}
# relationship types: allowed (from types, to types), whether endpoints may belong to different scopes, and the allowed states
REL_TYPES = {
    "build_of": (("app_build",), ("app",), False, ("observed",)),
    "build_on_device": (("app_build",), ("device",), False, ("observed",)),
    "component_of_build": (("component",), ("app_build",), False, ("observed",)),
    "build_declares_permission": (("app_build",), ("permission",), False, ("observed",)),
    "run_on_device": (("run",), ("device",), False, ("observed",)),
    "run_possibly_of_build": (("run",), ("app_build",), True, ("unverified",)),
    "run_of_build": (("run",), ("app_build",), True, ("inferred",)),
    "static_reference_in_build": (("static_reference",), ("app_build",), False, ("observed",)),
    "static_reference_matches_endpoint": (("static_reference",), ("endpoint",), True, ("inferred",)),
    "state_in_run": (("state",), ("run",), False, ("observed",)),
    "action_in_run": (("action",), ("run",), False, ("observed",)),
    "action_from_state": (("action",), ("state",), False, ("observed",)),
    "action_to_state": (("action",), ("state",), False, ("observed",)),
    "state_in_activity": (("state",), ("activity",), False, ("observed",)),
    "run_observed_endpoint": (("run",), ("endpoint",), False, ("observed",)),
    "action_timing_overlaps_endpoint": (("action",), ("endpoint",), False, ("observed",)),
    "app_permission_state": (("app",), ("permission",), False, ("observed",)),
    "snapshot_lists_item": (("storage_snapshot",), ("storage_item",), False, ("observed",)),
    "diff_compares": (("storage_diff",), ("storage_snapshot",), False, ("observed",)),
    "diff_reports_change": (("storage_diff",), ("storage_item",), False, ("observed",)),
    "diff_references_action": (("storage_diff",), ("action",), False, ("observed",)),
    "workflow_has_action": (("workflow",), ("action",), False, ("observed",)),
    "possibly_same_as": (("app_build", "device"), ("app_build", "device"), True, ("unverified",)),
    "activity_matches_component": (("activity",), ("component",), True, ("inferred",)),
    "equivalent_by_fingerprint": (("state",), ("state",), True, ("inferred",)),
    "concerns": (("security_observation", "qa_test"), (ANY,), True, ("observed", "inferred", "unverified")),
    "supports": (("security_observation", "qa_test"), ("evidence",), True, ("observed", "inferred", "unverified")),
}
RULES = {
    "R0": "identity qualification: two records with the same package (builds) or serial (devices) whose known identity fields do not conflict and where at least one has unknown fields are linked `possibly_same_as` (unverified, qualified); conflicting fields are NOT linked and are recorded as a contradiction",
    "R1": "a runtime activity and a manifest component are linked when the activity's package equals the component build's package and the class names are exactly equal; inferred, qualified because the run's build is not verified equal to the component's build",
    "R3": "a static reference and an observed endpoint are linked when the application package is the same and the text matches by an explicit class: exact (scheme, host, port and path equal), pattern (host and port equal, literal path segments equal, a static placeholder segment matches one segment), path_only (a static path string without host equal to or matching the endpoint path), host_only (host and port equal, path different or absent); inferred; qualified when the observing run is not chained to the static build or the endpoint's attribution to the application is not established; never a statement that code issued the request, and an unmatched static reference is not claimed unused",
    "R4": "a run is linked to a build when an identity record with the apk hash exists on the same device at or before the run's start, a later record exists at or after its end, every loaded record of that device between them carries the same installation marker (install path token where recorded, and last-update time), and no record contradicts; inferred, with the stated uncertainty (the marker is an Android installation property, not a recorded guarantee, and only the loaded records are considered)",
    "R2": "two states of different runs with the same package and the same me.fp family fingerprint are linked `equivalent_by_fingerprint`; inferred, qualified (different runs, devices and builds are not merged; the entities stay separate)",
}
LIMITATIONS = (
    "The model links what the supplied records say; it adds no observation. An association is never causation: timing and declared references stay marked as such.",
    "Run-local ids are scoped to their run; builds and devices with missing identity are separate entities with qualified links, not merged.",
    "Metadata can be sensitive (names, hosts, paths, counts, timestamps); the model is not claimed safe to share and needs privacy review.",
    "Protected network evidence is referenced by flow id only and was not opened; bodies, headers, values and keys are never copied.",
    "Evidence status 'resolved' means the referenced record still exists and has the recorded digest; it does not mean the claim is true.",
    "Absent, not observed, unknown and unsupported are different statements; a missing record is never read as 'absent'.",
    "Zero consistency errors from `check` means the model is internally consistent; it does not mean identity is verified, coverage is exhaustive, or any association is causation.",
    "Sealing or hashing a derived model does not retrospectively verify its unsealed inputs; their current digests and stated sources are recorded.")
MATCH_CLASSES = ("exact", "pattern", "path_only", "host_only")
FORBIDDEN_KEYS = {"body", "bodies", "request_body", "response_body", "headers", "request_headers", "response_headers", "cookie", "cookies", "password", "token", "secret", "authorization", "private_key", "query_values"}


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def d16(o):
    return hashlib.sha256(canon(o).encode("utf-8")).hexdigest()[:16]


def eid(typ, key):
    return f"{typ}:{d16([typ, key])}"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ptr_get(doc, ptr):
    """JSON pointer lookup; returns (found, value)."""
    cur = doc
    if ptr in ("", "/"):
        return True, cur
    for tok in ptr.lstrip("/").split("/"):
        tok = tok.replace("~1", "/").replace("~0", "~")
        try:
            cur = cur[int(tok)] if isinstance(cur, list) else cur[tok]
        except (KeyError, IndexError, ValueError, TypeError):
            return False, None
    return True, cur


def resolve_locator(path, loc):
    """-> (status, digest). status: resolved | file_missing | locator_unresolved | protected_not_opened. Opens only the named file."""
    if loc.startswith("flow:"):
        return "protected_not_opened", None
    if not os.path.isfile(path):
        return "file_missing", None
    try:
        if loc == "file":
            return "resolved", sha256_file(path)[:16]
        if loc.startswith("jsonl:"):
            n = int(loc[6:])
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    if i == n:
                        return "resolved", d16(json.loads(line))
            return "locator_unresolved", None
        if loc.startswith("json:"):
            ok, v = ptr_get(read_json(path), loc[5:])
            return ("resolved", d16(v)) if ok else ("locator_unresolved", None)
    except (OSError, ValueError):
        return "locator_unresolved", None
    return "locator_unresolved", None


class Builder:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.entities, self.rels, self.obs, self.evidence = {}, {}, {}, {}
        self.contradictions, self.unresolved, self.inputs = [], [], []
        self.sens_by_input = {}              # input -> number of values the run records as typed (sensitive SOURCE evidence)
        self.comparisons = []                # existing static/runtime comparison records (static-compare inputs)
        self.identities = []                 # identity records: {device, build, kind, input}
        self._seal_cache, self._runs = {}, {}
        self.run_by_dir = {}                 # run dir (relative) -> run entity id
        self.run_dir_of = {}                 # run id -> run dir (relative)
        self.cur = None                      # current input id
        self.summary = {}
        self.counters = {}

    # ---- paths, evidence, seals ----
    def rel(self, p):
        return os.path.relpath(os.path.abspath(p), self.root).replace(os.sep, "/")

    def seal_of(self, path):
        d = os.path.dirname(os.path.abspath(path))
        for _ in range(8):
            if os.path.isfile(os.path.join(d, "integrity.json")):
                try:
                    irec = read_json(os.path.join(d, "integrity.json"))
                except (OSError, ValueError):
                    irec = {}
                if irec.get("schema") == "me.static-integrity/1":          # the second existing integrity record: hashes of the files of a static analysis
                    rel = os.path.relpath(os.path.abspath(path), d).replace(os.sep, "/")
                    want = (irec.get("files_sha256") or {}).get(rel)
                    st = "sealed_run_unlisted" if want is None else ("sealed_verified" if want == sha256_file(path) else "sealed_mismatch")
                    return {"state": st, "run_dir": self.rel(d), "record": "me.static-integrity/1"}
                if d not in self._seal_cache:
                    self._seal_cache[d] = RP.verify_run(d)
                v = self._seal_cache[d]; rel = os.path.relpath(os.path.abspath(path), d).replace(os.sep, "/")
                if not v.get("verified"):
                    return {"state": "seal_unreadable", "run_dir": self.rel(d)}
                if rel in v["changed"]:
                    return {"state": "sealed_mismatch", "run_dir": self.rel(d)}
                if rel in v["missing"]:
                    return {"state": "sealed_missing", "run_dir": self.rel(d)}
                if rel in v["unlisted"]:
                    return {"state": "sealed_run_unlisted", "run_dir": self.rel(d)}
                return {"state": "sealed_verified", "run_dir": self.rel(d)}
            if d == self.root or os.path.dirname(d) == d:
                break
            d = os.path.dirname(d)
        return {"state": "unsealed", "run_dir": None}

    def ev(self, path):
        rel = self.rel(path)
        eidv = "evidence:" + sha256_file(path)[:16] if os.path.isfile(path) else "evidence:missing-" + d16(rel)
        if eidv not in self.evidence:
            rec = {"id": eidv, "file": rel, "sha256": sha256_file(path) if os.path.isfile(path) else None, "bytes": os.path.getsize(path) if os.path.isfile(path) else None, "seal": self.seal_of(path), "inputs": []}
            self.evidence[eidv] = rec
        if self.cur and self.cur not in self.evidence[eidv]["inputs"]:
            self.evidence[eidv]["inputs"].append(self.cur)
        return eidv

    def ref(self, path, loc, value=None):
        """An evidence reference: the file, a locator inside it and the digest of the referenced value."""
        if loc.startswith("flow:"):
            return {"e": self.ev(path), "loc": loc, "digest": None, "protected": True}
        status, dg = resolve_locator(path, loc)
        return {"e": self.ev(path), "loc": loc, "digest": dg if value is None else d16(value)}

    # ---- entities, relationships, observations ----
    def entity(self, typ, key, attrs=None, ref=None, label=None, placeholder=False):
        fields = ENTITY_TYPES[typ][0]
        key = {k: key.get(k) for k in fields}
        i = eid(typ, key)
        e = self.entities.setdefault(i, {"id": i, "type": typ, "key": key, "label": label or typ, "attributes": {}, "evidence": [], "placeholder": bool(placeholder)})
        for k, v in sorted((attrs or {}).items()):
            if k in e["attributes"] and e["attributes"][k] != v:
                self.contradictions.append({"kind": "attribute_conflict", "subject": i, "attribute": k, "values": [{"value": e["attributes"][k], "evidence": e["_a_ev"].get(k)}, {"value": v, "evidence": ref}], "note": "kept visible; the first value stays in the attribute"})
            elif k not in e["attributes"]:
                e["attributes"][k] = v
                e.setdefault("_a_ev", {})[k] = ref
        e.setdefault("_a_ev", {})
        if ref and ref not in e["evidence"]:
            e["evidence"].append(ref)
        return i

    def rel_add(self, typ, a, b, state="observed", claim=None, refs=None, scope=None, qualifications=None, rule=None, premises=None, text=None, uncertainty=None):
        scope = scope or {}
        i = "rel:" + d16([typ, a, b, scope])
        r = self.rels.get(i)
        if r is None:
            r = self.rels[i] = {"id": i, "type": typ, "from": a, "to": b, "state": state, "qualified": bool(qualifications), "qualifications": sorted(set(qualifications or [])), "scope": scope, "claim": claim or {}, "evidence": [], "text": text or typ}
            if rule:
                r["rule"] = rule; r["premises"] = sorted(premises or [])
            if uncertainty:
                r["uncertainty"] = list(uncertainty)
        else:
            if (claim or {}) != r["claim"] and claim:
                self.contradictions.append({"kind": "claim_conflict", "subject": i, "values": [{"value": r["claim"], "evidence": r["evidence"][:1]}, {"value": claim, "evidence": (refs or [])[:1]}], "note": "kept visible; the first claim stays"})
            if qualifications:
                r["qualifications"] = sorted(set(r["qualifications"]) | set(qualifications)); r["qualified"] = True
        for x in refs or []:
            if x not in r["evidence"]:
                r["evidence"].append(x)
        return i

    def observe(self, subject, kind, value, value_state="present", ts=None, ts_basis=None, refs=None, note=None):
        i = "obs:" + d16([subject, kind, ts, value, [x["e"] + x["loc"] for x in (refs or [])]])
        if i not in self.obs:
            self.obs[i] = {"id": i, "subject": subject, "kind": kind, "value": value, "value_state": value_state, "ts": ts, "ts_basis": ts_basis, "evidence": list(refs or []), **({"note": note} if note else {})}
        return i

    def unresolved_add(self, kind, subject, reason, **extra):
        self.unresolved.append({"kind": kind, "subject": subject, "reason": reason, **extra})


# ================================ loaders ================================
def _device_key(props=None, serial=None):
    props = props or {}
    return {"serial": serial, "model": props.get("model"), "sdk": (str(props["sdk"]) if props.get("sdk") not in (None, "") else None), "abi": props.get("abi")}


def _is_input_id(b, kind, path):
    return f"{kind}:{b.rel(path)}"


def load_run(b, path):
    mp = os.path.join(path, "manifest.json")
    man = read_json(mp); rid = man["run_id"]
    mref = b.ref(mp, "json:/")
    run = b.entity("run", {"run_id": rid}, {"engine": man.get("engine"), "mode": man.get("mode"), "command": man.get("command"), "status": man.get("status"), "package": (man.get("target") or {}).get("package")}, mref, label=f"run {rid}")
    b.run_by_dir[b.rel(path)] = run; b.run_dir_of[rid] = b.rel(path)
    b.observe(run, "run_times", {"started": man.get("started_at"), "finished": man.get("finished_at")}, ts=man.get("started_at"), ts_basis="run manifest", refs=[mref])
    pkg = (man.get("target") or {}).get("package")
    app = b.entity("app", {"package": pkg}, {}, mref, label=f"app {pkg}") if pkg else None
    dev = man.get("device") or {}
    dp = os.path.join(path, "device", "device.json")
    if os.path.isfile(dp):
        d = read_json(dp); dref = b.ref(dp, "json:/")
    else:
        d, dref = dev, mref
    serial = d.get("serial")
    if serial:
        pr = d.get("props") or {}
        dk = _device_key({"model": pr.get("ro.product.model"), "sdk": pr.get("ro.build.version.sdk"), "abi": pr.get("ro.product.cpu.abi")}, serial)
        devid = b.entity("device", dk, {"android_release": pr.get("ro.build.version.release")}, dref, label=f"device {serial}")
        b.rel_add("run_on_device", run, devid, "observed", {}, [dref], {"run": run}, text=f"run {rid} ran on device {serial}")
    else:
        devid = None; b.unresolved_add("run_device", run, "the run records no device serial")
    b.identities.append({"kind": "run", "run": run, "device": devid, "package": pkg, "start": man.get("started_at"), "finish": man.get("finished_at"), "input": b.cur})
    # states
    sd = os.path.join(path, "states")
    cap_ts = {}
    cd = os.path.join(path, "captures")
    if os.path.isdir(cd):
        for f in sorted(os.listdir(cd)):
            if f.endswith(".json"):
                try:
                    c = read_json(os.path.join(cd, f)); cap_ts[c["id"]] = c.get("ts")
                except (ValueError, KeyError):
                    pass
    state_ids = {}
    if os.path.isdir(sd):
        for f in sorted(os.listdir(sd)):
            if not f.endswith(".json"):
                continue
            sp = os.path.join(sd, f); st = read_json(sp); sref = b.ref(sp, "json:/")
            fp = (st.get("fingerprints") or {})
            sid = b.entity("state", {"run": rid, "state": st["id"]}, {"family": st.get("family"), "package": st.get("package"), "activity": st.get("activity"), "fp_scheme": fp.get("scheme")}, sref, label=f"state {st['id']} of run {rid}")
            state_ids[st["id"]] = sid
            b.rel_add("state_in_run", sid, run, "observed", {}, [sref], {"run": run}, text=f"state {st['id']} belongs to run {rid}")
            if st.get("activity"):
                act = b.entity("activity", {"package": st.get("package"), "class": st["activity"]}, {}, sref, label=f"activity {st['activity']}")
                b.rel_add("state_in_activity", sid, act, "observed", {}, [sref], {"run": run}, text=f"state {st['id']} of run {rid} is shown in activity {st['activity']}")
            cs = st.get("captures") or []
            ts = cap_ts.get(cs[0]) if cs else None
            b.observe(sid, "first_capture", {"capture": cs[0] if cs else None}, "present" if cs else "not_observed", ts=ts, ts_basis="capture record", refs=[sref])
    # actions
    tvals = PV.typed_values_of_run_dir(path)
    b.sens_by_input[b.cur] = len(tvals)
    ap = os.path.join(path, "actions", "actions.jsonl")
    action_ids = {}
    if os.path.isfile(ap):
        with open(ap, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                a = json.loads(line); aref = b.ref(ap, f"jsonl:{n}")
                el = a.get("element") or {}
                typed = a.get("type") in ("type", "input", "set_text", "send_keys", "clear", "fill")
                attrs = {"type": a.get("type"), "element_key": el.get("key"), "element_class": el.get("class"), "element_resource_id": el.get("resource_id") or None}
                lab = el.get("label")
                withheld = typed or bool(PV.EDITABLE_CLASS.search(el.get("class") or "")) or (bool(lab) and any(v in lab or lab in v for v in tvals if len(v) >= 3))
                if lab and not withheld:
                    attrs["element_label"] = lab
                elif lab or typed:
                    attrs["element_label_withheld"] = "editable field or a value typed in the run: its label can be what was typed"       # identity stays: class, resource id and key
                aid = b.entity("action", {"run": rid, "action": a["id"]}, attrs, aref, label=f"action {a['id']} ({a.get('type')}) of run {rid}")
                action_ids[a["id"]] = aid
                b.rel_add("action_in_run", aid, run, "observed", {}, [aref], {"run": run}, text=f"action {a['id']} belongs to run {rid}")
                b.observe(aid, "executed", {"outcome": a.get("outcome")}, "present", ts=a.get("t"), ts_basis="actions.jsonl t", refs=[aref])
                for k, rt in (("from", "action_from_state"), ("to", "action_to_state")):
                    if a.get(k) and a[k] in state_ids:
                        b.rel_add(rt, aid, state_ids[a[k]], "observed", {}, [aref], {"run": run}, text=f"action {a['id']} {'started in' if k == 'from' else 'led to'} state {a[k]}")
                    elif a.get(k):
                        b.unresolved_add(rt, aid, f"state {a[k]} has no record in the run")
    # network (current schemas: me.api-inventory/1, me.network.correlation/2, me.network/2)
    nw = os.path.join(path, "network", "network.json")
    net = read_json(nw) if os.path.isfile(nw) else {}
    nref = b.ref(nw, "json:/") if net else None
    if net:
        lim = net.get("limitations") or []
        b.observe(run, "network_capture_limitations", {"limitations": lim}, "present", ts=net.get("collected_at"), ts_basis="network record collected_at", refs=[b.ref(nw, "json:/limitations")], note="the source's own limitation statements, carried unchanged")
        ck = net.get("clock") or {}
        b.observe(run, "network_clock_basis", {"offset_s": ck.get("offset_s"), "uncertainty_s": ck.get("uncertainty_s"), "samples": ck.get("samples"), "definition": ck.get("definition")}, "present" if ck else "unknown", ts=net.get("collected_at"), ts_basis="network record collected_at", refs=[b.ref(nw, "json:/clock")])
    ip = os.path.join(path, "network", "api-inventory.json")
    ep_by_flow, ep_by_event = {}, {}
    ep_paths = {}
    if os.path.isfile(ip):
        inv = read_json(ip)
        for n, e in enumerate(inv.get("endpoints", [])):
            if e.get("kind") != "observed" and e.get("kind") is not None and "host" not in e:
                continue
            ref_ = b.ref(ip, f"json:/endpoints/{n}")
            ek = {"scheme": e.get("scheme"), "host": e.get("host"), "port": e.get("port"), "method": e.get("method"), "path_pattern": e.get("path_pattern")}
            epid = b.entity("endpoint", ek, {"content_class": e.get("content_class")}, ref_, label=f"endpoint {e.get('method')} {e.get('scheme')}://{e.get('host')}{e.get('path_pattern')}")
            flows = list(e.get("evidence_flows") or []); events = list(e.get("evidence_events") or [])
            for f_ in flows: ep_by_flow[f_] = epid
            for v_ in events: ep_by_event[v_] = epid
            fl = os.path.join(path, "network", "flows.jsonl")
            prot = [b.ref(fl, "flow:" + f_) for f_ in flows[:50]] if flows else []
            rid_ = b.rel_add("run_observed_endpoint", run, epid, "observed", {"kind": e.get("kind"), "attribution": e.get("attribution"), "observed_paths": list(e.get("observed_paths") or [])[:20], "protected_flow_ids": flows[:50], "flow_count": len(flows)}, [ref_] + prot, {"run": run},
                             text=f"run {rid} observed {e.get('method')} {e.get('host')} (attribution as recorded: {json.dumps(e.get('attribution'), sort_keys=True)})")
            b.observe(rid_, "exchange_counts", {"requests": e.get("request_count"), "responses": e.get("response_count"), "status_codes": e.get("status_codes"), "failures": len(e.get("failures") or []) if isinstance(e.get("failures"), list) else e.get("failures")}, "present", ts=None, ts_basis="run total", refs=[ref_])
    cp = os.path.join(path, "network", "correlation.json")
    if os.path.isfile(cp):
        cor = read_json(cp)
        par = cor.get("parameters") or {}
        chains = {}
        for c_ in cor.get("chains") or []:
            chains.setdefault((c_.get("action"), c_.get("event")), c_)
        evs = {e_.get("event"): e_ for e_ in cor.get("events") or []}
        base_claim = {"association": "timing_only", "causation": "not_established", "source_schema": cor.get("schema"), "source_meaning": cor.get("meaning"),
                      "clock_basis": {"offsets_basis": (par.get("offsets") or {}).get("host_clock") is not None and "host_clock offset series recorded" or "not recorded", "uncertainty_s": par.get("uncertainty_s"), "lookback_s": par.get("lookback_s"), "settle_s": par.get("settle_s")},
                      "confidence": "not_recorded_by_source"}
        for n, a in enumerate(cor.get("actions", [])):
            aid = action_ids.get(a.get("action"))
            if not aid:
                b.unresolved_add("correlation_action", run, f"action {a.get('action')} of the correlation record has no action record in the run"); continue
            cref = b.ref(cp, f"json:/actions/{n}")
            links = a.get("links") or []
            if not links:
                b.observe(aid, "network_events_in_interval", {"interval": a.get("interval")}, "not_observed", ts=None, refs=[cref], note=a.get("note") or "no event observed in the interval; this is not evidence that no request was made")
                continue
            per = {}
            unmapped = 0
            for l in links:
                ep = ep_by_flow.get(l.get("flow_id")) or ep_by_event.get(l.get("event"))
                if ep is None:
                    unmapped += 1; continue
                d_ = per.setdefault(ep, {"classes": {}, "events": [], "reasons": set(), "time_bases": set(), "attribution": set(), "status": set()})
                d_["classes"][l.get("class")] = d_["classes"].get(l.get("class"), 0) + 1
                d_["events"].append(l.get("event"))
                e_ = evs.get(l.get("event")) or {}
                for r_ in e_.get("reasons") or []: d_["reasons"].add(r_)
                if e_.get("time_basis"): d_["time_bases"].add(e_["time_basis"])
                ch = chains.get((a.get("action"), l.get("event"))) or {}
                if ch.get("attribution"): d_["attribution"].add(ch["attribution"])
                if ch.get("status") is not None: d_["status"].add(ch["status"])
            for ep, d_ in sorted(per.items()):
                claim = dict(base_claim, interval=a.get("interval"), source_classes=dict(sorted(d_["classes"].items())), source_reasons=sorted(d_["reasons"]), event_time_bases=sorted(d_["time_bases"]), event_count=len(d_["events"]),
                             source_attribution=sorted(d_["attribution"]), status_codes=sorted(d_["status"]), source_labels={"action_label": a.get("label"), "action_type": a.get("type")})
                b.rel_add("action_timing_overlaps_endpoint", aid, ep, "observed", claim, [cref] + ([nref] if nref else []), {"run": run},
                          text=f"an exchange with this endpoint overlapped the time of action {a.get('action')} (source label: {', '.join(sorted(d_['classes']))}; timing only, the action is not shown to have caused it)")
            if unmapped:
                b.unresolved_add("correlation_link", aid, "linked events whose endpoint entry is not in the inventory", count=unmapped)
    return run


def _build_entity(b, package, apk_sha, vc, vn, ref, attrs=None):
    if apk_sha:
        key = {"package": package, "apk_sha256": apk_sha, "version_code": None, "version_name": None}
    else:
        key = {"package": package, "apk_sha256": None, "version_code": vc, "version_name": vn}
    a = {"version_code": vc, "version_name": vn}
    a.update(attrs or {})
    if not apk_sha:
        a.pop("version_code"); a.pop("version_name")
    bid = b.entity("app_build", key, a, ref, label=f"build {package} " + (f"apk {apk_sha[:12]}" if apk_sha else f"version {vn} ({vc}), apk hash not recorded"))
    app = b.entity("app", {"package": package}, {}, ref, label=f"app {package}")
    b.rel_add("build_of", bid, app, "observed", {}, [ref], {}, text=f"{b.entities[bid]['label']} is a build of {package}")
    return bid, app


def load_platform(b, path):
    p = read_json(path); ref = b.ref(path, "json:/")
    pi = p.get("package_info") or {}; apk = p.get("apk") or {}; rc = p.get("runtime_context") or {}
    pkg = pi.get("name") or p.get("package")
    bid, app = _build_entity(b, pkg, apk.get("sha256"), pi.get("version_code"), pi.get("version_name"), ref, {"min_sdk": pi.get("min_sdk"), "target_sdk": pi.get("target_sdk"), "signer_sha256": apk.get("signer_sha256")})
    dk = _device_key({"model": rc.get("model"), "sdk": rc.get("sdk_level"), "abi": rc.get("abi")}, p.get("serial"))
    devid = b.entity("device", dk, {"android_release": rc.get("android_release")}, ref, label=f"device {p.get('serial')}")
    r = b.rel_add("build_on_device", bid, devid, "observed", {}, [ref], {"device": devid}, text=f"{b.entities[bid]['label']} was installed on device {p.get('serial')}")
    b.observe(r, "installed", {"installed": (p.get("runtime") or {}).get("user0", {}).get("installed") if isinstance(p.get("runtime"), dict) else None}, "present", ts=p.get("collected_at"), ts_basis="platform inventory collected_at", refs=[ref])
    b.identities.append({"kind": "platform", "build": bid, "device": devid, "package": pkg, "input": b.cur})
    il = (pi.get("install_location") or {})
    tok = re.findall(r"~~([^/]+)/", json.dumps(il.get("apk_paths") or []))
    b.observe(r, "installation_marker", {"install_token_digest": d16(tok[0]) if tok else None, "last_update": pi.get("last_update_time"), "first_install": pi.get("first_install_time"), "apk_sha256": apk.get("sha256")}, "present" if (tok or pi.get("last_update_time")) else "unknown",
              ts=p.get("collected_at"), ts_basis="platform inventory collected_at", refs=[ref], note="Android's per-installation path token and the package's last update time, as recorded; an installation property, not a guarantee")
    for n, c in enumerate(p.get("components") or []):
        cref = b.ref(path, f"json:/components/{n}")
        cid = b.entity("component", {"build": bid, "kind": c.get("kind"), "name": c.get("name")}, {"exported": c.get("exported")}, cref, label=f"{c.get('kind')} {c.get('name')} of {b.entities[bid]['label']}")
        b.rel_add("component_of_build", cid, bid, "observed", {}, [cref], {"build": bid}, text=f"{c.get('kind')} {c.get('name')} is declared in {b.entities[bid]['label']}")
    for n, name in enumerate((p.get("permissions") or {}).get("declared_by_manifest") or []):
        pref = b.ref(path, f"json:/permissions/declared_by_manifest/{n}")
        pid = b.entity("permission", {"name": name}, {}, pref, label=f"permission {name}")
        b.rel_add("build_declares_permission", bid, pid, "observed", {}, [pref], {"build": bid}, text=f"{b.entities[bid]['label']} declares {name}")


def load_static(b, path):
    inv = read_json(path); ref = b.ref(path, "json:/")
    ident = inv["identity"]
    bid, app = _build_entity(b, ident["package"], ident.get("base_apk_sha256"), ident.get("version_code"), ident.get("version_name"), ref, {"min_sdk": ident.get("min_sdk"), "target_sdk": ident.get("target_sdk"), "signer_sha256": ident.get("signer_sha256")})
    b.identities.append({"kind": "static", "build": bid, "device": None, "package": ident["package"], "input": b.cur})
    load_static_refs(b, path, inv, bid)
    for n, c in enumerate(inv["manifest"].get("components", [])):
        cref = b.ref(path, f"json:/manifest/components/{n}")
        cid = b.entity("component", {"build": bid, "kind": c.get("kind"), "name": c.get("name")}, {"exported": c.get("exported")}, cref, label=f"{c.get('kind')} {c.get('name')} of {b.entities[bid]['label']}")
        b.rel_add("component_of_build", cid, bid, "observed", {}, [cref], {"build": bid}, text=f"{c.get('kind')} {c.get('name')} is declared in {b.entities[bid]['label']}")
    for n, pm in enumerate(inv["manifest"].get("uses_permissions", [])):
        pref = b.ref(path, f"json:/manifest/uses_permissions/{n}")
        pid = b.entity("permission", {"name": pm["name"]}, {}, pref, label=f"permission {pm['name']}")
        b.rel_add("build_declares_permission", bid, pid, "observed", {}, [pref], {"build": bid}, text=f"{b.entities[bid]['label']} declares {pm['name']}")


def load_static_refs(b, path, inv, bid):
    r = inv.get("references") or {}
    cnt = b.counters
    cnt["heuristic_candidates_not_imported"] = cnt.get("heuristic_candidates_not_imported", 0) + len(r.get("heuristic_host_candidates") or []) + len(r.get("heuristic_ip_candidates") or [])
    for lst, kind in (("exact_urls", "url"), ("exact_path_strings", "path_string"), ("inferred_endpoint_patterns", "pattern")):
        for n, x in enumerate(r.get(lst) or []):
            cnt["inventory_rows_seen"] = cnt.get("inventory_rows_seen", 0) + 1
            if x.get("well_known_namespace"):
                cnt["well_known_namespace_rows_excluded"] = cnt.get("well_known_namespace_rows_excluded", 0) + 1
                continue
            ref = b.ref(path, f"json:/references/{lst}/{n}")
            if kind == "url":
                key = {"build": bid, "ref_kind": kind, "scheme": x.get("scheme"), "host": x.get("host"), "port": x.get("port"), "path": x.get("path") or ""}
            elif kind == "path_string":
                key = {"build": bid, "ref_kind": kind, "scheme": None, "host": None, "port": None, "path": x.get("path")}
            else:
                key = {"build": bid, "ref_kind": kind, "scheme": None, "host": None, "port": None, "path": x.get("pattern")}
            sid = b.entity("static_reference", key, {}, ref, label=f"static {kind} {key['host'] or ''}{key['path']}")
            rr_ = b.rel_add("static_reference_in_build", sid, bid, "observed", {"static_presence_only": True}, [ref], {"build": bid}, text=f"the files of {b.entities[bid]['label']} contain this {kind} (static presence only: not a request, not proof of use)")
            b.observe(rr_, "static_listing", {"evidence_class": x.get("evidence"), "occurrences": x.get("occurrences"), "query_names": x.get("query_names")}, "present", ts=None, ts_basis="static inventory row", refs=[ref], note="one listing row of the inventory; several rows can name the same reference")


def load_permissions(b, path):
    q = read_json(path); ref = b.ref(path, "json:/"); pkg = q.get("package")
    app = b.entity("app", {"package": pkg}, {}, ref, label=f"app {pkg}")
    devid = b.entity("device", _device_key({"sdk": q.get("android_sdk")}, q.get("serial")), {}, ref, label=f"device {q.get('serial')}")
    b.identities.append({"kind": "permissions", "device": devid, "package": pkg, "input": b.cur})
    for n, p in enumerate(q.get("permissions") or []):
        pref = b.ref(path, f"json:/permissions/{n}")
        pid = b.entity("permission", {"name": p["name"]}, {"category": p.get("category")}, pref, label=f"permission {p['name']}")
        r = b.rel_add("app_permission_state", app, pid, "observed", {}, [pref], {"device": devid}, ["build not recorded in the permission inventory"], text=f"state of {p['name']} for {pkg} on device {q.get('serial')}")
        b.observe(r, "permission_state", {"state": p.get("state"), "requested_on_device": p.get("requested_on_device"), "decision": p.get("decision")}, "present", ts=q.get("collected_at"), ts_basis="permission inventory collected_at", refs=[pref])
        dm = p.get("declared_in_manifest")
        b.observe(r, "declared_in_manifest", {"declared": dm}, "present" if dm is not None else "unknown", ts=q.get("collected_at"), refs=[pref], note=None if dm is not None else "no platform inventory was supplied to that collection")


def load_lifecycle(b, path):
    op = read_json(path); ref = b.ref(path, "json:/")
    st = op.get("post_state") or op.get("pre_state") or op.get("result") or {}
    pkg = op.get("package")
    vc = st.get("version_code"); vn = st.get("version_name")
    if not pkg or vc is None:
        b.unresolved_add("lifecycle_identity", path and b.rel(path), "the record carries no package or version"); return
    bid, app = _build_entity(b, pkg, None, vc, vn, ref)
    devid = b.entity("device", _device_key({}, op.get("serial")), {}, ref, label=f"device {op.get('serial')}")
    r = b.rel_add("build_on_device", bid, devid, "observed", {}, [ref], {"device": devid}, ["apk hash not recorded: version-only identity"], text=f"{b.entities[bid]['label']} was reported installed on device {op.get('serial')}")
    b.identities.append({"kind": "lifecycle", "build": bid, "device": devid, "package": pkg, "input": b.cur})
    tok = re.findall(r"~~([^/]+)/", json.dumps(st.get("apk_paths") or []))
    ts = None
    d_ = os.path.dirname(os.path.dirname(os.path.abspath(path)))
    if os.path.isfile(os.path.join(d_, "manifest.json")):
        try:
            ts = read_json(os.path.join(d_, "manifest.json")).get("started_at")
        except ValueError:
            ts = None
    b.observe(r, "installation_marker", {"install_token_digest": d16(tok[0]) if tok else None, "last_update": st.get("last_update"), "first_install": st.get("first_install"), "apk_sha256": None}, "present" if (tok or st.get("last_update")) else "unknown",
              ts=ts, ts_basis="the containing run's start time", refs=[ref], note="Android's per-installation path token and the package's last update time, as recorded; an installation property, not a guarantee")


def _snap_run(b, path):
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(4):
        mp = os.path.join(d, "manifest.json")
        if os.path.isfile(mp):
            try:
                return read_json(mp).get("run_id")
            except ValueError:
                return None
        d = os.path.dirname(d)
    return None


def load_snapshot(b, path):
    s = read_json(path); ref = b.ref(path, "json:/")
    pkg = s.get("package")
    sid = b.entity("storage_snapshot", {"package": pkg, "serial": s.get("serial"), "series": s.get("series"), "label": s.get("label")}, {"source_run": _snap_run(b, path)}, ref, label=f"storage snapshot {s.get('label')} ({pkg})")
    b.observe(sid, "created", {"completeness": (s.get("evidence_completeness") or {}).get("state")}, "present", ts=s.get("created"), ts_basis="snapshot created", refs=[ref])
    devid = b.entity("device", _device_key({}, s.get("serial")), {}, ref, label=f"device {s.get('serial')}")
    b.identities.append({"kind": "snapshot", "device": devid, "package": pkg, "input": b.cur})
    for n, e in enumerate(s.get("entries") or []):
        eref = b.ref(path, f"json:/entries/{n}")
        iid = b.entity("storage_item", {"package": pkg, "area": e.get("area"), "path": e.get("path")}, {"class": e.get("class"), "type": e.get("type")}, eref, label=f"storage item {e.get('area')}:{e.get('path')}")
        r = b.rel_add("snapshot_lists_item", sid, iid, "observed", {}, [eref], {"snapshot": sid}, text=f"snapshot {s.get('label')} lists {e.get('area')}:{e.get('path')}")
        b.observe(r, "item_metadata", {"size": e.get("size"), "mtime": e.get("mtime"), "mode": e.get("mode")}, "present", ts=s.get("created"), ts_basis="snapshot created", refs=[eref])


def load_diff(b, path):
    d = read_json(path); ref = b.ref(path, "json:/"); pkg = d.get("package")
    bf, af = d.get("before") or {}, d.get("after") or {}
    did = b.entity("storage_diff", {"package": pkg, "before": {"series": bf.get("series"), "label": bf.get("label")}, "after": {"series": af.get("series"), "label": af.get("label")}}, {}, ref, label=f"storage diff {bf.get('label')} to {af.get('label')}")
    for side, rec in (("before", bf), ("after", af)):
        match = [i for i, e in b.entities.items() if e["type"] == "storage_snapshot" and e["key"]["package"] == pkg and e["key"]["series"] == rec.get("series") and e["key"]["label"] == rec.get("label")]
        if len(match) == 1:
            b.rel_add("diff_compares", did, match[0], "observed", {"side": side}, [ref], {"diff": did}, text=f"the diff compares the {side} snapshot {rec.get('label')}")
        else:
            b.unresolved_add("diff_snapshot", did, f"the {side} snapshot ({rec.get('label')}) is not among the inputs" if not match else "ambiguous snapshot", side=side)
    for sect in ("files", "preferences"):
        items = d.get(sect)
        rows = []
        if isinstance(items, dict):
            for kind in ("added", "removed", "changed"):
                for n, it in enumerate(items.get(kind) or []):
                    rows.append((f"json:/{sect}/{kind}/{n}", kind, it))
        elif isinstance(items, list):
            for n, it in enumerate(items):
                rows.append((f"json:/{sect}/{n}", "changed", it))
        for loc, kind, it in rows:
            area = it.get("area") or ("internal" if sect == "preferences" else None)
            iid = b.entity("storage_item", {"package": pkg, "area": area, "path": it.get("path")}, {}, b.ref(path, loc), label=f"storage item {area}:{it.get('path')}")
            b.rel_add("diff_reports_change", did, iid, "observed", {"section": sect, "change": kind, "category": it.get("category"), "fields": it.get("fields"), "diff_class": it.get("class")}, [b.ref(path, loc)], {"diff": did, "section": sect}, text=f"the diff reports a {kind} of {area}:{it.get('path')} (category as recorded: {it.get('category')})")
    for n, r in enumerate(d.get("references") or []):
        if r.get("kind") != "action":
            continue
        src = (r.get("source") or "").rstrip("/")
        run = b.run_by_dir.get(src)
        rref = b.ref(path, f"json:/references/{n}")
        if run is None:
            b.unresolved_add("diff_action_reference", did, f"the referenced run ({src}) is not among the inputs", action=r.get("id")); continue
        rid = b.entities[run]["key"]["run_id"]
        aid = eid("action", {"run": rid, "action": r.get("id")})
        if aid not in b.entities:
            b.unresolved_add("diff_action_reference", did, f"action {r.get('id')} has no record in run {rid}"); continue
        b.rel_add("diff_references_action", did, aid, "observed", {"association": "declared_reference", "causation": "not_established"}, [rref], {"diff": did}, text=f"the diff record names action {r.get('id')} of run {rid} as exercised (a declared reference; the diff does not show which action caused a change)")


def load_static_compare(b, path):
    c = read_json(path); ref = b.ref(path, "json:/")
    sec = c.get("sections") or {}
    rec = {"input": b.cur, "package": c.get("package"), "identity": (c.get("identity") or {}), "ref": ref, "hosts": {}, "paths": {}}
    for n, it in enumerate((sec.get("hosts_vs_runtime_network") or {}).get("items") or []):
        rec["hosts"][it.get("item")] = (it.get("state"), b.ref(path, f"json:/sections/hosts_vs_runtime_network/items/{n}"))
    for n, it in enumerate((sec.get("paths_vs_runtime_endpoints") or {}).get("items") or []):
        rec["paths"][it.get("item")] = (it.get("state"), b.ref(path, f"json:/sections/paths_vs_runtime_endpoints/items/{n}"))
    rec["network_basis"] = (sec.get("hosts_vs_runtime_network") or {}).get("basis")
    b.comparisons.append(rec)


def load_workflow(b, path):
    w = read_json(path); ref = b.ref(path, "json:/")
    wid = b.entity("workflow", {"workflow": w.get("id")}, {"name": w.get("name"), "kind": w.get("kind")}, ref, label=f"workflow {w.get('name')}")
    src = w.get("source") or {}
    rid = src.get("run")
    quals = []
    if rid and rid in b.run_dir_of:
        ip = os.path.join(b.root, b.run_dir_of[rid], "integrity.json")
        if src.get("integrity_sha256") and os.path.isfile(ip) and sha256_file(ip) != src["integrity_sha256"]:
            quals.append("the source run's integrity record differs from the one the workflow recorded")
    for n, s in enumerate(w.get("steps") or []):
        sref = b.ref(path, f"json:/steps/{n}")
        aid = eid("action", {"run": rid, "action": s.get("action")}) if rid else None
        if aid in b.entities:
            b.rel_add("workflow_has_action", wid, aid, "observed", {"step": s.get("n")}, [sref], {"workflow": wid}, quals, text=f"step {s.get('n')} of workflow {w.get('name')} is action {s.get('action')} of run {rid}")
        else:
            b.unresolved_add("workflow_step", wid, f"action {s.get('action')} of run {rid} is not among the inputs", step=s.get("n"))


LOADERS = {"static-compare": load_static_compare, "run": load_run, "platform": load_platform, "static": load_static, "permissions": load_permissions, "lifecycle": load_lifecycle, "storage-snapshot": load_snapshot, "storage-diff": load_diff, "workflow": load_workflow}
LOAD_ORDER = ("run", "platform", "static", "lifecycle", "permissions", "storage-snapshot", "storage-diff", "workflow", "static-compare")


# ================================ inference and identity passes ================================
def _compatible(a, b_):
    """True if every field known in both is equal and at least one field is unknown in one of them; False if a field conflicts; None if identical."""
    unknown = False
    for k in a:
        if a[k] is None or b_.get(k) is None:
            if a[k] != b_.get(k):
                unknown = True
            continue
        if str(a[k]) != str(b_[k]):
            return False
    return True if unknown else None


def identity_pass(b):
    for typ, fields, anchor in (("device", ("model", "sdk", "abi"), "serial"), ("app_build", ("apk_sha256", "version_code", "version_name"), "package")):
        ents = sorted((e for e in b.entities.values() if e["type"] == typ), key=lambda e: e["id"])
        for i, x in enumerate(ents):
            for y in ents[i + 1:]:
                if x["key"][anchor] != y["key"][anchor]:
                    continue
                ka = {k: (x["key"].get(k) if x["key"].get(k) is not None else x["attributes"].get(k)) for k in fields}; kb = {k: (y["key"].get(k) if y["key"].get(k) is not None else y["attributes"].get(k)) for k in fields}
                c = _compatible(ka, kb)
                if c is False:
                    b.contradictions.append({"kind": "identity_conflict", "subject": [x["id"], y["id"]], "values": [ka, kb], "note": f"same {anchor} but conflicting identity fields: not linked, not merged"})
                elif c is True:
                    missing = sorted(k for k in fields if ka[k] is None or kb[k] is None)
                    b.rel_add("possibly_same_as", x["id"], y["id"], "unverified", {"matching_anchor": {anchor: x["key"][anchor]}, "unknown_fields": missing}, x["evidence"][:1] + y["evidence"][:1], {}, [f"identity fields unknown in one record: {', '.join(missing)}"], rule="R0",
                              text=f"{x['label']} and {y['label']} may be the same {'device' if typ == 'device' else 'build'}; not verified")
    # runs to builds: a chain (R4) where the records allow it, otherwise only unverified candidates and an unresolved note saying what is missing
    marks = _markers(b)
    for idn in sorted((x for x in b.identities if x["kind"] == "run"), key=lambda x: x["run"]):
        chain, why = _chain(b, idn, marks)
        if chain:
            P, Q = chain["P"], chain["Q"]
            weak = P["token"] is None or Q["token"] is None
            unc = ["continuity inference, NOT a direct verification of the apk used during the run: the run did not record its own build",
                   "the installation marker (install path token, last update time) is an Android installation property, not a recorded guarantee of build identity",
                   "installation states between the bracketing records and during the run were not observed; only the loaded identity records are considered (" + str(chain["between"]) + " between them), so a change that no loaded record shows is not excluded"]
            quals = []
            if weak:
                unc.append("an install path token was not recorded in both records: continuity rests on the last update time alone")
                quals.append("weaker chain: the last update time alone, without an install path token in both bracketing records")
            s_, f_ = _t(idn.get("start")), _t(idn.get("finish")) or _t(idn.get("start"))
            gaps = {"before_run_to_start_s": round((s_ - P["t"]).total_seconds(), 1) if s_ else None, "run_end_to_after_s": round((Q["t"] - f_).total_seconds(), 1) if f_ else None}
            b.rel_add("run_of_build", idn["run"], P["build"], "inferred", {"basis": "installation marker bracket", "verification": "not_directly_verified", "records_between": chain["between"], "marker_strength": "last_update_only" if weak else "install_token_and_last_update",
                                                                             "relative_strength": "weaker" if weak else "stronger", "before": P["ts"], "after": Q["ts"], "unobserved_gaps": gaps},
                      b.obs[P["obs"]]["evidence"][:1] + b.obs[Q["obs"]]["evidence"][:1] + b.entities[idn["run"]]["evidence"][:1], {}, quals, rule="R4", premises=[idn["run"], P["obs"], Q["obs"]], uncertainty=unc,
                      text=f"run {b.entities[idn['run']]['key']['run_id']} is consistent with having used {b.entities[P['build']]['label']} ({'weaker chain, last update time only' if weak else 'install token and last update time'}); an inference from bracketing records, not a verification of the apk used")
            continue
        cands = set()
        for rec in b.identities:
            if rec.get("build") and rec["package"] == idn["package"] and idn["device"] is not None and rec.get("device") is not None:
                if b.entities[rec["device"]]["key"]["serial"] == b.entities[idn["device"]]["key"]["serial"] and _compatible({k: b.entities[rec["device"]]["key"][k] for k in ("model", "sdk", "abi")}, {k: b.entities[idn["device"]]["key"][k] for k in ("model", "sdk", "abi")}) is not False:
                    cands.add(rec["build"])
        if not cands:
            b.unresolved_add("run_build", idn["run"], "no build identity record exists for this run's device and package; the run's build is unresolved")
        else:
            b.unresolved_add("run_build_chain", idn["run"], "no installation-marker chain: " + why, smallest_missing_evidence="an identity record with the apk hash before the run and a later record of the same installation marker (or the build identity recorded in the run itself)")
        for bid in sorted(cands):
            b.rel_add("run_possibly_of_build", idn["run"], bid, "unverified", {"basis": "an identity record of the same package on a device with the same serial exists"}, b.entities[idn["run"]]["evidence"][:1] + b.entities[bid]["evidence"][:1], {},
                      ["the run records no build identity and the app may have been updated between the identity record and the run"], text=f"run {b.entities[idn['run']]['key']['run_id']} may have used {b.entities[bid]['label']}; not verified")


def _t(x):
    try:
        return datetime.datetime.fromisoformat(x)
    except (TypeError, ValueError):
        return None


def _markers(b):
    out = []
    for o in b.obs.values():
        if o["kind"] != "installation_marker":
            continue
        r = b.rels.get(o["subject"])
        t = _t(o["ts"])
        if not r or t is None:
            continue
        dev, bld = b.entities[r["to"]], b.entities[r["from"]]; v = o["value"]
        out.append({"obs": o["id"], "t": t, "ts": o["ts"], "serial": dev["key"]["serial"], "device": dev["id"], "build": bld["id"], "package": bld["key"]["package"], "sha": v.get("apk_sha256"), "token": v.get("install_token_digest"), "lu": v.get("last_update")})
    return sorted(out, key=lambda m: (m["t"], m["obs"]))


def _chain(b, idn, marks):
    if idn["device"] is None:
        return None, "the run records no device"
    s_, f_ = _t(idn.get("start")), _t(idn.get("finish")) or _t(idn.get("start"))
    if s_ is None:
        return None, "the run records no start time"
    dk = b.entities[idn["device"]]["key"]
    ms = [m for m in marks if m["serial"] == dk["serial"] and m["package"] == idn["package"] and _compatible({k: b.entities[m["device"]]["key"][k] for k in ("model", "sdk", "abi")}, {k: dk[k] for k in ("model", "sdk", "abi")}) is not False]
    before = [m for m in ms if m["t"] <= s_ and m["sha"]]
    after = [m for m in ms if m["t"] >= f_]
    if not before:
        return None, "no earlier identity record with an apk hash on this device"
    if not after:
        return None, "no later identity record on this device"
    P, Q = before[-1], after[0]
    if not P["lu"] or P["lu"] != Q["lu"]:
        return None, "the last update time is missing or differs between the bracketing records"
    if P["token"] and Q["token"] and P["token"] != Q["token"]:
        return None, "the install path token differs between the bracketing records"
    between = [m for m in ms if P["t"] <= m["t"] <= Q["t"]]
    for m in between:
        if (m["lu"] and m["lu"] != P["lu"]) or (m["token"] and P["token"] and m["token"] != P["token"]):
            return None, "a record between them shows a different installation marker"
    return {"P": P, "Q": Q, "between": len(between)}, ""


def rule_pass(b):
    # R1: exact class name equality, runtime activity <-> manifest component of kind activity
    comps = {}
    for e in b.entities.values():
        if e["type"] == "component" and e["key"]["kind"] == "activity":
            comps.setdefault(e["key"]["name"], []).append(e)
    for a in sorted((e for e in b.entities.values() if e["type"] == "activity"), key=lambda e: e["id"]):
        for c in sorted(comps.get(a["key"]["class"], []), key=lambda e: e["id"]):
            if b.entities[c["key"]["build"]]["key"]["package"] != a["key"]["package"]:
                continue                                                         # a class name alone never links across applications
            prem = [r["id"] for r in b.rels.values() if r["type"] == "state_in_activity" and r["to"] == a["id"]][:20] + [c["id"]]
            b.rel_add("activity_matches_component", a["id"], c["id"], "inferred", {"basis": "exact class name equality"}, a["evidence"][:1] + c["evidence"][:1], {}, ["the runs that showed the activity are not verified to use this build"], rule="R1", premises=prem, uncertainty=["exact name equality shows the runtime class and the manifest class share a name, not that the runtime screen belongs to this build"],
                      text=f"activity {a['key']['class']} equals the manifest class name of a component of {b.entities[c['key']['build']]['label']}")
    # R2: same family fingerprint in different runs, never merged
    by_fp = {}
    for s in b.entities.values():
        if s["type"] == "state" and s["attributes"].get("family"):
            by_fp.setdefault((s["attributes"].get("package"), s["attributes"]["family"]), []).append(s)
    for grp in by_fp.values():
        grp = sorted(grp, key=lambda e: e["id"])
        for i, x in enumerate(grp):
            for y in grp[i + 1:]:
                if x["key"]["run"] == y["key"]["run"]:
                    continue
                b.rel_add("equivalent_by_fingerprint", x["id"], y["id"], "inferred", {"family": x["attributes"]["family"], "fingerprint_scheme": x["attributes"].get("fp_scheme")}, x["evidence"][:1] + y["evidence"][:1], {},
                          ["different runs: device and build not verified equal"], rule="R2", premises=[x["id"], y["id"]], uncertainty=["a fingerprint family is ME's own screen grouping: equal families are evidence of similar screens, not proof of the same screen"],
                          text=f"{x['label']} and {y['label']} have the same screen-family fingerprint; the states stay separate entities")


def _segs(p):
    return [x for x in (p or "").split("?")[0].split("/") if x != ""]


def _ph(x):
    return x.startswith("{") and x.endswith("}")


def _path_match(static_path, ep_path):
    sp, ep = _segs(static_path), _segs(ep_path)
    if not sp or len(sp) != len(ep):
        return None
    ph = False
    for a_, b_ in zip(sp, ep):
        if a_ == b_:
            continue
        if _ph(a_):
            ph = True; continue
        return None
    return "pattern" if ph else "exact"


def _eff_port(scheme, port):
    return port if port is not None else {"http": 80, "https": 443}.get(scheme)


STRENGTH = {"exact": "strongest", "pattern": "strong", "path_only": "weak", "host_only": "weakest"}
WEAK_CLASS_QUAL = {"host_only": "weak match class: only the host and port are equal; the path differs or is absent", "path_only": "weak match class: a static path string without a host; the host is unknown"}


def _build_compatible(b, a_id, b_id):
    """False when two builds of one package are demonstrably different (different apk hashes, or different versions); True otherwise (unknown fields do not make them incompatible, they make the link weaker)."""
    ka, kb = b.entities[a_id], b.entities[b_id]
    for f in ("apk_sha256", "version_code", "version_name"):
        x = ka["key"].get(f) if ka["key"].get(f) is not None else ka["attributes"].get(f)
        y = kb["key"].get(f) if kb["key"].get(f) is not None else kb["attributes"].get(f)
        if x is not None and y is not None and str(x) != str(y):
            return False
    return True


def r3_pass(b):
    obs_by_ep = {}
    for r in b.rels.values():
        if r["type"] == "run_observed_endpoint":
            obs_by_ep.setdefault(r["to"], []).append(r)
    chained, cands_of = {}, {}
    for r in b.rels.values():
        if r["type"] == "run_of_build":
            chained[r["from"]] = r
        elif r["type"] == "run_possibly_of_build":
            cands_of.setdefault(r["from"], []).append(r["to"])
    all_srs = sorted((e for e in b.entities.values() if e["type"] == "static_reference"), key=lambda e: e["id"])
    srs = [e for e in all_srs if e["key"]["ref_kind"] in ("url", "path_string")]
    not_matchable = len(all_srs) - len(srs)                                  # pattern entries with a placeholder host: no host or path to compare
    eps = sorted((e for e in b.entities.values() if e["type"] == "endpoint"), key=lambda e: e["id"])
    pkgs_with_endpoints = {b.entities[r["from"]]["attributes"].get("package") for rs in obs_by_ep.values() for r in rs}
    matched, strongest, rel_by_class, excluded_pairs = set(), {}, {}, set()
    rank = {"exact": 0, "pattern": 1, "path_only": 2, "host_only": 3}
    for sr in srs:
        k = sr["key"]; bpkg = b.entities[k["build"]]["key"]["package"]
        for ep in eps:
            ek = ep["key"]
            rels = [r for r in obs_by_ep.get(ep["id"], []) if b.entities[r["from"]]["attributes"].get("package") == bpkg]
            if not rels:
                continue                                                         # an application is never matched with another application's traffic
            paths = sorted({ek["path_pattern"]} | {p for r in rels for p in (r["claim"].get("observed_paths") or [])})
            cls, how = None, {}
            if k["ref_kind"] == "url":
                if k["host"] != ek["host"] or _eff_port(k["scheme"], k["port"]) != _eff_port(ek["scheme"], ek["port"]):
                    continue
                if k["path"] in ("", "/"):
                    cls, how = "host_only", {"static_path": "none"}
                else:
                    pm = [m for m in (_path_match(k["path"], p) for p in paths) if m]
                    if pm and k["scheme"] == ek["scheme"]:
                        cls = "exact" if "exact" in pm else "pattern"; how = {"path_match": cls}
                    else:
                        cls, how = "host_only", {"static_path": "differs from the observed path"}
            else:
                pm = [m for m in (_path_match(k["path"], p) for p in paths) if m]
                if not pm:
                    continue
                cls = "path_only"; how = {"path_match": "exact" if "exact" in pm else "pattern", "host": "not in the static reference"}
            links, usable, strong_n, weak_n = [], [], 0, 0
            for r in rels:
                run = r["from"]; rid = b.entities[run]["key"]["run_id"]; ch = chained.get(run)
                if ch is not None:
                    if ch["to"] == k["build"]:
                        w = ch["claim"].get("marker_strength") == "last_update_only"
                        links.append({"run": rid, "build_link": "chained_R4_last_update_only" if w else "chained_R4_token_and_last_update"}); usable.append(r)
                        weak_n += 1 if w else 0; strong_n += 0 if w else 1
                    else:
                        links.append({"run": rid, "build_link": "chained_to_a_different_build"})
                else:
                    cs = cands_of.get(run, [])
                    if cs and not any(_build_compatible(b, k["build"], c_) for c_ in cs):
                        links.append({"run": rid, "build_link": "candidate_builds_incompatible"})
                    else:
                        links.append({"run": rid, "build_link": "unverified"}); usable.append(r)
            if not usable:
                excluded_pairs.add((sr["id"], ep["id"]))                          # same package, but the build evidence of every observing run is demonstrably another build: no relationship
                continue
            quals, unc = [], ["the match is between text in the files of the build and an observed endpoint: it does not show that any code location issued the request",
                              "static presence is separate from observed traffic; an unmatched static reference is not claimed unused",
                              "the capture is device-wide: an observed endpoint may belong to another application unless its attribution says otherwise"]
            if strong_n:
                unc.append("the build link of the observing run is an R4 continuity inference, not a direct verification of the apk used")
            elif weak_n:
                quals.append("the build link rests on a weaker R4 chain (last update time only); it is an inference, not a verification")
            else:
                quals.append("no observing run is chained to the static reference's build: the run's build identity is unverified")
            if cls in WEAK_CLASS_QUAL:
                quals.append(WEAK_CLASS_QUAL[cls])
            if cls == "pattern":
                unc.append("a static placeholder segment matches any single observed segment")
            attr = {}
            for r in usable:
                for kk, vv in (r["claim"].get("attribution") or {}).items():
                    attr[kk] = attr.get(kk, 0) + vv
            attr_ok = "verified" in attr
            if not attr_ok:
                quals.append("the endpoint's attribution to the application is not established (recorded: " + json.dumps(attr, sort_keys=True) + ")")
            comp = None; comp_refs = []
            for cr in b.comparisons:
                if cr["package"] == bpkg:
                    hs = cr["hosts"].get(k["host"]) if k["host"] else None
                    nk = re.sub(r"\{[^}]*\}", "{}", k["path"] or "")
                    ps = cr["paths"].get(nk)
                    comp = {"host_state": hs[0] if hs else None, "path_state": ps[0] if ps else None, "identity_relation": (cr["identity"] or {}).get("relation"), "network_basis": cr.get("network_basis"),
                            "note": "an existing static/runtime comparison, possibly built on a different network record than the observing runs; informational"}
                    if hs and hs[0] == "static_only" and not attr_ok:
                        comp["note"] += "; this comparison leaves runtime endpoints that are not attributed to the application out of its static_and_runtime states, so its static_only does not contradict this qualified match"
                    comp_refs = ([hs[1]] if hs else []) + ([ps[1]] if ps else []) + [cr["ref"]]
                    break
            claim = {"match_class": cls, "match_strength": STRENGTH[cls], "matched_on": how, "static_kind": k["ref_kind"], "observing_runs": sorted(links, key=lambda x: x["run"]), "endpoint_attribution": dict(sorted(attr.items())),
                     "attribution_state": "established" if attr_ok else "not_established", "observed_runtime": True, "static_presence_only": True}
            if comp:
                claim["comparison"] = comp
            refs = sr["evidence"][:1] + ep["evidence"][:1] + [x for r in usable[:3] for x in r["evidence"][:1]] + (comp_refs[:3] if comp else [])
            prem = [sr["id"], ep["id"]] + [r["id"] for r in usable[:5]] + [chained[r["from"]]["id"] for r in usable if r["from"] in chained][:5]
            b.rel_add("static_reference_matches_endpoint", sr["id"], ep["id"], "inferred", claim, refs, {}, quals, rule="R3", premises=prem, uncertainty=unc,
                      text=f"the files of {b.entities[k['build']]['label']} contain a {k['ref_kind']} that matches an observed endpoint ({cls}, {STRENGTH[cls]} match; attribution {'established' if attr_ok else 'not established'}); static presence and observed traffic stay separate")
            matched.add(sr["id"]); rel_by_class[cls] = rel_by_class.get(cls, 0) + 1
            if sr["id"] not in strongest or rank[cls] < rank[strongest[sr["id"]]]:
                strongest[sr["id"]] = cls
    unmatched = [e for e in srs if e["id"] not in matched]
    by_reason = {"no_observed_endpoint_of_the_same_application": sum(1 for e in unmatched if b.entities[e["key"]["build"]]["key"]["package"] not in pkgs_with_endpoints),
                 "observed_endpoints_of_the_application_but_none_matched": sum(1 for e in unmatched if b.entities[e["key"]["build"]]["key"]["package"] in pkgs_with_endpoints)}
    pairs_ok = sum(rel_by_class.values())
    b.summary["static_reference_matching"] = {
        "inventory_rows_seen": b.counters.get("inventory_rows_seen", 0), "well_known_namespace_rows_excluded": b.counters.get("well_known_namespace_rows_excluded", 0),
        "inventory_rows_imported": sum(1 for o in b.obs.values() if o["kind"] == "static_listing"), "unique_static_references": len(all_srs),
        "not_matchable": {"pattern_with_placeholder_host": not_matchable}, "considered": len(srs),
        "matched_unique_references": len(matched), "matched_unique_references_by_strongest_class": dict(sorted({c: sum(1 for v in strongest.values() if v == c) for c in set(strongest.values())}.items())),
        "unmatched_unique_references": len(unmatched), "unmatched_by_reason": by_reason,
        "match_relationships": pairs_ok, "match_relationships_by_class": dict(sorted(rel_by_class.items())),
        "pairs_excluded_incompatible_build_evidence": len(excluded_pairs), "heuristic_candidates_not_imported": b.counters.get("heuristic_candidates_not_imported", 0),
        "note": "unique references and match relationships are different counts (one reference can match several endpoints, and several rows can name one reference); a reference without a match was not matched by the supplied runtime evidence, which is not a claim that it is unused; heuristic host and IP candidates are not imported by design"}


# ================================ build / write ================================
def build(root, inputs, out_dir, label=None, time_stamp=None):
    """inputs: list of (kind, path). out_dir must not exist."""
    if os.path.exists(out_dir):
        raise ValueError("the output directory must be new")
    b = Builder(root)
    ordered = sorted(inputs, key=lambda kp: (LOAD_ORDER.index(kp[0]) if kp[0] in LOAD_ORDER else 99, kp[1]))
    manifest = []
    for kind, path in ordered:
        if kind not in LOADERS:
            raise ValueError(f"unknown input kind {kind}")
        if not os.path.exists(path):
            raise ValueError(f"input not found: {path}")
        b.cur = f"{kind}:{b.rel(path)}"
        LOADERS[kind](b, path)
        main_file = os.path.join(path, "manifest.json") if os.path.isdir(path) else path
        ent = {"input": b.cur, "kind": kind, "path": b.rel(path), "seal": b.seal_of(main_file), "sha256": sha256_file(main_file)}
        if b.sens_by_input.get(b.cur):
            ent["sensitivity"] = {"state": "source_contains_recorded_typed_values", "typed_value_count": b.sens_by_input[b.cur],
                                  "meaning": "the source run records values typed into editable fields (an unredacted old run): the SOURCE evidence is sensitive; this model withholds the values from its labels but a scan can only find values the records show"}
        if ent["seal"]["state"] not in ("sealed_verified",):
            ent["provenance"] = _provenance(b, kind, path)
            ent["seal_note"] = "no independent integrity record verifies this file: the digest is the CURRENT digest; building or sealing this model does not verify the original retrospectively"
        manifest.append(ent)
    b.cur = None
    identity_pass(b); rule_pass(b); r3_pass(b)
    return write_model(b, manifest, out_dir, label, time_stamp)


def _provenance(b, kind, path):
    """What the unsealed input itself says about where it came from (stated sources), and whether the sealed source it names still matches."""
    out = {"stated_sources": []}
    try:
        d = read_json(path)
    except (OSError, ValueError):
        return out
    if kind == "workflow":
        src = d.get("source") or {}
        rid = src.get("run")
        rec = {"run": rid, "stated_integrity_sha256": src.get("integrity_sha256"), "run_in_inputs": bool(rid and rid in b.run_dir_of)}
        if rid and rid in b.run_dir_of:
            ip = os.path.join(b.root, b.run_dir_of[rid], "integrity.json")
            rec["source_integrity_matches_stated"] = (sha256_file(ip) == src.get("integrity_sha256")) if os.path.isfile(ip) and src.get("integrity_sha256") else None
        out["stated_sources"].append(rec)
    elif kind == "storage-diff":
        for side in ("before", "after"):
            out["stated_sources"].append({"snapshot_side": side, "series": (d.get(side) or {}).get("series"), "label": (d.get(side) or {}).get("label")})
        out["stated_sources"] += [{"action_reference": r.get("id"), "source_run_dir": r.get("source")} for r in (d.get("references") or []) if r.get("kind") == "action"]
    return out


def _clean(e):
    return {k: v for k, v in e.items() if not k.startswith("_")}


def write_model(b, manifest, out_dir, label, time_stamp):
    ents = [_clean(b.entities[k]) for k in sorted(b.entities)]
    rels = [b.rels[k] for k in sorted(b.rels)]
    obs = [b.obs[k] for k in sorted(b.obs)]
    evs = [b.evidence[k] for k in sorted(b.evidence)]
    con = sorted(b.contradictions, key=canon)
    unr = sorted(b.unresolved, key=canon)
    counts = {"entities": len(ents), "entities_by_type": _count(ents, "type"), "relationships": len(rels), "relationships_by_type": _count(rels, "type"), "relationships_by_state": _count(rels, "state"),
              "qualified_relationships": sum(1 for r in rels if r["qualified"]), "observations": len(obs), "observations_by_value_state": _count(obs, "value_state"), "evidence_files": len(evs),
              "evidence_by_seal": _count([{"s": e["seal"]["state"]} for e in evs], "s"), "contradictions": len(con), "unresolved": len(unr)}
    counts["inferred_by_rule"] = _count([{"r": r.get("rule")} for r in rels if r["state"] == "inferred"], "r")
    header = {"schema": SCHEMA, "label": label, "identity_keys": {k: {"key_fields": list(v[0]), "meaning": v[1]} for k, v in ENTITY_TYPES.items()},
              "relationship_types": {k: {"from": list(v[0]), "to": list(v[1]), "cross_scope": v[2], "states": list(v[3])} for k, v in REL_TYPES.items()}, "rules": RULES, "inputs": manifest, "sensitive_sources": [m["input"] for m in manifest if m.get("sensitivity")], "counts": counts, "summaries": b.summary,
              "limitations": list(LIMITATIONS), "privacy": "Identifiers, names, counts and references only; no bodies, headers, credentials, tokens, stored values or keys; protected evidence was not opened. Metadata can still be sensitive: review before sharing; the model is not claimed safe to share."}
    old = os.umask(0o077)                                                  # owner-only: directory 700, files 600
    os.makedirs(out_dir)
    try:
        files = {"model.json": json.dumps(header, indent=1, sort_keys=True) + "\n"}
        for name, rows in (("entities.jsonl", ents), ("relationships.jsonl", rels), ("observations.jsonl", obs), ("evidence.jsonl", evs), ("contradictions.jsonl", con), ("unresolved.jsonl", unr)):
            files[name] = "".join(canon(r) + "\n" for r in rows)
        for n, t in files.items():
            with open(os.path.join(out_dir, n), "w", encoding="utf-8") as f:
                f.write(t)
        info = {"schema": "me.model-build-info/1", "built_at": time_stamp, "tool_version": TOOL_VERSION, "files": {n: hashlib.sha256(t.encode("utf-8")).hexdigest() for n, t in files.items()},
                "note": "the only non-deterministic file; the hashes detect accidental change to the model files"}
        with open(os.path.join(out_dir, "build-info.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(info, indent=1, sort_keys=True) + "\n")
    finally:
        os.umask(old)
    return header["counts"]


def _count(rows, k):
    c = {}
    for r in rows:
        c[r[k]] = c.get(r[k], 0) + 1
    return dict(sorted(c.items()))


# ================================ load, check, trace, query ================================
def load_model(d):
    m = {"header": read_json(os.path.join(d, "model.json"))}
    for n in ("entities", "relationships", "observations", "evidence", "contradictions", "unresolved"):
        rows = []
        p = os.path.join(d, n + ".jsonl")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                rows = [json.loads(l) for l in f if l.strip()]
        m[n] = rows
    return m


def check(model_dir, root=None, evidence=True):
    """Consistency of a model directory; with `root` also the evidence references (files, hashes, locators, digests, seals)."""
    problems, notes = [], []
    try:
        m = load_model(model_dir)
        info = read_json(os.path.join(model_dir, "build-info.json"))
    except (OSError, ValueError) as e:
        return {"ok": False, "problems": [f"cannot read the model ({type(e).__name__})"], "notes": []}
    if m["header"].get("schema") != SCHEMA:
        problems.append("wrong or missing schema")
    for n, h in (info.get("files") or {}).items():
        p = os.path.join(model_dir, n)
        if not os.path.isfile(p) or sha256_file(p) != h:
            problems.append(f"{n}: changed since the build (hash differs from build-info.json)")
    ents = {}
    for e in m["entities"]:
        if e["id"] in ents:
            problems.append(f"duplicate entity id {e['id']}")
        ents[e["id"]] = e
        if e["type"] not in ENTITY_TYPES:
            problems.append(f"{e['id']}: unknown entity type {e['type']}"); continue
        if eid(e["type"], e["key"]) != e["id"]:
            problems.append(f"{e['id']}: id does not match its canonical key")
        if sorted(e["key"]) != sorted(ENTITY_TYPES[e["type"]][0]):
            problems.append(f"{e['id']}: key fields differ from the documented identity key")
        if not e.get("evidence") and not e.get("placeholder"):
            problems.append(f"{e['id']}: an entity without evidence")
    evs = {}
    for v in m["evidence"]:
        if v["id"] in evs:
            problems.append(f"duplicate evidence id {v['id']}")
        evs[v["id"]] = v
    rels = {}

    def check_refs(owner, refs):
        for x in refs or []:
            if x.get("e") not in evs:
                problems.append(f"{owner}: evidence reference to an unknown evidence record")
    for r in m["relationships"]:
        if r["id"] in rels:
            problems.append(f"duplicate relationship id {r['id']}")
        rels[r["id"]] = r
        spec = REL_TYPES.get(r["type"])
        if not spec:
            problems.append(f"{r['id']}: invalid relationship type {r['type']}"); continue
        a, c = ents.get(r["from"]), ents.get(r["to"])
        if not a or (not c and r["to"] not in evs):
            problems.append(f"{r['id']}: an endpoint does not exist"); continue
        tt = c["type"] if c else "evidence"
        if a["type"] not in spec[0] or (ANY not in spec[1] and tt not in spec[1]):
            problems.append(f"{r['id']}: {r['type']} may not join {a['type']} to {tt}")
        if r["state"] not in STATES or r["state"] not in spec[3]:
            problems.append(f"{r['id']}: state {r['state']} not allowed for {r['type']}")
        if r["state"] == "observed" and not r.get("evidence"):
            problems.append(f"{r['id']}: an observed claim without evidence")
        if r["state"] == "inferred":
            if r.get("rule") not in RULES:
                problems.append(f"{r['id']}: an inferred relationship without a documented rule")
            if not r.get("premises"):
                problems.append(f"{r['id']}: an inferred relationship without premises")
            if not r.get("uncertainty"):
                problems.append(f"{r['id']}: an inferred relationship without a stated uncertainty")
            if r["type"] == "static_reference_matches_endpoint":
                cl = r["claim"] or {}
                if cl.get("match_class") not in MATCH_CLASSES:
                    problems.append(f"{r['id']}: invalid static match class {cl.get('match_class')}")
                if cl.get("static_presence_only") is not True or cl.get("observed_runtime") is not True:
                    problems.append(f"{r['id']}: a static match must keep static presence and observed traffic separate")
                if cl.get("match_strength") != STRENGTH.get(cl.get("match_class")):
                    problems.append(f"{r['id']}: the match strength does not follow from the match class")
                if cl.get("match_class") in WEAK_CLASS_QUAL and not r["qualified"]:
                    problems.append(f"{r['id']}: a {cl.get('match_class')} match must stay visibly weaker (qualified)")
                attr_ok_ = "verified" in (cl.get("endpoint_attribution") or {})
                if cl.get("attribution_state") != ("established" if attr_ok_ else "not_established"):
                    problems.append(f"{r['id']}: the attribution state does not follow from the recorded attribution")
                if not attr_ok_ and not any("attribution" in q for q in r["qualifications"]):
                    problems.append(f"{r['id']}: unknown endpoint attribution must be an explicit qualification")
            if r["type"] == "run_of_build":
                if not any(p.startswith("obs:") for p in r.get("premises") or []):
                    problems.append(f"{r['id']}: a run-to-build inference needs its identity-record observations as premises")
                if (r["claim"] or {}).get("verification") != "not_directly_verified":
                    problems.append(f"{r['id']}: a run-to-build chain must say it is not a direct verification")
                if (r["claim"] or {}).get("marker_strength") == "last_update_only" and not r["qualified"]:
                    problems.append(f"{r['id']}: a last-update-time-only chain must be visibly weaker (qualified)")
                if not any("not observed" in u for u in r.get("uncertainty") or []):
                    problems.append(f"{r['id']}: the unobserved intermediate states must be a stated limitation")
        if r["qualified"] and not r["qualifications"]:
            problems.append(f"{r['id']}: qualified without a stated qualification")
        if (r["claim"] or {}).get("association") in ("timing_only", "declared_reference") and r["claim"].get("causation") != "not_established":
            problems.append(f"{r['id']}: a timing or declared association presented as more than an association")
        if not spec[2] and a.get("type") and c and a["type"] in ("state", "action") and c["type"] in ("state", "action", "run") and a["key"].get("run") != c["key"].get("run") and c["type"] != "run":
            problems.append(f"{r['id']}: links run-local entities of different runs")
        if not spec[2] and a["type"] in ("state", "action") and c and c["type"] == "run" and a["key"]["run"] != c["key"]["run_id"]:
            problems.append(f"{r['id']}: a run-local entity is attached to a different run")
        check_refs(r["id"], r.get("evidence"))
    obs_ids = {o["id"] for o in m["observations"]}
    for r in m["relationships"]:
        for p in r.get("premises") or []:
            if p not in ents and p not in rels and p not in obs_ids:
                problems.append(f"{r['id']}: premise {p} does not exist")
    obs_ids = set()
    for o in m["observations"]:
        if o["id"] in obs_ids:
            problems.append(f"duplicate observation id {o['id']}")
        obs_ids.add(o["id"])
        if o["subject"] not in ents and o["subject"] not in rels:
            problems.append(f"{o['id']}: subject does not exist")
        if o["value_state"] not in VALUE_STATES:
            problems.append(f"{o['id']}: invalid value state {o['value_state']}")
        if not o.get("evidence"):
            problems.append(f"{o['id']}: an observation without evidence")
        check_refs(o["id"], o.get("evidence"))
    for c in m["contradictions"]:
        subs = c["subject"] if isinstance(c["subject"], list) else [c["subject"]]
        if any(s not in ents and s not in rels for s in subs):
            problems.append("a contradiction names a subject that does not exist")
    for e in m["entities"]:
        check_refs(e["id"], e.get("evidence"))
    # privacy lint (heuristic: forbidden field names and secret shapes; passing is not proof of absence)
    def walk(o, where):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in FORBIDDEN_KEYS:
                    problems.append(f"{where}: field name '{k}' is not allowed in the model")
                walk(v, where)
        elif isinstance(o, list):
            for v in o:
                walk(v, where)
    for n in ("entities", "relationships", "observations"):
        for row in m[n]:
            walk(row, row.get("id", n))
    blob = "\n".join(canon(r) for n in ("entities", "relationships", "observations") for r in m[n])
    for kind, rx in R.TOKEN_PATTERNS:
        if kind in ("long_hex", "masked_password"):
            continue
        if kind == "long_b64":
            continue
        if rx.search(blob):
            problems.append(f"the model contains a secret-shaped string ({kind}): heuristic check")
    sm = (m["header"].get("summaries") or {}).get("static_reference_matching")
    if sm:
        n_sr = sum(1 for e in m["entities"] if e["type"] == "static_reference")
        r3 = [r for r in m["relationships"] if r["type"] == "static_reference_matches_endpoint"]
        if sm["unique_static_references"] != n_sr:
            problems.append("static references: the summary count differs from the entities")
        if sm["considered"] + sum(sm["not_matchable"].values()) != sm["unique_static_references"]:
            problems.append("static references: considered plus not-matchable does not equal the unique references")
        if sm["matched_unique_references"] + sm["unmatched_unique_references"] != sm["considered"]:
            problems.append("static references: matched plus unmatched does not equal the considered references")
        if sum(sm["unmatched_by_reason"].values()) != sm["unmatched_unique_references"]:
            problems.append("static references: the unmatched reasons do not add up")
        if sm["match_relationships"] != len(r3) or sum(sm["match_relationships_by_class"].values()) != len(r3):
            problems.append("static references: the match relationship counts differ from the relationships")
        if len({r["from"] for r in r3}) != sm["matched_unique_references"]:
            problems.append("static references: the matched unique references differ from the relationship sources")
        if sm["inventory_rows_imported"] + sm["well_known_namespace_rows_excluded"] != sm["inventory_rows_seen"]:
            problems.append("static references: imported plus excluded rows do not equal the rows seen")
    ev_stats = {}
    if evidence and root:
        ev_stats = verify_evidence(m, root, problems)
    elif evidence:
        notes.append("evidence references were not re-resolved (no --root given)")
    if root:
        try:
            vals = set()
            for inp in m["header"].get("inputs") or []:
                if inp.get("kind") == "run":
                    vals |= PV.typed_values_of_run_dir(os.path.join(os.path.abspath(root), inp["path"]))
            for fn_, c_ in PV.scan_dir(model_dir, vals).items():
                problems.append(f"{fn_}: {c_} value(s) that a source run records as typed are present in this model file")
            notes.append("privacy scan: values the source runs record as typed were searched for in every model file; this cannot find a value the records never show, so a clean scan is not proof that nothing sensitive is present")
        except (OSError, ValueError):
            notes.append("privacy scan could not run")
    return {"ok": not problems, "problems": problems[:100], "problem_count": len(problems), "counts": m["header"]["counts"], "evidence": ev_stats, "notes": notes,
            "note": "a heuristic consistency and secret-shape check; passing is not proof that the model holds no sensitive information; resolved evidence does not mean the claim is true",
            "meaning_of_ok": "no consistency error was found: ids match their keys, types and endpoints are valid, inferences carry rule, premises and uncertainty, observed claims have evidence. It does NOT mean identity is verified (see qualified and unverified relationships), that coverage is exhaustive, that unsealed inputs are verified, or that any timing, declared or static-to-runtime association is causation or proof of use."}


def verify_evidence(m, root, problems=None):
    """Re-resolve every evidence reference against the files under `root`: file hash, locator, value digest, seal. Returns counts and per-id status."""
    root = os.path.abspath(root)
    evs = {v["id"]: v for v in m["evidence"]}
    file_state = {}
    for i, v in evs.items():
        p = os.path.join(root, v["file"])
        if not os.path.isfile(p):
            file_state[i] = "file_missing"
        elif sha256_file(p) != v["sha256"]:
            file_state[i] = "file_changed"
        else:
            file_state[i] = "file_ok"
    stats = {"references": 0, "resolved": 0, "unresolved": 0, "protected_not_opened": 0, "digest_mismatch": 0, "file_missing": 0, "file_changed": 0}
    status = {}

    def one(x):
        stats["references"] += 1
        i = x["e"]; v = evs.get(i)
        if v is None:
            stats["unresolved"] += 1; return "unknown_evidence"
        if x.get("protected"):
            stats["protected_not_opened"] += 1; return "protected_not_opened"
        if file_state[i] == "file_missing":
            stats["file_missing"] += 1; stats["unresolved"] += 1; return "file_missing"
        if file_state[i] == "file_changed":
            stats["file_changed"] += 1; stats["unresolved"] += 1; return "file_changed"
        st, dg = resolve_locator(os.path.join(root, v["file"]), x["loc"])
        if st != "resolved":
            stats["unresolved"] += 1; return st
        if dg != x.get("digest"):
            stats["digest_mismatch"] += 1; stats["unresolved"] += 1; return "digest_mismatch"
        stats["resolved"] += 1
        return "resolved"
    for kind in ("entities", "relationships", "observations"):
        for row in m[kind]:
            sts = [one(x) for x in row.get("evidence") or []]
            status[row["id"]] = "no_evidence" if not sts else ("resolved" if all(s in ("resolved", "protected_not_opened") for s in sts) and any(s == "resolved" for s in sts) else "unresolved")
    stats["seal_states"] = _count([{"s": v["seal"]["state"]} for v in m["evidence"]], "s")
    basis = {}
    for kind in ("entities", "relationships", "observations"):
        for row in m[kind]:
            seals = {evs[x["e"]]["seal"]["state"] for x in row.get("evidence") or [] if x.get("e") in evs}
            basis[row["id"]] = "no_evidence" if not seals else ("sealed_only" if seals <= {"sealed_verified"} else "includes_unsealed_or_unverified_seal")
    stats["claims_by_seal_basis"] = _count([{"s": s_} for s_ in basis.values()], "s")
    stats["claims_by_evidence_status"] = _count([{"s": s} for s in status.values()], "s")
    stats["_status"] = status
    if problems is not None and stats["unresolved"]:
        problems.append(f"{stats['unresolved']} evidence references are unresolved ({stats['digest_mismatch']} digest mismatches, {stats['file_changed']} changed files, {stats['file_missing']} missing files); the claims that rely on them are not verified")
    out = dict(stats); status_map = out.pop("_status")
    out["status_map_size"] = len(status_map)
    verify_evidence.last_status = status_map
    return out


def trace(model_dir, target, root):
    """Follow an entity, relationship or observation id back to its evidence: each reference, its file, seal, digest result, premises of inferences."""
    m = load_model(model_dir)
    ents = {e["id"]: e for e in m["entities"]}; rels = {r["id"]: r for r in m["relationships"]}; obs = {o["id"]: o for o in m["observations"]}; evs = {v["id"]: v for v in m["evidence"]}
    if target in ents: kind, row = "entity", ents[target]
    elif target in rels: kind, row = "relationship", rels[target]
    elif target in obs: kind, row = "observation", obs[target]
    else:
        return {"ok": False, "error": "no entity, relationship or observation has that id"}

    def refs_of(rows):
        out = []
        for x in rows:
            v = evs.get(x["e"])
            if v is None:
                out.append({"loc": x["loc"], "status": "unknown_evidence"}); continue
            if x.get("protected"):
                out.append({"file": v["file"], "loc": x["loc"], "status": "protected_not_opened", "access": "protected: referenced by id, never opened", "seal": v["seal"]["state"]}); continue
            p = os.path.join(os.path.abspath(root), v["file"])
            if not os.path.isfile(p):
                st = "file_missing"
            elif sha256_file(p) != v["sha256"]:
                st = "file_changed"
            else:
                s2, dg = resolve_locator(p, x["loc"]); st = s2 if s2 != "resolved" else ("resolved" if dg == x.get("digest") else "digest_mismatch")
            out.append({"file": v["file"], "loc": x["loc"], "status": st, "seal": v["seal"]["state"]})
        return out
    res = {"ok": True, "kind": kind, "id": target, "evidence": refs_of(row.get("evidence") or [])}
    if kind == "entity":
        res["label"] = row["label"]; res["type"] = row["type"]
        res["relationships"] = [{"id": r["id"], "type": r["type"], "state": r["state"], "qualified": r["qualified"], "text": r["text"], "other": (r["to"] if r["from"] == target else r["from"])} for r in rels.values() if target in (r["from"], r["to"])][:60]
        res["relationship_count"] = sum(1 for r in rels.values() if target in (r["from"], r["to"]))
        res["observations"] = [{"id": o["id"], "kind": o["kind"], "value_state": o["value_state"], "ts": o["ts"]} for o in obs.values() if o["subject"] == target][:40]
    elif kind == "relationship":
        res["text"] = row["text"]; res["state"] = row["state"]; res["qualified"] = row["qualified"]; res["qualifications"] = row["qualifications"]
        res["from"] = ents[row["from"]]["label"] if row["from"] in ents else row["from"]; res["to"] = ents[row["to"]]["label"] if row["to"] in ents else row["to"]
        if row["state"] == "inferred":
            res["rule"] = {"id": row["rule"], "text": RULES.get(row["rule"])}
            res["premises"] = [{"id": p, "what": (ents.get(p) or rels.get(p) or {}).get("label") or (rels.get(p) or {}).get("text"), "evidence": refs_of((ents.get(p) or rels.get(p) or {}).get("evidence", [])[:3])} for p in row["premises"][:20]]
        res["observations"] = [{"id": o["id"], "kind": o["kind"], "value": o["value"], "value_state": o["value_state"], "ts": o["ts"]} for o in obs.values() if o["subject"] == target][:40]
    else:
        res["subject"] = row["subject"]; res["kind_of_observation"] = row["kind"]; res["value_state"] = row["value_state"]; res["ts"] = row["ts"]; res["value"] = row["value"]
    bad = [e for e in res["evidence"] if e["status"] not in ("resolved", "protected_not_opened")]
    res["evidence_resolved"] = bool(res["evidence"]) and not bad and any(e["status"] == "resolved" for e in res["evidence"])
    res["note"] = ("the referenced records exist with the recorded digests (evidence resolved); this does not make the claim true or verified: its own state (observed, inferred or unverified, qualified or not) says how far it is supported" if res["evidence_resolved"]
                   else "evidence NOT resolved (" + (", ".join(sorted({e['status'] for e in bad})) or "no resolvable evidence") + "): the claim must not be presented as verified")
    return res


QUERY_FILTERS = ("entity_type", "id", "relationship_type", "state", "evidence_state", "value_state", "qualified", "from_id", "to_id")


def query(model_dir, root=None, entity_type=None, id=None, relationship_type=None, state=None, evidence_state=None, value_state=None, qualified=None, from_id=None, to_id=None, limit=50):
    """Predefined filters only; read-only. evidence_state (resolved | unresolved | no_evidence) needs `root`."""
    m = load_model(model_dir)
    status = {}
    if evidence_state:
        if not root:
            return {"ok": False, "error": "evidence_state needs --root"}
        verify_evidence(m, root, None); status = dict(verify_evidence.last_status)
    ents = m["entities"]; rels = m["relationships"]; obs = m["observations"]
    if id:
        ents = [e for e in ents if e["id"] == id]; rels = [r for r in rels if r["id"] == id or id in (r["from"], r["to"])]; obs = [o for o in obs if o["id"] == id or o["subject"] == id]
    if entity_type:
        ents = [e for e in ents if e["type"] == entity_type]
        if not id:
            rels = [r for r in rels if entity_type in (r["from"].split(":")[0], r["to"].split(":")[0])]
    if relationship_type: rels = [r for r in rels if r["type"] == relationship_type]
    if state: rels = [r for r in rels if r["state"] == state]
    if qualified is not None: rels = [r for r in rels if r["qualified"] == qualified]
    if from_id: rels = [r for r in rels if r["from"] == from_id]
    if to_id: rels = [r for r in rels if r["to"] == to_id]
    if value_state: obs = [o for o in obs if o["value_state"] == value_state]
    if evidence_state:
        ents = [e for e in ents if status.get(e["id"]) == evidence_state]; rels = [r for r in rels if status.get(r["id"]) == evidence_state]; obs = [o for o in obs if status.get(o["id"]) == evidence_state]
    only_rel = bool(relationship_type or state or qualified is not None or from_id or to_id)
    only_obs = bool(value_state)
    show_e = not (only_rel or only_obs); show_r = not only_obs; show_o = bool(id or only_obs)
    filt = dict(entity_type=entity_type, id=id, relationship_type=relationship_type, state=state, evidence_state=evidence_state, value_state=value_state, qualified=qualified, from_id=from_id, to_id=to_id)
    return {"ok": True, "filters": {k: v for k, v in filt.items() if v is not None},
            "entities": [{"id": e["id"], "type": e["type"], "label": e["label"], "evidence_references": len(e["evidence"])} for e in ents[:limit]] if show_e else [], "entity_total": len(ents) if show_e else 0,
            "relationships": [{"id": r["id"], "type": r["type"], "state": r["state"], "qualified": r["qualified"], "text": r["text"]} for r in rels[:limit]] if show_r else [], "relationship_total": len(rels) if show_r else 0,
            "observations": [{"id": o["id"], "subject": o["subject"], "kind": o["kind"], "value_state": o["value_state"], "ts": o["ts"]} for o in obs[:limit]] if show_o else [], "observation_total": len(obs) if show_o else None}
