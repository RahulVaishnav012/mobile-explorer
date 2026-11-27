# Static analysis `wdio-installed-final2` (com.wdiodemoapp 2.2.0 / 21)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (fe1d605ce099); signer fac61745dc09 (verified).
- Signing: schemes verified v2; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- **react_native_hermes** (file names and magic bytes): the bundle is identified by its magic bytes and its header is read (bytecode version, counts); its content is string-scanned only (printable runs); Hermes bytecode is NOT decoded, disassembled or decompiled; the string storage is one packed blob without string boundaries, so a URL, host or path taken from it can run into the neighbouring string and a string is never extracted as a unit, so strings stored in a form the printable scan does not see (for example UTF-16) and all code are not extracted.
  - Hermes header: {"bytecode_version": 96, "decoded": "header only: no function, instruction or string-table decoding", "entry_size": 3407676, "file_length_declared": 3407676, "function_count": 18836, "identifier_count": 26166, "overflow_string_count": 337, "status": "ok", "string_count": 34035, "string_storage_bytes": 701454}
  - engine files: {"lib/arm64-v8a/libhermestooling.so": "ok", "lib/arm64-v8a/libhermesvm.so": "ok", "lib/armeabi-v7a/libhermestooling.so": "ok", "lib/armeabi-v7a/libhermesvm.so": "ok", "lib/x86/libhermestooling.so": "ok", "lib/x86/libhermesvm.so": "ok"}; assets by scan status: {}

## Manifest
- 14 components, 18 requested permissions, 18 meta-data entries, target SDK 36.
- Uses-library: 1; uses-feature: 0; further application flags: {"allowBackup": true, "appComponentFactory": "androidx.core.app.CoreComponentFactory", "dataExtractionRules": "@0x7f140008", "extractNativeLibs": false, "fullBackupContent": "@0x7f140007", "requestLegacyExternalStorage": true, "supportsRtl": true}.
- Network-security reference: none_declared (resource None).
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"anim": 77, "animator": 40, "array": 6, "attr": 1438, "bool": 3, "color": 962, "dimen": 1044, "drawable": 298, "id": 584, "integer": 74, "interpolator": 18, "layout": 130, "mipmap": 3, "plurals": 1, "raw": 27, "string": 282, "style": 1274, "xml": 9}; assets: 7; native libraries: 104.
- Gzip-compressed assets (single member, bounded; content never executed, nested archives never unpacked): none found. Observations from inflated content carry the locator prefix `gz:`.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 88, "string_values_total": 15014}}); value types counted but not decoded: {"anim": 77, "animator": 40, "attr": 1438, "bool": 3, "color": 962, "dimen": 1044, "drawable": 298, "id": 584, "integer": 74, "interpolator": 18, "layout": 130, "mipmap": 3}; XML resources listed: 9.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 18 {"corroborated": 9, "prefix_only": 8, "version_file_only": 1}; version files not matched: 51.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: corroborated (class_prefix, version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX Startup / ProfileInstaller: corroborated (class_prefix, version_file)
  - AndroidX Graphics Path: version_file_only (version_file)
  - AndroidX Camera / Media3 / Biometric / WebKit: corroborated (class_prefix, version_file)
  - Kotlin standard library: prefix_only (class_prefix)
  - Kotlinx coroutines: prefix_only (class_prefix)
  - OkHttp / Okio: prefix_only (class_prefix)
  - Moshi / Gson: prefix_only (class_prefix)
  - Coil / Glide / Picasso: prefix_only (class_prefix)
  - Dagger / Hilt / javax.inject: prefix_only (class_prefix)
  - Firebase core / components: prefix_only (class_prefix)
  - Google Play services (gms, all components): corroborated (class_prefix, version_file)
  - Google Data Transport: corroborated (class_prefix, version_file)
  - Material Components: corroborated (class_prefix, version_file)
  - React Native / Hermes: corroborated (class_prefix, native_library)
  - Chromium WebView glue / Conscrypt / JNA: prefix_only (class_prefix)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 68 (not APIs); exact path strings: 19 (host and role unknown); inferred endpoint patterns: 6; host-like candidates: 2; IP-like candidates: 4; declared hosts: 0; configuration keys (values never shown): 253.
- Entries by source class: {"exact_path_strings": {"dex": 18, "native": 1}, "exact_urls": {"binary_asset": 35, "dex": 29, "native": 29}, "heuristic_host_candidates": {"dex": 2}, "heuristic_ip_candidates": {"dex": 5}, "inferred_endpoint_patterns": {"binary_asset": 1, "dex": 5}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)
  - exact URL strings found in dex: 29
    - https://docs.swmansion.com/react-native-reanimated/docs/guides/troubleshooting (x2)
    - https://github.com/expo/expo (x2)
    - https://github.com/software-mansion/react-native-screens/issues (x2)
    - https://github.com/software-mansion/react-native-screens/issues/{num} (x2)
    - https://crbug.com/{num} (x1)
    - https://docs.swmansion.com/react-native-gesture-handler/docs/guides/migrating-off-rnghenabledroot (x1)
    - https://expo.fyi/android-r (x1)
    - http://filesystem.local (x1)
    - https://github.com/react-native-community/javascriptcore (x1)
    - https://github.com/facebook/react-native/pull/{num} (x1)
    - https://groups.google.com/d/msg/guava-announce/zHZTFg7YF3o/rQNnwdHeEwAJ (x1)
    - https://plus.google.com/ (x1)
  - exact URL strings found in native: 6
    - https://android.googlesource.com/toolchain/llvm-project (x8)
    - https://docs.swmansion.com/react-native-worklets/docs/guides/troubleshooting (x4)
    - http://http (x4)
    - https://reactnative.dev/docs/debugging (x4)
    - https://www.tensorflow.org/lite/guide/ops_select (x4)
    - https://www.tensorflow.org/lite/guide/ops_custom (x4)
  - exact URL strings found in binary_asset: 35
    - https://docs.swmansion.com/react-native-worklets/docs/guides/troubleshooting (x4)
    - https://docs.swmansion.com/react-native-reanimated/docs/guides/troubleshooting (x3)
    - https://fonts.gstatic.com/s/materialsymbols/v49/{token} (x5)
    - https://classic-assets.eascdn.net/~assets/assets/node_modules/{email}/material-symbols/{token}//docs.expo.dev/guides/linking/assets/node_modules/{email}/material-symb (x1)
    - https://dev.to/li/{token} (x1)
    - https://docs.expo.dev/development/introduction/ (x1)
    - https://docs.expo.dev/develop/development-builds/{token} (x1)
    - https://docs.swmansion.com/react-native-reanimated/docs/guides/compatibility/ (x1)
    - https://docs.swmansion.com/react-native-reanimated/docs/fundamentals/glossary/ (x1)
    - https://docs.swmansion.com/react-native-reanimated/docs/debugging/{token} (x1)
    - https://expo.fyi/{token} (x1)
    - http://fb.me/use-check-prop-typeseta-signal-cellular-outlineRESPONDER_INACTIVE_PRESS_OUThe (x1)

## DEX
- 3 of 3 DEX files analysed.
  - classes.dex: ok, 67973 strings, independent check: ok
  - classes2.dex: ok, 59939 strings, independent check: ok
  - classes3.dex: ok, 62258 strings, independent check: ok

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
- bundle format react_native_hermes detected (file names and magic bytes): the bundle is identified by its magic bytes and its header is read (bytecode version, counts); its content is string-scanned only (printable runs); Hermes bytecode is NOT decoded, disassembled or decompiled; the string storage is one packed blob without string boundaries, so a URL, host or path taken from it can run into the neighbouring string and a string is never extracted as a unit, so strings stored in a form the printable scan does not see (for example UTF-16) and all code are not extracted.
- resource value types counted but not decoded: anim, animator, attr, bool, color, dimen, drawable, id, integer, interpolator, layout, mipmap; string values are decoded in every configuration
- binary assets are string-scanned only (printable runs); compressed or encrypted assets are not decoded
