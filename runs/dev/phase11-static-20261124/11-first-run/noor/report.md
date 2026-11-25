# Static analysis `noor` (com.example.noor 1.0.0 / 1)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: noor_academy.apk (44a4c1903be7); signer 821eb173209d (verified).
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Manifest
- 7 components, 4 requested permissions, 6 meta-data entries, target SDK 36.
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"anim": 15, "animator": 6, "attr": 381, "bool": 1, "color": 31, "dimen": 57, "drawable": 90, "id": 235, "integer": 5, "interpolator": 7, "layout": 32, "mipmap": 1, "string": 32, "style": 30, "xml": 2}; assets: 19; native libraries: 5.

## Libraries (evidence, not a verified dependency list)
- Identified by the signature file: 9 {"corroborated": 6, "prefix_only": 1, "version_file_only": 2}; version files not matched: 35.
  - AndroidX Core / AppCompat: corroborated (class_prefix, version_file)
  - AndroidX Activity / Fragment: version_file_only (version_file)
  - AndroidX Lifecycle: corroborated (class_prefix, version_file)
  - AndroidX DataStore: corroborated (class_prefix, version_file, native_library)
  - AndroidX Compose UI: version_file_only (version_file)
  - AndroidX Startup / ProfileInstaller: corroborated (class_prefix, version_file)
  - AndroidX Camera / Media3 / Biometric / WebKit: corroborated (class_prefix, version_file)
  - Flutter engine: corroborated (class_prefix, native_library)
  - Chromium WebView glue / Conscrypt / JNA: prefix_only (class_prefix)

## References (exact observed strings versus inferred patterns)
- Exact URL strings: 37 (not APIs); exact path strings: 3 (host and role unknown); inferred endpoint patterns: 5; host-like candidates: 1; IP-like candidates: 0; declared hosts: 0; configuration keys (values never shown): 0.
  - http://www.unicode.org/copyright.html (embedded_in_text, x10)
  - https://android.googlesource.com/toolchain/llvm-project (embedded_in_text, x4)
  - https://github.com/flutter/flutter/issues/{num} (embedded_in_text, x2)
  - https://github.com/flutter/flutter/issues (embedded_in_text, x2)
  - https://github.com/apvarun/toastify-js (embedded_in_text, x2)
  - https://www.jsdelivr.com/using-sri-with-dynamic-files (embedded_in_text, x2)
  - https://aomedia.org/emsg/ID3 (exact_string, x1)
  - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html (embedded_in_text, x1)
  - https://api.flutter.dev/flutter/material/Scaffold/of.html (embedded_in_text, x1)
  - https://cms.noorethiopia.com// (exact_string, x1)
  - https://cms.noorethiopia.com/// (exact_string, x1)
  - https://cms.noorethiopia.com/api/ (exact_string, x1)
  - https://crbug.com/{num} (embedded_in_text, x1)
  - https://dartbug.com/{num} (embedded_in_text, x1)
  - http://dashif.org/guidelines/last-segment-number (exact_string, x1)
  - http://dashif.org/guidelines/thumbnail_tile (exact_string, x1)
  - http://dashif.org/guidelines/trickmode (exact_string, x1)
  - http://dashif.org/thumbnail_tile (exact_string, x1)
  - https://developer.apple.com/streaming/emsg-id3 (exact_string, x1)
  - https://developer.mozilla.org/en-US/docs/Web/HTTP/Status (embedded_in_text, x1)
  - https://developer.mozilla.org/en-US/docs/Web/API/WakeLockSentinel/released (embedded_in_text, x1)
  - https://docs.flutter.dev/deployment/android (embedded_in_text, x1)
  - https://docs.flutter.dev/development/data-and-backend/networking (embedded_in_text, x1)
  - https://docs.flutter.dev/release/breaking-changes/android-surface-plugins (embedded_in_text, x1)
  - https://flutter.dev/docs/release/breaking-changes/network-policy-ios-android (embedded_in_text, x1)
  - https://fonts.gstatic.com/s/a/ (exact_string, x1)
  - http://g.co/dev/packagevisibility (embedded_in_text, x1)
  - https://github.com/flutter/flutter/issues/new/choose (embedded_in_text, x1)
  - https://github.com/flutter/packages/blob/main/packages/google_fonts/example/test (embedded_in_text, x1)
  - https://github.com/flutter/flutter/issues/new (embedded_in_text, x1)

## DEX
- 1 of 1 DEX files analysed.
  - classes.dex: ok, 16884 strings, independent check: ok

## Limitations
- Static presence is not runtime use: an item found in the APK may be unused, conditional or unreachable, and an item not found may be built at run time, hidden by obfuscation, packed or loaded from elsewhere. `static_only` never means unused; `runtime_only` never means absent from the app.
- A URL string found in the APK is an exact observed string, not an API and not a request that was made; an inferred endpoint pattern is a guess from the shape of a string; host-like and IP-like strings are heuristic candidates (a dotted name or four numbers may not be an address).
- A package prefix that matches the external signature file is a candidate; it becomes `corroborated` only with a second kind of evidence (a version file or a native library), and even then it is evidence, not a verified dependency list.
- Obfuscation and shrinking hide names; reflection, dynamic code loading, strings assembled at run time, encrypted or packed assets and native code are not resolved; native libraries and bundles (Hermes, Flutter) are only string-scanned.
- The manifest analysed is the one in the supplied APK files; components registered at run time are not enumerated; resources are what aapt2 exposes (default configuration for values).
- Only the supplied files are analysed: base-APK analysis is not the whole installed application when splits exist, and the comparison states which installed APK paths had no supplied file.
- at least one asset was too large to scan
