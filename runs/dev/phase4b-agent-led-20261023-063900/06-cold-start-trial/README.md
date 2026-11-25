# Cold-start trial of the skill (device-free)

A fresh agent that had never seen the skill ran an agent-led exploration of the SIMULATED app (`g-basic`) using a sandbox copy of the skill (`/tmp/me-skill-trial`, copied before the run) in which SKILL.md and every reference file carried a unique `<!-- MARKER-... -->` line (`markers.json`).

Self-reported by that agent (not independently observable): it read exactly three files, in this order: `SKILL.md` (MARKER-EB696A), `reference/agent-exploration.md` (MARKER-5CF4B6), `reference/agent-interfaces.md` (MARKER-D84452). It did not read INDEX.md, configuration, interfaces, lifecycle, state-discovery, exploration, graph-exploration or evidence-and-recovery. It opened the viewing images V0002..V0007 and passed the codes (the audit shows 7 of 7 navigation decisions image-acknowledged). 8 decisions: tap, back, scroll, tap, tap, restore plan-only, restore, stop. Result class `partial_unresolved_or_blocked`; `agent audit`: ok, no problems (checked again here: see the run directory).

Documentation findings from the trial, all fixed afterwards: stop/end ends the service (audit needs --run), mark/stop need no version or code, simulated/--scenario listed as tests-only, plan-only restore keeps the version, banner code alphabet and the relative view path documented (the alphabet was also changed to avoid look-alike glyphs).

Limits: the trial proves that the routing text is enough for a cold start; it does not prove what an agent would read in a different task, and the reads are self-reported (the markers show those files were read, not that others were not).
