# Pokhara Lakeside + Town + Harley-Davidson — Master Execution Plan (for DeepSeek Agent)

> **Purpose:** Completely self-contained, cold-start execution plan for a coding agent (DeepSeek) with zero prior chat history. Covers **everything remaining** for **Pokhara Lakeside**, **Pokhara Town**, **Royal Enfield Bullet → Harley-Davidson cruiser conversion**, **living motion / cast / multi-TOD / audio**, **all 10 sibling `pokhara_*` sets**, **cross-platform GLB + Three.js/Jolt + Roblox export**, and **cloud 1080p final render**.
>
> **Written:** 2026-12-30 · **Repo root (WSL):** `/home/sahil/town-story-engine` (Windows UNC: `\\wsl.localhost\Debian\home\sahil\town-story-engine`) · **Follows:** `.claude/skills/writing-plans/SKILL.md`.

---

## 0.0 ALL-3D DIRECTIVE (2026-12-30, overrides any photo/2.5D line below)

The Pokhara program is **all-3D**: no photo backdrop planes, peak/sky/moon cards, or photo skylines
in any set. The 3D Machhapuchhre/Himalaya (`himalaya.build()`, `himalaya_hills.build()`) plus a
procedural world sky per look (and a 3D moon for night) are the only scenery path, including
`pokhara_town.py`'s default. Old 2.5D plans and the `pokhara-25d.blend` blend are archived under
`pokhara/plan/archive/2.5d_deprecated/` and `pokhara/archive_2.5d/`. Wherever this plan says
`--himalaya photo|3d`, "photo peak plates", or swapped `01/04/05/06_peak_*.jpg`, read it as: 3D
Himalaya + per-look sky only. Signage/menu boards (`pic_plane` with shop signs) stay.

---

## 0. Cold-Start Operating Rules (READ FIRST — NON-NEGOTIABLE)

1. **Environment:** Linux inside WSL Debian (`/home/sahil/town-story-engine`). `blender` on `PATH` is **Blender 5.3.1** (`~/.local/bin/blender`); `/usr/bin/blender` is old `4.3.2`. GitHub Actions workflow `.github/workflows/render-pokhara-town.yml` currently downloads **5.0.1** (pin/verify in Task T26).
2. **ONE Blender render at a time.** Never run parallel Blender processes — software EEVEE on CPU thrashes and invalidates timings. Always run render steps sequentially.
3. **Opt-in only / zero regressions:** Never break legacy looks (`dusk`, `day`, `night`, `cinematic_warm`), `vivid`, `cinematic`, `settings.json`, or non-Pokhara sets. Add new optional kwargs/names with defaults preserving legacy output (verify pixel diff `0` on legacy paths where applicable).
4. **Never touch unrelated dirty files or commit with `git add -A`.** The working tree has pre-existing unrelated modifications (`avatars_r15/`, `CHARACTERS.md`, `SAHIL.md`, `LOOKISM_R15.md`, `bounce/clips/lookism_*`, `bounce/render/manhwa_look.py`, `bounce/render/vfx.py`, `settings.json`, etc.). Always stage **explicit file paths only**.
5. **External concurrent edit note:** `bounce/render/setlib/himalaya.py` has an uncommitted supporting-peaks change (`_SKYLINE_PTS`, +236/-26 lines, wraps north to `y = +531.0`) with an external mtime (`2026-12-30 04:36 UTC`). Inspect `git diff bounce/render/setlib/himalaya.py` and render before modifying it; do not silently discard it.
6. **Determinism:** Every layout, scatter, geometry, and animation function must be a pure deterministic function of `seed` or `t = (frame - 1) / fps`.
7. **One task = one gate = one commit** (explicit paths). Never claim a visual task is done without rendering and inspecting the PNG/JPG proof.
8. **Use installed cross-platform skills** (portable Markdown in `.claude/skills/<name>/SKILL.md` and `.opencode/skills/<name>/SKILL.md` — see §9). Note: `blender-environment-kits` upstream examples mention `skills/blender-core/scripts/run_in_blender.py`; in this repo invoke `blender -b --factory-startup --python-exit-code 1 --python <script>` directly.
9. **Audio honesty:** Agents cannot hear audio. Verify loudness/peaks/duration with `ffmpeg`/`ffprobe` (`loudnorm`, `ebur128`) and ask the human user to listen.
10. **Git remotes:** `fork` = `sahilstha0007/town-story-engine`, `render` = `sahilstha0007/town-story-render` (Actions dispatches run here with `-R sahilstha0007/town-story-render`), `origin` = upstream (never push to `origin`). Never push without explicit user instruction.

---

## 1. Current Verified State Snapshot (Starting Point)

Everything below is **already done and passing** as of 2026-12-30:

| Area | File(s) | Current State |
|---|---|---|
| Layout & heightfield | `bounce/render/townplan.py`, `tests/test_townplan.py` | **5/5 OK.** `210` house plots (`6` rows: `10,32,54,76,98,120`), `220` hill plots (`132..250`), `5` cross lanes (`-110,-55,0,55,110`, width `7`), `BAZAAR` (`y=61..69`), `LAKE` (`-3000..3000, -940..-12`), shared undulating `hill_z(x, y)`, row `y=54` flipped to `face=1, yaw=180` (active south bazaar fronts), `side_open` lane tags. |
| Instancing + UVs | `bounce/render/townkit.py`, `tests/test_townkit.py` | **OK.** Shared bpy Mesh datablocks with world-space box/planar `UVMap` on every `box()`/`cone()` face. |
| Nepali house kit | `bounce/render/nepalikit.py` | Opt-in `side_windows=False` added (enabled in `pokhara_town.py` so lane gables have carved windows). **Still lacks S06 `detail=True` v2 depth** (recessed windows, shutters, *tikijhya*, rafter ends, drain pipes, AC/meter boxes, rooftop tanks/solar/clotheslines). |
| Tal Barahi island | `bounce/render/setlib/tal_barahi.py`, `tests/test_tal_barahi.py` | **OK (`20` meshes, `19,964v`, `32,342t`).** 3-tier pagoda, upturned eaves, finial, hanging brass eave bells, softened non-zebra slate roof, 80-tri displaced mossy boulders, unified merged `proplib` rowboats. |
| Props (`rowboat`, `bullet`) | `bounce/render/proplib.py` | `_rowboat` v2 (`2,052v/3,842t`, ribs, floorboards, cleat, coiled rope, horizontal oars; **tiny micro-bug: white sheer stripe on `rowboat_red` stops ~0.1 m short of stern transom**). `_bullet` v2 (`5,828v/10,500t`, grounded `z=0.000`, Royal Enfield single-cylinder) **needs replacement/upgrade to Harley-Davidson cruiser (§3)**. |
| Vegetation & chautari | `bounce/render/setlib/pokhara_props.py`, `tests/test_pokhara_props.py` | **OK.** 15 cached `props_materials(pfx)` keys; `broadleaf_tree`, `pine_tree` (overlapping drooping skirts + tapered spire), `shrub`, `grass_clump`, `grass_field`, `reeds`, `wildflower_patch`, `chautari_platform`. |
| Main town set | `bounce/render/setlib/pokhara_town.py` | **`799` objs, `house_meshes 8`, `1080×1920 @ 8 spp` = `13.7–19.8 s/frame`.** Has 360° dusk sky dome gradient + wisps, trimmed backdrop `k=-12..0` + feathered `town_backdrop_fade`, 12 valley ridges, UV-mapped `town_hill_terrain`, road lines/crosswalks, bazaar/lane kerbs/drains/puddles, courtyard compound walls, forecourt aprons, Devanagari Flow shop signs (`23`–`27`), awnings, marigold pots, corner posters (`32`/`33`), bazaar tea stalls with `±X` side menu boards (`28_stall_board`), continuous sagging prayer-flag & festoon cords, 12-seg angled utility wires, `11` dusk practical lights, `8` promenade benches, `3` chautari squares, `no_haze=True` deep green trees/shrubs/wildflowers on soil verges, `20` shoreline reed clusters. |
| 3D Himalaya (opt-in) | `bounce/render/setlib/himalaya.py`, `himalaya_hills.py` | Pass 6 merged (`0b0f147`); **uncommitted `_SKYLINE_PTS` edit** adds supporting peaks (better scale, but dark/vertically streaked & extends to `y=+531.0`). |
| Saved `.blend` & stills | `bounce/clips/pokhara_town/` | `pokhara_town.blend` (`9.1M`), `out/storyboard/stills_sheet.jpg` (`2,15,25,45,58,70,84s`). `out/walkthrough_1080p.mp4` is only the old 16 s (384 f) cloud test — **no 86 s (2064 f) final yet**. |
| 10 sibling sets | `bounce/render/setlib/pokhara_{bench,city,lakeside,maidan,pagoda,rooftop,sarangkot,seti,stall,village}.{py,json}` | **Untracked in git; NOT upgraded yet.** Flat water on all lakes/rivers except `ambience`; 32–68% flat colour (`MEASURE_2026-12-29.md`). |
| Web viewer | `pokhara/viewer/`, `bounce/tools/export_town_web.py` | **Untracked prototype.** Plain boxes/pyramids, hill houses **float at `z=0.0`**, missing trees/boats/bikes/pagoda/flags/sky/Himalaya/animated water/LODs/mobile UX. |
| Missing assets | `assets/textures/flow/` | Has `01`–`40`. **Missing Q8 (`41`–`44` portrait peaks) and Q10 (`60`–`65` Nepali PBR tiles)** — code falls back to CC0 textures until user generates them. `assets/bgm/` has only `README.md`. |
| Missing systems | `bounce/render/lifelib.py`, `sets.LOOKS`, `grade.py` | `lifelib.py` does NOT exist. `sets.LOOKS` has `dusk_real` + `cinematic_real` only (no `morning_real`, `day_real`, `night_real`). `grade.py` has `vivid` & `cinematic` (no `cine_real`). |

### Baseline Verification Commands (run from `/home/sahil/town-story-engine`)
```bash
python3 -m unittest tests.test_townplan
blender -b --factory-startup --python-exit-code 1 --python tests/test_townkit.py
blender -b --factory-startup --python-exit-code 1 --python tests/test_tal_barahi.py
blender -b --factory-startup --python-exit-code 1 --python tests/test_pokhara_props.py
blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py
```

---

## 2. Architecture & File Ownership Map

```mermaid
flowchart TD
    TP["townplan.py (Single Source of Truth)"] --> PT["pokhara_town.py"]
    TP --> EW["export_town_web.py + export_town_glb.py"]
    TK["townkit.py (UV-mapped Instancing)"] --> PT
    NK["nepalikit.py (v2 Facades + Side Windows)"] --> PT
    NK --> SIB["10 Sibling pokhara_*.py Sets"]
    PL["proplib.py (Harley + Rowboat v2)"] --> TB["tal_barahi.py"]
    PL --> PT
    PL --> AMB["pokhara_ambience.py / pokhara_lakeside.py / pokhara_city.py"]
    PP["pokhara_props.py (Trees, Grass, Reeds, Chautari, Lakeside Props)"] --> PT
    PP --> SIB
    HM["himalaya.py + himalaya_hills.py"] --> PT
    LF["lifelib.py (Deterministic Pure-t Motion)"] --> PT
    LF --> BR["blender_render.py + render_town_walk.py"]
    PT --> WLK["story.py + make_audio.py + finish.py"]
    WLK --> CI["render-pokhara-town.yml (GitHub Actions 1080p)"]
    EW --> WEB["pokhara/viewer/ (Three.js + Jolt) + Roblox GLB"]
```

| File | Responsibility |
|---|---|
| `bounce/render/proplib.py` | **Track A** Harley-Davidson cruiser builders + `rowboat_red` sheer-stripe micro-fix. |
| `bounce/core/propinfo.py` | Register `harley*` bounding boxes alongside existing `bullet*` entries. |
| `tests/test_harley.py` (new) | Pure Blender self-check for every Harley variant (`z=0`, V-twin, dual pipes, bounds, determinism). |
| `bounce/render/setlib/pokhara_town.py` | **Tracks A/B/C/D/E** — main lakeside + full town world. |
| `bounce/render/setlib/pokhara_lakeside.py`, `pokhara_bench.py`, `pokhara_ambience.py` | **Track B** — full lakeside parity + `harley*` swap. |
| `bounce/render/setlib/himalaya.py`, `himalaya_hills.py` | **Track B** — supporting peak polish + crag/cloud/forest/mist refinements. |
| `bounce/render/nepalikit.py` | **Track C** — opt-in S06 `detail=True` architectural depth kit. |
| `bounce/render/setlib/pokhara_props.py` | **Tracks B/C** — reusable lakeside props (`ticket_kiosk`, `kayak_rack`, `mooring_bollard`, `cafe_umbrella`, `utility_pole`, `street_bench`, `bazaar_arch`, `bus_shelter`, `rooftop_kit`, `paraglider_v2`, `bird_flock`, `cow_v2`, `street_dog`). |
| `bounce/render/townplan.py` | **Track C** — plaza/landmark coordinates, hill-path waypoints, terrain constants. |
| `bounce/render/sets.py` | **Track D** — opt-in `morning_real`, `day_real`, `night_real` in `LOOKS` (never alter existing keys). |
| `bounce/tools/grade.py` | **Track D** — opt-in `cine_real` preset (never alter `vivid` or `cinematic`). |
| `bounce/tools/save_town_blend.py`, `bounce/tools/render_town_walk.py` | **Tracks D/E** — add `--look` / `--tod` / `--population` CLI flags + call `lifelib.update(t)`. |
| `bounce/render/lifelib.py` (new) | **Track E** — deterministic pure-`t` motion engine. |
| `bounce/render/blender_render.py` | **Track E** — 2-line no-op-when-empty `lifelib.update(t)` hook in `_apply_frame`. |
| `bounce/core/anim.py` | **Track E** — additive `Camera.life()` helper (default off). |
| `bounce/clips/pokhara_town/{story,make,make_audio,finish}.py` | **Track F** — clean camera overhaul, Harley V-twin rumble audio, draft & storyboard QA. |
| `bounce/clips/pokhara_ambience/{story,rider_test,make_audio}.py` | **Track A** — switch Pokhara clip riders/audio to Harley-Davidson (`harley_rider*`, `harley_pass`). |
| `tests/test_pokhara_town_cam.py` (new) | **Track F** — `0.5 s` sweep verifying zero clipping/void/backdrop leaks over `0..86 s`. |
| `bounce/render/setlib/pokhara_{city,maidan,pagoda,rooftop,sarangkot,seti,stall,village}.{py,json}` | **Track G** — propagate S04/S06/S07/S09/S11/S14 kits + `harley*`. |
| `bounce/tools/export_town_glb.py` (new), `export_town_web.py`, `pokhara/viewer/main.js`, `.github/workflows/check-pokhara-viewer.yml` (new) | **Track H** — shared GLB/LOD/heightmap/splat pipeline + Three.js/Jolt & Roblox readiness. |
| `.github/workflows/render-pokhara-town.yml`, `pokhara/notes/*.md` | **Track I** — Blender version pin, cloud 86 s 1080p final, docs sync. |

---

## 3. Track A — Replace Royal Enfield Bullet → Harley-Davidson Cruiser

**Goal:** Give Pokhara iconic **Harley-Davidson V-Twin cruisers** everywhere bikes appear, while keeping legacy `bullet*` prop names safe for old non-Pokhara clips.

### All Existing `bullet` References (Verified via `grep`)
- `bounce/render/proplib.py:984` (`_bullet`), `:1222–1251` (`bullet`, `bullet_red`, `bullet_olive`, `bullet_blue`, `bullet_rider`, `bullet_rider_red`, `bullet_rider_olive`, `bullet_rider_blue`), `:1504–1505` (`BUILDERS`).
- `bounce/core/propinfo.py:86–93` (`PROPS` dict, current `size=(1.0, 4.4, 2.6)`).
- `bounce/render/setlib/pokhara_town.py:941–943` (`bikes_spec`: 5 parked bikes).
- `bounce/render/setlib/pokhara_ambience.py:513–514` (4 parked bikes).
- `bounce/clips/pokhara_ambience/story.py:52–58` (7 moving rider passes).
- `bounce/clips/pokhara_ambience/rider_test.py:13–14` (2 test riders).
- `bounce/clips/pokhara_ambience/make_audio.py:120, 154` (`bullet_pass()`).

### Exact Harley-Davidson Design Spec (`_harley` in `bounce/render/proplib.py`)
Reuse existing helpers in `proplib.py`: `lathe`, `tube`, `loft`, `merge_by_material`, `_arc_fender`, `_spoke_wheel`, `cyl`, `torus`, `box`, `sphere`, and shared material dicts (`CR` chrome, `AL` brushed alloy, `DK` matte black wrinkle coat, `PT` gloss clearcoat paint, `RB` rubber, `leather`, `brass`, `orange="#e06518"` Harley bar accent).

Signature:
```python
def _harley(k, body, accent="#e06518", stripe="#f2f2f2", rider=False, touring=False, detail=2):
    """Harley-Davidson Softail/Sportster/Touring V-Twin cruiser. Front = +y, grounded at z = 0.000."""
```

Key visual differences that **must** read clearly from side, 3/4, and front angles (do NOT just recolor `_bullet`!):
1. **Stance & proportions (lower, longer, fatter):**
   - Longer raked wheelbase: **front wheel `(0, +1.86, 0.70)`** (`r_tyre=0.56, r_tube=0.14`, 24-spoke or 5-spoke cast cruiser wheel), **rear wheel `(0, -1.54, 0.68)`** (`r_tyre=0.53, r_tube=0.17` — fat cruiser rear tyre!). Ground contact EXACTLY `z = 0.000`.
   - Raked front telescopic forks (`~30°` rake angle from triple-tree `(0, 1.18, 1.98)` straight down to `(±0.19, 1.86, 0.70)` — chrome lowers + black gaiters/shrouds + wide triple clamps).
2. **45° Air-Cooled V-Twin Engine (signature silhouette):**
   - Crankcase centered at `(0, 0.16, 0.72)`.
   - **TWO finned V-twin cylinders** splayed at **`±22.5°` fore/aft (`45°` total V!)** — front cylinder tilted toward `+y`, rear cylinder tilted toward `-y`, each with `8` stacked alloy cooling fins + polished chrome rocker covers (`top valve boxes`).
   - **Exposed chrome pushrod tubes** (2 parallel slender rods per cylinder on the right `+x` side).
   - **Iconic round/teardrop chrome air-cleaner cover** (`x = +0.28, y = 0.14, z = 1.06`) between the V cylinders + belt-drive primary cover on left (`-x`).
3. **Dual Staggered Chrome Shotgun Exhaust:**
   - **Two separate curved chrome header pipes** exiting the outer faces of the front & rear cylinders, sweeping down/back along the **right side (`x = +0.28..0.34`)** into **staggered parallel slash-cut chrome mufflers** (upper ending `y ≈ -1.65`, lower ending `y ≈ -1.95`) with dark inner exhaust bores!
4. **Teardrop Peanut/Fat-Bob Fuel Tank & Emblem:**
   - Wider, lower teardrop lofted tank (`y = 0.25..1.18, z = 1.44..1.92`, max half-width `0.36`) with contrasting **Harley orange/white racing chevron stripe + tank badge bar** on both flanks + **dual center console / chrome dash gauge + flush cap**.
5. **Cruiser Saddle, Fenders & Controls:**
   - **Low scalloped cruiser seat** (`z = 1.16..1.28` rider scoop, stepped passenger pillion behind to `y = -1.25`, studded brown/black leather).
   - **Bobbed wide rear fender** hugging the fat tyre + twin chrome rear struts + **bullet-shaped amber/red indicator pods** + side-mounted or center license plate bracket.
   - **Wide swept mini-ape / cruiser handlebars** (`span x = ±0.78`, `z = 2.18..2.38`, pulled back to `y = 0.76`) with chunky black grips, chrome levers, round stalk mirrors, brake cables.
   - **Large round chrome headlamp** (`y = 1.48, z = 1.72`, deep bucket + glowing warm lens) flanked by **bullet amber turn signals** + small round twin speedo/tach gauges.
   - **Forward cruiser footboards/pegs** at `x = ±0.34, y = 0.68, z = 0.56` + brake pedal & shift lever + parked side kickstand touching `z = 0.000` (when `not rider`).
6. **Touring Variant (`touring=True`):**
   - **Hard leather/gloss saddlebags** (`x = ±0.46, y = -1.35, z = 0.85..1.38`) with chrome clasps + **detachable chrome sissy bar / passenger backrest** (`y = -1.48, z = 1.38..2.22`) + **clear curved cruising windshield** above headlamp.
7. **Rider (`rider=True`):**
   - Reclined cruiser posture (hands reaching wider swept bars, legs stretched forward to forward pegs, leather jacket + orange stripe + dark visor/open-face helmet + boots).
8. **Material count & cleanliness:** finish with `k.merge_by_material()` (~10–14 merged objects per parked bike, ≤ `~13k` tris at `detail=2`).

### New Builders to Register in `proplib.py` & `propinfo.py`
Keep ALL existing `bullet*` functions untouched as legacy fallbacks for older non-Pokhara clips. Add:
- `harley` (`#121318`, `#e06518` HD Vivid Black + Orange)
- `harley_red` (`#6d1418`, `#d8b25a` Crimson + Gold)
- `harley_orange` (`#c84b11`, `#14151a` Classic HD Orange + Black)
- `harley_chrome` (`#6f7782`, `#14151a` Brushed Steel + Black)
- `harley_blue` (`#162f59`, `#e2e5ea` Midnight Blue + Silver)
- `harley_olive` (`#3e4b2b`, `#e06518` Olive + Orange)
- `harley_touring` (`#121318`, `#e06518`, `touring=True`)
- `harley_rider`, `harley_rider_red`, `harley_rider_orange`, `harley_rider_blue`, `harley_rider_olive`

Add matching `PROPS` entries in `bounce/core/propinfo.py`: `size=(1.6, 4.9, 2.7)` (and `height=3.4` for `harley_rider*`).

### Wire Into Pokhara Sets & Fix `rowboat_red` Micro-Bug
- `bounce/render/proplib.py`: fix `_rowboat` white sheer stripe so it extends cleanly all the way to the stern transom (`y = -1.85` instead of stopping ~0.1 m short).
- `bounce/render/setlib/pokhara_town.py`: swap `bikes_spec` from `bullet*` to `harley`, `harley_red`, `harley_orange`, `harley_blue`, `harley_touring`, plus add 2 more along the lakeside promenade bike-rental pullout (total 7 parked Harleys, all checked against `walkable_rects()`/`_veg_clear()`).
- `bounce/render/setlib/pokhara_ambience.py`: swap the 4 parked bikes to `harley*`.
- `bounce/clips/pokhara_ambience/story.py` & `rider_test.py`: swap moving rider passes to `harley_rider*`.
- `bounce/clips/pokhara_ambience/make_audio.py`: add **`harley_pass()`** synthesizing the iconic uneven **45° V-twin firing rhythm** (alternating `315° / 405°` pulse spacing — "potato-potato-potato" lope at ~16–22 Hz fundamental + exhaust harmonic grit + Doppler sweep + stereo pan) and keep `bullet_pass = harley_pass` alias.

### Gate (Track A)
- `tests/test_harley.py` passes (`z_min == 0.000 ± 0.005`, dual cylinders verified, dual pipes verified, `harley_touring` saddlebags/backrest verified, `rowboat_red` stripe reaches stern `y <= -1.82`).
- Render studio sheet `/tmp/qa_harley/sheet.png`: `harley`, `harley_orange`, `harley_touring`, `harley_rider` (front, side, 3/4) + `rowboat_red` stern close-up. Visually inspect every view.
- Confirm `bullet` still builds identically.

---

## 4. Track B — Complete Pokhara Lakeside (Phewa Tal Zone)

**Goal:** Make the **entire Phewa Tal waterfront** — promenade, ghat, jetty, Tal Barahi, lakeshore road, cafés, boat-rental zone, water, and Himalayan horizon — feel like a real, living dusk-to-night lakeside destination.

### B1. Waterfront Architecture & Storytelling (`pokhara_town.py` `y = -45..12`)
Keep `hero` lake view (`t=0..28s`) **open and uncluttered** in the central sightline toward Tal Barahi and Machhapuchhre — cluster new lakeside detail neatly along the flanks and jetty approach:
1. **Boat-Rental Ticket Kiosk & Boathouse** (`pokhara_props.ticket_kiosk(B, M, x, y, yaw)`): placed near jetty approach `(-68.0, -9.2, yaw=0)` — wooden cabin, hipped slate/tin roof, service window, `flow/26_sign_lodge.jpg` or custom rate board, glowing bulb inside.
2. **Life-Jacket Rack & Kayak/Paddleboard Rack**: beside jetty (`-71.5, -13.0` and `-79.0, -13.0`) — bright orange/red/blue vests hung on timber bar + 3 sleek stacked kayaks on A-frames.
3. **Mooring Bollards & Sagging Mooring Ropes**: dark timber/iron bollards along the jetty sides (`x = -76.1, -73.9`) and ghat flanks (`x = ±22..±30, y = -12.1`) with continuous `_rod` sagging ropes tied straight down to each nearby `proplib` rowboat bow ring!
4. **Lakeside Café Terrace Decks & Umbrellas** (`pokhara_props.cafe_umbrella`, wooden tables + chairs): flanking east/west promenade (`x = -46, -30, 32, 48, y = -7.8` — verify clear of `WALK` path and benches!), warm glowing string lights between terrace posts.
5. **Ghat Waterfront Polish** (`x = -22..22, y = -12.5..-5.5`): carved stone side coping blocks, damp dark-green moss band at waterline (`z = 0.0..0.35`), 2 small brass temple-ghat oil-lamp pillars flanking the stairs (`x = ±20.5, y = -7.2`), marigold petal clusters on lower steps, 2 extra stone steps curving gracefully into the lake.
6. **Lakeside Promenade Signposts & Harley Rental Row**: small wooden directional signpost at `(-55, -5.8)` pointing to `Tal Barahi / Jetty / Bazaar`, trash bins (wooden slatted barrels), low warm **stone lantern bollards** every `~16` units along promenade parapet edge (`y = -11.3`), and **2–3 parked Harley-Davidson cruisers** at a signed roadside bay (`x = 18..28, y = 4.7`).
7. **Nepali Tourist Bus / Microbus Pullout**: one parked intercity bus (`flow/30_bus_livery.jpg` textured sides, rounded roof, wheels grounded `z=0`, headlamps) off the hero lane at `(x = 62.0, y = -2.2, yaw = 0)` on the east end of `ROAD`.

### B2. Water Realism, Foam & Reflections (`pokhara_town.py` + `sets.py`)
1. Bring `pokhara_ambience.py`'s **sun-glitter shimmer cards** (`_glint_material` using `flow/15_glint_strip.jpg`, edge-faded, subtle `frame` scroll driver) into `pokhara_town.py` on **both photo and 3D paths**, positioned gently toward the warm right/far horizon behind Tal Barahi.
2. Add **subtle planar/probe water reflection test** (EEVEE Light Probe Reflection Plane at `z=0.025`, size `300×300`, clipped safely to avoid sky glare): benchmark solo `540×960` frame time! Keep ONLY if reflection of Machhapuchhre + Tal Barahi reads clearly and adds `<= +25%` render time; otherwise tune Fresnel + `_lake_reflection()` gradient + specular roughness breakup.
3. Add **animated wave/ripple scroll driver** on `town_lake` (`lake_mat` already supports `animate=True` — verify frame `1` vs frame `25` pixel diff!).
4. Fix the faint hairline seam between `k=-1` and `k=0` visible in `still_30s.png` grazing turn (add `0.002` horizontal UV inset/overlap or feather `u ∈ [0, 0.01]`/`[0.99, 1.0]` smoothly on `k < 0`).

### B3. Standalone `pokhara_lakeside.py` & `pokhara_bench.py` Parity
(Also see Track G for remaining 8 sets; do `pokhara_lakeside` + `pokhara_bench` right after `pokhara_town` waterfront proves out!)
- Replace flat `mat("pkl_lake")` / `mat("pok_lake")` with `lake_mat(..., animate=True)` + shore foam + glint cards.
- Replace box-boats with `proplib.build("rowboat*")` + mooring ropes.
- Replace box island temple in `pokhara_lakeside.py` with `tal_barahi.build(...)` (scaled/positioned to fit `-y` frame).
- Replace cone tufts & cone pines with `pokhara_props.grass_field`, `reeds`, `wildflower_patch`, `pine_tree`, `broadleaf_tree`.
- Switch `nepalikit.materials(..., real=True)` + `side_windows=True`, add `harley*` parked bikes and 360° dusk sky gradient.

### B4. 3D Himalaya & Supporting Peaks Polish (`himalaya.py`, `himalaya_hills.py`)
1. Audit the uncommitted `_SKYLINE_PTS` edit (`git diff bounce/render/setlib/himalaya.py`):
   - **Check north town bleed:** `tests/test_himalaya.py` reported `bounds y[-2313.7, +531.0]`! Render `still_45s.png` & `still_84s.png` (all-3D path) to confirm the polar arc does NOT poke behind the north `town_hill_terrain`! Trim positive/negative azimuth endpoints cleanly so `y_max <= 0` if it leaks into town views.
   - **Soften supporting range (`him_range`):** reduce harsh dark vertical striations, boost cool blue-lavender aerial haze (`#8d92b4`) so Annapurna South/Hiunchuli (left) and Annapurna III/Gangapurna (right) sit clearly *behind* Machhapuchhre while keeping their authentic `0.80–0.97×` apparent height ratios (`pokhara/notes/HIMALAYA_SUPPORTING_RESEARCH.md`).
2. **Machhapuchhre & clouds:** sharpen fine diagonal crag/rock-rib streaks, sculpt slightly crisper dusk cumulus puffs on screen-right (avoiding a soft horizontal smear), darken near forested hills toward deep navy-green (`#0b1d1c`), soften horizontal mist banding at far shore.
3. Re-run `tests/test_himalaya.py` + render 3-view sheet (`hero/pan/jetty`) on the all-3D path. Also confirm sibling-set heroes stay clean.

### Gate (Track B)
- `hero`, `pan`, `jetty`, `temple_close`, `t=30s` grazing turn, and a new **jetty/kiosk/Harley lakeside close-up** all pass visual QA; `town_lake` animation shows clear ripple delta between f1 and f25; solo frame time logged (`<= +20%` vs Phase 6 unless reflection plane explicitly justified).

---

## 5. Track C — Complete Pokhara Town (`nepalikit.py` v2, Landmarks, Hills, Courtyards)

### C1. `nepalikit.py` v2 Architectural Depth (S06, opt-in `detail=False` default)
When `detail=True` (enabled in `pokhara_town.py` and upgraded Pokhara sets; legacy sets untouched!):
- **Recessed windows:** inner frame inset (`0.08` depth), dark/gloss glass or `flow/31_window_night.jpg` warm interior card on lit panes, sill overhang, carved Newari *tikijhya* lattice + subtle lintel hood, **half-open painted shutters** (teal/forest-green/blue varied by `seed`).
- **Panelled double doors:** raised panels, stone threshold step, carved timber *torana* lintel.
- **Balconies:** cantilevered timber joists/brackets under slab, turned balusters, optional small pitched balcony rooflet on `newari_tall`.
- **Roofs & eaves:** exposed rafter-tail blocks along eave underside, fascia trim, stepped slate courses, ridge cap beam, **tin roof patch plates** & seam ribs for `shop_small`.
- **Urban realism micro-detail:** vertical PVC/metal drain pipes at corners, wall-mounted grey electric meter box + conduit, subtle weathered base plinth dampness.

### C2. Town Civic Landmarks, Bazaar & Courtyard Life (`pokhara_town.py` + `pokhara_props.py`)
1. **Bazaar Entry Arches** (`bazaar_arch`): 2 carved Nepali timber/brick welcome arches spanning the bazaar street at `x = -55.0` and `x = +55.0` (`y = 65.0`, clearance height `z >= 5.2` so camera/walkers pass freely underneath!) with a painted welcome board & marigold garland.
2. **Courtyard Interiors** (inside the walled gaps `y = 14..28, 36..50, 80..94, 102..116` clear of lanes & houses): small **rooftop/yard water tanks** on stands, bamboo **clotheslines** with colored hanging laundry quads (ready for `lifelib` sway!), stacked firewood/crates, terracotta water pots, low vegetable garden rows.
3. **Hill Village Upgrade (`y = 128..256`):**
   - Expand hill houses from `2` tiny box templates to **`5` UV-mapped terraced Nepali hill-house templates** (stone ground band, ochre/white/cream/rose plaster, slate/tin/tile roofs, tiny porch overhang, warm dusk window).
   - Add **curved stone retaining terrace walls** under denser hill clusters along `y ≈ 145, 170, 195, 220` so the hillside reads authentically terraced like Pokhara / Sarangkot!
   - Add a **winding paved stone hill footpath with steps** continuing north from lane `x = +55, y = 140` up the undulating `townplan.hill_z(x, y)` slope (eliminates the dead-end concrete slab seen in `still_84s.png`!).
4. **Enclosing Valley Ridge Treelines:** scatter low-cost merged silhouette pine/broadleaf clusters along the **crests and upper slopes** of `town_valley_hills` (north, east, west) so `still_45s.png`, `still_58s.png`, `still_70s.png`, `still_84s.png` show lush forested Pokhara hills instead of smooth dark mounds!
5. **Street Micro-Detail:** add stone manholes/drain grates, wooden trash bins, handcart/vegetable vendor cart (`street_cart` with spoked wheels reused from `proplib`), and extra warm **lantern bollards** along the cross lanes (`x = -55, +55`) so walking from the lakefront into the bazaar stays richly lit and inviting!
6. **Wildlife & Sky Life Props:** `2–3` **multi-cell curved paragliders** over Phewa Tal (`z = 22..36`, red/gold, blue/white, teal/ochre — kept subtle in dusk/day, hidden at night per `REF_LOOK_GAP_2026-12-24.md`), small **bird flock** (`V` wings), **`2` rounded street cows** resting off-lane on grass verges, and **`1` street dog** near the bazaar tea stall.

### C3. Keep `townplan.py` & `pokhara_town.json` Synced
- Expose `hill_path_points()`, `chautari_spots()`, `bazaar_arch_xs()`, and `harley_spots()` in `townplan.py` so `pokhara_town.py`, `export_town_web.py`, and `tests/test_townplan.py` share every coordinate!

### Gate (Track C)
- `1080×1920` hero facade close-up (two `nepalikit` v2 houses + shutters + rafter ends + shop sign + awning).
- Fresh `still_45s.png`, `still_58s.png`, `still_70s.png`, `still_84s.png` confirm bazaar arches, winding hill footpath (no dead-end slab in `84s`), terraced hillside houses, forested valley ridge crests, courtyard details, and zero clipping.
- Non-Pokhara legacy `nepalikit.ghar(..., detail=False)` test confirms pixel diff `0`.

---

## 6. Track D — Multi-TOD Looks (`morning_real`, `day_real`, `night_real`) & Grade (`cine_real`)

1. **`bounce/render/sets.py` (`LOOKS` additions only — never touch existing looks):**
   - `morning_real`: crisp pink-apricot sunrise key, soft blue-lavender fill, gentle lake mist (`haze` light warm pink), `exposure` tuned for AgX, pairs with `04_peak_morning.jpg` (or `43_peak_morning_9x16.jpg` if Q8 arrives).
   - `day_real`: bright clear Himalayan midday sun, vivid turquoise-deep Phewa water override (`look["water"]`), clean blue sky gradient + white cumulus puffs, crisp shadows, paragliders visible, pairs with `05_peak_day.jpg`.
   - `night_real`: deep navy sky `#040e20 → #0e1f39` (NOT grey!), cool blue-white moon halo disc (`flow/02b_moon_halo.png`, `no_haze=True`, upper-right), cool moonlit snow, dark navy haze (`max <= 0.14`), warm glowing shop windows / bazaar festoons / lakeside lanterns / Tal Barahi oil lamps / orange far-shore lights & reflections / tiny subtle *junkiri* fireflies, paragliders hidden, pairs with `06_peak_night.jpg`.
2. **`bounce/render/setlib/pokhara_town.py`:** parameterize `_dusk_sky_world` → **`_sky_world(lk)`** reading `lk["name"]` (morning/day/dusk/night sky palettes + cloud colors), swap photo peak plate by TOD (`04/05/01/06`), swap night moon/junkiri/far-shore lights, gate paragliders off at night.
3. **`bounce/tools/grade.py`:** add opt-in **`cine_real`** preset (subtle contrast curve, gentle highlight rolloff protecting AgX snow/lanterns, mild vibrance — leave `vivid` and `cinematic` untouched!).
4. **`bounce/tools/save_town_blend.py` & `bounce/tools/render_town_walk.py`:** add `--look <dusk_real|morning_real|day_real|night_real>` (default `dusk_real`) and `--himalaya <photo|3d>` flags.

### Gate (Track D)
- 4-TOD hero comparison sheet (`morning_real`, `day_real`, `dusk_real`, `night_real` of both lake hero and bazaar `58s` views).
- Confirm legacy `dusk` + `cinematic_warm` pixel diff `0`.

---

## 7. Track E — Living Motion (`lifelib.py`) & Background Cast (S12 & S13)

1. **Create `bounce/render/lifelib.py` (~180 lines):**
   - Public API: `clear()`, `register(obj, kind, **params) -> obj`, `update(t)`, `count()`.
   - Pure deterministic math of `t = (frame - 1) / fps` (phases derived from `hash`/explicit seed, NO `random` inside `update(t)`, NO carried state).
   - Kinds:
     - `sway`: gust-enveloped sine rotation around object pivot (prayer flags, awnings, clotheslines, tree crowns, reeds).
     - `bob`: gentle vertical + roll + pitch wave (moored boats; **for moving boats, parent visual mesh under an Empty so transform is never double-keyed!**).
     - `flap`: wing oscillation (bird flocks).
     - `drift`: wrapped slow translation (cloud/mist cards).
     - `spin`: slow axial rotation (optional prayer wheels on chautari/temple).
     - `steam`: rising curl/fade scale on tea-stall kettle steam cards.
     - `pulse`: `<= ±4%` subtle lantern warmth flicker.
     - `cruise`: smooth closed-loop or linear road pass (`harley_rider*` cruising `ROAD` `y=-4.2/-1.0`, gliding `rowboat_man` across Phewa Tal, `paraglider` ellipse loops over lake!).
2. **Hook cleanly:**
   - `bounce/render/blender_render.py`: call `lifelib.update(t)` in `_apply_frame()` (strict no-op when `lifelib.count() == 0`).
   - `bounce/tools/render_town_walk.py`: call `lifelib.update(t)` inside `aim(t)` before each frame render!
3. **`bounce/core/anim.py`:** add additive `Camera.life(t0, t1, amp_deg=0.14, amp_z=0.02, rate=0.2, seed=0)` (default off).
4. **Optional background cast (`POKHARA_POPULATION=1`, default on for walkthrough, off for empty architectural plates):**
   - Place `8–12` R6 and R15 locals/tourists (seated on promenade benches, standing at tea stall, strolling bazaar/ghat, riding Harleys/rowboats) — verify feet contact, seat height, and counter height on **both R6 and R15**.

### Gate (Track E)
- **Determinism test:** render frame `24` in two separate Blender processes → `sha256sum` **identical**.
- **Motion proof:** 6-frame strip (`f1, f13, f25, f37, f49, f61`) + diff heatmap confirming visible subtle motion in water, flags, moored boat, gliding rowboat, passing Harley, paraglider/birds, kettle steam, and walkers.
- Verify legacy clip with empty `lifelib` renders pixel diff `0`.

---

## 8. Track F — Walkthrough Camera Overhaul, Harley Audio & QA

1. **Re-author `bounce/clips/pokhara_town/story.py` (86 s, 24 fps, 2064 frames):**
   - Replace hardcoded `LOOK_HOLD` wall-avoidance hacks with clean smooth-eased cinematic beats:
     - `0–14 s`: Ghat promenade reveal — Phewa Tal, Tal Barahi, rowboats, Himalayan horizon.
     - `14–28 s`: Glide along shore past café terrace & moored boats to the jetty + ticket kiosk + Harley row.
     - `28–38 s`: Smooth turn onto cross lane `x = -55` past windowed Newari corners & chautari square.
     - `38–62 s`: Bazaar entry arch → vibrant both-sides lit bazaar past tea stall, `चिया • कफी • खाजा` menus, prayer flags, festoons, passing **Harley-Davidson cruiser**!
     - `62–74 s`: Turn north up lane `x = +55` onto the **new winding stone hillside footpath** (not a dead-end concrete slab!).
     - `74–86 s`: Elevated hill overlook looking **back south over the rooftops, bazaar lanterns, Phewa Tal, Tal Barahi, and Machhapuchhre**!
   - Gentle `Camera.life()` breathing on holds.
2. **Automated camera clearance test (`tests/test_pokhara_town_cam.py`):** sample `story.eye_look(t)` every `0.5 s` (`0..86 s`): assert camera never enters any house bbox (`+0.6` pad), never dips below terrain/water (`z >= max(0.0, hill_z(x, y)) + 1.2`), and never stares past backdrop edges.
3. **Audio (`bounce/clips/pokhara_town/make_audio.py`):**
   - Replace synthetic-only murmur with layered `assets/sfx/` beds (`amb_street.wav`, `bird_0..3.wav`, `bus_pass.wav`, footsteps if appropriate) + gentle Phewa lake laps + distant temple bell + bazaar swell peaking `45–65 s` + **2–3 deep V-twin `harley_pass()` stereo Doppler rumbles** timed to the visual Harley passes in `story.py`!
   - Master with `ffmpeg loudnorm=I=-14:TP=-1.5:LRA=11` (stereo 48 kHz).
4. **Full draft (`360×640`) + fresh `1080×1920` storyboard stills** inspected frame-by-frame. Ask user to listen to `audio/final_audio.wav`.

---

## 9. Track G — Propagate Upgraded Kits to All 10 Sibling Pokhara Sets (S15)

Run in **3 sequential batches** (re-run `pokhara/tools/s_audit.py` + `s_audit_report.py` after each batch, updating `pokhara/notes/MEASURE_2026-12-29.md` or new dated measure file):

- **Batch 1 — Lakeside & Water:** `pokhara_bench`, `pokhara_lakeside`, `pokhara_maidan`
  - Upgrade water planes → `lake_mat(..., animate=True)` + foam + glint; replace block boats → `proplib` rowboats; replace cone pines/tufts → `pokhara_props`; swap `bullet*` → `harley*`; `nepalikit` `real=True, detail=True, side_windows=True`; `tal_barahi` on `pokhara_lakeside`.
- **Batch 2 — Town & Street:** `pokhara_city`, `pokhara_stall`, `pokhara_village`, `pokhara_rooftop`
  - Apply `nepalikit` v2 + Devanagari Flow signs + awnings + prayer-flag cords + continuous angled wires + `harley*` + `pokhara_props` vegetation + `rooftop_kit` (tanks, clotheslines, pots) + real dusk/day/night practical lights.
- **Batch 3 — Viewpoints & River:** `pokhara_pagoda`, `pokhara_sarangkot`, `pokhara_seti`
  - Milky-turquoise river shader on Seti gorge, deck/railing/prayer-flag polish, hillside trees & terraces via `pokhara_props`, horizon closure.

**Gate (Track G):** **0 flat-colour water planes** across all 11 sets, flat-colour surface share dropped dramatically on `stall`/`village`/`rooftop`/`lakeside`/`bench`, hero still + R6/R15 sheet verified per set.

---

## 10. Track H — Cross-Platform Asset Pipeline (GLB + Three.js/Jolt + Roblox)

1. **`bounce/tools/export_town_glb.py` (new):**
   - Headless Blender script exporting **UV-mapped, realized, LOD-tiered (`LOD0`, `LOD1` via decimate/detail)** `.glb` bundles to `pokhara/viewer/public/models/`:
     - `6` house templates (`newari_tall`, `newari_wide`, `ghar_hill`, `ghar_slate`, `shop_lakeside`, `shop_small`), `hill_a..e`, `tal_barahi`, `rowboat`, `harley`, `harley_touring`, `tea_stall`, `ticket_kiosk`, `lamp_post`, `chautari`, `broadleaf_tree`, `pine_tree`, `bazaar_arch`, `bus`.
   - Export **16-bit terrain heightmap PNG + RGB biome splat PNG** (per `.claude/skills/blender-environment-kits/SKILL.md` & `.claude/skills/export-pipeline/SKILL.md`) for reuse in **Three.js**, **Godot**, and **Roblox Studio** (`.claude/skills/scenario-roblox-assets/SKILL.md`).
2. **Fix `bounce/tools/export_town_web.py`:**
   - Ground all `220` hill houses on **`townplan.hill_z(x, y)`** (fixes floating at `z=0.0`!).
   - Export `face`, `yaw`, `side_open`, `harley_spots`, `chautari_spots`, `bazaar_arch_xs`, `hill_path_points`, road markings, kerbs, boats, stalls, lamps, trees, prayer flags, and terrain height grid.
3. **Upgrade `pokhara/viewer/main.js`** (follow `.claude/skills/threejs-performance/SKILL.md`):
   - Replace solid-color boxes/pyramids with **`InstancedMesh` / `BatchedMesh` + `LOD`** loaded from exported `.glb` kits.
   - Add heightmap terrain mesh + **Jolt Physics heightfield collider** (walk up the hill path!).
   - Add **sky dome gradient + Himalaya panoramic skybox** (matching `01/04/05/06_peak_*.jpg` by TOD toggle!).
   - Add animated **GLSL Phewa water shader**, **TOD switcher** (`morning/day/dusk/night`), **mobile touch joystick + drag look**, optional **Web Audio ambience + Harley pass**.
   - **Performance hygiene:** `sun.shadow.autoUpdate = false; sun.shadow.needsUpdate = true` for static scenery, `matrixAutoUpdate = false` on static objects, `pixelRatio <= 2`, textures `<= 1024` (KTX2/WebP where possible), `await renderer.compileAsync(scene, camera)`, print `renderer.info.render.calls` / `triangles` / `textures`.
4. **Add `.github/workflows/check-pokhara-viewer.yml`:** smoke-runs `python3 bounce/tools/export_town_web.py` + `npm ci && npm run build` inside `pokhara/viewer/`.

**Gate (Track H):** `npm run build` clean; headless/browser screenshot check on desktop (`1280×720`) and mobile portrait (`390×844`) confirms grounded hill houses, real Tal Barahi pagoda, Harley cruisers, trees, water, sky/Himalaya, clean Jolt collision up the hill footpath, and draw-call budget logged.

---

## 11. Track I — Cloud Final 1080p Render, Blender Version Pin & Docs (S16)

1. **Blender Version Pin:** choose **5.3.1** (matches local WSL) OR **5.0.1** (current CI). Update `.github/workflows/render-pokhara-town.yml` download URL + cache key + add `--look`, `--himalaya`, `--population` inputs. Run a **24-frame smoke test** on `sahilstha0007/town-story-render` FIRST before committing to 2064 frames!
2. **Optional Flow Assets (user action only — code keeps CC0 fallbacks):**
   - **Q8** portrait peaks: `41_peak_dusk_9x16.jpg`, `42_peak_night_9x16.jpg`, `43_peak_morning_9x16.jpg`, `44_peak_day_9x16.jpg`.
   - **Q10** Nepali tiles: `60_plaster_ochre.jpg`, `61_plaster_teal.jpg`, `62_tin_rust.jpg`, `63_boatwood.jpg`, `64_slateroof.jpg`, `65_stonepave.jpg`.
   - Prompts live in `pokhara/notes/FLOW_QUEUE.md`.
3. **Commit & push cleanly** (explicit file paths only; ask user before pushing to `fork` and `render`).
4. **Dispatch full 86 s / 2064-frame `1080×1920` walkthrough** on `render-pokhara-town.yml` (`-R sahilstha0007/town-story-render`), grade with `cine_real`, mux `final_audio.wav`, download `walkthrough_1080p.mp4`.
5. **Final QA:** `ffprobe` (duration `86.0 s`, `1080×1920`, `24 fps`, `h264`, `aac` stereo 48 kHz, zero black frames), inspect contact sheet, update `pokhara/notes/POKHARA_TOWN_LOG.md`, `POKHARA_TOWN_CHECKLIST.md`, `pokhara/README.md` (with asset credits: CMPLab/secad CC-BY 4.0, ambientCG CC0, Kenney/BigSoundBank).

---

## 12. Installed Cross-Platform Skills Reference

Every skill below is already installed as portable Markdown (`SKILL.md`). DeepSeek should load **max 2 skills per task** (1 primary + 1 support):

| Track / Task | Primary Skill | Support Skill |
|---|---|---|
| Harley-Davidson modeling (Track A) | `.claude/skills/vehicle-artist/SKILL.md` | `.claude/skills/hard-surface/SKILL.md` |
| Rowboat polish & lakeside props (Tracks A/B) | `.claude/skills/prop-artist/SKILL.md` | `.claude/skills/set-dressing/SKILL.md` |
| Architecture v2 `nepalikit` (Track C) | `.claude/skills/procedural-modeling/SKILL.md` | `.claude/skills/blender-modeler/SKILL.md` |
| Terrain, valley treelines & layout (Tracks B/C) | `.claude/skills/environment-artist/SKILL.md` | `.claude/skills/blender-environment-kits/SKILL.md` |
| Foliage, grass, reeds & chautari (Tracks B/C) | `.claude/skills/vegetation-artist/SKILL.md` | `.claude/skills/scene-assembly/SKILL.md` |
| Water, PBR, UVs & baking (Tracks B/H) | `.claude/skills/materials/SKILL.md` | `.claude/skills/blender-pbr-materials/SKILL.md` |
| Multi-TOD lighting, sky & grade (Track D) | `.claude/skills/lighting/SKILL.md` | `.claude/skills/lookdev/SKILL.md` |
| Living motion `lifelib` & camera (Tracks E/F) | `.claude/skills/animation/SKILL.md` | `.claude/skills/camera-cinematography/SKILL.md` |
| Audio & Harley V-twin rumble (Track F) | `.claude/skills/sound-design/SKILL.md` | `.claude/skills/qa-review/SKILL.md` |
| GLB/LOD/Web/Roblox optimization (Track H) | `.claude/skills/threejs-performance/SKILL.md` | `.claude/skills/export-pipeline/SKILL.md` |
| Roblox Studio import prep (Track H) | `.claude/skills/scenario-roblox-assets/SKILL.md` | `.claude/skills/lod-pipeline/SKILL.md` |
| Cloud render & docs (Track I) | `.opencode/skills/render-github-action/SKILL.md` | `.claude/skills/documentation-writer/SKILL.md` |

---

## 13. Ordered Execution Checklist (`T01`–`T28`)

Execute strictly top-to-bottom (one task, one gate, one explicit-path commit).

- [x] **T01 (Baseline hygiene):** Inspect `git status` + `git diff bounce/render/setlib/himalaya.py`; decide keep/refine for `_SKYLINE_PTS` (verify north `y=+531` does not leak into town views). Commit finished Phases 1–6 Pokhara files cleanly (explicit paths only!).
- [x] **T02 (`proplib.py` — `rowboat_red` fix):** Extend white sheer stripe cleanly to stern transom `y = -1.85`. Gate: stern close-up render clean.
- [x] **T03 (`proplib.py` + `propinfo.py` — Harley-Davidson v1):** Build `_harley()` (45° V-twin, pushrods, air cleaner, dual staggered chrome exhaust, raked forks, wide peanut tank, mini-ape bars, forward pegs, fat rear tyre, optional `touring=True` saddlebags/sissy-bar/windshield, `rider=True`), register all `harley*` builders & `PROPS` bounds; keep `bullet*` untouched.
- [x] **T04 (`tests/test_harley.py`):** Write & pass grounding/geometry/determinism self-check + inspect studio 3/4, side, front sheet (`/tmp/qa_harley/sheet.png`).
- [x] **T05 (Swap Pokhara callers to `harley*`):** Update `pokhara_town.py`, `pokhara_ambience.py`, `bounce/clips/pokhara_ambience/{story,rider_test}.py` to use `harley*`. Gate: `py_compile` + hero still shows parked Harleys cleanly grounded.
- [x] **T06 (Lakeside props in `pokhara_props.py`):** Add `ticket_kiosk`, `kayak_rack`, `lifejacket_rack`, `cafe_umbrella`, `lantern_bollard`, `signpost`, `trash_bin`, `bazaar_arch`, `bus_shelter`, `street_cart`, `rooftop_kit`, `paraglider_v2`, `bird_flock`, `cow_v2`, `street_dog`, `parked_bus` (`flow/30_bus_livery.jpg`). Gate: extend `tests/test_pokhara_props.py` and pass.
- [x] **T07 (`pokhara_town.py` — Lakeside waterfront):** Place ticket kiosk, kayak/lifejacket racks, mooring bollards + sagging ropes to moored boats, café terrace umbrellas, ghat coping/moss/oil-lamp pillars/marigolds, lantern bollards, signpost, parked bus, 7 total Harleys. Keep `t=0..28s` hero sightline to Tal Barahi + Machhapuchhre clear!
- [x] **T08 (`pokhara_town.py` — Water & backdrop seam):** Add `_glint_material` sun-glitter cards, test EEVEE Reflection Plane (`<= +25%` time gate), fix faint `k=-1/k=0` hairline seam at `t=30s`. Verify water ripple delta `f1` vs `f25`.
- [x] **T09 (`himalaya.py` + `himalaya_hills.py`):** Soften vertical striations & boost cool haze on `_SKYLINE_PTS` supporting range, trim north arc (`y_max <= 0`), sharpen Machhapuchhre crag ribs, refine cumulus bank & dark navy near hills. Gate: `tests/test_himalaya.py` + 3D 3-view sheet + north town view check.
- [x] **T10 (`nepalikit.py` v2 `detail=True`):** Implement opt-in recessed windows, shutters, *tikijhya* lattice, *torana* lintels, balcony brackets/balusters, exposed rafter tails, fascia, ridge caps, tin patches, drain pipes, meter boxes. Gate: legacy `detail=False` diff `0` + `1080×1920` close-up of 2 v2 facades.
- [x] **T11 (`townplan.py` shared landmarks):** Add `hill_path_points()`, `chautari_spots()`, `bazaar_arch_xs()`, `harley_spots()` + unit tests in `tests/test_townplan.py`.
- [x] **T12 (`pokhara_town.py` — Town interior & hill village):** Add 2 bazaar arches, courtyard water tanks/clotheslines/pots/veg beds, 5 UV-mapped terraced hill-house templates + retaining walls, winding paved stone hill footpath from `(55, 140)` up `hill_z`, ridge-crest silhouette trees on `town_valley_hills`, cross-lane lantern bollards, paragliders, birds, cows, dog, street cart. Gate: `45s/58s/70s/84s` + facade close-up inspected.
- [x] **T13 (`sets.py` + `grade.py` — Multi-TOD & `cine_real`):** Add opt-in `morning_real`, `day_real`, `night_real` in `LOOKS`, `cine_real` in `grade.py`, `_sky_world(lk)` + TOD sky/moon/lights switch in `pokhara_town.py`, `--look` flag in `save_town_blend.py` & `render_town_walk.py`. Gate: 4-TOD hero + bazaar strip + legacy `dusk` diff `0`.
- [x] **T14 (`bounce/render/lifelib.py`):** Implement deterministic pure-`t` engine (`sway`, `bob`, `flap`, `drift`, `spin`, `steam`, `pulse`, `cruise`); hook into `blender_render.py` (`_apply_frame`, no-op if empty) and `render_town_walk.py`; add `Camera.life()` in `bounce/core/anim.py`.
- [x] **T15 (Wire life & population in `pokhara_town.py`):** Register flags, awnings, clotheslines, trees, reeds, moored/gliding boats (parented empty!), kettle steam, clouds, paragliders, birds, cruising `harley_rider*` bikes, and opt-in `POKHARA_POPULATION=1` R6/R15 locals/tourists. Gate: **SHA-256 identical** across 2 separate processes on frame 24 + 6-frame motion strip + R6/R15 grounding check.
- [x] **T16 (`story.py` + `tests/test_pokhara_town_cam.py`):** Re-author 86 s route (ghat → jetty/kiosk/Harleys → lane → arch/bazaar/passing Harley → winding hill footpath → elevated south overlook!). Gate: `0.5 s` clearance test passes with zero clips.
- [ ] **T17 (`make_audio.py` — Harley V-twin + real beds):** Add `harley_pass()` 45° V-twin lope Doppler rumble + `assets/sfx/` beds, `-14 LUFS`, `-1.5 dBTP`. Also update `pokhara_ambience/make_audio.py` (`bullet_pass = harley_pass`). Ask user to listen. _Updated 2026-12-30: `d44b886` dropped moving-Harley pass-bys (single bike is parked with Sahil); `cd3e4e8` broadened open-lake swell/ripple bed + tighter `-14 LUFS` correction. Only human listen check remains._
- [ ] **T18 (Draft + Storyboard QA):** Render 86 s `360×640` draft playblast + fresh `1080×1920` storyboard stills across all key beats; inspect every frame. _9 stills rendered `2026-12-30 12:58` (`still_02s,15s,25s,29s,34s,45s,58s,70s,84s.png`); full 86 s draft playblast NOT rendered yet, and visual defects logged in §15.2 must be fixed first._
- [x] **T19 (Track G Batch 1):** Upgrade `pokhara_bench`, `pokhara_lakeside`, `pokhara_maidan` (water v2, `tal_barahi`, `proplib` boats, `harley*`, `pokhara_props`, `nepalikit` v2). Run `s_audit.py` + hero/R6/R15 sheets. _(`93452cc`)_
- [x] **T20 (Track G Batch 2):** Upgrade `pokhara_city`, `pokhara_stall`, `pokhara_village`, `pokhara_rooftop`. Run `s_audit.py` + sheets. _(`ab483a9`)_
- [x] **T21 (Track G Batch 3):** Upgrade `pokhara_pagoda`, `pokhara_sarangkot`, `pokhara_seti`. Run `s_audit.py` -> confirm **0 flat-colour water planes across all 11 sets**. _(`d4e0c26`)_
- [x] **T22 (`export_town_glb.py`):** Export realized UV-mapped `LOD0/LOD1` `.glb` kits (`houses`, `hill_a..e`, `tal_barahi`, `harley`, `harley_touring`, `rowboat`, `tea_stall`, `ticket_kiosk`, `lamp_post`, `chautari`, `trees`, `bazaar_arch`, `bus`) + 16-bit heightmap & RGB splat PNGs (Roblox/Godot/Three.js ready). _(`93cfc68`, `56ed054`, `f287cc2` — 24 GLBs incl. `himalaya.glb`!)_
- [x] **T23 (`export_town_web.py`):** Ground hill houses via `townplan.hill_z(x, y)`, export `face/yaw/side_open`, `harley*`, road markings, kerbs, boats, stalls, lamps, flags, chautaris, hill path. _(`93cfc68`; has minor uncommitted edits on disk)_
- [x] **T24 (`pokhara/viewer/main.js`):** Instanced GLB templates, heightmap terrain + Jolt heightfield collider, procedural sky + `himalaya.glb`, GLSL water, TOD toggle, mobile touch controls, Web Audio, `threejs-performance` optimizations. _(`93cfc68`, `56ed054`, `f287cc2`; has minor uncommitted edits in `main.js`, `src/sky.js`, `src/water.js`, `public/town.json`)_
- [x] **T25 (`.github/workflows/check-pokhara-viewer.yml`):** Add web export + `npm run build` smoke CI workflow. _(`93cfc68`, `56ed054`)_
- [ ] **T26 (Blender version pin + smoke CI run):** Align `render-pokhara-town.yml` to local `5.3.1` (or pin local to `5.0.1`), add `--look`/`--population` inputs (`f478bc7` already added strict all-3D asset fetch + inputs + `cine_real` + 2065-frame parity!), push (with user OK) and pass 24-frame Actions smoke run. _Needs push + dispatch with user OK._
- [ ] **T27 (Final 86 s 1080p cloud walkthrough):** Dispatch 2065-frame `1080×1920` render on `sahilstha0007/town-story-render`, download `walkthrough_1080p.mp4`, verify via `ffprobe` + contact sheet (zero black frames). _Needs §15 polish + T18 draft review + user OK to push/dispatch._
- [x] **T28 (Docs & handover):** Update `POKHARA_TOWN_LOG.md`, `POKHARA_TOWN_CHECKLIST.md`, `pokhara/README.md` with exact timings, object/tri counts, asset credits, commands, and limits. _(`f828bd9`, `9112f9b`)_

---

## 14. Status Sync — Verified State at `cd3e4e8` (2026-12-30 Night)

Completed since the original `T01`–`T28` plan was written (**24+ commits**):
- **All-3D directive enforced across all 12 Pokhara sets** (`b9d5ae3` → `d4e0c26`, `898eb89`, `9112f9b`): zero photo backdrop planes/sky/moon cards remain (shop signs stay as `pic_plane`).
- **Single full-black Harley-Davidson + Sahil R6 avatar** (`e86333f`, `837babe`, `a384c25`, `d44b886`): `townplan.harley_spots()` holds 1 spot `("harley", -72.0, 4.7, -88.0)`; moving-Harley pass-bys removed from town/ambience audio; 0 extra Harleys across sibling sets.
- **Big numeric lake + distant telephoto Himalaya** (`98ed0e7`, `townplan.py:10`): `LAKE = (-9000, -2800, 9000, -12)`, `_DEM_PEAK = (-1350, -3985, 1320)`, `_DEM_WIDTH = 2400`, `_RANGE_RADIUS = 4300`, Tal Barahi enlarged `1.22x`.
- **Viewer all-3D** (`93cfc68`, `56ed054`, `f287cc2`): `24` GLBs in `pokhara/viewer/public/models/` incl. `himalaya.glb` (`2.08 MB`), `pokhara_heightmap16.png`, `pokhara_splat.png`, `sky.js`, `water.js`, `terrain.js`, `kits.js`, `npm run build` + headless Chromium verified.
- **Latest polish** (`d2b9cbb`, `cd3e4e8`, `030258c`, `f478bc7`): unblocked cross-lane arches, solid hill stairs, lifted dusk foliage, textured lanes, full-summit overlook, Harley bay + `29s` still, CI asset/parity wiring, broader open-lake swell/ripple audio bed (`-14 LUFS`).
- **Uncommitted working-tree edits on disk (inspect before starting `T29`):** `bounce/tools/export_town_web.py`, `pokhara/viewer/{main.js,public/town.json,src/sky.js,src/water.js}` (small 11-line diff) + unrelated pre-existing dirty files (never stage unrelated files!).

---

## 15. Phase 2 Expansion — Big Organic Phewa Tal, Realistic Vibes & Next-Gen World (`T29`–`T44`)

> **Goal:** Upgrade the already-all-3D Pokhara from "good town + big flat rectangle of water" to an **unforgettable, vast, research-accurate, photoreal-vibe Pokhara & Phewa Tal** — real lake basin geography, Rani Ban + World Peace Pagoda, Pame wetlands, Damside, mirror reflections, evening *aarati*, colorful *dunga* boats, rich Lakeside street culture, authentic Nepali rooftop/urban clutter, and spatial audio. **100% ALL-3D** (per §0.0 — zero photo backdrops!).

### 15.1 Real-World Phewa Tal & Lakeside Research Brief

Verified real geography, dimensions, lighting & culture to drive geometry, shaders, props, and sound:

| Feature | Real-World Fact | How to Translate Into World Studs (x east, y north, z up; lake on −y) |
|---|---|---|
| **Surface area & shape** | `4.43–6.34 km²`, **~4.0 km × 2.0 km**, irregular **~18 km shoreline**, `742 m` elevation, avg `8.6 m` / max `24 m` depth; semi-natural freshwater lake fed by **Harpan Khola** and regulated by a dam. | Keep `LAKE = (-9000, -2800, 9000, -12)` water plane, **carve organic shoreline coves, inlets, peninsulas, and headlands** across `x ∈ [-1800, +1800]` so it never reads as a straight box strip. |
| **Rani Ban ("Queen's Forest")** | Steep, dense subtropical forest rising directly out of the south/southwest shore opposite Lakeside, with shaded hiking trails & lush biodiversity. | Towering irregular multi-band forested slope rising from `y ≈ -520..-1400` (`z` crest `180..420`), wrapping coves tightly down to the waterline with **weeping willows & dense sal/pine canopy**. |
| **World Peace Pagoda (Shanti Stupa)** | Massive **white Buddhist stupa** perched on **Anadu Hill** (`~1,100 m`, ~358 m above lake!), with 4 outward-facing golden Buddha statues & golden spire overlooking Phewa Tal & Annapurna. | Hero landmark **`shanti_stupa`** placed high on the Rani Ban crest (`x ≈ -480..-280, y ≈ -820..-980, z ≈ 210..260`, scaled clearly readable as a crisp glowing white dome + gold pinnacle across the water!). |
| **Tal Barahi & Barahi Ghat** | Oval island temple just off bustling **Barahi Ghat** (Baidam / Lakeside east shore), accessed exclusively by colorful wooden *dunga* boats. | Keep enlarged `1.22x` `tal_barahi` island; upgrade Barahi Ghat into a lively stone waterfront hub with evening ***aarati*** pavilion, boat-queue mooring bollards, and **fixed hero framing** so Tal Barahi is NEVER cropped off `still_02s.png`. |
| **Pame Wetlands (NW / West end)** | Shallow marshy delta where **Harpan Khola** enters the lake: reedy banks, winding channels, rice-paddy terraces, rustic wooden fish shacks, migratory & native waterbirds. | West zone (`x ∈ [-1400, -450], y ∈ [-600, -30]`): low marsh islets, tall sedge/reed belts, braided inlet sandbars, tiny rustic wooden fish-shack silhouettes, water buffaloes/white egrets, lotus & hyacinth beds. |
| **Damside (SE / East end)** | Concrete dam & spillway regulating lake outflow + rocky boulder embankment + open grassy park. | East bend (`x ∈ [+480, +1150], y ∈ [-420, -40]`): distant concrete spillway wall/weir hint + riprap boulders + curved embankment framing the east end of the lake. |
| **Sarangkot Ridge (NW / North)** | Iconic viewpoint ridge behind Lakeside where paragliders launch over Phewa Tal toward Pame/Maidan. | North-west elevated ridge behind `town_hill_terrain` with subtle paraglider launch silhouette & **multi-cell paragliders gliding diagonally across the valley** (hidden at night). |
| **Dusk / Morning / Blue-Hour Color Science** | *Blue Hour:* deep `#040e20`–`#14233f` indigo, cool steel-blue snow, calm mirror water. *Morning Golden Hour:* glassy mirror reflection of Machhapuchhre's double tip, **molten pink-orange-gold alpenglow** hitting high peaks *first*, cool shadowed lower valley, **white valley mist ribbons** hugging Rani Ban folds. *Evening / Dusk:* violet-blue → dusty rose → burnt apricot horizon, **warm amber tungsten pools** from cafés/fairy lights/lanterns reflecting as **broken vertical gold streaks** on dark indigo water. | Drive `sets.LOOKS` (`morning_real`, `day_real`, `dusk_real`, `night_real`), `himalaya.py`, `himalaya_hills.py`, `water.js`, and `sky.js` from these exact luminance/hue targets. |
| **Evening *Aarati* & Lakeside Culture** | Hindu lakefront ritual: brass bells, chants, multi-tiered flaming brass *diyas*, floating flower-and-candle offerings drifting on dark water, incense smoke; acoustic guitar cafés, bakeries, trekking gear, singing bowls, pashmina, thangkas, fairy lights on trees/balconies, bougainvillea cascades, stray dogs curled warm by shop doors. | Build bespoke all-3D *aarati* ritual platform + drifting *diyas* (`lifelib`), specialty Lakeside shops, trunk-wrapped fairy lights, cascading bougainvillea, spinning prayer wheels, street dogs, and spatial *aarati* + acoustic guitar audio! |

*Sources: Wikipedia Phewa Lake, Kathmandu Post 2024 boundary mapping, ILEC, Nepal Tourism Board (Shanti Stupa), Tal Barahi & Barahi Ghat guides, Pokhara Lakeside evening/aarati & Machhapuchhre reflection photography research.*

### 15.2 Visual Defects Caught in `2026-12-30 12:58` Storyboard (FIX FIRST!)

Verified by inspecting `still_02s.png`, `still_29s.png`, `still_58s.png`, `still_84s.png`, and `stills_sheet.jpg`:
1. **`still_02s.png` — Tal Barahi cropped at right edge & smooth white left peak dome:** Hero camera framing pushes the right side of the pagoda out of frame; the supporting snow peak left of Machhapuchhre (`Annapurna South` dome) renders as a **smooth flat clay snow mound** with zero rock ribs, couloirs, or shader texture!
2. **`still_29s.png` — Sahil-on-Harley leg intersection & speckled bay edge:** Sahil's rigid black R6 legs intersect slightly into the Harley engine/frame zone; the asphalt/paving in `town_harley_bay` shows noisy speckles instead of crisp wet stone/asphalt; `खाजा घर` text behind Sahil is slightly blocked by his head/arm edge.
3. **`still_58s.png` — Bazaar arch placeholder squares & bare smooth valley hill:** The welcome arch center panel shows plain **black & gold squares** instead of a real carved Devanagari banner; the dark blue hill directly behind the bazaar arch reads as a smooth empty mound with only 3 tiny green blobs on top!
4. **`still_84s.png` — Lake reads as a flat pale beige/tan strip:** From the elevated hill overlook, Phewa Tal loses all depth/blue/reflection and blends into a flat tan band behind the roofs — zero vastness, zero mirror sheen, zero far-shore coves or Shanti Stupa landmark!
5. **`pokhara/viewer/src/water.js` & `sky.js`:** Viewer water uses a synthetic Fresnel sky tint with **no real inverted Machhapuchhre/pagoda reflection**, no boat wakes, no island foam, and no night *diya* glow reflections.

### 15.3 Track J — Big Organic Phewa Tal Basin & Real Landmarks (`T29`–`T32`)

- **T29 (Fix `12:58` visual defects immediately):**
  - `bounce/clips/pokhara_town/story.py` / `townplan.py`: nudge hero lake reveal yaw/FOV slightly so **full Tal Barahi island + surrounding mirror water + Machhapuchhre** fit cleanly in `still_02s.png` with breathing room.
  - `bounce/render/setlib/himalaya.py`: add world-space crag/couloir rock-rib shader relief + bimodal rock/snow noise to the supporting `_SKYLINE_PTS` domes (eliminating the smooth clay-white dome left of Machhapuchhre!). Keep `y_max` clean behind the town.
  - `bounce/render/setlib/pokhara_town.py`: replace bazaar arch black/gold placeholder panel with crisp Devanagari welcome banner (`पोखरा • लेकसाइड` / `स्वागतम` PIL texture or `pic_plane`) + hanging brass arch bells + marigold swag. Scatter **dense layered forest treeline + ridge bump** across the dark hill behind the bazaar arch in `still_58s.png` (no bare smooth mound!).
  - `bounce/render/setlib/pokhara_town.py` (`_sahil_on_harley` & `town_harley_bay`): widen/shift Sahil's hip/leg pose outward slightly to clear the V-twin/exhaust cleanly, swap speckled bay texture for crisp wet stone/asphalt, and shift/adjust framing at `t=29s` so `खाजा घर` reads beside Sahil rather than clipped behind his neck.
  - **Gate:** Re-render `02s, 29s, 58s, 84s`; confirm all 4 fixes visually.

- **T30 (Organic Phewa Tal Shoreline, Coves, Bays & Pame/Damside):**
  - `bounce/render/townplan.py`: add pure-Python `shore_curve(x)` (gentle sweeping curved bays/headlands extending past `x = ±1800` beyond the `x = ±180` town promenade!), `raniban_coves()`, `pame_wetlands_rects()`, `damside_bounds()`, and `shanti_stupa_pos()`.
  - `bounce/render/setlib/pokhara_town.py`: carve irregular sandy/pebbly/rocky cove edges along east/west shores, **low marsh islands + braided Harpan Khola sandbars + dense sedge/reed belts + rustic wooden fish shacks** in the **Pame wetlands** (west `-X` overlook sightline!), and a subtle **Damside concrete spillway weir + riprap boulder bank** at the east `+X` end.
  - **Gate:** Elevated overlook still (`84s` + high wide probe camera at `z=95`) proves the lake reads as a **vast multi-kilometer organic Himalayan basin**, NOT a flat straight-edged rectangle!

- **T31 (Rani Ban Steep Jungle Shore & World Peace Pagoda / Shanti Stupa):**
  - `bounce/render/setlib/pokhara_props.py`: add **`shanti_stupa(B, M, x, y, z, scale=1.0)`** — iconic bright white two-tier plinth, stepped circumambulation terraces, smooth hemispherical white dome, golden Buddha niche recesses on 4 cardinal faces, gilded *harmika* & tiered spire pinnacle, fluttering prayer-flag lines!
  - `bounce/render/setlib/himalaya_hills.py` + `pokhara_town.py`: sculpt steep lush **Rani Ban** forested slopes rising directly out of the far curved coves (`z = 0 → 260`), **denser multi-tone canopy speckle + deep shadow gullies + drifting mist pockets nestled BETWEEN ridges** (not a horizontal slab), and seat `shanti_stupa` proudly on **Anadu Hill** so its white dome + golden spire catches morning/dusk alpenglow across Phewa Tal in `still_02s`, `15s`, `25s`, AND `84s`!
  - **Gate:** `shanti_stupa` self-check + zoomed crop across lake + `84s` overlook showing Rani Ban + white stupa reflected/framed over the vast lake.

- **T32 (Color-Rich Vast Lake Fix for Overlook & Mid-Lake Views):**
  - Fix the `still_84s.png` flat beige/tan lake bug! Root cause: high-angle viewing hits `town_lake` warm dusk sky haze / `_lake_reflection()` peach band across the whole lake face. Tune `town_lake` + `_lake_reflection()` viewing-angle Fresnel (`Layer Weight -> Facing`) so steep angles (`84s` overlook!) show **rich deep Phewa emerald-teal → sapphire-indigo water** with realistic cove shallows, subtle cloud/mountain reflection bands, and NO flat beige wash!
  - **Gate:** Side-by-side `still_84s.png` (before vs after) + `still_02s.png` + `still_15s.png`.

### 15.4 Track K — True Mirror Water, Boat Wakes & Aquatic Ecology (`T33`–`T35`)

- **T33 (Blender EEVEE Mirror Reflection & Multi-Octave Water):**
  - Test EEVEE Raytracing / **Light Probe Plane (Reflection Plane)** at `z=0.025` covering Phewa Tal (benchmark solo `540×960` frame time; tune capillary ripple normal distortion so the **inverted silhouette of Machhapuchhre, Tal Barahi, Rani Ban & Shanti Stupa** reads unmistakably on calm morning/golden-hour dusk water!). If Reflection Plane exceeds `+25%` render time, keep optimized glossy SSR/raytrace + improved Fresnel gradient fallback and document the exact trade-off.
  - Add **depth-based shallow emerald/teal absorption** along curved shores, Tal Barahi island drum, and Pame sandbars + **soft drifting foam lace**.
- **T34 (Boat Wakes, Ripples & Moving *Dunga* Polish):**
  - Add procedural translucent **V-wake + concentric oar-ring ripple decals** trailing any gliding `rowboat_man*` (driven smoothly via `lifelib`!).
  - Upgrade `proplib.py` with **`dunga_canopy`** variants (colorful striped sunshade awnings, painted Nepali name-stripes on bow/sides, stacked bright orange/teal life vests, wooden cushion seats, bamboo punting poles).
- **T35 (Aquatic Flora & Shore Ecology):**
  - In `pokhara_props.py`: add **`weeping_willow`** (graceful drooping curtain fronds brushing the water edge along Lakeside coves!), **`lotus_patch`** / **`water_hyacinth`** (floating dark-green lily pads + delicate pink/lavender blossoms in sheltered Pame & cove pockets), **submerged mossy shore pebbles/boulders**, and **weathered driftwood logs**.
  - **Gate (Track K):** Shore/cove close-up + `still_02s` inverted-reflection check + gliding-boat wake check + `f1 vs f25` animation diff verified!

### 15.5 Track L — Realistic Vibes: Evening *Aarati*, Mist, Fairy Lights & Color Science (`T36`–`T38`)

- **T36 (Barahi Ghat Evening *Aarati* Ritual Centerpiece):**
  - In `pokhara_props.py`: add **`aarati_pavilion`** (carved stone lakeside platform beside Barahi Ghat, brass railings, hanging ceremonial brass bells, marigold toran drapes, offering table w/ vermilion bowls & marigold baskets, **`3` multi-tiered flaming brass *aarati* lamp stands**) + **`floating_diya`** (tiny leaf-boat holding marigold petals + warm glowing flame + shimmering point/emission glow).
  - Place at Barahi Ghat flank (`x ≈ +14..+21, y ≈ -11.5..-7.0`, keeping central hero stairs walkable) + **`18–26` floating *diyas*** drifting gently across the dark indigo water toward Tal Barahi via `lifelib` `drift` + gentle flame `pulse` + **rising incense/camphor smoke wisps** (`lifelib` `steam`!).
- **T37 (Photography-Grade Lighting, Mist & Sky Across All 4 TODs):**
  - Refine `morning_real`, `day_real`, `dusk_real`, `night_real` in `sets.py` + `pokhara_town.py` using §15.1 research palettes:
    - *Morning:* glassy steel-blue lake, **molten rose-orange peak-only alpenglow**, cool indigo valley shadows, multi-layer drifting **white valley-mist ribbons pooled inside Rani Ban folds**.
    - *Dusk / Golden Hour:* deep violet-blue zenith → rose → burnt apricot horizon, **warm amber tungsten pools** from lamps/cafés spilling onto damp stone paving, broken vertical **golden shimmer streaks** in dark indigo lake!
    - *Night / Blue Hour:* deep `#040e20` navy sky + subtle **3D Milky Way star-band points** + glowing 3D moon + cool silver moon-path reflection + **orange floating *diyas*** & warm lakeside lantern reflections!
  - Replace uniform horizontal mist strip with **clustered, noise-feathered 3D valley-mist ribbons** drifting slowly between Rani Ban folds (`lifelib` `drift`, `no_haze=True`).
- **T38 (Fairy Lights, Lanterns & Lakeside Glow):**
  - Wrap **tiny warm Edison fairy-light coils** around `chautari` pipal/banyan trunks, lakeside weeping willows, and café railings (`Batch` emissive spheres — low poly, huge emotional warmth at dusk/night!).
  - Hang **soft glowing paper/brass lanterns** under wooden café terrace decks overlooking the lake.
  - **Gate (Track L):** Dusk + Night + Morning 3-TOD lakeside strip (`Barahi Ghat Aarati` close-up + `hero` reflection view + `floating_diyas` reflection check).

### 15.6 Track M — "So Much More": Lakeside Culture, Rooftops, Wildlife & Real Soundscape (`T39`–`T41`)

- **T39 (Specialty Lakeside Strip Storefronts & Real Chowk Wayfinding):**
  - Dress hero Lakeside & Bazaar shops with **5 distinct Nepali shopfront prop packages** (reusable in `pokhara_props.py`):
    1. **Trekking & Outdoor Gear Shop** (hanging backpacks, trekking poles, colorful windbreakers, trail map board).
    2. **Singing Bowl & Tibetan Craft Stall** (glinting brass bowls, colorful thangka wall hangings, **spinnable brass *mani* prayer-wheel row** spun by `lifelib` `spin`!).
    3. **Pashmina & Souvenir Boutique** (draped jewel-tone scarf rack on street stand).
    4. **Bakery & Live-Music Wooden Deck Café** (candlelit lakeside tables, chalkboard menu, small **acoustic-guitar corner stand**, hanging Edison bulbs, espresso steam wisp).
    5. **Adventure Booking Kiosk** (paragliding/kayak/SUP booking sign, folded glider pack, **wooden directional chowk signpost** reading real hubs: `BARAHI CHOWK`, `HALLAN CHOWK`, `GAURIGHAT`, `KHAHARE`, `PAME`, `DAMSIDE`, `SHANTI STUPA`, `SARANGKOT`).
- **T40 (Authentic Nepali Urban, Rooftop, Courtyard & Wildlife Details):**
  - **Rooftops (`rooftop_kit` v2):** add iconic **black corrugated Syntex plastic water tanks** on steel stands + **glass-tube solar water heaters** angled south on flat roofs across the town (unmistakable real Pokhara skyline!).
  - **Flora & Walls:** cascading **magenta/crimson bougainvillea vines** spilling over brick balconies & courtyard compound walls; potted green ferns at café thresholds.
  - **Traditional *Dhunge Dhara* (Stone Water Spout):** carved sunken stone courtyard fountain near the lower chautari with wet mossy stones, running water trickle, and bronze *gagri* water pitcher.
  - **Overhead Telecom Realism:** bundle secondary black droop lines + coiled reserve loops on utility poles (`pokhara_town.py`).
  - **Living Wildlife:** **sleeping street dogs** curled beside warm lit shop doorways, **water buffaloes + white egrets** wading at Pame wetlands, **circling hawks/kingfishers** over Phewa coves (`lifelib` `flap` + `cruise`), **bamboo ladders + stacked firewood** in village courtyards.
- **T41 (Signature Pokhara Spatial Soundscape in `make_audio.py`):**
  - Keep `cd3e4e8`'s open-lake swell/ripple bed + `-14 LUFS` target, and layer subtle location-cued realism:
    - **Barahi Ghat (`0–18 s`):** distant rhythmic *aarati* brass bell + soft resonant temple conch swell (optional gentle hummed ambient drone).
    - **Lakeside Café Decks (`18–32 s`):** soft distant **acoustic guitar arpeggio** fading smoothly as the walker turns inland.
    - **Water/Boats:** gentle wooden *dunga* hull creak + slow rhythmic oar dips + soft cove water laps.
    - **Bazaar (`40–65 s`):** lively soft chatter + faint brass singing-bowl resonance + distant laughter/cutlery.
    - **Pame / Hillside Dusk (`65–86 s`):** warm **subtle crickets + occasional distant frogs + soft wind chimes**!
  - Verify with `ffmpeg` (`ebur128`, duration `86.0 s`, true peak `<= -1.5 dBTP`, zero clipping) and ask the user to listen!

### 15.7 Track N — Big Phewa Tal Cross-Platform Viewer & Final Cloud Delivery (`T42`–`T44`)

- **T42 (Export New Hero Landmarks & Expanded Basin Terrain):**
  - Update `bounce/tools/export_town_glb.py` + `export_town_web.py` to export:
    - New GLBs: `shanti_stupa.glb`, `aarati_pavilion.glb`, `dunga_canopy.glb`, `weeping_willow.glb`, `bougainvillea.glb`, `syntex_solar_kit.glb`, `dhunge_dhara.glb`, `bazaar_arch_v2.glb` (with real Devanagari banner texture!).
    - Updated `terrain.json` + `pokhara_heightmap16.png` + `pokhara_splat.png` covering **Rani Ban steep coves, Pame wetlands, and Damside**.
- **T43 (Photoreal Web Viewer Water, Sky & Teleport Presets):**
  - `pokhara/viewer/src/water.js`: upgrade GLSL plane to **planar mirror `Reflector` (or inverted sky+Himalaya+pagoda envMap with ripple distortion)**, Beer-Lambert shallow-to-deep absorption, soft contact foam around shores/island/jetty, boat wakes, floating lotus pads, and **night *diya* glow reflections**!
  - `pokhara/viewer/src/sky.js`: fix `him_range` material mapping (`him_range` → rock/snow haze correctly, not pale blanket), add **soft procedural cumulus cloud layer + Milky Way band at night + drifting Rani Ban mist ribbons**.
  - `pokhara/viewer/main.js`: add **HUD camera/teleport presets**: *Barahi Ghat Aarati*, *Tal Barahi Island*, *Sahil Harley Bay*, *Bazaar Arch*, *Hill Overlook*, *Pame Wetlands*, *Shanti Stupa Overlook* — plus floating *diyas*, glowing fairy lights, and `threejs-performance` budget report (`calls`, `tris`, `textures`).
- **T44 (Final Verification, Cloud Render & Docs):**
  - Re-run `T18` (**full 86 s `360×640` draft playblast** + fresh `1080×1920` storyboard stills inspecting every second!).
  - Complete `T26` (pin Blender `5.3.1` or `5.0.1` in `render-pokhara-town.yml` + 24-frame smoke test on `sahilstha0007/town-story-render` with user OK) and `T27` (full `2065`-frame `1080×1920` cloud render + `ffprobe` + contact sheet!).
  - Sync `POKHARA_TOWN_LOG.md`, `POKHARA_TOWN_CHECKLIST.md`, `pokhara/README.md`, and run `pokhara_version.py` snapshot v3!

### 15.8 New Checklist (`T29`–`T44`)

- [ ] **T29:** Fix `12:58` visual defects (`02s` Tal Barahi crop + smooth left peak dome, `29s` Sahil leg/bay/`खाजा घर`, `58s` bazaar arch Devanagari banner + forested ridge behind arch).
- [ ] **T30:** Carve organic Phewa Tal shoreline (`shore_curve`, coves, bays, **Pame wetlands** west delta + fish shacks, **Damside** east weir embankment).
- [ ] **T31:** Build **Rani Ban** steep jungle shore + **`shanti_stupa` (World Peace Pagoda)** on Anadu Hill visible across the lake.
- [ ] **T32:** Fix `84s` overlook flat beige lake → rich deep emerald/sapphire/indigo Fresnel mountain mirror.
- [ ] **T33:** Blender EEVEE Reflection Plane / raytrace mirror check (`<= +25%` gate) + depth absorption + shore foam lace.
- [ ] **T34:** Procedural boat V-wakes/oar rings + **`dunga_canopy`** colorful striped boats with names & life vests.
- [ ] **T35:** Aquatic flora & shore ecology (**`weeping_willow`**, **`lotus_patch`/`water_hyacinth`**, submerged shore boulders, driftwood).
- [ ] **T36:** **Barahi Ghat evening *aarati*** pavilion + brass lamp stands + bells + **`18–26` drifting floating *diyas*** + incense wisps.
- [ ] **T37:** Photography-grade `morning_real`/`day_real`/`dusk_real`/`night_real` palettes + Rani Ban ridge-pooled drifting mist + night Milky Way & moon path.
- [ ] **T38:** Trunk-wrapped **fairy lights** + lakeside wooden-deck paper/Edison lanterns.
- [ ] **T39:** **5 specialty Lakeside shop packages** (Trekking Gear, Singing Bowls + spinning *mani* wheels, Pashmina, Bakery/Live-Music Deck Café, Adventure Kiosk + real chowk signpost).
- [ ] **T40:** **Syntex rooftop water tanks + solar heaters**, cascading **bougainvillea**, carved ***dhunge dhara*** water spout, tangled telecom coils, sleeping dogs, Pame buffaloes/egrets, circling birds, firewood/ladders.
- [ ] **T41:** Upgraded **spatial soundscape** (*aarati* bell/conch, distant café guitar, boat creak/oar dips, Pame dusk crickets/frogs, `-14 LUFS`, user listen check).
- [ ] **T42:** Export new GLBs (`shanti_stupa`, `aarati_pavilion`, `dunga_canopy`, `weeping_willow`, `bougainvillea`, `syntex_solar_kit`, `dhunge_dhara`, `bazaar_arch_v2`) + expanded basin heightmap/splat.
- [ ] **T43:** Upgrade Three.js `water.js` (mirror reflection, wakes, *diya* glow), `sky.js` (`him_range` fix, cumulus, Milky Way, mist), and `main.js` (7 teleport presets + `threejs-performance` stats).
- [ ] **T44:** Re-run `T18` full 86 s draft + fresh storyboard, `T26` Blender pin + Actions smoke test, `T27` final `2065`-frame 1080p cloud walkthrough, update docs + snapshot v3.

---

## 16. Updated Handover Prompt for DeepSeek

```text
Read /home/sahil/town-story-engine/pokhara/plan/POKHARA_MASTER_DEEPSEEK_PLAN.md first — especially §0 (Hard Rules),
§0.0 (ALL-3D DIRECTIVE), §14 (Status Sync at cd3e4e8), and §15 (Big Organic Phewa Tal, Realistic Vibes & Next-Gen World).
Remember: ALL-3D everywhere (no photo backdrops/sky cards), ONLY ONE full-black Harley-Davidson with Sahil's R6 avatar,
ONE Blender render at a time, explicit-path git commits only, never touch unrelated dirty files, and visually inspect
every rendered PNG/JPG proof before marking a task done.

Check `git status` on the 5 modified viewer/export files first, then start at T29 (fix the 4 visual defects from the
12:58 storyboard: 02s Tal Barahi framing + smooth left peak dome, 29s Sahil leg/bay/sign, 58s bazaar arch banner +
forested ridge behind arch), and proceed sequentially through T30–T32 (organic vast Phewa Tal coves, Pame wetlands,
Damside, Rani Ban + World Peace Pagoda, deep blue-emerald overlook lake fix). Report test outputs, frame times, and
proof paths at each gate. Stop and ask before any `git push` or GitHub Actions dispatch.
```
