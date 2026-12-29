#!/bin/bash
cd ~/town-story-engine || exit 1
T=/home/sahil/town-story-engine/pokhara/tmp
rm -rf "$T/renders/s01_swatch_g"
python3 bounce/tools/grade.py "$T/renders/s01_raw/frames" "$T/renders/s01_swatch_g" --preset vivid 2>&1 | tail -2
ls -la "$T/renders/s01_swatch_g"
