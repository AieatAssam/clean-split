#!/bin/bash
# Inspect the actual app inside each signed package, without installing it.
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(tools/bump_version.sh --current)
tmp=$(mktemp -d)
mount="$tmp/mount"
mounted=false
cleanup() {
    if [[ $mounted == true ]]; then
        hdiutil detach -quiet "$mount" || return 1
    fi
    rm -rf "$tmp"
}
trap cleanup EXIT
check_app() {
    local app="$1" expected="$2" info="$1/Contents/Info.plist"
    codesign --verify --deep --strict "$app"
    codesign -dv --verbose=4 "$app" 2> "$tmp/details"
    grep -F "Authority=$expected:" "$tmp/details"
    python3 - "$info" "$version" <<'PY'
from pathlib import Path
import plistlib
import sys
from tools.store_sign import BUNDLE, apple
info = plistlib.loads(Path(sys.argv[1]).read_bytes())
actual = (info['CFBundleShortVersionString'], info['CFBundleVersion'])
if actual != apple(sys.argv[2]) or info['CFBundleIdentifier'] != BUNDLE:
    sys.exit('Unexpected packaged version or bundle identifier')
print(BUNDLE, *actual)
PY
}
pkg="Build/store/clean-split-$version.pkg"
dmg="Build/store/Clean-Split-$version-local.dmg"
pkgutil --check-signature "$pkg" > "$tmp/installer"
grep -F '3rd Party Mac Developer Installer:' "$tmp/installer"
pkgutil --expand-full "$pkg" "$tmp/pkg"
app=$(find "$tmp/pkg" -name 'Clean Split.app' -print -quit)
test -s "$app/Contents/embedded.provisionprofile"
check_app "$app" 'Apple Distribution'
codesign --verify --strict "$dmg"
mkdir "$mount"
hdiutil attach -quiet -readonly -nobrowse -mountpoint "$mount" "$dmg"
mounted=true
[[ $(readlink "$mount/Applications") == /Applications ]]
[[ ! -e "$mount/Clean Split.app/Contents/embedded.provisionprofile" ]]
check_app "$mount/Clean Split.app" 'Developer ID Application'
grep -F '(runtime)' "$tmp/details"
