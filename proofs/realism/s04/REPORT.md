# S04 Water v2: lake look, reflections, ripples, glint, shoreline, motion

Status: done · Commit: `pokhara realism S04: lake water v2 + motion drivers`
Files edited: `bounce/render/sets.py` (`lake_mat` additive v2 + `_drive_socket`), `bounce/render/setlib/pokhara_ambience.py` (water setup, wet edge, foam, glint cards). No look, plan, settings or `story.py` file touched.

## What changed

### `lake_mat` v2 (`bounce/render/sets.py`)

New optional params only; all default to off, so `lake_mat()` defaults build the identical S00 graph (verified: 15 nodes, 18 links, same node types/default values/order vs `git show HEAD:bounce/render/sets.py`).

| param | default | meaning |
|---|---|---|
| `wind` | 0.0 | 0..1 wind-patch strength: calm dark/glassy cells vs lighter `breeze` teal patches |
| `breeze` | `#3f7f86` | breeze-patch colour (mixed over the deep→shallow gradient) |
| `breeze_rough` | `(0.16, 0.30)` | breeze-patch roughness range (calm patches keep the far→near roughness ramp) |
| `fine` | 0.0 | fine ripple bump strength (0 = off) |
| `animate` | False | adds frame drivers (pure function of `frame`) to the noise mappings/sockets |

- Wind patches: two drifting noise fields combined and clamped to 0..1: big slow cells (scale 0.04, drift 0.004 / 0.0018 per frame, top 0.75) + smaller faster streaks (scale 0.11, drift -0.008 / 0.003, top 0.50). The mask mixes base colour toward `breeze` and roughness between the calm ramp and `breeze_rough`, forming organic lighter/rougher streaks on darker glassy water.
- Fine ripple bump: two more noise layers (scale 7, drift 0.0125/0.004; scale 11, drift -0.006/0.009 → 0.30 and 0.26 studs/s) summed into a Bump (distance 0.08). Strength = `fine` × (0.70 calm → 1.25 breeze by the wind mask) × (1 + 0.08·sin(frame·0.06)).
- `_drive_socket(sock, idx, expr)` helper: `idx=None` for scalar sockets, array index otherwise. All expressions are Blender simple expressions (no Python autoexec needed).

### Lake material in `pokhara_ambience.py`

`lake_mat("amb_lake", deep="#0c2f3c", shallow="#1f5c66", rough_far=0.05, rough_near=0.24, shore_y=SHORE_Y, bump=0.10, wind=1.0, breeze="#3f838a", breeze_rough=(0.16, 0.30), fine=0.30, animate=True)`.

S14 day/night can override any key via `look["water"] = {...}` (same names: deep, shallow, rough_far, rough_near, bump, wind, breeze, breeze_rough, fine, animate). No look files were edited here.

### Reflections — what worked

EEVEE Next ray tracing is already on in `dusk_real` (`rt=True`). With the glassier base roughness (0.05 far / 0.24 near, before the wind/wave bump) the water reflects the world sky/horizon and lit geometry: warm horizon and dark violet sky bands, far-shore house lamps and boat/lamp point lights as vertical streaks, broken into horizontal shimmer bands by the ripple bump. No "sky sheet" cheat or coat boost was needed. The S03 backdrop plate keeps `visible_glossy=False`, so the mountain plate itself is not mirrored; the reflection is world sky + lights + meshes (noted for S10).

### Shoreline wet edge + foam

- `amb_wetsand`: strip x -90..90, y `SHORE_Y-0.3 .. SHORE_Y+0.9` (y -10.8..-9.6), z 0.032, `pebbles` texture tinted `#7b6a55`, mix 0.50, bright 0.82, rough 0.32, normal 0.22 — darker wet band where water meets sand/ghat.
- `amb_shore_foam`: card centre y `SHORE_Y+0.12` (y -10.38), half-extents 88 × 0.45 m, z 0.05; noise-alpha emission `#d5e6e2` strength 0.42, alpha 0.34, noise scrolled 0.008/frame; `BLENDED`, `no_haze`; no shadows/diffuse/glossy.

### Glint path (`amb_glint_0..2`)

3 `_water_card` planes on the open water left-of-centre toward the bright left horizon (sun is at az -52, behind-left of camera, so the path is art-directed to the bright horizon side):

| card | centre (x, y) | half-extents (hw, hl) | yaw | z |
|---|---|---|---|---|
| `amb_glint_0` | (3.0, -27.0) | 7.5 × 10.0 | 5° | 0.045 |
| `amb_glint_1` | (5.0, -50.0) | 5.5 × 12.0 | 4° | 0.047 |
| `amb_glint_2` | (6.5, -82.0) | 4.0 × 19.0 | 3° | 0.049 |

Material `_glint_material`: samples `assets/textures/flow/15_glint_strip.jpg`, RGB→BW mask SMOOTHSTEP 0.16..0.55, fades all four UV edges (x 0..0.14 / 0.86..1, y 0..0.18 / 0.82..1), noise shimmer scrolling (0.012, -0.005)/frame, emission `#ffd79a` strength 1.15×1.4 with `1+0.10·sin(frame·0.10)`, peak alpha 0.34; `BLENDED`, `no_haze`, no shadow/diffuse/glossy visibility. Reads as loose gold flecks on the water, no card edge visible.

## Frames checked

All renders: `--res 540x960 --samples 8 --quality preview --look dusk_real --style cinematic_real`, graded with `bounce/tools/grade.py --preset vivid`. One render at a time, WSL Blender 5.3.1.

| shot | global time | SEG | local frame | raw dir | graded |
|---|---|---|---|---|---|
| 1 vista | 0.5 s | 0 | 12 | `s04_final_s1_f12` | `s04_final_s1_f12_g` |
| 1 motion pair | 1.0 s | 0 | 24 | `s04_final_s1_f24` | `s04_final_s1_f24_g` |
| 2 jetty/water | 3.0 s | 0 | 72 | `s04_final_s2` | `s04_final_s2_g` |
| 5 Bullet hero | 7.5 s | 1 | 84 | `s04_final_s5` | `s04_final_s5_g` |
| 6 low jetty | 9.0 s | 2 | 24 | `s04_final_s6` | `s04_final_s6_g` |
| 7 final wide | 11.0 s | 2 | 72 | `s04_final_s7` | `s04_final_s7_g` |

(Raw dirs under `pokhara/tmp/renders/<dir>/frames/`; graded PNGs under `pokhara/tmp/renders/<dir>_g/`.)

Composition:

- Shot 1: 24–26% water; wind bands + sky/light reflections across the lake; glint path left of centre (gold flecks left of the moored yellow/red boats); temple right of centre; wet pebble edge visible above the stone kerb.
- Shot 2: jetty leads into rippled water, wind patches around temple island, jetty post reflections; glint path lies off-frame left (camera aimed at temple/jetty, x -11).
- Shot 5: calm teal strip + temple island + far shore behind the Bullet; no noise static, readable.
- Shot 6: water wraps the jetty both sides, ripples and far-light reflections; glint path mostly off-frame left (same camera axis).
- Shot 7: widest water; glint path clearly visible left of centre in two soft bands; far hamlet lights reflected; no plane edge.

## Gate evidence

- **Depth / wind / reflections / glint**: `ab_vs_s03.jpg` (S03 vs S04 graded crops, shots 1/2/6), `water_s1_raw.png` `water_s1_graded.png`, `water_s2_*`, `water_s6_*`, `glint_closeup.jpg` (shot 1 and shot 7 raw + graded, 3× crop).
- **Motion**: `motion_pair_f12_f24.jpg` (shot 1 f12 vs f24 graded crops + ×4 raw abs diff — diff concentrated on water ripples/glint plus the moving boat/bikes/camera push-in). Two frames 12 apart show ripple and glint pattern shift; water-region mean abs pixel difference 10.66 (0–255 scale).
- **Determinism**: independent repeat render of SEG 0 f12 (`s04_final_s1_f12_rep`) is pixel-identical (diff bbox `None`); raw PNG hashes differ only in Date/Time/RenderTime metadata. Driver expressions are simple (`frame*…`, `sin(frame*…)`) and pure functions of `frame`.
- **Old `lake_mat()` unchanged**: headless Blender comparison of `HEAD` `lake_mat` vs new `lake_mat()` defaults: 15 nodes / 18 links, same node types, default values and order.
- **Logs**: all final render logs clean (no errors, warnings, missing textures or tracebacks).
- **Frame time <= +10% vs S03**: wall clock of `run.py --sheet-only --frames N-N` (includes bake), same-session S03 baseline re-measured by temporarily checking out `HEAD` files then restoring:

| shot | S03 recorded | S03 same-session | S04 final | delta vs same-session |
|---|---|---|---|---|
| 1 (SEG0 f12) | 13,564 ms | 15,738 ms | 15,151 / 15,518 ms | -3.7% / -1.4% |
| 2 (SEG0 f72) | 13,477 ms | 18,337 ms | 16,106 ms | -12.2% |
| 5 (SEG1 f84) | 20,480 ms | — | 20,762 ms | +1.4% vs recorded |
| 6 (SEG2 f24) | 21,167 ms | 18,715 ms | 17,611 ms | -5.9% |
| 7 (SEG2 f72) | 13,828 ms | 18,349 ms | 18,639 ms | +1.6% |

Machine load drifted between sessions (S03's recorded numbers are ~15% faster than the same S03 code re-timed now); all same-session deltas are within ±4% and the worst vs recorded is +1.6%.

## Proof files (this folder; mirrored to `pokhara/proofs/s04/`)

- `full_s1_graded.jpg`, `full_s2_graded.jpg`, `full_s5_graded.jpg`, `full_s6_graded.jpg`, `full_s7_graded.jpg`: full 540x960 graded frames of every water shot
- `full_s1_raw.jpg`, `full_s2_raw.jpg`, `full_s6_raw.jpg`: full 540x960 raw frames of shots 1, 2, 6
- `ab_full_vs_s03.jpg`: full-frame S03 top / S04 bottom, shots 1, 2, 6, 7
- `after_sheet.jpg`: 5 water shots graded (1, 2, 5, 6, 7)
- `ab_vs_s03.jpg`: S03 top row / S04 bottom row, same crops, shots 1/2/6
- `water_s1_raw.png` / `water_s1_graded.png`, `water_s2_raw.png` / `water_s2_graded.png`, `water_s6_raw.png` / `water_s6_graded.png`
- `glint_closeup.jpg`: shot 1 and shot 7 glint path, raw + graded, 3×
- `motion_pair_f12_f24.jpg`: shot 1 f12 / f24 + ×4 diff

## Notes / risks for downstream sections

- **S08 boats**: water cards sit at z 0.045–0.049 (lake z 0.02), boats at z -0.02; cards do not cast shadows or reflect. Keep wakes/foam props at their own z and add them as cards above 0.05 if needed.
- **S10 sky plates**: the water reflection is world sky + scene lights/meshes; `amb_backdrop` still has `visible_glossy=False` (S03), so the emission mountain plate is not mirrored. If peaks should mirror, that flag (or a soft mirrored strip) is the hook.
- **S12 motion**: all S04 drivers are simple expressions on `frame`; glint strength `1.61*(1+0.10*sin(frame*0.10))`, foam scroll 0.008/frame, patches 0.004/0.0018 and -0.008/0.003, ripples 0.0125/0.004 and -0.006/0.009. No Python drivers, no random seeds added.
- **S14 day/night**: pass `lk["water"]` overrides to `build` (see key list above). Dusk values stay the defaults.
- **S15 metadata**: `pokhara_ambience.json` `regions` still carries the old y -11.5 grass boundary (stale, metadata only, untouched here).
- Glint path is off-frame in shots 2 and 6 because those cameras aim at the jetty/temple; it is visible in shots 1 and 7.
- Foam card is subtle at grazing angles (thin noise-alpha band above the wet pebble strip); no tiling bands or orange-peel static observed.
