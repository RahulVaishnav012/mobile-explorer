# Expectations for derived split inputs (written BEFORE analysis; the complete original set out/set-complete is unchanged)
| input | change | expected ME split_set result |
|---|---|---|
| no-base | base-master.apk removed | inconsistent: no_base_apk; coverage base_present false; no application identity claimed |
| orphan-feature-config | ondemand-master.apk removed | inconsistent: config_split_without_its_feature (ondemand.config.xxhdpi) |
| config-split-removed | base-xxhdpi.apk removed | consistent: a missing config split is NOT reported (cannot be known from the files); note states this |
| duplicate-base | copy of the base added | inconsistent: several_base_apks |
| truncated-split | ondemand-master.apk cut to 4000 bytes | inconsistent or problem: that file unreadable (package_unreadable / zip not ok), analysis of the other files continues |
| unsigned-split | META-INF removed from ondemand-xxhdpi.apk | inconsistent: signature_not_verified for that file |
| different-signer | ondemand-xxhdpi.apk re-signed with a second test key | inconsistent: signer_mismatch |
| foreign-package | an APK of another application (our fixture) added | inconsistent: package_mismatch (and several_base_apks since it has no split name) |
Not derived here: version-code mismatch (needs a rebuilt bundle); covered by synthetic tests only.
