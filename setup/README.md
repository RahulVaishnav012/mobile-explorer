# Mobile Explorer — Setup Documentation

This directory is the permanent record of how the Mobile Explorer (ME) development and execution environment is built, validated, diagnosed, changed and moved. It exists so that a new developer or a new Claude Code/Codex session can start **without any conversation history**.

> Documentation here is **guidance, not permission**. Nothing in these files authorizes a destructive or disruptive command. Anything that touches the existing (only) emulator needs explicit approval (see [DECISIONS.md](DECISIONS.md), ADR-ME-010).

## How the pieces relate

| Piece | Location | Role |
|---|---|---|
| Progress tracker | `../MOBILE_EXPLORER_PROGRESS.md` | Canonical roadmap (Phases 0–19), acceptance criteria, evidence register, blockers, handoff |
| Setup docs (this dir) | `./` | How to build/validate/migrate the environment; environment decisions and history |
| ME skill (Phase 1, COMPLETE 2026-10-20) | `../mobile-explorer/` (`SKILL.md`, `scripts/`, `reference/`) | Minimal permanent skill: skill-led invocation of the runtime DFS; accepted limitations in tracker Section M |
| Runtime evidence | `../runs/<run-id>/` | Generated outputs (screenshots, logs, device info). Never stored in the skill dir |

The progress tracker owns *project status*. Setup docs own *environment knowledge*. Facts that appear in both must agree; if they differ, re-verify and fix both.

## Directory overview

| File | Purpose |
|---|---|
| [ENVIRONMENT_CONFIG.yaml](ENVIRONMENT_CONFIG.yaml) | Machine-readable config template: portable defaults + separated observed values |
| [PREREQUISITES.md](PREREQUISITES.md) | Every requirement, where it lives, how to check it, mandatory vs later-phase |
| [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) | Ordered setup for a new compatible environment (dev machine vs execution host) |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Confirmed vs approved vs proposed vs unvalidated architecture |
| [ENVIRONMENT_INVENTORY.md](ENVIRONMENT_INVENTORY.md) | Last observed environment (dated, evidence-based) |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Issue knowledge base (symptom → cause → fix) |
| [CHANGELOG.md](CHANGELOG.md) | History of setup-relevant changes |
| [DECISIONS.md](DECISIONS.md) | Architecture/environment decision register |
| [VALIDATION_CHECKLIST.md](VALIDATION_CHECKLIST.md) | Checks to run after install, migration or upgrade |
| [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) | Moving to another machine/host/device |
| [PHASE3_SCOPE.md](PHASE3_SCOPE.md) | Phase 3 implementation scope proposal: deliverables, acceptance criteria, tests, owner decisions (planning only; Phase 3 not started) |
| [PHASE2_SCOPE_AND_AUTHORIZATIONS.md](PHASE2_SCOPE_AND_AUTHORIZATIONS.md) | Proposed Phase 2 scope and the authorizations needed before any lifecycle mutation (planning only) |
| [claude/REBUILD_AND_CONTINUE_PROMPT.md](claude/REBUILD_AND_CONTINUE_PROMPT.md) | Reusable prompt for a future Claude session |

## Recommended reading order

1. `../MOBILE_EXPLORER_PROGRESS.md` — sections A, B, D and J (handoff).
2. [ARCHITECTURE.md](ARCHITECTURE.md) — what is real vs planned.
3. [ENVIRONMENT_INVENTORY.md](ENVIRONMENT_INVENTORY.md) — what was last seen.
4. [PREREQUISITES.md](PREREQUISITES.md) → [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) (building) or [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) (moving).
5. [VALIDATION_CHECKLIST.md](VALIDATION_CHECKLIST.md) — prove it works.
6. [TROUBLESHOOTING.md](TROUBLESHOOTING.md) and [DECISIONS.md](DECISIONS.md) as needed.

A new Claude session should instead use [claude/REBUILD_AND_CONTINUE_PROMPT.md](claude/REBUILD_AND_CONTINUE_PROMPT.md).

## Is an environment ready?

An environment is **ready for Phase 0 work** only when every *mandatory-now* item in [VALIDATION_CHECKLIST.md](VALIDATION_CHECKLIST.md) has been **executed and passed in that environment**, with evidence retained under `../runs/`. Presence of tools alone is not readiness. Items never run are `NOT RUN`, not passed.

Current status (2026-10-13): the original environment passed a subset (SSH, KVM, SDK tools, boot readiness, one screenshot, stderr separation, local SSH timeout). No clean-environment rebuild has been tested, so **reproducibility from these documents is untested.**

## Reconstructing an environment

Follow [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) from the top, starting with the read-only discovery steps; reuse what already exists (SDK, emulator, device) instead of reinstalling. Then run the validation checklist.

## Maintenance policy (mandatory)

When a change affects setup, configuration, dependencies, environment assumptions or reproducibility, review and update **as applicable** (do not edit mechanically; do review each):

1. `ENVIRONMENT_CONFIG.yaml` — values or schema changed.
2. `PREREQUISITES.md` — requirements changed.
3. `INSTALLATION_GUIDE.md` — procedures changed.
4. `ARCHITECTURE.md` — responsibilities or design changed.
5. `ENVIRONMENT_INVENTORY.md` — observed environment changed (update the inspection date).
6. `TROUBLESHOOTING.md` — an issue was diagnosed or resolved.
7. `CHANGELOG.md` — any meaningful change.
8. `DECISIONS.md` — a decision was made or changed.
9. `VALIDATION_CHECKLIST.md` — validation requirements changed.
10. `MIGRATION_GUIDE.md` — portability/migration procedure changed.
11. `../MOBILE_EXPLORER_PROGRESS.md` — implementation progress or acceptance evidence changed.

Rules: when a fix changes a procedure, document the new correct procedure **and** the legacy failure. Never record something as validated unless it was run. Never rely on conversation history as the only record. No secrets in any file here.
