# Static analysis `netlab` (me.fixture.netlab 1.0 / 1)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (03d1ed0193e8); signer fd2be74a33dc (verified).
- Signing: schemes verified v2, v3; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- none of the known formats (Flutter, React Native, Cordova, Unity, Xamarin) detected by file names or magic bytes (detection of formats not present in an APK is untested for that format)

## Manifest
- 1 components, 1 requested permissions, 0 meta-data entries, target SDK 29.
- Uses-library: 0; uses-feature: 0; further application flags: {"allowBackup": false, "networkSecurityConfig": "@0x7f010000"}.
- Network-security reference: resolved_and_decoded (resource xml/network_security_config).
- Network-security configuration: 1 file(s). Domains declared: 2; pin sets: 0; base cleartext permitted: False.

## Resources and assets
- Resource entries by type: {"xml": 1}; assets: 0; native libraries: 0.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 0, "string_values_total": 0}}); value types counted but not decoded: {}; XML resources listed: 1.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 0 {}; version files not matched: 0.

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 3 (not APIs); exact path strings: 7 (host and role unknown); inferred endpoint patterns: 0; host-like candidates: 0; IP-like candidates: 0; declared hosts: 2; configuration keys (values never shown): 0.
- Entries by source class: {"exact_path_strings": {"dex": 7}, "exact_urls": {"dex": 3}, "heuristic_host_candidates": {}, "heuristic_ip_candidates": {}, "inferred_endpoint_patterns": {}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)
  - exact URL strings found in dex: 3
    - http://127.0.0.1 (x1)
    - http://netlab.test (x1)
    - https://netlab.test (x1)

## DEX
- 1 of 1 DEX files analysed.
  - classes.dex: ok, 177 strings, independent check: ok

## Comparison with runtime evidence
- Identity: **qualified_package_name_only** (only the package name is recorded on the runtime side; the build is not identified); overall: **qualified**; coverage: unknown (the runtime record does not list the installed APK paths).
- static_only means the APK contains it and this runtime evidence does not show it; it does not mean unused. runtime_only means this runtime evidence shows it and the supplied APK files do not contain it; it does not mean absent from the app (other APKs, other apps, system components, run-time construction). A qualified comparison is only as good as its stated basis.
- Item states: {"static_and_runtime": 3, "static_only": 5}
  - activities_vs_exploration: 1 item(s). only the activities this exploration reached; not a coverage claim
  - runtime_network_not_attributed: 0 item(s). the capture proxy is device-wide: observations that ME's attribution evidence does not tie to the application are NOT runtime evidence about it and are not compared as runtime_only; `known_background` matches an external pattern file of well-known device, browser and platform hosts (a pattern, not proof)
    - attributed to the target: ['netlab.test']; by timing only: []; unattributed: []; known background (pattern): ['clientservices.googleapis.com']
  - paths_vs_runtime_endpoints: 5 item(s). path-level correspondence only: a static path string carries no host or method; a match shows that the path text exists in the APK and was requested at runtime, not that this code made the request
  - hosts_vs_runtime_network: 2 item(s). a runtime host may belong to another app, the system or a component outside the supplied files (the capture proxy is device-wide); a static host may be unused, conditional or built from parts; exact URL strings are not APIs

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
