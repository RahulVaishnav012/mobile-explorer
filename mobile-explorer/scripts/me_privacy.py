"""Privacy helpers shared by the derived layers (model, surface, QA plan). Offline and read-only.
A heuristic can only look for values the records themselves show as typed (quoted in an action reason as typed '...', or held as the text of an editable element in a capture or state record). It can NOT find a value
the records never show, so a clean scan is not proof that nothing sensitive is present: sensitive SOURCE evidence (an unredacted old run) is marked as such and derived outputs are created owner-only."""
import json, os, re

EDITABLE_CLASS = re.compile(r"(?i)edittext|textfield|textinput|autocomplete|searchview")
PLACEHOLDER_PREFIXES = ("password", "email", "search", "input", "type something", "select an item")
SECRET_SHAPES = (re.compile(r"Bearer\s+[A-Za-z0-9._-]{12,}"), re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}"))


def typed_values_of_run_dir(path):
    vals = set()
    if not path or not os.path.isdir(path):
        return vals
    ap = os.path.join(path, "actions", "actions.jsonl")
    if os.path.isfile(ap):
        try:
            with open(ap, encoding="utf-8") as f:
                for l in f:
                    if l.strip():
                        for m in re.finditer(r"typed '([^'<][^']{2,80})'", json.loads(l).get("reason") or ""):
                            vals.add(m.group(1))
        except (OSError, ValueError):
            pass
    for sub in ("captures", "states"):
        d = os.path.join(path, sub)
        if not os.path.isdir(d):
            continue
        for n in sorted(os.listdir(d)):
            if not n.endswith(".json"):
                continue
            try:
                doc = json.load(open(os.path.join(d, n), encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for e in (doc.get("elements") or []) if isinstance(doc, dict) else []:
                if e.get("editable"):
                    for k in ("text", "label"):
                        v = (e.get(k) or "").strip()
                        if len(v) >= 3 and not v.startswith("<") and "•" not in v and v not in ((e.get("desc") or ""), (e.get("resource_id") or "")) and not v.lower().startswith(PLACEHOLDER_PREFIXES):
                            vals.add(v)
    return vals


def run_dirs_from_files(root, files):
    out = set()
    for f in files:
        for marker in ("/actions/", "/states/", "/captures/", "/transitions/"):
            if marker in f:
                out.add(os.path.join(root, f.split(marker)[0])); break
    return sorted(out)


def scan_dir(directory, values, skip=("build-info.json", "SENSITIVE-DO-NOT-SHARE.md")):
    """-> {file: number of distinct values present}; the values themselves are never returned."""
    hits = {}
    vs = [v for v in values if v]
    for n in sorted(os.listdir(directory)):
        p = os.path.join(directory, n)
        if n in skip or not os.path.isfile(p):
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        c = sum(1 for v in vs if v in t)
        if c:
            hits[n] = c
    return hits


def secret_shaped(text):
    return [p.pattern[:12] for p in SECRET_SHAPES if p.search(text or "")]


def restrict(directory):
    """Owner-only access for a sensitive output: directories 700, files 600. Contents are not touched."""
    for dp, dn, fn in os.walk(directory):
        os.chmod(dp, 0o700)
        for f in fn:
            os.chmod(os.path.join(dp, f), 0o600)
