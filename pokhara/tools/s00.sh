#!/bin/bash
# S00 gate renders: solo sequential, post grass-cone removal. 540x960, 8 spp, dus_real + cinematic_real.
set -u
T=/home/sahil/town-story-engine/pokhara/tmp
R=$T/renders
L=$T/logs
cd ~/town-story-engine || exit 1
run() { # seg frame tag
  local seg=$1 fr=$2 tag=$3
  local OUT=$R/$tag
  rm -rf "$OUT" "$R/${tag}_g"; mkdir -p "$R/${tag}_g"
  local t0=$(date +%s%N)
  SEG=$seg python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 \
    --frames $fr-$fr --quality preview --sheet-only --out "$OUT" --look dusk_real --style cinematic_real > "$L/${tag}.log" 2>&1
  local rc=$? t1=$(date +%s%N)
  echo "tag=$tag seg=$seg frame=$fr rc=$rc ms=$(( (t1-t0)/1000000 ))"
  if [ $rc -ne 0 ]; then tail -25 "$L/${tag}.log"; return; fi
  python3 bounce/tools/grade.py "$OUT/frames" "$R/${tag}_g" --preset vivid > /dev/null 2>&1
  echo "  graded -> $R/${tag}_g/$(ls "$R/${tag}_g" | head -1)"
  grep -iE 'warn|missing|error|not found|traceback' "$L/${tag}.log" | grep -viE 'no warning|0 warn' | head -8
}
run 0 12 s00_s1
run 1 20 s00_s3
run 1 48 s00_s4
run 2 24 s00_s6
echo ALLDONE
