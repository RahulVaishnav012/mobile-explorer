# Readiness assessment (owner-authorized 2026-12-16; read-only; two rounds, no automatic repeat)

Round 1: started 2026-12-16T07:22:50-0500  finished 2026-12-16T07:23:06-0500
  ping x20: loss 0.0%  rtt ms p50 1066.0  p95 2661.0  max 2661.0  -> NOT healthy (rule: 0% loss and p95 < 300 ms)
  ssh true x5: seconds [0.55, 0.71, 0.42, 0.31, 0.32] rc [0, 0, 0, 0, 0] -> ok
  adb get-state: rc 0 0.35 s -> ok; status: rc 0 2.98 s -> ok
  round healthy: False
Round 2: started 2026-12-16T07:28:42-0500  finished 2026-12-16T07:28:57-0500
  ping x20: loss 0.0%  rtt ms p50 25.0  p95 73.9  max 73.9  -> ok
  ssh true x5: seconds [0.43, 0.37, 0.34, 0.37, 0.34] rc [0, 0, 0, 0, 0] -> ok
  adb get-state: rc 0 0.44 s -> ok; status: rc 0 3.5 s -> ok
  round healthy: True

Result: not_ready (rule: both rounds healthy). Round 1 was not healthy on ping latency; round 2 was healthy.
Round 2 started about 5 min 52 s after round 1 started (07:22:50 and 07:28:42; round 1 itself took under a minute).
These are measurements of the link at those minutes. They are not a cause of the earlier Connection reset, and a healthy round does not predict the next batch.
No launch, stop, signal, tunnel change, network change, install or app interaction was performed; no lock was taken. (`status` is the existing read-only command and created its own run directories under runs/.)
