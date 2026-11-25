#!/bin/bash
# Creates a SELF-SIGNED SERVER certificate for the fixture's HTTPS endpoint (CN and SAN 10.0.2.2), 30 days. It is NOT a CA, is not installed on any device and is only used by fixture_server.py;
# the capture proxy is told to trust it for upstream verification. Run only in Gate C. Usage: make-server-cert.sh OUTDIR
set -euo pipefail
OUT="${1:?output directory}"; mkdir -p "$OUT"; chmod 700 "$OUT"
openssl req -x509 -newkey rsa:2048 -nodes -keyout "$OUT/server-key.pem" -out "$OUT/server-cert.pem" -days 30 -subj "/CN=netlab.test/O=NetLab fixture server" -addext "subjectAltName=DNS:netlab.test,IP:127.0.0.1" 2>/dev/null
chmod 600 "$OUT/server-key.pem"; openssl x509 -in "$OUT/server-cert.pem" -noout -fingerprint -sha256
