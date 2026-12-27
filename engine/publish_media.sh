#!/bin/bash
# Publish this week's videos and covers to the "media" branch, replacing last week's, and print their public links.
# Usage: bash engine/publish_media.sh 18 19 20
set -e
R=$(cd "$(dirname "$0")/.." && pwd); T=$(mktemp -d); U=$(git -C "$R" remote get-url origin)
git -C "$T" init -q -b media; git -C "$T" config user.name "$(git -C "$R" config user.name || echo CabinFacts)"; git -C "$T" config user.email "$(git -C "$R" config user.email || echo noreply@anthropic.com)"
for n in "$@"; do cp "$R"/out/cabinfacts-$n-*.mp4 "$R"/out/cover-$n-*.png "$T"/; done
git -C "$T" add -A; git -C "$T" commit -q -m "Media for videos $*"; git -C "$T" push -q -f "$U" media
SHA=$(git -C "$T" rev-parse HEAD)
for f in "$T"/*; do echo "https://raw.githubusercontent.com/luisclgarcia/cabinfacts-media/$SHA/$(basename "$f")"; done
