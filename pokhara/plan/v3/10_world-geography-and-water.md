# 10 — World: Geography, Water, Terrain, Vegetation

**Goal:** Make the first five seconds of the film read as a real lake basin, not a plane on a slab: believable Phewa Tal color/depth, organic shoreline, grounded headlands, rock/snow Himalaya, and forest mass.

**Owner:** World Builder (primary). **Reviewers:** Independent World & Materials; Reference Scout image check.
**Skills:** `astra-detail`, `blender-modeler`, `blender-geometry-nodes`, `blender-scene-setup`, `blender-pbr-materials`, `lookdev`. `blender-8layer-video` if rebuilding in layers.
**Depends on:** Gate 0 truth + R1/R2 research. **Blocks:** 13 look, 14 film, 15 viewer export.

## Files (write)

- `bounce/render/townplan.py` — layout source of truth (shoreline, lake polygon, island/headland placement).
- `bounce/render/setlib/pokhara_town.py` — town/lake set assembly.
- `bounce/render/setlib/himalaya.py`, `himalaya_hills.py` — peaks/ranges.
- New `bounce/render/setlib/pokhara_basin.py` only if basin/headland/shore geometry needs its own module.
- `bounce/render/setlib/proplib.py` only for flora helpers, coordinated with Culture owner.
- `tests/test_townplan.py`, `tests/test_pokhara_town_cam.py`, `tests/test_himalaya.py` as needed.

Do not touch: `nepalikit.py`, `pokhara_props.py`, story/camera timing, viewer source, audio.

## Current gaps (verify at Gate 0 before editing)

- Lake reads as flat tan/beige rectangle from overlook and drone; hard straight seam at town/platform edge.
- Headlands/Rani Ban read as thin floating plates with visible underside.
- Supporting snow peak is a smooth clay dome; main peak has detail; far ranges look like vertical slabs.
- Forest is sparse lollipop trees; little canopy mass, understory, or shoreline vegetation.
- T29–T35 items (Barahi framing, shoreline/coves, Pame, Damside, Rani Ban, Shanti Stupa, 84 s flat lake) are listed in old plan.

## Tasks and gates

### W1 — Basin + shoreline geometry
Repaint the lake basin so the shore has bays, a beach/wet edge, and a gentle bank instead of a vertical slab. Ground headlands as volumes that continue under the waterline. Keep the lake rectangle/size already set by commit `43dbf7f` unless layout tests require a deliberate change.

**Gate W1:** one eye-level ghat still + one high overlook + one drone-equivalent view; no straight water/land seam; no floating underside; `tests.test_townplan` passes. Record shoreline vertex count and extent.

### W2 — Mountains
Give the supporting snow peak the same rock/snow structure as the main peak; add ridgelines, snowline breakup, and depth haze between ranges. Keep all-3D (no photo plates/cards).

**Gate W2:** 100% crops of snowline/rock on each named peak; no smooth untextured dome; ridge silhouettes varied; compare side-by-side with old storyboard still. `tests/test_himalaya.py` passes.

### W3 — Forest and vegetation mass
Increase canopy mass on hills and around Rani Ban/shore; add understory/ground cover where it shows in frame. Stay within triangle/object budgets confirmed by R2; prefer instancing/geometry nodes over hand-placed unique trees.

**Gate W3:** same three views as W1; hills no longer read bald; 100% crop shows a tree that is not a lollipop cylinder+sphere; triangle count recorded and within the agreed budget.

### W4 — Water surface (Blender)
Set water color/depth (blue-green lake, not beige), roughness, ripple scale, wake/foam zones near ghats/boats. Reflection approach chosen from R2 (probe/plane/shader/post) — pick the cheapest that reads correctly, not all of them.

**Gate W4:** one still at the 84 s lake beat and one low-angle lake view; water must not sample as flat uniform tan; reflections/wakes visible; no obvious tiled repeat; per-frame render time delta recorded.

## Visual proof required

- `pokhara/proofs/world/w1_shore_{eye,overlook,drone}.png`
- `pokhara/proofs/world/w2_peaks_{wide,crop}.png`
- `pokhara/proofs/world/w3_forest_{view1,view2}.png`
- `pokhara/proofs/world/w4_water_{84s,lowangle}.png`
- Measurements appended to the section report: tris, objects, frame time for one probe frame.

## Risks / limits

- All Blender work holds `flock /tmp/pokhara_blender.lock`; no full renders locally — only probe stills. Film renders go through section 14 / `render-github-action`.
- Reflection probes can be slow on CPU/EEVEE; if R2 says cost is too high, choose the visual fallback and record the decision.
- Geometry changes alter camera framing; coordinate with Motion owner before locking camera keys. World change first, camera refit second.
