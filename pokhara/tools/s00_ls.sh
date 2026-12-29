#!/bin/bash
T=/home/sahil/town-story-engine/pokhara/tmp
for d in base_s1_g base_s3_g base_s5_g s1_v9_g s3_final_g base_s1 base_s3 base_s5 s1_v9 s3_final; do
  echo "== $d: $(ls "$T/$d" 2>/dev/null | tr '\n' ' ' | head -c 200)"
done
echo "== engine s1 proofs:"
ls -la ~/town-story-engine/proofs/realism/s1/
echo "== np.sh:"
cat "$T/np.sh" 2>/dev/null | head -40
