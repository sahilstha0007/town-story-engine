#!/bin/bash
cd ~/town-story-engine || exit 1
sed -n '560,800p' bounce/render/sets.py
echo "==================== NEPALIKIT"
sed -n '1,120p' bounce/render/nepalikit.py
