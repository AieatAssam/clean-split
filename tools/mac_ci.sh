#!/bin/bash
# Only run on a disposable GitHub-hosted Mac.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
: "${CERT:?}" "${PASSWORD:?}" "${KEY:?}" "${KEY_ID:?}" "${ISSUER:?}" "${RUNNER_TEMP:?}"
[[ "$KEY_ID" =~ ^[A-Za-z0-9]+$ ]]
umask 077
tmp=$(mktemp -d "$RUNNER_TEMP/mac-sign.XXXXXX")
chain="$tmp/release.keychain-db"
cleanup() {
    security delete-keychain "$chain" >/dev/null 2>&1 || true
    rm -rf "$tmp"
}
trap cleanup EXIT
pass=$(uuidgen)
security create-keychain -p "$pass" "$chain"
security set-keychain-settings -lut 7200 "$chain"
security unlock-keychain -p "$pass" "$chain"
printf '%s' "$CERT" | base64 -D > "$tmp/cert.p12"
security import "$tmp/cert.p12" -k "$chain" -P "$PASSWORD" -T /usr/bin/codesign -T /usr/bin/productbuild >/dev/null
security set-key-partition-list -S apple-tool:,apple: -s -k "$pass" "$chain" >/dev/null
security list-keychains -d user -s "$chain" login.keychain-db
export API_PRIVATE_KEYS_DIR="$tmp"
export KEY_FILE="$tmp/AuthKey_$KEY_ID.p8"
printf '%s\n' "$KEY" > "$KEY_FILE"
unset KEY CERT PASSWORD
case "$TARGET:$ROUTE" in
    dmg:verify)
        tools/mac_dmg.sh --local
        xcrun notarytool history --key "$KEY_FILE" --key-id "$KEY_ID" --issuer "$ISSUER" > /dev/null ;;
    dmg:dmg) tools/mac_dmg.sh --notarize ;;
    testflight:verify|testflight:testflight)
        printf '%s' "${PROFILE:?}" | base64 -D > "$tmp/mac.provisionprofile"
        unset PROFILE
        REUSE_BUILD=1 tools/store_build.sh mac "$tmp/mac.provisionprofile" "$VERSION"
        if [[ $ROUTE == verify ]]; then
            bash tests/check_mac_packages.sh
            echo "Verified both packages for $VERSION. No submission requested."
            exit 0
        fi
        xcrun altool --upload-package "Build/store/clean-split-$VERSION.pkg" \
            --api-key "$KEY_ID" --api-issuer "$ISSUER" 2>&1 | tee "$tmp/upload.log"
        if grep -q ERROR "$tmp/upload.log"; then exit 1; fi ;;
    *) exit 2 ;;
esac
