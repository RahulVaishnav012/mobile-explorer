# Static analysis `injured` (b3nac.injuredandroid 1.0.9 / 17)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: InjuredAndroid.apk (b6b8d2dbd7a4); signer df392dad8fc6 (verified).
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Manifest
- 35 components, 5 requested permissions, 7 meta-data entries, target SDK 29.
- Network-security configuration: 1 file(s). Domains declared: 0; pin sets: 0; base cleartext permitted: True.

## Resources and assets
- Resource entries by type: {"anim": 42, "animator": 19, "attr": 702, "bool": 4, "color": 208, "dimen": 328, "drawable": 170, "id": 388, "integer": 23, "interpolator": 11, "layout": 142, "menu": 1, "mipmap": 10, "plurals": 1, "string": 203, "style": 674, "xml": 6}; assets: 9; native libraries: 12.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 10 {"corroborated": 6, "prefix_only": 3, "version_file_only": 1}; version files not matched: 18.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: corroborated (class_prefix, version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX Navigation: corroborated (class_prefix, version_file)
  - AndroidX Security Crypto (EncryptedSharedPreferences): version_file_only (version_file)
  - Kotlinx coroutines: prefix_only (class_prefix)
  - Firebase core / components: prefix_only (class_prefix)
  - Google Play services (gms, all components): prefix_only (class_prefix)
  - Material Components: corroborated (class_prefix, version_file)
  - Flutter engine: corroborated (class_prefix, native_library)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 50 (not APIs); exact path strings: 6 (host and role unknown); inferred endpoint patterns: 3; host-like candidates: 4; IP-like candidates: 0; declared hosts: 3; configuration keys (values never shown): 16.
  - http://www.openssl.org/ (embedded_in_text, x78)
  - http://www.unicode.org/copyright.html (embedded_in_text, x31)
  - https://www.openssl.org/source/license.html (exact_string, x10)
  - https://android.googlesource.com/toolchain/llvm-project (embedded_in_text, x9)
  - https://github.com/dart-lang/sdk/blob/master/runtime/docs/compiler/aot/entry_point_pragma.md (embedded_in_text, x6)
  - https://api.flutter.dev/flutter/material/Scaffold/of.html (embedded_in_text, x3)
  - https://b3nac.com (exact_string, x3)
  - https://fuchsia.googlesource.com/a/third_party/llvm-project (embedded_in_text, x3)
  - https://www.microsoft.com/en-us/research/wp-content/uploads/{num}/{num}/p1000-loop.pdf (embedded_in_text, x3)
  - http://www.unicode.org/Public/ (embedded_in_text, x3)
  - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html8 (embedded_in_text, x2)
  - http://b3nac.com/Epic_Awesomeness (exact_string, x2)
  - https://github.com/firebase/firebase-android-sdk (embedded_in_text, x2)
  - https://github.com/mit-plv/fiat-crypto/blob/master/AUTHORS (embedded_in_text, x2)
  - http://result42.com (embedded_in_text, x2)
  - http://source.icu-project.org/repos/icu/ (embedded_in_text, x2)
  - http://www.opensource.org/licenses/bsd-license.php (embedded_in_text, x2)
  - http://www.unicode.org/reports/ (embedded_in_text, x2)
  - http://www.unicode.org/cldr/data/ (embedded_in_text, x2)
  - http://www.unicode.org/utility/trac/browser/ (embedded_in_text, x2)
  - http://www.winimage.com/zLibDll/minizip.html (embedded_in_text, x2)
  - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html (embedded_in_text, x1)
  - http://casper.beckman.uiuc.edu/~c-tsai4 (embedded_in_text, x1)
  - https://cloud.google.com/kms/docs/reference/rest/v1/projects.locations.keyRings.cryptoKeys (embedded_in_text, x1)
  - https://console.firebase.google.com/ (embedded_in_text, x1)
  - http://drifty.com/ (embedded_in_text, x1)
  - https://firebase.google.com/docs/database/ios/structure-data (embedded_in_text, x1)
  - https://firebase.google.com/docs/database/android/retrieve-data (embedded_in_text, x1)
  - ftp://ftp.sgi.com/graphics/tiff/TIFF6.ps.gz (embedded_in_text, x1)
  - https://github.com/flutter/flutter/issues/2897).It (embedded_in_text, x1)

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
- at least one asset was too large to scan
