# Intermediate storage observation while an agent session owns the device lock (proposal, NOT implemented)

Findings from code inspection (no device operation):
1. `storage-snapshot` is a READ-ONLY lifecycle operation (`LIFECYCLE_RO`): it runs with `locked=False`, takes no device lock and is not a session. A separate invocation is therefore technically possible while an agent session holds the lock. I earlier described the missing mid-run snapshot as lock-bound; that was imprecise. What is missing is coordination, not permission.
2. The uncoordinated route is still not recommended: the snapshot is a separate run with its own timing, not recorded in the session, not tied to action ids, and it runs root shell commands over the same flaky host link while the session's engine is active. It would also read as a "competing" operation.

Smallest dependency change (proposed): a new read-only session command `agent snapshot`, handled INSIDE the owning session service:
- runs the existing read-only storage collection through the session's own scope and lock (no second lock, no second run), only between actions (the service handles one request at a time);
- writes `storage/snapshot-mid-N.json` inside the session run and an `actions`-independent record `agent/observations.jsonl` with the ids of the last action and the next action (so the snapshot is bracketed by action ids), the elapsed time and the same sealing as other session files;
- is refused when the session has no package binding, when the device is not the session's device, or when root is unavailable (reported, not guessed);
- performs no device change (read-only root `ls`/`cat` of the application's own data, same code as `storage-snapshot`); it does not count as an action and cannot be used to type, tap or restart.
Offline validation: simulated engine tests (refusals, bracket ids, no device mutation, privacy of snapshot key names as in the existing collector). Live validation: one check later, only with your authorization of a specific session.
Alternative without code: a documented handover (stop the session, snapshot, start a new session that resumes the memory). It splits the recording into two runs, so the action ids and the bracket would not be shared; not recommended for registration-style recordings.
No registration, account change, reset or storage-changing action is part of this proposal.
