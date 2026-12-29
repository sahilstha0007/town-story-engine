# S00 — Materials foundation: finish and commit S2

Status: **done** — commit `08fee40` (2026-12-29). Gate: 4 solo frames 16.99–20.63 s (0.39–0.53× S1, well under +25 %); old-path `classroom`/`maze_exit` maxdiff 0; proofs in `proofs/realism/s2/` (`REPORT.md`, `ab_sheet.jpg`, `crops.jpg`) + workspace mirror.
Depends on: — · Commit: `pokhara realism S00: box-projected materials, real palette, lake mat (S2)`
Proofs: `proofs/realism/s2/` (and workspace mirror `videos/projects/best-place-in-town/pokhara-25d/proofs/realism/s2/`)

## Already in the working tree (uncommitted, syntax-checked)

- `bounce/render/sets.py`
  - `_tex_paths(kind)`: resolves `<kind>_col.jpg` then `<kind>.jpg` in `assets/textures` and `flow/`; same for `_nrm`.
  - `box_tex_mat(name, kind, tile=3.0, tint="#ffffff", tint_mix=0.0, bright=1.0, rough=0.8, normal=0.5, grime=0.0, grime_color="#2a2119", grime_height=1.4, sharp=8.0, spec=0.35, metal=0.0, rough_var=0.06)`: tri-planar box projection (Geometry normal → abs → power weights → 3 scaled projections mixed), optional grime toward `z=0`, roughness noise, tri-planar tangent normals swizzled per axis added to geometry normal; flat tint fallback when a family is missing. No NormalMap node (merged batches have no UVs).
  - `lake_mat(name="lake", deep="#123a47", shallow="#2b6268", rough_far=0.07, rough_near=0.30, shore_y=-11.5, falloff=22.0, bump=0.16)`: world-y shore mask + noise patches drive colour and roughness, noise bump, spec 0.5.
  - `tex_mat()` untouched.
- `bounce/render/nepalikit.py` (untracked file → `git add -f`)
  - `_plaster(name, color, tile=3.0, rough=0.86, normal=0.22, grime=0.26)`.
  - `materials(pfx, real=False)`: `real=True` returns box-projected palette (brick, stone, slate, plaster colours white/ochre/teal/rose/sand, tile, timber, dark, wood, gold, win, winlit, mari1/mari2, red/blue/green); default `real=False` branch unchanged.
- `bounce/render/setlib/pokhara_ambience.py` (untracked file → `git add -f`)
  - `NM = nep_mats("amb", real=True)`; box-projected `sand`, `stone`, `lightstone`, `wood`, `darkwood`, `white`, `slate`, `tin`; `lake_mat("amb_lake")`; grass `tex_mat` tint `#7c8f5e` mix 0.38; tufts 120→ removed (cones deleted after last render, only wildflowers remain: 6 per colour, radius 0.055); backdrops/houses/stall/lamps/boats/Bullet/paragliders/cows/motes unchanged.
- Backups: `~/s2_backup_sets.py`, `~/s2_backup_nepalikit.py`, `~/s2_backup_pokhara_ambience.py`.

## Do

1. **Render current state (post cone-removal), solo, sequential** — shots 1 f12, 3 f20, 4 f48, 6/f24; record ms for each:
   `SEG=<i> python3 bounce/run.py bounce/clips/pokhara_ambience/story.py --fps 24 --res 540x960 --samples 8 --frames N-N --quality preview --sheet-only --out <out> --look dusk_real --style cinematic_real`
   then grade each with `python3 bounce/tools/grade.py <in> <out>_g --preset vivid`.
2. **Grade the crops** (raw + graded): brick/slate normal read, wall-base grime, stone plinth, painted plaster colours, lake depth/roughness variation, no magenta. Tune if plastic/flat:
   - brick/slate `normal` 0.6–0.8 and `grime` 0.25–0.35 at wall bases;
   - keep plaster rough 0.85–0.9 and tint mixes ≤ 0.6 so wall identity stays (teal shop, ochre ghar, rose shop, white ghar);
   - if water reads flat, leave deeper water work to S04 — S00 only needs the depth/roughness gradient visible.
3. **Old-path checks (already done once, re-confirm after any tweak):**
   - non-Pokhara sets `classroom` and `maze_exit` (`SET=<name> settlest.py --frames 1-1`) with HEAD `sets.py` vs S2 `sets.py`: pixel diff max 0.
   - `nepalikit.materials(pfx)` default branch unchanged (code diff only adds `real=False` branch).
4. **Write proofs** `proofs/realism/s2/`: `REPORT.md` (timings, diff results, what changed), `ab_sheet.jpg` (S1 vs S2 for shots 1, 3, 6), `crops.jpg` (brick, slate+plaster, stone/grime, lake). JPEG only.
5. **Commit** only: `bounce/render/sets.py`, `bounce/render/nepalikit.py` (`git add -f`), `bounce/render/setlib/pokhara_ambience.py` (`git add -f`), `proofs/realism/s2/*`. Do not stage other dirty files.
6. Update this file + master table status.

## Gate

- `REPORT.md` + sheet + crops produced.
- Frame time ≤ **+25 %** vs S1 solo (35.5 s / 43.9 s / 44.3 s for shots 1/3/5; shot 4 f48 was 35.1 s under S2 already). If parallel, do not compare against solo.
- Old path diff **0** on `classroom` + `maze_exit`; default `nepalikit.materials` unchanged.
- No missing-texture magenta; lake shows depth/roughness variation; tile seams invisible in crops.
- Repo status: only S2 files in the commit (plus existing proofs).

## Notes

- The deferred Q10 Flow textures (S01) replace/augment the generic brick/wood/slate/stone/dirt families later; S00 works with what is on disk now.
- Grass in S00 is the existing ground `tex_mat` with olive tint; real grass clumps come in S07.
