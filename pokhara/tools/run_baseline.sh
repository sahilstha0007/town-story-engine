#!/bin/bash
cd ~/town-story-engine || exit 1
rm -rf /home/sahil/town-story-engine/pokhara/tmp/base_
for spec in "0 12 s1" "1 20 s3" "1 82 s5"; do
  set -- $spec
  out=/home/sahil/town-story-engine/pokhara/tmp/base_$3
  rm -rf "$out"
  t0=$(date +%s%N)
  SEG=$1 python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 --frames $2-$2 --quality preview --sheet-only --out "$out" > /tmp/base_$3.log 2>&1
  t1=$(date +%s%N)
  echo "$3 seg=$1 frame=$2 ms=$(( (t1-t0)/1000000 )) $(ls $out/frames 2>/dev/null | tr '\n' ' ')"
done
ls -la /home/sahil/town-story-engine/pokhara/tmp/renders/base_s1/frames /home/sahil/town-story-engine/pokhara/tmp/renders/base_s3/frames /home/sahil/town-story-engine/pokhara/tmp/renders/base_s5/frames 2>&1
