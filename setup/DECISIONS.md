# Decision Register

IDs use the **same `ADR-ME-nnn` sequence as `../MOBILE_EXPLORER_PROGRESS.md` §B**, which is the canonical register for locked project decisions. ADR-ME-001…008 are summarized here by reference; do not alter them here. New decisions must be added to **both** places. As of 2026-10-13 the tracker contained no earlier `ADR-ME-009`, so 009–012 are new (no duplicate or conflicting ID existed).
Status values: proposed · accepted · superseded · rejected.

## Locked decisions carried from the tracker (summary only)

| ID | Title | Status |
|---|---|---|
| ADR-ME-001 | ME independent of Site Explorer | accepted |
| ADR-ME-002 | DFS exploration | accepted |
| ADR-ME-003 | Runtime outputs separate from permanent skill/reference | accepted |
| ADR-ME-004 | SSH to external Linux host initially; MCP only if evidenced | accepted |
| ADR-ME-005 | Security findings require evidence | accepted |
| ADR-ME-006 | UI engine chosen only by controlled comparison | accepted |
| ADR-ME-007 | Minimal skill structure `SKILL.md`, `scripts/`, `reference/` | accepted |
| ADR-ME-008 | 20-phase roadmap fixed | accepted |

---

## ADR-ME-009 — Environment-Independent Android Device Support
- **Date:** 2026-10-13 · **Status:** accepted (stated as a requirement by the project owner in the setup-documentation task)
- **Context:** Development currently runs against one emulator on one host. Future work must run elsewhere.
- **Decision (expanded 2026-10-13; canonical text in tracker §B, LOCKED):** The existing emulator (`emulator-5554`) is only the initial target. Device selection is configurable and discoverable; ADB targets the selected device (`-s`); discovery/selection is separate from exploration logic; version/API/ABI/model/capabilities discovered at runtime; device-specific behavior via capability checks or adapters; unsupported capabilities reported clearly; each run records the selected device and metadata; new emulators/physical devices count as supported only after an environment validation matrix. Device serials, AVD names, Android API levels, ABIs, device models, SDK paths, hostnames/IPs and usernames must **not** be hardcoded in core exploration logic. They come from configuration, environment variables, an uncommitted local override, or runtime discovery/capability checks. Unverified platforms/devices are labelled unverified, never "supported".
- **Rationale:** Portability, safe migration, avoids accidental coupling to the one emulator that happens to be available.
- **Alternatives:** Hardcode the current environment (rejected: breaks on migration); containerize everything (not evaluated).
- **Consequences:** Needs a config loader and discovery code (Phase 1/2). Docs and tests must separate observed values from defaults.
- **Validation evidence:** Documentation only (`ENVIRONMENT_CONFIG.yaml`). Not validated in code; no clean-environment test.
- **Related phases:** 0, 1, 2, 3, 4, 16, 19.

## ADR-ME-010 — Initial validation uses the existing `emulator-5554`; protected resource
- **Date:** 2026-10-13 · **Status:** accepted (owner decision; resolves tracker item D-001)
- **Context:** The only available device is `emulator-5554` (Android 10/API 29, x86_64), started by a host-side boot script that only boots the emulator and is unrelated to ME (owner clarification 2026-10-14), running `-writable-system -no-snapshot-load`.
- **Decision:** Phase 0 development and initial testing use this existing emulator **without creating, booting or switching to a separate AVD**; an APK is installed only after location, package identity and authorization are confirmed and its impact on the shared emulator's existing state is assessed. It is a *protected resource* because it is the only emulator available: ME must not stop, restart, reconfigure, wipe, reset, clear data on, uninstall apps from, or otherwise disrupt it without **explicit approval**. This decision is a development convenience, **not** permission to disrupt anything and **not** a hardcoded dependency (see ADR-ME-009).
- **Rationale:** Avoids duplicating heavy resources; no other emulator is available.
- **Alternatives:** Boot dedicated `Pixel_7`/new AVD (not chosen now; may be needed if the shared emulator's state becomes a problem for ME tests).
- **Consequences:** APK lifecycle tests (install, force-stop, `pm clear` on a *test* app) alter device state: each needs separate authorization of the specific APK and action. `-no-snapshot-load` means data is not preserved across emulator restarts. Other users of the emulator (manual adb/Appium) could interfere (unmeasured).
- **Validation evidence:** EV-009, EV-010 (identity, owner). No APK operation performed.
- **Related phases:** 0, 2.

## ADR-ME-011 — `setup/` is a permanent, continuously maintained deliverable
- **Date:** 2026-10-13 · **Status:** accepted (owner requirement)
- **Context:** Environment knowledge lived only in conversation.
- **Decision:** Maintain `setup/` (12 files) per the policy in `README.md`; the tracker stays canonical for project status; setup docs are canonical for environment knowledge.
- **Rationale:** Rebuild/migration without history; auditability.
- **Alternatives:** Notes only in the tracker (rejected: mixes concerns).
- **Consequences:** Changes to setup require reviewing the affected docs. Docs may drift if not maintained.
- **Validation evidence:** YAML parse of `ENVIRONMENT_CONFIG.yaml`; no clean-machine rebuild test.
- **Related phases:** 0, 1, 19.

## ADR-ME-012 — SSH authentication: passphrase-protected key supplied through ssh-agent; host-key checking on
- **Date:** 2026-10-13 · **Status:** accepted for the current environment (the owner followed this procedure); the alternative below is **proposed, not adopted**
- **Context:** TS-001. The agent session cannot type a passphrase.
- **Decision:** Keep the passphrase-protected key; the user loads it with `ssh-add` in the shell that launches Claude Code. Never store the passphrase in files. Never disable host-key verification. No passwordless privileged access.
- **Rationale:** Keeps the key encrypted at rest; verified working (EV-007).
- **Alternatives:** (a) dedicated passphrase-less key restricted to the host with `from=` and no forwarding — proposed for unattended runs, needs a separate decision; (b) storing the passphrase — rejected.
- **Consequences:** Manual `ssh-add` after each login/reboot; unattended automation not supported yet.
- **Validation evidence:** EV-003, EV-005, EV-007.
- **Related phases:** 0, 1, 19.

## ADR-ME-013 — UI engines run on the execution host in an isolated directory
- **Date:** 2026-10-13 · **Status:** accepted (owner architecture decision)
- **Context:** The dev VM's root disk is 99% full; ADB/emulator live on the host; npm global prefix is not user-writable.
- **Decision:** Install engines under `~/me-engines/` on the host (Appium + driver with its own `APPIUM_HOME`, Maestro from checksum-verified zip, Mobile MCP from npm), pinned versions, no sudo, no global changes. Appium listens on 127.0.0.1 only and is reached via an SSH local forward; Mobile MCP via stdio over SSH.
- **Rationale:** reversible (`rm -rf`), no effect on global tooling, engines sit next to adb.
- **Alternatives:** install on dev VM (rejected: disk); global npm install (rejected: needs root, global change).
- **Consequences:** device keeps helper packages; engines must not run concurrently (TS-012); host cleanup needed.
- **Validation evidence:** EV-025, EV-026–EV-028, EV-032. **Related phases:** 0, 1, 3, 4, 15.

## ADR-ME-014 — Primary UI engine: Appium + UiAutomator2
- **Date:** 2026-10-13 · **Status:** accepted (owner-confirmed 2026-10-13; originally proposed)
- **Context:** Comparison of Mobile MCP 1.0.10, Maestro cli-2.11.0, Appium 3.8.0 + uiautomator2 8.7.0 on S1–S8 × 3 reps against InjuredAndroid on the existing emulator (Android 10, x86_64). All passed 24/24 (Maestro after fixing my flow bug). Pass rate did not discriminate; capabilities and cost did.
- **Decision:** Appium + UiAutomator2 as primary engine for exploration (Phases 3–4), execution of generated tests (15); Mobile MCP as optional agent-assist only with an allow-list excluding install/uninstall and with daemon/forward cleanup; Maestro not used for exploration.
- **Rationale:** Appium gives structured XML source with resource-ids/bounds/clickable/scrollable, element queries, app-state queries (`queryAppState`), native gestures, scripted determinism; 2.9 s session start then 0.1–1.8 s per command. Maestro: ≈12–24 s per flow (JVM+driver each time), assertions only, no enumeration or app-state query in the tested flows. Mobile MCP: fastest calls (0.04–1.05 s) and LLM-friendly element text, but includes system UI elements, text-line format needing parsing, coordinate-based taps, exposes destructive tools, and left a daemon that blocked other engines.
- **Alternatives:** Mobile MCP primary (agent-driven, less deterministic); Maestro primary (readable flows, high latency); keep all three.
- **Consequences:** needs a managed Appium server + tunnel; 3 helper packages remain on devices; compatibility with other Android versions/ABIs/physical devices untested.
- **Validation evidence:** EV-026–EV-029, EV-031, EV-032. **Limits:** one app, one device, 8 simple scenarios, no system permission dialogs, no stress or fault injection per engine, no cost of agent tokens measured for Mobile MCP.
- **Related phases:** 0, 3, 4, 15, 16.

## ADR-ME-015 — Engine strategy: retain all three, adapters, exclusive sessions
- **Date:** 2026-10-13 · **Status:** accepted (owner decision)
- **Context:** Phase 0 comparison could not separate the engines by pass rate (24/24 each); real exploration behavior is only measurable once the ME skill exists. Concurrent engines conflicted on one device (TS-012).
- **Decision:** (1) Appium + UiAutomator2 is primary; Mobile MCP and Maestro stay installed and available. No routine cleanup may uninstall, delete or disable any engine. (2) After the skill is implemented, test it with Claude Code on all three candidates and compare exploration coverage, DFS behavior, state discovery, evidence quality, reliability, recovery and execution time. (3) Engine-specific adapters are kept separate from core exploration logic. (4) Automation sessions are exclusive and device-scoped: acquire a per-device lock before any engine session, release it and clean daemons/forwards afterwards; refuse a second engine on a locked device. (5) Phase 0 evidence is preserved; skill-integration results go to separate run directories (`runs/<run-id>/engine-evaluation/`). (6) The InjuredAndroid backup tar, `~/.maestro/` and Appium's device helper packages are not deleted without explicit approval.
- **Rationale:** keeps alternatives testable without redesign; prevents UiAutomation conflicts; avoids losing evidence or tooling.
- **Alternatives:** Appium only (rejected: forecloses evidence-based re-evaluation); concurrent engines (rejected: observed conflict).
- **Consequences:** adapter interface and session-lock design are Phase 1 requirements; host disk/maintenance for three engines; helper packages remain on the shared emulator.
- **Validation evidence:** design only. Supporting: EV-029, EV-031. Not yet implemented or tested. **Related phases:** 1, 4, 16, 18, 19.

## ADR-ME-016 — Runner execution scope, timeout enforcement and cleanup (Phase 0 prototype)
- **Date:** 2026-10-13 · **Status:** accepted · **Related phases:** 0 (AC-0.1), 1, 2, 16, 19
- **Context:** A local `timeout ssh` leaves the remote command running (TS-002, EV-013, reproduced in EV-036/EV-037). Engines conflict when two control one device (TS-012). Engine crashes leave forwards and device-side server processes (EV-033, EV-036).
- **Decision:** see tracker ADR-ME-016 (canonical text): env-marker run ownership, remote dead-man limit `T+5`, reap-before-kill on timeout, host-side advisory device lock (flock-serialized, 30 s heartbeat-renewed lease, reap-before-takeover, fail closed), lease-bound/max-lifetime daemons, adapter bound to the locked serial, exact-match forward cleanup with adapter-declared forwards and cleanup hooks, distinct result statuses (`remote_timeout_ambiguous` replaces the earlier `remote_timeout`, EV-042). Prototype in `phase0-tools/`; Phase 1 promotes and re-validates. **Amended 2026-10-14:** the limits found in the review were fixed — daemons are lease-bound, capped and reaped by a successor before takeover (OBS-015); adapters bind to the locked serial (OBS-016). The device-side `am force-stop io.appium.uiautomator2.server` hook remains device/package-scoped under the lock (not run-owned); residual cases: OBS-020.
- **Rationale:** ownership by environment survives `setsid`/daemonization and cannot hit unrelated processes; remote `timeout` alone does not catch escapees; PID files alone risk PID reuse.
- **Alternatives considered:** `ssh -tt` hangup (not tested), process-group kill only (misses `setsid` escapee, demonstrated by T2), cgroups/systemd-run (not tried), name-based `pkill` (rejected: unsafe on a shared host).
- **Consequences:** every run adds a small per-run dir on the host; lock is advisory; Linux `/proc` + same user required; adapters must declare their forwards/residue.
- **Validation evidence:** EV-033–EV-038 (13/13 final, negative control, 5× repeat), EV-040–EV-043 (review; run4 11/11 after the exit-code fix), EV-044–EV-046 (run6 19/19 after the OBS-015/016 fixes; run5 18/19 preserved). **Limits:** one host/device/engine adapter; no real network-drop test.

## ADR-ME-017 — Phase 1 skill design
- **Date:** 2026-10-15 · **Status:** proposed (owner review at Phase 1 closure) · **Related phases:** 1, 2, 3, 4
- **Context:** Phase 1 builds the minimal skill (ADR-ME-007) from the validated Phase 0 runner and adapter (ADR-ME-016) under the portability and safety constraints (ADR-ME-009, ADR-ME-010, ADR-ME-015).
- **Decision:** (1) `mobile-explorer/` at the project root with only `SKILL.md`, `scripts/`, `reference/`; tests in `tests/phase1/`, evidence in `runs/`; no copy or link into `.claude/skills/` without owner approval. (2) Promote `me_runner.py` and `engine_appium.py` byte-identical (hash-checked); add new modules; leave `phase0-tools/` untouched. (3) Include a minimal engine-agnostic DFS core with a `UIEngine` interface and a simulated engine; Phase 3/4 not implemented. (4) Run output under `runs/<run-id>/` at `ME_RUNS_DIR` (default `<cwd>/runs`), refused inside the skill, never reusing a run directory. (5) Standard-library, fail-closed configuration (environment + JSON, no secrets). (6) Exploration uses taps, BACK and app activation only; destructive labels are always skipped, submit/spend labels unless `--allow-risky`; `--authorized` is required for a real device.
- **Rationale:** keeps the validated safeguards provably unchanged, satisfies ADR-ME-015 (adapters separate from exploration logic), and makes every run auditable and reproducible.
- **Alternatives considered:** install under `.claude/skills/`; edit the runner while promoting; instructions without a driver; implement full Phase 3/4 now; YAML configuration.
- **Consequences:** two copies of the runner until Phase 1 closes (hash test detects drift); the skill is invoked by path; the Phase 1 DFS will be partly replaced in Phase 4.
- **Validation evidence:** EV-048–EV-051 (offline 18/18). Host-dependent validation pending (OBS-022).

---

### Template
```
## ADR-ME-nnn — title
Date · Status · Context · Decision · Rationale · Alternatives considered · Consequences · Validation evidence · Related phases
```

## ADR-ME-017 implementation addendum — 2026-10-19 (DEC-039/DEC-040)

Owner clarified the Phase 1 workflow: Claude reads SKILL.md and invokes/monitors/reviews the existing runtime, matching the supplied Site Explorer reference's skill/runtime pattern. No default exploration depth/action/state/total-time caps; explicit operator/test limits remain optional. Safety classification checks text, content description and resolved label together. Command timeouts, loop handling, cancellation, device ownership and recovery guards remain. The promoted runner/adapter are unchanged; inherited 1800s Appium daemon lifetime remains an operational limitation. No claim of exhaustive app coverage, unlimited uninterrupted sessions, live validation, or skill activation testing. ADR-ME-017 remains proposed for final owner review; this does not close Phase 1 or change the roadmap. Evidence EV-054, IMP-044/045.


## ADR-ME-017 closure addendum — 2026-10-20 (DEC-049)

Phase 1 closed on the owner's approval within the demonstrated scope. ADR-ME-017 is **accepted/locked**, amended: `me_runner.py` differs from the Phase 0 original only in the REAP script (DEC-044; baseline retained); `engine_appium.py` remains byte-identical. Accepted limitations are listed in the tracker, Section M.

## ADR-ME-018 — Output organization (owner requirement, 2026-10-20; DEC-050)

- **Context:** Phase 1 validation evidence sits in test-created trees (`runs/phase1-*/validation-*/`) beside ordinary run output.
- **Decision:** Ordinary application exploration writes only `runs/<run-id>/` and must not create development-validation folder trees; development/test evidence is kept separate from ordinary application results; existing evidence is never moved, deleted or rewritten; Phase 5 delivers a simple user-facing report and a clear output layout.
- **Status:** requirement locked; implementation in Phase 5 (not started early).

## ADR-ME-019 — Lifecycle operations (ACCEPTED with the closure of Phase 2, 2026-10-21, DEC-060; DEC-052..055)

- **Context:** Phase 2 needs install, launch, stop, restart, reset and reinstall of the designated app, safely and separately from exploration.
- **Decision:** permanent lifecycle commands in a separate module; exact `<command>:<package>` authorization; protected packages refused; mutating commands in the exclusive device session; `reinstall --mode clean` removes data, `--mode replace` keeps it; destructive commands need a verified backup that still matches the current data; the Android Keystore is not copied; read-only steps retry on link drops and mutating steps never do.
- **Consequence:** `pm clear` deleted the keystore master key (measured: entries 1 -> 0). That restored EncryptedSharedPreferences data is then undecryptable was first inferred and is now directly observed (OBS-035, DEC-057 erratum). Amended by DEC-055: reset and clean reinstall require an explicit acknowledgment of this limitation.

## ADR-ME-019 amendment — 2026-10-21 (DEC-055, DEC-057)
`reset` and `reinstall --mode clean` require `--acknowledge-recovery-limits <operation>:<package>` in addition to the operation authorization; restore results separate `file_restoration` from `application_state_restoration` (unverified unless a functional check is performed) and list exclusions and irreversible losses; keystore state is present / none_observed / unknown.

## ADR-ME-020 — Skill format aligned with CommunityTools conventions (owner-requested 2026-10-21; ACCEPTED with the closure of Phase 2; DEC-056, DEC-060)
- **Decision:** frontmatter with WHAT/WHEN/triggers, a short `SKILL.md` navigator with a routing table, detail in linked `reference/*.md` with a `reference/INDEX.md` navigator, Markdown links without orphans, negative rules under `## Anti-Patterns`. Not copied: blanket pre-authorization, OUTPUT_DIR trees, agent orchestration, extra skill directories. Review record: `runs/dev/phase2-followup-20261021-050020/00-communitytools-review/CONVENTIONS.md`.

## ADR-ME-019 closure note — 2026-10-21 (DEC-059, DEC-060)
`status --backup` reports a `file_comparison` (match / different / unverified) and never a restoration; the restore command keeps separate file-restoration and application-state-restoration results. ADR-ME-019 and ADR-ME-020 are accepted with the closure of Phase 2.
