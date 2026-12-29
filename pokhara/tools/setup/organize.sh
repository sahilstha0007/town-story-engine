#!/bin/bash
# Organise ~/town-story-engine/pokhara after shift_to_wsl.sh: top-level folders + tools/ + tmp/logs + README.
set -eu
B=/home/sahil/town-story-engine/pokhara
mkdir -p "$B"/{plan,notes,tools,proofs,tmp/logs,tmp/renders}

# tools: reusable scripts (stay runnable from anywhere; they reference /home/sahil/town-story-engine/pokhara/tmp)
cd "$B/tmp"
for f in s_audit.py s_audit_report.py s01.sh s01_grade.sh s01_fallback.sh s01_swatch.py s01_compose.py s01_ab.py \
         s01_download.py s01_recomp.py s01_lic.py s01_meta.py s01_inspect.sh s01_read.sh \
         s00.sh s00_proof.py s00_commit.sh s00_prep.sh s00_logs.sh s00_ls.sh s2_diff.py s2_sheet.py s2_side.sh \
         run_s2.sh run_s2f.sh run_look.sh run_baseline.sh make_s1_proofs.py measure_all.py; do
  [ -f "$f" ] && mv "$f" "$B/tools/$f"
done
# tools may sit one level up now -> their relative /tmp references still point at $B/tmp
sed -i 's#/home/sahil/town-story-engine/pokhara/tmp#/home/sahil/town-story-engine/pokhara/tmp#g' "$B"/tools/* 2>/dev/null || true

# logs
for f in "$B/tmp"/*.log; do [ -e "$f" ] && mv "$f" "$B/tmp/logs/"; done

# proof mirrors: engine proofs -> ~/town-story-engine/pokhara/proofs (canonical mirror for the user)
if [ -d ~/town-story-engine/proofs/realism ]; then
  cp -r ~/town-story-engine/proofs/realism/. "$B/proofs/"
fi

# old stray 'pokhara' dir inside tmp (if any) -> tmp/archive
[ -d "$B/tmp/pokhara" ] && mv "$B/tmp/pokhara" "$B/tmp/archive_pokhara"

echo "== tree (depth 1-2)"
ls -la "$B"
echo "== tools"; ls "$B/tools"
echo "== tmp dirs"; find "$B/tmp" -maxdepth 1 -type d | sort | sed "s#$B/tmp#.#"
echo "== tmp file count"; ls "$B/tmp" | wc -l
du -sh "$B"/* | sort -k2
