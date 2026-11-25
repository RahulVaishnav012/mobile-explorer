# Static analysis `nia` (com.google.samples.apps.nowinandroid.demo.debug 0.1.2 / 8)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (5a3ac7e9f650); signer c09c11f02c3f (verified).
- Signing: schemes verified v2; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- none of the known formats (Flutter, React Native, Cordova, Unity, Xamarin) detected by file names or magic bytes (detection of formats not present in an APK is untested for that format)

## Manifest
- 32 components, 8 requested permissions, 24 meta-data entries, target SDK 36.
- Uses-library: 3; uses-feature: 0; further application flags: {"allowBackup": true, "appComponentFactory": "androidx.core.app.CoreComponentFactory", "debuggable": true, "extractNativeLibs": false, "supportsRtl": true}.
- Network-security reference: none_declared (resource None).
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"anim": 25, "animator": 6, "attr": 334, "bool": 6, "color": 108, "dimen": 129, "drawable": 144, "id": 244, "integer": 8, "interpolator": 7, "layout": 50, "mipmap": 2, "raw": 5, "string": 244, "style": 368, "xml": 2}; assets: 7; native libraries: 8.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 86, "string_values_total": 13900}}); value types counted but not decoded: {"anim": 25, "animator": 6, "attr": 334, "bool": 6, "color": 108, "dimen": 129, "drawable": 144, "id": 244, "integer": 8, "interpolator": 7, "layout": 50, "mipmap": 2, "style": 368}; XML resources listed: 2.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 25 {"corroborated": 12, "prefix_only": 13}; version files not matched: 52.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: corroborated (class_prefix, version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX Room: corroborated (class_prefix, version_file)
  - AndroidX WorkManager: corroborated (class_prefix, version_file)
  - AndroidX DataStore: corroborated (class_prefix, version_file, native_library)
  - AndroidX Compose UI: corroborated (class_prefix, version_file)
  - AndroidX Startup / ProfileInstaller: corroborated (class_prefix, version_file)
  - AndroidX Graphics Path: corroborated (class_prefix, version_file, native_library)
  - Kotlin standard library: prefix_only (class_prefix)
  - Kotlinx coroutines: prefix_only (class_prefix)
  - Kotlinx serialization / datetime: prefix_only (class_prefix)
  - OkHttp / Okio: prefix_only (class_prefix)
  - Retrofit: prefix_only (class_prefix)
  - Coil / Glide / Picasso: prefix_only (class_prefix)
  - Dagger / Hilt / javax.inject: corroborated (class_prefix, version_file)
  - Firebase Crashlytics: prefix_only (class_prefix)
  - Firebase Analytics / Google Analytics: corroborated (class_prefix, version_file)
  - Firebase Performance: prefix_only (class_prefix)
  - Firebase Installations / Sessions / Heartbeat: prefix_only (class_prefix)
  - Firebase Remote Config: prefix_only (class_prefix)
  - Firebase core / components: prefix_only (class_prefix)
  - Google Play services (gms, all components): corroborated (class_prefix, version_file)
  - Google Data Transport: prefix_only (class_prefix)
  - Protocol Buffers: prefix_only (class_prefix)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 228 (not APIs); exact path strings: 0 (host and role unknown); inferred endpoint patterns: 1; host-like candidates: 6; IP-like candidates: 2; declared hosts: 1; configuration keys (values never shown): 6.
- Entries by source class: {"exact_path_strings": {}, "exact_urls": {"asset": 171, "dex": 56, "native": 5}, "heuristic_host_candidates": {"dex": 7}, "heuristic_ip_candidates": {"dex": 2}, "inferred_endpoint_patterns": {"dex": 1}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)
  - exact URL strings found in dex: 55
    - https://firebasestorage.googleapis.com/v0/b/now-in-android.appspot.com/o/{token}.svg (x2)
    - https://firebase.google.com/support/privacy/init-options (x3)
    - https://android-developers.googleblog.com/{num}/{num}/new-android-basics-with-compose-course.html (x1)
    - https://firebasestorage.googleapis.com/v0/b/now-in-android.appspot.com/o/img%2Fic_topic_UI.svg (x1)
    - https://goo.gl/NAOOOI (x2)
    - https://www.nowinandroid.apps.samples.google.com/foryou/{linkedNewsResourceId (x1)
    - https://app-measurement.com/a (x1)
    - https://app-measurement.com/s (x1)
    - https://app-measurement.com/s/d (x1)
    - https://console.firebase.google.com (x1)
    - http://example.com (x1)
    - https://firebase-settings.crashlytics.com/spi/v2/platforms/android/gmp/%s/settings (x1)
  - exact URL strings found in native: 5
    - https://android.googlesource.com/toolchain/llvm-project (x4)
    - https://android.googlesource.com/toolchain/lld (x4)
    - https://android.googlesource.com/toolchain/clang (x4)
    - https://android.googlesource.com/toolchain/llvm (x4)
    - https://github.com/Kotlin/llvm-project (x4)
  - exact URL strings found in asset: 171
    - https://www.youtube.com/watch (x56)
    - https://medium.com/androiddevelopers/{token} (x42)
    - https://miro.medium.com/max/{num}/{token}.png (x28)
    - https://android-developers.googleblog.com/{num}/{num}/{token}.html (x25)
    - https://blogger.googleusercontent.com/img/a/{token} (x21)
    - https://firebasestorage.googleapis.com/v0/b/now-in-android.appspot.com/o/{token}.svg (x17)
    - https://blogger.googleusercontent.com/img/b/R29vZ2xl/{token}/{token}/{token} (x8)
    - https://adbackstage.libsyn.com/{token} (x6)
    - https://blogger.googleusercontent.com/img/b/R29vZ2xl/{token}/{token}/{token}.png (x4)
    - https://blogger.googleusercontent.com/img/b/R29vZ2xl/{token}/{token}/{token}.jpg (x4)
    - http://assets.libsyn.com/show/{num} (x3)
    - https://miro.medium.com/max/{num}/{token}.jpeg (x3)

## DEX
- 15 of 15 DEX files analysed.
  - classes.dex: ok, 108586 strings, independent check: ok
  - classes10.dex: ok, 1047 strings, independent check: ok
  - classes11.dex: ok, 7282 strings, independent check: ok
  - classes12.dex: ok, 123507 strings, independent check: ok
  - classes13.dex: ok, 78427 strings, independent check: ok
  - classes14.dex: ok, 54448 strings, independent check: ok
  - classes15.dex: ok, 21400 strings, independent check: ok
  - classes2.dex: ok, 11679 strings, independent check: ok
  - classes3.dex: ok, 2625 strings, independent check: ok
  - classes4.dex: ok, 42 strings, independent check: ok
  - classes5.dex: ok, 1270 strings, independent check: ok
  - classes6.dex: ok, 219 strings, independent check: ok
  - classes7.dex: ok, 1012 strings, independent check: ok
  - classes8.dex: ok, 243 strings, independent check: ok
  - classes9.dex: ok, 29 strings, independent check: ok

## Comparison with runtime evidence
- Identity: **verified_same_build** (the runtime inventory's APK sha256 equals the sha256 of a supplied APK file and the signers agree); overall: **comparable**; coverage: complete_as_supplied (as many files were analysed as the runtime record lists).
- static_only means the APK contains it and this runtime evidence does not show it; it does not mean unused. runtime_only means this runtime evidence shows it and the supplied APK files do not contain it; it does not mean absent from the app (other APKs, other apps, system components, run-time construction). A qualified comparison is only as good as its stated basis.
- Item states: {"runtime_only": 1, "static_and_runtime": 59, "static_only": 286}
  - components_vs_platform_inventory: 32 item(s). the platform inventory is derived from the installed base manifest; agreement is expected, differences point at splits or a different build
  - permissions_vs_platform_inventory: 8 item(s). 
  - version: 0 item(s). 
  - permissions_vs_permission_inventory: 8 item(s). permission inventory (me.permissions); it records the package name only, so the build comes from the identity above
  - activities_vs_exploration: 7 item(s). only the activities this exploration reached; not a coverage claim
  - runtime_network_not_attributed: 0 item(s). the capture proxy is device-wide: observations that ME's attribution evidence does not tie to the application are NOT runtime evidence about it and are not compared as runtime_only; `known_background` matches an external pattern file of well-known device, browser and platform hosts (a pattern, not proof)
    - attributed to the target: ['firebaseinstallations.googleapis.com']; by timing only: []; unattributed: ['firebase-settings.crashlytics.com']; known background (pattern): []
  - paths_vs_runtime_endpoints: 221 item(s). path-level correspondence only: a static path string carries no host or method; a match shows that the path text exists in the APK and was requested at runtime, not that this code made the request
  - hosts_vs_runtime_network: 45 item(s). a runtime host may belong to another app, the system or a component outside the supplied files (the capture proxy is device-wide); a static host may be unused, conditional or built from parts; exact URL strings are not APIs
  - library_storage_vs_runtime_storage: 25 item(s). a name match shows a storage artifact consistent with the library; not proof

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
- resource value types counted but not decoded: anim, animator, attr, bool, color, dimen, drawable, id, integer, interpolator, layout, mipmap, style; string values are decoded in every configuration
