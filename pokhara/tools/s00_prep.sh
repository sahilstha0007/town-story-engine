#!/bin/bash
cd ~/town-story-engine || exit 1
echo "== relevant status"
git status --short bounce/render/sets.py bounce/render/nepalikit.py bounce/render/setlib/pokhara_ambience.py proofs/realism bounce/clips/pokhara_ambience
echo "== sets.py diff defs"
git diff bounce/render/sets.py | grep -E '^@@|^[+-]def |^[+-]    def ' | head -30
echo "== sets.py backup identical?"
cmp -s bounce/render/sets.py ~/s2_backup_sets.py && echo sets-same || echo sets-DIFF
cmp -s bounce/render/nepalikit.py ~/s2_backup_nepalikit.py && echo nepalikit-same || echo nepalikit-DIFF
cmp -s bounce/render/setlib/pokhara_ambience.py ~/s2_backup_pokhara_ambience.py && echo amb-same-vs-backup-pre-tuft-edit || echo amb-changed-since-backup
echo "== nepalikit/ambience head"
git log --oneline -1 -- bounce/render/nepalikit.py bounce/render/setlib/pokhara_ambience.py | head -2
echo "== workspace proofs mirror"
ls "/mnt/c/Users/gauta/Documents/Default Project/videos/projects/best-place-in-town/pokhara-25d/proofs" 2>/dev/null
ls "/mnt/c/Users/gauta/Documents/Default Project/videos/projects/best-place-in-town/pokhara-25d/proofs/realism" 2>/dev/null
echo "== line counts"
wc -l bounce/render/sets.py bounce/render/nepalikit.py bounce/render/setlib/pokhara_ambience.py
