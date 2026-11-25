# State discovery (Phase 3)

How ME records what it sees: captures, states, transitions and fingerprints. For running an exploration see [exploration.md](exploration.md); for output directories see [evidence-and-recovery.md](evidence-and-recovery.md); for CLI conventions see [interfaces.md](interfaces.md).

## Commands (`python3 -B "$SKILL_DIR/scripts/me.py" <command> ...`)
| Command | What it does | Needs |
|---|---|---|
| `observe --package <pkg> --step ...` | controlled steps on a real or simulated engine, every gesture recorded; not exploration | `--authorized` (real device) |
| `compare-states FILE FILE...` | read-only comparison of state or capture records, or hierarchy XML (`--package` for bare XML) | nothing; never contacts a device or host |
| `explore` | also writes captures and transitions (below); the depth-first behaviour is unchanged | `--authorized` |

`observe` steps (repeat `--step`): `capture`, `scroll-down[:N|:end]`, `scroll-up[:N]`, `tap:<label>`, `focus:<label>`, `type:<label>` (only with `--input-policy`), `back`.
- `scroll-*` gestures run inside the largest detected scroll container; `:N` gives an explicit count for this one observation, `:end` stops when the engine reports the end or two captures are equivalent; a gesture that leaves the viewport unchanged is recorded `effective: false`. No count is a default cap of exploration. With no container the step is `unsupported` and the position stays unknown.
- `tap:<label>` follows the exploration safety policy (destructive, risky, toggle and text-input elements are refused) plus `--deny-pattern`.
- `focus:<label>` taps one text field only with `--allow-focus`, once per run; nothing is typed, submitted or changed.
- A refused or failed step stops the run and is recorded; the exit code is 3 (partial) or 70.

## Records
- **Capture** (`captures/C####.json`, schema `me.capture/1`): one observation with its own screenshot (`.png`) and hierarchy (`.xml`), each with path and sha256; source (`device` or `simulated`), device metadata (model, Android release, SDK, ABI), display size, activity, window kind with signals, keyboard state with its sources, scroll containers, elements, fingerprints. Every observation writes its own evidence, even when equivalent to an earlier one.
- **State** (`states/S####.json`, `me.state/2` for new runs): the Phase 1 fields plus `dfs_identity` (the Phase 1 fingerprint that decides revisits), `captures`, `fingerprints`, `window`, `keyboard`. Historical `me.state/1` records stay readable: `compare-states` re-parses their preserved hierarchy.
- **Transition** (`transitions/T####.json`, `me.transition/1`): action (tap, scroll, focus, back), from and after capture, outcome, kind (activity, window or keyboard change) and the comparison class of the two captures.

## Fingerprint levels (`me.fp/3`)
| Level | Includes | Equal means |
|---|---|---|
| L1 structure | package, activity, window kind, keyboard only when observed shown, role/resource id/flags of elements outside scroll containers and of the containers | same layout; content may differ |
| L2 content | L1 plus text, description, checked and enabled of every element, split into outside-container content and viewport content | same layout and visible content |
| L3 viewport | L2 plus the order of the items in each scroll container | same slice of scrolled content |

Excluded from every level: window ids, bounds, focus, selection, other-package windows (status bar, clock) and **gesture history**. The gesture index says how a screen was reached, not what it shows: the same viewport reached by different gesture sequences, by scrolling down and back, or after an ineffective gesture is equivalent. Counters and other changing values stay in L2, so a live counter or clock is a visible content change, never silently dropped. Two different screens can share L1 (same layout, different text); L1 uniqueness is neither required nor claimed. `me.fp/2` records written earlier stay readable: `compare-states` recomputes fingerprints from the preserved hierarchy.

## Pair classes and missing information
`classify` uses only the information both sides have: `structural` (an observed difference in package, activity, window kind, observed keyboard or element structure), `content-only` (same structure, content outside scroll containers differs), `viewport-only` (same structure and outside content; the items in a scroll container or their order differ), `equivalent`, `unknown`.
- Missing metadata (no display size or window id as in a plain `uiautomator dump`, no activity, no keyboard query) is never counted as a difference. It is listed in `missing` and the result is `qualified: true` with the reason. Differences in fields present on both sides stay structural.
- `unknown` is returned when evidence is insufficient: an overlay against a window of unknown kind, scroll containers that expose no items on both sides, or a side without `me.fp/3` fingerprints.
- A qualified equivalent is weaker than an unqualified one: the missing fields could still differ.
- The class reports the first difference by priority (outside content, then viewport); `differs_in` lists every differing content component, so a live counter outside a list never hides a scroll difference: compare `viewport_items`/`viewport_order` there.

## Observed, inferred, unknown
- Window kind is **inferred** (Appium's source holds only the active window) and records `signals`, `confidence` (`strong`, `moderate`, `weak`, `none`) and `basis`. A full-size window is `main`; a dialog-themed full-screen activity therefore looks like a normal screen (limit). Partial windows: `dialog` only with explicit alert-panel ids, `bottom_sheet` with a sheet id (strong) or anchored at the bottom without one (weak), `popup_menu` with a list/popup class, otherwise `partial_window` (a weak "dialog" word in an id is only noted). `other_package` is observed (no node of the target). Window kind is `unknown` without display size.
- Keyboard comes from two sources where supported: the engine query and an independent read-only system query. Agreement or one source is **observed** (basis says which); disagreement is `unknown`; none is `unknown`.
- Scroll offset is not readable: `exact_offset` is always `unknown`. The record keeps the net gesture history and, between consecutive captures, a relative pixel shift approximated from items that occur exactly once in both captures and agree within 2 px; repeated labels, disagreeing anchors or no shared item give `unknown`. It is relative, says nothing about content visible in neither capture, and is never used for equivalence.

## Using these distinctions in exploration (implemented in Phase 4)
The `family` strategy of `explore` applies them: see [graph-exploration.md](graph-exploration.md). The principles:
- Treat `structural` as a new screen family; `content-only` as the same family with a recorded content variant (keep the values as evidence); `viewport-only` as the same screen at another scroll position; `equivalent` as a revisit.
- Do not make a changing counter or clock a new branch: key revisits on the L1 family plus a bounded set of content variants, record each variant's values, and apply an explicit variant limit chosen by the operator, not a default cap on exploration.
- Treat `unknown` and `qualified` results as "not proven same": explore again or record uncertainty rather than merging.
- Scroll positions are visited through controlled gestures with their history recorded; equivalence ignores that history.

## Anti-Patterns
- Do not report the DFS identity as the v2 fingerprint, and do not claim two screens differ semantically only because L1 matches or differs.
- Do not present an inferred overlay kind, a weak signal or a scroll approximation as observed fact, and do not treat a qualified result as unqualified.
- Do not let gesture counts, window ids or missing metadata decide that two observed screens differ.
- NEVER type outside an input policy, tap CLEAR FLAGS, Dark Mode, Contact or any state-changing control during observation; stay within what the owner authorized.
