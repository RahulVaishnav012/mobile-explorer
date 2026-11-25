# Expectations written BEFORE any Phase 11 analysis of these two APKs (2026-11-24 03:54)
Source: independent tools only (sha256sum, apksigner, aapt2 badging and xmltree, unzip, aapt2 dump configurations) in `independent-tool-evidence.txt`, plus a read-only `apk-info --from-installed` of the installed builds. These are expectations about what ME should report; they are the tools' output, not ME findings, and ME's results will be compared with them afterwards.

## InjuredAndroid.apk (`/home/kali/Downloads/InjuredAndroid.apk` on the execution host)
- Identity: sha256 b6b8d2dbd7a428b7754e6e537ba5790c35a73253533454e0768dbf1520a7ed15, 24,725,001 bytes; package b3nac.injuredandroid, versionCode 17, versionName 1.0.9, target SDK 29; one signer, v1 and v2 verified; the installed build (apk-info) has the same hash, so build identity with the device is established. Signer digest of the installed copy starts df392dad8fc6.
- Manifest: 5 permissions (ACCESS_NETWORK_STATE, INTERNET, WRITE_EXTERNAL_STORAGE, READ_PHONE_STATE, READ_EXTERNAL_STORAGE); 31 activities, 1 service, 1 receiver, 2 providers, 7 meta-data, 5 intent filters; launcher activity b3nac.injuredandroid.MainActivity; a network-security-config reference (res/xml has 6 files).
- Archive: 1 classes.dex (3.7 MB); lib/ with 4 files per ABI (libapp.so, libencrypt.so, libflutter.so, libnative-lib.so) for arm64-v8a, armeabi-v7a, x86_64; 9 asset entries (7.9 MB) including flutter_assets and two native-looking assets (narnia.*); firebase and play-services `*.properties` version files at the ARCHIVE ROOT (not under META-INF); many .kotlin_module files.
- Bundle format: Flutter (libflutter.so, libapp.so, flutter_assets). Expectation of the CURRENT ME code: it has no bundle-format detection, so I expect the format to go unreported, the root `*.properties` version files to be missed, and libapp.so (Dart AOT) to be string-scanned only.
- Resource configurations: about 118 configuration lines (many locales, density, night, sw600dp, vNN); the current ME code reads default-configuration string values only.
- Unknown (to be established, not predicted): which URLs or hosts appear in the DEX, in libapp.so or in assets.

## noor_academy.apk (`/home/kali/Downloads/noor_academy.apk`)
- Identity: sha256 44a4c1903be7056360150c628e6bcc68ca05c51d4b37d76bfd1fdb491a8868fb, 26,423,268 bytes; package com.example.noor, versionCode 1, versionName 1.0.0, target SDK 36; ONE signer, verified with the v2 scheme ONLY (no v1); installed build has the same hash; signer digest of the installed copy starts 821eb173209d.
- Manifest: 4 permissions (INTERNET, CAMERA, ACCESS_NETWORK_STATE and the app's own DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION, which the manifest also declares: 1 permission element); 2 activities, 2 services, 1 receiver, 2 providers, 6 meta-data, 2 uses-library, 6 intent filters; launcher com.example.noor.MainActivity; extractNativeLibs=false; no res/xml entries.
- Archive: 1 classes.dex (2.9 MB); lib/ 5 files (arm64-v8a: libapp.so, libdatastore_shared_counter.so, libflutter.so; one each for x86_64 and armeabi-v7a); 19 asset entries (3.1 MB): flutter_assets with lang JSON files (en, am, om), JS and CSS from Flutter packages, NativeAssetsManifest.json, NOTICES.Z, shaders, and dexopt baseline profiles; root-level kotlin-tooling-metadata.json.
- Bundle format: Flutter. Same expectation about the current ME code as above (bundle undetected; text assets in flutter_assets scanned; libapp.so string-scanned only).
- Resource configurations: about 101 configuration lines.
- Unknown: which URLs or hosts appear in the language JSON files, JS assets, DEX or libapp.so.

## Common expectations of the reusable commands
- Both inventories complete (no scan problems) with the dexdump cross-check showing 0 mismatches; all source references that are checked resolve; no secret-shaped value in any output.
- No runtime evidence exists in the project for either package (none found), so no comparison is to be produced: static analysis only.
- No real split set is installed on the emulator (survey: no package with more than one APK file).
