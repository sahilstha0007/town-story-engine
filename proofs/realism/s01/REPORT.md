# S01 gate — texture library: CC0 PBR families + Flow bespoke tiles

Date: 2026-12-29 · Look: `dusk_real` + `cinematic_real` · Stills 540×960, 8 samples, `--quality preview`, graded `vivid`.
Scope: 7 photo PBR families (Poly Haven CC0, 2K) wired into the S00 box-projected materials with an optional roughness map; Flow tile slots 60–65 addressed but not yet generated (fallback to CC0).

## What changed

- `assets/textures/` — 21 new files, 18.6 MB total (2K JPEG, recompressed q88 colour / q84 maps): `plaster`, `rooftile`, `terracotta`, `woodplank`, `tin`, `pebbles`, `moss_stone`, each `_col` + `_nrm` + `_rough`. Sources + license in `LICENSES.md` and `_s01_sources.json`.
- `bounce/render/sets.py` (additions only; `tex_mat` untouched):
  - `_tex_paths(kind)` now returns `(col, nrm, rough)`; resolution order unchanged (`<kind>_col.jpg`, `<kind>.jpg`, `flow/<kind>_col.jpg`, `flow/<kind>.jpg`).
  - `has_tex(kind)` — True when a colour map resolves (used to decide Flow-with-CC0-fallback).
  - `tex_pick(flow, cc0, flow_mix, cc0_mix)` — returns `(kind, tint_mix)`: Flow tile if present, else the CC0 family with a stronger tint.
  - `box_tex_mat(..., rough_tex=False)` — optional tri-planar `_rough` map remapped `rough*0.45..rough*1.25` over the noise roughness band. Default off, so S00 materials are byte-identical.
- `bounce/render/nepalikit.py` (`real=True` palette only; default branch untouched): plaster walls → `plaster` tinted (or Flow 60/61 when present); slate → `rooftile` (or 64); tile → `terracotta`; timber/dark/wood → `woodplank`; all `rough_tex=True`.
- `bounce/render/setlib/pokhara_ambience.py`: `sand` → `pebbles` tile 4.5; `stone`/`lightstone` → `stone` (or Flow 65); `white` → `plaster`; `slate` → `rooftile` (or 64); `tin` → `tin` (or 62); all `rough_tex=True`. `wood`/`darkwood` keep the old root `wood` family.

## Flow tile slots (Q10, user generates)

`assets/textures/flow/60_plaster_ochre.jpg`, `61_plaster_teal.jpg`, `62_tin_rust.jpg`, `63_boatwood.jpg`, `64_slateroof.jpg`, `65_stonepave.jpg` (prompts in `POKHARA_S01_TEXTURES.md`). Until they exist every slot resolves to its CC0 fallback; dropping a file in takes effect with no code change. Tileable 3×3 gate applies when they arrive.

## Frame time (solo, sequential, wall-clock incl. bake; 540×960 / 8 spp)

| shot | S00 ms | S01 ms | ratio vs S00 | gate (≤ +25 %) |
|---|---|---|---|---|
| shot 1 f12 (wide vista) | 18,843 | 20,906 | 1.11× | pass |
| shot 3 f20 (house row) | 16,992 | 20,110 | 1.18× | pass |
| shot 4 f48 (road / brick house) | 19,232 | 20,894 | 1.09× | pass |
| shot 6 f24 (jetty / temple) | 20,630 | 23,440 | 1.14× | pass |

Logs clean (no missing-texture / fallback / error lines).

## Fallback check

`plaster_col.jpg` temporarily renamed → swatch wall rendered from the same script: ochre / teal / white / rose panels came out flat-tinted (no magenta, no crash), other families unaffected; file restored, md5 identical. See `fallback_tint.jpg`.

## Evidence

- `texture_sheet.jpg` — 7 new families (colour · colour 3×3 seam check · normal · roughness) + 8 existing root families 3×3.
- `swatches_dusk.jpg` — swatch wall rendered in Blender under the `dusk_real` look (AgX Punchy, exposure 0.68, vivid grade), 16 panels labelled: plaster ochre/teal/white/rose, brick, slate (rooftile), tile (terracotta), tin, woodplank timber/dark/wood, stone, lightstone, pebbles (shore), moss_stone, plaster wall (Flow slots absent → CC0 path).
- `ab_sheet.jpg` — top S00, bottom S01, shots 1/3/4/6: roof slate reads as individual tiles, tile roofs warm clay, timber/planks grain, plaster tooth, pebble shore; palette unchanged.
- `fallback_tint.jpg` — missing-family fallback render.

Reads: no magenta, tile seams invisible 3×3, roughness breakup visible on plaster/stone but not noisy. Slate tile pitch can still read large at distance (S03+ may tighten tile scale on big roofs).

## Notes / deferred

- Pre-existing root families (`brick`, `dirt`, `slate`, `stone`, `wood` col+nrm) stay untracked as before — provenance not recorded, left out of this commit; bundle or license before CI renders (S16 packaging).
- Flow `flow/60–65` not generated yet; no new Flow call was needed for S01.
- Real grass/reeds → S07. Water motion/reflections → S04. Boats → S08. Vastness / layout breathing room → S03 + S09/S11/S15 (see master plan "Vastness" rule).
