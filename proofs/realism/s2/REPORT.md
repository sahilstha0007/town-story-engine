# S00 gate — materials foundation (box projection, real palette, lake mat v1)

Date: 2026-12-29 · Look: `dusk_real` + `cinematic_real` · Stills 540×960, 8 samples, `--quality preview`, graded `vivid`.
Scope: the uncommitted S2 material edits (kept as locked by interview Q6) + grass cone tufts removed + gate re-run.

## What changed

- `bounce/render/sets.py` (+292 lines, additions only; `tex_mat` untouched):
  - `_tex_paths(kind)` — resolves `<kind>_col.jpg` / `<kind>.jpg` and `_nrm` in `assets/textures` and `flow/`.
  - `box_tex_mat(...)` — tri-planar box projection (colour + swizzled tangent normals added to geometry normal, flat tint fallback, optional grime toward `z=0`, noise roughness, spec/metal).
  - `lake_mat(...)` — world-y shore mask + noise patches drive deep/shallow colour and roughness, noise bump, spec 0.5.
- `bounce/render/nepalikit.py` (new file): `materials(pfx, real=False)` keeps the old default branch; `real=True` returns box-projected palette (brick, stone, slate, plaster colours, tile, timber, dark, wood, gold, win, winlit, mari, red/blue/green). `_plaster(...)` helper.
- `bounce/render/setlib/pokhara_ambience.py` (new file): uses `nepalikit.materials(..., real=True)`, box-projected hard surfaces (sand, stone, lightstone, wood, darkwood, white, slate, tin), `lake_mat("amb_lake")`, grass `tex_mat` tint `#7c8f5e` mix 0.38. **Grass cone tufts (64) removed** — only 6 wildflowers per colour remain (the cones read as clutter; real grass comes in S07).

## Frame time (solo, sequential, wall-clock incl. bake; 540×960 / 8 spp)

| shot | S1 ms | S00 ms | ratio vs S1 | gate (≤ +25 %) |
|---|---|---|---|---|
| shot 1 f12 (wide vista) | 35,461 | 18,843 | 0.53× | pass |
| shot 3 f20 (house row) | 43,877 | 16,992 | 0.39× | pass |
| shot 4 f48 (road / brick house) | — | 19,232 | — | — |
| shot 6 f24 (jetty / temple) | — | 20,630 | — | — |

All four runs solo, same WSL Debian, EEVEE Next software rasteriser. Logs clean (no missing-texture, fallback or error lines).

## Old-path check (HEAD `sets.py` vs S2 `sets.py`, 2026-12-29)

| set | max pixel diff | differing pixels |
|---|---|---|
| `classroom` (settlest f1) | 0 | 0 |
| `maze_exit` (settlest f1) | 0 | 0 |

`nepalikit.materials(pfx)` default branch untouched; `sets.py` diff contains only the new helpers above.

## Evidence

`ab_sheet.jpg` — top row S1 (`dusk_real`, flat colours, cone tufts), bottom row S00 (box-projected textures, cones gone): shot 1 f12 · shot 3 f20 · shot 6 f24.

`crops.jpg` — S00 graded crops: slate roof tiles + plaster (shot 3) · stone/brick plinth + wall-base grime (shot 3) · red brick wall + tin roof + stone base (shot 4) · lake depth gradient + jetty (shot 6).

Reads: tile seams invisible, no magenta/fallback, brick/slate normals read, plinths grimy, lake shows deep→shallow gradient and roughness variation, grass reads as ground texture with scattered tiny wildflowers.

## Deferred to next sections

- Q10 Flow bespoke Nepali tiles + CC0 extra families → S01. Real grass/reeds/trees → S07. Reflections, wind patches, ripple motion, glint → S04.
