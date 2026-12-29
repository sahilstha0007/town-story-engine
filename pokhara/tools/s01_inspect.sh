#!/bin/bash
cd ~/town-story-engine || exit 1
echo "== assets/textures root"
ls -la assets/textures | head -40
echo "== assets/textures/flow peek"
ls assets/textures/flow | head -60
echo "== sets.py _tex_paths + box_tex_mat head"
sed -n '504,560p' bounce/render/sets.py
echo "== LICENSES.md"
cat assets/textures/LICENSES.md 2>/dev/null | head -40
echo "== grep kinds used"
grep -rhoE 'box_tex_mat\([^)]*kind="[a-z_]+"|box_tex_mat\("[^"]+", *"[a-z_]+"' bounce/render | sort | uniq -c | head -30
grep -rhoE 'box_tex_mat\("[^"]+", *"[a-z_]+"|tex_mat\("[^"]+", *"[a-z_]+"' bounce/render/setlib/pokhara_ambience.py bounce/render/nepalikit.py | sort | uniq -c
