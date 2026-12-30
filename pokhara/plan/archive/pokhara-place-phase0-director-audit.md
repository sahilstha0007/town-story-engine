# Pokhara Place — Phase 0 Director Audit

Date: 2026-12-22
Specialist: `blender-director` only (read-only; no scene changes made)
Evidence: reference `Mountain_reflected_in_lake_0d341a30.jpg` vs `test-dawn-hero.png`,
`test-dawn-peakclose.png`, `test-bench-sky.png`, `test-night-bench.png` (current proofs, 24 spp)

## Reference analysis (what the photo actually shows)

- Single fishtail spire, centre-upper frame; snow only on top ridges; warm gold-lit face,
  blue-grey/black shadow rock below. Neighbouring peaks barely enter frame edges.
- Sky: top ~25% deep saturated blue, tiny pink clouds right side only. No pale wash.
- Three layered forested foothill bands (dark green masses), white valley-mist pools between them.
- Lake: calm foreground strip bottom ~18%, soft mountain reflection, fine ripples.
- Foreground left: dark pine/broadleaf tree mass framing. No buildings, no people, no visible bench furniture.
- Overall: photoreal detail at every scale — no flat facets, no cones, no noise speckle.

## Current stills vs reference (production brief)

Type: environment / cinematic place (portrait video later). Style: realistic. Animation: none now.
Export: none for place approval (review `.blend`). Budgets note: GLB mountain is 1.4M polys already;
local subdivision OOMs WSL, so realism must come from shading/normals/texture, not new geometry density.

What's already right: full-3D scene with peak+lake+bench in bench view; dawn summit catches gold;
night moon/galaxy exist; no 2.5D plane visible in any proof still.

## Ranked defects → owning specialist (one at a time, in this order)

| # | Defect (evidence) | Specialist | Owns | Gate question |
|---|---|---|---|---|
| 1 | Faceted flat-shaded mountain/terrain; snow reads cream-beige slabs; no rock detail at any view | `materials` (+`texture-workflow` snowline) | `tex.py`, `mat.py` | Snow/rock photoreal at peakclose? |
| 2 | Hero framing: neighbour peak wedge dominates top-right, main mass cluttered, lake small/cropped, hotel boxes intrude at both edges. Bench view: bench slabs huge left, peak small. Peakclose: blank slope bottom ~25% | `camera-cinematography` | `scene.py` VIEWS | Framing % matches reference per view? |
| 3 | Sky pale grey-blue (all views), not deep blue/teal; dawn gold only a cream cap; valley mist pools absent; night moon = flat white disc, stars = uniform dots | `lighting` (+`vfx-fx` if mist/glow still weak) | `light.py`, `air.py` | Dawn sky + mist + summit gold match ref? |
| 4 | Geography reads as blue blobs between hills, not one calm lake; terraces = floating green slabs on slopes in hero/bench | `environment-artist` (+`procedural-modeling`) | `terrain.py`, `build.py` | Lake/hills/terraces read as one place? |
| 5 | Trees = uniform green cones; grass = coloured spikes/cones (worst at night, glowing green); hillsides bare instead of dark forest masses | `vegetation-artist` (+`geometry-nodes`; `hair-groom` conditional for grass) | `build.py` veg | Forest masses + framing trees realistic? |
| 6 | Bench = oversized brown slabs; sitter placeholder (purple block + sphere head) visible behind bench in bench/night views — bench view cannot be approved like this. Stall/shelter not readable in bench proof | `blender-modeler`/`hard-surface` + `set-dressing`/`archviz` | `build.py` structures | Bench spot readable, no placeholder visible? |
| 7 | Lake water flat bright blue with cloud blob; no soft mountain reflection or ripples | `materials` (water) with `lighting` | `mat.py`, `light.py` | Reflection/ripple like reference strip? |
| 8 | Birds = black dashes in a straight line (read as dirt artifacts) in hero/bench/night | `creature-artist` | `build.py` fauna | Birds read as birds at proof size? |
| 9 | Proof stills heavy noise speckle at 24 spp — texture judging unreliable | `rendering` | `render.py`, `scene.py` | Clean proofs at gate samples? |

## Director decisions / conflicts flagged

- **Order override vs plan default:** director rule = camera before detail. Recommend Pass 1 =
  `camera-cinematography` (cheap, `scene.py` only), then `lighting`, then `materials`/`texture-workflow`.
  Fixing shading before framing is locked risks redoing it in a new frame.
- **Sitter placeholder:** recommend *hiding* it in place-proof stills (place approval = place only);
  bench furniture itself still goes to Pass 6 owners. Needs user yes/no at Pass 1 gate.
- Defects 7–9 are folded into their owning passes (water→materials pass, birds→fauna pass,
  clean proofs→every pass via `rendering` settings), not separate dispatches.

## Stop point

Phase 0 complete. No specialist fix has run. Next dispatch requires user approval of this order,
starting with Pass 1 `camera-cinematography`.
