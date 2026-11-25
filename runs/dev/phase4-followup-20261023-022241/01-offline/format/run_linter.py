"""Apply CommunityTools' own skill_linter rules (imported read-only, no bytecode written there) to a COPY of mobile-explorer
laid out as <sandbox>/skills/mobile-explorer/. Nothing in CommunityTools is modified and ME is not installed into it."""
import sys, os, shutil, importlib.util, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
LINTER = "/home/kali/Desktop/skillmatrix/communitytools/scripts/skill_linter.py"
src, out = Path(sys.argv[1]).resolve(), sys.argv[2]
sandbox = Path(tempfile.mkdtemp(prefix="linter-sandbox-")); dest = sandbox / "skills" / "mobile-explorer"
shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__"))
spec = importlib.util.spec_from_file_location("skill_linter", LINTER); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.REPO, m.SKILLS = sandbox, sandbox / "skills"
v = []
m.check_caps(v); m.check_frontmatter(v); m.check_negatives(v); m.check_despecialization(v); m.check_links(v); m.check_orphans(v)
lines = [f"linter rules applied to a copy of {src} (CommunityTools' skill_linter.py imported read-only)", f"violations: {len(v)}"] + ["  " + x.replace(str(sandbox) + "/", "") for x in v]
open(out, "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
shutil.rmtree(sandbox)
