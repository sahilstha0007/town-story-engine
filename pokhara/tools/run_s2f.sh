#!/bin/bash
# S2 solo timings (sequential) + final frames for shots 1, 3, 6
set -u
T=/home/sahil/town-story-engine/pokhara/tmp
R=$T/run_look.sh
bash $R 0 12 s2f_s1 --look dusk_real --style cinematic_real
bash $R 1 20 s2f_s3 --look dusk_real --style cinematic_real
bash $R 2 24 s2f_s6 --look dusk_real --style cinematic_real
for t in s2f_s1 s2f_s3 s2f_s6; do
  rm -rf "$T/${t}_g"; mkdir -p "$T/${t}_g"
  python3 ~/town-story-engine/bounce/tools/grade.py "$T/$t/frames" "$T/${t}_g" --preset vivid >/dev/null
done
echo graded
