#!/bin/bash
# test-only convenience: run one agent act and print a compact result (the choice of every action is made by hand, one call per decision)
. "$(cat /tmp/p4c.txt)/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
ame agent act "$@" | python3 "$(cat /tmp/p4c.txt)/show.py" | cut -c1-200 | head -${LINES_MAX:-14}
