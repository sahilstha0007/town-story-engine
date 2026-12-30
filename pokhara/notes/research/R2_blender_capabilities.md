# R2 — Blender capabilities: what works and what it costs (5.3.1 WSL vs CI 5.0.1)

Read-only research note for Gate 1 (2026-12-30). Evidence: source read + three single-frame EEVEE stills at t=84 s (540x960, 8 spp, `flock /tmp/pokhara_blender.lock`) + one raycast probe, all on local Blender 5.3.1, CPU-only WSL (software EGL, no Vulkan). No product code changed; probe helpers lived in `/tmp` only. CI pin verified in `.github/workflows/render-pokhara-town.yml:61-66` (Blender 5.0.1).

## (a) EEVEE raytracing / reflection plane / glossy cost for lake mirrors

- The walkthrough never enables raytracing: `LOOKS["dusk_real"]` declares `rt=True, rt_resolution="2"` (`sets.py:105`), but only `blender_render.py:138-150` consumes it. `render_town_walk.py:111-131` sets engine + `scene.eevee.taa_render_samples` only. Factory default on 5.3.1 is `use_raytracing=False` (probe).
- Measured cost of forcing `use_raytracing=True` at 84 s: 22.3 s/frame vs 30.1/34.1 s baseline (same 540x960, 8 spp) — no measurable cost at this size/sample count; visually unchanged while haze dominated the lake (see c).
- No planar probe exists in `pokhara_town` (only example: `sets_school.py:103` `bpy.data.lightprobes.new("mirror_probe", "PLANE")`). A true mirror lake needs a PLANE probe + glossy lake (roughness 0.04-0.22, `lake_mat` `sets.py:801`); probe quality/cost not measured.
- Raytraced screen-space reflections alone cannot make the lake a mirror from the 84 s elevated view; do not budget for them as the fix.

## (b) Shader changes: smooth snow dome → rock/snow

- Identity proven by raycast at t=02 s: the smooth left dome (and right pale slope) is `him_range` (21,408 polys, `him_range_far` material), not the DEM `him_machhapuchhre` (158,268 polys, `him_dem`). Hit points (-997,-4130,1005) and (-1862,-3834,693).
- Why flat: (1) geometry noise scales with `drop = 1 - prof`, so the crest dome has almost none (`himalaya.py:331-362`, call `himalaya.py:1243-1246` with `face_noise=0.16, crag=0.16`); (2) shader is emission-dominated: `_finish_principled` writes emission=col at 0.68 and Base=col*0.35 (`himalaya.py:492-510`, range call `himalaya.py:760`); (3) rock mask `rk` is driven by `steep` (only steep faces) + couloir noise and is damped at altitude (`himalaya.py:722-733`).
- Cheapest shader-only change in `him_range_far`: lower emission 0.68 → ~0.40-0.45 and raise `base_mul`; add an altitude/cross-slope rock field independent of `steep` (e.g. lower the `(alt01-0.55)*0.20` damping and add a thresholded `n_big`/`C2` term so rock covers ~35-45% of the dome); bump snow-shadow contrast. Optional: raise `face_noise`/`crag` for silhouette. Visual result not yet probed.

## (c) Why the 84 s lake is flat beige, and the cheapest fix

- Cause: `town_lake` is created by `lake_mat` (`sets.py:801`) without `no_haze`; `sets.finish()` → `apply_haze()` (`sets.py:1304-1347`, called `sets.py:1690-1692`, build `pokhara_town.py:547-555,680`) mixes every un-flagged material toward dusk haze `#dba98c`, start 45, scale 150, max 0.40 (`sets.py:98`) — a 24-39% linear wash toward beige-pink over the lake. On top sits the emission-only reflection gradient (`pokhara_town.py:1526-1623`, `#e2b4ae` far-shore band, strength ≤0.23). Lake colour is uniform because the emission is added after scattering.
- Probe (84 s, lake band mean RGB): baseline **137/123/124 beige**; raytracing on **136/121/122** (no change); `town_lake["no_haze"]=True` set before `sets.finish` **99/106/123 steel blue**, with the emission gradient now reading as water. Render 34.1 s vs 30.1 s baseline (noise; no real cost).
- Fix: one line marking the lake `no_haze` before `sets.finish(LOOK)` runs (e.g. at top of `_lake_reflection()` or right after `lake_mat`), no look change needed. Caveat: flag must be set before `apply_haze` runs, not after.

## (d) Wakes / foam / diya glow / volumetric mist feasibility in EEVEE

- Foam: existing static shore strip works — emission + noise + transparent mix, `surface_render_method="BLENDED"`, `no_haze`, `pokhara_town.py:607-646`. No boat wake exists; cheap wakes = thin BLENDED alpha planes just above the lake with scrolling noise (reuse foam pattern), no simulation.
- Diya glow: emission works (`diya_glow` `#ffd88a` emit 2.2, `pokhara_props.py:117`; `floating_diya` `pokhara_props.py:2423`, `diyas` 2450, `aarati_pavilion` 2157, `weeping_willow` 2272, `lotus_patch` 2397, `shanti_stupa` 1986), but none of those new builders is called from `pokhara_town.py` yet. Bloom is not applied in the walk path: `LOOK["bloom"]` is only used by `blender_render.py`; `render_town_walk.py` builds no compositor and `finish.py` only does a cv2 grade (`finish.py:49`, preset `cinematic`, `grade.py:27-29`). Glow will read as flat bright dots unless a glow sprite or compositor glare is added.
- Mist: no volumes in this path. Mist is 4 alpha emission fog cards (`himalaya_hills.py:488-493, 496-578`, probe hit `him_fog_card_0`) + camera-distance haze. The depth-mist setup in `blender_render.py:171` is not called by the walkthrough. Cheap volumetric look = more/tuned fog cards; avoid EEVEE world volumes (slow, unverified on CI).

## (e) 5.3-only APIs that could break `render_town_walk` / `finish` on CI 5.0.1

- Walk path imports `sets`, `story`, `lifelib` (`render_town_walk.py:12-26`), never `blender_render.py`, `vfx.py`, `studio_gfx.py`. Those files hold the version-sensitive calls (`scene.compositing_node_group`, `ray_tracing_options.resolution_scale`, `use_fast_gi`, `shadow_ray_count`; `blender_render.py:119,138-150`, `studio_gfx.py:379-389`).
- Static scan of the walk path found no 5.3-only API. Engine pick accepts `BLENDER_EEVEE_NEXT` or `BLENDER_EEVEE` (`render_town_walk.py:129`); 5.3.1 enum is `['BLENDER_EEVEE']`. `surface_render_method`, `blend_method`, `use_transparency_overlap` are try/except-guarded (`pokhara_town.py:441-443,635`, `himalaya_hills.py:568-573`, `sets.py:281-283,1021-1022`). AgX view/look assignment is inside try/except (`render_town_walk.py:136-145`) so an unknown look silently falls back to `None` rather than failing. `finish.py` is pure python3 + cv2 + ffmpeg.
- 5.0.1 was not executed here (only 5.3.1 at `/home/sahil/.local/bin/blender` exists), so compatibility is static-only.

## Render-time risk (2065 frames, chunk 24, 16 spp, 1080x1920)

- Measured local 5.3.1 CPU/llvmpipe, 84 s frame: render 22-34 s at 540x960/8 spp; scene build 38-76 s per Blender launch (76 s cold, ~38 s warm). Workflow defaults: samples 16, 1080x1920, chunk 24, 2065 frames = 87 jobs (`.github/workflows/render-pokhara-town.yml:15,19,41-43,94-105`), job timeout 240 min (`:111`).
- 1080x1920 is 4x pixels and 16 spp is 2x samples → naively ~8x per-frame ≈ 3-4.5 min/frame → 24-frame chunk ≈ 72-108 min, plus build (~1 min). Fits 240 min with headroom if CI speed ≈ local; if GitHub's software GL is 2x slower or sample cost is superlinear, chunks approach the timeout. 87 jobs also span several concurrency waves.
- Artifacts: 2065 PNG at 1080x1920 ≈ 3 MB each ≈ ~6 GB uploaded across chunks; verify artifact quota and 7-day retention (`:172`).
- De-risk before the full run: pilot one chunk (frames 1-24) at workflow defaults and read `s/frame`; if >8 min/frame drop samples to 8 or res to 540x960, or chunk 12.

## Ranked recommendations (max 5)

| # | Change | Cost / time | Risk / avoid |
|---|---|---|---|
| 1 | Add `no_haze` to `town_lake` before `sets.finish` | 1 line; 0 render time; verified still 34 s | Must run before `apply_haze`, else no effect |
| 2 | For lake mirror: add PLANE light probe on lake + pass `LOOK` `rt` into `render_town_walk` | Code ~5-10 lines + pilot 2-3 stills; RT measured ~0-15% at 540x960/8spp | Probe quality/cost unmeasured; do not enable probe without a pilot frame |
| 3 | Rework `him_range_far`: emission 0.68→~0.42, rock mask independent of `steep`, more contrast | Shader-only, ~1 still; 0 extra render time | Not visually verified; avoid geometry rework first |
| 4 | Wakes/diya/mist: alpha wake strips, glow sprites, tuned fog cards | Small local edits; little render cost | Walk path has no bloom/compositor; avoid world volumes |
| 5 | Leave 5.0.1 path alone; if CI render is slow, lower samples/res or chunk size | Config-only | Avoid importing `blender_render.py` features into walk path; avoid 16spp at 1080p without one pilot chunk |

## Confidence

- High: lake beige cause + one-line fix (probe + code); `him_range`/`him_range_far` dome identity (raycast); walk path ignores `rt`/`bloom`; local frame timing.
- Medium: CI 5.0.1 API safety (static only); interpolation of render time to 1080x1920/16 spp.
- Unverified: actual 5.0.1 run; PLANE probe reflection quality/cost; reworked `him_range_far` visual; CI runner speed; artifact quota; EEVEE volumetric cost (not attempted).
