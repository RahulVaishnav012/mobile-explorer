# Static analysis `statelab` (me.fixture.statelab 1.0 / 1)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (2f14c35fc7e1); signer 357cb47ab868 (verified).
- Signing: schemes verified v2, v3; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- none of the known formats (Flutter, React Native, Cordova, Unity, Xamarin) detected by file names or magic bytes (detection of formats not present in an APK is untested for that format)

## Manifest
- 1 components, 0 requested permissions, 0 meta-data entries, target SDK 29.
- Uses-library: 0; uses-feature: 0; further application flags: {"allowBackup": false}.
- Network-security reference: none_declared (resource None).
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"id": 9}; assets: 0; native libraries: 0.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 0, "string_values_total": 0}}); value types counted but not decoded: {"id": 9}; XML resources listed: 0.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 0 {}; version files not matched: 0.

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 0 (not APIs); exact path strings: 0 (host and role unknown); inferred endpoint patterns: 0; host-like candidates: 0; IP-like candidates: 0; declared hosts: 0; configuration keys (values never shown): 0.
- Entries by source class: {"exact_path_strings": {}, "exact_urls": {}, "heuristic_host_candidates": {}, "heuristic_ip_candidates": {}, "inferred_endpoint_patterns": {}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)

## DEX
- 1 of 1 DEX files analysed.
  - classes.dex: ok, 144 strings, independent check: ok

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
