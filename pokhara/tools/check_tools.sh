#!/bin/bash
# Syntax-check every tool script in ~/town-story-engine/pokhara/tools (shell + python) and run the audit report once.
set -u
D=/home/sahil/town-story-engine/pokhara/tools
for f in "$D"/*.sh; do
  if bash -n "$f"; then echo "ok  $(basename "$f")"; else echo "BAD $(basename "$f")"; fi
done
for f in "$D"/*.py; do
  if python3 -m py_compile "$f"; then echo "ok  $(basename "$f")"; else echo "BAD $(basename "$f")"; fi
done
echo "== audit report read/write check"
python3 "$D/s_audit_report.py" | head -3
