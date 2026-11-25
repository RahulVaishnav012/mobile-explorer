# Storage change attribution

**Privacy:** Structural evidence: no application values (no preference or DataStore values, no database rows are retained). Database schemas are read from protected temporary COPIES of the database files on the execution host (owner-only directory, removed afterwards; mode and removal are recorded per database); during that step rows and values exist in those copies and in memory only to derive counts, types and keyed digests. Paths, file names, preference keys, table and column names can themselves be sensitive; review before sharing outside the owner's team. Digests are keyed (HMAC under a series key kept on the execution host).

No unit is attributed to the action by timing alone. `moderate` means: absent from an idle control window, changed by the action window, changed again by the reverse window and back at its pre-action value. Even `moderate` is consistent with the action, not proven. `low` is timing with at most a partial reversal; `none` is background or volatile. One control window is a sample of background drift, not a bound on it.

- Windows: control: B0-before-idle->B1-before-following; action: B1-before-following->B2-after-follow-confirmed; reverse: B2-after-follow-confirmed->B3-after-unfollow-confirmed; net: B1-before-following->B3-after-unfollow-confirmed
- Units changed in the action window: 7 (by confidence: {"moderate": 1, "none": 6}); control-window units 0; reverse-window units 6; net units 9

- [none] file `files/datastore` (mtime), directory_metadata: directory_metadata: a class that changes with background activity or on any run
- [moderate] file `files/datastore/user_preferences.pb` (content_or_metadata), app_state_candidate: not changed in the idle control window; changed by the action window; changed again by the reverse window; back at its pre-action value over both. Consistent with the action, not proven
- [none] file `files/datastore/user_preferences.pb` (mtime), timestamp_only: timestamp_only: a class that changes with background activity or on any run
- [none] file `shared_prefs` (mtime), directory_metadata: directory_metadata: a class that changes with background activity or on any run
- [none] file `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` (content_or_metadata), background_telemetry: background_telemetry: a class that changes with background activity or on any run
- [none] file `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` (mtime), background_telemetry: background_telemetry: a class that changes with background activity or on any run
- [none] pref `shared_prefs/FirebaseHeartBeatW0RFRkFVTFRd+WW91cjpBcHA6SWQ.xml` (fire-global), background_telemetry: background_telemetry: a class that changes with background activity or on any run
