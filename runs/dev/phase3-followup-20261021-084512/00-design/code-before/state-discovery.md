# State discovery (Phase 3)

How ME records what it sees: captures, states, transitions and fingerprints. For running an exploration see [exploration.md](exploration.md); for output directories see [evidence-and-recovery.md](evidence-and-recovery.md); for CLI conventions see [interfaces.md](interfaces.md).

## Commands (`python3 -B "$SKILL_DIR/scripts/me.py" <command> ...`)
| Command | What it does | Needs |
|---|---|---|
| `observe --package <pkg> --step ...` | controlled steps on a real or simulated engine, every gesture recorded; not exploration | `--authorized` (real device) |
| `compare-states FILE FILE...` | read-only comparison of state or capture records, or hierarchy XML (`--package` for bare XML) | nothing; never contacts a device or host |
| `explore` | also writes captures and transitions (below); the depth-first behaviour is unchanged | `--authorized` |

`observe` steps (repeat `--step`): `capture`, `scroll-down[:N|:end]`, `scroll-up[:N]`, `tap:<label>`, `focus:<label>`, `back`.
- `scroll-*` gestures run inside the largest detected scroll container; `:N` gives an explicit count for this one observation, `:end` stops when the engine reports the end or two captures are equivalent. No count is a default cap of exploration. With no container the step is `unsupported` and the position stays unknown.
- `tap:<label>` follows the exploration safety policy (destructive, risky, toggle and text-input elements are refused) plus `--deny-pattern`.
- `focus:<label>` taps one text field only with `--allow-focus`, once per run; nothing is typed, submitted or changed.
- A refused or failed step stops the run and is recorded; the exit code is 3 (partial) or 70.

## Records
- **Capture** (`captures/C####.json`, schema `me.capture/1`): one observation with its own screenshot (`.png`) and hierarchy (`.xml`), each with path and sha256; source (`device` or `simulated`), device metadata (model, Android release, SDK, ABI), display size, activity, window kind, keyboard state, scroll containers, elements, fingerprints. Every observation writes its own evidence, even when equivalent to an earlier one.
- **State** (`states/S####.json`, `me.state/2` for new runs): the Phase 1 fields plus `dfs_identity` (the Phase 1 fingerprint that decides revisits), `captures`, `fingerprints`, `window`, `keyboard`. Historical `me.state/1` records stay readable: `compare-states` re-parses their preserved hierarchy.
- **Transition** (`transitions/T####.json`, `me.transition/1`): action (tap, scroll, focus, back), from and after capture, outcome, kind (activity, window or keyboard change) and the comparison class of the two captures.

## Fingerprint levels (`me.fp/2`)
| Level | Includes | Equal means |
|---|---|---|
| L1 structure | package, activity, window kind, keyboard only when observed shown, role/resource id/flags of elements outside scroll containers and of the containers themselves | same layout; content may differ |
| L2 content | L1 plus text, description, checked and enabled of every element, split into outside-container content and viewport content | same layout and visible content |
| L3 viewport | L2 plus the ordered item keys per container and the gesture index | same slice of scrolled content |

Excluded from every level: window ids, bounds, focus, selection, other-package windows (status bar, clock). Counters and other changing values stay in L2, so a live counter or clock splits L2; that is a documented limitation, not hidden. Two different screens can share L1 (same layout, different text); L1 uniqueness is neither required nor claimed.

## Pair classes
`structural` (L1 differs), `content-only` (same L1, content outside containers differs), `viewport-only` (same L1 and outside content, container items or gesture index differ), `equivalent`, `unknown` (a side has no `me.fp/2`). The class is inferred from fingerprints. Report false merges and false splits observed on a dataset; do not claim collision freedom.

## Observed, inferred, unknown
- Overlay kinds (`popup_menu`, `dialog`, `bottom_sheet`, `partial_window`, `other_package`) are **inferred** from window bounds, classes and ids (Appium's source holds only the active window); the basis is recorded. `other_package` is observed (no node of the target).
- Keyboard is **observed** only through the engine query; otherwise `unknown`.
- Scroll offset is not readable: the record holds the net gesture index (down +1, up -1 since the last navigation) and, between two captures, an anchor-based approximation labelled as such. Exact offset is `unknown`.

## Anti-Patterns
- Do not report the DFS identity as the v2 fingerprint, and do not claim two screens differ semantically only because L1 matches or differs.
- Do not present an inferred overlay kind or scroll approximation as observed fact.
- NEVER type text, tap CLEAR FLAGS, Dark Mode, Contact or any state-changing control during observation; stay within what the owner authorized.
