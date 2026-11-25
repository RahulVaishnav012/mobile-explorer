"""Per-run output directory (outside the skill). One fresh directory per execution; never reused, never deleted."""
import json, os, time

SKILL_VERSION = "0.1.0"
SUBDIRS = ("device", "states", "screenshots", "hierarchy", "actions", "logs", "errors")


def iso(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t))


class RunDir:
    def __init__(self, runs_dir, run_id, subdirs=SUBDIRS):
        self.run_id = run_id
        self.path = os.path.join(runs_dir, run_id)
        os.makedirs(runs_dir, exist_ok=True)
        os.makedirs(self.path, exist_ok=False)                   # refuses to reuse an existing run directory
        for d in subdirs:                                         # exploration runs use the default; lifecycle runs pass their own
            os.makedirs(os.path.join(self.path, d))
        self.manifest = {"schema": "me.run/1", "run_id": run_id, "skill_version": SKILL_VERSION,
                         "started_at": iso(), "finished_at": None, "status": "running", "termination_reason": None,
                         "errors": []}

    def p(self, *parts):
        return os.path.join(self.path, *parts)

    def write_json(self, rel, obj):
        tmp = self.p(rel + ".tmp")
        with open(tmp, "w") as fh:
            json.dump(obj, fh, indent=1, sort_keys=False)
        os.replace(tmp, self.p(rel))                              # atomic: readers never see a half-written file
        return rel

    def write_bytes(self, rel, data):
        with open(self.p(rel), "wb") as fh:
            fh.write(data)
        return rel

    def append_jsonl(self, rel, obj):
        with open(self.p(rel), "a") as fh:
            fh.write(json.dumps(obj) + "\n")

    def log(self, msg):
        line = f"{iso()} {msg}"
        with open(self.p("logs", "run.log"), "a") as fh:
            fh.write(line + "\n")

    def update_manifest(self, **kw):
        self.manifest.update(kw)
        self.write_json("manifest.json", self.manifest)

    def add_error(self, code, message, **extra):
        err = dict(code=code, message=str(message)[:500], t=iso(), **extra)
        self.manifest["errors"].append(err)
        self.write_json(f"errors/error-{len(self.manifest['errors']):03d}.json", err)

    def finish(self, status, reason, **kw):
        self.update_manifest(status=status, termination_reason=reason, finished_at=iso(), **kw)
