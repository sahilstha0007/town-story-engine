#!/bin/bash
# S2 gate side renders: (1) old tex_mat path on a non-Pokhara set, HEAD sets.py vs S2 sets.py;
# (2) S2 shot 4 frame 48 (brick house row) for brick crops; (3) solo frame timing for s2 s1.
set -u
REPO=~/town-story-engine
T=/home/sahil/town-story-engine/pokhara/tmp
cd $REPO || exit 1
cp bounce/render/sets.py $T/_cur_sets.py
restore() { cp $T/_cur_sets.py bounce/render/sets.py; }
trap restore EXIT

run_np() {  # $1 tag
  local OUT=$T/$1
  rm -rf "$OUT"
  local t0=$(date +%s%N)
  SET=rooftop_sunset python3 bounce/run.py bounce/scenes/settest.py --fps 24 --res 540x960 --samples 8 \
    --frames 1-1 --quality preview --sheet-only --out "$OUT" > "$T/np_$1.log" 2>&1
  local rc=$?; local t1=$(date +%s%N)
  echo "np $1 rc=$rc ms=$(( (t1-t0)/1000000 ))"
  ls "$OUT" 2>/dev/null | head
  find "$OUT" -name '*.png' | head -3
}

git show HEAD:bounce/render/sets.py > bounce/render/sets.py
run_np old_np_head
restore
run_np new_np_s2

# brick shot seg1 frame 48 (S2, current files)
echo "=== S2 shot4 f48"
OUT=$T/s2_s4
rm -rf "$OUT"
t0=$(date +%s%N)
SEG=1 python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 \
  --frames 48-48 --quality preview --sheet-only --out "$OUT" --look dusk_real --style cinematic_real > "$T/s2_s4.log" 2>&1
rc=$?; t1=$(date +%s%N)
echo "s2_s4 rc=$rc ms=$(( (t1-t0)/1000000 ))"
ls "$OUT/frames" 2>/dev/null
tail -5 "$T/s2_s4.log"
