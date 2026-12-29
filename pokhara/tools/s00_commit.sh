#!/bin/bash
set -e
cd ~/town-story-engine
git add bounce/render/sets.py proofs/realism/s2
git add -f bounce/render/nepalikit.py bounce/render/setlib/pokhara_ambience.py
echo "== staged"
git diff --cached --stat
echo "== staged file list"
git diff --cached --name-only
if git diff --cached --name-only | grep -qE 'avatars|CHARACTERS|LOOKISM|SAHIL|proplib|settings.json|tools/'; then
  echo "UNRELATED FILE STAGED - abort"; exit 1
fi
git commit -q -m "pokhara realism S00: box-projected materials, real palette, lake mat (S2)"
git log --oneline -2
echo "== after"
git status --short bounce/render proofs | head
