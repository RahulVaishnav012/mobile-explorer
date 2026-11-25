# AuthLab live validation runbook (prepared 2026-11-13; NOT yet run: the execution host was unreachable)

Authorization (owner, 2026-11-13): build and install ONE uniquely named fixture on the existing test emulator after verifying device identity and that the package is absent; launch, stop, restart, navigation, synthetic field entry, and the named local login, logout, registration, reset and workflow submissions; Now in Android: follow ONE topic and save ONE item, then undo only those changes. Not authorized: wdiodemoapp's login, real accounts, mail/SMS, external destinations, host or emulator configuration changes, repeated monitoring.

## 0. One readiness check, then live work
`ping` three series and one `ssh mobile-explorer-host echo ok` (a single check; no monitoring). If it fails, stop and report the exact failure.

## 1. Identity and absence (read-only)
`me.py devices`; `adb -s emulator-5554 shell getprop ro.build.fingerprint` equals `google/sdk_gphone_x86_64/generic_x86_64:10/QSR1.211112.011/13135432:userdebug/dev-keys`; `pm list packages | grep me.fixture.authlab` returns nothing; record the baseline package list and the Now in Android permission inventory (to prove the original is otherwise unchanged).

## 2. Adopt and install the APK (host-side run-owned directory)
`ssh host mkdir -p ~/.me-runs/me-fixture-authlab-20261113/lifecycle/apk`; `scp build/base.apk` there; `sha256sum` must equal `6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996`; `me.py apk-info --apk-set <that dir> --package me.fixture.authlab --serial emulator-5554`; `install --mode fresh --dry-run`, then `install ... --authorize install:me.fixture.authlab`. Expected: installed, versionCode 1, zero requested permissions; nothing else on the device changes.

## 3. Synthetic values (never printed)
`python3 gen-secrets.py <private path outside the repo>`; `source` it only in the shell that starts a session (the service inherits the environment).

## 4. Sessions (agent-led; Claude inspects every image and chooses every action; one policy per session; `--serial emulator-5554 --authorized --policy-file setup/policies/me.fixture.authlab.<flow>.json`)
| # | Policy | Actions (each chosen after reading the image) | Expected observation |
|---|---|---|---|
| 1 | register | open Sign up, type reg-email and reg-password, tap Register | "Account created (local fixture)" |
| 2 | login-wrong | type email and the wrong password, tap Login | "Login failed: invalid email or password", still "Signed out" |
| 3 | login | gated: tap My bookings while signed out | "Please log in to continue" |
| 3 | login (same session) | type email and password, tap Login; tap My bookings; Back; tap Logout; tap My bookings | success texts; bookings screen; "You have been logged out"; gate message again (loss of access) |
| 4 | login | Settings: tap Timeout 30 seconds, Back; type, Login; wait more than 30 s (a wait is not an action); tap My bookings | "Session expired. Please log in again." (the step timestamps show the gap) |
| 5 | login | type, Login, My bookings, New booking, Add item: Seat, Confirm booking (named action) | "Booking confirmed: 1001", "Bookings placed: 1" |
| 6 | reset | Forgot password, type reset-email, reset-code, reset-password, tap Apply reset | "Password changed (local fixture)"; later login with the old password fails, the new one works (env ME_FIX_PW2 as ME_FIX_PW) |
Each session ends with `agent end` and `agent audit`; failed attempts are kept. A tap or typed action whose delivery is unknown is never repeated blindly (read the screen first).

## 5. Workflows and replay
`workflow gates` on the sessions; `workflow build` for the login success workflow (preconditions: signed out, account exists) and the booking workflow with annotations Claude writes after reading the images (expect texts from `expected-states.json`); verify the source-defined expectations match; replay each ONCE: restore the starting condition (logout for login; Start over and a signed-in session for bookings), repeat the steps in a new agent-led run, `workflow compare`; explain differences (for example the booking number if Start over was not done).

## 6. Now in Android (default target) business workflow
Baseline first: record the For you / Saved state and which topics are followed and which items saved (screenshots and hierarchy). Follow ONE identified topic that is not followed; inspect the feed; save ONE available item (local demo content; no external article opened, no feedback, no other preference); inspect Saved; undo only those two changes (unfollow that topic, unsave that item); confirm the baseline is restored. If no suitable local content exists within this scope, report it and rely on the fixture workflow.

## 7. Redaction validation
`workflow export --secret-env ME_FIX_EMAIL,ME_FIX_PW,ME_FIX_PW2,ME_FIX_PW_WRONG,ME_FIX_RESET_CODE` for the login, registration and reset workflows; search the exports for the known values (strings), check that JSON/XML parse, open representative exported images and look for visible credentials; keep the raw runs identified as sensitive; publish nothing raw.
