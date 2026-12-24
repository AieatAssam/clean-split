#!/bin/sh
# Convert concept PNGs to web JPEGs for the design bible.
cd "$(dirname "$0")/.." && mkdir -p bible/img
for f in art/concepts/*.png; do n=$(basename "$f" .png); [ "bible/img/$n.jpg" -nt "$f" ] || sips -s format jpeg -s formatOptions 82 "$f" --out "bible/img/$n.jpg" >/dev/null; done
