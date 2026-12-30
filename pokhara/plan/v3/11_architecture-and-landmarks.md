# 11 — Architecture, Town Grain, Landmarks, Props

**Goal:** Replace the uniform box-house grid and placeholder arch with a town that reads as Lakeside Pokhara: varied heights/materials, shopfronts, ghats, Tal Barahi, Shanti Stupa, a legible bazaar arch, and lived-on rooftops.

**Owner:** Architecture Builder. **Reviewers:** Independent Form; World & Materials.
**Skills:** `blender-modeler`, `blender-hardsurface-modeling`, `blender-pbr-materials`, `prop-artist` guidance, `lookdev`, `astra-detail`.
**Depends on:** World shoreline layout (so buildings sit on final ground), R1 architecture references.

## Files (write)

- `bounce/render/setlib/nepalikit.py` — house/building kit.
- `bounce/render/setlib/tal_barahi.py` — Tal Barahi temple/island assembly if present; else new landmark module.
- New `bounce/render/setlib/pokhara_landmarks.py` for Shanti Stupa, ghats, arch, dhunge dhara, specialty shop facades.
- `bounce/render/townplan.py` only for placement tables, coordinated with World Builder.

Do not touch: `pokhara_town.py` (World integrates placement), `pokhara_props.py` (Culture owns), `sets.py` looks, camera keys.

## Current gaps (verify at Gate 0)

- Houses are repeated boxes in a regular grid; weak street-specific identity.
- Bazaar arch reads as a bare panel; signage legibility unverified (Devanagari + English).
- Tal Barahi framing/blocked `खाजा घर` noted in old T29.
- Stupa/aarati/willow/lotus builders are uncommitted in `pokhara_props.py` — check what belongs to props vs landmarks before moving or duplicating.

## Tasks and gates

### A1 — House kit variety
Add 4–6 house/shop archetypes with different footprints, roof forms (tin, flat, pitched), balconies, shopfronts, shutters, water tanks, solar heaters, cables, awnings. Distribute so no street is a clone row. Use existing material/kit conventions; keep draw calls sensible.

**Gate A1:** eye-level street still + high view; at least 3 distinct facade silhouettes visible per block; no two adjacent identical facades; `pokhara_version` object/tri delta recorded.

### A2 — Bazaar arch and signage
Replace placeholder panel with real truss/arch geometry and sign text that reads at 1080p. Check blocking at the 58 s camera beat. Devanagari must render with a font that has the glyphs; no tofu boxes.

**Gate A2:** 100% crop of arch at the 58 s beat, text legible, no geometry blocking the walkway; before/after comparison.

### A3 — Landmarks: Tal Barahi, Shanti Stupa, ghats, dhara
Frame Tal Barahi cleanly from the lake/ghat camera. Make Shanti Stupa and Rani Ban read from the water/overlook. Add ghat steps and a dhunge dhara where visible in route. Reuse uncommitted prop builders if they exist and are verified; do not rebuild twice.

**Gate A3:** proof stills from the actual camera beats where each landmark appears; landmark recognisable to Reference Scout without the caption; no intersection with terrain/water.

### A4 — Rooftop and street clutter
Add tanks, solar heaters, bougainvillea, telecom lines, shop signs where they read at 1080p — using kit pieces, not unique geometry per house. Coordinate with Culture for bougainvillea/assets ownership; avoid z-fighting/floating.

**Gate A4:** two street stills; clutter visible but not noisy; no floating props; object count delta reported.

## Visual proof required

- `pokhara/proofs/arch/a1_street_{eye,high}.png`, `a2_arch_crop.png`
- `pokhara/proofs/arch/a3_{barahi,stupa,ghat,dhara}.png`
- `pokhara/proofs/arch/a4_clutter_{v1,v2}.png`
- A table of kit archetypes → material count → tri count.

## Risks / limits

- More variety increases object/tri counts and GLB size; cap using numbers agreed in R2/R3. If over budget, cut variant count, not quality of the common silhouette.
- Font availability differs between local and CI; verify Devanagari in CI or ship text as geometry only if font bundling is approved.
- Do not edit camera keys to hide geometry defects; fix geometry or ask Motion for a deliberate refit.
