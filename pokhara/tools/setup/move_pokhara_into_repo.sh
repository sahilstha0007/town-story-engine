#!/bin/bash
# Move ~/town-story-engine/pokhara workdir into the engine repo as ~/town-story-engine/pokhara (gitignored) and fix paths.
set -eu
OLD=/home/sahil/town-story-engine/pokhara
NEW=/home/sahil/town-story-engine/pokhara
REPO=/home/sahil/town-story-engine

[ -d "$OLD" ] || { echo "already moved?"; exit 0; }
mv "$OLD" "$NEW"

# path references in tools/README/plans
grep -rl "/home/sahil/town-story-engine/pokhara" "$NEW" --include=*.py --include=*.sh --include=*.md --include=*.json 2>/dev/null \
  | while read -r f; do sed -i 's#/home/sahil/town-story-engine/pokhara#/home/sahil/town-story-engine/pokhara#g' "$f"; done
grep -rl '~/town-story-engine/pokhara' "$NEW" --include=*.py --include=*.sh --include=*.md --include=*.json 2>/dev/null \
  | while read -r f; do sed -i 's#~/town-story-engine/pokhara#~/town-story-engine/pokhara#g' "$f"; done

# keep it out of git
if ! grep -qx "pokhara/" "$REPO/.gitignore"; then
  printf '\n# local Pokhara place workdir (plans/notes/tools/scratch)\npokhara/\n' >> "$REPO/.gitignore"
fi

echo "== git check"
cd "$REPO"
git check-ignore -v pokhara/plan/POKHARA_25D_REALISM_PLAN.md || true
git status --short | grep -i "pokhara\|gitignore" | head -5 || true

echo "== tools check"
python3 "$NEW/tools/setup/update_plan_paths.py" 2>/dev/null || true
bash "$NEW/tools/check_tools.sh" | tail -4

echo "== result"
ls -d /home/sahil/town-story-engine/pokhara 2>&1 || true
du -sh "$NEW"
ls "$NEW"
