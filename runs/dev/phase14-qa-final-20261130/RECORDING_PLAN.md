# Compact controlled recording plan (PROPOSAL: nothing here is authorized or was executed)

Purpose: validate the recording and planning capabilities (explicit before/after capture links, precise times, one form interaction, one state-changing action with supported starting conditions, a recorded cleanup with its measured scope, sealed workflow and storage-diff outputs, target build identity). It is not Phase 15 and does not execute the generated QA suite. No fixture reset, account replacement, new installation or data clear is part of it. Now in Android and wdiodemoapp are not touched. WTCrew is excluded.

## What the read-only inspection found (2026-11-30, `readonly-inspection/`, no token needed, nothing changed)
- Device: emulator-5556, Android 14 (SDK 34), root shell available. (The historical AuthLab runs were on emulator-5554, Android 10: this is a different device and version, so the new recording is a NEW scope, not a repair of the old runs.)
- Package me.fixture.authlab 1.0 (1), uid 10196, installed 2026-11-17 15:55:30, stopped, not foreground.
- Installed APK: base.apk sha256 6f354650cf185de9c6dfd606c86832d62a29cb53e91def2b30b3d8f2f93fc996, signature verified, signer 0b74d1fd...; this EQUALS the documented final build (FIXTURE.md). No granted permissions (none requested).
- Stored state (read-only snapshot `inspect-before-plan`, complete): 6 directory entries (cache, code_cache, and the data directory itself, in internal and device-protected storage), 0 databases, 0 preference files, 0 preference keys. So no stored account, no bookings counter, no draft and no timeout choice exist now. Nothing needs to be deleted or replaced for the plan below, and no existing account data is at risk.
- A snapshot measures state at one moment; it does not establish isolation. The plan therefore repeats the snapshot immediately before the run and aborts on any difference.

## Why the existing installation can be used
The plan creates a NEW account in an empty fixture and then removes it with the documented cleanup. Registration is exact-inverse-able here because the verified starting state has no account (the only condition under which Forget test account is exact). Booking, reset and Start over are NOT part of this plan (they stay blocked until a separate decision).

## Exact actions (each needs your authorization; the tokens are exactly `<command>:me.fixture.authlab`)
0. Read-only pre-checks (no token): `status`, `apk-info --from-installed` (expect sha256 above), `platform` (build identity record, kept in the run), `storage-snapshot --label pre` (expect 0 preference keys). ABORT if any differs (an account or keys exist, a different APK hash, another device).
1. `launch` (token `launch:me.fixture.authlab`).
2. One agent-led recording session (the documented agent interface, scoped account policy `setup/policies/me.fixture.authlab.register.json`; credentials only as environment references ME_FIX_EMAIL and ME_FIX_PW, never printed or stored): tap Sign up; type into the registration e-mail field; type into the registration password field (the form/input interaction); tap Register (the state-changing action). Expected, from the contract row register_ok: "Account created (local fixture)".
3. Cleanup recorded in the same session: Back to the home screen, Settings, tap Forget test account. Expected (documented): "Test account forgotten".
4. `stop` (token `stop:me.fixture.authlab`).
5. Read-only post-checks (no token): `storage-snapshot --label post`, then `storage diff` pre to post (sealed output), `platform` again (build identity before and after: the install token and last-update time must be unchanged), `workflow build` for the registration steps (sealed output), `verify-run`.

## What will be verified from the recording
- Every performed action has before_capture_id and after_capture_id, a precise t_start and t_end, and a capture_check (run, device, bracketing, or an explicit uncertainty); recording_overhead_ms is small and no APK is read per action.
- The cleanup's actual scope: the snapshot diff must show which keys the registration created and what the cleanup removed (expected: the account keys removed; a preference file may remain empty: residue to be reported, not hidden). Nothing else may change.
- The planner (`qa build`) on this run shows the links as recorded ids, the sealed workflow and diff as sealed_verified, and the build identity as an installation-marker chain (R4) instead of unresolved.

## Aborts and non-goals
Abort and leave the device as found if: the pre-snapshot shows any stored state; the APK hash differs; a different serial is selected; any step is refused; the registration reports "an account already exists". No booking, no password reset, no Start over, no timeout change, no permission change, no other application, no clear, no install, no reset.

## Authorization needed from you (exact)
`launch:me.fixture.authlab`, `stop:me.fixture.authlab`, use of the scoped register policy with the environment references named above, one agent-led session as described, and permission for the Forget test account cleanup (it removes only the account created in step 2, because the verified starting state has none). Say "approved" for this concrete plan or amend it.
