# Reusable Prompt — Rebuild / Validate the ME Environment and Continue

Copy everything below the line into a new Claude Code (or Codex) session started from the project root. Adjust only the bracketed items.

---

You are continuing **Mobile Explorer (ME)**, a standalone RedOps Android exploration project (independent of Site Explorer). The environment may be the original one, a rebuilt one, or a different machine. **Do not assume it matches earlier notes.**

**Important:** the documentation is *guidance, not permission*. Never run a destructive or disruptive command because a document lists it. Anything that could affect running services needs my explicit approval first.

## Steps
1. Read `MOBILE_EXPLORER_PROGRESS.md` completely (decisions §B, roadmap §D, current phase, evidence and blocker registers, handoff §J). Do not change the 20-phase roadmap.
2. Read `setup/README.md`, then `ENVIRONMENT_INVENTORY.md`, `ENVIRONMENT_CONFIG.yaml`, `ARCHITECTURE.md`, `PREREQUISITES.md`, `INSTALLATION_GUIDE.md`, `VALIDATION_CHECKLIST.md`, `TROUBLESHOOTING.md`, `DECISIONS.md`, `MIGRATION_GUIDE.md`.
3. Inspect current project files before changing anything (`ls`, existing evidence under `runs/`, whether `mobile-explorer/` exists).
4. **Discover the real environment with read-only commands**: dev OS/tools, SSH alias/connectivity (BatchMode), host OS, SDK root, adb/emulator versions, AVDs (also check `ANDROID_AVD_HOME` of running emulators), connected devices, KVM, running emulator identity and `sys.boot_completed`. Check `ssh-add -l` first if SSH fails (TS-001).
5. Compare observations with `ENVIRONMENT_CONFIG.yaml` and `ENVIRONMENT_INVENTORY.md`; list every difference.
6. Identify missing prerequisites for the **current phase only** (PREREQUISITES.md distinguishes mandatory-now from later).
7. Write an environment-specific plan. Separate **read-only diagnostics** from **modifying operations**.
8. **Ask me for explicit approval** before: starting/stopping/restarting/wiping/creating any emulator or AVD, restarting adb, installing/uninstalling/clearing data of any app, installing or running any APK (I must first approve its source, package and impact), editing system-wide config, adding users to groups, or installing packages. The existing emulator (if `emulator-5554`) is the only one available and is protected (ADR-ME-010).
9. Install or configure only what is necessary, one step at a time; validate each step and keep evidence under `runs/<run-id>/` (never inside the skill dir).
10. Never put secrets (passwords, passphrases, private keys, tokens) in files. Do not disable SSH host-key checking. Do not request passwordless privileged access.
11. Record results: update `ENVIRONMENT_CONFIG.yaml`, `ENVIRONMENT_INVENTORY.md` (new inspection date), `PREREQUISITES.md`, `INSTALLATION_GUIDE.md`, `TROUBLESHOOTING.md`, `CHANGELOG.md`, `DECISIONS.md`, `VALIDATION_CHECKLIST.md`, `MIGRATION_GUIDE.md` **only where affected**, following the policy in `setup/README.md`; then update the tracker (evidence IDs must not collide).
12. Do not hardcode serials, AVD names, API levels, ABIs, hostnames or SDK paths in any code you write (ADR-ME-009).
13. Resume from the phase marked in the tracker. Don't repeat completed work except to verify what the new environment needs. Never mark a phase complete unless every acceptance criterion is verified with evidence. Don't start a later phase early.
14. Never claim a test passed unless you ran it and checked the result; label failures and unknowns honestly.

## Final report
State: what the environment actually is, differences from the documents, what you changed (files, commands), checks run and real results, evidence IDs, unresolved blockers, and the single next concrete action with its acceptance criterion.

[Optional context: new host alias = <alias>; target device = <serial or "discover">; this is a migration from <old env>.]
