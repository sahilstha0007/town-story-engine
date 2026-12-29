#!/bin/bash
# usage: run_look.sh <seg> <frame> <tag> [extra args...]
cd ~/town-story-engine || exit 1
SEG=$1; FR=$2; TAG=$3; shift 3
OUT=/home/sahil/town-story-engine/pokhara/tmp/$TAG
rm -rf "$OUT"
t0=$(date +%s%N)
SEG=$SEG python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 --frames $FR-$FR --quality preview --sheet-only --out "$OUT" "$@" > /tmp/$TAG.log 2>&1
rc=$?
t1=$(date +%s%N)
echo "tag=$TAG seg=$SEG frame=$FR rc=$rc ms=$(( (t1-t0)/1000000 ))"
ls "$OUT/frames" 2>/dev/null
if [ $rc -ne 0 ]; then tail -25 /tmp/$TAG.log; fi
