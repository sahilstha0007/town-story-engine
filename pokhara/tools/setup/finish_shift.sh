#!/bin/bash
# Finish the WSL shift: any top-level Windows temp file that mentions pokhara/fewa -> ~/town-story-engine/pokhara/tmp,
# tidy loose files in ~ into archive/backups, then organise ~/town-story-engine/pokhara.
set -u
B=/home/sahil/town-story-engine/pokhara
WIN=/mnt/c/Users/gauta/AppData/Local/Temp/opencode

# 1. remaining top-level temp files mentioning the project (non-recursive!)
grep -l -i "pokhara\|fewa" "$WIN"/* 2>/dev/null | while read -r f; do
  [ -f "$f" ] && mv "$f" "$B/tmp/" && echo "moved $(basename "$f")"
done

# 2. home loose files -> archive/backups (recoverable)
mkdir -p ~/archive/loose-2026-12-29 ~/backups/pokhara-s2-2026-12-29
cd ~
for f in _diag_acc.py _diag_acc2.py _diag_bl.py _diag_flip.py _diag_hairbl.py _diag_head.py _diag_spike.py \
         _fabcal.py _flip.log _headfit.py _part_hair.py _r6prof.py _r6stat.py _seamcal.py _tmp_fit.py \
         exp_cloth.py measure_cloth.py ship_ep2.sh ship_fix.sh ship_lie_sink.sh ship_voice.sh \
         wait_download.sh install_mp.sh blender_render.log; do
  [ -e "$f" ] && mv "$f" ~/archive/loose-2026-12-29/
done
for f in s2_backup_nepalikit.py s2_backup_pokhara_ambience.py s2_backup_sets.py s1_backup; do
  [ -e "$f" ] && mv "$f" ~/backups/pokhara-s2-2026-12-29/
done

# 3. organise ~/town-story-engine/pokhara
bash "$B/organize.sh"
