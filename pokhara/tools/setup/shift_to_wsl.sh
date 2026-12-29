#!/bin/bash
# Move Pokhara program files (plans + temp scripts/proofs) from Windows into WSL: ~/town-story-engine/pokhara/{plan,tmp,proofs}
set -eu
WIN=/home/sahil/town-story-engine/pokhara/tmp
PLAN=/mnt/c/Users/gauta/.opencode/plan
BASE=/home/sahil/town-story-engine/pokhara
mkdir -p "$BASE"/{plan,tmp,proofs,notes}

echo "== plan docs"
mv "$PLAN"/POKHARA_* "$PLAN"/pokhara-* "$BASE/plan/"
ls "$BASE/plan" | wc -l

echo "== temp: pokhara-named files/dirs"
shopt -s nullglob
mv "$WIN"/pokhara* "$BASE/tmp/" 2>/dev/null || true
for f in "$WIN"/s00* "$WIN"/s01* "$WIN"/s2_* "$WIN"/s_audit* "$WIN"/swatch* "$WIN"/base_s* "$WIN"/run_s2* "$WIN"/s1_*.sh "$WIN"/optional* ; do
  [ -e "$f" ] && mv "$f" "$BASE/tmp/"
done
echo "== temp: files that mention pokhara"
grep -rl -i "pokhara\|fewa\|s01_" "$WIN" --include=*.py --include=*.sh --include=*.md --include=*.txt 2>/dev/null | while read -r f; do
  mv "$f" "$BASE/tmp/" 2>/dev/null || true
done

echo "== workspace pokhara-25d docs -> notes (copy, canonical stays here)"
cp -r "/mnt/c/Users/gauta/Documents/Default Project/videos/projects/best-place-in-town/pokhara-25d/." "$BASE/notes/" 2>/dev/null || true

echo "== fix hardcoded paths"
grep -rl "/home/sahil/town-story-engine/pokhara/tmp" "$BASE/tmp" --include=*.py --include=*.sh 2>/dev/null | while read -r f; do
  sed -i 's#/home/sahil/town-story-engine/pokhara/tmp#/home/sahil/town-story-engine/pokhara/tmp#g' "$f"
done

echo "== result"
du -sh "$BASE"/* | sort -k2
ls "$BASE/tmp" | wc -l
echo "tmp leftovers matching pokhara on Windows:"
ls "$WIN" 2>/dev/null | grep -ci "pokhara\|^s0[01]\|^s_audit" || true
