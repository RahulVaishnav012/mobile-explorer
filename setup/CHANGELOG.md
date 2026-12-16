# Setup Changelog

Newest first. Only record validation that was actually performed.

## 2026-12-16 (3) — Phase 16: lifecycle delivery protection, grant identity, history linkage; readiness not_ready (IN_PROGRESS)
- **Change:** mutating lifecycle steps are ledgered and never replayed after unknown delivery (owner token as the only exception); one grant cannot be spent twice through an amended file; earlier unresolved actions relate to every case, exploration and agent session of the package and device (runs tree scanned); L1 reviewed decision recorded (bound to one run and key).
- **Validation:** offline: all 26 suites, 495 of 495. Live (read-only only): two readiness rounds: round 1 not healthy, round 2 healthy, result not_ready. No mutating device action.
- **Limitations:** the earlier four stop attempts predate the ledger; the readiness result is a measurement, not a cause; no live proof of the new lifecycle protection yet.
- **Related:** DEC-170, IMP-166.

## 2026-12-16 (2) — Phase 16 post-L1: stop-attempt audit, late-effect deadline, L3b local gate check (IN_PROGRESS)
- **Change:** late-effect observation calls are bounded by the remaining window where the engine supports it, overruns are reported, no reconnect-retry inside the window; validation descriptions corrected; link-readiness proposal.
- **Validation:** offline recovery16 36 of 36, all suites 488 of 488; live (local files only): L3b once, blocked with prior_unresolved_action, no device contact. No device action under this round.
- **Limitations:** the socket timeout bounds each blocking operation, not a trickling response; the server-side request is not cancelled. L1 uncertainty unresolved. Lifecycle-stop replay discipline is a proposal only.
- **Related:** DEC-169, IMP-165.

## 2026-12-16 — Phase 16 first live stage: L1 executed (inconclusive, infrastructure); L2, L3, L3b, T1 not executed
- **Change:** late-effect observation no longer counts an observation that completed after the window as an in-window result.
- **Validation:** live: L1 once (tap delivered, long-press unknown delivery after a connection reset, Back not attempted); offline: recovery16 35 of 35 after the fix.
- **Limitations:** the unknown long-press of L1 blocks later HoldLab runs of the same case via the cross-run gate until the owner decides; the host link was degraded throughout.
- **Related:** DEC-168, IMP-164.

## 2026-12-15 (3) — Phase 16 second correction round (IN_PROGRESS; no live validation)
- **Change:** gate-only runs start no session or lock; prior-action decisions must verify a condition relevant to the earlier effect; ranking ignores unidentifiable controls; live package rewritten (exact hashes, order, budgets, per-channel final state, coverage map, scope decisions); ScrollLab statement corrected (stale reading).
- **Validation:** recovery16 35, cleanup16 9, full offline run 487 of 487 passed after the last code edit.
- **Limitations:** nothing demonstrated on a device.
- **Related:** DEC-167, IMP-163.

## 2026-12-15 (2) — Phase 16 offline reconciliation round (IN_PROGRESS; no live validation)
- **Change:** identifier-kind ranking; cross-run unresolved-action scan and gate; request-level Appium non-dispatch proof; separate fault authorization and `qa fault-signal`; identity-verified cleanup of interrupted runs (`me_cleanup.py`); live package rewritten with concrete items.
- **Validation:** `recovery16` 33, new `cleanup16` 9 (the real lock, reap and forward scripts run locally under a temporary HOME with a fake adb); full offline regression run, two skill failures caused by my edits fixed and re-run.
- **Limitations:** nothing demonstrated on a device; remote cleanup after a killed run relies on the Phase 0 takeover; Maestro and Mobile MCP prove nothing about non-dispatch.
- **Related:** DEC-166, IMP-162.

## 2026-12-15 — Phase 16 offline completion (IN_PROGRESS; no live validation)
- **Change:** delivery ledger, persistent and locked budgets, late-effect observation, verified re-entry (`back`, `activate_app`, `launch`), stale detection, reliability and retrospective reports, recovery decisions on the graph, v1 and agent-led paths, Appium proof of a refused connection, test-only fault window; reference `recovery.md`, generic policy and authorization example.
- **Validation:** new suite `recovery16` 29 of 29 (incl. hard termination of a local worker, 8-process concurrency, torn records, mutants); regression 13 suites, 290 of 290. Retrospective reports over existing AuthLab, NIA and wdiodemoapp runs (these did not execute the Phase 16 recovery code).
- **Limitations:** nothing demonstrated on a device; Maestro and Mobile MCP cannot prove non-dispatch; ledger is per run; identifier-kind ranking not implemented; engine/session cleanup not re-validated. Live package proposed, not authorized.
- **Related:** DEC-164, DEC-165, IMP-161.

## 2026-12-10 (2) — Phase 15 ninth step: scroll cause found (area-only scrollGesture form); H attempt blocked by the host link
- **Change:** the Appium scroll defaults to the element-origin form of `mobile: scrollGesture` (flagged area fallback, form recorded).
- **Validation:** one diagnostic gesture delivered and moved the ScrollLab list (rows 001-002 left, 006-008 entered); five earlier area-form attempts moved nothing; 42 offline checks pass; the fix is not yet verified by a QA run.
- **Limitations:** two diagnostic runs and the H attempt lost to link resets; the control gesture, the prompt flow and G not run.
- **Related:** DEC-155, IMP-152, EV-158.

## 2026-12-10 — Phase 15 eighth step: offline verification (emulator not running)
- **Change:** attribute-aware surface deduplication; policy support in the authorization builder.
- **Validation:** 41 phase 15 checks pass, including the deduplication on the actual saved ScrollLab hierarchy; prepared diagnostic specs and the H authorization checked against code and captures; no device contact.
- **Limitations:** diagnostic runs and the fresh prompt attempt not run; nothing consumed.
- **Related:** DEC-154, IMP-151, EV-157.

## 2026-12-03 (2) — Phase 15 seventh step: Wi-Fi visible-response validated; G1 blocked before any gesture
- **Change:** swipe surface dedupe (one scrollable = one surface).
- **Validation:** Wi-Fi scenario passed with hierarchy and screenshot captured offline and a verified restoration; session-conflict fix live-validated for that operation; 40 phase 15 checks pass.
- **Limitations:** G1 not delivered (needs the owner's budget ruling); fresh prompt attempt not authorized yet.
- **Related:** DEC-153, IMP-150, EV-156.

## 2026-12-03 — Phase 15 sixth step: emulator down; allowance reconciliation; scroll variants and offline Wi-Fi screenshot
- **Change:** diagnostic scroll variants (percent unit, element origin, inset area); screenshot while offline in the Wi-Fi scenario.
- **Validation:** 39 phase 15 checks and 28 permission checks pass; no device contact (no emulator running).
- **Limitations:** device state unknown until the emulator is started; scroll diagnosis, Wi-Fi validation and any fresh prompt test not run.
- **Related:** DEC-152, IMP-149, EV-155.

## 2026-12-07 — Phase 15 fifth step: pending prompt inspected; permission policy and session-conflict hardening (offline)
- **Change:** `me.permission-policy/1` policy check (budgets, expiry, special-access refusal, agent acknowledgement where allowed); bounded engine resume, diagnostic screenshot and re-observation around dump-needing guarded operations; diagnostic image in the standalone prompt inspection.
- **Validation:** standalone prompt inspection succeeded live (read-only); 38 phase 15 checks and 28 permission checks pass; the agent-acknowledged answer was blocked by the harness and not executed.
- **Limitations:** prompt still pending and unanswered; scroll and Wi-Fi validations not run; session fix not live-validated.
- **Related:** DEC-151, IMP-148, EV-154.

## 2026-12-06 — Phase 15 fourth live step: ScrollLab, swipe, H attempted, I run
- **Change:** two-signal scroll boundary, visible-row recording, source-declared identities, trigger tap by description, engine session released around screen-dumping guarded operations.
- **Validation:** corrected swipe and Wi-Fi scenario demonstrated; ScrollLab scrolls delivered without movement (runner defect, cause open); H trigger delivered but not answered; 37 offline checks pass.
- **Limitations:** scroll and prompt flow not demonstrated; the permission screen is still in front; G not run.
- **Related:** DEC-150, IMP-147, EV-153.

## 2026-12-05 — Phase 15 third live step: Groups C, D, E, F; ScrollLab fixture built offline
- **Change:** non-interactive swipe surfaces resolved from the whole snapshot; ScrollLab fixture (source, model test, signed APK) built offline.
- **Validation:** C and F passed; D delivered gestures without observed movement (inconclusive exploratory target); E blocked by a runner defect (fixed, E35); 35 offline checks pass.
- **Limitations:** scroll remains ambiguous on the real app; swipe not demonstrated; ScrollLab not installed; H, G, I not run.
- **Related:** DEC-149, IMP-146, EV-152.

## 2026-12-04 — Phase 15 second live step: accounting controls, corrected W2, Groups C/D/E attempted, HoldLab recorded
- **Change:** single-use authorization ledger; account-value typing and pre-delivery refusal handling; gesture-surface key rule; extra Back and owner-supplied assertions.
- **Validation:** corrected W1-W2-W3 suite passed in two runs; Groups C, D, E blocked by defects found live and fixed offline (34 offline checks pass); HoldLab idle and one tap recorded, app stopped.
- **Limitations:** C, D, E not demonstrated (single authorized executions spent); long-press, permission, prompt and Wi-Fi groups not run.
- **Related:** DEC-148, IMP-145, EV-151.

## 2026-12-03 — Phase 15 first bounded live QA validation (groups A and B) and HoldLab install
- **Change:** derived-label control binding; editable-aware recorded-baseline check; first live `qa run` campaign.
- **Validation:** NIA, wdiodemoapp and AuthLab navigation suites run twice with verified identity, spec-hash-bound authorizations and start-state comparison; three negative controls demonstrated sensitivity; 30 offline checks pass.
- **Limitations:** W2 assertion defect (amendment proposed); NIA run 1 infrastructure interruption and intermittent NIA stop verification failure; groups C to I not run.
- **Related:** DEC-147, IMP-144, EV-150.

## 2026-12-02 (2) — Phase 15 amendment rule, O1 observation, HoldLab build (offline plus one navigation-only observation)
- **Change:** contradicted observed-regression assertions refuse the revision and propose an amendment with a new hash; specification disagreements preserved; extra tap permission trigger and permission-state precondition; exploratory scroll target authority.
- **Validation:** 28 offline checks and the skill suite pass; O1: three navigation taps on wdiodemoapp (emulator-5556) with verified identity, clean audit, stopped app and unchanged permissions; HoldLab model 12 of 12 and signature verified.
- **Limitations:** live `qa run`, gesture and permission features not live-validated; HoldLab not installed.
- **Related:** DEC-146, IMP-143, EV-149.

## 2026-12-02 — Phase 15 assertion semantics, target resolution and revised live package (offline)
- **Change:** exact whole-string text matching with an explicit mode; recorded-baseline check of text assertions; `contains_text` surface identity; assertion timing with extra steps; element-movement gesture response; permission restoration reported per dimension.
- **Validation:** 25 offline checks pass; skill suite 30 pass; assertions of eight real cases checked against their recorded captures (two defective absent texts found and handled); no device contact.
- **Limitations:** live paths and gesture/permission features not live-validated; wdiodemoapp targets need one navigation-only observation; no long-press target exists without a fixture.
- **Related:** DEC-145, IMP-142, EV-148.

## 2026-12-01 — Phase 15 corrections and extension to scroll, swipe, long-press, permissions and network (offline)
- **Change:** predicate-verified cleanup, dependent-case safety, precondition classes, explicit run order and chain check, gesture and guarded-operation steps, engine swipe/long-press adapters.
- **Validation:** 20 offline checks on the simulated engine, recorded snapshots and fake guarded operations; regression suites pass; no device contact.
- **Limitations:** live paths and the new Appium adapters never run; no long-press fixture; system-level restoration never measured.
- **Related:** DEC-144, IMP-141, EV-147.

## 2026-12-01 — Phase 15 offline implementation (IN_PROGRESS)
- **Change:** executable specifications for approved cases (`qa generate`), per-run authorization, interpreter (`qa run`), compare, outcome/cause model, cleanup records, negative-control twins.
- **Validation:** 14 offline checks on the simulated engine, Phase 14 fixtures and recorded captures (read-only); no device contact; no approval or authorization given.
- **Limitations:** live path and storage probe never run; no navigation between cases; preconditions about stored state are declared, not verified; cleanup executable only from approved records.
- **Related:** DEC-143, IMP-140, EV-146.

## 2026-12-01 — Phase 14 COMPLETE (owner-approved, twelve qualifications)
- **Change:** records only; Phase 15 proposal written, not started.
- **Validation:** none rerun for the closure (owner instruction); closing evidence is the recorded verifications of DEC-132 to DEC-141.
- **Limitations:** see the twelve qualifications in `setup/PHASE14_SCOPE.md` section 20.
- **Related:** DEC-142, IMP-139.

## 2026-12-01 — Final-code recording check and delay wording
- **Change:** plan states the after-capture delay and that it is not necessarily the immediate result; test README documents the baseline prerequisite.
- **Validation:** one live Forms tap on wdiodemoapp with the final code; independent recomputation of the pre-action equality; Phase 14 suite 40/40.
- **Limitations:** stage timestamps are not recorded inside observe and capture; the host-exec stage is inferred from the event log.
- **Related:** DEC-141, IMP-138, EV-145.

## 2026-12-01 — NIA process diagnostic, one-action wdiodemoapp validation, documented reference runs
- **Change:** pre-action observation record carries fingerprint basis and values.
- **Validation:** read-only diagnostic of the NIA process; one live Forms tap with snapshot after it and verified stop; regression-guard suites run with their documented reference scripts.
- **Limitations:** the cause of the NIA service start remains unresolved; the one-action run predates the stored fingerprint values, so its equality cannot be re-computed.
- **Related:** DEC-140, IMP-137, EV-144.

## 2026-12-01 — Stop verification identifies the remaining process; freshness recorded
- **Change:** stop verifier records poll history and owner of a remaining process; data operations refuse on an unverified stop; before-capture age and pre-action observation recorded; plan states freshness basis.
- **Validation:** offline only (lifecycle 31, agent 35, Phase 14 40, other affected suites); no device operation.
- **Limitations:** why the NIA process reappeared is undetermined (read-only diagnostic proposed); existing recordings have no pre-action observation record.
- **Related:** DEC-139, IMP-136, EV-143.

## 2026-12-01 — Navigation recordings on two more apps, `agent snapshot`, honest capture pairing
- **Change:** `agent snapshot`; heuristic capture pairs classified conflicting/not_determinable; exclusive vs overlapping plan counts; package-kind counts.
- **Validation:** two live navigation-only sessions (Now in Android, wdiodemoapp) with recorded capture ids and one coordinated snapshot each; independent verification 0 differences; focused suites pass.
- **Limitations:** NIA lifecycle stop did not verify (process reappeared); NIA storage changes cannot be attributed to navigation; wdiodemoapp build identity is new, not matched to older runs.
- **Related:** DEC-138, IMP-135, EV-142.

## 2026-12-01 — Phase 14 proposals completed, three-application matrix, terminal-output fix
- **Change:** complete Q7 proposals (screen, fields, observed control identity, residual state, blockers, variants), build-identity block, typed-value masking in agent digests, stale skill-structure test lists.
- **Validation:** offline only; AuthLab, Now in Android and wdiodemoapp matrices independently verified (0 differences); focused suites pass; no device operation.
- **Limitations:** capture-id path validated on AuthLab only; navigation recordings for the other two apps and an in-session storage snapshot are proposals awaiting authorization.
- **Related:** DEC-137, IMP-134, EV-141.

## 2026-12-01 — Phase 14 live AuthLab recording and measured cleanup scope
- **Change:** cleanup `measured_scope` in the QA planner; state-change patterns extended; scoped register/forget policy.
- **Validation:** one authorized live recording (registration, account removal); `verify_live.py` 0 differences; model and surface checks ok; Phase 14 tests 36 passed.
- **Limitations:** account-level restoration only; file-level and system differences remain; registration's stored keys not directly measured.
- **Related:** DEC-136, IMP-133, EV-140.

## 2026-11-19 — Phase 9 Gate D (CA persistence, automatic lifecycle, real app)
- **Change:** connectivity preflight, abandoned-journal recovery, busy-port ownership report, labelled automatic CA reprovisioning, declared-package attribution state.
- **Validation:** live on the selected AVD (reboot, Now in Android HTTPS capture, collector loss); offline 261 passed.
- **Limitations:** no persistent system-store certificate within the boundaries; attribution not verified for the real app; protocols and physical devices not validated.
- **Related:** DEC-099, IMP-097, EV-103.

## 2026-11-18 — Phase 9 Gate C part 2 (adb reverse route)
- **Change:** journaled adb reverse routing, route_upstream, non-reaping observer, request-id attribution, clock interpolation, TLS attribution fixes.
- **Validation:** live HTTP/HTTPS exchanges matched to the fixture server log; offline suites rerun (see EV-102).
- **Limitations:** intermittent proxy stall, passthrough metadata gap, HTTP/2/WebSocket/QUIC and physical devices not validated, system CA temporary.
- **Related:** DEC-098, IMP-096, EV-102.

## 2026-11-16 — Workflow records for the Now in Android sequence
- **Change:** `me_workflow.py` reads the precondition of a no-change action from the capture before it; preconditions carry `observed_capture`.
- **Validation:** workflow suite 19 passed (W19 new); 6 records validated and independently checked; no live action.
- **Limitations:** records are separate per session; no replay of the Now in Android flow.
- **Related:** DEC-090, IMP-091, EV-094.

## 2026-11-16 — Phase 8 follow-up validation
- **Change:** none to ME code; scoped policy files for the Now in Android topic-page route.
- **Validation:** live old-password rejection, current-password success, Now in Android follow/save/undo; 30 export images inspected.
- **Limitations:** For you scroll no-motion cause unestablished; no workflow record for the Now in Android flow.
- **Related:** DEC-089, IMP-090, EV-093.

## 2026-11-16 — Language scope and capability states
- **Change:** language-scope limit in every report; `status` reports optional capability states; matrix/architecture updated (future UI direction).
- **Validation:** offline lifecycle 26, report 10.
- **Related:** DEC-088, IMP-089, EV-092.

## 2026-11-16 — Application-independence review
- **Change:** lifecycle root/user/sdk tri-state and guards, launcher activity resolution and `--activity`, appId uid fallback, non-Latin dialog text blocked, single permission-package list.
- **Validation:** offline suites lifecycle 25, platform 9, requirements 13, permissions 28, agent 33, dfs 15, followup 5, engines 9, workflow 18, report 10, state 15, skill 30.
- **Limitations:** see `COMPATIBILITY_MATRIX.md`; no live validation of the changes.
- **Related:** DEC-087, IMP-088, EV-091.

## 2026-10-19 — Skill-led workflow and no default exploration caps
- **Change:** owner-confirmed skill-to-runtime workflow; CLI/library caps default to null; optional positive finite caps only for explicit operator/test scope. Combined text/description/label safety checks. Updated skill/references/current tracker and ADR-017 addendum; preserved old evidence and source baseline.
- **Validation:** offline attempt 1 20/21 (T20 test-clock defect preserved), corrected full attempt 2 21/21; depth 75, 76 states, 75 actions, fake elapsed time beyond old limit; zero destructive tap-spy calls; skill validator PASS; Phase 0 baseline 471 files identical; promoted runner/adapter unchanged.
- **Limitations:** no live/actual Claude invocation/long-session validation. Appium daemon lifetime 1800s retained; no scrolling/input/auth flows; O7 settings-toggle risk and configurable port plumbing pending. Phase 1 IN_PROGRESS.
- **Related:** DEC-039/040, IMP-044/045, EV-054, `runs/phase1-2026-10-19/skill-workflow-034647-78577b/`.

## 2026-10-15 — First live run of the skill; two safety/coverage defects fixed
- **Change:** `me_engine.py` (element label for text-less containers, in key and fingerprint) and `me_explorer.py` (destructive pattern includes `clear`); SKILL.md and reference updated; offline test T19 added.
- **Reason:** the first live run on `b3nac.injuredandroid` reached a Settings screen containing `CLEAR FLAGS`, and two menu items collapsed into one candidate.
- **Validation performed:** live `doctor`/`devices`/`select`/`explore` (exit 3 partial, 8 screens, host state unchanged apart from the app being left open); offline suite 19/19. **Not validated:** the fixed code on the device; refusal and interruption tests on the host; the Phase 0 runner suite against the promoted code.
- **Related:** DEC-038, IMP-042, IMP-043, EV-052, EV-053.

## 2026-10-15 — Phase 1 skill built and validated offline (host tests pending)
- **Change:** created `mobile-explorer/` (SKILL.md, 3 reference files, 9 scripts: promoted `me_runner.py` and `engine_appium.py` byte-identical, plus config loader, run-directory writer, CLI, engine interface, minimal DFS core, simulated engine, Appium UI engine) and `tests/phase1/` (offline suite, host-dependent suite, runner regression harness). ADR-ME-017 proposed. No setup procedure, dependency or configuration of the environment changed; no file in `phase0-tools/` or Phase 0 evidence changed.
- **Reason:** Phase 1 (owner instruction 2026-10-15).
- **Validation performed:** offline suite run 2 = 18/18 (run 1 = 17/18, test defect, preserved); Phase 0 code and evidence fingerprints identical. **Not validated:** anything needing the execution host or a device — live `doctor`/`devices`/`select`, real-app exploration, lock behaviour on the host, the Phase 0 runner suite against the promoted code (host unreachable, OBS-022).
- **Related:** ADR-ME-017, DEC-029–DEC-037, IMP-032–IMP-040, EV-048–EV-051.

## 2026-10-14 — Phase 0 closed
- **Change:** tracker status for Phase 0 set to COMPLETE (owner decision); final regression run6 19/19, run5 18/19 preserved; accepted limitations recorded in tracker Section L. No setup procedure, dependency or configuration changed.
- **Validation:** none performed for this entry beyond recomputing run results from `results.json` files. **Not claimed:** multi-device, real network drop, long-session, cross-host or additional-adapter operation.

## 2026-10-14 — OBS-015 and OBS-016 fixed (stale-run cleanup, adapter/device binding)
- **Change:** `me_runner.py`: `flock`-serialized lock scripts, heartbeat-renewed 30 s lease, `STALE`/`AMBIGUOUS` acquire results, `reap_stale` + `LOCK_TAKEOVER` (reap before takeover, fail closed), daemon watcher (lease-bound + max lifetime), persisted cleanup descriptors, device-lock guards (`DeviceMismatch`), `discover_serial`, device metadata in logs/results, new status `stale_owner_ambiguous`. `engine_appium.py`: adapter bound to the locked serial. New `test_helper_orphan.py`; `test_runner_ac01.py` gained T13–T16, T18 and a control command after every test. Docs: ARCHITECTURE §7, DECISIONS (ADR-ME-016), TROUBLESHOOTING (TS-019 resolved, TS-020, TS-021), VALIDATION_CHECKLIST, CONFIG `runner:`, PREREQUISITES (`flock`), INSTALLATION_GUIDE §15, INVENTORY (BLK-002 resolved).
- **Reason:** acceptance review findings OBS-015/OBS-016; owner request.
- **Validation performed:** run5 18/19 (T14 test-timing failure, diagnosed, preserved); run6 19/19 including T9 on the current runner, SIGKILL daemon cleanup, stale takeover with decoys and a live second run, four fail-closed cases, matching/mismatching device identity, exit 124/137, exclusivity, heartbeat beyond the lease, control command after every test; protected-resource snapshot identical. **Not validated:** real network drops, long sessions, other hosts/OS/users, other adapters, heartbeat behavior during an ssh outage longer than the lease.
- **Related:** ADR-ME-016, OBS-015/016 (resolved), OBS-020/021, EV-044–EV-047.

## 2026-10-14 — Phase 0 acceptance review; exit-code classification fix
- **Change:** `me_runner.py`: added `classify_exit` (status `remote_timeout_ambiguous` replaces `remote_timeout`); `test_runner_ac01.py`: added T12. Docs: stale statements corrected (ARCHITECTURE, INVENTORY, CONFIG), TS-018, TS-019 (open), ADR-ME-016 limits, statuses.
- **Reason:** acceptance review found a misclassification (exit 124/137 reported as timeout) and an orphaned-daemon gap.
- **Validation performed:** before/after live commands, 9-case unit table, run4 11/11 (T9 Appium tests skipped, so not re-run on the current runner), SIGKILL timing from host timestamps, orphan-daemon reproduction, evidence audit. **Not validated:** a fix for the orphan-daemon gap (not implemented).
- **Related:** EV-039–EV-043, OBS-010 (resolved), OBS-015–OBS-019.

## 2026-10-14 — Removed an unrelated tool from the project documentation
- **Change:** per owner clarification, the emulator boot script is unrelated to ME; removed the association from setup docs, config and the protected-resource wording (ADR-ME-010: protected because it is the only emulator). Test snapshot no longer checks that script's processes.
- **Validation:** text search of `setup/`, tracker and `phase0-tools/` (none left), YAML parsed, links checked. `test_runner_ac01.py` syntax checked only, **not re-run**. Raw evidence under `runs/` is unchanged except two renamed pid-snapshot files.

## 2026-10-14 — Post-restart access verified; after-restart checklist added
- **Change:** TS-001 extended with the recurrence and an after-restart checklist. **Validation:** ping, port 22, `ssh-add -l`, BatchMode login (`ok`, exit 3) and read-only host/emulator check performed; no changes made to host or emulator.

## 2026-10-13 — Runner timeout/cleanup/lock prototype validated (AC-0.1)
- **Change:** Added `phase0-tools/` (`me_runner.py`, `engine_appium.py`, `test_runner_ac01.py`; Phase 0 validation tooling, not the skill). Docs updated: ARCHITECTURE §7, DECISIONS (ADR-ME-016), TROUBLESHOOTING (TS-002 mitigated; TS-015–TS-017), VALIDATION_CHECKLIST (rows 6, 7, 25–28), ENVIRONMENT_CONFIG (`runner:` section, runner timing values), INSTALLATION_GUIDE §15.
- **Reason:** Phase 0 AC-0.1 (runner-level timeout and remote cleanup; exclusive device sessions per ADR-ME-015).
- **Validation performed:** test suite run 3 = 13/13 with independent ssh probes; run 1 (12/13, leaked forward) and run 2 (13/13 with two result flaws) preserved; negative control; 5× repeat; protected resources identical before/after; YAML parsed; links checked; no private-key patterns. **Not validated:** real network drops, long sessions, other hosts/OS/users, other engine adapters, foreign-automation detection.
- **Side effects:** per-run dirs under `~/.me-runs/` on the host (640 KB, not pruned). Two pieces of my own test residue were removed manually (forward `tcp:8200`, one UiAutomator2 server process).
- **Related:** ADR-ME-016, TS-015–TS-017, EV-033–EV-038.

## 2026-10-13 — Engine strategy confirmed (ADR-ME-014 locked, ADR-ME-015 added)
- **Change:** Appium + UiAutomator2 recorded as selected primary; Mobile MCP and Maestro retained; adapter separation, exclusive device-scoped sessions and a later three-engine skill comparison required; residue (backup tar, `~/.maestro/`, helper packages) protected. Updated config, prerequisites, installation guide, architecture, inventory, decisions.
- **Reason:** owner decision. **Validation:** documentation only; YAML parsed; links checked; no engine/package/backup/emulator change. The ADR-ME-015 design is not yet implemented or tested.

## 2026-10-13 — Engines installed on the host and compared; `pm clear` proven (Phase 0)
- **Change:** Installed Appium 3.8.0 + uiautomator2 8.7.0, Maestro cli-2.11.0, Mobile MCP 1.0.10 in `~/me-engines/` on the host (ADR-ME-013); config/prereqs/install/architecture/inventory/troubleshooting/decisions updated (ADR-ME-013, ADR-ME-014 proposed; TS-011–TS-014).
- **Reason:** owner-authorized engine comparison and InjuredAndroid testing. **Affected device state:** +3 Appium helper packages; InjuredAndroid local data erased by authorized `pm clear` (backup tar on host).
- **Validation performed:** 3 engines × 8 scenarios × 3 reps (24/24 each); `pm clear` before/after listing 22→0 files; post-run footprint diff (settings unchanged, no forwards, qemu pid unchanged). **Not validated:** engine selection by owner, other apps/devices/Android versions, runner-level timeouts.
- **Related:** ADR-ME-013, ADR-ME-014, TS-011–TS-014, EV-023–EV-032.

## 2026-10-13 — APK lifecycle validated once (Phase 0 tasks 0.8–0.12)
- **Change:** Checklist rows 15–17 updated; TS-009 added. **Reason:** owner-approved lifecycle test on `emulator-5554` for `com.intoxalock.servicecenterbeta` (EV-019–EV-021). **Side effect:** that test package remains installed on the shared emulator. **Validation:** executed with verification; data-removal effect of `pm clear` not proven; no clean-environment or multi-device test.

## 2026-10-13 — Test-APK inspection findings recorded
- **Change:** Inventory gained emulator package state; TS-008 added. **Reason:** Phase 0 task 0.8 preparation (EV-015–EV-018). **Affected files:** `ENVIRONMENT_INVENTORY.md`, `TROUBLESHOOTING.md`, tracker. **Validation:** read-only commands only; no device changes.

## 2026-10-13 — ADR-ME-009 expanded; portability requirements added to phases
- **Change:** ADR-ME-009 retitled "Environment-Independent Android Device Support" with 10 requirements (same ID, no duplicate); ADR-ME-010 restated (no separate AVD; APK safety gate). Portability requirements added to tracker Phases 0, 1, 2, 3, 4, 16, 19.
- **Reason:** Owner decision. **Affected files:** `DECISIONS.md`, tracker. **Validation:** documentation edit only; no device operation performed. **Related:** ADR-ME-009, ADR-ME-010.

## 2026-10-13 — Setup documentation system created
- **Change:** Created `setup/` (README, ENVIRONMENT_CONFIG.yaml, PREREQUISITES, INSTALLATION_GUIDE, ARCHITECTURE, ENVIRONMENT_INVENTORY, TROUBLESHOOTING, CHANGELOG, DECISIONS, VALIDATION_CHECKLIST, MIGRATION_GUIDE, claude/REBUILD_AND_CONTINUE_PROMPT).
- **Reason:** Permanent, history-independent record for rebuild, validation and migration (ADR-ME-011).
- **Affected files:** all files under `setup/`; `../MOBILE_EXPLORER_PROGRESS.md` (ADR-ME-009…012 added, D-001 resolved, change log, handoff).
- **Validation performed:** `ENVIRONMENT_CONFIG.yaml` parsed successfully with PyYAML 6.0.3 (`yaml.safe_load`). Read-only inspection of dev machine and host (versions, SDK packages, env). Not validated: installation guide on a clean machine; every ◻ command in the guide; migration procedure.
- **Related:** ADR-ME-009, -010, -011, -012; TS-001…TS-007.

## 2026-10-13 — Decisions recorded
- **Change:** ADR-ME-009 (environment independence), ADR-ME-010 (use existing `emulator-5554` as protected resource), ADR-ME-012 (ssh-agent key handling).
- **Reason:** Owner instructions and Phase 0 findings. **Validation:** documentation only; EV-007, EV-009, EV-010 support facts.

## 2026-10-13 — Phase 0 environment findings (history imported from the tracker)
- **SSH:** agent session auth fixed by loading the key into ssh-agent (TS-001; EV-001, -005, -007). Validated: `echo ok; exit 3` → `ok`, 3.
- **Host inventory:** KVM usable, SDK tools, 3 AVDs, `emulator-5554` listed (EV-006, EV-008).
- **Emulator identity:** running AVD missing from the default listing, explained by `ANDROID_AVD_HOME` (TS-003; EV-009, EV-010).
- **Screenshot, stderr, timeout:** EV-011, EV-012, EV-013 (TS-002 remote process not killed by client timeout).
- **Dependency versions observed** (not changed): adb 37.0.0, emulator 36.4.9.0, cmdline-tools 12.0, Java 25.0.3, Python 3.13.12, Node 22.22.2, Appium 3.8.0 + uiautomator2 8.7.0 (dev VM only).
- **No environment changes were made by ME work to date** (no installs, no emulator operations, no APKs).

## 2026-10-19 — Phase 1 corrections (Phase 1 remains IN_PROGRESS)
- Appium ports and a configurable daemon backstop (`ME_APPIUM_DAEMON_MAX_SECONDS`, default 86400) now reach the engine via `make_appium_engine`; promoted runner/adapter unchanged. DEC-041, IMP-046, EV-055.
- Live suite made safe (deny filter, evidence-based sync, ownership cleanup). Offline 27/27. Online suite and 19 promoted-runner regressions NOT RUN: host unreachable, ssh agent empty.

- 2026-10-19: host reachable again; online suite 9/9, promoted-runner regressions 18/19 then 19/19 (T9a intermittent, OBS-017). DEC-042, IMP-047, EV-056. Phase 1 remains IN_PROGRESS.

- 2026-10-19 (errata, DEC-043/IMP-048): the T9a observation is OBS-031, not OBS-017 (OBS-017 is a Phase 0 observation). Unnumbered sections are DEC-041/042 and IMP-046/047.

## 2026-10-19 — Phase 1 completion work (Phase 1 remains IN_PROGRESS)
- **Change:** `me_runner.py` REAP script now rescans (up to 5 passes) and reports survivors from the last scan; baseline copy `tests/phase1/baseline/me_runner.promoted-before-reap-fix.py` equals the Phase 0 original; `engine_appium.py` unchanged. State-changing controls skipped as `skipped_state_change`; interruption records and equal counts; honest preference probe; Appium daemon lifetime documented as a finite 24 h backstop.
- **Validation performed:** offline 30/30; online 10/10 (final code); regressions 19/19; T9a diagnostic 20/20 clean after fix; Claude-led skill run (12 states, 20 taps). Failed attempts retained. DEC-043–048, IMP-048–051, EV-057, OBS-031.
- **Limitations:** no multi-hour run; unstable Wi-Fi link; metadata-less state-changing controls undetectable.

## 2026-10-20 — Phase 1 closed (DEC-049, DEC-050, DEC-051; IMP-052, IMP-053; EV-058)
- **Change:** Phase 1 recorded COMPLETE on the owner's approval (includes the REAP change). ADR-ME-017 accepted; ADR-ME-018 (output organization) recorded; `setup/PHASE2_SCOPE_AND_AUTHORIZATIONS.md` added (planning only).
- **Validation performed:** read-only verification of source hashes and recorded results against `runs/phase1-2026-10-19/validation-064613-fe341e/` (no live rerun): offline 30/30, online 10/10, regressions 19/19, T9a follow-up 20/20, skill-led 12 states/20 taps; no discrepancy. Record: `runs/phase1-2026-10-20/closure-verification-084313/verification.txt`.
- **Accepted limitations:** filtered live scope; multi-hour operation untested (24 h backstop); network-drop recovery not established; toggle detection metadata-dependent; no scrolling/input/auth; starts from the current screen; no automatic skill discovery validation.
- **Not done:** no Phase 2 action (no install, force-stop, data clearing, reinstall, file copy, emulator change).

## 2026-10-21 — Phase 2 started (DEC-052..054; IMP-054..056; EV-059) — Phase 2 IN_PROGRESS
- **Change:** lifecycle commands (`apk-info`, `status`, `install`, `launch`, `stop`, `restart`, `backup`, `restore`, `reset`, `reinstall`) in `mobile-explorer/scripts/me_lifecycle.py`; `reference/lifecycle.md`; SKILL.md section; `RunDir` accepts a folder list; Phase 1 tests: T1 file set, T22 environment isolation.
- **Validation performed:** offline 17/17; live stage A and B on InjuredAndroid (backup, reset+restore x2, clean reinstall + restore, replace reinstall); Phase 1 offline 30/30, online 10/10. Evidence `runs/dev/phase2-20261021-033553/`.
- **Findings:** the Keystore master key is deleted by `pm clear` (OBS-032); uid changes on reinstall (OBS-033); flaky Wi-Fi link (OBS-034).

## 2026-10-21 (follow-up) — Phase 2 recovery reporting, destructive-operation gate, skill format (DEC-055..057; IMP-057..059; EV-060) — Phase 2 IN_PROGRESS
- **Change:** `--acknowledge-recovery-limits` for reset and clean reinstall; restore reports file vs application-state restoration with exclusions and irreversible losses; keystore status present/none_observed/unknown; `status --backup`; SKILL.md rewritten to the CommunityTools conventions with new `reference/exploration.md` and `reference/INDEX.md`.
- **Finding (errata):** the decryption failure of the restored encrypted preferences was inferred in the first Phase 2 summary; it is now directly observed (OBS-035). ME cannot reach off-screen controls (OBS-036).
- **Validation performed:** offline Phase 2 22/22, Phase 1 30/30, mutation checks, CommunityTools linter 0 violations, docs vs CLI 27/27 and 12/12, scoped live probes, integrity checks. Evidence `runs/dev/phase2-followup-20261021-050020/`.

## 2026-10-21 (closure audit) — Phase 2 closure audit recorded (DEC-058; IMP-060; EV-061) — Phase 2 IN_PROGRESS
- **Result:** no acceptance blocker; limitations L1-L10 listed for the owner's acceptance (tracker Section N). Wording corrected: recovery limits apply to the available backups only. Evidence `runs/dev/phase2-closure-audit-20261021-060817/`.

## 2026-10-21 (closure) — L8 fixed; Phase 2 COMPLETE; Phase 3 scope prepared (DEC-059..061; IMP-061, IMP-062; EV-062)
- **Change:** `status --backup` reports `file_comparison` (match / different / unverified) instead of restoration labels; documentation and test P23 updated. Phase 2 closed on the owner's approval; ADR-ME-019 and ADR-ME-020 accepted. `setup/PHASE3_SCOPE.md` added (proposal only; Phase 3 not started).
- **Validation performed:** Phase 2 offline 23/23, Phase 1 offline 30/30, mutation check 4/4, format audit 35/35 and linter 0, one read-only live `status --backup`. Evidence `runs/dev/phase2-closure-20261021-062453/`.

## 2026-10-21 (Phase 3) — Phase 3 started and implemented for review (DEC-062; IMP-063; EV-063) — Phase 3 IN_PROGRESS
- **Change:** state model v2 with fingerprint levels, captures, transitions, `observe` and `compare-states` commands, explorer recorder (DFS unchanged), `reference/state-discovery.md`, `tests/phase3/`; `setup/PHASE3_SCOPE.md` revised with decisions D1-D6 and corrected criteria.
- **Validation:** Phase 3 offline 15/15, Phase 1 offline 30/30, Phase 2 offline 23/23, linter 0, audit 37/37, live observe stages and Phase 1 online 10/10; no app-side change observed. Evidence `runs/dev/phase3-20261021-063550/RESULTS_SUMMARY.md`.

## 2026-10-22 (Phase 3 follow-up) — state-discovery limitations corrected (DEC-063; IMP-064; EV-064) — Phase 3 IN_PROGRESS
- **Change:** `me.fp/3`: qualified/unknown classification for missing metadata, gesture history excluded from identity, overlay signals/confidence, two-source keyboard, stricter scroll approximation; Phase 4 consumption guidance.
- **Validation:** follow-up 10/10, Phase 3 15/15, Phase 1 30/30 offline and 10/10 online (rerun), Phase 2 23/23, linter 0, audit 37/37; live observe stages; no app-side change. Evidence `runs/dev/phase3-followup-20261021-084512/RESULTS_SUMMARY.md`.

## 2026-10-22 (fixture) — Phase 3 fixture validation (DEC-064; IMP-065; EV-065) — Phase 3 IN_PROGRESS
- **Change:** minimal fixture app `me.fixture.statelab` installed (left installed); `compare-states` reports `differs_in`; scroll effectiveness follows the viewport; real dialog (strong) and bottom sheet (weak) detected; changing-content and scroll equivalence validated live.
- **Validation:** 23/23 live expectations, Phase 1 online 10/10, offline suites green, linter 0, audit 37/37. Evidence `runs/dev/phase3-fixture-20261022-023106/RESULTS_SUMMARY.md`.

## 2026-10-22 (Phase 3 closure) — Phase 3 COMPLETE; wdiodemoapp test target; Phase 4 scope prepared (DEC-065, DEC-066; IMP-066; EV-066)
- **Change:** Phase 3 closed on the owner's approval (accepted limitations in tracker Section O). `setup/TEST_TARGET.md` and `setup/test-target.env` record `com.wdiodemoapp` 2.2.0 (21), launcher `.MainActivity` as the project test target (discovered read-only; not launched). `setup/PHASE4_SCOPE.md` added (proposal only; Phase 4 not started).
- **Validation performed:** read-only package discovery; integrity checks of the final Phase 3 evidence and code. No live app interaction, no rerun. Evidence `runs/dev/phase3-closure-20261022-wdio/`.

## 2026-10-22 (Phase 4) — Phase 4 implemented for review (DEC-067..069; IMP-067; EV-067) — Phase 4 IN_PROGRESS
- **Change:** family DFS engine (automatic scrolling, stop reasons and unresolved coverage, stable action identity, bounded variant memory), opt-in text input, supported-dialog handling, exploration memory and validated resumption, `compare-graphs`, wdiodemoapp target policies, `setup/PHASE4_TRACEABILITY.md`. Roadmap item 3b unmet.
- **Validation:** offline suites green (Phase 4 15/15 + 12/12); live: fixture x2 identical, interrupt and resume, wdiodemoapp x2 identical, one typed value, baseline backup comparison. Evidence `runs/dev/phase4-20261022-053517/RESULTS_SUMMARY.md`.


## 2026-10-23 (Phase 4 follow-up) — DEC-070, DEC-071; IMP-068; EV-068 — Phase 4 IN_PROGRESS
- **Change:** result classes (`complete_no_unresolved`, `partial_unresolved_or_blocked`, `incomplete_stopped`), row identity by scroll offset, `ambiguous_motion`, direct restore from a verified ancestor, fixture-only `dialog_actions` exception, Mobile MCP and Maestro adapters (`engine_mcp.py`, `engine_mobilemcp.py`, `engine_maestro.py`), `compare-graphs`, `compare-engines`, `--engine`, `--policy-file`.
- **Validation:** offline suites green; live runs on Appium, Mobile MCP and Maestro. Evidence `runs/dev/phase4-followup-20261023-022241/RESULTS_SUMMARY.md`.
- **Limits:** Maestro wdiodemoapp run incomplete; Mobile MCP and Maestro report no window kind or scroll-end signal.


## 2026-10-23 (Phase 4, substage 4b) — DEC-073; IMP-069; EV-069 — Phase 4 IN_PROGRESS
- **Change:** agent-led exploration: `me_agent.py` (local session service, audited engine, digest, viewing image with a banner code, audit), `agent` commands in `me.py`, `AppiumUI` link-error classification and tunnel re-open, simulator support for editable fields in containers, SKILL.md routing row and two references (`agent-exploration.md`, `agent-interfaces.md`).
- **Validation:** offline agent suite 27/27 plus all earlier suites; live Appium pilots and a cold-start trial. Evidence `runs/dev/phase4b-agent-led-20261023-063900/RESULTS_SUMMARY.md`.
- **Limits:** Appium only; idle timeout expiry, lock loss, engine switching and permission dialogs offline only; the comparison campaign is not run.


## 2026-10-27 (Phase 4 follow-up) — DEC-074; IMP-070; EV-070 — Phase 4 IN_PROGRESS
- **Change:** `restore` planning no longer trusts a BACK chain across a tab bar (recorded-tap route, then an inferred global control, then unavailable); `tests/run_offline.py` and `tests/README.md` (one command for the offline suites); resume limitation documented; AC-4.6 recorded as met, qualified; comparison protocol v2 draft.
- **Validation:** offline 146 tests in 9 suites passed. Device steps (Maestro diagnosis, final-code confirmation, completion runs) not run: the emulator is down. Evidence `runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md`.


## 2026-10-27 (Phase 4 follow-up, live) — DEC-075; IMP-071; EV-071 — Phase 4 IN_PROGRESS
- **Change:** Maestro session recycling (every 420 s and after a lost read; also between agent requests), `agent end`/`stop` wait for the service to exit and the run to be finalized, `graph-exploration.md` and `agent-interfaces.md` updated, comparison protocol v4.
- **Validation:** offline 148 tests in 9 suites; live: Maestro root-cause experiments, final-code confirmation including a 60 s idle timeout, agent-led fixture completion (`complete_no_unresolved`), agent-led wdiodemoapp partial run. Evidence `runs/dev/phase4b-followup-20261027-033746/RESULTS_SUMMARY.md`.
- **Limits:** AC-4.10 open (Maestro DFS on wdiodemoapp stops at the drawer); wdiodemoapp agent-led frontier unfinished by choice; campaign not run.


## 2026-10-28 (Phase 4 continuation) — DEC-076; IMP-072; EV-072 — Phase 4 IN_PROGRESS
- **Change:** screen re-observation after gestures (`screen_changed`), recovery along verified tap routes, recovery trace, resume from an empty saved stack, engine diagnostics file, comparison protocol v5.
- **Validation:** offline 155 tests in 10 suites; linter 0; audit 43/43; live Maestro and agent-led runs on wdiodemoapp; Appium live regression failed for an environmental cause.
- **Limits:** AC-4.10 open; one container deliberately unvisited; campaign not run.


## 2026-10-28 (Phase 4 closure) — DEC-077, DEC-078 — Phase 4 COMPLETE; Phases 5 and 6 IN_PROGRESS
- **Change:** Phase 4 recorded COMPLETE with qualifications and exceptions (tracker Section P); engine comparison accepted with limitations; agent-led versus runtime-led campaign deferred; Phases 5 and 6 implementation authorized.


## 2026-10-28 (Phases 5 and 6 implementation) — DEC-078; IMP-073; EV-073 — IN_PROGRESS
- **Change:** `report.md`/`report.json`/`integrity.json` for every exploration run, `report`, `verify-run`, device logs, read-only `platform` inventory, `correlate`, two references, SKILL.md routing rows.
- **Validation:** offline 172 tests in 12 suites; live on wdiodemoapp (platform x2, exploration failed once for an environment reason and once capped, correlation). Not accepted or closed.


## 2026-10-29 (Phase 5 reporting corrections) — IMP-074; EV-074 — Phase 5 IN_PROGRESS
- **Change:** report coverage summary, accurate skip reasons, resolving links in rebuilt reports, device-log line, evidence links; `reference/reports.md`.
- **Validation:** focused offline checks only; no live test. Not accepted.


## 2026-10-29 (Phase 6 review corrections) — IMP-075; EV-075 — Phase 6 IN_PROGRESS
- **Change:** platform inventory records provider read/write permissions and `grantUriPermissions`, the device's foreground activity (any app), cross-checks manifest and device resolver both ways and SDK levels, states its scope (`scope_notes`); correlation states what declared, observed and reachable mean.
- **Validation:** focused offline checks only; no live test. Not accepted.


## 2026-10-29 (Phase 7 implementation) — DEC-079; IMP-076; EV-076 — Phase 7 IN_PROGRESS
- **Change:** permission inventory, recorded permission prompts, inventory diff, device-state snapshot (read-only); guarded `permission-set`, `permission-matrix`, `device-behavior` with exact authorization tokens, verified restore and dry run; `reference/permissions.md`.
- **Validation:** focused offline checks only; no live test; combined validation of Phases 5-7 prepared, not run. Phases 5 and 6 accepted for progression only. Not closed.


## 2026-11-03 (combined live validation of Phases 5-7) — DEC-080; IMP-077; EV-077 — IN_PROGRESS
- **Change:** recovery plan persisted before any change, flags and app-op comparison after restores, policy-fixed and declared-permission refusals, raw device output kept, parser fixes found against the raw output, precondition records for the matrix and the background/foreground scenario, coverage wording fix.
- **Validation:** live on wdiodemoapp (results in `runs/dev/phase7-20261029-batch/RESULTS_SUMMARY.md`); rotation failed twice and was restored exactly. Not accepted, not closed.


## 2026-11-03 (Phases 5 and 6 closed) — DEC-081 — Phases 5 and 6 COMPLETE; Phase 7 IN_PROGRESS
- **Change:** Phases 5 and 6 recorded COMPLETE with their evidence and accepted qualifications (tracker Sections Q and R).


## 2026-11-04 (Phase 7 diagnosis) — IMP-078; EV-079 — Phase 7 IN_PROGRESS
- **Change:** `device-state` records the window manager's app orientation and user rotation mode; the rotation scenario refuses before any change when the target app fixes the orientation; `reference/permissions.md`.
- **Validation:** focused offline checks and read-only live checks only. Not accepted.

## 2026-11-04 - Active test target changed
`setup/TEST_TARGET.md`, `setup/test-target.env` and `setup/policies/com.google.samples.apps.nowinandroid.demo.debug.json` now name the Now in Android demo build (`com.google.samples.apps.nowinandroid.demo.debug` 0.1.2 (8)) as the single active target (owner instruction). wdiodemoapp moved to the historical table; its policy files are kept unchanged. The skill is unchanged. Discovery and a navigation-only inspection: `runs/dev/phase7-nia-20261104/`.

## 2026-11-05 - device-behavior network is Wi-Fi only
`me_permissions.py op_device_behavior("network")` no longer issues `svc data disable`/`enable`; mobile data and airplane mode are recorded and verified unchanged. `reference/permissions.md` and test P7-15 updated.

## 2026-11-05 - guarded permission prompt answer
New lifecycle operations `permission-prompt-inspect` (read-only) and `permission-prompt` (mutating; token `permission-prompt:<serial>:<package>:<permission>:<choice>`) in `me_permissions.py`, `me_lifecycle.py`, `me.py`; documented in `reference/permissions.md` and `reference/interfaces.md`; SKILL.md routing row lists the commands. Tests P7-19..P7-23. `explore` and `agent` are unchanged and cannot answer a permission dialog.

## 2026-11-05 - scoped control exception for agent-led sessions
`parse_control_actions` in `me.py`, `AgentSession._exception_for` in `me_agent.py`; policy key `control_actions` (one control; exact content description, class, screen marker, package, device; max 2 taps). Documented in `reference/agent-exploration.md` and `agent-interfaces.md`. Simulated scenario `g-permswitch` and tests G28-G30. `permission-prompt` checked on a real Android 10 prompt.

## 2026-11-06 - Android 14 state parsing; disposable test device
`STATE_SCRIPT` (me_lifecycle.py) reads the uid from `userId=` or `appId=` and the foreground from `mResumedActivity` or `ResumedActivity`; test P7-24 with `tests/phase7/fixtures/state-dumps.txt`. A disposable AVD `me-notif-api34-20261106` (API 34, from the installed image) exists on the execution host, stopped; deletion is the owner's decision.

## 2026-11-12 - launch outcomes
`Ops.launch` classifies launched_foreground / launched_prompt_pending / unverified / failed (`me_lifecycle.py`), `me.py` prints `launch_outcome`, the background-foreground scenario records it; `parse_grant_records` tolerates an empty value; recorded-prompt text is decoded and categorised for camera and notifications. `reference/lifecycle.md` and `permissions.md` updated; tests P7-25..P7-28.

## 2026-11-12 - Phase 8 offline implementation
New: `me_redact.py`, `me_workflow.py`, `reference/workflows.md`, `tests/phase8/`, `setup/PHASE8_SCOPE.md`; `workflow` command; policy key `auth_flow` (agent-led, scoped account policy); report note for runs that typed account values; simulated scenario g-login. SKILL.md routing row and description updated (1023/1024). Phase 7 status: COMPLETE (DEC-082).

## 2026-11-12 - application independence (ADR-ME-020)
`explore` and `observe` take no default package for real engines; `workflow gates|build --signals FILE` extends the gate wording from a file; workflow records and gate reports carry `source_coverage`; a target-name comment and a reference sentence were made generic; SKILL.md anti-pattern added; test W14 guards the skill against target identifiers.

## 2026-11-13 - erratum: application independence is ADR-ME-021
The 2026-11-12 entry above says ADR-ME-020; that identifier is the CommunityTools skill-format decision. The requirement is ADR-ME-021 (DEC-085). The earlier text is kept as written.

## 2026-11-13 - fixture, named action control
`auth_flow.controls` accepts `action` (a named business action with its own screen marker); policies `me.fixture.authlab.{login,login-wrong,register,reset}.json`; fixture evidence in `runs/dev/phase8-fixture-20261113/` (outside the skill); test W15 and W16.

## 2026-11-13 - corrections found by the live Phase 8 validation
Engines accept `account=True` for account values (appium: printable ASCII; maestro and mobilemcp refuse); `control_actions` takes up to three controls identified by `control_desc` and/or `control_label`; the redactor exempts hash and identifier fields and replaces masked-password text; `workflow build` and `compare` judge postconditions on the capture right after the last action; `workflow export` includes the captures before and after each step. Tests W17, W18, G31. External policy additions: `me.fixture.authlab.login-new-password.json`, `com.google.samples.apps.nowinandroid.demo.debug.follow-save.json`.

## 2026-11-16 - Phase 8 closed; Phase 9 started (offline)
Phase 8 COMPLETE within its demonstrated scope (DEC-091). Phase 9 IN_PROGRESS (DEC-092): `me_network.py`, `network-watch` (read-only observation of the app's sockets, counters and logs), `network build|validate|summary|correlate`, `reference/network.md`, suite `network`, plan and live proposals in `setup/PHASE9_SCOPE.md`. No live collection, no device or host change.

## 2026-11-17 - Phase 9 Gate A
Inspection and architecture proposal only (`setup/PHASE9_GATE_A.md`, DEC-093). No code, device, proxy, certificate or tool change.

## 2026-11-17 - new emulator assessed
Read-only assessment of ME_Android14_API34 (`runs/dev/phase9-20261117/`); nothing changed (EV-097).

## 2026-11-17 - test device adopted
`ME_Android14_API34` (emulator-5556) adopted (DEC-094, `setup/test-device.env`); Appium helpers installed by one authorized capture; Android 11+ APK path defect reported, not fixed.

## 2026-11-17 - APK path fix, prompt answered
DEC-095: `~~` install paths accepted (P27); notification prompt answered Allow on the new test device.

## 2026-11-17 - Phase 9 Gate B
Offline capture implementation (DEC-096): addon, capture manager, proxy journal, trust assessment, API inventory, correlation, report section, references; fixture built offline; Gate C package in `setup/PHASE9_GATE_C.md`. No live operation.

## 2026-11-18 - Gate C partial
DEC-097: private mitmproxy, ME CA, temporary system CA on emulator-5556, fixture installed; interception scenarios blocked by emulator host networking; options in `runs/dev/phase9-network-20261117/GATE_C_RESULTS.md`.

## 2026-11-19 - Gate E
DEC-100: `full_capture` policy mode (complete bodies in a protected directory, redacted shareable output), name-pattern redaction, inventory reconciliation. See `runs/dev/phase9-network-20261117/GATE_E_RESULTS.md`.

## 2026-11-20 - Gate G
DEC-101: private mitmproxy environment repaired, manual listener aligned to the ME CA, journaled proxy correction, reprovisioning never attempted without root. See `runs/dev/phase9-network-20261117/GATE_G_RESULTS.md`.

## 2026-11-20 - Phase 9 acceptance review
DEC-102: acceptance table, restored-proxy usability report, proposed (unapplied) start-script edit in `setup/proposed/`. See `runs/dev/phase9-network-20261117/PHASE9_ACCEPTANCE_REVIEW.md`.

## 2026-11-23 - Manual listener startup
DEC-103: `setup/manual_listener.sh` and `setup/MANUAL_LISTENER.md`; host start script step 6 starts the owned listener when enabled in external configuration.

## 2026-11-23 - Gate H
DEC-104: passthrough connection metadata, capture-clock offsets in `network correlate`, live `--expect` on the fixture, stall assessment, bounded root check in the host start script, updated acceptance table. See `runs/dev/phase9-network-20261117/GATE_H_RESULTS.md`.

## 2026-11-23 - Gate I
DEC-105: `route_upstream` stall fixed (request-level routing), runtime root detection and system-store identity by fingerprint, real-application HTTPS test, `PHASE9_SCOPE.md` historical notes, `setup/NEXT_STARTUP_CHECK.md`. See `runs/dev/phase9-network-20261117/GATE_I_RESULTS.md`.

## 2026-11-23 - Gate J
DEC-106: controlled cold start; startup path and Cert-Fixer persistence verified on two cold boots; start script waits for the device network (`ME_PROXY_WAIT`); native-app capture after restart; acceptance review presented for closure approval. See `runs/dev/phase9-network-20261117/GATE_J_RESULTS.md`.

## 2026-11-23 - Gate K
DEC-107: manual-interaction capture entry point (`network capture`), WTCrew validation run, device-log protection and wider redaction. See `runs/dev/phase9-network-20261117/GATE_K_RESULTS.md`.

## 2026-11-23 - Phase 9 readiness review
DEC-108: WTCrew closed as a one-time demonstration and excluded from future testing; generic metadata-only shareable export (`network export-metadata`); privacy status of earlier output; acceptance review rewritten. See `runs/dev/phase9-network-20261117/PHASE9_ACCEPTANCE_REVIEW.md`.

## 2026-11-23 - Phase 9 COMPLETE
DEC-109: Phase 9 closed by the owner within the demonstrated scope; Phases 0-9 COMPLETE; Phase 10 not started. See tracker Section U and `runs/dev/phase9-network-20261117/PHASE9_ACCEPTANCE_REVIEW.md`.

## 2026-11-24 - Phase 10 started
DEC-110: lifecycle root dependency fixed (verified su form, fail closed, byte-exact binary streams); storage intelligence implemented (`storage-snapshot`, `storage`); Phase 10 IN_PROGRESS. See `setup/PHASE10_SCOPE.md`.

## 2026-11-24 - Phase 10 validation
DEC-111: persistence (A) and a reversible action (B) validated live; scratch-file round trip; attribution and change categories; backups owner-only; data-clear proposal C presented. Phase 10 IN_PROGRESS. See `setup/PHASE10_SCOPE.md`.

## 2026-11-24 - Phase 10 C1
DEC-112: data clear and restore validated on the disposable fixture; acceptance review and closure recommendation (`setup/PHASE10_SCOPE.md` section 7a); Phase 10 IN_PROGRESS.

## 2026-11-24 - Phase 10 review before closure
DEC-113: backup metadata owner-only from creation (and existing material tightened); coverage reporting (areas inspected, in the backup, file restoration, unverified functional recovery); acceptance table in `setup/PHASE10_SCOPE.md` section 7a for approval. Phase 10 IN_PROGRESS.

## 2026-11-24 - Phase 10 COMPLETE
DEC-114: Phase 10 closed by the owner within the demonstrated scope with seven retained qualifications; two statements corrected; Phase 11 proposal presented for review (no code). See tracker Section V and `setup/PHASE10_SCOPE.md` section 9.

## 2026-11-24 - Phase 11 started and implemented
DEC-115: static APK analysis (`static-analyze`, `static`), validated on fixtures against source ground truth and on the demo build with an independent dexdump check; Phase 11 IN_PROGRESS. See `setup/PHASE11_SCOPE.md`.

## 2026-11-24 - Phase 11 expanded validation (still IN_PROGRESS)
DEC-116 / IMP-114 / EV-120: read-only static analysis of two owner-supplied APKs, bundle detection, all-configuration resources, binary asset scanning, attribution-aware comparison, explicit reference checking; ten defects fixed; no real split set available. See `setup/PHASE11_SCOPE.md` section 6. Phase 11 not marked COMPLETE; Phase 12 not started.

## 2026-11-26 - Phase 11 split-APK validation (still IN_PROGRESS)
DEC-117 / IMP-115 / EV-121: official DynamicFeatureNavigation/DSL built from source into a genuine split set (bundletool 1.18.3, task-local JDK 11, Gradle 7.0.2, SDK licence accepted by the owner for the task SDK); ME `split_set` section, declared_in provenance, reference resolver and output fixes; eight derived-input tests; 58 independent comparisons with 0 differences. See `setup/PHASE11_SCOPE.md` section 7. Nothing installed. Phase 11 not marked COMPLETE; Phase 12 not started.

## 2026-11-26 - Phase 11 installed split validation (still IN_PROGRESS)
DEC-118 / IMP-116 / EV-122: real device spec (420 dpi), 7-file install with both feature modules, ME collection and static analysis (verified_same_build, 7 of 7 coverage), 85 independent comparisons with 0 differences; apk-info no longer presents aapt2 implied permissions as declared; ~/.android/cli and bin inventoried, cleanup proposed, not executed.

## 2026-11-26 - Phase 11 follow-up (still IN_PROGRESS)
DEC-119 / IMP-117 / EV-123: permission regression test (F16); cleanup of confirmed task-created files under ~/.android; real Hermes validation on installed com.wdiodemoapp (version 96 header, independent comparison, three defects fixed, F17/F18); array, plural and style string items (F19); version-code mismatch and cross-split content validated on derived builds; ARCHITECTURE.md reworded to drop UI assumptions.

## 2026-11-26 - Phase 11 gzip assets (still IN_PROGRESS)
DEC-120 / IMP-118 / EV-124: bounded gzip asset inspection with provenance; the findings cap counts distinct observations (a real licence asset exposed the old behaviour); validator name exemption narrowed; Hermes string-table proposal (not implemented); artifact requirements table.

## 2026-11-26 - Phase 11 COMPLETE (DEC-121)
IMP-119 / EV-125: gzip trailing data reported, validator documented as a heuristic, MIGRATION_GUIDE corrected (reviewed allowlist, no wholesale copy of setup/); Phase 11 closed with seven qualifications.

## 2026-11-26 - Phase 12 relationship model (IN_PROGRESS)
DEC-122 / IMP-120 / EV-126: me_model.py and `model build|check|trace|query`; deterministic identity-scoped model of existing evidence with qualified identity links, documented inference rules, contradictions, unresolved list, evidence references and seals; suite 10/10; real Now in Android model validated against sources.

## 2026-11-27 - Phase 12 follow-up (IN_PROGRESS)
DEC-123 / IMP-121 / EV-127: timing import keeps source meaning (netlab fixture, separate scope); static-reference to endpoint relationships (R3); run-to-build chain from installation markers (R4, 4 of 6 runs); unsealed inputs recorded with current digests and stated sources; check meaning clarified; run-manifest installation marker proposed (cross-phase, not made).

## 2026-11-27 - Phase 12 reporting and rule strength (IN_PROGRESS)
DEC-124 / IMP-122 / EV-128: static-reference counts reconciled (239 rows, 237 unique, 236 considered, 3 matched, 233 unmatched) and checked; R4 stated as continuity inference with strength and gaps; match strength and weak-class qualification; incompatible build evidence excluded; unknown attribution explicit.

## 2026-11-27 - Phase 12 COMPLETE (DEC-125)
IMP-123 / EV-129: Phase 12 closed within its demonstrated scope with eight qualifications; backlog B1-B6 recorded as proposed; tracker completion count corrected to 13 of 20; documentation only.

## 2026-11-27 - Phase 13 proposal presented (no code)
setup/PHASE13_PROPOSAL.md: roadmap mapping, reuse, files, observed versus inferred, authorization, validation plan, decisions; awaiting owner approval.

## 2026-11-27 - Phase 13 attack surface layer (IN_PROGRESS)
DEC-126 / IMP-124 / EV-130: offline read-only surface layer with four separate classes and no vulnerability class; rules S1-S7; coverage gaps; external generic name patterns; suite 13/13; real and fixture surfaces independently verified.

## 2026-11-27 - Phase 13 follow-up (IN_PROGRESS)
DEC-127 / IMP-125 / EV-131: S4 validated on existing Phase 7 permission records (separate scopes, config change versus answered dialog versus inspected dialog, integrity cross-check); reproduction handling hardened and tested; contextual wording safeguard replaces the blanket check; B7 proposed (Phase 12 permission-event import), not made.

## 2026-11-27 - Phase 13 COMPLETE (DEC-128)
IMP-126 / EV-132: Phase 13 closed within its demonstrated offline scope with nine qualifications; backlog B1-B7 recorded as proposed, not implemented, not scheduled; tracker completion count 14 of 20; documentation only.

## 2026-11-27 - Phase 14 proposal presented (no code)
setup/PHASE14_PROPOSAL.md: roadmap mapping, reuse, files and interfaces, authorization, validation plan, decisions; awaiting owner approval.

- Phase 14 implemented (IN_PROGRESS): QA planning layer `me.py qa`, rules Q1-Q6, `qa-rules.generic.json`, `reference/qa-planning.md`, tests J1-J10, `setup/PHASE14_SCOPE.md` (DEC-129, IMP-127).

- Phase 14 follow-up (IN_PROGRESS): outcome semantics layers, bound cleanup (`--cleanup-note`), expectation provenance, status/approval/authorization separation, permission scope fields, separate counts and overlaps, editable-field privacy fix; tests J11-J14 (DEC-130, IMP-128).

- Phase 14 review (documentation only): PHASE14_SCOPE section 6, capture-density statement corrected, defects and proposed dependency issue D1 recorded (DEC-131).

- Phase 14 corrections (IN_PROGRESS): defects (a)-(e), links importer, three-application validation, further defects found and fixed; tests J15-J20 (DEC-132, IMP-129).

- Phase 14 resolution round (IN_PROGRESS): Site Explorer comparison, state-changing operations, review authority, journeys, coverage ledger, findings, agent review, assertion contracts, sensitive-output registry (DEC-133, IMP-130).

- Phase 14 expanded AuthLab inputs (IN_PROGRESS): eight workflow plans, dependency/cleanup-effect/execution-blocker support, label withholding fix, sensitive outputs restricted, final gap review (DEC-134, IMP-131).
                                                                                                                                                                                                                                                                            
- Phase 14 gap resolution (IN_PROGRESS): privacy at the source, recording links and seals, specification-only proposals, cleanup classes, read-only AuthLab inspection and a compact recording plan awaiting approval (DEC-135, IMP-132).


## 2026-12-10 (Phase 15, tenth step)
Added bounded read-only retry, accounting counters, element-origin scroll default, assertion-timing fix and inspection-directory fix. Offline suite 45 of 45. Phase 15 IN_PROGRESS.


## 2026-12-10 (Phase 15, eleventh step)
One named-step assertion rule; pre-answer recheck with changed-state classification; inspection artifact contract fix; Q14 test corrected. qa-exec 48 of 48. Live: ScrollView and ListView passed; H blocked at the answer; G unexecuted. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15, twelfth step)
One canonical inspection record contract and an end-to-end permission integration test; cleanup is skipped as not needed when the run granted nothing. Live: H demonstrated; G attempted, not demonstrated. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15, thirteenth step)
New `operation_contract` case kind (operation-only, no UI session) with `permission_state` assertions; E50; live: grant/revoke contract demonstrated once; reset assessment and final assessment recorded in `setup/PHASE15_SCOPE.md` section 22. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15, fourteenth step)
Permission cleanup is reported per dimension; qa manifests record the execution provenance (configured engine, mode, engines opened); `qa rederive` writes a corrected derived report of a sealed run into a new directory. E51. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15, fifteenth step)
Acceptance summary corrected: per-app repetition status (NIA has one completed authorized navigation run) and the Wi-Fi evidence split (restoration, capture, visible banner, feature functionality not established). Documentation only. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15, sixteenth step)
One owner-authorized additional NIA navigation-suite attempt: 3 pass, compared with the earlier authorized run; NIA repetition demonstrated. Documentation and evidence only. Phase 15 IN_PROGRESS.

## 2026-12-11 (Phase 15 closed)
Phase 15 COMPLETE within the demonstrated scope, thirteen qualifications recorded (DEC-163, `setup/PHASE15_SCOPE.md` section 26); gesture wording corrected; Phase 16 proposal written, not started.
