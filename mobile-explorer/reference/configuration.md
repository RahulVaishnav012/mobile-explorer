# Configuration

Sources, highest precedence first: CLI option, environment variable, JSON file (`ME_CONFIG_FILE` or `--config`), default. Validation is fail-closed: all problems are reported together as `error.problems` (exit 64). Nothing identifies a specific device, AVD, Android version, ABI or host in the code.

| Setting | Env / JSON key | Default | Rule |
|---|---|---|---|
| SSH alias of the execution host | `ME_SSH_ALIAS` / `ssh_alias` | none (required for real engines) | `[A-Za-z0-9._@-]{1,64}`, must not start with `-` |
| Android SDK root on the host | `ME_ANDROID_SDK_ROOT` / `sdk_root` | none (required for real engines) | absolute (or `~`) path, `[A-Za-z0-9_./~-]` only |
| UI-engine install dir on the host | `ME_ENGINES_DIR` / `engines_dir` | `$HOME/me-engines` | `$HOME`/`~` prefix then `[A-Za-z0-9_./-]` |
| JDK for the engine (optional) | `ME_JAVA_HOME` / `java_home` | unset | absolute path |
| Device serial (optional) | `ME_DEVICE_SERIAL` / `device_serial` | discovered | `[A-Za-z0-9._:-]{1,64}` |
| Run output root | `ME_RUNS_DIR` / `runs_dir` | `<cwd>/runs` | must not be inside the skill directory; must not be a file |
| Appium host port / local forward / system port | `ME_APPIUM_REMOTE_PORT`, `ME_APPIUM_LOCAL_PORT`, `ME_APPIUM_SYSTEM_PORT` / `appium_remote_port`, `appium_local_port`, `appium_system_port` | 4733 / 14733 / 8211 | integers 1024–65535, all different |
| Appium daemon backstop lifetime (seconds) | `ME_APPIUM_DAEMON_MAX_SECONDS` / `appium_daemon_max_seconds` | 86400 | integer 60–86400. Passed to the runner's lease-bound daemon instead of its 1800 s default so a long exploration is not cut off; the daemon still ends with the lock lease, run cleanup or this backstop. It is not an exploration limit. Long-session operation is not yet demonstrated. |

Rules:
- Unknown JSON keys are errors. Keys that look like secrets (`password`, `passphrase`, `token`, `secret`, `private_key`, `key`) are rejected; never store credentials here. SSH authentication uses the owner's ssh-agent (unlock the key with `ssh-add` in the shell that starts Claude Code; see `setup/TROUBLESHOOTING.md` TS-001).
- Values that vary per machine belong in the environment or an uncommitted local JSON file, not in the code or the skill.
- `setup/ENVIRONMENT_CONFIG.yaml` is the documented template for the whole environment; this skill reads only the settings above.
