# Static analysis `injured` (b3nac.injuredandroid 1.0.9 / 17)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: InjuredAndroid.apk (b6b8d2dbd7a4); signer df392dad8fc6 (verified).
- Signing: schemes verified v1, v2; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- **flutter** (file names): JSON, JS, CSS and text files under flutter_assets are scanned for URLs; libapp.so (the Dart AOT snapshot) and libflutter.so are string-scanned only (printable ASCII runs, URLs and strict path or pattern shapes): Dart code, symbols, compressed (NOTICES.Z) and two-byte strings are not decoded; a debug build's kernel_blob.bin is not parsed.
  - engine files: {"lib/arm64-v8a/libapp.so": "ok", "lib/arm64-v8a/libflutter.so": "ok", "lib/armeabi-v7a/libapp.so": "ok", "lib/armeabi-v7a/libflutter.so": "ok", "lib/x86_64/libapp.so": "ok", "lib/x86_64/libflutter.so": "ok"}; assets by scan status: {"media_not_scanned": 2, "ok": 3}

## Manifest
- 35 components, 5 requested permissions, 7 meta-data entries, target SDK 29.
- Uses-library: 0; uses-feature: 0; further application flags: {"appComponentFactory": "androidx.core.app.CoreComponentFactory", "networkSecurityConfig": "@0x7f120001", "supportsRtl": true}.
- Network-security reference: resolved_and_decoded (resource xml/network_security_config).
- Network-security configuration: 1 file(s). Domains declared: 0; pin sets: 0; base cleartext permitted: True.

## Resources and assets
- Resource entries by type: {"anim": 42, "animator": 19, "attr": 702, "bool": 4, "color": 208, "dimen": 328, "drawable": 170, "id": 388, "integer": 23, "interpolator": 11, "layout": 142, "menu": 1, "mipmap": 10, "plurals": 1, "string": 203, "style": 674, "xml": 6}; assets: 9; native libraries: 12.
- String values: decoded in EVERY configuration ({"InjuredAndroid.apk": {"configs_with_string_values": 86, "string_values_total": 4272}}); value types counted but not decoded: {"anim": 42, "animator": 19, "attr": 702, "bool": 4, "color": 208, "dimen": 328, "drawable": 170, "id": 388, "integer": 23, "interpolator": 11, "layout": 142, "menu": 1, "mipmap": 10, "plurals": 1, "style": 674}; XML resources listed: 6.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 12 {"corroborated": 9, "prefix_only": 2, "version_file_only": 1}; version files not matched: 22.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: corroborated (class_prefix, version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX Navigation: corroborated (class_prefix, version_file)
  - AndroidX Security Crypto (EncryptedSharedPreferences): version_file_only (version_file)
  - Kotlinx coroutines: prefix_only (class_prefix)
  - Firebase core / components: prefix_only (class_prefix)
  - Google Play services (gms, all components): corroborated (class_prefix, version_file)
  - Material Components: corroborated (class_prefix, version_file)
  - Flutter engine: corroborated (class_prefix, native_library)
  - Firebase Authentication: corroborated (class_prefix, version_file)
  - Firebase Realtime Database / Firestore: corroborated (class_prefix, version_file)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 50 (not APIs); exact path strings: 2 (host and role unknown); inferred endpoint patterns: 0; host-like candidates: 4; IP-like candidates: 0; declared hosts: 3; configuration keys (values never shown): 16.
- Entries by source class: {"exact_path_strings": {"native": 2}, "exact_urls": {"dex": 9, "license_notice_asset": 31, "native": 12, "resource": 1}, "heuristic_host_candidates": {"dex": 4}, "heuristic_ip_candidates": {}, "inferred_endpoint_patterns": {}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)
  - exact URL strings found in dex: 9
    - https://github.com/firebase/firebase-android-sdk (x2)
    - https://cloud.google.com/kms/docs/reference/rest/v1/projects.locations.keyRings.cryptoKeys (x1)
    - https://console.firebase.google.com/ (x1)
    - https://firebase.google.com/docs/database/ios/structure-data (x1)
    - https://firebase.google.com/docs/database/android/retrieve-data (x1)
    - https://github.com/flutter/flutter/issues/2897).It (x1)
    - http://localhost (x1)
    - https://m.do.co/c/{id} (x1)
    - https://plus.google.com/ (x1)
  - exact URL strings found in native: 10
    - http://www.unicode.org/copyright.html (x30)
    - https://android.googlesource.com/toolchain/llvm-project (x3)
    - https://github.com/dart-lang/sdk/blob/master/runtime/docs/compiler/aot/entry_point_pragma.md (x6)
    - https://api.flutter.dev/flutter/material/Scaffold/of.html (x3)
    - https://b3nac.com (x3)
    - https://fuchsia.googlesource.com/a/third_party/llvm-project (x3)
    - https://www.microsoft.com/en-us/research/wp-content/uploads/{num}/{num}/p1000-loop.pdf (x3)
    - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html8 (x2)
    - http://b3nac.com/Epic_Awesomeness (x2)
    - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html (x1)
  - exact URL strings found in resource: 1
    - https://injuredandroid.firebaseio.com (x1)
  - exact URL strings found in license_notice_asset: 31
    - http://www.openssl.org/ (x78)
    - http://www.unicode.org/copyright.html (x1)
    - https://www.openssl.org/source/license.html (x10)
    - http://www.unicode.org/Public/ (x3)
    - https://github.com/mit-plv/fiat-crypto/blob/master/AUTHORS (x2)
    - http://result42.com (x2)
    - http://source.icu-project.org/repos/icu/ (x2)
    - http://www.opensource.org/licenses/bsd-license.php (x2)
    - http://www.unicode.org/reports/ (x2)
    - http://www.unicode.org/cldr/data/ (x2)
    - http://www.unicode.org/utility/trac/browser/ (x2)
    - http://www.winimage.com/zLibDll/minizip.html (x2)

## DEX
- 1 of 1 DEX files analysed.
  - classes.dex: ok, 21985 strings, independent check: ok

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
- bundle format flutter detected (file names): JSON, JS, CSS and text files under flutter_assets are scanned for URLs; libapp.so (the Dart AOT snapshot) and libflutter.so are string-scanned only (printable ASCII runs, URLs and strict path or pattern shapes): Dart code, symbols, compressed (NOTICES.Z) and two-byte strings are not decoded; a debug build's kernel_blob.bin is not parsed.
- resource value types counted but not decoded: anim, animator, attr, bool, color, dimen, drawable, id, integer, interpolator, layout, menu, mipmap, plurals, style; string values are decoded in every configuration
- binary assets are string-scanned only (printable runs); compressed or encrypted assets are not decoded
- images, fonts and media assets are not scanned
