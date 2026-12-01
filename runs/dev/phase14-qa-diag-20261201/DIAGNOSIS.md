# Now in Android process diagnostic (read-only, 2026-12-01 14:40 device time, emulator-5556 = AVD ME_Android14_API34)
Raw output: `diag-raw.txt` (read-only `ps`, `dumpsys package`, `dumpsys activity processes`, events and main logcat with `-d`; nothing launched, stopped, killed or cleared; no app data read).

## Observed facts
1. Process 10234 `com.google.samples.apps.nowinandroid.demo.debug` still exists: owner u0_a194 = uid 10194 = the package uid (package record userId 10194), parent pid 415 (not otherwise identified in the output), elapsed 02:23:00, state cached/empty, frozen, not in front.
2. Package state: `stopped=false`, version 0.1.2 (8), last update 2026-11-17 15:55:29 (unchanged).
3. Events buffer (device clock, epoch): 1796107479.624 `am_proc_start` pid 8663 reason `next-top-activity` (ME's launch); 1796107646.547 `am_kill` pid 8663 "stop <pkg> due to from pid 10230" (the force-stop command); 1796107646.622 `am_proc_start` pid 10234 reason `service`, component `com.google.android.datatransport.runtime.scheduling.jobscheduling.JobInfoSchedulerService`, 75 ms after the kill; 1796107646.759 `am_proc_bound` pid 10234. These are the only entries for the package in the retained buffer.
4. The 8663 -> 10234 sequence matches the stop run (pids before [8663], after [10234]); the launch-to-kill interval (166.9 s) matches the host record of the launch and stop (device and host clocks differ by about 15 minutes).
5. The process-start and process-death reason for pid 10234 after the first 75 ms is not in the evidence; the main log buffer holds only the last seconds (it starts at 1796116226), so no ActivityManager "Start proc" text survives.
6. This diagnostic started nothing: process 10234 is the same process that was observed at 01:32:24 and 01:32:31 by the snapshot and platform runs.

## Possible explanations (not established)
- A pending scheduled job of the application's own telemetry library (the Google DataTransport upload job service) was run by the system job scheduler right after the force-stop; this is what the `service` start reason and component suggest.
- Whether that job existed before the stop, was re-scheduled by the dying process, or was triggered by a system event is not shown.
- Nothing in the retained evidence shows ME starting or activating the app after the force-stop (the stop run's steps are state reads and root probes; the agent session had ended).

## What is resolved and what is not
Resolved: the remaining process is owned by the target uid; it started 75 ms after the force-stop as a service start of a job-scheduler service of the app; the stopped flag was cleared by that start; the stop verifier's failure reflects a real process, not an unrelated name match.
Not resolved: why that job ran, and whether it is a regular behaviour of this app after every force-stop (one observation only). The historical cause is not claimed resolved.
