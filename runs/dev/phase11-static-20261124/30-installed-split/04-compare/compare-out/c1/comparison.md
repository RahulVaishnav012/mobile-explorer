# Static analysis `installed-split` (com.example.android.dfn.dsl 1.0 / 1)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (9e61dd4b0a91), split_config.en.apk (3b8044440352), split_config.xxhdpi.apk (32bf20b5baec), split_included.apk (012791f5f342), split_included.config.xxhdpi.apk (145509752c17), split_ondemand.apk (ebbac6daf83e), split_ondemand.config.xxhdpi.apk (19ede6246c4b); signer 34cb01d6f631 (verified).
- Signing: schemes verified v1, v2, v3; signers [1].
- Coverage: base and splits as supplied; installed splits that were not supplied are not covered.
- Split set: consistent; modules {"base": 3, "included": 2, "ondemand": 2}
- Scan complete: True; problems: 0.

## Bundle and framework formats
- none of the known formats (Flutter, React Native, Cordova, Unity, Xamarin) detected by file names or magic bytes (detection of formats not present in an APK is untested for that format)

## Manifest
- 6 components, 1 requested permissions, 3 meta-data entries, target SDK 30.
- Uses-library: 0; uses-feature: 0; further application flags: {"allowBackup": true, "appComponentFactory": "androidx.core.app.CoreComponentFactory", "debuggable": true, "supportsRtl": true}.
- Network-security reference: none_declared (resource None).
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"anim": 25, "animator": 6, "attr": 494, "bool": 2, "color": 90, "dimen": 121, "drawable": 121, "id": 282, "integer": 5, "interpolator": 7, "layout": 46, "mipmap": 2, "navigation": 1, "raw": 1, "string": 79, "style": 354, "xml": 1}; assets: 1; native libraries: 0.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 1, "string_values_total": 41}, "split_config.en.apk": {"configs_with_string_values": 5, "string_values_total": 175}, "split_config.xxhdpi.apk": {"configs_with_string_values": 0, "string_values_total": 0}, "split_included.apk": {"configs_with_string_values": 1, "string_values_total": 1}, "split_included.config.xxhdpi.apk": {"configs_with_string_values": 0, "string_values_total": 0}, "split_ondemand.apk": {"configs_with_string_values": 1, "string_values_total": 2}, "split_ondemand.config.xxhdpi.apk": {"configs_with_string_values": 0, "string_values_total": 0}}); value types counted but not decoded: {"anim": 25, "animator": 6, "attr": 494, "bool": 2, "color": 90, "dimen": 121, "drawable": 121, "id": 282, "integer": 5, "interpolator": 7, "layout": 46, "mipmap": 2, "navigation": 1, "style": 354}; XML resources listed: 1.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 7 {"corroborated": 4, "prefix_only": 3}; version files not matched: 15.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: corroborated (class_prefix, version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX Navigation: corroborated (class_prefix, version_file)
  - Kotlin standard library: prefix_only (class_prefix)
  - Kotlinx coroutines: prefix_only (class_prefix)
  - Google Play Core / Review / Install referrer: prefix_only (class_prefix)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 0 (not APIs); exact path strings: 0 (host and role unknown); inferred endpoint patterns: 0; host-like candidates: 0; IP-like candidates: 0; declared hosts: 0; configuration keys (values never shown): 0.
- Entries by source class: {"exact_path_strings": {}, "exact_urls": {}, "heuristic_host_candidates": {}, "heuristic_ip_candidates": {}, "inferred_endpoint_patterns": {}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)

## DEX
- 8 of 8 DEX files analysed.
  - classes.dex: ok, 48673 strings, independent check: ok
  - classes2.dex: ok, 2981 strings, independent check: ok
  - classes3.dex: ok, 54 strings, independent check: ok
  - classes4.dex: ok, 206 strings, independent check: ok
  - classes.dex: ok, 32 strings, independent check: ok
  - classes2.dex: ok, 26 strings, independent check: ok
  - classes.dex: ok, 37 strings, independent check: ok
  - classes2.dex: ok, 26 strings, independent check: ok

## Comparison with runtime evidence
- Identity: **verified_same_build** (the runtime inventory's APK sha256 equals the sha256 of a supplied APK file and the signers agree); overall: **comparable**; coverage: complete_as_supplied (as many files were analysed as the runtime record lists).
- static_only means the APK contains it and this runtime evidence does not show it; it does not mean unused. runtime_only means this runtime evidence shows it and the supplied APK files do not contain it; it does not mean absent from the app (other APKs, other apps, system components, run-time construction). A qualified comparison is only as good as its stated basis.
- Item states: {"static_and_runtime": 7}
  - components_vs_platform_inventory: 6 item(s). the platform inventory is derived from the installed base manifest; agreement is expected, differences point at splits or a different build
  - permissions_vs_platform_inventory: 1 item(s). 
  - version: 0 item(s). 

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
- resource value types counted but not decoded: anim, animator, attr, bool, color, dimen, drawable, id, integer, interpolator, layout, mipmap, navigation, style; string values are decoded in every configuration
