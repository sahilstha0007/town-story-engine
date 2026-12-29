#!/bin/bash
# S01 gate: missing-family fallback. Temporarily hide plaster_col.jpg, render the swatch wall (must come out
# flat-tinted, no magenta / no crash), restore the file, verify bytes identical.
set -u
T=/home/sahil/town-story-engine/pokhara/tmp
R=$T/renders
L=$T/logs
TEX=~/town-story-engine/assets/textures
BEFORE=$(md5sum "$TEX/plaster_col.jpg" | cut -d' ' -f1)
mv "$TEX/plaster_col.jpg" "$TEX/plaster_col.jpg.hidden"
trap 'mv "$TEX/plaster_col.jpg.hidden" "$TEX/plaster_col.jpg" 2>/dev/null' EXIT
mkdir -p "$R/fb_raw/frames"
cp "/home/sahil/town-story-engine/pokhara/tools/s01_swatch.py" /tmp/s01_swatch.py
timeout 300 blender -b --python /tmp/s01_swatch.py -- "$R/fb_raw/frames/0001.png" 2>&1 | grep -E "SWATCH-DONE|Traceback|rror:" | head -5
mv "$TEX/plaster_col.jpg.hidden" "$TEX/plaster_col.jpg"
AFTER=$(md5sum "$TEX/plaster_col.jpg" | cut -d' ' -f1)
echo "restored md5 match: $([ "$BEFORE" = "$AFTER" ] && echo yes || echo NO)"
rm -rf "$R/fb_g"; mkdir -p "$R/fb_g"
cd ~/town-story-engine && python3 bounce/tools/grade.py "$R/fb_raw/frames" "$R/fb_g" --preset vivid 2>&1 | tail -1
