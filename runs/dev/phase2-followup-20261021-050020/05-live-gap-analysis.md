# The two outstanding live gaps, mapped to the Phase 2 acceptance criteria

Phase 2 acceptance (tracker): a designated test APK is **installed, launched, stopped, restarted, reset and verified via the runner with reproducible results**; validation: repeated lifecycle runs via the runner. Neither "standalone `install --mode fresh`" nor "lifecycle interruption" is a criterion. Both are reviewed here on their merits.

## Gap 1: standalone `install --mode fresh`
- **What is covered live:** the criterion "installed" has four live replace-installs (stage A and stage B, with checks) and a real install from nothing: after the real uninstall, `install_after_uninstall` ran `adb install-multiple` **without** `-r` on the verified APK set (output `Success`; installed APK sha256 == APK set; same version and signing identity; 11 checks passed in that run).
- **Same code path:** `install --mode fresh` and the clean reinstall's install step both call `Ops._install_cmd(info, apk_set, replace=False)` (me_lifecycle.py lines 768/793/832). They differ only in the pre-checks (fresh refuses if the package is installed).
- **What is not covered live:** the standalone command's wrapper on a genuinely uninstalled package. Doing that needs an uninstall of InjuredAndroid purely to manufacture the test, which was excluded (data loss, keystore keys already lost once). Offline P9/P12 cover the refusals, modes, wrong-package and failure paths.
- **Verdict: disclosed limitation, not a blocker.** The acceptance criterion "installed" is demonstrated; the unexercised part is pre-condition handling of a thin wrapper, covered offline.
- **If the owner wants it anyway:** run `install --mode fresh` on a package that is *not* currently installed and is authorized (for example after a future clean reinstall that the owner already wants). Exact scope: one package, no data loss beyond that of the preceding uninstall. Not proposed now.

## Gap 2: lifecycle interruption
- **What is covered:** the runner's session cleanup on SIGINT/SIGTERM (lock release, heartbeat stop, run-owned cleanup) is the same `RunScope.session()` code used by exploration, validated live in Phase 0 and Phase 1 (regression T4; online O8: exit 130, partial results, full cleanup). Lifecycle-specific behaviour (a step cut short is recorded `outcome: unknown`, nothing runs afterwards, `operation.json` keeps the partial steps, exit 130, manifest `interrupted`) is verified offline at execute level and through the whole CLI path (P17), using the same `Cancelled` exception the signal handler raises.
- **What is not covered live:** a real SIGTERM delivered to a lifecycle command. Read-only lifecycle commands (`status`, `apk-info`) run without a session and therefore have no signal handler; a signal ends them abruptly with no final manifest. That is harmless (they change nothing) but is a stated limit.
- **Verdict: disclosed limitation, not a blocker.** Interruption is not an acceptance criterion; the shared runner path is live-validated; the lifecycle-specific recording is offline-verified.
- **Optional live check, if the owner wants it (separate approval):** send SIGTERM to a *non-destructive* lifecycle command mid-run (for example `launch` or `stop` on InjuredAndroid, which only starts or force-stops the app). Impact: the app is started or stopped; the lock is released; one `operation.json` with an interrupted step is produced. A destructive operation (`reset`, `reinstall`, `restore`) must not be interrupted just to obtain evidence, and none was.

## Summary
| Gap | Acceptance criterion affected | Blocker? | Why |
|---|---|---|---|
| Standalone `install --mode fresh` | none ("installed" is met) | no, disclosed limitation | same install code path ran live after a real uninstall; wrapper pre-checks covered offline |
| Lifecycle interruption (real signal) | none | no, disclosed limitation | shared runner cleanup live-validated; lifecycle recording offline-verified |
