# Next normal emulator startup: verification checklist

Status: **OBSERVED 2026-11-23** on two cold boots (see `runs/dev/phase9-network-20261117/GATE_J_RESULTS.md`): one controlled by ME with a headless start, one by the owner's normal run. The checklist stays as the routine check for any later startup. (Original status line: PENDING until observed at a normal startup.) Nothing here is a reason to restart the emulator. The first observation found and fixed a timing race (the script checked the device route before the device network was up); see GATE_J_RESULTS.md section 2.

## Start
Run `~/start_me_emulator.sh` on the execution host as usual (no environment flags).

## Expect on the screen
1. Step 4: `root: ok (uid=0(root) via 'su -c id')`. If it says denied, unavailable, timeout or unexpected, the specific warning names the next step (allow Shell in the Magisk app is the owner's action; the script never changes it).
2. Step 6: `manual-listener: RESULT: ready pid=<pid> bind=127.0.0.1:8080`, then `Device proxy set to 10.0.2.2:8080 (reachable from the device)` or `already 10.0.2.2:8080`.
3. No `WARNING:` line, and the script exit status is 0.

## Then check (read-only, about one minute)
| Check | Command (on the execution host) | Expected |
|---|---|---|
| Listener owned, loopback only, right CA | `~/me-manual-listener/manual_listener.sh status` | `RESULT: ready`, CA matches the expected identity (63:06:A0:76...19:66:5C) |
| Port holder | `ss -ltnp \| grep ':8080 '` | one `mitmdump`, `127.0.0.1:8080` |
| Device proxy | `adb -s emulator-5556 shell settings get global http_proxy` | `10.0.2.2:8080` (never the old LAN address) |
| No stray route | `adb -s emulator-5556 reverse --list` | empty (unless an ME session is running) |
| One emulator | `ps -C qemu-system-x86_64 -o pid=` | one pid |
| Certificate visible after a cold start | `adb -s emulator-5556 shell "su -c 'ls /apex/com.android.conscrypt/cacerts \| grep -c c8750f0d'"` | `1` |
| Device reaches the listener | `adb -s emulator-5556 shell 'toybox nc -w 4 10.0.2.2 8080 </dev/null; echo rc=$?'` | `rc=0` |

## Record the result
Add one line to `runs/dev/phase9-network-20261117/GATE_I_RESULTS.md` section "Startup verification" (date, which checks passed, anything unexpected) and change `PENDING` above to `OBSERVED <date>`. If a check fails, do not change anything first: report it. Stop the managed listener with `~/me-manual-listener/manual_listener.sh stop`; the previous script and configuration are in `~/.me-emulator/backups/`.
