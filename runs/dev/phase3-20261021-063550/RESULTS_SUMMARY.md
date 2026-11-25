# Phase 3 results summary (2026-10-21) — Phase 3 remains IN_PROGRESS pending the owner's review

Evidence root: `runs/dev/phase3-20261021-063550/`. Criteria: `setup/PHASE3_SCOPE.md` (AC-3.1 to AC-3.11). Final offline suites were re-run on the exact final code (hashes in `03-final/code-hashes-final.txt`; no skill file changed after the live checks began).

## Which check exercised what
| Mode | Checks |
|---|---|
| **`observe` (controlled steps; explicit scroll gestures, taps and one focus chosen by the caller)** | live stages L1–L6 (`02-live/stages/`): recaptures, controlled scrolling, menu, Settings and Flags Overview viewing, keyboard focus, transition repeats, relaunch comparisons |
| **normal DFS (`explore`, automatic; no scrolling)** | Phase 1 online regression O4 (full uncapped DFS, live: 12 states, 21 captures, 20 transitions), O5 (explicit cap), O8 (SIGTERM, 3 states), and offline explorer tests Q6/Q7 |
| offline only | Q1–Q15, labelled pairs, dialog/bottom-sheet/other-package detection, portability replay, mutation checks |

Scrolling happened **only** in `observe` stages L1 and L3, each gesture recorded with its capture. DFS performed no scrolling and still cannot reach flags 11–18 or Flags Overview (automatic scrolling is Phase 4). Live DFS (O4) ran with the test-only deny filter of the Phase 1 suite.

## Regression
| Suite | Result |
|---|---|
| Phase 1 online (`tests/phase1/test_skill_online.py`, live, new recorder active) | **10/10 PASS** (`02-live/phase1-online-regression/results.json`); device state before == after; preflight clear before and after (0 locks, 0 forwards, 0 owned processes) |
| Phase 1 offline | 30/30 (T1 file lists updated for the new modules and reference file, nothing else changed) |
| Phase 2 offline | 23/23 |
| Phase 3 offline | 15/15 (`03-final/offline-phase3/results.json`) |
| Format | CommunityTools linter 0 violations on a copy; format audit 37/37 (the audit's hardcoded command list and example list were extended for `observe` and `compare-states`); SKILL.md 89 lines |

## Criterion by criterion
| ID | Result | Evidence | Limitation |
|---|---|---|---|
| AC-3.1 records validate, own evidence by path+sha256, source and device metadata | **PASS** | Q5/Q6; live integrity check: 10 runs with captures, 144 evidence files, 0 hash mismatches, all `source: device` (`03-final/live-evidence-integrity.txt`); metadata model/Android 10/SDK 29/ABI/display recorded; unavailable fields are `unknown` | no JSON-schema file; validation is by test assertions |
| AC-3.2 levels as defined, exclusions documented | **PASS** | Q1 (each excluded field varied, each included field varied), Q15 mutants caught (5/5); `reference/state-discovery.md` | counters/clocks split L2 by design (documented, tested) |
| AC-3.3 labelled pairs, false merges/splits reported | **PASS with one reported misclassification** | 29 curated pairs: equivalent 9/9, structural 11/11, content-only 5/5, viewport-only 3/4; **false merges 0, false splits 0, 1 other**: the real scrolled `uiautomator dump` (different format, no display size) is classified structural (window kind unknown), expected viewport-only. Archived real runs (138 states, random sample of 6000 pairs): same activity + same v1 identity 632 pairs, 0 split; different activity 5352 pairs, 0 merged; 16 same-activity pairs with different v1 identity, 0 merged by v2 | labels come from construction or provenance; the dataset is one app; no collision-freedom claim. Live viewport-only/equivalent pairs below |
| AC-3.4 overlay, keyboard, activity changes | **PASS (dialogs/sheets offline only)** | live: overflow menu = `popup_menu` (inferred, basis recorded, L2 stages C0002/C0004); activity changes MainActivity→SettingsActivity/FlagOneLoginActivity/FlagsOverview recorded; keyboard observed `shown` after focusing the field and `hidden` after BACK (Appium query, `observed`); offline: dialog, bottom_sheet, other_package, partial_window, window `unknown` when display size is missing, keyboard `unknown` when unsupported | dialog and bottom-sheet detection were not seen live (no such screen visited); overlay kinds are inferred from bounds/ids |
| AC-3.5 scroll observations recorded, position unknown/approximate | **PASS (observe only)** | L1/L3: main list 2 gestures down (can_scroll_more true, then false), 2 up, each gesture recorded (container, direction, percent, engine result, index); the bottom revealed FLAG ELEVEN–EIGHTEEN and FLAGS OVERVIEW; scroll-up returned to a capture **equivalent** to the first; exact offset recorded `unknown` | gesture index is net down-up; approximation is anchor-shift only; `:end` stops on engine report or equivalent captures |
| AC-3.6 transitions, 3× repeat | **PASS** | L5: tap FLAG THREE then BACK ×3: 6 transitions; the three after-captures mutually equivalent, the four main captures mutually equivalent; transition records link from/after captures and kind | one action, one app |
| AC-3.7 recaptures keep own evidence | **PASS** | Q5 (4 equivalent recaptures, 4 distinct evidence sets); live L1 (C0001–C0004 equivalent, each with own png/xml/json), L6 across relaunch | |
| AC-3.8 read-only compare, v2 and v1 | **PASS** | Q11/Q12; live cross-run comparison of captures across launch, relaunch and restart (`02-live/stages/cmp-relaunch.json`: all equivalent); no config or host read (source check) | v1 records need their preserved hierarchy |
| AC-3.9 portability (offline) | **PASS as offline validation** | Q13: same screen replayed at 0.67×, 1.0×, 1.33× display sizes with different window ids: equivalent; metadata fields present; no hardcoded device values in the new modules | single physical/virtual device live (D6); not live multi-device evidence |
| AC-3.10 safety and DFS unchanged | **PASS** | no typing (no typing API in the code, test Q10); elements tapped live: menu button, Settings row, flag rows, XSSTEXT, FLAGS OVERVIEW, one text field focus (L4), DFS taps of Phase 1 suite; never Contact, CLEAR FLAGS, Dark Mode (deny pattern plus policy; check of every tapped element); DFS decisions identical with and without recorder (Q6); defaults still uncapped (Q7, O4) | |
| AC-3.11 evidence layout and format | **PASS** | all evidence under this directory; linter 0, audit 37/37 | |

## Examples (distinct versus equivalent)
- **Equivalent:** main screen at launch, after 3 recaptures, after scrolling down and back up, after stop+launch and after restart (live, 10 captures in 3 runs, one equivalence class); FlagThree opened 3 times (live).
- **Viewport-only:** main list at gesture 0 vs 1 vs 2 (live; same layout, different items).
- **Structural:** main vs overflow popup (window kind), main vs Settings/FlagOne/FlagsOverview (activity); keyboard hidden vs shown on the same activity (L1 differs).
- **Same layout, different content:** archived FlagOne and FlagThree activity screens without the activity name are `content-only`; with the activity they are `structural` (so L1 uniqueness is not claimed).

## App-side changes (D3)
Read-only comparisons with the Phase 2 backup before (L0b) and after the Flags Overview stage and at the end (F1): data inventory digest `f4105b6c…` identical all three times, one known difference (`encrypted.xml`, rewritten by the earlier diagnostic probe, OBS-035) unchanged, keystore entries for the uid 1 before and after. **No app-side storage change observed** during L1–L6 and the regression, within what the inventory covers (`/data/data` files and keystore file names). The app's process was force-stopped/started by `stop`, `launch`, `restart` (D4) and by exploration activation. Old backup `741f33f5…`, 86528 bytes unchanged. Locks 0, forwards 0, owned 0 at the end.

## Remaining limitations
1. Dialog and bottom-sheet detection validated offline only; overlay kinds are inferred.
2. Scroll offset unavailable; position = recorded gestures plus labelled approximation.
3. A different dump format (no display size/window kind) yields `unknown` window and a structural class (1 reported misclassification).
4. Counters/clocks split L2 (and so viewport-only vs content-only classes).
5. DFS identity remains the Phase 1 fingerprint (a Phase 4 matter); DFS does not scroll, so flags 11–18 and Flags Overview remain unreachable by `explore`.
6. One app, one emulator (Android 10, SDK 29); portability offline only (D6). The simulated engine's screenshots are 1×1 placeholders marked `source: simulated`.
7. The keyboard query works through Appium; other engines return `unknown`.
8. Labelled-pair labels reflect construction/provenance on one app; results are observations, not a general guarantee.
9. The Phase 1 live suite uses its test-only deny filter, so live DFS coverage of menu/Settings was not exercised in Phase 3.

## Recommendation
All criteria have recorded evidence; one misclassification and the offline-only items are disclosed above. Phase 3 stays IN_PROGRESS until the owner reviews and approves closure. Phase 4 not started.
