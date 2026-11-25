# Phase 3 fixture validation results (2026-10-22) — Phase 3 remains IN_PROGRESS pending the owner's review

Evidence root: `runs/dev/phase3-fixture-20261022-023106/`. Authorized by the owner: build and fresh-install a minimal fixture; launch, stop, restart of the fixture; controlled `observe` tests. Not authorized and not done: uninstall (the fixture is left installed), changes to InjuredAndroid or the emulator, DFS changes.

## Fixture
`me.fixture.statelab` 1.0 (source, resources, `build.sh` in `fixture/`; APK sha256 `2f14c35fc7e1ccc93251b0ec19dec9735e4457dfd9c9612facb10d3d3791bfb7`, `00-build/out3/`). Manifest inspected before installation (`00-build/manifest-inspection.txt`): no permissions, no network, no services/receivers/providers, one exported launcher activity; ME's `apk-info` agreed (0 permissions, signature verified). Contents: a standard `AlertDialog`; a **bottom sheet built as a framework Dialog anchored at the bottom** (not the Material component, which cannot be built offline here); a "Ticks" counter changed by a Tick button; a "Seconds" counter that changes by itself every second; a 30-item list "Item 01"…"Item 30" in a ScrollView. Install: `install --mode fresh`, 4/4 checks (installed APK sha256 equals the APK set), uid 10153; the package did not exist before and nothing was replaced. The APK set was copied to a hand-created host directory `~/.me-runs/me-20261022T023500-f1x7ure0/lifecycle/apk` (run-owned by name pattern, as ME requires).

## Expected versus observed (final code; `03-final/expected-vs-observed.txt`, script `03-final/analyze.py`): 23/23 met
| Area | Expected | Observed |
|---|---|---|
| Real dialog | window kind `dialog` | `dialog`, strong, signals `alertTitle,button1,button2,buttonPanel,partial_window`, inferred (bounds [28,787,964,1219]); main before/after = `main`; main vs dialog `structural`; two captures while open `equivalent` |
| Real bottom sheet | `bottom_sheet` | `bottom_sheet`, **weak** (`partial_window_anchored_at_bottom`, no explicit sheet id; the strong-id path needs a Material sheet and stays synthetic-only); window width was 992 of 1080 px against the 90% width rule, a thin margin; main vs sheet `structural`; recaptures `equivalent` |
| Changing content | automatic counter: content-only, structure and viewport equal; button counter changes visible | `content-only`, `differs_in: [outside_content]`, L1 equal; Ticks 0 → 1 → 2 visible in the records; 7 distinct Seconds values kept |
| Scroll equivalence | same viewport = equivalent whatever the gesture history and whatever the counter says | top captures with gesture index 0, −1, −1, 2 have the same viewport; bottom captures with index 2, 2, 3, 4, 5 (3 ineffective gestures) have the same viewport; down 2 then up 2 returns to the start viewport; different positions are distinguishable |
| Ineffective gestures | flagged `effective: false` | flags at the top (1) and the bottom (3) are false, effective gestures true |
| Scroll approximation | consistent relative shifts or unknown | shifts 627 + 626 + 352 px down and −653 −653 −299 px up (both ≈ 1605–1606 px), unique unclipped anchors; exact offset stays unknown |
| Keyboard | hidden, observed (no text field) | hidden in all 42 captures; 41 confirmed by both sources, 1 single-source (independent query returned nothing, basis recorded) |
| Relaunch/restart | only the counter can differ | equivalent (counter restarts at 1 after launch, so equal values) or content-only (counter only) |
Two of my initial expectations were wrong (keyboard: both sources in every capture; relaunch: counter always different) and were corrected in the analysis script with the reasons above; no code was changed for them.

## Implementation changes made during this pass (found by the live fixture)
1. A changing counter outside the list made every scroll comparison `content-only` and every gesture `effective`. `classify` now also returns `differs_in` (every differing content component), and a gesture is `effective` only if the scroll-container items change; `:end` stops on an ineffective gesture. Offline test R10 (11/11 follow-up tests) covers this; documentation updated.
2. No DFS behaviour was changed.

## Regressions (final code; unchanged since the final offline runs, `03-final/code-hashes-final.txt`)
Phase 3 15/15, follow-up 11/11, Phase 2 23/23, Phase 1 offline 30/30, linter 0, format audit 37/37, SKILL.md 89 lines. Live: Phase 1 online suite **10/10** (normal DFS on InjuredAndroid with recorder; no scrolling). 234 live evidence files in 17 runs, 0 hash mismatches.

## Failures, uncertainty and what was not exercised
- Intermittent Appium resets or refusals ended 4 live stages early (stages 07, 11, 13, F4): the host's Wi-Fi link dropped (confirmed `No route to host` once; the runner logged exec timeouts). Four captures have no screenshot (recorded with the error). Each stage was repeated; failed attempts are kept. One stale lock from my interrupted stage 13 was released by the runner's own proof-based takeover (recorded in `logs/stale-cleanup.json`); I should have gated on the preflight myself before the next stages.
- The host rebooted three times on 2026-10-22 (the log of the last shows an orderly `systemd-reboot`); no ME command issues a reboot and the cause was not determined. The emulator was started by the owner, not by me.
- **Not exercised:** the strong bottom-sheet id path (Material `design_bottom_sheet`) live; a dialog-themed full-screen activity (would look like `main`, a stated limit); a text field in the fixture (keyboard shown was validated earlier on InjuredAndroid); the fixture's counters in DFS (Phase 4).
- Bottom-sheet detection at weak confidence depends on a width ≥ 90% rule that this sheet met narrowly.
- One fixture, one emulator.

## App-side changes
InjuredAndroid: data inventory digest `f4105b6c…` unchanged before and after (one known difference, OBS-035), keystore entries 1; old backup `741f33f5…` unchanged. New on the emulator (authorized): package `me.fixture.statelab` (uid 10153), left installed; foreground apps (`com.wdiodemoapp`) were not modified (the owner agreed to launch the fixture in front of it, and a reboot intervened). No locks, forwards or owned processes at the end (`03-final/preflight-final.json`). Nothing tapped matched Contact, CLEAR FLAGS or Dark Mode.

## Status of the earlier limitations
Limitation 4 (real dialog/sheet detection): **dialog resolved** (real strong detection), **bottom sheet partly resolved** (real, weak confidence; strong-id path still synthetic). Limitation 6 (live changing content): **resolved for the fixture** (content-only classification, values kept, scroll equivalence unaffected by a counter); consuming it in DFS remains a Phase 4 requirement.

## Recommendation
Phase 3 evidence is complete for the owner's review; Phase 3 stays IN_PROGRESS. Phase 4 not started.
