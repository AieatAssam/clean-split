#!/bin/zsh
# pack.sh: build the app players get, at "Build/Mac/Clean Split.app". The previous one is kept beside it as "Clean Split before.app".
# Always a Shipping build: a Development build now and then crashes half a second after launch, in Unreal's own memory tracker.
set -e; R="${0:A:h:h}"; E="${UE:-/Users/Shared/Epic Games/UE_5.9}/Engine"; L="$R/Game/Saved/pack.log"; mkdir -p "$R/Game/Saved" "$R/Build/Mac"; T="$(mktemp -d)"
version=$("$R/tools/bump_version.sh" "$@")
inputs=$(python3 "$R/tools/mac_inputs.py")
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
"$E/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$R/Game/Overburden.uproject" -noP4 -utf8output -unattended -platform=Mac -clientconfig=Shipping -build -cook -map=/Game/Maps/Play -stage -pak -package > "$L" 2>&1 &&
grep -q "BUILD SUCCESSFUL" "$L" || { grep -E "error:|ERROR" "$L" | sort -u | head -20; echo "The build failed. See $L"; exit 1; }
SRC="$R/Game/Saved/StagedBuilds/Mac/Overburden-Mac-Shipping.app"; D="$R/Build/Mac/Clean Split.app"; OLD="$R/Build/Mac/Clean Split before.app"
[[ -d "$SRC" ]] || { echo "No app came out of the build. See $L"; exit 1; }
[[ "$inputs" == "$(python3 "$R/tools/mac_inputs.py")" ]] || { echo "Game inputs changed during packaging"; exit 1; }
plutil -replace CleanSplitInputs -string "$inputs" "$SRC/Contents/Info.plist"
if [[ -d "$D" ]]; then [[ -d "$OLD" ]] && rm -r "$OLD"; mv "$D" "$OLD"; fi; mv "$SRC" "$D"
codesign -d --entitlements - --xml "$D" 2>/dev/null > "$T/ent.plist"; plutil -remove 'com\.apple\.security\.get-task-allow' "$T/ent.plist" 2>/dev/null || true
"$R/tools/bump_version.sh" "$version" --stamp "$D/Contents/Info.plist"; codesign --force --sign - --entitlements "$T/ent.plist" "$D" 2>/dev/null; codesign --verify --strict --deep "$D"; echo "Built $D"
