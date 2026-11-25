# Comparison campaign protocol: agent-led versus runtime-led (v2 DRAFT for the owner's review; the campaign is NOT run)

Status: v2 draft written 2026-10-27 before the live steps C, D and E could run (the emulator is down). Figures marked **[pending D/E]** must be replaced by the measured values of the completion runs before the owner reviews this protocol as final. `comparison-protocol.v1.md` is the first version, kept for history. The owner decides whether any result changes the default `explore` strategy; nothing in this protocol or its results changes it automatically.

## 1. Comparable starting state (beyond `restart`)
`restart` alone does not give an equal start: the app keeps data across restarts and the host and device state drift. Before EVERY run of either mode record and verify:
1. **Preflight**: no device lock, no ME-owned process, the engine servers stopped, the link healthy (a series of pings with 0% loss immediately before the start); the foreground app may be the target. A preflight that finds a lock follows the existing ownership proof; it never clears one blindly.
2. **Authorized `restart`** of the target (`restart:<package>`), then the run starts.
3. **First-screen check**: the first capture's screen-family key equals the reference family recorded for the target (wdiodemoapp: Home with the tab bar; fixture: the main screen), and the first digest equals the reference digest in everything outside the scroll containers.
4. **In-app persisted values**: read from the first digest and image: wdiodemoapp Forms field empty and no echo text, no open keyboard; fixture tick counter 0 and no sheet or dialog open. A run that starts with any of these different is not a comparison run (it is kept as evidence and replaced).
5. **App data check**: `status --backup <verified baseline>`; the only allowed difference is the runtime-written `files/profileInstalled` (its hash changes with every start and is recorded, not compared). Any other difference voids the starting state.
6. Same engine (Appium), same device, same policy files (`setup/policies/com.wdiodemoapp.json`, `...input.json`; fixture policy for the fixture), `--settle-seconds 1`, no caps, no other tool on the device, one run at a time.
The record of items 1 to 6 is written next to each run (`start-state.json`) and is part of the evidence.

## 2. Resume limitation and interrupted runs
`agent resume` and `explore --resume` start a new engine session and observe only; in-app state is not restored (the fixture tick counter resets, wdiodemoapp field text survived). Therefore:
- A run interrupted by the host link or the engine is **kept** as evidence in every case. It **counts** toward the three required runs of its mode only if it was resumed from its own saved memory, the first digest after the resume was compared with the remembered state, and the report lists what reset; it is then labelled "resumed" and its time is the sum of its sessions. Otherwise it is excluded and replaced (at most two replacements per slot; a third interruption is reported to the owner).
- Resuming never re-types, never repeats an action whose delivery is unknown, and starts no new run directory counted as a separate run.

## 3. Runs
At least **three runs per mode** (agent-led, runtime-led) on `com.wdiodemoapp`, same engine, policy and verified starting state, alternating the modes (A, R, A, R, A, R) so that drift hits both. The fixture (known ground truth 3 states, 7 edges as found by Appium runtime-led) is used for a calibration run per mode before the campaign. The agent-led runs are made by the agent choosing from images, as before; no scripted driver.

## 4. What is compared (side by side; never merged into one score)
States and transitions (`compare-graphs`, label-signature matching, no equivalence claim); coverage class and unresolved items (scroll coverage, blocked and unsupported frontiers); actions attempted, refused and ineffective; time per action (runtime-led: actions in the manifest; agent-led: decisions); wall-clock time per run; recovery events (restores, BACK presses, replays, app exits, activations) and link interruptions; stop reason and the frontier left open; and decision quality, defined without ground truth as: (a) the share of the union's eligible candidates that the run exercised or deliberately marked, (b) ineffective and repeated actions, (c) refusals (an attempt on a denied control counts as a quality event), (d) whether each stop reason names evidence that supports it. Decision quality is described, not scored.
**Token usage is not observable. No token or cost claim will be made**; only wall-clock time, decisions and image views are reported.

## 5. Estimated wall-clock time per run
- Runtime-led (measured): the wdiodemoapp Appium runs FU-WD-dfs3..5 took about 16 min each (965 s for dfs4), about 26 s per action.
- Agent-led: measured in the pilots, a decision cycle took about 20 to 40 s (service 10 to 21 s per action, agent turnaround 5 to 18 s). For a full-frontier run on wdiodemoapp the decision count and total time are **[pending D/E]**.
- Per-run allowance including preflight, restart and starting-state checks: about 5 min. Campaign total for six wdiodemoapp runs plus two calibration runs: **[pending D/E]**. Each run is also exposed to the flaky host link, which interrupted two of the first three pilot sessions; the interruption policy is section 2.

## 6. Reading the result
The union of both modes is a reference set, not ground truth. A branch the agent skipped on purpose is a recorded decision, not a miss; a control denied by policy in both modes is not a difference. Neither mode is claimed to give full coverage. Differences are reported with the run directories that show them. The owner decides whether any result changes the default `explore` strategy.
