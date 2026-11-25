# Phase 11 proposal: Static APK Analysis (APPROVED 2026-11-24 with scope notes; implemented, see `setup/PHASE11_SCOPE.md`; the text below is the proposal as presented)

Written 2026-11-24 after Phase 10 closed (DEC-114). Nothing here is implemented. WTCrew (`com.crewhubapp`) stays excluded from all testing, including static analysis of its APK, unless the owner says otherwise.

## 1. The exact original roadmap (tracker, "PHASE 11 — Static APK Analysis")
Objective: Static metadata correlated with runtime discovery. Scope: Package/version; manifest; permissions/components/intent filters; resources/assets; libraries/dependencies; config and endpoint references; static-vs-runtime comparison; source reference per observation. Dependencies: Accessible APK and static-analysis tooling (to be selected). Tasks: as scope. Acceptance: Static inventory generated and correlated with runtime findings where applicable. Validation: Compare manifest inventory with Phase 6 runtime inventory. Evidence: `static-analysis/`. Item 13: select tooling when reached.

## 2. The objective in simple words
Open the app's installation file (the APK) without running it, list what it declares and contains (identity, permissions, screens and services, bundled files, libraries, web addresses and settings it mentions), record exactly where in the file each fact came from, and set that list beside what ME already saw while the app ran. The result shows what matches, what appears only in the file and what appears only at runtime. It never claims more than a file can show: something present in the APK is not proof it is used, and something absent may be hidden.

## 3. Requirement to implementation mapping
| Roadmap item | Implementation | Reuse |
|---|---|---|
| Package and version | identity, versions, SDK levels, signer, zip integrity, per-file hashes of the APK set | `apk-info` / `apkset` helper (aapt2 badging, apksigner) |
| Manifest, permissions, components, intent filters | full declared structure with `exported` and its basis, entry points | `me_platform.parse_xmltree` and `parse_manifest` (already built for Phase 6) |
| Resources and assets | zip inventory by class (resources, assets, raw, native libs, dex, META-INF), counts and sizes; `resources.arsc` strings via aapt2; `res/xml` network-security configuration parsed | aapt2 `dump`; Python `zipfile` |
| Libraries and dependencies | native libraries (name, ABI), version files and build metadata inside the APK (`META-INF/*.version`, Kotlin and Gradle metadata), dex package groups mapped to library names by an external, generic signature file | new `me_static.py`; the external-policy pattern from Phase 10 |
| Config and endpoint references | URLs, hosts and IPs found in manifest meta-data, resources, assets, the network-security config and the dex string table (pure-Python DEX reader); key and token NAMES with values masked; deep-link hosts from intent filters | `me_redact` token shapes; Phase 9 `export-metadata` path and name sanitizers |
| Static-vs-runtime comparison | states per item: `static_and_runtime`, `static_only`, `runtime_only`, `not_comparable`; compared with the Phase 6 platform inventory (components, permissions, version), Phase 7 permission inventory, Phase 9 network record (hosts, endpoints), Phase 10 storage snapshots (library storage names) and exploration runs (activities) | `me_platform.correlate` pattern; existing record schemas |
| Source reference per observation | every observation carries `{apk, entry, kind, locator}` (for example `classes2.dex` string index, a manifest element path, `res/xml/...`, a zip entry name) that resolves back into the APK | new |
| Evidence in `static-analysis/` | `inventory.json`, `references.json`, `libraries.json`, `comparison.json`, `report.md` in a sealed run | run seal, `verify-run`, the read-only operation pattern of `storage-snapshot` |

## 4. Existing components that can be reused
`apk-info --from-installed` (non-root copy of the installed APK set to a run-owned host directory) and `apkset`; `me_platform` manifest parser and correlation; the Phase 6, 7, 9 and 10 records; `me_redact`; `RunDir` and the sealed-run integrity check; the lifecycle read-only operation plumbing; the external-policy-file pattern (`storage-change-classes.generic.json`); the offline test harness and `run_offline.py` registry; aapt2, apksigner, dexdump, apkanalyzer, apktool, baksmali, zipinfo and strings are installed on the execution host (jadx and androguard are not).

## 5. Proposed new or changed files
New: `mobile-explorer/scripts/me_static.py` (APK-set reader, zip classes, resources, DEX string and class reader, library detection, reference extraction and masking, source references, comparison, report, validation); `mobile-explorer/reference/static-analysis.md` (about 40 lines, loaded only for this task); `setup/policies/static-library-signatures.generic.json` (generic package-prefix to library map; no application name); `setup/PHASE11_SCOPE.md` (traceability); `tests/phase11/test_static_offline.py` (plus its entry in `tests/run_offline.py`).
Changed: `me.py` (a read-only `static-analyze` operation on a run-owned APK directory, and offline `static compare|report|validate`); `me_lifecycle.py` (register the read-only operation); `SKILL.md` (one row, merged with an existing row so it stays at 100 lines); `reference/INDEX.md`; the tracker, decision and implementation records. No change to `me_platform.py` is planned.
Run layout: `<run>/static-analysis/{inventory.json, references.json, libraries.json, comparison.json, report.md}`.

## 6. Access requirements and limitations
Access: only an APK (or a base plus split set) on the execution host: an owner-supplied file, or the existing non-root copy from an installed app (`pm path` plus `adb pull`; works for debuggable and production apps; no root, no run-as, no device state change). Host tools aapt2 and apksigner (present); dexdump and apkanalyzer optional for cross-checks. The analysis itself is offline. The comparison needs existing runtime records, otherwise items are `not_comparable`.
Limitations (stated in every output): static presence is not runtime use, and nothing is called unused or dead code; obfuscation and shrinking hide names; dynamic code loading, reflection, runtime-built strings, encrypted or packed assets, native code and Hermes or Flutter bundles are only string-scanned and labelled low confidence; the manifest is the merged one; resources are as aapt2 exposes them; no decompilation; library identification (prefix map, version files) is evidence, not proof; extracted strings can include secrets, so values are masked (names and shapes only), hosts and paths are kept and treated as potentially sensitive, and nothing is claimed safe to share; a pinning hint from a network-security config is a hint, not proof of pinning.

## 7. Focused validation plan (no historical suites repeated, no device change)
1. Offline unit tests: synthetic zips for classification, version files and assets; a small synthetic DEX built in the test; parity of the manifest result with the existing Phase 6 parser; masking; every source reference resolves; comparison states; independence (no application names or paths in reusable code); skill size.
2. Ground truth on our own fixtures (built from known source, no device): the network fixture's APK and source give the expected permissions, components and endpoint strings; compare static endpoints with the known Gate C2 and Gate H runtime flows; the DEX reader is checked against `dexdump` output.
3. The roadmap validation on the default target: pull the installed demo APK (existing read-only copy), build the static inventory, compare its manifest part with the Phase 6 platform inventory, the permissions with the Phase 7 inventory, the hosts with the Phase 9 runtime hosts and the library components with the Phase 10 storage names; report agreements and differences, stating predictions first.
4. Focused suites only: the new `static` suite, `skill`, `workflow` (reference independence) and `lifecycle` (operation registration).
5. Not covered: WTCrew; other production apps; packers and encrypted bundles; split features beyond the supplied files.

## 8. Decisions needed from the owner
1. Tooling: aapt2 plus a pure-Python DEX reader (no decompiler; apktool, baksmali and jadx not required). Alternative: add apktool for fuller resource decoding at the cost of speed and output size.
2. The external generic library-signature file (no application names), maintained like the Phase 10 change-class policy.
3. Confirm WTCrew's APK is excluded from static analysis as well.
4. Validation targets: our fixtures (ground truth) and the demo build, as in section 7.
5. String handling: names and shapes only, values masked, an optional protected dump only if you ask for it.
6. Staging: Gate 1 APK reader, manifest and resources (offline); Gate 2 DEX strings, libraries and references; Gate 3 comparison and validation on fixtures and the demo build; Gate 4 acceptance review.
