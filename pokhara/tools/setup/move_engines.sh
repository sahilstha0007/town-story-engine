#!/bin/bash
# Move ~/Documents/engines/* -> ~/ai content creation/engines/ and delete env folders (venvs + node_modules)
set -eu
SRC="/home/sahil/Documents/engines"
DST="/home/sahil/ai content creation/engines"
AIC="/home/sahil/ai content creation"
mkdir -p "$DST"

echo "== sizes of env folders in engines before delete"
find "$SRC" -type d \( -name .venv -o -name venv -o -name venv313 -o -name node_modules \) -prune -exec du -sh {} + | sort -h

echo "== deleting env folders in engines"
find "$SRC" -type d \( -name .venv -o -name venv -o -name venv313 -o -name node_modules \) -prune -exec rm -rf {} +

echo "== moving engines"
mv "$SRC"/* "$DST"/
rmdir "$SRC"
ls -la "$DST"

echo "== python venvs elsewhere in ai content creation"
find "$AIC" -path "$DST" -prune -o -type f -name pyvenv.cfg -print 2>/dev/null | while read -r f; do
  d=$(dirname "$f"); echo "deleting venv: $d ($(du -sh "$d" | cut -f1))"; rm -rf "$d"
done

echo "== node_modules left in ai content creation (excluding new engines/)"
find "$AIC" -path "$DST" -prune -o -type d -name node_modules -prune -print 2>/dev/null | while read -r d; do
  echo "  $(du -sh "$d" | cut -f1)  $d"
done

echo "== result"
du -sh "$SRC" "$DST" "$AIC" 2>&1 || true
ls "/home/sahil/Documents"
