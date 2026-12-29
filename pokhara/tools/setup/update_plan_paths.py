"""Apply the WSL-move edits to the master plan + S01 status."""
p = "/home/sahil/town-story-engine/pokhara/plan/POKHARA_25D_REALISM_PLAN.md"
s = open(p).read()
old1 = "Date: 2026-12-29 · Status: **active** — S00 done (`08fee40`), S01 done (`71d5b63`); whole-place baseline measured before building: `videos/projects/best-place-in-town/pokhara-25d/MEASURE_2026-12-29.md` (+ `measure_sets.py`, re-run after each section). Next: S03 big lake. S01–S16 as planned."
new1 = "Date: 2026-12-29 · Status: **active** — S00 done (`08fee40`), S01 done (`71d5b63`); whole-place baseline measured before building: `~/town-story-engine/pokhara/notes/MEASURE_2026-12-29.md` (+ `tmp/audit/pokhara_audit.json`, re-run `tools/s_audit.py` after each section). **Work dir moved to WSL `~/town-story-engine/pokhara/`** (2026-12-29): `plan/ notes/ proofs/ tools/ tmp/`, see `~/town-story-engine/pokhara/README.md`. Next: S03 big lake (real Phewa Tal via MapAnything/DEM). S01–S16 as planned."
old2 = "6. **Shell:** PowerShell here-strings into `wsl bash -c` eat variables/`&`. Write scripts to `C:\\Users\\gauta\\AppData\\Local\\Temp\\opencode\\` (WSL `/mnt/c/...`) and run them."
new2 = "6. **Shell:** everything runs in WSL now. Tool scripts live in `~/town-story-engine/pokhara/tools/`, scratch/renders/logs in `~/town-story-engine/pokhara/tmp/{renders,logs,audit}/`, plans in `~/town-story-engine/pokhara/plan/`, notes in `~/town-story-engine/pokhara/notes/`, proof mirror in `~/town-story-engine/pokhara/proofs/`. Do not write new temp scripts to Windows."
old3 = "Engine: WSL Debian `~/town-story-engine` (git; HEAD `b68a1c7`), Blender 4.3.2 local, EEVEE Next."
new3 = "Engine: WSL Debian `~/town-story-engine` (git; HEAD `71d5b63`), Blender 4.3.2 local (plus standalone 5.0.1 at `~/blender`, 5.3.1 at `~/blender-5.3.1`), EEVEE Next."
for o, n in ((old1, new1), (old2, new2), (old3, new3)):
    assert o in s, "missing: " + o[:50]
    s = s.replace(o, n)
open(p, "w").write(s)

p1 = "/home/sahil/town-story-engine/pokhara/plan/POKHARA_S01_TEXTURES.md"
a = open(p1).read()
o = "Status: planned · Depends on: S00 · Commit: `pokhara realism S01: PBR texture library + Flow tiles`"
assert o in a
a = a.replace(o, "Status: **done `71d5b63`** · Depends on: S00 · Commit: `pokhara realism S01: PBR texture library + Flow tiles`")
open(p1, "w").write(a)
print("plan updated")
