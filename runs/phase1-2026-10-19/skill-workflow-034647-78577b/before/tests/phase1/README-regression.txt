test_runner_regression.py = phase0-tools/test_runner_ac01.py with ONLY these changes (verify with diff):
  * import path -> mobile-explorer/scripts (the promoted runner and adapter), bytecode writing disabled
  * RUNNER path -> mobile-explorer/scripts/me_runner.py
  * helper path -> tests/phase1/test_helper_orphan.py (copy of the Phase 0 helper, import path changed)
Coverage is unchanged: same 19 tests (T1-T16, T18, T9a-c, T11). It needs the real execution host and the device lock.
Run (host reachable, ssh-agent key loaded):
  ME_SSH_ALIAS=<alias> ME_ANDROID_SDK_ROOT=<sdk> ME_JAVA_HOME=<jdk> ME_TARGET_PACKAGE=<pkg> ME_TARGET_ACTIVITY=<activity> \
  ME_TEST_OUT=<evidence dir> python3 -B tests/phase1/test_runner_regression.py
