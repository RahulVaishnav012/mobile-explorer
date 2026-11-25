"""Independent format audit of mobile-explorer against the CommunityTools conventions (read-only). Complements the CommunityTools linter."""
import re, sys, os, glob, argparse, shlex
sys.dont_write_bytecode = True
root = "mobile-explorer"; out = []
def ok(name, cond, detail=""): out.append((name, bool(cond), detail)); return cond
skill = open(f"{root}/SKILL.md").read()
m = re.match(r"^---\nname: (.+)\ndescription: (.+)\n---\n", skill)
ok("frontmatter has name and description", m)
name, desc = (m.group(1), m.group(2)) if m else ("", "")
ok("name: lowercase letters, digits, hyphens, <=64", re.fullmatch(r"[a-z0-9-]{1,64}", name), name)
ok("name: no reserved words (anthropic, claude)", not re.search(r"anthropic|claude", name))
ok("description: non-empty, <=1024 chars, no XML tags", 0 < len(desc) <= 1024 and not re.search(r"<[a-z/]", desc), f"{len(desc)} chars")
ok("description: says WHAT (explores/controls) and WHEN ('Use when')", re.search(r"^(Explores|Controls)", desc) and "Use when" in desc)
ok("description: third person (no I/you/we)", not re.search(r"\b(I|you|your|we|my)\b", desc, re.I))
n = skill.count("\n"); ok("SKILL.md <= 150 lines (CommunityTools) and <= 120 (ME's own cap)", n <= 120, f"{n} lines")
for sec in ("## When to use", "## Prerequisites", "## Routing", "## Exploration flow", "## Lifecycle flow", "## Authorization boundaries", "## Outputs", "## References", "## Anti-Patterns"):
    ok(f"SKILL.md section present: {sec}", sec in skill)
refs = sorted(glob.glob(f"{root}/reference/*.md"))
for r in refs: ok(f"{os.path.basename(r)} <= 200 lines", open(r).read().count("\n") <= 200, f"{open(r).read().count(chr(10))} lines")
# links
LINK = re.compile(r"\[(?P<t>[^\]]+)\]\((?P<u>[^)]+)\)"); linked = set(); bad = []
for f in [f"{root}/SKILL.md"] + refs:
    incode = False
    for line in open(f).read().splitlines():
        if line.lstrip().startswith("```"): incode = not incode; continue
        if incode: continue
        for mm in LINK.finditer(line):
            u = mm.group("u").split("#")[0]
            if u.startswith(("http", "mailto")): continue
            t = os.path.normpath(os.path.join(os.path.dirname(f), u)); linked.add(t)
            if not os.path.exists(t): bad.append((f, u))
            if not t.startswith(root + os.sep): bad.append((f, "leaves the skill: " + u))
ok("every Markdown link resolves and stays inside the skill", not bad, str(bad) if bad else f"{len(linked)} distinct targets")
for r in refs: ok(f"reference linked from another file: {os.path.basename(r)}", os.path.normpath(r) in linked)
# negatives only under Anti-Patterns (case-sensitive like the linter)
NEG = re.compile(r"\b(DO NOT|MUST NOT|NEVER)\b"); viol = []
for f in [f"{root}/SKILL.md"] + refs:
    anti = False; incode = False
    for i, line in enumerate(open(f).read().splitlines(), 1):
        if line.lstrip().startswith("```"): incode = not incode; continue
        if incode: continue
        if line.startswith("## "): anti = "anti-pattern" in line.lower()
        if NEG.search(line) and not anti: viol.append((f, i))
ok("uppercase DO NOT / MUST NOT / NEVER only under Anti-Patterns", not viol, str(viol))
# docs vs CLI
sys.path.insert(0, f"{root}/scripts"); import me
ap = me.build_parser(); opts = set(); cmds = {}
for a in ap._actions:
    if isinstance(a, argparse._SubParsersAction):
        for nme, sp in a.choices.items():
            cmds[nme] = {o for act in sp._actions for o in act.option_strings}
            for sa in sp._actions:                                   # nested sub-commands (agent ...): their flags count too
                if isinstance(sa, argparse._SubParsersAction):
                    for sn, ssp in sa.choices.items(): cmds[nme] |= {o for act in ssp._actions for o in act.option_strings}
            opts |= cmds[nme]
    else: opts |= set(a.option_strings)
mentioned = set()
for f in [f"{root}/SKILL.md"] + refs: mentioned |= set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", open(f).read()))
ok("every --flag in the docs exists in the real CLI", mentioned <= opts, str(sorted(mentioned - opts)) if mentioned - opts else f"{len(mentioned)} flags")
named = set()
for f in [f"{root}/SKILL.md"] + refs: named |= set(re.findall(r"`(doctor|devices|select|explore|apk-info|status|install|launch|stop|restart|backup|restore|reset|reinstall|observe|compare-states|compare-graphs|compare-engines|report|verify-run|platform|correlate|permissions-diff|permissions|device-state|permission-prompts|permission-set|permission-matrix|device-behavior|agent)\b", open(f).read()))
ok("every CLI command is documented and every documented command exists", named == set(cmds), f"{sorted(set(cmds) ^ named)}")
examples = ["compare-engines runs/a runs/b", "explore --package com.example.app --authorized --engine maestro --policy-file p.json", "explore --package com.example.app --authorized --input-policy pol.json --max-retries 1 --no-back-actions", "explore --package com.example.app --authorized --resume runs/me-1", "compare-graphs runs/a runs/b", "explore --package com.example.app --authorized --scroll-stall-k 3 --variant-sample 20 --policy-file policy.json", "observe --package com.example.app --authorized --step scroll-down:end --step capture", "compare-states a.json b.json", "explore --package com.example.app --authorized", "explore --package com.example.app --authorized --serial emulator-5554", "select --serial emulator-5554", "status --package com.example.app",
            "status --package com.example.app --backup /h/.me-runs/me-1/lifecycle/backup/x/backup.json", "apk-info --package com.example.app --from-installed",
            "install --package com.example.app --apk-set /h/a --mode replace --authorize install:com.example.app",
            "reset --package com.example.app --backup /h/b.json --authorize reset:com.example.app --acknowledge-recovery-limits reset:com.example.app",
            "reinstall --package com.example.app --mode clean --apk-set /h/a --backup /h/b.json --authorize reinstall:com.example.app --acknowledge-recovery-limits reinstall-clean:com.example.app",
            "backup --package com.example.app --verify /h/b.json", "restore --package com.example.app --backup /h/b.json --authorize restore:com.example.app"]
bad_ex = []
for e in examples:
    try: ap.parse_args(shlex.split(e))
    except SystemExit: bad_ex.append(e)
ok("documented example commands parse with the real parser", not bad_ex, f"{len(examples) - len(bad_ex)}/{len(examples)}")
ok("skill directory minimal (SKILL.md, scripts/, reference/)", sorted(os.listdir(root)) == ["SKILL.md", "reference", "scripts"], str(sorted(os.listdir(root))))
ok("no hardcoded device/host/package values in the docs", not re.search(r"b3nac|injured|192\.168|mobile-explorer-host|/home/kali", "".join(open(f).read() for f in [f"{root}/SKILL.md"] + refs)))
for nme, cond, d in out: print(("PASS " if cond else "FAIL ") + nme + (f"  [{d}]" if d else ""))
print(f"\n{sum(1 for _, c, _ in out if c)}/{len(out)} checks pass"); sys.exit(0 if all(c for _, c, _ in out) else 1)
