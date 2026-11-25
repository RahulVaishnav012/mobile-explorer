A="$HOME/Android/Sdk/platform-tools/adb"; S=emulator-5556; CA=$HOME/me-engines/mitmproxy-conf/mitmproxy-ca-cert.pem
H=$(openssl x509 -in $CA -noout -subject_hash_old)
echo "name=$H.0"
{ echo "H=$H"; echo 'D=/data/misc/keychain/cacerts-added'; echo 'mkdir -p $D && chown system:system $D && chmod 775 $D && chcon u:object_r:keychain_data_file:s0 $D'; echo "cat > \$D/\$H.0 <<'PEM'"; cat $CA; echo PEM; echo 'chown system:system $D/$H.0; chmod 644 $D/$H.0; chcon u:object_r:keychain_data_file:s0 $D/$H.0; ls -laZ $D; sha256sum $D/$H.0'; } | "$A" -s $S shell 'su 0 sh' 2>&1 | tr -d '\r'
echo "host copy sha256:"; sha256sum $CA
