# Static analysis `noor-gzip-2` (com.example.noor 1.0.0 / 1)

**Privacy:** Names, hosts, paths, resource names and library names in this output can themselves be sensitive. Values of configuration keys, query strings, user information and fragments are never output (names and shapes only); observations carry digests of the observed text, not the text. Nothing here is claimed safe to share: review before sharing outside the owner's team.

## Identity and coverage
- Files: base.apk (44a4c1903be7); signer 821eb173209d (verified).
- Signing: schemes verified v2; signers [1].
- Coverage: a base APK only: split APKs of the installed application, if any, were not supplied and are not covered.
- Scan complete: True; problems: 0.

## Bundle and framework formats
- **flutter** (file names): JSON, JS, CSS and text files under flutter_assets are scanned for URLs; libapp.so (the Dart AOT snapshot) and libflutter.so are string-scanned only (printable ASCII runs, URLs and strict path or pattern shapes): Dart code, symbols, compressed (NOTICES.Z) and two-byte strings are not decoded; a debug build's kernel_blob.bin is not parsed.
  - engine files: {"lib/arm64-v8a/libapp.so": "ok", "lib/arm64-v8a/libflutter.so": "ok"}; assets by scan status: {"binary_strings_scanned": 2, "media_not_scanned": 5, "ok": 10}

## Manifest
- 7 components, 4 requested permissions, 6 meta-data entries, target SDK 36.
- Uses-library: 2; uses-feature: 0; further application flags: {"appComponentFactory": "androidx.core.app.CoreComponentFactory", "extractNativeLibs": false}.
- Network-security reference: none_declared (resource None).
- Network-security configuration: 0 file(s).

## Resources and assets
- Resource entries by type: {"anim": 15, "animator": 6, "attr": 381, "bool": 1, "color": 31, "dimen": 57, "drawable": 90, "id": 235, "integer": 5, "interpolator": 7, "layout": 32, "mipmap": 1, "string": 32, "style": 30, "xml": 2}; assets: 19; native libraries: 5.
- Gzip-compressed assets (single member, bounded; content never executed, nested archives never unpacked): ok: 1. Observations from inflated content carry the locator prefix `gz:`.
- String values: decoded in EVERY configuration ({"base.apk": {"configs_with_string_values": 86, "string_values_total": 2667}}); value types counted but not decoded: {"anim": 15, "animator": 6, "attr": 381, "bool": 1, "color": 31, "dimen": 57, "drawable": 90, "id": 235, "integer": 5, "interpolator": 7, "layout": 32, "mipmap": 1}; XML resources listed: 2.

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
- Exact URL strings: 67 (not APIs); exact path strings: 1 (host and role unknown); inferred endpoint patterns: 0; host-like candidates: 1; IP-like candidates: 0; declared hosts: 0; configuration keys (values never shown): 0.
- Entries by source class: {"exact_path_strings": {"native": 1}, "exact_urls": {"asset": 6, "dex": 11, "license_notice_asset": 31, "native": 24}, "heuristic_host_candidates": {"dex": 1}, "heuristic_ip_candidates": {}, "inferred_endpoint_patterns": {}}
  (engine, library and license text strings are not application endpoints; the source class says where a string was found, not what it is used for)
  - exact URL strings found in dex: 11
    - https://github.com/flutter/flutter/issues/{num} (x1)
    - https://aomedia.org/emsg/ID3 (x1)
    - https://crbug.com/{num} (x1)
    - http://dashif.org/guidelines/last-segment-number (x1)
    - http://dashif.org/guidelines/thumbnail_tile (x1)
    - http://dashif.org/guidelines/trickmode (x1)
    - http://dashif.org/thumbnail_tile (x1)
    - https://developer.apple.com/streaming/emsg-id3 (x1)
    - https://docs.flutter.dev/deployment/android (x1)
    - http://g.co/dev/packagevisibility (x1)
    - https://youtrack.jetbrains.com/issue/KT-55980 (x1)
  - exact URL strings found in native: 23
    - https://android.googlesource.com/toolchain/llvm-project (x3)
    - http://www.unicode.org/copyright.html (x1)
    - https://github.com/flutter/flutter/issues/{num} (x1)
    - https://github.com/flutter/flutter/issues (x2)
    - https://api.flutter.dev/flutter/dart-ui/ChannelBuffers-class.html (x1)
    - https://api.flutter.dev/flutter/material/Scaffold/of.html (x1)
    - https://cms.noorethiopia.com// (x1)
    - https://cms.noorethiopia.com/// (x1)
    - https://cms.noorethiopia.com/api/ (x1)
    - https://dartbug.com/{num} (x1)
    - https://developer.mozilla.org/en-US/docs/Web/HTTP/Status (x1)
    - https://docs.flutter.dev/development/data-and-backend/networking (x1)
  - exact URL strings found in asset: 4
    - https://github.com/apvarun/toastify-js (x1)
    - https://www.jsdelivr.com/using-sri-with-dynamic-files (x1)
    - https://developer.mozilla.org/en-US/docs/Web/API/WakeLockSentinel/released (x1)
    - https://github.com/richtr/NoSleep.js/issues/{num} (x1)
  - exact URL strings found in license_notice_asset: 31
    - http://www.unicode.org/copyright.html (x2)
    - https://www.khronos.org/registry/ (x2)
    - https://www.unicode.org/copyright.html (x2)
    - http://bjoern.hoehrmann.de/utf-8/decoder/dfa/ (x1)
    - http://casper.beckman.uiuc.edu/~c-tsai4 (x1)
    - http://chasen.aist-nara.ac.jp/chasen/distribution.html (x1)
    - https://codepen.io/selmanays/pen/yLVmEqY (x1)
    - ftp://ftp.sgi.com/graphics/tiff/TIFF6.ps.gz (x1)
    - https://github.com/rober42539/lao-dictionary (x1)
    - https://github.com/rober42539/lao-dictionary/laodict.txt (x1)
    - https://github.com/rober42539/lao-dictionary/LICENSE.txt (x1)
    - https://github.com/pantor/inja (x1)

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
- bundle format flutter detected (file names): JSON, JS, CSS and text files under flutter_assets are scanned for URLs; libapp.so (the Dart AOT snapshot) and libflutter.so are string-scanned only (printable ASCII runs, URLs and strict path or pattern shapes): Dart code, symbols, compressed (NOTICES.Z) and two-byte strings are not decoded; a debug build's kernel_blob.bin is not parsed.
- resource value types counted but not decoded: anim, animator, attr, bool, color, dimen, drawable, id, integer, interpolator, layout, mipmap; string values are decoded in every configuration
- binary assets are string-scanned only (printable runs); compressed or encrypted assets are not decoded
- images, fonts and media assets are not scanned
