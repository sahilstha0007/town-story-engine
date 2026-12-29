#!/bin/bash
# Final tidy of ~/town-story-engine/pokhara: fix tool paths, group stray tmp files, move setup scripts into tools.
set -u
B=/home/sahil/town-story-engine/pokhara
mkdir -p "$B/tmp/old-scripts" "$B/tmp/audit"

# fix hardcoded Windows temp paths in any script that still has them
grep -rl "/mnt/c/Users/gauta/AppData/Local/Temp/opencode" "$B/tools" "$B/tmp" --include=*.py --include=*.sh 2>/dev/null \
  | while read -r f; do sed -i 's#/mnt/c/Users/gauta/AppData/Local/Temp/opencode#/home/sahil/town-story-engine/pokhara/tmp#g' "$f"; done

# stray scripts from older sessions -> tmp/old-scripts
cd "$B/tmp"
for f in bisect2.sh bisect.sh chk1.sh chk2.sh detcheck.sh edit_pa2.py edit_pa.py finalize_s1.sh ma_commons.sh \
         make_old.py ma_list_commons.py oldcheck2.sh oldcheck3.sh oldcheck4.sh oldcheck.sh palette_cmp.py \
         patch_s1.py shift_to_wsl.sh smoke_houses2.sh smoke_houses3.sh smoke_houses4.sh smoke_houses.sh smoke_places1.sh; do
  [ -e "$f" ] && mv "$f" old-scripts/
done

# audit artefacts -> tmp/audit ; setup scripts -> tools
for f in pokhara_audit.json s_audit_sum.md s_audit_sum.py; do [ -e "$B/tmp/$f" ] && mv "$B/tmp/$f" "$B/tmp/audit/"; done
for f in s01_tile_sheet.jpg s2_ab.jpg s2_crops.jpg; do [ -e "$B/tmp/$f" ] && mv "$B/tmp/$f" "$B/tmp/audit/"; done
mv "$B"/*.sh "$B/tools/" 2>/dev/null || true

# render dirs stay put but group into tmp/renders (tools read $T/sXX_* — update them)
cd "$B/tmp"
for d in base_s1 base_s1_g base_s3 base_s3_g base_s5 base_s5_g s00_proof s00_s1 s00_s1_g s00_s3 s00_s3_g s00_s4 s00_s4_g s00_s6 s00_s6_g \
         s01_proof s01_raw s01_s1 s01_s1_g s01_s3 s01_s3_g s01_s4 s01_s4_g s01_s6 s01_s6_g s01_swatch_g \
         s2_s1 s2_s1_g s2_s3 s2_s3_g s2_s4 s2_s4_g s2_s6 s2_s6_g; do
  [ -d "$d" ] && mv "$d" renders/
done
# tools: point render outputs at tmp/renders
grep -rl '/home/sahil/town-story-engine/pokhara/tmp/renders/s0\|/home/sahil/town-story-engine/pokhara/tmp/renders/s2_\|/home/sahil/town-story-engine/pokhara/tmp/renders/base_s\|\$T/renders/s0\|\$T/\${tag}\|\$T/\$tag' "$B/tools" --include=*.py --include=*.sh 2>/dev/null \
  | while read -r f; do
      sed -i -e 's#/home/sahil/town-story-engine/pokhara/tmp/\(s0\|s2_\|base_s\)#/home/sahil/town-story-engine/pokhara/tmp/renders/\1#g' \
             -e 's#\$T/\(s0[0-9a-z_]*\|s2_[0-9a-z_]*\|base_s[0-9a-z_]*\)#$T/renders/\1#g' "$f"
    done
echo "== top"; ls -la "$B"
echo "== tmp"; ls -p "$B/tmp"
echo "== tools"; ls "$B/tools" | tr '\n' ' '; echo
echo "== size"; du -sh "$B"/*
