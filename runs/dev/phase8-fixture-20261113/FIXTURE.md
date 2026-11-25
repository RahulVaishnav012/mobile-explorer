# AuthLab: a local authentication fixture (Mobile Explorer Phase 8 validation)

Package `me.fixture.authlab`, version 1.0 (1), minSdk 24, targetSdk 29. Built 2026-11-13 on the development workstation with the plain SDK tools (`build.sh`). Not part of the reusable skill: this directory is development evidence.
**Purpose:** a controlled target with authentication-dependent behavior so Phase 8 can be validated without real accounts, network or sensitive permissions. **It is a test mechanism, not a security implementation:** the account lives in the app's own storage, passwords are stored as a salted SHA-256 hash, the reset "code" follows a published formula, nothing is sent anywhere, there is no backend.

## Properties (inspected, see `manifest-inspection.txt`)
No permissions requested (0 `uses-permission`), no network code, no URL, not backup-enabled, one launcher activity. Final APK: `build/base.apk`, sha256 `6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996` (an earlier build the same day, sha256 `957066cee81195e0c2fc17b6468ac74ad3bdd76b2a33e5b4924385663b286ce2`, differed only in screen titles and was superseded before any installation). Signed with a throw-away key kept in this directory (`fixture-debug.keystore`), meaningful for nothing else.

## Behavior (defined by `FixtureModel.java`; `expected-states.json` is the machine-readable form)
| Area | Behavior | Observable postcondition |
|---|---|---|
| Account | none exists at first; created only by local registration | "Account created (local fixture)" |
| Registration | e-mail must contain `@`, password at least 8 characters; a second registration is refused; registration does not sign in | "Registration refused: ..." for refusals |
| Login | e-mail (case-insensitive) and password must match the stored hash | success: "Login succeeded", "Signed in", "Welcome back", Logout visible; failure: "Login failed: invalid email or password" and "Signed out" |
| Gated screen | "My bookings" and "New booking" need a valid session | signed out: "Please log in to continue" on the home screen |
| Logout | ends the session | "You have been logged out"; "My bookings" is gated again |
| Session expiry | the session lasts the configured timeout (30, 120 or 600 seconds; default 600; Settings screen) and is checked on every event | "Session expired. Please log in again." |
| Password reset | no mail, no SMS: the code is the first 8 hex characters of SHA-256 of `authlab-reset:` plus the lower-case e-mail; a correct reset changes the password and ends the session | "Password changed (local fixture)"; wrong code or e-mail: "Reset failed: wrong code or unknown e-mail" |
| Workflow | New booking, Add item: Seat, Confirm booking (needs at least one item) | "Booking confirmed: 1001", "Bookings placed: 1", the list line "Booking 1001: confirmed" |
| Start conditions | Settings: "Start over" zeroes the bookings; "Forget test account" removes the account and session | "Bookings start over: 0 placed", "Test account forgotten" |

Labels that the default ME safety policy refuses by wording (so a run needs the named controls of a scoped account policy): `Logout`, `Confirm booking`, `Apply reset`.

## Verification without a device
`model-test/ModelTest.java` runs the model on a JVM with a fake clock and an in-memory store: 32 checks (gate, registration validation, failure and success, workflow, logout and loss of access, expiry, reset by the formula, start-over helpers); result in `model-test/model-test-result.txt`. The derived reset code is checked against the same formula in Python (tests/phase8).

## Build
`./build.sh [outdir]` (aapt2 link, javac `--release 8`, d8, zipalign, apksigner). Tools and paths are variables at the top of the script. No Gradle, no AndroidX, no downloads.

## External configuration (not in the skill)
Policies: `setup/policies/me.fixture.authlab.{login,login-wrong,register,reset}.json` (scoped account policy: fields, named controls, screens, device; secrets only as `env:` references). Synthetic values: `gen-secrets.py PATH` writes a private mode-600 file outside the repository; names `ME_FIX_EMAIL`, `ME_FIX_PW`, `ME_FIX_PW2`, `ME_FIX_PW_WRONG`, `ME_FIX_RESET_CODE`.

## Install (needs the host; each step needs its exact token)
`apk-info --apk-set`, then `install --mode fresh` with `install:me.fixture.authlab`, after verifying the device identity and that the package is not installed. The fixture stays installed afterwards (owner instruction). See `LIVE_RUNBOOK.md`.
