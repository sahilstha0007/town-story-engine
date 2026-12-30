# S09 — Ground: road, promenade, ghat steps, paving, wet stone, puddles

Status: planned · Depends on: S01 (`65_stonepave`, `pebbles`), S03 (layout) · Commit: `pokhara realism S09: ground + ghat stonework`
Proofs: `proofs/realism/s09/` · Files: `bounce/render/setlib/pokhara_ambience.py`, `bounce/render/sets.py` (additive helper params only), optionally `bounce/render/setlib/pokhara_props.py` (paving/steps helpers for reuse in S15)

## Goal

Everything the camera stands on reads as real weathered ground: worn asphalt with patches and faded paint, paved promenade with stone flags and dirty joints, kerbs as individual stones, a proper ghat (stone steps descending into the lake, wet and mossy near the water), sandy/pebbly shore strip, a worn dirt path to the tea stall, and a couple of rain puddles reflecting the sky.

## Current state

`pokhara_ambience.py`: flat `plane()` quads — asphalt road (ROAD_Y0../Y1 = −3.8..3.4, `asphalt_mat`), concrete promenade/sidewalk (`concrete_mat` tint), road paint as thin boxes, kerbs as two long boxes, parapet as long box + 15 pillar boxes at y −8.85, sand strip `box_tex_mat(dirt)`, grass `tex_mat(grass)`. No ghat steps down to water in ambience (jetty only), no puddles.

## Do

1. **Shared helpers** (in `sets.py` additive, or `pokhara_props.py`):
   - `paver_field(...)`: grid of stone flags with per-stone tint/brightness jitter, tiny bevel/gap (or one mesh with shader joints via brick-texture-like S01 `65_stonepave`); optional scattered missing/rocked slabs for age.
   - `steps(...)`: stone steps from y_start to water, each step individual slab blocks with jittered width/depth, sunk slightly, moss/damp darkening near waterline (see §3), side cheek walls.
   - `puddle(...)`: slightly above-ground irregular flat disc (noise-displaced circle) with dark low-roughness water-like material reflecting sky (Principled roughness 0.03–0.06, dark teal-brown base, spec 0.6) + darker wet rim.
   - `kerb_run(...)`: segmented kerb stones with tiny gaps/chips.
2. **Ambience ground zones:**
   - **Road:** base `asphalt_mat` upgraded (or overlay): subtle patch strips (darker/lighter rectangles), cracks/wear via noise in roughness and colour, faded/broken paint (dashes shortened, thinner, lower contrast, a few worn-away), tyre-track darker bands along lanes, dust/dirt near edges.
   - **Promenade** (between parapet y≈−8.85 and road): paving slabs from S01 `65_stonepave` with tile ~2.5–3 studs, slight tint variation; parapet rebuilt as low stone wall with coping stones and individual pillar blocks (top of parapet under water-view shots must stay low enough not to block water from cameras).
   - **Ghat:** at the jetty head and one open stretch near x −2…+4, stone steps from promenade level down into the water (5–7 steps, each ~0.55 deep, 0.18 high, starting y ≈ −8.6 going to y ≈ −11.8 with the lowest 2 underwater); wet dark band + mossy hint on lowest steps and waterline; side walls.
   - **Shore strip:** sand/dirt→pebbles mix (`pebble` texture), darker wet edge line, a few rocks and half-buried stones near the ghat and jetty.
   - **Footpath/verge:** paved path (light stone) along the houses with a dirt path branching to the tea stall; worn edges where grass meets path (S07 handles the grass itself).
   - **Puddles:** 2 on the road (near lane edges) + 1 on the promenade near the ghat; subtle, not blobs.
   - **Kerb:** segmented kerb stones both sides of the road, slight height 0.14–0.16, chamfered look.
3. **Materials:** use S01 textures via `box_tex_mat` (stone/pave/sand/pebble) and `tex_mat` for ground planes; add roughness variation via noise in shader if `tex_mat` allows (additive optional param) — avoid shiny plastic concrete.
4. **Ghat/parapet collision sanity:** walkers/bikes must not clip through the parapet or fall into steps; keep ghat steps inside the gap in the parapet (S03/S12 walkers use them only if needed).
5. **Proofs:** crops of road + kerb/promenade (shot 4), ghat steps + jetty (shots 2/6), shore strip (shot 1/7), puddles (shot 4/1); A/B vs S03.

## Gate

- Crops show: varied paving/stone, segmented kerbs, faded road paint, wet/mossy ghat steps descending into the water, pebbly shore, readable puddles; no stretched texture (world-space tile scale consistent across zones), no z-fighting, no black gaps.
- Ghat doesn't obstruct the jetty/boat/temple composition in shots 2/6.
- Frame time delta ≤ **+5 %** vs S03; no texture-load errors.

## Risks

- Many paver/steps boxes → merge into one mesh per material (single object) or use texture-based joints.
- Poster-like flat ground can flicker if planes are near-coplanar → keep explicit z offsets (0.02–0.06 as today) and avoid overlapping surfaces.
- Puddles reflecting via EEVEE need roughness/ray-trace settings; if they read as flat grey discs, make them darker/subtler instead of brighter.
