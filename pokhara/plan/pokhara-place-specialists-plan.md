# Pokhara Place — Specialist Roster & Plan

Date: 2026-12-22
Status: PLAN ONLY. No scene changes, no story/video work until the place is approved.
Deliverable under review: `best-place-in-town/pokhara-layers/pokhara-place.blend` (full 3D only)

## 0. Rules (unchanged across all passes)

- Reference already given is the source of truth: `Mountain_reflected_in_lake_0d341a30.jpg`
  (dawn teal sky, gold-lit fishtail summit, white snow / black-dark rock, dark valleys).
  No new reference crops needed.
- **One specialist at a time.** That specialist reviews the *whole* scene in its domain,
  makes its fixes, renders proof stills, and stops. Next specialist starts only after user approval.
- **8-layer system = build discipline only** (`blender-8layer-video`: one file per layer,
  `set_state(layer, t)`, look after every layer). It does not limit which specialists can be used.
- Specialists are pulled from the full installed library (~95 folders in
  `C:\Users\gauta\.agents\skills\`) **as the defect requires** — see trigger column below.
- Proof set is identical every pass: dawn hero, dawn bench, dawn peakclose, aerial, night bench.
  Before/after compared against the reference photo, not just against the previous still.
- Checkpoint before each pass; `pokhara-place.blend` overwritten only after approval of that pass.
- Locked constraints: full 3D only (no 2.5D/photo plane); GLB anchors unchanged
  (peak `(-3630, 3210, 6760)`, lake centre `(-3000, -6500)`, bench `(-1900, -9050)`);
  mountain realism is shader-only locally (geometry subdivision OOM-kills WSL — do not retry locally);
  day/dawn (`POKHARA_DAWN=1`) / night (`POKHARA_NIGHT=1`) presets retained; sitter is placeholder only.

## 1. Core specialists for the place (expected to run, order decided by Phase 0 audit)

| Specialist | Does what in this scene | Owns (project files) | Trigger |
|---|---|---|---|
| `blender-director` | Phase 0 audit: whole scene vs reference, ranked defect list, locks shot list. Read-only, no fixes. | — (audit only) | Always first |
| `lookdev` | Realism balance across all domains; integrates each pass, compares stills to reference | `color.py`, `render.py` (direction) | Audit + after each major pass |
| `lighting` | Sky dome (teal zenith→gold horizon), sun disc/halo, moon, galaxy, mist via air layer, dawn/dusk/night presets | `light.py`, `air.py` | Sky/sun/mist/alpenglow defect |
| `materials` | Mountain snow/rock shader, lake water, terrain, building/prop materials | `mat.py`, `tex.py` | Flat/wrong surface colour or reflection |
| `texture-workflow` | Snowline blending, noise/texture scale, realistic surface detail density | `tex.py` | Snow edge blotchy, tiled or scale wrong |
| `realistic-style` | Guardrail criteria only: photoreal vs cartoon; muted realistic palette wins | — (gate criteria) | Every materials/lighting gate |
| `environment-artist` | Whole-geography coherence: peak siting, lake/shore, hills, ridge, island, terraces as one place | `terrain.py`, `build.py` (landscape) | Geography/scale/seam defect |
| `procedural-modeling` | Terraces, shoreline detail, ridge strip, scattered rocks built procedurally | `terrain.py`, `build.py` | Landscape element missing/flat |
| `geometry-nodes` | Scatter systems: forest, rocks, grass distribution reused across hills | `build.py` (scatter sections) | Scatter sparse, uniform or disc-like |
| `camera-cinematography` | Exact reference framing per view: peak position %, horizon height, sky/lake/foreground %, lens | `scene.py` (`VIEWS`) | Any framing mismatch |
| `vegetation-artist` | Framing trees, hillside forest, grass, flowers — placed for the locked cameras | `build.py` (vegetation) | Weak framing, bald hills, sparse grass |
| `scene-assembly` | Collections/structure sanity: anchors, hidden render-only objects, no stray geometry in frame | `scene.py`, `build.py` (structure) | Viewport clutter or misplaced elements |
| `blender-modeler` | Custom full-3D geometry fixes: bench, stall, shelter, path slabs (full-mode customs) | `build.py` (bench spot) | Bench-spot geometry wrong |
| `hard-surface` | Construction detail on bench/stall/shelter/Sarangkot tower | `build.py` (structures) | Structures read toy-like/flat |
| `archviz` | Lakeside hotels + south-shore houses: scale, roofs, realism | `build.py` (buildings) | Buildings wrong scale/style |
| `set-dressing` | Placement & density storytelling: hotels row, island temple, flags lines, paragliders as place elements | `build.py` (dressing) | Shore/bench spot empty or cluttered wrong |
| `prop-artist` | Small readable props: boats dressing, bench-area items, flag poles | `build.py` (props) | Prop missing/unreadable |
| `creature-artist` | Birds flock + ducks: silhouette, pose, placement as place life (not story action) | `build.py` (fauna) | Birds read wrong/absent |
| `vehicle-artist` | Rowboats on Phewa Lake: hull shape and placement | `build.py` (boats) | Boats wrong shape/position |
| `vfx-fx` | Sun halo/glow and layered mist enhancement, only if lighting pass leaves them weak | `light.py`, `air.py` | Glow/mist still flat after `lighting` |
| `compositing` | Final output grade: glare, saturation of dawn gold, no cartoon flattening | `render.py`, `color.py` | Grade off in proof stills |
| `rendering` | Proof-render reliability: samples, denoise, settings per view | `render.py`, `scene.py` (`render_settings`) | Noisy/slow/wrong proof stills |
| `qa-review` | Final ship/no-ship checklist per view vs reference; blockers loop back to the owning specialist | — (verdict only) | Last, before place approval |

## 2. Conditional specialists (run ONLY if their trigger appears in audit/proofs)

| Specialist | Does what | Owns | Trigger |
|---|---|---|---|
| `sculpting` | Reshape foreground hill only; GLB peak untouched | `terrain.py` | Foreground slope bars the bench/peakclose view |
| `hair-groom` | Grass blade card density/direction if grass reads bald | `build.py` (grass) | Grass still discs/sparse after `vegetation-artist` |
| `cloth-sim` | Prayer-flag cloth sag/pose for stills | `build.py` (flags) | Flags read as rigid boards |
| `uv-workflow` | Fix GLB UV banding if snow gradient breaks along seams | `tex.py` | Visible UV seam bands on mountain |
| `asset-optimization` | Scene weight: shared meshes, instance reuse, viewport/render speed | `scene.py`, `build.py` | Blender/render too slow to review |
| `meshy-3d` | Generate a missing element only if custom/Polyfork inadequate | `build.py` (that element) | Required element has no viable source |
| `biome-worlds` | Lake/mountain ecosystem coherence consult (one narrow question) | — (consult) | Landscape zones feel ecologically mixed-up |

## 3. Deferred to story/video phase (after place approval — do not run now)

| Specialist | Why deferred |
|---|---|
| `animation` | Bird flight, paraglider drift, flag wind, camera moves belong to video shots |
| `physics-sim` | Secondary motion (cloth/water) for video, not still approval |
| `rigging`, `character-artist` | Characters/story are locked until place approval |
| `blender-colab` | GPU render stage for final video |
| `export-pipeline`, `lod-pipeline`, `retopology`, `collision-proxy` | Delivery/game concerns; mountain subdivision locally OOMs — revisit only on GPU stage if ever needed |

## 4. Explicitly NOT used for this place

All style specialists that contradict the realistic reference — `cartoon-style`, `anime-style`,
`lowpoly-style`, `pixel-art-style`, `voxel-style`, `stylized-style`, `painterly-style`, horror/game-genre
style packs, etc. — and all non-Blender skills (web/backend/data). They stay in the library;
"use as needed" means the needed subset, not everything at once.

## 5. Execution loop (repeat until QA passes)

0. **Audit:** `blender-director` alone → ranked defect list with owning specialist per defect.
1. **Dispatch:** pick top defect → exactly one specialist from §1/§2 → full-domain review + fix
   in its owned files only → identical proof set → before/after vs reference → STOP for user gate.
2. **Gate questions are specific** (e.g. lighting: "does dawn sky/summit light match reference?";
   materials: "snowline/rock/water right?"). Rejected pass = rollback to checkpoint, same specialist redoes.
3. Default dependency order when audit ranks tie: lighting → materials/texture → environment/procedural →
   camera → vegetation/geometry-nodes → buildings/dressing/props → fauna/boats/flags → lookdev/compositing.
4. **Final:** `qa-review` ship/no-ship per view. Blockers loop back to owning specialist (one at a time).
5. Place approval by user → only then story/video phase unlocks (existing Ep1 prep stays paused).

## 6. Next action when switched out of Plan mode

Phase 0: run `blender-director` audit alone on current `pokhara-place.blend`, present ranked
defect→specialist list, stop before any fix.
