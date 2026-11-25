#!/bin/bash
V="/home/kali/Desktop/Mobile Exploration/runs/dev/phase7-wdio-switch-20261105"; . "$V/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
ame agent act "$@" | python3 "$V/live/show.py" | cut -c1-210 | head -${LINES_MAX:-16}
