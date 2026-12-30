#!/bin/bash
# Fresh, real-time Shipping run. Keep the save separate from the player's slot.
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-Build/Mac/Clean Split.app}"
tag="earned-$$-$(date +%s)"
report="$HOME/Library/Containers/net.aieat.cleansplit/Data/Library/Application Support/Epic/Overburden/Saved/OreShots/play_keys$tag/play.txt"
echo "$report"
opts=(-OrePlay -OreEarned -OreUnassisted)
if [[ ${FACTORY:-0} == 1 ]]; then opts+=(-OreOwnYard -OreReverse -OreRun); fi
"$app/Contents/MacOS/Overburden-Mac-Shipping" /Game/Maps/Play \
  -game -RenderOffscreen -ForceRes -ResX=1280 -ResY=720 -unattended -nosplash -nosound \
  "${opts[@]}" -OreInquiry -OreNoShot -OreHand=keys \
  -OreFrom=0 -OreTo=200 -OreSeed=4242 -OreSave="$tag" -OreTag="$tag" -ExecCmds="t.MaxFPS 60"
python3 tools/campaign_stalls.py "$report"
grep -F 'no emergency fuel, ore top-ups or rescues' "$report"
grep -F 'first pour covered by mined ore' "$report"
grep -F 'earned campaign complete' "$report"
grep -F 'done, 0 failed' "$report"
if [[ ${FACTORY:-0} == 1 ]]; then grep -F 'all four full orders supplied without sharing' "$report"; fi
