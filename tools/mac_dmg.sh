#!/bin/bash
# With --notarize, send the signed disk image to Apple and require a stapled ticket.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
    --notarize) : "${KEY_FILE:?}" "${KEY_ID:?}" "${ISSUER:?}" ;;
    --local) ;;
    *) echo "Usage: tools/mac_dmg.sh --local|--notarize" >&2; exit 2 ;;
esac
version=$(tools/bump_version.sh --current)
mkdir -p Build/store
tmp=$(mktemp -d "$PWD/Build/store/.dmg.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
security find-identity -v -p codesigning | awk '/"Developer ID Application:/ {print $2}' > "$tmp/ids"
[[ $(wc -l < "$tmp/ids") -eq 1 ]] || { echo 'Expected one Developer ID Application identity' >&2; exit 1; }
id=$(cat "$tmp/ids")
app="$tmp/image/Clean Split.app"
mkdir "$tmp/image"
ditto 'Build/Mac/Clean Split.app' "$app"
[[ ! -e "$app/Contents/embedded.provisionprofile" ]]
codesign --verify --deep --strict "$app"
codesign -d --entitlements - --xml "$app" > "$tmp/sandbox.plist" 2>/dev/null
ln -s "$app" "$tmp/Clean Split.app"
python3 tools/store_sign.py "$tmp" "$version"
xattr -cr "$app"
find "$app/Contents" -depth \( -type f -name '*.dylib' -o -type d -name '*.framework' \) -print0 > "$tmp/nested"
sign=(codesign --force --options runtime --timestamp --sign "$id")
while IFS= read -r -d '' nested; do
    "${sign[@]}" "$nested"
done < "$tmp/nested"
"${sign[@]}" --entitlements "$tmp/sandbox.plist" "$app"
codesign --verify --deep --strict "$app"
ln -s /Applications "$tmp/image/Applications"
image="$tmp/Clean Split.dmg"
hdiutil create -quiet -fs HFS+ -srcfolder "$tmp/image" -volname 'Clean Split' -format UDZO "$image"
codesign --timestamp --sign "$id" "$image"
name="Clean-Split-$version-local.dmg"
if [[ $1 == --notarize ]]; then
    xcrun notarytool submit "$image" --key "$KEY_FILE" --key-id "$KEY_ID" --issuer "$ISSUER" \
        --wait --timeout 45m --output-format json > "$tmp/result.json"
    plutil -p "$tmp/result.json"
    [[ $(plutil -extract status raw "$tmp/result.json") == Accepted ]]
    xcrun stapler staple "$image"
    xcrun stapler validate "$image"
    spctl --assess --type open --context context:primary-signature "$image"
    name="Clean-Split-$version.dmg"
fi
codesign --verify --strict "$image"
hdiutil verify -quiet "$image"
mv "$image" "Build/store/$name"
echo "Built Build/store/$name"
