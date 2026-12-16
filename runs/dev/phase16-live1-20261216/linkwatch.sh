#!/bin/bash
# read-only link probe: 10 pings; prints loss and avg rtt
ping -c 10 -i 0.3 -W 2 192.168.4.136 2>&1 | grep -E "packet loss|rtt" | tr '\n' ' '; echo
