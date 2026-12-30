# Pokhara Full Town + Walkthrough — Progress Checklist

Plan: `C:\Users\gauta\.opencode\plan\2026-12-29-pokhara-town-walkthrough.md`
Update this file after every task. Mark `[x]` only when the step's check actually passes.

## Phase 0 — Setup and planning

- [x] Plan written (layout, tests, build tasks, video-quality path)
- [x] `documentation-writer` installed in `.claude/skills/`
- [x] `threejs-performance` installed in `.claude/skills/`
- [x] Local S-tier Blender/render skills confirmed (`rendering`, `compositing`, `lighting`, `realistic-style`, `camera-cinematography`, `blender-pro-workflow`, `blender-8layer-video`, `blender-colab`)
- [x] Checklist created (this file)
- [x] `skills-lock.json` reviewed and decision made to commit or ignore — both skills + lockfile ignored locally via `.git/info/exclude` (matches existing third-party skill convention); no commit

## Phase 1 — Layout plan and tests

- [x] `bounce/render/townplan.py` written (constants, `house_plots`, `hill_plots`, `walk_route`, `walkable_rects`)
- [x] `tests/test_townplan.py` written
- [x] Layout tests pass (`4 tests OK`):
  - [x] Lake is vast (`>= 300,000` sq units, reaches beyond old bounds)
  - [x] `>= 140` house plots (210 total; 34/34/35/36/36/35 per row), all 6 templates used, no overlaps, none in lanes/walkable
  - [x] Walk route stays on walkable ground, clear of houses, speed `<= 5.5` (max 4.7)
  - [x] Deterministic output + 220 hill houses
- [x] Commit: `add pokhara town layout plan and clearance tests` (`07a376f`)

## Phase 2 — Linked-instance house helper

- [x] `bounce/render/townkit.py` written (`Template.box/cone/mesh/place`)
- [x] `tests/test_townkit.py` written (Blender self-check)
- [x] Self-check prints `townkit self-check OK` (shared mesh data, independent positions, 2 materials, 11 faces, 13 verts)
- [x] Commit: `add linked-instance template helper for town houses` (`5687b62`)

## Phase 3 — `pokhara_town` set + explore file

- [x] `bounce/render/setlib/pokhara_town.py` written
  - [x] Vast lake + shores + ground planes (lake `x -3000..3000, y -940..-12`)
  - [x] Ghat, jetty, temple island (via `tal_barahi.build`), moored boats
  - [x] 6 complete house templates, linked instances from `house_plots()`
  - [x] 220 hill houses instanced from `hill_plots()`
  - [x] Lamps, stalls, trees, bikes, dressing
  - [x] Far Himalaya + sky: full-height photo slice panels (see Phase 3C)
- [x] `bounce/render/setlib/pokhara_town.json` written
- [x] `bounce/tools/save_town_blend.py` written (`--view hero|pan|jetty`, `--pitch`)
- [x] Build + save `.blend` (939 objects, 8 house meshes) + stills rendered at `bounce/clips/pokhara_town/out/storyboard/`
- [x] Stills inspected (`task3_check.png` hero, `task3_pan.png`, `task3_jetty.png`): lake vast, clean horizon, no seam/edge, temple reads as pagoda
- [x] `tests/test_townplan.py` 4/4 OK, `tests/test_townkit.py` OK, `tests/test_tal_barahi.py` OK

## Phase 3B — Tal Barahi hero temple (Konark-style build)

- [x] `bounce/render/setlib/tal_barahi.py` written: 3-tier pagoda, upturned eaves, gold finial, two side shrines, flag strings, railing, lamp posts, trees, moored boats; 20 meshes / 16.9k tris / 14.4 m finial; 4 procedural wear materials
- [x] `tests/test_tal_barahi.py` written and passing (`tal_barahi self-check OK`)
- [x] QA stills `temple_close.png` and `temple_hero.png` inspected (close-up reads as weathered pagoda; readable at 86 m)
- [x] Wired into `pokhara_town.py` via palette (`tal_pal`, `point` adapter); full-set stills re-rendered

## Phase 3C — 2.5D backdrop rework (agreed with user)

- [x] Full-height 16:9 photo panels of `01_peak_dusk.jpg` (not 9:16 slices; `H=1000`, `Wp=1777.8`, `BACKDROP_Y=-860`, peak `u 0.652` anchored at `x=-250`, top strip clamps photo top sky); photo sky is the sky (no world-sky fade, no top seam, no teal band)
- [x] Photo waterline (`v 0.775`) aligned to 3D lake horizon; 3D lake covers photo reflection; lake extended to y=-940; far/mid 3D ridges dropped (headlands kept)
- [x] Lake-view cameras tilted up ~11 deg: horizon ~69% down frame (top 69% sky/peak/foothills, bottom 31% lake/temple/boats)
- [x] Mirror seam removed from all lake views (16:9 full-width panels, peak anchored at x=-250, look targets updated; WALK[2] yaw -18.9°, WALK[3]/[4] yaw -16.0°)
- [x] Verified: hero/pan/jetty stills inspected clean; `task3_jetty.png` headland wedge accepted
- [x] Commit: `add pokhara town set with Tal Barahi temple and full-height Himalaya backdrop`

## Phase 4 — Walkthrough camera, draft video, beauty stills

- [ ] `bounce/clips/pokhara_town/story.py` written (86 s single camera path)
- [ ] `bounce/clips/pokhara_town/make.py` written (`draft`, `stills`, `probe`, `final`)
- [ ] Draft playblast rendered: `out/draft/out.mp4` (≈86 s, 15 fps, 360×640)
- [ ] Draft inspected: no wall/water clipping; corners clear
- [ ] 7 stills rendered at route times `2, 15, 25, 45, 58, 70, 84` s
- [ ] All 7 stills inspected and accepted (no seams, z-fighting, floating houses, backdrop gap)
- [ ] Commit: `add pokhara town walkthrough camera clip and draft/stills maker`

## Phase 5 — S-tier final video

- [ ] Opt-in `cinematic` grade preset added to `bounce/tools/grade.py` (existing presets untouched)
- [ ] `bounce/clips/pokhara_town/make_audio.py` written (86 s ambience bed, fade in/out, about −14 LUFS)
- [ ] Timing probe done at 1080×1920 (EEVEE and Cycles); sec/frame recorded
- [ ] GitHub Actions workflow renders 2064 frames as parallel frame-chunk matrix (no Colab T4; user accepts 1–3 h+ wall time)
- [ ] 2064 frames rendered, graded with `cinematic`, audio added
- [ ] `out/final/walkthrough_1080p.mp4` checked: 86 s, 1080×1920, 24 fps, audio present, no black frames, contact sheet inspected
- [ ] Commit: `add cinematic grade preset and 1080p final walkthrough render path`

## Phase 6 — Documentation and handover

- [ ] `pokhara/notes/POKHARA_TOWN_LOG.md` written (goal, layout, files, test results, timings, final paths, limits)
- [ ] `pokhara/README.md` updated (commands, output paths, Blender walk navigation: Shift + backtick key)
- [ ] `pokhara/plan/POKHARA_25D_REALISM_PLAN.md` addendum added (old stages untouched)
- [ ] Docs verified (`docs-ok`)
- [ ] Commit: `document pokhara full town build, results and walkthrough usage`

## Deliverables to hand over

- [ ] `bounce/clips/pokhara_town/pokhara_town.blend` — open in Blender, Shift + backtick key to walk
- [ ] `bounce/clips/pokhara_town/out/draft/out.mp4` — fast motion preview
- [ ] `bounce/clips/pokhara_town/out/storyboard/*.png` — 7 accepted stills
- [ ] `bounce/clips/pokhara_town/out/final/walkthrough_1080p.mp4` — S-tier final
- [ ] `pokhara/notes/POKHARA_TOWN_LOG.md` — everything measured and recorded

## 3-D Himalaya realism pass 2 (2026-12-29)

- [x] `himalaya.py`: DEM constants + env overrides, `_smooth_dem_spikes` relief smoothing, CC0 ambientCG `rock023`/`ground037` textures with `_warped_uv()`, dusk sky + `_rays()` crepuscular fan, `_RANGE_PTS`/`him_range` Annapurna skyline with `crag`/`x_taper` end taper
- [x] `himalaya_hills.py`: tapered ridge crests + `_edge_taper`, old-growth jungle canopies, ground fog (`mist_span`), form shading, `#c2a4ae` aerial haze
- [x] Pan/jetty stills with `POKHARA_HIMALAYA=1` inspected (grey slab gone); default hero pixel diff 0.0; `tests/test_himalaya.py` passes under Blender
- [x] Mountain crag ribs + slope-driven rock exposure in `_dem_material`; `_lake_reflection()` warm dusk sheen at the far shore (3D path only)
- [x] Final 3-view sheet + default hero pixel diff 0.0 + self-check re-verified
- [x] Docs updated (`POKHARA_TOWN_LOG.md`, this checklist)

## Current status

Last completed: **3-D Himalaya realism pass 3 — multi-shaft crepuscular rays + peach cumulus bank, sharper DEM crest (smooth iters 4 / tau 0.0018), deeper shadow + amber rock + clean-snow layer, foot-only warm hill fog, wider/warmer lake sheen (stills inspected, tests pass, default diff 0.0, docs updated)**
In progress: **Phase 4 walkthrough camera + draft + stills** and controlled full-3D Himalaya experiment (`himalaya.py`, flag-gated, side-by-side vs photo backdrop)
Next up: inspect Phase 4 stills/draft + Himalaya comparison, choose backdrop (photo vs 3D), then Phase 5 Actions render pipeline
Notes: Phase 5 render target changed by user — GitHub Actions parallel rendering (no Colab T4; new workflow or adapted `render-split.yml` for no-voice walkthrough), render time 1–3 h+ acceptable; Poly Haven (CC0) textures optional; no local CUDA GPU (MapAnything/Hunyuan3D/UniRig out)
Blocked by: nothing

## 3-D Himalaya realism pass 3 (2026-12-29)

- [x] `himalaya.py`: multi-shaft `_rays()` fan + localized peach `_cumulus()` bank; DEM smoothing sharpened (iters 4, tau factor 0.0018); shadow gain, ramp/crag/rock overlay + clean-snow layer retuned; `_find_glb()` strict mode (`POKHARA_ASSETS_STRICT=1`)
- [x] `himalaya_hills.py`: near-band palette modestly darker + defined warm fog band at the near hill foot (`mist=0.40`, `mist_span=(2,46)`, `haze_col=#a892a6`); wider variant reverted (greyed hills)
- [x] `pokhara_town.py`: `_lake_reflection()` sheen band wider/warmer (`-70..-8`, 0.13, `#8a8ea6`/`#e9b7a2`); EEVEE raytracing skipped
- [x] `save_town_blend.py`: 3D-env-gated `POKHARA_STILL_SCALE`/`POKHARA_STILL_SAMPLES` tuning overrides (default path untouched)
- [x] `tests/test_himalaya.py`: relief-smoothing guardrail + strict asset lookup guard; `himalaya self-check OK` under Blender 5.3.1
- [x] Final 1080x1920 hero/pan/jetty stills + 3-view sheet + hero_half inspected; default hero pixel diff max 0 / mean 0.0
- [x] Docs updated (`POKHARA_TOWN_LOG.md` pass 3, this checklist)

## 3-D Himalaya realism pass 4 (2026-12-30)

- [x] `himalaya.py::_dem_material()` rebuilt: satellite-luminance bimodal snow/rock mask + rib-relief alpenglow shading (fake normal gradient, geometry untouched) + lit-gated gold/grain palette + warm dusk grade; emission 1.08; haze 0.11
- [x] Geometry, sky, hills, lake, `him_snow`, `save_town_blend.py`, `LOOKS` untouched; `tests/test_himalaya.py` passes under Blender 5.3.1 (self-check OK, peak (-360, 820))
- [x] Final 1080x1920 hero/pan/jetty stills + 3-view sheet + hero_half + 3-up vs target/pass-3 inspected; default hero pixel diff max 0 / mean 0.000000
- [x] Docs updated (`POKHARA_TOWN_LOG.md` pass 4, this checklist)

## 3-D Himalaya realism pass 5 (2026-12-30)

- [x] Pass 5B environment kept: `himalaya_hills.py` darker 3-band forest ridges + canopy speck/dots, patterned mist + 4 soft foot fog cards; `pokhara_town.py::_lake_reflection()` far-shore slate->mauve->peach gradient + streaks (3D-gated only)
- [x] Pass 5A mountain rewrite rejected (flat painted slabs, seam/facet artifacts); `himalaya.py` stays at pass 4; experiment saved at `/tmp/himalaya_p5a.py`
- [x] `tests/test_himalaya.py` passes (`himalaya self-check OK ... peak (-360, 820)`)
- [x] Final 1080x1920 hero/pan/jetty with pass-4 mountain + pass-5B environment inspected (`/tmp/final5/sheet.jpg`, `hero_vs_target_p4.jpg`); default photo hero diff max 0 / mean 0.000000
- [x] Cloud unblock: `render-pokhara-town.yml` syntax fixed, `proplib.py` committed, release `pokhara-assets-v1` uploaded, 24-frame 3D sanity run passed on Actions

## 3-D Himalaya realism pass 6 (2026-12-30)

- [x] A (`himalaya.py`): snow-dominant rock mask from luminance + altitude + steepness + rib fields; white/pale-blue snow + pink-gold sunlit; cool hazy jagged `him_range`; warmer sky gradient + soft cloud bank; self-check OK
- [x] B (`himalaya_hills.py`, `pokhara_town.py`): three-band dark forest/mid/far palette, softer canopy contrast, cool patchy shore mist + fog cards; deep-to-hazy lake gradient + warm far-shore/temple glow (3D-gated)
- [x] Combined hero inspected (`/tmp/enh_final/hero_3d_540.jpg`); default photo hero vs `task3_check.png` diff max 0 / mean 0.000000; `tests/test_himalaya.py` OK
- [x] Commit `0b0f147` pushed to fork + render; short cloud run `52666600945` dispatched

## 3-D Himalaya realism pass 7 (2026-12-30)

- [x] Research done and corrected (`pokhara/notes/HIMALAYA_SUPPORTING_RESEARCH.md`): true peak bearings/heights relative to Machhapuchhre; Annapurna South -4.9, Hiunchuli +1.3, Gangapurna +19.2, Annapurna III +22.7, IV +37.0, II +42.2, Lamjung +54.4, Manaslu +75.6, Himalchuli +87.5, Dhaulagiri -21.5
- [x] Autoresearch loop (15 experiments, `/tmp/range_exp/results.tsv`): `_SKYLINE_PTS` + polar `_skyline_layer` arc, hidden gap saddle, softened Gangapurna shoulder, reworked `him_range_far` material + `him_east_ridge` spur; silhouette error 7.01 -> 0.168 (visual-first exp15; exp7 fallback at 0.096)
- [x] `tests/test_himalaya.py` passes (5 meshes, 404,625 verts, 790,200 tris, peak (-360, 820)); full-res hero/pan/jetty stills inspected
- [x] Default path: change lives only in 3D-gated `himalaya.py`; concurrent edits to `pokhara_town.py`/`tal_barahi.py` in the working tree are not part of this commit
- [x] Commit `49fec0f` pushed to fork + render; short cloud run dispatched

## 3-D Pokhara boats/temple/props update (pass 8, 2026-12-30)

- [x] Audited uncommitted town update (18 files, incl. new `pokhara_props.py` + 8 sign/poster textures); tests + local 3D stills OK
- [x] Committed `874ef35`, pushed fork + render; cloud run `52686747253` dispatched
- [ ] Download run `52686747253` artifact, verify ffprobe/contact sheet, replace `out/walkthrough_1080p.mp4`

## All-3D directive round (2026-12-30)

- [x] Archive 2.5D plans/scene + master plan §0.0 ALL-3D directive (`b9d5ae3`)
- [x] Single Harley in `townplan.harley_spots()` + Sahil R6 avatar rider in `pokhara_town.py`; no other Harleys/rider bikes in any set or clip (`837babe`, `a384c25`)
- [x] Telephoto `story.LENS_KEYS` + `render_town_walk.py` / `save_town_blend.py` lens use; 15 unit tests pass
- [x] T09 Himalaya pushed to ~4.2 km distant, 1.6x larger, stronger haze; `test_himalaya.py` OK (753,768 tris)
- [x] T12 town interior/hill village complete: bazaar arches, cart, bus shelter, dog, cows, chautari courtyards, stone hill path; check 43/43 elements, 11/11 beats, 1,974,238 tris; v2 snapshot (`a384c25`)
- [x] All sibling sets (`ambience`, `bench`, `lakeside`, `maidan`, `city`, `stall`, `village`, `rooftop`, `pagoda`, `sarangkot`, `seti`) all-3D, 0 Harleys, 0 photo backdrops, snapshots updated (`dd8cb44`, `93452cc`, `ab483a9`, `d4e0c26`)
- [x] Viewer all-3D Himalaya GLB + procedural sky, photo sky textures removed, single Harley; build + headless Chromium 0 errors (`56ed054`)
- [x] Remove obsolete photo `--himalaya` flags from tools/workflow; workflow always fetches DEM assets (`898eb89`)
- [x] Docs updated (`pokhara/README.md`, this checklist, `POKHARA_TOWN_LOG.md`)
- [ ] T18 full 360x640 draft playblast + fresh 1080x1920 storyboard stills
- [ ] T26 CI Blender pin/smoke run (needs push + dispatch with user OK)
- [ ] T27 final 86 s 1080x1920 cloud render (needs push + dispatch with user OK)
- [ ] Decide audio: 3 Harley pass-bys remain while the bike is parked
