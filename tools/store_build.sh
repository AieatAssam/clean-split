#!/bin/bash
# tools/store_build.sh mac PROFILE [YYYY.M.D.N] or mac --preview [YYYY.M.D.N]
# Build and verify only. Upload and review are separate steps.
set -euo pipefail
[[ ${1:-} == mac && $# -ge 2 && $# -le 3 ]] || { echo 'usage: tools/store_build.sh mac PROFILE|--preview [YYYY.M.D.N]' >&2; exit 2; }
root=$(cd "$(dirname "$0")/.." && pwd)
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
out="$root/Build/store"
mkdir -p "$out"
tmp=$(mktemp -d "$out/.stage.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
app="$tmp/Clean Split.app"
profile=$2
if [[ "$profile" != --preview ]]; then
    test -f "$profile" || { echo 'Missing Mac distribution profile' >&2; exit 1; }
    python3 "$root/tools/slop_check.py" --release
    security cms -D -i "$profile" > "$tmp/profile.plist"
    security find-identity -v > "$tmp/identities"
    python3 "$root/tools/store_sign.py" "$tmp" > "$tmp/signers"
    read -r app_id installer_id < "$tmp/signers"
fi
if [[ ${REUSE_BUILD:-0} != 1 ]]; then
    "$root/tools/pack.sh" "${@:3}"
fi
version=$("$root/tools/bump_version.sh" --current "${@:3}")
ditto "$root/Build/Mac/Clean Split.app" "$app"
codesign --verify --deep --strict "$app"
codesign -d --entitlements - --xml "$app" > "$tmp/sandbox.plist" 2>/dev/null
python3 "$root/tools/store_sign.py" "$tmp" "$version"
if [[ "$profile" == --preview ]]; then
    pkg="clean-split-$version-preview.pkg"
    productbuild --component "$app" /Applications "$tmp/$pkg"
else
    pkg="clean-split-$version.pkg"
    cp "$profile" "$app/Contents/embedded.provisionprofile"
    chmod -R a+rX "$app"
    xattr -cr "$app"
    find "$app/Contents" -depth \( -type f -name '*.dylib' -o -type d -name '*.framework' \) -print0 > "$tmp/nested"
    while IFS= read -r -d '' nested; do
        codesign --force --timestamp --sign "$app_id" "$nested"
    done < "$tmp/nested"
    codesign --force --timestamp --entitlements "$tmp/store.plist" --sign "$app_id" "$app"
    codesign --verify --deep --strict "$app"
    productbuild --component "$app" /Applications --sign "$installer_id" "$tmp/$pkg"
    pkgutil --check-signature "$tmp/$pkg"
fi
pkgutil --expand "$tmp/$pkg" "$tmp/check"
test -s "$tmp/check/Distribution"
mv "$tmp/$pkg" "$out/$pkg"
echo "Built $out/$pkg"
