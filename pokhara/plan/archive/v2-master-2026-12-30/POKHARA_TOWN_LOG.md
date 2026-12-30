# Pokhara Full Town + Walkthrough — Build Log

Plan: `C:\Users\gauta\.opencode\plan\2026-12-29-pokhara-town-walkthrough.md`
Checklist: `pokhara/notes/POKHARA_TOWN_CHECKLIST.md`
Status: Phase 1–3 done and committed (`07a376f`, `5687b62`, `9486e1a`). Phase 4–5 (walkthrough video) is being built now — see "Pending / next".

## Goal

The user asked for a **full city Pokhara Roblox town**: the old `pokhara_ambience` set felt cramped.

- "full city pokhara roblox town"
- "more space of lake"
- "full house instancing" (whole houses, not flat boxes)
- "so i can make a walk through"

Later the user added: a full 3D procedural Himalaya is worth trying, best-quality rendering matters, and a 1–3 hour GitHub Actions render is fine. Python + Blender is the primary path (not Three.js). Everything here is **opt-in**: no existing set, look, style or `settings.json` is edited.

## How the town is laid out

All numbers come from `bounce/render/townplan.py` (pure Python, no Blender needed). Units are studs: x east, y north, z up; the lake is on the −y side.

| item | value |
|---|---|
| Lake | `x -3000..3000, y -940..-12` (6,000 × 928) |
| Town land | `x -240..240, y -12..260` |
| House row templates | 6 (`newari_tall`, `newari_wide`, `ghar_hill`, `ghar_slate`, `shop_lakeside`, `shop_small`) |
| House plots | 210 total, 6 rows at y = 10, 32, 54, 76, 98, 120 → 34 / 34 / 35 / 36 / 36 / 35 houses |
| Hill houses | 220 tiny houses on terraced slabs, `x -230..230, y 132..250` |
| Cross lanes | 5 lanes, 7 wide, y 4..140: `x = -110, -55, 0, 55, 110` (the walk uses −55 and 55) |
| Promenade / road / footpath | `y -11.5..-6` / `-6..1` / `1..4`, x ±150 or ±180 |
| Ghat | `x -22..22, y -12.5..-5.5` |
| Bazaar street | `x -180..180, y 61..69` |
| Jetty | `x = -75`, `y -12..-44` |
| Temple island | centre `(-40, -95)`, radius 13 |
| Walk route | 12 keys (`WALK`), 0 → 86 s, eye height 3.6, opens looking at the lake |
| Walk speed | test cap 5.5 studs/s; actual max 4.7 studs/s (wave 12→22 s) |

## What was built (file map)

| file | what it does |
|---|---|
| `bounce/render/townplan.py` | Layout plan: constants, `house_plots()`, `hill_plots()`, `walk_route()`, `walkable_rects()`. Pure Python, deterministic for a fixed seed. |
| `bounce/render/townkit.py` | `Template` helper: merges one house (boxes + cones) into one mesh with several materials, then `place()` reuses that mesh as linked instances. |
| `bounce/render/setlib/pokhara_town.py` | Builds the set in Blender: lake + land, ghat, jetty, temples, boats, 6 house templates + 210 instances, 220 hill houses, lamps, stalls, benches, trees, bikes, headlands, photo backdrop. |
| `bounce/render/setlib/tal_barahi.py` | Hand-built Tal Barahi island: stone drum, three-tier pagoda with upturned eaves, gold finial (14.4 m top), two side shrines, prayer flags, railing, lamp posts, trees, moored boats. 20 meshes / 11,810 verts / 16,946 tris, 4 procedural wear materials (weathered stone, aged slate, aged gold, damp moss). |
| `bounce/render/setlib/pokhara_town.json` | Set metadata: `look: dusk`, surface, stage point, spots. |
| `bounce/tools/save_town_blend.py` | Builds the set headless and saves `pokhara_town.blend`; optional `--still <png>` and `--view hero\|pan\|jetty` (plus `--pitch`). |
| `tests/test_townplan.py` | 4 plan tests: vast lake, 210 non-overlapping plots clear of lanes, clear walkable route at ≤ 5.5 speed, deterministic output + 220 hill houses. |
| `tests/test_townkit.py` | Blender self-check: shared mesh, independent transforms, 2 materials, 11 faces, 13 verts. |
| `tests/test_tal_barahi.py` | Blender self-check: builds the temple, prints mesh/vert/tri counts and bounds. |
| `bounce/clips/pokhara_town/out/storyboard/` | QA stills: `task3_check.png` (hero), `task3_pan.png`, `task3_jetty.png`, `temple_close.png`, `temple_hero.png` (all 1080×1920). |

## Backdrop approach

- **Photo is the sky.** The far Himalaya is full-height 16:9 panels of `assets/textures/flow/01_peak_dusk.jpg` at `y = -860` (`H = 1000`, panel width 1777.8). The photo's sky is the visible sky — no world-sky fade, so there is no top seam or teal band.
- **Peak placed by hand.** The photo peak (`u 0.652`) is anchored at world `x = -250`, and the photo waterline (`v 0.775`) sits on the 3D lake plane (`z = 0.02`).
- **Lake hides the photo reflection.** The 3D lake is enlarged to `y = -940` so it covers the photo's reflected water.
- **3D ridges dropped.** The old far/mid 3D hill strips were removed (the photo's foothills replace them). Grassy headlands with pines are kept on both lake ends for side parallax.
- Extra mirrored panels only sit outside the lake-view frames (used for the west turn).

## Tests and checks

Run from the repo root in WSL. Results re-run 2026-12-29:

```
python3 -m unittest tests.test_townplan
# Ran 4 tests in 0.068s — OK

blender -b --factory-startup --python-exit-code 1 --python tests/test_townkit.py
# townkit self-check OK

blender -b --factory-startup --python-exit-code 1 --python tests/test_tal_barahi.py
# tal_barahi self-check OK | meshes 20 | verts 11810 | tris 16946 | bounds x[-53.3,-26.9] y[-107.0,-81.3] z[-1.60,14.42]
```

Build the `.blend` and one hero still:

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/save_town_blend.py \
  -- --out bounce/clips/pokhara_town/pokhara_town.blend \
     --still bounce/clips/pokhara_town/out/storyboard/task3_check.png --view hero
# saved -> bounce/clips/pokhara_town/pokhara_town.blend | objects 939 | house_meshes 8
# still -> bounce/clips/pokhara_town/out/storyboard/task3_check.png
```

Verified with the same command writing to `/tmp`: exit 0, `objects 939 | house_meshes 8`, 1080×1920 PNG, about 1 min 23 s wall (35.7 s for the render itself).

## Pending / next (Phase 4–5, being built now)

- Walkthrough clip: `bounce/clips/pokhara_town/story.py` (one 86 s camera path), `make.py` (draft playblast, 7 beauty stills at 2/15/25/45/58/70/84 s, timing probe, final).
- Full-3D Himalaya experiment, opt-in via `POKHARA_HIMALAYA=1`, to compare side by side with the photo backdrop.
- GitHub Actions frame-chunk render workflow `.github/workflows/render-pokhara-town.yml` using `bounce/tools/render_town_walk.py` (no Colab, free Actions minutes, 1–3 h+ accepted).
- 86 s ambience audio bed in `bounce/clips/pokhara_town/make_audio.py` (fade in/out, about −14 LUFS) and `finish.py` to grade + join frames + audio.
- Opt-in `cinematic` grade preset in `bounce/tools/grade.py` (existing `vivid` presets untouched).
- Final target: `bounce/clips/pokhara_town/out/final/walkthrough_1080p.mp4` (86 s, 1080×1920, 24 fps, audio, graded).

> Results pending: fill in timings and final paths after Phase 4/5 land.

## Himalaya hills / 3-D path (this session, 2026-12-29)

- `bounce/render/setlib/himalaya_hills.py` (new): `build()` returns three displaced heightfield ridge bands (near/mid/far, y -430..-1080, x [-1700,1700]) of dark forested foothills + misty mid/hazy far ridges sitting in front of the Machhapuchhre peak base. Elevation ramp + world-space forest-patch noise + crown speckle, slope-driven rock on steep faces (normal.z), strong bump, aerial haze toward #8e7f95 with distance. ~30 k verts, no external assets.
- `bounce/render/setlib/pokhara_town.py`: POKHARA_HIMALAYA=1 branch now calls `himalaya.build()`, `himalaya.build_sky()` then `himalaya_hills.build()` (old `him_foothills`/`him_mid` duplicates removed so the textured bands aren't doubled). Near hillside `town_hill_terrain` uses a meadow/scrub shader (contour bands + mottle + bump) instead of plain green; headland domes get the 3D forest shader + denser pines; ~130 pines scattered on the hillside clear of the hill houses. Default (photo) path untouched — pixel diff vs `task3_check.png` is 0.
- `.github/workflows/render-pokhara-town.yml`: new conditional step `Fetch 3D Himalaya assets (himalaya=3d only)` downloads `pokhara-assets-v1.zip` from a repo release `pokhara-assets-v1` via `gh release download` (GH_TOKEN) into `${{ runner.temp }}/assets`, unzips, and `POKHARA_ASSETS` is exported to the render steps (job-level env). Skips gracefully (warning) when gh is absent or the release/ZIP is missing — the 3D render then uses the procedural Himalaya fallback.
- `bounce/clips/pokhara_town/out/storyboard/hills_{hero,pan,jetty}.png`: QA stills rendered with `POKHARA_HIMALAYA=1` software EEVEE (about 30–40 s each).

**Asset credits:** Machhapuchhre DEM mesh `machapuchare-secad.glb` — CMPLab/secad, CC-BY 4.0. TerraPrinter mesh `machhapuchhre-terraprinter.com.glb` — TerraPrinter (optional).

**To make the Actions `himalaya=3d` render use the real DEM:** create a GitHub release `pokhara-assets-v1` in this repo and upload a ZIP `pokhara-assets-v1.zip` containing `machapuchare-secad.glb` (22.9 MB, required) and optionally `machhapuchhre-terraprinter.com.glb`. Or set the repo variable `POKHARA_ASSETS_URL` to a direct ZIP URL. The photo backdrop remains the default (`himalaya=photo`); `POKHARA_HIMALAYA=1` is opt-in.

- **Peak polish (`himalaya.py`)**: DEM summit anchored at world `(-360, -1380, 730)` (footprint 950) so the apex frames ~21% down-frame with uncropped flanks in hero/pan/jetty; snow ramp + altitude snow-lift, sun direction tuned to the visible face, blue-violet shadows, reduced pink haze; `build_sky()` now a dusk gradient (violet-blue → rose → cream glow low frame-right) with cloud bands. Test: `himalaya self-check OK | meshes 3 | verts 382153 | tris 746872 | peak (-360,730)`. Stills re-rendered; compare sheets `himalaya_compare_{hero,pan,jetty}.jpg`.
- **Backdrop grazing-turn fix (default photo path)**: wall chain widened to `k=-12..7`; each panel keeps its 140 m photo-sky strip plus a tall flat sky-colour strip (`town_backdrop_sky`, `no_haze`) matching the world fallback, so the lakefront turn (~29.5–30.5 s) shows clean sky instead of the plate edge or vertical streaks. Default hero still pixel diff vs `task3_check.png` = **0.0**.

## How to explore the town

**Walk around in Blender** (needs a screen, so WSLg on Windows):

1. Open `bounce/clips/pokhara_town/pokhara_town.blend` in Blender.
2. Press `Shift + backtick` (the key above Tab) to start walk navigation.
3. Move with `W A S D`, look with the mouse, `Q`/`E` to go down/up, scroll to change speed.

**Or render stills headless** (no screen needed):

```
blender -b --factory-startup --python-exit-code 1 --python bounce/tools/save_town_blend.py \
  -- --out /tmp/pokhara_town.blend --still /tmp/still.png --view hero   # or pan, jetty
```

## Known limits

- **No CUDA GPU here.** Renders use software EEVEE. A 1080×1920 still takes roughly 20–40 s once the scene is loaded (full build + save + still: ~1.5 min).
- **Interactive walk needs the Blender GUI** (WSLg or a desktop). Headless Blender can only render stills/frames.
- **House variety is 6 templates × linked instances** (plus 2 hill-house templates). No unique per-house geometry yet.
- **The backdrop is a photo plate**, not 3D geometry (the `POKHARA_HIMALAYA=1` experiment is testing full 3D).
- **Final video renders on GitHub Actions** (free minutes), not on this machine — local software EEVEE would take many hours.
- **Metadata check (2026-12-30):** `pokhara_town.json` already matches the code (5 lanes and 16:9 backdrop).

## 3-D Himalaya realism pass 2 (2026-12-29)

Prompt keyword direction: ancient forest, aerial perspective, reflecting pond, ground fog in hills with jungle, crepuscular rays.

- `bounce/render/setlib/himalaya.py`: DEM constants now `_DEM_PEAK = (-360.0, -1380.0, 820.0)`, `_DEM_WIDTH = 1500.0`, `_DEM_ZEXAG = 1.5`, `_DEM_YAW = 150.0`; env overrides `POKHARA_DEM_WIDTH`, `POKHARA_DEM_YAW`, `POKHARA_DEM_PEAK`, `POKHARA_DEM_FORK=0` (forced off for renders), `POKHARA_DEM_SMOOTH=0`.
- Relief smoothing `_smooth_dem_spikes(z, tris, iters=10, tau=None, protect_top=25.0, protect_floor=20.0)`: 10 Laplacian blur iterations, then soft-shrink residual by `tau = max(0.6, ptp(z)*0.0035)` ≈ 2.66 units; summit cap top 25 and valley floor bottom 20 protected. Verified delta absmax 2.661, 367,911 verts changed, z range preserved, summit stays 820.
- Terrain textures (CC0): ambientCG `rock023` and `ground037` from the Terrain3D demo assets (Terrain3D is Godot-only, so only the CC0 textures are reused), downloaded as 1024×1024 albedo+height RGBA PNGs to `assets/textures/himalaya/{rock023_alb_ht,rock023_nrm_rgh,ground037_alb_ht,ground037_nrm_rgh}.png`. Projected with explicit planar (X,Z) `SeparateXYZ`→`CombineXYZ` mapping (Blender Mapping scales before rotation, which caused aliasing) and shared `_warped_uv()` (~17° tilted bedding + low-frequency noise warp). Used by DEM material, `him_snow` snow/rock range material, and near/mid forest + far ridge hill materials (ground037 scale `(0.075, 1.05, 0.024, 0.40)` near, etc.).
- DEM/ranges palette & sky: snow ramp stops `#12162e` → `#ffffff` with altitude snow-lift (`maprange(alt,500,800)`), lambert gain over `_lambert` -0.14..0.62, shadow `(0.34,0.40,0.86)` → sun `(1.36,1.04,0.78)`; `build_sky()` retuned to dusty rose-mauve dusk gradient, warm orange glow screen-right, cream-pink cloud bands, plus new crepuscular sun-ray fan (`_rays()`, `ARCTAN2` angle noise, faded with height).
- Surrounding Annapurna skyline: new `_RANGE_PTS` and `him_range` ridge layer via `_ridge_layer` (`crest_y=-1480`, xs -1560..980, `noise_amp=0.10, crest_freq=0.026, wobble=34, sharp=1.20, taper=1.05, crag=0.15, x_taper=180.0`) using `him_snow`; added `crag` and `x_taper` params so ridge ends taper down to z=-8 and never show as vertical side walls. Research via obscura on Wikipedia: Pokhara panorama order Annapurna South (7219 m), Hiunchuli (6441 m), Machhapuchhre (6993 m), Annapurna III/Gangapurna/Annapurna IV/Annapurna II/Lamjung Himal; peaks placed at negative x = screen-right of Machhapuchhre.
- `bounce/render/setlib/himalaya_hills.py`: three ridge bands (near/mid/far, same y ranges) rewritten — tapered crest geometry (nx 760, 20 front rows), `_edge_taper(x, z, w=320.0)` drops band ends below the lake so open grid edges never show as walls; far band warm orange-brown rocky ridge with tilted strata, gully streaks, form shading; near/mid bands now read as old-growth jungle: deep teal-green/blue-violet palettes, 3-scale canopy noise (stands, tall conifer clumps, fine spires), dark crown gaps, warm low-sun grazing patches, wispy noise-driven ground-fog banks (`mist_span` per band), and aerial-perspective haze lifting toward warm dusty-rose horizon `#c2a4ae` with distance; form shading from sun direction `(0.55, 0.62, 0.56)`.
- QA: pan and jetty stills rendered with `POKHARA_HIMALAYA=1`; earlier grey rectangular slab behind the mountain flank (un-tapered `him_range` x=980 boundary wall) is gone. Default photo path untouched (no edits to `sets.py`, `render/blender_render.py`, `LOADOUTS`/`LOOKS`, old sets, `settings.json`); hero pixel diff vs `task3_check.png` stays 0.0. `tests/test_himalaya.py` updated (DEM identified by `ob.name.startswith("him_machhapuchhre")`, non-DEM materials may use `TEX_IMAGE`, summit z allowed 700–860, min y ≥ -2500) and passes under Blender.
- Mountain detail + pond polish: `_dem_material` now adds two world-space ridged crag scales (`_crag()`) and stronger rock023/ground037 height+luminance weights (rock 0.44/0.26, ground 0.18/0.10), lowers the snow-lift to 0.18, and exposes slate/amber rock on steep faces via normal.z (`slope_f` 0.74..0.42, rock mix 0.50) so the snowfield breaks into ribs instead of a flat white face. Final sky rays: angle*22, shaft window 0.50..0.62, weights 0.60/0.40, cap 0.50, colour `#ffe0b4`. `pokhara_town.py` 3D branch calls new `_lake_reflection()` (emission sheen on `town_lake`, streak noise 0.70..1.0, y fade -52..-14, strength 0.11, `#667391` to `#e2b09e`) for the reflecting-pond band at the far shore; default path untouched.
- Credits to publish with any 3D render: Machhapuchhre DEM — CMPLab/secad, CC-BY 4.0 (`machapuchare-secad.glb`); textures `rock023` & `ground037` — ambientCG, CC0. `assets/textures/himalaya/` is ~12 MB untracked.

## 3-D Himalaya realism pass 3 (2026-12-29)

Iterative pass on the opt-in `POKHARA_HIMALAYA=1` hero. Tuning loop: 540x960 hero stills via 3D-env-gated `POKHARA_STILL_SCALE`/`POKHARA_STILL_SAMPLES` overrides in `save_town_blend.py` (~28-37 s each, build+save+render); one change at a time, each compared against `/tmp/fin_h8/hero.png` (baseline) and `task3_check.png` (target).

| Change | Kept? | Result |
|---|---|---|
| Sky `_rays()` fan: angle freq 22 -> 44 + second lobe 64 at another azimuth, caps 0.46/0.38/0.44, weights 0.44/0.26/0.28 | kept | several distinct crepuscular shafts instead of one soft pillar |
| Sky localized peach `_cumulus()` bank (dome px -0.90, py -1.32, rx 0.36, ry 0.14, zc band 0.33-0.49; mauve underside -> peach crown) | kept | soft warm cumulus band low screen-right; subtle, not noisy |
| `_smooth_dem_spikes`: `iters` 10 -> 4, `tau` factor 0.0035 -> 0.0018 (~1.48 units) | kept | crest ribs/crags return slightly, no spikes; `_DEM_WIDTH` stays 1500 (no mesa) |
| `_dem_material` shadow gain (0.34,0.40,0.86) -> (0.27,0.31,0.74) | kept | slightly deeper blue-violet shadows, no tan tint |
| Ramp rock stops `#4a3f5c -> #c27c46 -> #e0a35f -> #f6e2c8` (0.15-0.47) | kept | near-neutral alone; supports amber rock vs clean snow |
| `_crag` amplitudes -0.22/-0.11 -> -0.30/-0.16 | kept | slightly stronger rib/groove contrast |
| Slope rock overlay: slope_f 0.80..0.44, mix 0.50 -> 0.66, rock_col `#3f4874` -> `#c68a54` by lam | kept | more slate-blue/amber rock on steep faces |
| Clean snow layer (snow_w from `detail` 0.48..0.64, `#8f97c4` -> `#fff6e8` by lam, 0.78 mix) after the rock gain multiply | kept | snow reads crisp cream-white / blue shadow, not warm-multiplied beige |
| `pokhara_town.py::_lake_reflection()`: fare -52..-14 -> -70..-8, To Min 0.06, strength 0.11 -> 0.13, `#8a8ea6`/`#e9b7a2` | kept | wider, warmer far-shore sheen band; raytracing skipped (previous attempt greyed hills / 2.5 min; no budget for a >40% risk) |
| `himalaya_hills.py`: near palette modestly darker (`#091713/#26452f/#62733b/#856e40`), `mist` 0.34 -> 0.40, `mist_span` (4,62) -> (2,46), `haze_col` `#93849a` -> `#a892a6` | kept | greener crest + more defined warm fog band at the lake foot; no grey wash |
| Wider hills variant: near mist 0.43 / span (2,72) + lighter pink haze_col in all haze, darker mid/far | reverted | washed/greyed the near hill (same failure as pass 1 d) |
| `_lambert` range -0.14..0.62 -> -0.08..0.82 | reverted | lightened/de-gilded the face, paler than before |
| DEM yaw sweep 130/170, `_DEM_WIDTH` sweep, near-crest pines | skipped | framing already verified; budget spent on sky + material |

- Tests: `tests/test_himalaya.py` adds (a) relief-smoothing guardrail on a 24x24 synth grid (sin ramp + noise + 18-unit spike: max vertex change <= 1.2, spike trim < 2.0) and (b) `_find_glb()` strict guard (`POKHARA_ASSETS_STRICT=1` searches only `POKHARA_ASSETS` and raises `RuntimeError` when missing; graceful fallback when unset). Result: `himalaya self-check OK | meshes 4 | verts 391953 | tris 765844 | bounds x[-1560.0,980.0] y[-2313.7,-420.0] z[-8.00,820.00] | peak (-360.0,820.0)`.
- Final 1080x1920 stills (`POKHARA_HIMALAYA=1`, 8 samples): hero 36 s, pan 36 s, jetty 36 s; default photo hero 16 s; tuning 540x960 stills 28-37 s.
- Default path pixel diff vs `task3_check.png`: max 0, mean 0.000000.
- Final artefacts: `/tmp/t3/final/{hero,pan,jetty}.png`, `sheet.jpg` (3x 360x640), `hero_half.jpg`, `default_hero.png`.
- Remaining weak spots vs target: DEM snow still reads as pale cream/pink blotches rather than crisp rock ribs/couloirs, no golden alpenglow field on the left face; hills stay green instead of dark blue-violet forest layers with a warm brown mid ridge; lake lacks true mirror reflections; cumulus bank is soft, not sculpted.

## 3-D Himalaya realism pass 4 (2026-12-30)

Iterative pass on the mountain face + skyline of the opt-in `POKHARA_HIMALAYA=1` hero. Diagnosed first: the DEM `Geometry Normal` is view-facing and nearly uniform over the camera-facing face (`dot(N, sun)` 0.44-0.71, so the old `_lambert` gain saturated to a flat pale cream/pink wash) and the old snow layer overwrote ~78% with a flat colour. Rebuild: `_dem_material` now drives snow/rock from the satellite image's bimodal luminance (rock ~0.45, snow ~0.85) with a narrow smoothstep, carves it with world-space fall-line ridged-noise ribs (`_rib`, power-shaped), and fakes relief shading by subtracting X/Z rib gradients from the geometry lambert plus a left-to-right world-x bias and a sun-facing-snow/shaded-rock coupling; CC0 rock023/ground037 grain is re-centred to zero mean (linear albedo 0.30, height 0.60) and breaks the snow/rock edge jagged. Palette: snow `#2f2d44` shadow -> `#ffe4b8` lit -> `#ffbe62` gold (gold weighted by `lit`); rock `#1e1c29` shadow -> `#d07f38` lit, grain highlights also weighted by `lit` (fixes whole-face orange tint); dusk warm grade x(1.14, 0.96, 0.78); emission 1.45 -> 1.08; skirt fade and haze kept (haze 0.16 -> 0.11).

| Change | Kept? | Result |
|---|---|---|
| Rewrite `_dem_material` (satellite-lum snow mask + rib-relief lighting + new palette, emission 1.45) | tuned | first cut: better structure but snow mask too narrow -> mostly orange rock |
| Grain re-centred (0.52/0.58 -> 0.30/0.60 linear), mask mods strengthened, deeper shadow/snow palette | kept | snow patches return, blue shadows appear; still flat/pale |
| Gold overlay + grain highlights gated by `lit` (were mixed into shadow too) | kept | removed the whole-face tan/orange cast; shadows read slate-violet |
| Warm grade, shadow desaturation, emission 1.22 -> 1.16 -> 1.08, lit ramp 0.46..0.66 -> 0.57..0.67 | kept | mountain mean moves from [157,144,153] toward target [133,118,121]: final 1080 hero [130,115,123] |
| Mask threshold 0.455..0.505 -> 0.640..0.680 on msk (satellite bimodal layout dominates, rib mods -0.42/-0.30 -> -0.22/-0.18, R2 -0.10) | kept | larger coherent rock/snow masses; crisp edges |
| Rib fall-line elongation sweep (Z scale 0.0032 / 0.0060 / 0.0042, R1 0.0020, R2 0.010) | 0.0042 kept | 0.0060 turned streaks into camo blobs; 0.0032 dripped; 0.0042 balanced |
| Geometry / `_smooth_dem_spikes`, `him_snow`/`him_range`, sky, hills, lake, `LOOKS`, `save_town_blend.py` | untouched | no risk to pass-3 sky/hills/lake or the default photo path |

- Mountain-region value stats (1080x1920 hero, rows 150-900 x cols 0-620): target mean [133,118,121], lum q05/25/50/75/95 = 69/95/129/141/175, R-B +11.9, B-R q90 13; pass 3 mean [150,132,136], q 97/119/132/159/172, R-B +14.2; pass 4 mean [130,115,123], q 58/95/120/152/165, R-B +6.9, B-R q90 19 (more contrast at both ends, mean and q25 match; shadows a bit more periwinkle than target).
- Tests: `blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py` -> `himalaya self-check OK | meshes 4 | verts 391953 | tris 765844 | bounds x[-1560.0,980.0] y[-2313.7,-420.0] z[-8.00,820.00] | peak (-360.0,820.0)` (unchanged geometry; test file untouched).
- Tuning loop: 540x960 hero 26-29 s, 270x480 fast diagnostics ~8 s; final 1080x1920 stills (`POKHARA_HIMALAYA=1`, 8 samples): hero 32 s, pan 33 s, jetty 33 s; default photo hero 13 s.
- Default path pixel diff vs `task3_check.png`: max 0, mean 0.000000 (hero 1080x1920). 3D hero vs pass 3 mean abs diff 7.12/255.
- Final artefacts: `/tmp/t4/final/{hero,pan,jetty}.png`, `sheet.jpg` (3x 360x640), `hero_half.jpg`, `hero_vs_target_baseline.jpg` (target | pass 3 | pass 4, 540x960), `default_hero.png`.
- Remaining weak spots vs target: DEM face reads as camo-like snow/rock patches rather than the target's big diagonal strata (one broad golden rock face upper-left, dark central rock wall, lower snowfield); shadows still a touch periwinkle and warm gold could be pushed further; `him_range` skyline on the right stays salmon-mauve (untouched `him_snow`); geometry/crest silhouette unchanged.

## 3-D Himalaya realism pass 5 (2026-12-30) — environment pass merged, mountain experiment not merged

Two isolated worktrees were run in parallel on top of pass 4 (`efc9c4c`): one on the mountain (`himalaya.py`) and one on the hills/lake (`himalaya_hills.py`, `pokhara_town.py`).

### Kept: forested hills, mist, lake (pass 5B)
| Change | Kept? | Result |
|---|---|---|
| `_PALETTE` retune near/mid/far (dark blue-green + olive + warm stands; dark indigo/plum mid; warm rose-brown far) | kept | dark forested multi-tone ridges instead of light sage mounds |
| Lower rock023/ground037 box-texture weights (0.34/0.08/0.12), stronger canopy speck/dots/clump | kept | removes diagonal scraped-soil smear; stippled canopy reads |
| `_BANDS` / `_crest_h`: near bumps raised at sides, mid/far moved/undulated (crest -645/-700), +10-25 m treetop jitter | kept | three visible ridge layers in front of the mountain apron |
| Patterned mist in hill material + 4 free-air soft fog cards at the far-shore foot (opacity 0.18-0.26, billow falloff) | kept | pooled foot mist, no hard card edges; fog-card wedges/grey wash variants reverted |
| `_lake_reflection()`: fresnel-ish far-shore gradient slate-blue -> mauve -> peach, depth-stretched streaks + calm bands, constant blue lift | kept | deeper blue lake with ripple grain and subtle warm far-water tint; no raytracing |
| Foreground headland | skipped | budget spent on hills/fog/lake |

### Not merged: mountain geology/light experiment (pass 5A)
Tried a full `_dem_material()` rewrite: broad fall-line gully/buttress mask, grazing sun `(0.95,0.16,0.10)`, baked per-vertex cavity/sun-dot attributes, cooler jagged `him_range` + `_mid_cool_material()`. Palette stats moved closer to target (mean [140,126,131], R-B +9.2 vs target +10.1), but the face lost pass-4 fine stipple and read as flat painted slabs; baked cavity attributes produced a visible vertical UV-seam line and triangular facets (even after welding seam vertices and softening cavity). Compared side by side at 540x960, pass 4 mountain + pass 5B environment (final kept state) beat it, so `himalaya.py` stays at pass 4. Experiment saved at `/tmp/himalaya_p5a.py` only.

- Merge check (pass 4 `himalaya.py` + pass 5B env): `tests/test_himalaya.py` -> `himalaya self-check OK | meshes 4 | verts 391953 | tris 765844 | bounds x[-1560.0,980.0] y[-2313.7,-420.0] z[-8.00,820.00] | peak (-360.0,820.0)`.
- Final 1080x1920 with `POKHARA_HIMALAYA=1` @ 8 samples: `/tmp/final5/{hero,pan,jetty}.png` + `sheet.jpg`, `hero_half.jpg`, `hero_vs_target_p4.jpg` (target | pass 4 | pass 5 kept). 540x960 merged check ~81 s under shared CPU; finals ~40-45 s each.
- Default photo hero (`POKHARA_HIMALAYA` unset) vs `task3_check.png`: absdiff max 0, mean 0.000000.
- Cloud pipeline: `render-pokhara-town.yml` fixed (`runner.temp` removed from job-level env, `4fcfb67`); committed `proplib.py` rowboat/Bullet props (`7f2adb7`) required by `pokhara_town`; release `pokhara-assets-v1` created on `sahilstha0007/town-story-render` with `pokhara-assets-v1.zip`; 24-frame 540x960 3D sanity run `52591538682` succeeded on Blender 5.0.1 (real DEM imported, frame 1 matches local).
- Remaining weak spots: mountain still stylised camo/snow patches, no golden alpenglow field; hills now dark layered but flatter/more purple-brown than target forest; mist band is subtle and partly reads as a flat strip; lake reflection faint; right `him_range` salmon base only partially hidden by hills.

## 3-D Himalaya realism pass 6 (2026-12-30) — snow mask, sky, hills, lake (2 parallel agents, merged)

Two agents worked in parallel on disjoint files in the main checkout: A on `himalaya.py` (mountain mask + `him_range` + sky), B on `himalaya_hills.py` / `pokhara_town.py` (hills, mist, lake).

| Area | Change | Result |
|---|---|---|
| Mountain (`_dem_material`) | snow/rock mask = satellite luminance + altitude + world-normal steepness + down-slope rib fields; rock only on steep/rib faces; softer lighting ramps; snow white/pale blue, sunlit pink-gold, rock slate/rose-tan/gold; emission 1.08 -> 1.30 | white alpine massif with warm tan rock ribs and snow glacier flank instead of peach/slate camo |
| `him_range` | new cool blue-lavender hazy `range` material (emission 0.60), more crest noise/crag | right-hand range jagged, cool and distant instead of a salmon band |
| Sky (`build_sky`) | compressed gradient (blue-violet -> rose -> apricot low), stronger warm horizon glow, flat rose overlay limited to low rays, rays weight ~0.10, softer wider `_cumulus` warm cloud bank at right | smooth dusk gradient with a soft cream-peach cloud bank; smeary rays gone |
| Hills (`himalaya_hills.py`) | near dark blue-teal forest, mid indigo with cool haze, far dusty rose-brown; lower meadow/speck/warm-patch contrast; patchier lower mist; `_FOG_CARDS` cool blue-lavender uneven drifting banks | three distinct forest/ridge layers, hard pale shore strip replaced by soft wispy mist |
| Lake (`_lake_reflection`) | broad deep-blue -> hazy-blue `w_far` gradient, far-shore rose band `w_shore`, subtle warm temple/lit-shore glow, strengths 0.12/0.23/0.36 | deep foreground, hazy mid-lake, warm far-shore reflection blending into mist |

- `tests/test_himalaya.py` -> `himalaya self-check OK | meshes 4 | verts 391953 | tris 765844 | bounds x[-1560.0,980.0] y[-2313.7,-420.0] z[-8.00,820.00] | peak (-360.0,820.0)`.
- Default photo path hero vs `task3_check.png`: absdiff max 0, mean 0.000000.
- Combined 1080x1920 hero 3D still: `/tmp/enh_final/hero_3d.png` (+ `hero_3d_540.jpg`); agent finals in `/tmp/enh_a/`, `/tmp/enh_b/`.
- Commit `0b0f147` pushed to `fork` and `render`; cloud short run `52666600945` dispatched (384 frames, 1080x1920, 8 samples, 3D, auto-join).
- Remaining weak spots: rock/snow edges still soft/blotchy in close-up (no fine crag streaks), cloud bank is a wide soft smear, temple reflection is a general warm glow not a mirror shape, near forest slightly more teal/grainy than target's dark navy.

## 3-D Himalaya realism pass 7 (2026-12-30) — research-accurate supporting Himalaya skyline

Deep research (`pokhara/notes/HIMALAYA_SUPPORTING_RESEARCH.md`, raw refined spec in `/tmp/range_research/`) corrected the old assumption that the neighbours were low distant teeth: from Phewa Lakeside the real supporting peaks subtend 0.77-0.92 of Machhapuchhre's apparent height. Caught and fixed a reference-bearing error in the research (Machhapuchhre from Lakeside is 341.8 deg, not 358.85); corrected offsets from Machhapuchhre: Dhaulagiri I -21.5, Annapurna South -4.9, Hiunchuli +1.3, Gangapurna +19.2, Annapurna III +22.7, Annapurna IV +37.0, Annapurna II +42.2, Lamjung +54.4, Manaslu +75.6, Himalchuli +87.5. Annapurna I is hidden behind Hiunchuli.

Autoresearch loop (geometry-only silhouette evaluator: projects range crest into the hero camera, compares to the spec profile; keep/discard, 15 experiments, `/tmp/range_exp/results.tsv`):
| Change | Result |
|---|---|
| `_SKYLINE_PTS` piecewise profile from corrected spec, polar `_skyline_layer` arc at R=1450 (perspective-corrected crest heights, hero+pan weighted) | silhouette error 7.01 -> 0.10-0.17; peaks at real bearings/heights instead of small generic teeth |
| hidden-gap flat 0.40 saddle behind Machhapuchhre east ridge (+11..+18.5 deg), Gangapurna left shoulder softened (0.58 -> 0.768 instead of 0.40 -> 0.72 vertical step) | no spike peeking beside Machhapuchhre; less wall-like |
| `him_range_far` material reworked (camera-side warm/cool light, non-vertical patch noise, snowier) + new `him_east_ridge` foreground spur (crest y=-880) | right massifs read as layered hazy snow peaks, lower cliff masked; organ-pipe vertical streaks removed |
| exp7 pure-silhouette best (E 0.096) vs exp15 final (E 0.168) | kept exp15 (visual-first: softer right-hand massif) |

- Final stills (1080x1920): `/tmp/range_exp/{hero_full,pan_full,jetty_full}.png` + `*_540.jpg`; hero shows Annapurna South shoulder at left edge, wide snow wall + Hiunchuli ridge right of Machhapuchhre, Gangapurna dome and Annapurna III jagged snow summit on the right; pan/jetty show the same range further right.
- `tests/test_himalaya.py` -> `himalaya self-check OK | meshes 5 | verts 404625 | tris 790200 | bounds x[-1894.0,980.0] y[-2313.7,991.8] z[-8.00,820.00] | peak (-360.0,820.0)`.
- Default photo path: our change touches only `himalaya.py` (3D-gated in `pokhara_town.py`); however the working tree now has concurrent edits to `pokhara_town.py`/`tal_barahi.py` from another session, so a fresh default hero no longer matches `task3_check.png` (diff in boats/temple/sky corner) — that diff is from those edits, not from pass 7.
- Commit `49fec0f` pushed to fork + render; short cloud run dispatched.
- Remaining weak spots: right massif is somewhat steep/dark-faced at the col and its rock faces still a bit blotchy; foreground brown ridges hide the lower flanks; Annapurna II/IV/Lamjung/Manaslu/Himalchuli/Dhaulagiri only show in wider views, not checked in stills beyond the arc bounds.

## 3-D Pokhara boats/temple/props update included in render (pass 8, 2026-12-30)

Previous pass-7 clip came from commit 49fec0f and missed the uncommitted town update from another session. Audited and committed them as `874ef35` (18 files): `pokhara_town.py`, `tal_barahi.py`, new `pokhara_props.py` (vegetation/props library), `proplib.py` (unified rowboat fleet, Kit lathe/tube/loft/merge, Bullet spokes/fenders), `nepalikit.py`, `townkit.py`, `townplan.py`, their self-check tests, and the 8 hard-loaded sign/poster textures under `assets/textures/flow/` (23-28, 32-33).

Checks before commit: `test_townplan.py` PASS (5 tests), Blender `test_townkit.py` / `test_pokhara_props.py` / `test_himalaya.py` self-checks OK, `py_compile` clean, local 540x960 3D hero/pan/jetty stills rendered with no errors (pan/jetty Blender exit 139 after saving images — benign shutdown crash, images written and fine). Audit confirmed all local imports resolved and untracked `pokhara_props.py` was the only new module; backdrop `01_peak_dusk.jpg` is not needed in 3D mode.

Cloud short render dispatched: run `52686747253` (commit `874ef35`, 16 s/384 frames, 1080x1920, eevee 8 samples, 3D Himalaya, auto-join); watcher agent delivering to `bounce/clips/pokhara_town/out/walkthrough_1080p.mp4`.

Still not committed: `assets/textures/flow/` remainder (other 38 flow plates, 40 MB total, mostly backdrop/sky/sprites unused by 3D path), `pokhara-backdrop.jpg`, and the ~450 unrelated dirty files.

## All-3D directive round (2026-12-30)

User directive: all-3D everywhere (no 2.5D photo backdrops/cards), grand distant telephoto Himalaya behind a big Phewa Tal and huge Tal Barahi, and only ONE full-black Harley-Davidson ridden by Sahil's character.

- **2.5D archived** (`b9d5ae3`): `pokhara/plan/archive/2.5d_deprecated/` (2 plans + README), `pokhara/archive_2.5d/pokhara-25d.blend`; master plan §0.0 ALL-3D DIRECTIVE overrides old photo lines.
- **All 12 sets all-3D**: `pokhara_town`, `pokhara_ambience`, `pokhara_bench`, `pokhara_lakeside`, `pokhara_maidan`, `pokhara_city`, `pokhara_stall`, `pokhara_village`, `pokhara_rooftop`, `pokhara_pagoda`, `pokhara_sarangkot`, `pokhara_seti` — photo backdrops, peak plates, moon cards and sky photo cards removed; procedural per-look sky + `himalaya.build()` + `himalaya_hills.build()`; 3D moon for dusk/morning/night on the pagoda/sarangkot/seti sets.
- **Single Harley**: `townplan.harley_spots()` now returns one spot `("harley", -72.0, 4.7, -88.0)` (lakeside pullout bay, t≈29 s). `pokhara_town.py` strips the catalog `harley_rider`'s blocky rider, imports Sahil's R6 avatar (`assets/avatars_classic/sahil` via `rbx_import.import_avatar`, root scale 0.68) and poses him on the seat/grips/footboards. Removed 3 cruising town riders; `pokhara_ambience/story.py` `RIDERS=[]`; all sibling sets audited at 0 Harleys.
- **Himalaya pushed distant/telephoto**: `_DEM_PEAK=(-1350, -3985, 1320)` (~4.2 km from hero eye, summit ~17° elevation), `_DEM_WIDTH=2400` (1.6x), `_RANGE_RADIUS=4300`, stronger cool aerial haze, `himalaya_hills.py` height scale 0.56, legacy flat foothill strips removed. `tests/test_himalaya.py`: `meshes 2 | verts 385667 | tris 753768 | peak (-1350.0, 1320.0)`.
- **Town gate** (`pokhara_version.py check --set pokhara_town`): **43/43 elements, 11/11 story beats, 1024 objects, 989 meshes, 16 lights, 189 materials, 1,974,238 tris** (DEM collapsed to 22% = ~158k tris for the distant backdrop; valley trees 192→24; Tal Barahi island/pagoda enlarged 1.22x). Snapshot `pokhara_town` v2 archived (`a384c25`). T12 added bazaar arches at x=±55, street cart, bus shelter, sitting dog, 2 cows, 3 chautari courtyards with rooftop kits, winding stone hill path.
- **Telephoto lens**: `story.LENS_KEYS` 30° lake reveal/overlook, 34° lakeside, 40° Sahil bay, 44-54° lanes/bazaar/hill, applied by `render_town_walk.py` and `save_town_blend.py`; `test_townplan` + `test_pokhara_town_cam` = 15 tests OK.
- **Sibling all-3D snapshots**: ambience v2, bench v4 (1.16M tris), lakeside v2 (353k), maidan v2 (266k), city v2 (1.03M), stall v2 (245k), village v2 (285k), rooftop v2 (267k), sarangkot v2, seti v2, pagoda v1 (first snapshot, all-3D). All flat% 0.0; photo-backdrop audits clean.
- **Viewer all-3D**: photo sky band + 7 `public/textures/sky/*.jpg` removed; `public/models/himalaya.glb` (2.08 MB, 74,319 tris, vertex colors + per-TOD haze shader) loaded in the sky group; single Harley in `town.json`; CI workflow checks GLB exists and sky texture dir gone. `npm run build` passes; headless Chromium (1280x720 + 390x844) 0 console errors, screenshots `/tmp/qa_viewer_3d/`. Viewer keeps `HIM_SCALE=0.62`, `HIM_SHIFT_Z=1000` so the summit stays inside the camera's 4200 far plane.
- **Tools cleanup** (`898eb89`): removed `--himalaya photo|3d` / `POKHARA_HIMALAYA` from `save_town_blend.py`, `render_town_walk.py` and `render-pokhara-town.yml`; workflow always fetches the DEM asset release; `save_town_blend.py` uses `story.lens(key[0])`; `make.py draft --workers N` (default 4, `settings.blender_exe()`).

### Limits / not yet verified
- No full 86 s local draft playblast or 1080x1920 storyboard/final yet; only per-beat QA stills (`/tmp/qa_t12/`) and hero stills for sibling sets.
- `make_audio.py` still has 3 Harley pass-bys around 46-66 s even though the bike is parked; listen and decide.
- R6 avatar has rigid limbs: legs are rotated straight forward to the footboards (no knee bend); root scale 0.68.
- CI pins Blender 5.0.1 while local is 5.3.1; no cloud dispatch has been done since the all-3D changes (needs explicit user go-ahead).
- Multi-set builds in one Blender process can hit a DEM graft fallback (procedural Himalaya); single-set renders use the real DEM.
- `him_range` / `machhapuchhre` are both mapped to the snow haze shader in the viewer; the viewer peak is hazy/pale by design.
