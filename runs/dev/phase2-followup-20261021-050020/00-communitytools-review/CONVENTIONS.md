# CommunityTools skill-format review (read-only; 2026-10-21)

Reference repository: `/home/kali/Desktop/skillmatrix/communitytools/` (read only; not modified; ME was not installed into it; no bytecode written there; its git status was identical before and after, three untracked entries that pre-dated this work).

## Sources inspected
`CLAUDE.md`, `CONTRIBUTING.md`, `skills/INDEX.md`, `skills/skill-update/SKILL.md` and its `reference/{FRONTMATTER,STRUCTURE,ROUTING,CONTENT}.md`, `scripts/skill_linter.py`, and the representative skills `skills/mobile-security/` (SKILL.md 84 lines, flat `reference/`, `reference/scenarios/`) and `skills/qa-automation-se/` (SKILL.md 175 lines, `reference/INDEX.md` loading manifest, setup/handoff files).

## Common conventions (stated by the repo's own guidance and enforced by `skill_linter.py`, or shared by both skills)
1. `SKILL.md` starts with YAML frontmatter containing `name:` and `description:` (linter: presence). Name: lowercase letters, digits, hyphens, ≤64 chars, no reserved words; description: ≤1024 chars, third person, says WHAT it does and WHEN to use it with trigger phrases (FRONTMATTER.md).
2. `SKILL.md` is a short navigator (cap 150 lines); detail lives in `reference/*.md` (cap 200 lines each; scenarios 400). Progressive disclosure: SKILL.md says what and when, references say how.
3. Template sections: title, scope paragraph, When to use, a short workflow (≤30 lines), References, Anti-Patterns. `mobile-security` follows it (Scope, Coverage contract, When to use, Methodology, References grouped with one-line descriptions, Anti-patterns).
4. All references are Markdown links `[text](relative/path)` that resolve (linter: LINK) and every reference file is linked from some other file (linter: ORPHAN).
5. Uppercase `DO NOT` / `MUST NOT` / `NEVER` appear only inside an `## Anti-Patterns` section or fenced code (linter: NEGATIVE; the pattern is case-sensitive).
6. Paths are relative; placeholders (`<TARGET>`) instead of concrete identifiers.

## Skill-specific or inconsistent (not adopted as requirements)
- `model:` in the `skill-update` frontmatter (only that skill).
- `qa-automation-se`: `reference/INDEX.md` as a tiered loading manifest, `HANDOFF.md`, `setup.sh`, `node_modules`, a `Rules` section, SKILL.md of 175 lines (over the stated cap, so the cap is not universally met).
- Gerund naming ("processing-pdfs") is a recommendation; the repo's own skills (`mobile-security`, `qa-automation-se`) use noun phrases.
- README.md is "required" in STRUCTURE.md but "optional (≤100 lines)" in the SKILL.md template (inconsistent).
- Optional extra directories (`agents/`, `tools/`, `templates/`, `outputs/`, `CLAUDE.md`).
- A top-level `skills/INDEX.md` router and the coordinator/executor/skeptic agent architecture belong to the repo's engagement workflow.

## Adopted by mobile-explorer
- Frontmatter `name: mobile-explorer` (valid; a noun phrase like its siblings) and a WHAT + WHEN + triggers + "not for" description (third person, under 1024 characters).
- `SKILL.md` 86 lines (cap 150; ME's own stricter 120 is kept): purpose, When to use, Prerequisites, a Routing table (task → references → commands), Exploration flow, Lifecycle flow, Authorization boundaries, Outputs, References, Anti-Patterns.
- Detail moved to linked references: `exploration.md` (new), `lifecycle.md` (updated), `INDEX.md` (new navigator, the `qa-automation-se` idea), plus the existing `interfaces.md`, `configuration.md`, `evidence-and-recovery.md`.
- Markdown links everywhere; negative rules gathered under `## Anti-Patterns`.
- Verified with CommunityTools' own linter rules applied to a copy of ME (0 violations; the baseline had 4 orphan violations) and with a check that every `--flag` and example command in the docs matches the real CLI parser (27/27 flags exist; 12/12 examples parse).

## Intentional differences (ME keeps)
- Minimal skill directory: `SKILL.md`, `scripts/`, `reference/` only (ADR-ME-017); no README.md, `tools/`, `outputs/` or `CLAUDE.md`.
- The reusable runtime lives in `scripts/` inside the skill (CommunityTools skills keep tools at repo level or in per-skill folders).
- No blanket pre-authorization: CommunityTools' `CLAUDE.md` states the user is pre-authorized for all testing; ME requires per-request authorization (`--authorized`, `--authorize <command>:<package>`, `--acknowledge-recovery-limits`) and keeps owner-defined boundaries.
- No `OUTPUT_DIR` tree, agent orchestration (coordinator/executor/skeptic), single-owner rule files, exploration limits or security workflow content copied; ME keeps default uncapped depth-first exploration and `runs/<run-id>/` outside the skill.
- No dependency on files outside the ME skill (links stay inside `mobile-explorer/`).
