#!/bin/bash
# test-only convenience: one agent act per call; the choice of every action is made by hand
V="$(cat /tmp/p7v.txt)"; . "$V/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
ame agent act "$@" | python3 "$V/live/show.py" | cut -c1-200 | head -${LINES_MAX:-14}
