"""Mobile Explorer configuration: standard library only, validated fail-closed.

Precedence: explicit overrides (CLI) > environment > JSON file > defaults. Nothing here names a device, AVD,
Android version, ABI or host. All problems are collected and reported together (ConfigError.problems).
"""
import json, os, re

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # .../mobile-explorer

ALIAS_RE = re.compile(r"^[A-Za-z0-9._@][A-Za-z0-9._@-]{0,63}$")             # never starts with '-' (ssh option injection)
SDK_RE = re.compile(r"^(~|/)[A-Za-z0-9_./~-]*$")
ENG_RE = re.compile(r"^(\$HOME|~|/)[A-Za-z0-9_./-]*$")
JAVA_RE = re.compile(r"^/[A-Za-z0-9_./-]+$")
SERIAL_RE = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
PACKAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+$")
ACTIVITY_RE = re.compile(r"^[A-Za-z0-9_.$]+(/[A-Za-z0-9_.$]+)?$")
SECRET_KEY_RE = re.compile(r"(pass(word|phrase)?|token|secret|private|(^|_)key($|_))", re.I)

# (config key, env var, default)
FIELDS = [
    ("ssh_alias", "ME_SSH_ALIAS", None),
    ("sdk_root", "ME_ANDROID_SDK_ROOT", None),
    ("engines_dir", "ME_ENGINES_DIR", "$HOME/me-engines"),
    ("java_home", "ME_JAVA_HOME", None),
    ("device_serial", "ME_DEVICE_SERIAL", None),
    ("runs_dir", "ME_RUNS_DIR", None),
    ("appium_remote_port", "ME_APPIUM_REMOTE_PORT", 4733),
    ("appium_local_port", "ME_APPIUM_LOCAL_PORT", 14733),
    ("appium_system_port", "ME_APPIUM_SYSTEM_PORT", 8211),
    ("appium_daemon_max_seconds", "ME_APPIUM_DAEMON_MAX_SECONDS", 86400),
]
KEYS = {f[0] for f in FIELDS}


class ConfigError(Exception):
    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


class Config(dict):
    """dict with attribute access; `redacted()` is safe to write into a run manifest."""
    __getattr__ = dict.get

    def redacted(self):
        return {k: v for k, v in self.items() if not SECRET_KEY_RE.search(k)}


def _inside(path, parent):
    path, parent = os.path.realpath(path), os.path.realpath(parent)
    return path == parent or path.startswith(parent + os.sep)


def load(env=None, config_file=None, overrides=None, require_remote=True, cwd=None):
    """Return a validated Config or raise ConfigError listing every problem."""
    env = os.environ if env is None else env
    overrides = {k: v for k, v in (overrides or {}).items() if v is not None}
    problems, file_vals = [], {}
    path = config_file or env.get("ME_CONFIG_FILE")
    if path:
        try:
            with open(path) as fh:
                file_vals = json.load(fh)
            if not isinstance(file_vals, dict):
                problems.append(f"config file {path}: top level must be a JSON object")
                file_vals = {}
        except (OSError, ValueError) as e:
            problems.append(f"config file {path}: cannot read ({type(e).__name__})")
        for k in list(file_vals):
            if SECRET_KEY_RE.search(k):
                problems.append(f"config file key {k!r} looks like a secret and is not allowed (use ssh-agent, never store credentials)")
                file_vals.pop(k)
            elif k not in KEYS:
                problems.append(f"config file: unknown key {k!r}")
                file_vals.pop(k)
    vals = {}
    for key, evar, default in FIELDS:
        if key in overrides:
            vals[key] = overrides[key]
        elif env.get(evar):
            vals[key] = env[evar]
        elif key in file_vals and file_vals[key] not in (None, ""):
            vals[key] = file_vals[key]
        else:
            vals[key] = default
    # --- required settings -------------------------------------------------------------------------------
    for key, evar, _ in FIELDS:
        if require_remote and key in ("ssh_alias", "sdk_root") and not vals[key]:
            problems.append(f"{key}: not set (set {evar} or the JSON key {key!r})")
    # --- format checks ------------------------------------------------------------------------------------
    def check(key, rx, hint):
        v = vals.get(key)
        if v is not None and not (isinstance(v, str) and rx.match(v)):
            problems.append(f"{key}: invalid value {str(v)[:40]!r} ({hint})")
    check("ssh_alias", ALIAS_RE, "letters, digits, . _ @ -, 1-64 chars, must not start with '-'")
    check("sdk_root", SDK_RE, "absolute or ~ path, characters A-Za-z0-9_./~-")
    check("engines_dir", ENG_RE, "$HOME, ~ or absolute path, characters A-Za-z0-9_./-")
    check("java_home", JAVA_RE, "absolute path")
    check("device_serial", SERIAL_RE, "letters, digits, . _ : -, 1-64 chars")
    ports = []
    for key in ("appium_remote_port", "appium_local_port", "appium_system_port"):
        try:
            p = int(vals[key])
            if not 1024 <= p <= 65535:
                raise ValueError
            vals[key] = p
            ports.append(p)
        except (TypeError, ValueError):
            problems.append(f"{key}: must be an integer 1024-65535")
    if len(set(ports)) != len(ports):
        problems.append("appium ports must all be different")
    try:                                                           # runner backstop for the Appium daemon (not an exploration limit)
        dm = int(vals["appium_daemon_max_seconds"])
        if not 60 <= dm <= 86400:
            raise ValueError
        vals["appium_daemon_max_seconds"] = dm
    except (TypeError, ValueError):
        problems.append("appium_daemon_max_seconds: must be an integer 60-86400 (the runner accepts at most 86400)")
    # --- runs directory -------------------------------------------------------------------------------------
    base = cwd or os.getcwd()
    runs = vals.get("runs_dir") or os.path.join(base, "runs")
    runs = os.path.abspath(os.path.expanduser(runs))
    if _inside(runs, SKILL_DIR):
        problems.append(f"runs_dir {runs} is inside the skill directory; runtime output must stay outside the permanent skill")
    if os.path.exists(runs) and not os.path.isdir(runs):
        problems.append(f"runs_dir {runs} exists and is not a directory")
    vals["runs_dir"] = runs
    if problems:
        raise ConfigError(problems)
    return Config(vals)


def apply_env(cfg):
    """Export validated values for the promoted runner/adapter, which read these environment variables."""
    for key, evar, _ in FIELDS:
        v = cfg.get(key)
        if v is not None and key not in ("runs_dir",) and not key.startswith("appium_"):
            os.environ[evar] = str(v)
