# S15 — Propagate the upgraded kit to all 10 remaining Pokhara sets

Status: planned · Depends on: S03–S14 · Commits: `pokhara realism S15: <set or group>` (2–4 commits)
Proofs: `proofs/realism/s15/<set>/`

## Goal

The whole place — all 11 Pokhara sets — matches the new standard: big Phewa Tal where the lake appears, real materials (S01/S06), upgraded props (Bullet, boats, grass, trees, ground, lamps), living motion where the set is used in motion, natural time-of-day look (`dusk_real` / `day_real` / `night_real`), and R6 + R15 verified. No set keeps flat-colour boxes or cone trees.

## Set inventory & plan

| Set | Current look | Lake / signature | What to change |
|---|---|---|---|
| `pokhara_ambience` | dusk | master (done in S03–S12) | reference for all |
| `pokhara_bench` | dusk | grass knoll + bench facing big lake at +y (lake plane y 15…85), island temple, guesthouses, boats, paragliders | **big lake** (push far shore +30–60, widen x, far strip smaller), `lake_mat` + glint, real materials, new bench/trees/grass/boat, lamp post, `lifelib` basics (water drivers, flags, tree sway, boat bob), `dusk_real` + `cinematic_real`, plate 41/01 decide |
| `pokhara_lakeside` | dusk | shore, jetty, boats, temple, lakeside strip | **big lake**, water/boats/jetty v2, materials, grass/trees, life, plate |
| `pokhara_rooftop` | dusk | rooftop with water tank, clotheslines, pots, lake + far lights below | materials, real water via `lake_mat` + bigger lake extent if visible, props (pots, laundry sway), night handoff, lights |
| `pokhara_sarangkot` | dusk | ridge view over lake/valley | bigger lake (if present), material/grass/trees, paragliders (real ones), haze plates |
| `pokhara_city` | dusk | Lakeside street: road, shopfronts, cart, crowds | real shopfronts (S06), ground (S09), lamps/props, Bullet v2, life, `dusk_real`; lake only if in view |
| `pokhara_maidan` | day | open grass field, tea shack, lake at −y, paragliders (day) | **big lake**, `day_real`, materials, natural grass (S07), boats, trees, life |
| `pokhara_pagoda` | day | White stupa/pagoda on stone terrace, prayer flags, pines, lake below, peak | `day_real`, materials, temple/stupa details, real pines (S07), flags sway, lake `lake_mat` bigger |
| `pokhara_seti` | day | Seti river gorge scene | `day_real`, materials (rock/stone/water if river), grass/trees, bridges/props, life |
| `pokhara_stall` | day | road-side stall / street corner | `day_real`, materials, stall v2 (S11), ground, props, Bullet if parked, life |
| `pokhara_village` | day | village lanes, houses, mountains | `day_real`, houses S06, ground/stone paths, terraced grass/trees, life, plate 44/05 |

(Exact contents of each set to be re-read at the start of its pass; the table is the working checklist.)

### Set-specific props (no shared-builder section owns these — built in the set pass with S05/S06/S11 helpers)

| Set | Bespoke build | Reuses |
|---|---|---|
| `pokhara_bench` | bench + bus shelter placement on the knoll, stepping-stone path | `proplib.bench`, `bus_shelter`, `lamp_post` (S11), S07 grass/trees, S08 rowboats |
| `pokhara_rooftop` | tank/laundry/pots placement, terrace parapet repair | `rooftop_kit` (S11), `lake_mat` (S04), `lifelib` sway for laundry (S12) |
| `pokhara_city` | vendor cart placement, crowd staging stays engine actors | `street_cart` (S11), `_bullet` (S05), S06 shopfronts, S09 ground |
| `pokhara_maidan` | field grass zones, tea-shack placement | `tea_stall` (S11), `paraglider`, S07 grass, S08 boats, `lake_mat` |
| `pokhara_pagoda` | Tibetan stupa/pagoda v2 (white dome + tiered eaves + gilt finial) built in set pass from S06 helpers (`lathe`, eaves) | S06 roof/eave pieces, S11 `prayer_flags`, S07 pines, `lake_mat` |
| `pokhara_seti` | river bridge rails/deck + boulder scatter + stream water (`lake_mat` with custom shore line or simple stream mat) | S01 stone/rock, S05 `tube`, S07 grass/trees |
| `pokhara_stall` | stall v2 placement | `tea_stall` (S11), S09 ground, `_bullet` if parked |
| `pokhara_village` | terraced field bands/mud walls + lane stone paths | S06 `ghar`, S09 paving, S07 trees/grass |

If a bespoke build grows past ~60 lines, put it in `setlib/pokhara_props.py` (same file S07/S11 own) so S15 set files stay readable.

## Do (per set)

1. Read the set's `.py` + `.json`; capture a before sheet with `settlest.py` (6 angles) + R6/R15 cast check.
2. Apply the kit:
   - materials: `nepalikit.materials(..., real=True)`, `box_tex_mat` for hard surfaces, `tex_mat`/`box_tex_mat` grounds, S01 textures;
   - big lake where water exists: same approach as S03 (extend water plane/far shore, island/temple placement, no visible edges in the set's camera lanes);
   - props: reuse S05–S11 builders; delete cone pines/tufts, add grass/trees/reeds via S07; boats/lamps/stall via S08/S11;
   - life: lifelib registrations (flags, awnings, trees, boats bob, water drivers, glint, birds/paragliders paths where the set supports them, cloud drift);
   - look: `--look <dusk_real|day_real|night_real>` + `--style cinematic_real`; decide backdrop plate: portrait 41–44 for vertical/hero sets, keep 01/04–06 if a wide landscape plate composes better (test, don't assume).
3. Update the set's `.json` `look` only when every clip using that set is ready. Check consumers first: `grep` the clip folders for `SET` / `story.py` referencing the set (e.g. `bench_wait` uses `pokhara_bench`). If an old existing clip should keep the old look, leave the JSON and pass `--look` per clip instead — report the decision.
4. Verify: 6-angle set sheet (preview res), R6+R15 cast sheet, hero still (designed time of day) saved to `proofs/realism/s15/<set>/`, `REPORT.md` with object count, frame ms, what changed, look/plate used.
5. Commit per group:
   - Group A (lakeside dusk): `bench`, `lakeside`, `sarangkot`, `rooftop`
   - Group B (town dusk): `city`
   - Group C (day): `maidan`, `pagoda`, `seti`, `stall`, `village` + `day_real`/`night_real` usage from S14

## Gate

- Every set passes: hero still + 6-angle sheet + R6/R15 sheet; no missing textures/errors; frame time recorded (no set > 2.5× its S0 baseline unless its old baseline is unmeasured — then note budget).
- Non-Pokhara set/clip spot-check still renders identically on the old default path (e.g. `classroom` or `rooftop_sunset`) — diff 0 (note: `rooftop_sunset.py` is known broken with `NameError: bpy` on HEAD; use another).
- All 11 sets table filled in `proofs/realism/s15/PROGRESS.md` (set, look, lake size, hero still, R6/R15, notes).
- Existing clip `bench_wait` (and any other consumer) checked: either renders fine with the new look/plate or keeps old via flag — documented.

## Risks

- Each set has its own camera lanes and coordinate conventions (bench/maidan/pagoda have lake at +y or −y; check file headers) — do not copy coordinates blindly.
- Changing `look` in JSON affects every clip that uses the set; verify consumers before flipping.
- Time budget: 10 sets × full render = many frame probes; use 1–2 key frames per set + 6-angle sheet at 540×960/8 spp, batch parallel `-j 2–3` but re-measure timings solo when reporting.
