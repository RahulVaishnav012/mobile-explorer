#!/usr/bin/env python3
"""Generate the SYNTHETIC account values for the AuthLab fixture, locally, into a private env file (mode 600) OUTSIDE the repository and runs.
Prints only the file path and the variable NAMES, never a value. The reset code uses the fixture's documented formula."""
import hashlib, os, secrets, stat, sys
path = sys.argv[1]
email = f"tester.{secrets.token_hex(4)}@example.invalid"
vals = {"ME_FIX_EMAIL": email, "ME_FIX_PW": "Fx-" + secrets.token_urlsafe(12), "ME_FIX_PW2": "Fx-" + secrets.token_urlsafe(12), "ME_FIX_PW_WRONG": "Fx-" + secrets.token_urlsafe(12),
        "ME_FIX_RESET_CODE": hashlib.sha256(("authlab-reset:" + email.lower()).encode()).hexdigest()[:8]}
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as fh:
    for k, v in vals.items():
        fh.write(f"export {k}='{v}'\n")
print(path, sorted(vals), oct(stat.S_IMODE(os.stat(path).st_mode)))
