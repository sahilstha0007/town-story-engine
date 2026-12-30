# Pokhara Place — All-3D Layered Scene Plan (Analysis)

_Date: 22 December 2026 · Status: PLAN ONLY (no scene files changed by this document)_
_Project: `best-place-in-town/pokhara-layers/` · Engine: town-story-engine (video stage later)_

---

## 1. Decision summary

**Primary build: everything 3D (decided 22 Dec 2026).** The mountain is the
real GLB terrain (Machhapuchhre tile), background peaks are 3D ridges,
clouds are 3D puffs, sky is a gradient dome. Sun, moon, galaxy stars and
birds are 3D meshes in scene space (spheres, instanced octahedra, grouped
wing/body models) — no image planes, sprites, or photographic elements
render in the primary build. The user's realistic plateau photo
(`Mountain_reflected_in_lake_0d341a30.jpg`) is a **framing/snowline
reference only**; the existing `--mode hybrid` blend remains a legacy
comparison variant, not the deliverable.

**Two blends exist today**

| Blend | Mode | Engine | Use |
|---|---|---|---|
| `pokhara-place.blend` (59 MB) | Full 3D GLB | Cycles (local) | Source world: lake city, aerial, peakclose |
| `pokhara-25d.blend` (59 MB) | 2.5D hybrid | EEVEE | Recipe bench shot: photo peak behind 3D foreground |

**Gate:** no story, characters-as-rigs, voice, or video rendering until the
user approves the place in Blender, view by view.

## 2. Measured facts the plan is built on

| Fact | Value | Source |
|---|---|---|
| GLB tile | 1,406,198 polys (Terrain 500,298 / Buildings 809,980 / Water 83,968 / Roads 11,556 / Trails 396), 96.6 MB on disk | Blender import probe |
| Tile scale | ×100,000 horizontal, ×180,000 vertical → 20 km disc, peak 6,760 m | `plan.py` root scale |
| Real peak (max-Z vertex) | (−3630, +3210, 6760) local (−0.0363, +0.0321, 0.0376) | numpy vertex scan |
| Lake anchor | (−3000, −6500), r2400; height by raycast +15 m | `plan.py` (guess + measure) |
| Bench spot | (−1900, −9050), ground by raycast, yaw 20° facing lake/peak | `build.py` |
| Local Blender | WSL Debian 4.3.2 `/usr/bin/blender`; **no OIDN** in this build (denoise fails) | probe |
| EEVEE headless | llvmpipe software fallback (toy cube 540×960 = 7.99 s/frame) | probe |
| Cycles stills | 15–70 s/frame at 540×960 (scene-dependent); EEVEE hybrid 15–25 s | render logs |
| EEVEE engine id | `BLENDER_EEVEE_NEXT` on 4.2–4.5, `BLENDER_EEVEE` on 5.0+ — always resolve at runtime | 5.0 release notes |

## 3. Scale system

World unit = 1 m of the real tile. Set pieces are exaggerated ~×100
(miniature-set logic) so they read in wide shots: bench 190 m long, boats
150 m, hotels 170×170×300–460 m, trees 200–500 m. Every placement that must
touch terrain uses `ground_z(x,y)` raycasts against the GLB (from z=30,000
down) — never hard-coded heights. Fixed seed `Random(20261222)`: every
rebuild produces the identical place.

Coordinate convention: x east, y north, z up. Lake centre (−3000,−6500);
peak NW of lake; bench south shore facing NW; hotels on the east shore
(fronts west to the water); Pagoda SE hill (2600,−8800); Sarangkot NW ridge
(−6800, 900).

## 4. The 12 layers

One file per layer, built in order, each rendered and checked before the
next. `set_state(layer,t)` in `scene.py` exposes any state; material stages
(7–9, 11) are baked, so their stills come from `build_upto(n)` rebuilds.

### L1 — Terrain blockout · `plan.py`
- Import GLB grey (all meshes → `GREY_BLOCKOUT`), store `GROUND{}` heights.
- Masses: lake disc r2400, island disc r260 @ (−2800,−6100), 7 hotel
  cubes 180×180×400 stepping (−1150,−8200)→(−610,−4480), Pagoda mass
  (2600,−8800), Sarangkot mass (−6800,900), 3 backdrop cones.
- **Upgrade in this plan:** backdrop cones → jittered ridge meshes
  (10-sided rings, per-vertex radius jitter 0.85–1.15, apex offset) so no
  smooth pyramid silhouettes survive anywhere.
- **Check:** `layer1-hero` — grey lake/island/peak read; camera framing locked.
- **Risk:** lake centre is approximate vs the GLB’s real water polygon —
  verify disc edge against GLB Water mesh (hero left edge overhangs land).

### L2 — Terrain detail · NEW `terrain.py`
- South-shore knoll conformed to GLB around the bench, dirt path strip to
  the bench, stone slabs, north-shore ridge strip (dark green, hides the
  lake-disc seam), east-slope terrace bands.
- **Check:** bench view — path leads to bench; no disc-rim line anywhere.

### L3 — Water · NEW `water.py` (split from `rain.py`)
- Detailed lake disc r2400 over GLB Water + apron r5400 at −8 m (seam under
  photo foothills in hybrid; under ridge strip from L2 in all-3D).
- 5 Polyfork rowboats (`rowboat-c42d85`, 694 tris, ×50 → 150 m) on seeded
  spots, hulls at waterline +4 m. Custom hull boats remain full-3D fallback.
- **Check:** hero — boats sit *in* water with contact shadow, island reflection column.

### L4 — Architecture · NEW `buildings.py` (split from `build.py`)
- Tal Barahi island temple: base cyl r190 h52, shrine 150³, roofs 215²/150²,
  gold finial cone r26 h85.
- Hotels ×7: heights 300–460 m seeded, roofs 195², lit window bands west face.
- Peace Pagoda: base r150, dome 125×125×95, gold spire r20 h110.
- Sarangkot: tower r26 h180 + deck r85.
- Polyfork market stall (×77 → 230 m) as tea stall east of bench;
  Polyfork transit shelter (×50 → 200 m) as bus stop west of bench.
- **Check:** aerial — every building grounded via raycast; stall/shelter
  fronts face bench/lake (orientation still to verify in a wide render).

### L5 — Vegetation · NEW `veg.py`
- 130 slope pines (raycast heights, lake excluded, z<3300), far-shore
  treeline: Polyfork tall pines (350 tris, ×23 → ~210 m), jittered radius
  ±140 m, every 4th skipped, bases sunk −45 m at apron level.
- Grass: 240 blade clumps at bench (r50–650), flower dots (white/yellow/
  pale-blue/pink) every 4th. **Upgrade:** crossed tapered blade cards with
  upward normals instead of squashed cones; denser at bench legs.
- **Check:** bench crop — blades break the bench-leg bottom edge; no evenly
  spaced toy row on the far shore.

### L6 — Props + figure · NEW `props.py`
- Polyfork slatted bench (672 tris, ×105 → 190 m) at bench spot, yaw 20°.
- Sitter placeholder: torso 42×30×84, head ball, legs, hair cap — colours
  from new palette keys (L7). Real R6 rigs arrive only at the engine stage.
- Prayer flags: Pagoda spire → 2 anchors, 9 flags/string (52×5×36 m boxes,
  sag sin 90 m, 5 colours). Lamps along shore path.
- **Check:** bench view — sitter feet/legs grounded on seat, empty seat readable.

### L7 — Color · `color.py`
- Flat palette per part key (~35 keys: terrain, water, hotels ×3, boats ×5,
  paragliders ×6, flags ×5, pine, treeline dark, grassblade, cloud…).
- GLB assigned by object name; **Buildings hidden** (real-scale sticks in
  telephoto) — decision D2 below.
- **Remaining:** add `skin / shirt / pants / hair / dirt / sand` keys.

### L8 — Texture · `tex.py` (procedural only, 0 image textures)
- Terrain: elevation ramp in GLB-local Z (grass 0 → forest 0.009 → rock
  0.016–0.021 → snow 0.025–0.038), snowline jittered by noise ×0.004,
  slope-rock darkening (Normal-Z ramp 0.25→0.62), fine noise ×600, patch
  noise ×120 (fac 0.38 — tune down for south-shore yellow band).
- Brick bump (Fac→Bump, Generated coords — no colour stripes), wood grain
  (stretched noise, mapping 2/14/2), slate rows (noise 18), grass gradient
  shader (dark base → yellow-green tip, emission 0.06).
- **Check:** 100% crops — no vertical brick stripes, snow gullies stay dark rock.

### L9 — Materials · `mat.py`
- Per-key roughness/metallic/coat; water 0.08 + IOR 1.333; gold metallic 1.0;
  slate coat 0.25. Version-safe coat input (`Coat Weight` / `Clearcoat`).
- **Check:** L9 vs L8 same frame — wet sheen, metal spires visibly change.

### L10 — Light + sky · `light.py`
- Sky dome r70 km, emission gradient (dark base → orange horizon @50% →
  deep blue @72%+), all ray-visibilities off incl. shadow.
- Sun disc r1600 @ dir×55 km; Sun az −125° el 16° energy 4.8 warm
  `(1.0,0.58,0.28)`; sky-fill sun 0.3 blue; 3 lake glow points;
  window emission `(1.0,0.58,0.20)` ×2.6.
- AgX · Medium High Contrast, exposure 0.5.
- **All-3D:** no photo plane in the primary build (hybrid toggle only).
- **Check:** rim light on bench top/sitter; shadows cool blue-violet.

### L11 — Air + clouds · `air.py` + NEW `clouds.py`
- Mist pass start 6000 depth 24000 linear, scaled ×0.16 into haze
  `(0.62,0.48,0.45)`; Glare Fog Glow threshold 0.9 mix −0.7.
- 3D clouds: multi-ball puff clusters (matte white, slight emission),
  placed **off the peak axis** (left/right high) so 85 mm telephoto crops
  never clip a disc edge; previous puff set removed for exactly this reason.
- Smoke billboards (noise-alpha planes, 4D-noise W driven) — wire to hotel
  chimneys in full-3D only.
- **Check:** horizon seam soft; sky clean; no hard plane/dome edge in any view.

### L12 — Grade · NEW `grade.py`
- Compositor finish after mist+glare: vignette, saturation guard (snow
  stays white, not pink), final output transform lock.
- **Check:** hero/bench/peakclose at 1080×1920 — approved stills, then video gate opens.

## 5. Hybrid 2.5D variant (kept, secondary)

`scene.py --mode hybrid`: GLB hidden by prefix list; foreground hill disc
(10 rings × 36 segments, r1600) sampled from GLB heights so bench set sits
exactly; lake apron r5400; photo plane (H 42 km, W = H/aspect, centre
bench+(−3520,+15600), summit anchored z9400, yaw 12.7°, emission 1.15,
packed into blend); Polyfork elements replace custom bench/stall/shelter/
boats/pines; EEVEE SCREEN raytracing (TAA 32) reflects the backdrop in the
lake. Use only for the bench recipe shot; all establishing/aerial work uses
the full-3D blend.

## 6. Cameras (saved in both blends)

| View | Position → Target | Lens | Purpose |
|---|---|---|---|
| hero | (−1800,−10200,2600) → (−3400,1500,3400) | 28 mm | Postcard: lake reflection + peak |
| bench | bench+(320,−760,+170) → (−4700,3210,3800) | 35 mm | Recipe shot: sitter/bench → peak |
| peakclose | (−1400,−7600,1750) → (−4200,3210,5400) | 85 mm | Telephoto fishtail (user reference) |
| aerial | (9000,−12000,8000) → (−2500,−1500,1200) | 35 mm | Whole-tile context |
| lakeside | (−1800,−6800,1850) → island | 35 mm | **Deprecated** (inside hotel zone) — fix or drop |

## 7. Element inventory

**Polyfork free GLBs** (`elements/`, no key needed; optional `POLYFORK_KEY`
only for HD/owned — not present in `keys.env`, not required):
slatted-park-bench 672 tris · park-bench 860 (spare) · rowboat 694 ·
market-stall 1198 · tall-pine 350 · transit-shelter 142.
**User GLB:** Machhapuchhre tile (above). **User photo:** backdrop reference
(above). **Built-in:** everything in L4–L6 lists.

## 8. Verification & gates

- Per layer: render its check still (540×960 preview), inspect full-size +
  100% crops where noted; fix in that layer’s file only.
- Timing probe before any long render: 3 frames × layers, extrapolate
  (measured: previews 5–25 s, 64-sample finals 60–70 s Cycles / ~15 s EEVEE hybrid).
- User gate in Blender (Numpad 0 per camera; select `Camera.*` → Set Active
  Camera): no floating objects, no visible plane/disc edges, bench frame
  matches reference composition, peakclose matches the golden fishtail.
- Blend hygiene: agent Blender is 4.3.2 — user must treat blends as
  read-only viewers; all edits happen in `.py` source, blends regenerated.

## 9. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Lake centre guessed from water centroid | Disc overlaps land on west edge | Recompute from Water-mesh polygon centroid in south cluster (L1 task) |
| GLB Buildings hidden | Aerial loses city texture | Decision D2; darkened restore is a one-line change |
| EEVEE llvmpipe locally | Hybrid previews slow (15–25 s, acceptable); video frames expensive | Stills local; video renders on GPU (Colab/Actions) at its stage |
| No OIDN in WSL Blender | Grain in Cycles stills | Higher samples + adaptive; final video denoises on GPU |
| Backdrop plane in full blend | Visible sky seam if user orbits oddly | All-3D primary build removes it; hybrid keeps it intentional |
| 59 MB blends, /mnt/c sync | Slow saves, OneDrive churn | Keep blends in project folder, regenerate not hand-edit |

## 10. Open decisions

- **D1 — Photo backdrop:** RESOLVED — fully removed from primary build
  (everything 3D, per user 22 Dec 2026); hybrid blend kept only as legacy.
- **D2 — GLB Buildings:** hidden forever, or restored darkened for aerial?
- **D3 — Grass:** crossed blade cards (better close-up, more objects) vs
  squashed cones (current, faster)?

## 11. Execution order (after approval to build)

L1 fixes → L2 → L3 → L4 → L5 → L6 → L7 palette additions → L8 tuning →
L9 → L10 (backdrop out) → L11 clouds → L12 grade → 1080×1920 finals set →
user Blender review gate → only then engine set / story / characters /
ElevenLabs voice / video (2×75 s episodes, per earlier choices).

## 12. Required scene elements (user list, 22 Dec 2026)

Every element the user named must be visibly present and checkable in a still.
“Frames” is read two ways — both are planned: **framing** (foreground trees/
rocks at left/right frame edges, recipe step 4) and the **camera views** in §6.

| Element | Layer(s) | Build spec (all-3D) | Acceptance still |
|---|---|---|---|
| **Frames / framing** | L5, L11 | Dark pine + rock clusters at left/right edges of bench & hero frames (foreground silhouettes, recipe step 4); no edge may show sky-dome seam | Bench frame: dark framing left+right, open centre to peak |
| **Mountains** | L1, L8 | GLB Machhapuchhre (hero) + 3 jittered-ridge backdrop peaks (snow shader by Generated-Z, rock/snow stops as L8); snowline tuned 0.022–0.025 vs reference photo | Peakclose: twin summit, golden faces, blue-violet gullies, sky above summit |
| **Lakes** | L1, L3, L7 | Phewa disc r2400 + apron r5400 + GLB Water; island temple in water; ripple bump animated (L7); far-shore seam hidden by L2 ridge strip/mist | Hero: reflection column under peak/island, boats in water |
| **Houses** | L4 (+D2) | 7 lakeside hotels (lit west windows), tea stall, bus shelter, Pagoda/Sarangkot; optional south-shore house row near bench (2–3 small houses, slate roofs) so bench foreground has village context; GLB Buildings per D2 | Aerial + hero right edge: houses grounded, windows lit at dusk |
| **Trees** | L5 | 130 slope pines (full-3D), far-shore Polyfork tall pines (jittered, sunk at shore), broadleaf clusters, framing trees (above); all raycast-grounded in full mode, apron-level in hybrid | Hero/bench: treeline reads as forest band, no floating/toy row |
| **Grass** | L5, L8 | 240 blade clumps at bench + south-shore foreground band; gradient dark base (#14200a) → yellow-green tip, emission 0.06 (L8 `_grass_blade`); upgrade path: crossed cards with up-normals (D3) | Bench crop: blades break bench-leg bottom edge, tips glow in shadow |
| **Flowers** | L5 | Wildflower dots/clusters white/yellow/pale-blue/pink among grass (r5 balls → small 5-petal crosses at close range if D3 cards adopted); denser along path to bench | Bench crop: flower colours readable, none floating |
| **Birds** | L6 (new `birds.py` or in L5) | All 3D meshes: 9-bird V flock (body cone + 2 wing boxes each, dark silhouette, grouped under one pivot empty for later flight paths), crossing between lake and peak at z≈5000–6500; 3 ducks on water near island (body ball + head + beak). Static in place stage | Hero/bench: flock silhouetted against sky/snow, ducks on water near island |
| **Sun** | L10 | Visible sun **3D sphere mesh** (r1600 emissive) low **in-frame left** for bench/hero (WNW, el ~14°) *for the picture*, while the lighting Sun stays SW az −125° el 16° energy 4.8 for rim light — sphere is visual only (`visible_shadow/diffuse` off). Golden-hour check: disc near peak shoulder, halo via Glare | Bench: sun glow at left edge, rim on bench/sitter matches direction |
| **Full moon** | L10 night preset | Moon **3D sphere mesh** (r900, pale #e8ecf5, crater noise bump) opposite the sun (NE sky), + moonlight mode toggle: dim blue sun 0.6, world violet 0.15, windows/lamps up, exposure −0.5. Day/dusk modes hide moon (`hide_render`) | Night still (bench view): full moon crisp above peak shoulder, lake moon-glitter path |
| **Galaxy** | L11 (new `stars.py`, night only) | Star field **3D geometry**: ~700 instanced octahedra on dome r65 km (size by magnitude), Milky-Way band: extra ~500 stars along a tilted great-circle band (normal ≈ az 40°/el 55°) with dust-lane gap; emissive white-blue, 40–140 m at dome distance. Hidden in day/dusk modes | Night still: band arcs over Machhapuchhre, denser core, no visible dome edge |

**Mode presets (L10/L11):** `dawn` (current dusk-gold), `day`, `night`
(moon + galaxy + lamps). Place approval requires one still per element above
in its home preset: sun/moon/galaxy in `bench` view (day→night), birds in
`hero`, houses in `aerial`, grass/flowers in `bench` crop.

**Execution-order amendment:** birds, sun-in-frame disc, moon and galaxy are
added with L10/L11 (not earlier), framing trees with L5, south-shore houses
with L4. Nothing in §12 needs new technology — all are primitives, existing
shaders, or single-mesh star/bird geometry in the current code style.

## 13. Blender Skills pack install plan (arjun988/blender-skills v1.3.0)

Source inspected 22 Dec 2026: https://blender-skills.vercel.app/skills/ —
95 skills, 175+ refs, MIT, GitHub `arjun988/blender-skills`. Official install
is clone + copy `.claude/skills/` into the agent's skills path, restart
client, optional Blender MCP (uv + addon.py, user GUI step).

**OpenCode adaptation (this machine):** skills live in
`C:\Users\gauta\.agents\skills\` (canonical local location). Install steps
for build mode:

1. `git clone https://github.com/arjun988/blender-skills.git` to
   `C:\Users\gauta\AppData\Local\Temp\opencode\blender-skills-src`.
2. Collision check: diff skill folder names against existing
   `~/.agents/skills/` (expected collisions: none obvious — generic names
   like `materials`, `lighting`, `rendering`, `animation`, `rigging` to
   confirm); back up any overwritten folder first.
3. **Full pack install (decided 22 Dec 2026: “use these all for the best
   workflow”)**: copy all 95 skill folders. Accept the standing context cost
   (~9–10k words of skill descriptions) in exchange for instant routing to
   every specialist (genre/style/mood packs included). Collision rule: if a
   name already exists in `~/.agents/skills/`, back the old folder up to
   `skills-backup-2026-12-22/` before overwriting, never merge blindly.
4. Validate every copied folder with `skill-creation-guide/scripts/quick_validate.py`
   (fix frontmatter if the pack's format differs); spot-check triggers
   (“use blender-director to plan…”, “vegetation-artist for grass”) after restart.
5. Keep the pack's `references/` subfolders intact (subtype docs load on demand
   per skill — that is the pack's progressive-disclosure design).
6. Blender MCP (optional, user GUI step): install uv, BlenderMCP addon.py in
   native Blender, enable + connect. Without it the skills still work as
   instructions driving headless `bpy` scripts (our current workflow).

**Status:** inspected and planned only — installation itself waits for build
mode (plan mode does not modify `~/.agents/skills/`).

## 14. Per-scene production plans (place first, story after)

Each scene = one camera view + its own skill routing (all 95 available;
`blender-director` briefs every scene, specialists execute, `qa-review`
gates). Build order is the order below; each scene must pass its check
still(s) before the next scene starts. Layers refer to §4.

### Scene A — Hero postcard (lake → Machhapuchhre)
- **Skills:** blender-director → environment-artist → vegetation-artist →
  materials → lighting → camera-cinematography → rendering → compositing →
  qa-review.
- **Layers:** L1 terrain/lake anchors, L2 shore+path, L3 water+boats,
  L5 far-shore treeline, L8 snow shader, L10 sky/sun, L11 mist/glare.
- **Tasks:** lake centre verified vs GLB Water centroid; far-shore ridge
  strip hides disc seam; boats sit in waterline; hotels read at right edge.
- **Accept:** 28 mm frame — foreground bottom third (hill/grass), lake
  reflection column under island, fishtail summit + sky above, no edges.

### Scene B — Bench story spot (the reference shot)
- **Skills:** blender-director → prop-artist (bench/stall/shelter) →
  vegetation-artist (grass cards/flowers) → character-artist (sitter
  proportions only; rigs later) → lighting (rim) → camera-cinematography
  (35 mm low) → lookdev → qa-review.
- **Layers:** L2 knoll+path, L5 grass/flowers/framing trees, L6 bench+
  sitter+stall/shelter+flags, L8 wood grain, L10 rim sun, L11 mist.
- **Tasks:** stall/shelter yaw verified in frame; grass replaced by crossed
  blade cards denser at bench legs; sitter palette (skin/shirt/pants/hair);
  framing trees left+right edges.
- **Accept:** bench lower-third left, sitter silhouette on seat, blades
  break bench legs, peak towering behind with sun glow left edge.

### Scene C — Peak close-up (user's golden fishtail reference)
- **Skills:** blender-director → environment-artist → procedural-modeling
  (ridge detail) → materials (snow/rock PBR) → lighting (alpenglow) →
  camera-cinematography (85 mm compression) → rendering → qa-review.
- **Layers:** L1 ridges, L8 snowline/slope shader, L10 sun angle matched to
  reference (lit left face, blue shadow gullies), L11 clean sky.
- **Tasks:** snowline test 0.022 vs 0.025 at 100% crops; foreground slope
  dressed (rocks/scrub) so telephoto bottom isn't bare.
- **Accept:** twin summit fills frame, sky above, golden/blue contrast
  matches reference photo lighting direction.

### Scene D — Lakeside town strip
- **Skills:** blender-director → environment-artist → set-dressing →
  prop-artist → materials (brick/wood) → lighting (dusk lamps/windows) →
  scene-assembly → qa-review.
- **Layers:** L4 hotels/stall/shelter, L5 shore trees, L8 brick/wood,
  L10 window/lamp emission.
- **Tasks:** hotel window bands on south faces too (hero right edge);
  stall front orientation; lamp glow points at real lamp heads.
- **Accept:** aerial/hero-right-edge: grounded buildings, lit windows at
  dusk, no floating slabs.

### Scene E — Aerial context
- **Skills:** blender-director → scene-assembly → asset-optimization →
  camera-cinematography → rendering → qa-review.
- **Layers:** all (context proof). Tasks: tile rim out of frame or fogged;
  D2 Buildings decision applied consistently.
- **Accept:** whole place reads in one frame, no disc edge, no sticks.

### Scene F — Night: full moon + galaxy (preset, not a new place)
- **Skills:** blender-director → lighting → compositing → lookdev → qa-review.
- **Layers:** L10 moon sphere + moonlight preset, L11 star/galaxy mesh,
  lamps/windows up, lake moon-glitter via L7 ripple bump.
- **Accept:** bench night still — full moon above peak shoulder, Milky-Way
  band arcs over summit, bench lamp warm against cool shadows.

**Scene order:** A → B → C → D → E → F (F any time after B; it reuses B's
camera). Each scene ends with the user reviewing stills in Blender
(Numpad 0 / camera list) and listing fixes per scene before we move on.

## 15. Story phase (only after place approval)

1. **Concept pick (researched):** meaningful waiting/migration arc —
   Ep1 (75 s): town empties at dusk, one boy stays on the bench waiting for
   family working abroad; planted object (letter) + cliffhanger.
   Ep2 (75 s): return by bus, reunion on the same bench at sunset,
   callback to Ep1 first line.
2. **Engine prep:** Pokhara set in town-story-engine `setlib` (bench hill +
   lake + backdrop/terrain per approved mode), 2 new unique characters
   (`new_character.py`), Polyfork elements already fetched in §13 inventory.
3. **Script + voice:** Ep1 script.txt → `scriptcheck --seconds 75` →
   ElevenLabs voice (key verified, stored in engine `keys.env`) → word timings.
4. **Stage + check:** plan.json beats per STORY_PIPELINE (hook in first
   second, place named in every line, cut/camera ≤3 s), `check` clean.
5. **Render:** preview 540×960 → contact sheets reviewed → final 1080×1920
   (local preview, GPU/Actions final), captions + grade in post.

## 16. Engineering detail: scale, distances, physics, textures

### 16.1 Forced-perspective scale ladder (intentional, documented)

Foreground is built ~×100, midground ~×50, background ~×10–30 — this is
deliberate forced perspective so every story element reads at tile scale.
It is consistent within each depth band; do not “correct” an element
without checking its band.

| Element | Real size | Scene size | Factor |
|---|---|---|---|
| Slatted bench (Polyfork) | 1.8 m | 190 m | ×106 |
| Sitter (placeholder) | ~1.7 m seated ~2 m | ~175 m | ~×95 |
| Tea stall (Polyfork market stall) | 3.0 m | 230 m | ×77 |
| Grass blade clump | 0.35 m | 34 m | ×97 |
| Flower dot | 0.05 m | 10 m ⌀ | ×100 |
| Rowboat (Polyfork) | 3.0 m | 150 m | ×50 |
| Bus shelter (Polyfork) | 4.0 m | 200 m | ×50 |
| Tall pine (Polyfork) | 9 m | 210–340 m | ×23–38 |
| Hotels | ~17 m wide, 12 m/floor | 170 m wide, 65 m/floor | ×10 / ×20 |
| Island temple | ~12 m | 215 m roof | ×18 |
| Sun disc | 0.53° angular | r1600 @ 55 km = 1.7° | ×3.2 (visibility) |
| Moon | 0.52° angular | r900 @ ~60 km = 0.86° | ×1.65 (visibility) |

### 16.2 Camera distances & coverage (computed from scene coordinates)

Vertical FOV uses 24 mm sensor height (Blender AUTO fit, portrait):
28 mm → 46.4°, 35 mm → 37.9°, 85 mm → 16.1°. Horizontal ≈ vertical × 0.5625.

| View | To bench | To lake centre | To peak summit | Coverage at peak (vertical) |
|---|---|---|---|---|
| hero (28 mm) | 1.7 km | 4.1 km | 14.2 km | 12.1 km — lake foreground to sky in one frame |
| bench (35 mm) | 0.84 km | 3.6 km | 14.2 km | Bench (190 m) fills ~58% of frame width (326 m coverage) |
| peakclose (85 mm) | — | — | 12.1 km | 3.4 km — upper massif fills frame height (matches renders) |
| aerial (35 mm) | — | — | 17.1 km to target | Whole tile context |

Backdrop (hybrid): centre (−5420, +6550) is ~17 km from the bench camera;
plane 42 km tall × ~24 km wide (by image aspect) keeps every edge outside
the 28–85 mm frames from the SE camera cluster that shares the NW axis.

### 16.3 Physics per system

- **Sun light:** directional — irradiance is distance-independent
  (energy 4.8 ≈ 4.8 W/m² in Cycles units). Sun angle 1.5° gives penumbra
  ≈ 367 m at the peak (14 km) = 3.7 m real-equivalent: soft mountain
  shadow edges, physically consistent at miniature scale.
- **Point lights:** inverse-square. Tile watts ÷ 10,000 = real-equivalent
  watts at ×100 scale. Current lake glows (900k/500k/400k tile W ≈
  90/50/40 W real at ~27 m) are subtle by design; street lamps at 14 tile W
  are negligible (≈1.4 mW real) — planned correction: lamp heads 3,000–6,000
  tile W (0.3–0.6 W real-equivalent formal value, visible pool at bench scale)
  once lamp posts are placed in the bench view.
- **Water:** flat disc; appearance from bump only. Noise 4D `W` driven by
  `frame/60` (pattern evolves/drifts in place, no sliding); bump strength
  0.06. IOR 1.333 → 2% reflectance at normal incidence, ~100% at grazing —
  mirror behaviour at bench angles comes from Fresnel, not geometry waves.
  Optional L3 upgrade: static vertex waves (amp 2 m, λ 80 m) — only if
  close water crops demand silhouette motion (video stage).
- **Grass/flowers:** static pose in place stage (seeded lean ±7°, yaw
  random). Video stage: tip sway ±8% of blade height at 0.5–1 Hz via
  instance rotation driver; flower heads rigid.
- **Birds:** rigid flock group (pivot at centroid). Place stage: static
  V-formation, bank 10°. Video stage: wing boxes rotate ±25° at 2–3 Hz,
  flock translates along a slow NW→SE path; ducks bob ±1.5 m (×100 ⇒ ±1.5 cm real).
- **Flags:** static sag boxes now (sag = sin curve, 90 m over ~1.3 km span
  at Pagoda scale). Optional cloth sim only for a bench-close flag line:
  8×3-segment plane, top edge pinned, wind 3 m/s real-equivalent — bake
  cost small, decision at Scene B gate.
- **Depth of field:** at km focus distances f/5.6 is effectively infinite
  (all current renders confirm). Miniature look needs *simulated* blur:
  bench view f/2.8 (bench sharp, peak slightly soft), hero/aerial f/11,
  peakclose f/8 — or compositor Defocus using the depth pass (L12 option).
  Motion blur off for stills; video stage shutter 180°.

### 16.4 Texture plan (per material)

| Material | Coordinates | Feature size (scene / real-equiv.) | Nodes |
|---|---|---|---|
| Terrain (GLB) | Object, local ±0.1 | noise ×600 → ~33 m / 0.33 m detail; patches ×120 → 1.7 km / 17 m | elevation ramp + jitter + slope-rock + patch (L8) |
| Snow/rock | Object Z raw 0–0.038 | snowline bands ~500 m / 5 m | ramp stops §4-L8, slope multiply |
| Brick (hotels/stone) | Generated 0–1 per object | scale 9 → ~18 bricks per 170 m wall = 9.4 m / 9 cm ✓ real brick course | Brick Fac→Bump 0.7, colour multiply 0.22 |
| Wood (bench/stall) | Generated, stretched 2/14/2 | grain streaks ~1/14 object width | Noise→colour ×0.4 + bump 0.4 |
| Slate roofs | Generated | noise 18 → rows ~5 m / 5 cm | ramp multiply 0.5 |
| Grass blades | Generated Z 0–1 | gradient over 34 m blade (§16.1 ×97) | ramp + emission 0.06 |
| Water | Generated (disc) | noise 7 → features ~690 m / 7 m ripple patches | 4D noise → bump 0.06, W driver |
| Backdrop photo (hybrid only) | UV | native image rescaled to 24 km — soft at 100% crops by design (distance) | Emission 1.15, sRGB |

Texel rule: procedural features are authored in **real-equivalent metres**
(feature ×0.01) so close crops match Bloxxu-clean surfaces without visible
tiling; Generated-coord materials (brick/wood) scale with each object, so
their real-equivalent size depends on the object’s band factor (§16.1) —
check at 100% crop per scene gate.

### 16.5 Render budgets (measured)

Previews 540×960: Cycles 5–25 s, EEVEE hybrid 15–25 s (llvmpipe).
Finals 1080×1920: Cycles ~4× preview pixels ≈ 4–5 min/frame locally —
hence GPU/Actions for the video stage; place stills stay local at 64 samples.

## 17. Per-layer deep plan (skill-informed, 22 Dec 2026)

Skills loaded for this plan: `blender-8layer-video` (gates, probes, engine-id
resolution, local-machine reality) and `blender-colab` (GPU finals path).
Pack routing below names blender-skills specialists to use **after** the §13
install; until then the same steps run under the two loaded skills.

**Standing rules every layer (8-layer skill):** one file per layer, never edit
an earlier layer while adding a later one; render the *same frame* at N−1 and
N and compare at phone size — if the change isn't obvious, strengthen it;
seeded randomness only (`Random(20261222)`); save a `.blend` milestone per
approved layer; probe-time 3 frames before any long render; actually look at
every still. **Colab rule:** local = authoring + previews; finals/animation =
Cycles CUDA on T4 (16–48 samples + OIDN denoise; hero still 128), uploaded
packed blend, rendered in <30 min chunks (free runtimes get reclaimed),
never EEVEE headless on the VM (llvmpipe trap).

### L1 Terrain blockout — `plan.py`
- **Pack route:** blender-director → blender-modeler (blockout/collections).
- **Steps:** import GLB grey → scale root → raycast lake height → masses
  (lake/island/hotels/Pagoda/Sarangkot) → backdrop ridges as jittered meshes.
- **Params:** §16.1–16.2 anchors; collections `L1`; grey roughness 1.0.
- **Check:** `layer1-hero` grey still — shape reads, framing locked.
- **Risks:** lake-centre guess (verify vs Water centroid); tile rim in aerial.
- **Milestone:** `pokhara-place.blend` @L1. **Time:** build ~10 s.

### L2 Terrain detail — NEW `terrain.py`
- **Pack route:** environment-artist → procedural-modeling.
- **Steps:** sample GLB heights on bench knoll grid → dirt path (flattened
  strip, sand/dirt palette) → stone slabs → north-shore ridge strip (dark
  green jittered cones row at apron edge) → terrace bands east slope.
- **Check:** bench view — path leads to bench; hero — no disc-rim line.
- **Milestone:** blend @L2. **Time:** ~20 s build (raycast grid).

### L3 Water — NEW `water.py`
- **Pack route:** environment-artist → materials (water) → rendering (passes).
- **Steps:** detailed disc + apron → Polyfork rowboats ×5 (seeded spots,
  hulls at waterline) → island base in waterline → (video stage) boat drift.
- **Check:** hero — boats sit *in* water, island reflection column present.
- **Risks:** boat yaw vs hull axis (GLB length = local Y, verified by bbox).

### L4 Architecture — NEW `buildings.py`
- **Pack route:** environment-artist → prop-artist → set-dressing.
- **Steps:** island temple → hotels (window bands W **and** S faces) →
  Pagoda → Sarangkot → Polyfork stall/shelter with verified yaw (fronts to
  bench/lake) → lamp posts at shore path.
- **Check:** aerial + hero right edge — grounded, lit windows, stall front reads.

### L5 Vegetation — NEW `veg.py`
- **Pack route:** vegetation-artist → geometry-nodes (scatter) → lookdev.
- **Steps:** 130 slope pines (full-3D) → far-shore Polyfork pines (jitter,
  sunk bases) → grass blade cards (3 crossed tapered planes/clump, gradient
  shader L8, up-normals) 240+ at bench → flower clusters (5-petal crosses,
  white/yellow/pale-blue/pink) → framing trees at bench/hero edges.
- **Check:** bench 100% crop — blades break bench legs, flowers readable,
  no floating cones.

### L6 Props + figure — NEW `props.py`
- **Pack route:** prop-artist → character-artist (proportions only).
- **Steps:** Polyfork slatted bench (×105, yaw 20°) → sitter rebuild
  (skin/shirt/pants/hair palette, seated pose, feet on ground plane) →
  prayer flags (Pagoda→anchors) → lamp heads at posts.
- **Check:** bench view — sitter grounded on seat, empty seat readable,
  wood roughness 0.7 matte (no plastic gloss).

### L7 Color — `color.py`
- **Pack route:** materials (palette lock) → stylized-style *or*
  realistic-style (pick realistic per user direction; Bloxxu saturation is a
  grade decision at L12, not base colours).
- **Steps:** extend palette (skin/shirt/pants/hair/dirt/sand), assign GLB by
  name, Buildings decision D2 applied here and nowhere else.
- **Check:** L7 vs L6 same frame — palette reads, still matte.

### L8 Texture — `tex.py`
- **Pack route:** texture-workflow → materials.
- **Steps:** terrain shader (snowline test 0.022 vs 0.025, patch fac 0.38→0.25
  if shore band too yellow) → brick bump → wood grain → slate rows → grass
  gradient. All Generated/Object coords per §16.4 texel table; 0 image
  textures (all-3D primary).
- **Check:** 100% crops ×4 (skill Prompt 3): peak snow/rock, hotel brick,
  bench wood, grass tips. No stripes, no colour cells.

### L9 Materials — `mat.py`
- **Pack route:** lookdev → materials (PBR validation).
- **Steps:** §16 table values; water IOR 1.333; gold metallic; coat fallbacks
  by Blender version. Lamp energies corrected per §16.3 (3,000–6,000 tile W).
- **Check:** L9 vs L8 — sheen/metal change obvious at phone size.

### L10 Light + sky — `light.py`
- **Pack route:** lighting → camera-cinematography.
- **Steps:** dome gradient → sun disc (visual, in-frame left) + lighting sun
  (SW rim) → sky fill → window/lamp emission → AgX Medium High Contrast.
  Night preset: moon sphere + dim blue sun (Scene F).
- **Check:** bench — rim on bench top/sitter, sun glow left edge, cool shadows.

### L11 Air + atmosphere — `air.py` + NEW `clouds.py` / `stars.py`
- **Pack route:** lighting (volumetrics) → vfx-fx (smoke) → compositing.
- **Steps:** mist pass + haze mix → Glare Fog Glow → 3D cloud puffs placed
  off-axis → stars/galaxy mesh (night) → smoke billboards (full-3D chimneys).
- **Check:** hero/bench — soft horizon, no blocky volumes, no blown snow.

### L12 Grade + delivery — NEW `grade.py` + `render.py`
- **Pack route:** rendering → compositing → qa-review → asset-optimization.
- **Steps:** vignette/saturation guard → depth pass (Raw/EXR branch by
  version) → timing probe (3 frames/layer, Colab chunk plan if >30 min) →
  finals 1080×1920 (Cycles local stills; Colab T4 for any animation) →
  encode CRF 17–19, `yuv420p`, `+faststart`, archive frames+blend+`.py`.
- **Check:** §14 scene acceptance stills pass user review in Blender.

**Colab execution notes (from blender-colab skill):** pack blend before
upload; `colab4` (IPv4-forced) for every command; recreate session on TLS
failures; keep renders <30 min per chunk and poll frame count; download,
encode on VM with ffmpeg, `colab4 stop` when done. EEVEE stays local-only
for hybrid previews (llvmpipe) — never the finals path on the VM.
