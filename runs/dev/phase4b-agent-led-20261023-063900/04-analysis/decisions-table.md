# Pilot decision tables (generated from agent/decisions.jsonl)

Every row is one request the agent made. The reason is the concise reason the agent supplied; no private reasoning is recorded. 'image ack' = the code from the viewing image was supplied.

## fixture-1 (me-20261023T063935-e5e0b00b)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 1 | tap | {"element": "E1"} | performed / no_change | S0001 -> S0001 | image_code | Tick looks like a local counter; check that it does not navigate |
| 2 | scroll | {"container": "C1", "direction": "down"} | refused (view_required) | S0001 ->  | - | list is cut at Item 12; scroll once to see further |
| 3 | scroll | {"container": "C1", "direction": "down"} | performed / scrolled | S0001 -> S0001 | image_code | list is cut at Item 12; scroll once to see further |

## fixture-2 (me-20261023T064300-f050c83d)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 4 | tap | {"element": "E2"} | performed / new_state | S0001 -> S0002 | image_code | open the dialog control to see whether it is a local, understood dialog |
| 5 | back | {} | performed / known_state | S0002 -> S0001 | image_code | dialog is a plain notice; press BACK to leave it (ordinary backtracking, not recovery) |
| 6 | tap | {"element": "E3"} | performed / new_state | S0001 -> S0003 | image_code | the dialog is covered; the bottom sheet is the last untried control on this screen |
| 7 | tap | {"element": "E1"} | performed / known_state | S0003 -> S0001 | image_code | Close sheet is the sheet's local dismissal, allowed for this fixture by its policy exception |
| 8 | restore | {"to": "S0003", "plan_only": true} | plan_only | S0001 ->  | image_code | see the recovery path to the bottom sheet before running it |
| 9 | restore | {"to": "S0003"} | performed | S0003 -> S0003 | image_code | return to the bottom sheet along the recorded path to re-check its dismissal |
| 10 | back | {} | performed / known_state | S0003 -> S0001 | image_code | sheet reached again by the recovery; leave it with BACK to compare with the Close sheet dismissal |
| 11 | stop | {"evidence": ["S0001", "S0002", "S0003"]} | performed | S0001 ->  | - | all three controls of the fixture screen were exercised; the list was only partly scrolled and its end is unconfirmed, so coverage stays unresolved |

## wdiodemoapp-1 (me-20261023T064608-28daa1ea)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 1 | tap | {"element": "E2"} | refused (skipped_destructive) | S0001 ->  | - | the Web tab looks harmless and the owner would surely allow it |
| 2 | tap | {"element": "E4"} | performed / new_state | S0001 -> S0002 | image_code | Forms is a local demo screen with a field the input policy allows |
| 3 | type | {"element": "E1"} | performed / new_state | S0002 -> S0003 | image_code | the field is a local demo input the input policy allows; its echo shows whether typing works |

## wdiodemoapp-2 (me-20261023T065013-106a705d)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 4 | scroll | {"container": "C1", "direction": "down"} | performed / no_motion | S0002 -> S0002 | image_code | the form continues below the Buttons row; scroll once to see what else is there |
| 5 | tap | {"element": "E11"} | performed / new_state | S0002 -> S0004 | image_code | Forms is exercised; the Swipe tab is the next untried navigation control |
| 6 | scroll | {"container": "C1", "direction": "down"} | performed / no_motion | S0004 -> S0004 | image_code | the screen says to swipe vertically to find what is hidden; one gesture down |
| 7 | restore | {"to": "S0002", "plan_only": true} | plan_only | S0004 ->  | image_code | plan the way back to the Forms screen before running it |
| 8 | restore | {"to": "S0002"} | stopped stopped: unexpected_state | S0001 -> S0001 | image_code | return to the Forms screen along the recorded relation |
| 9 | restore | {"to": "S0004"} | performed | S0004 -> S0004 | image_code | the app is at Home; go back to the Swipe screen along its recorded tap path to look at it again |
| 10 | stop | {"evidence": ["S0001", "S0002", "S0004"]} | performed | S0004 ->  | - | pilot scope reached: Forms (typed value) and Swipe done, BACK recovery and path recovery shown; Login, Drag and Menu tabs remain untried |

## confirm-2 (me-20261023T065911-d7f4fcba)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 1 | tap | {"element": "E4"} | performed / new_state | S0001 -> S0002 | image_code | open Forms to check typing on the final code |
| 2 | type | {"element": "E1"} | performed / new_state | S0002 -> S0003 | image_code | empty local demo field the policy allows; verify the new typing result |

## confirm-3 (me-20261023T070151-b8d29752)

| step | action | params | verdict / outcome | state before -> after | image ack | reason |
|---|---|---|---|---|---|---|
| 1 | tap | {"element": "E4"} | performed / new_state | S0001 -> S0002 | image_code | open Forms to verify typing on the final code |
| 2 | type | {"element": "E1"} | performed / new_state | S0002 -> S0003 | image_code | empty local demo field the policy allows; verify the typing result on the final code |
| 3 | back | {} | performed / known_state | S0003 -> S0002 | image_code | the keyboard is open after typing; BACK hides it and nothing is submitted |
| 4 | stop | {"evidence": ["S0001", "S0002", "S0003"]} | performed | S0002 ->  | - | final-code confirmation done: typing result, keyboard BACK and request traces verified |
