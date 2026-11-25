# Static APK analysis (Phase 11)

What an APK (or a base plus split set) declares and contains, read WITHOUT running the app, and how that compares with what ME saw at runtime. Package names and paths of any application are arguments; nothing is built in. Read-only: the APK files are never modified.

## Commands
- `static-analyze --package P --apk-set HOSTDIR [--label L] [--signatures FILE] [--no-cross-check]` (read-only lifecycle operation on a run-owned host directory, for example the one `apk-info --from-installed` made; tools run on the execution host). Writes `static-analysis/` (inventory.json, report.md, summary.json) in a sealed run.
- `static analyze --apk-dir LOCALDIR --out NEWDIR [--signatures FILE]` (offline: the same scanner on a local directory with the installed tools). `static validate --inventory F [--comparison C]`, `static report --inventory F [--comparison C] [--out D]`, `static refs-check --inventory F --apk-dir D [--sample N | --all]` (looks source references up again; reports total, checked, resolved, unresolved, not checked; unchecked references are NOT verified), `static compare --inventory F [--platform P] [--permissions P] [--network N] [--storage S] [--exploration RUN] [--runtime-package PKG] [--background-policy FILE] [--out D]`.
- Library signatures: an external generic file (`setup/policies/static-library-signatures.generic.json`); the code holds no library or application names.

## Tools (installed ones only)
aapt2 (badge, manifest tree, resource table, `res/xml`), baksmali (`list strings`, `list classes`: the DEX string table and defined classes), dexdump `-s` as an INDEPENDENT cross-check of that string table (counts and every printable string must agree), apksigner (signer), strings (native libraries), Python zipfile. apktool is not used: aapt2 already decodes the manifest, resources and binary XML. No custom DEX parser; a DEX that baksmali cannot read is reported as `malformed` or `unreadable` with a reason.

## What is recorded, with a source reference each
Identity and hashes per file; manifest permissions, components, intent filters, meta-data (shapes only), network-security configuration (cleartext flags, domains, whether pin sets exist; pin values never output); resource counts and configuration keys (name, value SHAPE and length, never the value); assets; native libraries; version files; defined class groups; and references found in DEX, native and text-asset strings. Each observation carries `{apk, kind, entry, locator, digest}`: the digest is of the observed text, the locator an index, line or offset (never the text), and `refs-check` re-reads it.

## Evidence classes (never an API claim)
`exact_urls`: complete URL strings (scheme, host, port, sanitized path, query NAMES; query values, user information and fragments are dropped). `exact_path_strings`: path-like strings, host and role unknown (OS paths excluded). `inferred_endpoint_patterns`: shapes with placeholders or a version segment, low confidence. `heuristic_host_candidates` and `heuristic_ip_candidates`: may be class names or version numbers. `declared_hosts`: intent-filter and network-security-config hosts. Well-known namespace URLs are counted, not listed.
Libraries: `corroborated` (two kinds of evidence agree), `version_file_only`, `native_library_only`, `prefix_only` (a candidate). None is a verified dependency list.

## Comparison and identity
`compare` first establishes that static and runtime refer to the same build: `verified_same_build` (the runtime inventory's APK sha256 equals a supplied file's), `qualified_same_version_and_signer`, `qualified_same_version_only`, `qualified_package_name_only`, or `different_build`, `package_mismatch`, `unknown` (then `not_comparable`, no item states). Split coverage is reported: if the installed application lists more APK paths than were supplied, the comparison is qualified and says what is not covered. Item states: `static_and_runtime`, `static_only`, `runtime_only`, `not_comparable`. `static_only` never means unused; `runtime_only` never means absent from the app.

## Resources, bundles, assets (added in the expanded run)
String values are read in every resource configuration (field `config`); XML resources are found through the resource table (shortened paths work). Plurals, arrays, styles and other value types are counted, not decoded. Raw resources and assets are scanned (text up to 20 MB; non-media binaries string-scanned; media skipped and reported). `bundles` names detected Flutter, React Native (Hermes or JavaScript), Cordova, Unity and Xamarin content with the supported extraction stated: Flutter and Hermes content is only string-scanned. A format that was not detected is not claimed as tested. Network observations are compared only when attributed to the target; `--background-policy` (generic host patterns file) separates known device and browser traffic.

## Limits
Obfuscation hides names; reflection, dynamic loading, run-time strings, packed assets, native code and Hermes or Flutter bundles are string-scanned only; the manifest is the one in the supplied files; no decompilation; hosts, paths and names can be sensitive and the output is not claimed safe to share.
