#!/bin/bash
# test-only convenience: one agent act per call; the choice of every action is made by hand. Secrets are loaded from a private file outside the repository (never printed).
V="/home/kali/Desktop/Mobile Exploration/runs/dev/phase8-validation-20261113"; . "$V/env.sh"; . "/home/kali/.me-private/authlab-env-20261113.sh"; cd "/home/kali/Desktop/Mobile Exploration"
ame agent act "$@" | python3 "$V/live/show.py" | cut -c1-230 | head -${LINES_MAX:-18}
