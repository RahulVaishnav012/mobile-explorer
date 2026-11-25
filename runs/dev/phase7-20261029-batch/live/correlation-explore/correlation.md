# Platform correlation: com.wdiodemoapp

Run: me-20261103T045003-1de7e58e. Declared source: manifest:fe1d605ce099c73d93f33e5cbcb0df0bea437ce57aaaaf156b3b0fa1ca54931d. Observed source: runs/me-20261103T045003-1de7e58e/states/*.json.

Declared means the manifest of the installed APK lists the activity. Observed means a recorded state names it. Reachability was not tested: an activity not observed may still be reachable, and one observed was reached only by this run's actions.

Declared activities 3, observed 1, declared and observed 1, discrepancies 2.

| Activity | Exported | Entry point | Observed in |
|---|---|---|---|
| com.google.android.gms.common.api.GoogleApiActivity | False (explicit) |  | not observed |
| com.google.mlkit.vision.codescanner.internal.GmsBarcodeScanningDelegateActivity | False (explicit) |  | not observed |
| com.wdiodemoapp.MainActivity | True (explicit) | launcher | S0001, S0002, S0003, S0004, S0005, S0006 |

## Discrepancies

- declared_not_observed: com.google.android.gms.common.api.GoogleApiActivity. declared in the manifest, no recorded state names it (not evidence that it is unreachable)
- declared_not_observed: com.google.mlkit.vision.codescanner.internal.GmsBarcodeScanningDelegateActivity. declared in the manifest, no recorded state names it (not evidence that it is unreachable)

## Limitations

- every recorded screen belongs to one activity (a single-activity app): activities cannot tell its screens apart
