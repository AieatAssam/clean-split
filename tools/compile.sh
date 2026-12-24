#!/bin/bash
# Compile the editor module; prints only problems and the result.
cd "$(dirname "$0")/.." || exit 1; export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
"/Users/Shared/Epic Games/UE_5.9/Engine/Build/BatchFiles/Mac/Build.sh" OverburdenEditor Mac Development -project="$PWD/Game/Overburden.uproject" -waitmutex 2>&1 | grep -E "error|warning|Result|deprecated" | sort -u | cut -c1-260 | head -40
