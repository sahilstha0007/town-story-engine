#!/bin/bash
T=/home/sahil/town-story-engine/pokhara/tmp
for t in s00_s1 s00_s3 s00_s4 s00_s6; do
  echo "== $t ($(wc -l < "$T/$t.log") lines)"
  grep -iE "missing|not found|no such|warn|error|traceback|fallback" "$T/$t.log" | head -6
done
