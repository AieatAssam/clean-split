#!/bin/bash
# Stage a tested local Unreal app for the manual GitHub signing workflow.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
    verify)
        exec gh workflow run mac-release.yml -R AieatAssam/clean-split --ref main \
            -f route=verify -f revision="$(gh api repos/AieatAssam/clean-split/commits/main --jq .sha)" ;;
    dmg|testflight) ;;
    *) echo "Usage: tools/stage_mac.sh verify|dmg|testflight" >&2; exit 2 ;;
esac
repo=AieatAssam/clean-split
sha=$(git rev-parse HEAD)
[[ -z $(git status --porcelain) && $(gh api "repos/$repo/commits/main" --jq .sha) == "$sha" ]] ||
    { echo 'Commit and push the tested revision to main first.' >&2; exit 1; }
version=$(tools/bump_version.sh --current)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
app="$PWD/Build/Mac/Clean Split.app"
python3 tools/mac_inputs.py "$app/Contents/Info.plist"
codesign --verify --deep --strict "$app"
ln -s "$app" "$tmp/Clean Split.app"
codesign -d --entitlements - --xml "$app" > "$tmp/sandbox.plist" 2>/dev/null
python3 tools/store_sign.py "$tmp" "$version"
ditto -c -k --keepParent "$app" "$tmp/input.zip"
digest=$(shasum -a 256 "$tmp/input.zip" | awk '{print $1}')
stage="stage-$version-$1-${digest:0:12}"
gh release create "$stage" "$tmp/input.zip" -R "$repo" --draft --target "$sha" \
    --title "PRIVATE BUILD INPUT $stage" --notes "Never publish. Temporary signing input."
gh workflow run mac-release.yml -R "$repo" --ref main -f route="$1" -f digest="$digest" -f revision="$sha"
