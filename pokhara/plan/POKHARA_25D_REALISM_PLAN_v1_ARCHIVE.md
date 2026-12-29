# Pokhara 2.5D Realism Upgrade — Staged Plan

Date: 2026-12-29
Status: **active execution** — S0 done, S1 done + committed (`b68a1c7`), S2 in progress, S3–S8 planned.
Engine: WSL Debian `~/town-story-engine` (git repo), Blender 4.3.2 EEVEE Next
Reference benchmark: `best-place-in-town/pokhara-25d/proofs/engine-town/benchDuskRefPass1_f3.png`
Current state: `best-place-in-town/pokhara-25d/proofs/tmp_prev/pv3_sheet.jpg`, `pv3_wide1100.jpg`

**User direction (2026-12-29, overrides “nice to have”):** realistic, cinematic look — the Bullet must read
as a real bike, the light must be filmic, houses/facades must have real material detail, grass must read as
natural ground cover (not neon cone clutter), the lakeside ambience must feel alive and clean. **Everything
currently reads cluttered → declutter and compose deliberately (clear foreground / subject / background,
less random scatter, fewer competing details).** Assets are built in Blender via `bpy` (procedural geometry +
node materials in `proplib.py` / `nepalikit.py` / `setlib`), which is the engine's native pipeline.

## Goal

Upgrade the 11 Pokhara 2.5D sets and the `pokhara_ambience` clip from flat-colour, boxy, static dioramas to a
**realistic, living scene**: photographic-grade light and materials, upgraded hero props, portrait 9:16
backdrops, and continuous environmental motion (water, flags, boats, clouds, birds, paragliders, people, camera).

The blocky R6 cast stays blocky (reference look = realistic/painterly environment + Roblox blocky people).

## Non-goals

- No change to the cast models, animation rig, or face system.
- No change to how other clips look by default: every engine-wide addition is opt-in by **new** look name,
  style preset, grade preset, or helper (`dusk` / `day` / `cinematic_warm` / `vivid` are never edited in place).
- No new Flow batches beyond Q8 unless a stage proves it needs one (Q10 is a contingency).
- No audio/SFX rework; `pokhara_ambience.py` audio stays.

## Measured starting point (from recon)

| Area | Current state | Where |
|---|---|---|
| Look | `dusk`, `day` look dicts (shared by maze_exit, rooftop_sunset, other clips) | `bounce/render/sets.py` `LOOKS` |
| Style | `cinematic_warm` preset; `apply_tod_style()` at sets.py:147 copies contrast/sat/bloom/rim/cel from `STYLE_PRESETS` | sets.py, `bounce/render/blender_render.py:73-76` |
| Render | EEVEE Next, `use_raytracing=False`, `Standard` view transform, no HDRI, bloom via compositor node group | blender_render.py:114-144, 576-640 |
| Materials | Set geometry mostly flat `mat()` colours; `tex_mat()` uses Object coords so it only tiles well on ground planes; Flow 18–22 brick/wood/slate/stone/dirt have `_col` + `_nrm` | sets.py:389-537, setlib/*.py |
| Props | Bullet = boxes/cyls, star-shaped spokes; rowboats and houses are box assemblies; cone pine; cone grass tufts | proplib.py `_bullet` (787+), `nepalikit.py`, `pokhara_ambience.py` |
| Backdrop | Landscape `01_peak_dusk.jpg` (16:9) cropped to the middle 43% in 9:16 | setlib/pokhara_ambience.py |
| Motion | Props support only linear `path` keys (t, x, y, yaw[, z, pitch, scale]); no sway / bob / ripple / steam / life system; camera keys are 2-point `linear` | sets.py:1424-1470, clips/pokhara_ambience/story.py |
| Grade | `vivid` (clarity .35, contrast .30, vibrance .55) | `bounce/tools/grade.py` |
| Output | `out.mp4` is a 540×960 preview, 12 s, 24 fps | `bounce/clips/pokhara_ambience/` |
| Flow assets | 46 files in `assets/textures/flow/`; only 01, 02, 02b, 16, 23–26, 28, 29 referenced. Unused: 03–15, 17, 18–22, 27, 30–40 | `assets/textures/flow/` |

## Architecture decisions

1. **Opt-in everywhere.**
   - New look `dusk_real` in `LOOKS` (copy of `dusk` + new keys: `view`, `rt`, `sky_hdri`, `sky_mode`, `air`).
   - New style preset `cinematic_real` in `STYLE_PRESETS` (no cel, no outlines, gentle contrast, slightly stronger bloom).
   - New grade preset `cine_real` in `bounce/tools/grade.py`.
   - Existing `dusk`/`day`/`cinematic_warm`/`vivid` keys and code paths stay byte-for-byte unchanged for non-Pokhara clips.
   - The `pokhara_*` sets select the new look via clip flags first (S1–S6), and only in S7 do the Pokhara set JSONs move to the new look. Non-Pokhara sets keep the old looks.
2. **One new engine module for life:** `bounce/render/lifelib.py` — a deterministic registry (`register(name, objs, motion)`, `update(t)`) called from `blender_render._apply_frame()` (blender_render.py:899, registered at :992). Every motion is a pure function of `t = (frame-1)/fps`, so parallel renders (`-j`) and re-renders are frame-identical (no carried state).
3. **Shader-driven motion stays in shaders** (water scroll, steam, glint): Mapping offset / noise W driven by a Blender driver on `frame`, or two static layers with animated offset; no per-frame Python for materials.
4. **Textures are box-projected** via a new `box_tex_mat()` in `sets.py` next to `tex_mat()` (which stays untouched). Tri-planar-style mix using `Geometry → Normal → abs()` weights; works on walls and props, not just grounds.
5. **Camera life is keyed, not hacked:** add an optional `Camera.life(...)` helper in `bounce/core/anim.py` (next to `Camera.key` at :583) that emits slow smooth keys; off unless called.
6. **Stage gates are visual previews** at 540×960 / 8 samples (the existing preview path). 1080×1920 / 24 samples is rendered once, at S8.

## Tech stack & skills

Load per stage with the `skill` tool. Local skills cover the whole pipeline; the find-skills marketplace scan
(2026-12-29) found only duplicates of what is already installed locally (roble3/cc-blender-skill mirrors our
Blender skills; `el4cteo/blender-skills` mirrors core/rigging/qa), so **no community installs are needed**.

| Stage | Local skills to load |
|---|---|
| S1 light/render ✅ | `realistic-style`, `lighting`, `rendering`, `lookdev`, `blender-pbr-materials` |
| S2 materials 🔄 | `materials`, `blender-pbr-materials`, `texture-workflow`, `realistic-style` |
| S3 props / Blender build | `hard-surface`, `prop-artist`, `blender-modeler`, `blender-pbr-materials`, `materials`, `character-artist` (proportions vs R6 rider), `scenario-blender-expert` (bpy API gotchas); optional `blender-character-rigging` no, `blender-texture-baking`/`uv-workflow` only if a baked prop needs them |
| S4 plates | `lookdev`, `scene-assembly`, `compositing`, `senior-prompt-engineer` (prompt tweaks only if Q8 needs a re-roll) |
| S5 motion | `animation`, `vfx-fx`, `camera-cinematography`, `physics-sim` (water/bob tuning; no rigging needed), `geometry-nodes` (only if grass/flag scatter needs it), `blender-8layer-video` (set_state/layer discipline idea) |
| S6 dressing (curated) | `set-dressing`, `scene-assembly`, `lookdev`, `realistic-style` |
| S7 propagate | `scene-assembly`, `realistic-style`, `qa-review`, `verification-loop` |
| S8 final | `rendering`, `compositing`, `qa-review`, `verification-before-completion`, `watch` (optional on final mp4), `animation-quality-gate` |

Optional external candidates (NOT installed; need user confirmation via `npx skills add <source>`):
- `vincentwei1021/video-shotcraft@video-shotcraft` (18.8K installs) — shot composition / staging checklist for S4/S8.
- `moh4696/cinematic-skill@cinematic-film` (6.1K installs) — film-look reference for grading/camera notes.
- `roble3/cc-blender-skill@blender-modeling` (8.5K) / `blender-lighting` (4.8K) / `blender-rendering` (4.9K)
  — equivalent to local `blender-modeler` / `lighting` / `rendering`; skip unless a local skill feels thin.

Executor workflow skill: `executing-plans` (stage by stage, gate before moving on).

## Flow — what the user actually has to generate

### Required: Q8 — 4 portrait 9:16 peak plates (one batch)

Prompts already written in `best-place-in-town/pokhara-25d/FLOW_QUEUE.md` lines 128–139 (Model NB3, 2K, 9:16, count 1 each,
`@peakref` for Machhapuchhre shape):

- `41_peak_dusk_9x16.jpg`
- `42_peak_night_9x16.jpg`
- `43_peak_morning_9x16.jpg`
- `44_peak_day_9x16.jpg`

Save them into `~/town-story-engine/assets/textures/flow/` (exact filenames above). Dusk (41) is the one S4 and the
ambience clip need; 42–44 are needed for night/morning/day looks and the S7 set pass. The Q8 gate in FLOW_QUEUE
(overlay peak position tolerance, top-sky hue check, no baked moon / people / text) applies.

Why these: `01_peak_dusk.jpg` is 16:9 and gets cropped to the middle 43% in 9:16, so the peak fills the top and
there is no open sky. The portrait plates put the peak lower-left and leave clean sky upper-right.

### Optional — only if a stage shows it needs more

- **Q10 (contingency, after S2/S3 look lock), ~4–6 images:** weathered stucco/plaster wall (seamless), rusted
  corrugated tin (seamless), painted wooden boat planks (seamless), lit-window interior card (with silhouette
  curtains/lamp), optionally wet stone paving and a teahouse steam wisp. Only generate if box-projected Flow
  18–22 + procedural grime reads flat at 540×960.
- **Q9 signs 45–49 (optional):** existing 23–27 + 28/29 stall boards already cover the stalls; generate 45–49 only
  for the S7 new-place sets.

### No Flow needed

Flags/bunting, water surface, ripples/glint, steam, clouds motion, birds, paragliders, wires, cables, clutter,
rocks, reeds, terrain, grime, rust, window glow, lit-interior cards that can be done with emission planes.

### Reuse first (already in `assets/textures/flow/`, unused)

`03_cloud_puff_pink.png`, `04–06` peak morning/day/night plates, `07–09` sky morning/day/dusk, `10–14` cloud
streak/wisp/puff, `15_glint_strip.jpg`, `17_hills_silhouette.png`, `30_bus_livery.jpg`, `31_window_night.jpg`,
`32–34` posters, `35–37` grass cards, `38–39` flowers, `40_terraces.png`.

## Stage plan

Each stage ends with a Gate. Do not start the next stage until the gate is shown (sheet/frames in
`bounce/clips/pokhara_ambience/proofs/realism/` or `proofs/realism/`; keep baseline captures from S0 for A/B).
All stages render at 540×960, 8 samples, `--quality preview`, except S8.

---

### S0 — Baseline, target stills, and Flow hand-off — ✅ DONE (baseline in `proofs/realism/baseline/`; Q8 41–44 still pending from user)

**Files:** none in engine (proofs only).

**Do:**
1. Hand the user the Q8 block above (already unblocked; nothing else is required from them for S1–S3).
2. In WSL: run the current clip preview -> copy `out.mp4` frames / `pv3_sheet.jpg` as baseline into
   `proofs/realism/baseline/`; record preview wall-clock per frame (`time python bounce/clips/pokhara_ambience/make.py preview`,
   or the single-segment `bounce/run.py ... --frames 1-24` timing).
3. Freeze 3 target stills from `story.py` shots as the A/B set: frame 12 (shot 1 wide vista), frame 60 (shot 3
   house row), frame 84 (shot 5 Bullet hero).
4. Note which clip commands reproduce them (`SEG=0`, `SEG=1`, `SEG=2` with `--frames`).

**Gate:** baseline sheet + per-frame ms recorded; target frames saved; user has the Q8 prompt block.

**Flow:** user starts Q8 41–44.

---

### S1 — Light & render foundation — ✅ DONE (commit `b68a1c7`)

Result: `dusk_real` (AgX Punchy, EEVEE Next ray tracing, Poly Haven HDRI with camera-ray sky preserved,
`emit_gain=1.6`, sun 6° / `#ffb36e`), `cinematic_real`, timing 0.75×/0.94×/1.10× of baseline, old
`dusk + cinematic_warm` spot-check pixel-identical (max diff 0). Proofs: `proofs/realism/s1/`.

**Files:** `bounce/render/sets.py` (LOOKS, STYLE_PRESETS), `bounce/render/blender_render.py` (EEVEE + view
transform + world/HDRI), `bounce/clips/pokhara_ambience/make.py` (pass `--look dusk_real --style cinematic_real`),
`assets/skies/` (new, CC0 HDRI), optional `bounce/run.py` only if a flag is missing (it already forwards `--look` and
`--style`; verify).

**Do:**
1. **Probe Blender first** (headless `blender -b --python-expr`): list `bpy.types.SceneEEVEE` properties, valid
   `view_transform` / `look` enum items, and `scene.eevee.ray_tracing_options` fields. Never hardcode an enum name
   before probing; wrap every `setattr` in try/except with a log line.
2. **`LOOKS["dusk_real"]`** in sets.py: copy `dusk`, then override:
   - sun: lower elevation (~4–6°), warmer gold-orange, slightly softer angle (bigger shadows)
   - sky: tune top/horizon toward the `01_peak_dusk.jpg`/`41_peak_dusk_9x16.jpg` palette; haze colour sampled
     from the plate horizon row (not guessed hex)
   - new keys: `"view": "AgX"`, `"agx_look": "<probed contrast look>"`, `"rt": True`, `"sky_hdri": "skies/<file>.hdr"`,
     `"sky_strength": ...`, `"exposure": ...`.
3. **`STYLE_PRESETS["cinematic_real"]`**: `contrast=0.05, sat=1.07, bloom=0.17, bloom_threshold=1.50, rim=0.10,
   cel=False, outlines=False` (must contain every key `apply_tod_style` reads, sets.py:156-166).
4. **blender_render.py**, driven only by look keys (so old looks take the old path):
   - view transform: `scene.view_settings.view_transform = LOOK.get("view", "Standard")`, and set
     `view_settings.look` from `LOOK["agx_look"]` when AgX is active.
   - EEVEE Next: if `LOOK.get("rt")`: `scene.eevee.use_raytracing = True`, tune
     `ray_tracing_options` (resolution scale / thickness) for speed; raise `shadow_resolution_scale` from 0.5 to
     1.0 for the real look; keep `gi_diffuse_bounces` low if it costs too much.
   - HDRI: load `assets/skies/kloofendal_48d_partly_cloudy_puresky_2k.hdr` (CC0 Poly Haven; already verified
     downloadable from WSL) into a world node tree with the Light Path trick: **camera rays keep the existing
     painted sky/backdrop/world gradient; diffuse/glossy rays get the HDRI** + a `Mapping` rotation to align the
     sun direction with `LOOK["sun"]["az"]`. Only used when `LOOK.get("sky_hdri")`.
   - Exposure: apply `LOOK.get("exposure", 0.0)` on `scene.view_settings.exposure` (check that the compositor
     grade at blender_render.py:576-640 still behaves; adjust grade keys in the look, not the shared node group).
5. `pokhara_ambience/make.py`: add `--look dusk_real --style cinematic_real` to the `bounce/run.py` command for
   preview and final (both flags already exist on run.py:64-66 and are forwarded). Do **not** touch `settings.json`,
   `dusk`, `cinematic_warm`, or any set JSON.
6. Bloom/glare: re-check the existing glare node threshold with AgX highlights (AgX compresses whites, so the
   threshold may need to drop to keep lamp/glint bloom visible).

**How to run:** `SEG=0 python bounce/run.py bounce/clips/pokhara_ambience/story.py --res 640x360 --samples 8 --frames 12 --look dusk_real --style cinematic_real --sheet-only --out /tmp/s1_probe` (or the clip make.py). Use `ratio`/`--frames` single-frame probes to keep iteration fast.

**Gate:** A/B triple (shots 1, 3, 5) old vs `dusk_real` + `cinematic_real`; preview frame time ≤ 3× baseline
(record actual ms); AgX does not crush the backdrop plate into grey; sun/sky/haze match the dusk plate hue; old
look (`--look dusk --style cinematic_warm`) still renders identically on a spot-check frame.

**Flow:** none (uses existing `01_peak_dusk.jpg` until S4; Q8 if already generated may be previewed here).

---

### S2 — Materials, natural palette, box-projected texturing — 🔄 IN PROGRESS

**Implemented so far (uncommitted):** `box_tex_mat()` + `_tex_paths()` + `lake_mat()` in `sets.py` (tri-planar
color + normal through Geometry normal, tint/bright/grime/roughness noise, metal/spec); `nepalikit.materials(pfx,
real=False)` opt-in real palette (box-projected brick, stone, slate, terracotta tile, timber, plaster colours,
wood) with the old flat path untouched when `real=False`; `pokhara_ambience.py` switched to `nep_mats("amb",
real=True)`, box-projected sand/stone/lightstone/wood/darkwood/white/slate/tin/trunk, `lake_mat`, natural
olive grass tint, reduced lawn scatter (64 tufts / 6 flowers per colour, away from the path).

**Files:** `bounce/render/sets.py` (`box_tex_mat`, procedural material helpers — additions only),
`bounce/render/setlib/pokhara_ambience.py` (palette + material swaps), `bounce/render/nepalikit.py` (house
wall/roof material hooks), `bounce/tools/grade.py` (optional look-dev tweaks later).

**Do:**
1. Add **`box_tex_mat(name, kind, tile=..., tint=..., tint_mix=..., rough=..., normal=..., grime=...)`** in sets.py:
   - Image Texture (`assets/textures/flow/<kind>_col.jpg` or `flow/18_brick.jpg` etc. — check actual filenames) +
     Normal Map from the matching `_nrm`; Geometry → Normal → Separate XYZ → abs → power weights → three scaled
     Object/Generated projections mixed by weight (tri-planar box projection).
   - Optional grime: Noise → ColorRamp multiply darkening toward `z=0` (base of walls) and in crevices; keep it
     subtle so tiles read at 5–20 studs.
   - Keep `tex_mat()` untouched for grounds; use `box_tex_mat()` for walls, roofs, boats, temple.
2. **Natural palette:** replace `pokhara_ambience.py` flat `mat()` hex colours with the `nepalikit.materials(pfx)`
   palette family (terracotta, ochre plaster, teal shutters, weathered wood, stone) and lower uniform roughness
   values to varied 0.35–0.9. Keep each wall's colour identity (teal shop, ochre ghar) — the reference look keeps
   the painted-town character, just less plastic.
3. **Ground fix:** `tex_mat` keeps Object coords (fine for ground planes). Add brick/stone box projection on
   the ghat steps and plinth walls.
4. **Water & wet surfaces:** lake material = dark teal with roughness gradient near shore (use a Noise/Gradient
   mask on world-y), specular 0.5, slight bump; wet ghat stones lower roughness near the waterline.
5. **House materials in `nepalikit.py`:** add an opt-in flag/pfx key so `ghar`/`far_house` walls use
   `box_tex_mat` plaster/wood and roofs use slate/tin (Flow 19/20/21/22 + nrm) instead of flat colour; default
   path unchanged for non-Pokhara sets.
6. Material count check: keep per-set material count sane (share via a per-set dict, like `proplib._m`).

**Gate:** close-up crops (from shots 1, 3, 6) showing: tile seams invisible, normal maps visible on brick/slate,
grime at wall bases, lake has depth/roughness variation. No magenta missing textures. Frame-time delta recorded
(≤ +25% vs S1). `tex_mat` old path still works on a non-Pokhara set still.

**Flow:** none. Decide at this gate whether Q10 textures are actually needed; if yes, hand the user 3–5 prompts
(plaster, tin, boat wood, lit-window card) and proceed to S3 without blocking.

---

### S3 — Hero props v2 (built as real geometry in Blender) — user priority: bike, house, grass

**User acceptance for this stage:** the Bullet in shot 5 reads as a real classic motorcycle at 1080p (not
boxes): teardrop tank, curved fenders, laced spoke wheels, finned engine, chrome exhaust with heat tint,
gloss clearcoat paint, leather seat, working headlamp/lens + indicators; the house row reads as Nepali
architecture with depth (real window frames/shutters, carved struts, eaves, balcony rails, awnings, plinth
steps); grass is real clumps/cards with natural colour variation, **not random cones**, and the set reads
cleaner than S2 (remove/replace scatter that adds noise without meaning).

**Files:** `bounce/render/proplib.py` (Bullet, rowboat, new helpers), `bounce/render/setlib/pokhara_ambience.py`
(stall, jetty, temple, paragliders, cows, flags), `bounce/render/nepalikit.py` (building details), optional
`bounce/render/setlib/pokhara_props.py` if builders get too big for pokhara_ambience.py.

**Do:**
1. Add a **`lathe(profile, segments, mat)`** helper in proplib (revolved mesh via bmesh/bpy from an (r, z) profile)
   and a `bevel_box`/`loft` convenience if needed. Used by tanks, fenders, pots, finials, bells.
2. **Bullet v2 (`_bullet`, proplib.py:787+)**:
   - tank: lathe/teardrop profile with knee indents (subdivided/scaled cylinder or lathe profile), painted gloss
     material with clearcoat;
   - fenders: curved arc sections (lathe slice / torus segment) over both wheels;
   - wheels: torus tyre + hub cylinder + rim torus + 28–36 thin cylinder spokes laced alternately; brake drum;
   - engine: finned cylinder block (stacked thin discs), crankcase, exhaust header + muffler with heat-tint
     gradient material; chain guard;
   - chrome: metallic=1, roughness 0.12–0.22 on rims, exhaust, bars, headlamp bezel (needs the S1 HDRI + rt to
     read; verify in EEVEE Next);
   - seat (rounded leather), rear shocks, mudguard stays, indicator lamps, vintage headlamp lens (emissive when
     look is dusk to match lit-ride shots), number plate, mirrors; keep orientation/yaw/scale identical so
     `RIDERS` paths still line up.
   - LOD guard: the riders are seen at distance mostly; object/tri budget noted. Consider a `detail=1` param if
     full detail is too heavy × 7 riders.
3. **Rowboats v2:** lofted plank hull (curved sheer, pointed prow), interior ribs/thwarts, oar with blade,
   mooring rope coil, small buoy; material = painted wood via `box_tex_mat` + worn paint colour; per-boat tint
   variants (keep prop names `rowboat_man`, `rowboat_man_red` so story.py stays put).
4. **Nepalikit detail:** window frames + lintels, shutters, balcony railings, carved roof struts (simple angled
   struts under eaves), tin roof ridges/caps, shop awnings, door steps; temple: tiered pagoda roof with upturned
   eaves (segmented/curved lathe-ish mesh), gold finial, prayer-wheel row.
5. **Vegetation:** replace cone pines with trunk+clustered crown (icospheres/flat card clusters, Flow grass cards
   35–37 + flowers 38–39 placed as crossed alpha planes with sway metadata for S5); reeds and rocks along the
   ghat shore; scatter bounded by the existing keep-clear helpers (sets.py ~935-952) and camera lanes.
6. **New props:** paraglider (arc canopy from ~15 cells + lines + pilot figure) with `path` over the lake,
   simple gull/bird meshes, moored boats, tea-stall kettle/thermos/glasses/bench/tarp, jetty posts+ropes, lamp
   posts.

**How to run:** `python bounce/tools/model_preview.py <prop>` for each hero prop (check CLI args first);
`SEG=1 python bounce/run.py ... --frames 84 --look dusk_real --style cinematic_real --sheet-only` for the Bullet
hero shot; `rider_test.py` still passes.

**Gate:** prop preview stills (Bullet, rowboat, paraglider, stall), in-scene A/B of shot 5 (Bullet), shots 2/6
(boats), shot 3 (house row), plus a grass/verge close-up: reads as a real Bullet at 1080p, spokes visible, no
z-fighting, no floating parts, scale matches the R6 rider; houses show real facade depth; grass reads natural;
frame reads LESS cluttered than S1/S2 (fewer random elements, cleaner silhouette). Set object count and preview
frame time recorded (target ≤ 2.5× S0 baseline; if exceeded, trim far-field detail). Proofs in `proofs/realism/s3/`.

**Flow:** none required. Q10 only if S2 proves a texture gap (boat planks, rusted tin, plaster).

---

### S4 — Portrait plates + composition + seam — ⏳ planned (needs Q8 41–44 from user; may proceed with 01 fallback)

**Files:** `bounce/render/setlib/pokhara_ambience.py` (peak backdrop builder), `bounce/render/sets.py` (optional
`backdrop_mat` param for portrait sizing — additive only), `bounce/clips/pokhara_ambience/story.py` (composition
nudges if needed), `assets/textures/flow/41–44_*.jpg` (user-supplied).

**Do:**
1. Add a `peak_backdrop(plate_name)` helper in `pokhara_ambience.py` (or reuse `backdrop_mat` at sets.py:537):
   - plate chosen by look key: `dusk_real → 41`, night → 42, morning → 43, day → 44; fallback to `01_peak_dusk.jpg`
     if the portrait file is absent (so nothing breaks before Flow finishes).
   - size/position the plate plane so the whole 9:16 image is visible in the 9:16 frame at the shot fov/distance
     (test at fov 60 and 42: plate must cover the frame at all shots with no edge showing); emission shader like
     `backdrop_mat`, never hazed, tint matched to the look.
2. **Seam fix:** horizon/plate-bottom meets the far lake/hills — add layered silhouette cards in front of the
   plate: `17_hills_silhouette.png` + `40_terraces.png` (hazy, blended toward the plate's horizon colour), a thin
   mist band card, and a near ridge/treeline. Sample the plate horizon-row colour in Python (Pillow/numpy in WSL)
   and feed it to the haze/look so lake haze matches the plate exactly.
3. **Composition:** tune the 7 shots' `tx/az/dist/el` (story.py `SHOTS`) so the peak sits lower-left and the sky
   opens upper-right where the plate is designed; check parallax between plate and 3D mid-ground reads correctly
   during each camera move (plate far, hills mid, set near).
4. Night look (42) keeps the engine moon sprite (do not bake a moon); morning/day (43/44) confirmed by a
   one-frame look swap (`--look day_real` placeholder if needed; full day look in S7).

**Gate:** 7-shot sheet with 41 in place: no plate edge, no visible seam at 540×960 and at 1080-wide crop; fallback
path tested (temporarily rename 41 → renders with 01); Q8 gate items confirmed (peak lower-left, clean upper-right
sky, no baked moon/text).

**Flow:** Q8 must be complete by this stage (41 required for the ambience flow; 42–44 for the rest).

---

### S5 — Living scene (motion) — ⏳ planned

**Files (new):** `bounce/render/lifelib.py`.
**Files (edit):** `bounce/render/blender_render.py` (call `lifelib.update(t)` in `_apply_frame`; nothing else),
`bounce/render/sets.py` (`prop()`: accept optional `"life": [...]` on `kind="lib"` props and register the built
root with lifelib; `mat`/material helpers: driver-based scroll option), `bounce/core/anim.py` (`Camera.life()`
helper, additive), `bounce/clips/pokhara_ambience/story.py` (add life props + walkers + camera life + eased
pans), `bounce/render/setlib/pokhara_ambience.py` (register set-level life: flags, trees, water drivers, glint,
steam, clouds), optionally `bounce/core/ease.py` (no change unless an ease is missing).

**Do:**
1. **`lifelib.py`:** registry entries `{objs, kind, params}`; `update(t)`:
   - `sway`: rotation around a pivot (object origin at pole/flag edge or empty) = `amp * (sin(2π f t + phase) +
     0.35 sin(2π 2.3f t + phase2))` with a slow gust envelope `0.7 + 0.3 sin(2π 0.08 t + ...)`; per-object phase
     offset by position hash so rows of flags don't move in lockstep.
   - `bob`: additive roll/pitch/z offset (for boats; compose with existing baked `path` location — use a parent
     empty or store base location at registration and apply `base + offset`, since path keyframes drive the root).
     For keyframed `path` boats the cleanest route: wrap the built prop in a parent empty, register the empty's
     rotation with lifelib (bob roll/pitch/z while the child follows its path). For static moored boats the same
     registry drives z/roll.
   - `flap`: wing rotation for birds (two wing objects per bird, opposite sign).
   - `drift`: slow translation for cloud cards / mist cards with wrap (period-based).
   - `spin`: prayer wheels.
   All pure functions of `t`; register only at scene build; `update()` no-ops when registry is empty.
2. **Water (shader):** Mapping offset driver `frame/24` on the lake ripple noise (two layers, different
   speeds/directions), normal strength animate slightly, plus animated sun-glint using `15_glint_strip.jpg`
   (additive, low alpha, slowly scrolling) near the far shore. Optional shore foam strip with moving alpha ramp.
3. **Life in `pokhara_ambience.py`:** register sway on bunting/prayer flags, awnings/tarps, tree crowns/grass
   card clusters (small amplitude, 0.3–0.7 Hz); steam planes at the tea stall (noise-alpha material, animated W /
   offset driver); lit-window flicker only if it's subtle (≤ ±4% emission, skip if noisy).
4. **Life in `story.py`:**
   - 2 paragliders circling over the lake on smooth multi-key `path`s (existing `path` accepts any number of
     keys; sample a circle into 8–12 keys with yaw following tangent, z varying) + canopy sway;
   - 4–6 birds crossing the frame in 2–3 groups (path + `flap` via `"life"`);
   - 2–3 R6 walkers on the promenade using existing walk moves (`core/anim.py` actor API) — e.g. one strolling
     toward the ghat, one leaning/pausing to look at the boats; keep them off the hero Bullet's shot 5 focal
     path;
   - cloud drift for 10–13 cards; subtle water glint visible in shots 1/2/6/7.
5. **Camera:** replace mechanical `linear` pans with `ease="cam"`/smooth where the shot has no hard cut, and add
   `Camera.life(amp_deg≈0.12–0.2, amp_z≈0.02, rate≈0.2 Hz, seed)` slow handheld breathing (only for shots 1, 4,
   7 — keep tripod-still for close-ups if it distracts). `Camera.life` just emits smooth keys on `tx/ty/tz`,
   verified against existing `Cam.sample` behaviour; off by default.
6. Keep motion subtle: the benchmark is a living postcard, not a windstorm. Amplitudes small, periods slow.

**Gate:**
- Motion strip: 6 frames at 0.5 s spacing for shots 1, 5, 7 showing visible change in water/glint, flags,
  boat bob, paraglider/bird travel, cloud drift; a still-frame diff (two frames 12 apart, after removing global
  camera motion by comparing background landmarks) confirms multiple moving regions.
- Determinism: render frame 24 twice → identical PNG (hash).
- No smear/ghost artefacts at shutter values used by preview (`--blur`), motion blur not re-enabled on cut frames.
- Preview wall-clock delta ≤ +15% vs S4.

**Flow:** none. (Optional Q10 item: a painted steam wisp card if the procedural steam fails to read.)

---

### S6 — Density & set dressing — ⏳ planned (curated, not cluttered)

**User constraint:** detail must be *placed*, not sprinkled. Every added prop needs a reason and a clear spot;
if a frame reads busier than the benchmark, remove items instead of adding. Keep the foreground clear for the
hero subject of each shot; avoid dozens of tiny competing shapes near the camera.

**Files:** `bounce/render/setlib/pokhara_ambience.py` (+ optional `pokhara_props.py`), `bounce/render/nepalikit.py`.

**Do:**
1. Use the unused Flow assets that already exist: posters `32/33/34` on walls + poles, `31_window_night.jpg`
   as lit window cards in the house row (emissive, slight flicker), `40_terraces.png` on far hills, `17` hills,
   `38/39` flowers at the ghat, `15` glint (already S5), `30` only if a bus fits the road (optional; skip if the
   road layout doesn't take it), `27_sign_guest.jpg` on the guesthouse, existing 23–26/28/29 on stalls.
2. Clutter with purpose (by zone, using the keep-clear rules):
   - ghat/jetty: mooring posts, rope coils, fishing baskets, nets, buoys, stacked planks, low stone steps, rocks,
     reeds;
   - street/house row: hanging cables/strung wires between poles, potted plants, shop crates/produce, hanging
     laundry (sway), bicycle/motorbike parked, wall drains, kerb stones, puddles (low-roughness patches);
   - tea stall: kettle, steel glasses, thermos row, bench, tarp, menu board, crates;
   - temple: prayer-wheel row, bells, offering tray, marigold garlands, chorten; lamp posts with warm glow.
3. PoI detail: balcony pots, tin-roof patch plates, satellite-ish but period-plausible dish, window boxes.
4. Density check: near/mid/far layers read at 540×960 (no noise soup); avoid intersecting geometry
   (z-fighting); respect camera lane clearances from sets.py.

**Gate:** 7-shot sheet before/after; no prop intersects any camera position across the 7 shots (spot-check each
frame range at the start/end key); frame time delta ≤ +15%; palette stays dusk-warm, lit windows/lamps read
against the sky.

**Flow:** optional Q9 45–49 only if a new-place sign is wanted here; not blocking.

---

### S7 — Propagate to all 11 Pokhara sets — ⏳ planned

**Files:** remaining `bounce/render/setlib/pokhara_{bench,city,lakeside,maidan,pagoda,rooftop,sarangkot,seti,stall,village}.py/.json`
(+ `pokhara_ambience.json`), shared helpers in sets.py/nepalikit.py/lifelib.py, grades/looks.

**Do:**
1. Switch Pokhara set JSONs' `look` to `dusk_real` (dusk sets: ambience, bench, city, lakeside, rooftop, sarangkot)
   or new `day_real` (day sets: maidan, pagoda, seti, stall, village) — `day_real` = copy of `day` + AgX/rt/sky
   keys, same recipe as `dusk_real`. Non-Pokhara sets (maze_exit, rooftop_sunset, school, etc.) keep old looks.
2. Each set: replace remaining flat `mat()` walls/roofs with `box_tex_mat`/nepalikit materials; reuse proplib v2
   props; add `lifelib` registrations (flags, water, trees, clouds, glint, steam); apply `cinematic_real` +
   `cine_real` to every clip that renders a Pokhara set (or via the set's own preview `make.py`).
3. Portrait plates: assess per set — sets with wide landscape cameras (village, sarangkot, city, pagoda) may
   stay on landscape plates 01/04/06; vertical hero sets (bench, lakeside, rooftop, maidan) switch to 41–44 with
   the frozen fallback. Q8 note in FLOW_QUEUE says bench/lakeside; verify visually per set instead of assuming.
4. Per-set verify: `SET=<name> python bounce/run.py bounce/scenes/settest.py --sheet-only --out /tmp/set_<name>`
   plus one clip preview where a clip already exists (e.g. bench_wait uses `pokhara_bench` — check its frames
   still look right with the new look; if the clip is voiced/older, leave its look on the old one via `--look`
   unless the user wants the whole town refreshed).
5. Smoke test one non-Pokhara clip/set still render identically on the old default path.

**Gate:** table of 11 sets with before/after thumbnails, all build + render; non-Pokhara spot-check unchanged;
no missing textures/errors in logs.

**Flow:** uses Q8 41–44 (all four); Q9 optional.

---

### S8 — Final 1080×1920, grade, docs — ⏳ planned

**Files:** `bounce/clips/pokhara_ambience/make.py` (final flags: `--look dusk_real --style cinematic_real`,
`grade_files(..., "cine_real")`), `bounce/tools/grade.py` (`"cine_real"` preset), docs:
`best-place-in-town/pokhara-25d/{FLOW_QUEUE.md,SETS.md,TOWN_PHASES.md,REF_LOOK_GAP_2026-12-24.md}`,
`bounce/STORY_PIPELINE.md` if a helper/CLI changes.

**Do:**
1. Add `"cine_real"` to `grade.py` (starting point: clarity 0.16–0.20, contrast 0.10–0.14, black 0.006,
   gamma 0.98, vibrance 0.22–0.30, slight warm-highlight/cool-shadow split if the module supports it; tune at
   preview res on stills then final). Keep `vivid` untouched.
2. Render `python bounce/clips/pokhara_ambience/make.py final --jobs 3` (1080×1920, 24 samples, quality final).
3. Verify the mp4: resolution 1080×1920, 24 fps, 12 s, 288 frames, audio present (`ffprobe`), all 7 shots present,
   play-through frame check on desktop via browser/video preview or `watch` skill; catch any EEVEE Next artefact
   (shadow acne, DOF edge, denoiser ghost) at full res.
4. Update docs: status logs in FLOW_QUEUE (Q8 done once generated), SETS.md (dusk_real/day_real, cinematic_real,
   box_tex_mat, lifelib, Camera.life), TOWN_PHASES (TP progress), REF_LOOK_GAP addendum noting which measured
   gaps are closed and with which proof frame.

**Gate:** final `out.mp4` plays at 1080×1920 with motion visible in every non-cut shot; final contact sheet in
`proofs/realism/final/`; docs diff reviewed; old presets untouched (grep shows no edits to `dusk`, `cinematic_warm`,
`vivid`). **User acceptance check on the final frames:** Bullet looks real, light is filmic, houses have material
depth, grass looks natural, lakeside ambience is alive, and no shot reads cluttered.

**Flow:** none.

---

## Execution protocol

1. Switch out of Plan mode to an executing agent, then follow this file stage by stage (load `executing-plans`).
2. At the start of each stage, load the stage's skills from the table; re-read the touched engine files before
   editing (line numbers in this plan drift).
3. One stage = one commit in `~/town-story-engine` (git repo). Commit message names the stage
   (`pokhara realism S1: dusk_real look + AgX/HDRI/EEVEE rt`). Keep proofs in the repo or the workspace
   `proofs/realism/<stage>/` (small JPEG sheets only; avoid large PNGs, OneDrive syncs the workspace).
4. Every claim in a gate is backed by a produced frame/sheet or a command output; if a gate fails, fix in-stage
   and re-render the gate proof before moving on.
5. Rendering gotchas: previews at 540×960 / 8 spp; single frames via `--frames N` for fast iteration; EEVEE Next
   rt is the main time cost — if previews get too slow, keep rt on for `samples >= 16` / quality final only and
   note it in the gate timing.
6. WSL/Windows shell: PowerShell here-strings piped to `wsl bash -s` leave a trailing `\r` on the last line (harmless
   "command not found" on the final line, but do not put trailing arguments after the heredoc); write helper scripts
   to `/tmp` from WSL for anything longer than a few lines.

## Review focus / risks

- **Render time:** AgX + raytracing + HDRI + richer materials/props can blow past preview budgets on this
  Ryzen 7 5700U / whatever GPU is available. Each stage gate records ms; if a stage exceeds its cap, trim far-field
  detail, reduce `ray_tracing_options.resolution_scale`, or gate rt behind `quality == "final"`.
- **AgX look names / EEVEE attrs drift:** always probe inside Blender first; never hardcode an enum string you have
  not seen in `bl_rna.properties[...].enum_items`.
- **Backdrop plate contrast vs compositor grade:** AgX and the existing display-space grade node group interact;
  guard against milky sky or crushed plate. Tune look keys, not shared nodes.
- **Path-keyed boats + lifelib bob conflict:** never keyframe both the same transform; parent the visual root
  under an empty and let lifelib drive the parent's roll/z, or path the empty and bob the child.
- **Parallel render determinism:** lifelib must be stateless per frame; drivers on `frame` are deterministic.
  Gate hashes a repeated frame.
- **Object count / material count:** hero parts duplication across 7 riders and 18 boats can balloon draw calls;
  share materials via a cache and note if a `detail` LOD is needed.
- **Q8 quality:** if Flow's portraits don't share peak placement, the composition pass in S4 works per-plate; if
  a plate fails the hue check, only that plate is regenerated.
- **Other clips:** bench_wait and other existing clips that use `pokhara_*` sets will pick up the new look when
  S7 flips the set JSONs — confirm that is wanted, otherwise flip via clip flags and leave those sets on `dusk`/`day`.
- **Not verified in Plan mode:** actual render timings, EEVEE Next raytracing attribute names on Blender 4.3.2,
  whether `01_peak_dusk.jpg` pixel hue matches the `dusk_real` targets (S1 step 2 samples it), and whether
  `nepalikit.materials` returns usable colours as-is or needs extension.

## Skipped / deferred (deliberate)

- No community skill installs (local skills cover everything; the find-skills scan turned up nothing worth adding).
- No audio/SFX additions, no captions, no voice.
- No retopology/LOD pipeline beyond an object-count note (these are EEVEE stills/clip renders, not a shipped game).
- No geometry-nodes system unless a stage gate shows Python scatter/sway is insufficient.
