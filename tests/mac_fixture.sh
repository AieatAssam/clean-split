#!/bin/bash
# Exercise nested signing and packaging without using any Unreal assets.
set -euo pipefail
app='Build/Mac/Clean Split.app'
[[ ! -e "$app" ]]
mkdir -p "$app/Contents/MacOS" "$app/Contents/Frameworks"
lib="$app/Contents/Frameworks/libCheck.dylib"
echo 'int check(void) { return 0; }' | clang -dynamiclib -x c - -o "$lib"
echo 'int main(void) { return 0; }' | clang -x c - -o "$app/Contents/MacOS/Check"
info="$app/Contents/Info.plist"
plutil -create xml1 "$info"
plutil -insert CFBundleExecutable -string Check "$info"
plutil -insert CFBundlePackageType -string APPL "$info"
plutil -insert CFBundleIdentifier -string net.aieat.cleansplit "$info"
tools/bump_version.sh --stamp "$info"
ent=$(mktemp)
trap 'rm -f "$ent"' EXIT
plutil -create xml1 "$ent"
plutil -insert 'com\.apple\.security\.app-sandbox' -bool YES "$ent"
codesign -fs - "$lib"
codesign -fs - --entitlements "$ent" "$app"
codesign --verify --strict --deep "$app"
