#!/bin/bash
T=/home/sahil/town-story-engine/pokhara/tmp
R=$T/run_look.sh
bash $R 0 12 s2_s1 --look dusk_real --style cinematic_real &
p1=$!
bash $R 1 20 s2_s3 --look dusk_real --style cinematic_real &
p2=$!
bash $R 2 24 s2_s6 --look dusk_real --style cinematic_real &
p3=$!
wait $p1 $p2 $p3
for t in s2_s1 s2_s3 s2_s6; do
  rm -rf "$T/${t}_g"; mkdir -p "$T/${t}_g"
  python3 ~/town-story-engine/bounce/tools/grade.py "$T/$t/frames" "$T/${t}_g" --preset vivid >/dev/null
done
echo graded
