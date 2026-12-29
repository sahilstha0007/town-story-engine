# S04 — Water: look, reflections, ripples, glint, shoreline, motion

Status: done (`090da99`) · Depends on: S03 (new shoreline) · Commit: `pokhara realism S04: lake water v2 + motion drivers`
Proofs: `proofs/realism/s04/` · Files: `bounce/render/sets.py` (extend `lake_mat`, additive), `bounce/render/setlib/pokhara_ambience.py` (water setup, glint, shore cards)

## Goal

The lake reads as real water at dusk (and survives `day_real` / `night_real` later): deep teal body, lighter wind-patched areas, soft sky/peak reflections, a shimmering sun-glitter path, gentle wind ripples, and a natural waterline where water meets the shore and ghat stones. It moves slowly and continuously.

## Current state

`lake_mat()` (S00) = deep→shallow colour by world-y shore mask + large noise patches; roughness 0.07 (far) → 0.30 (near); noise bump 0.16; spec 0.5. Static. `dusk_real` has EEVEE Next ray tracing on, so screen-space reflections are available.

## Do

1. **`lake_mat` v2** (new optional params only, defaults preserve S00 look):
   - **Fresnel/reflection:** let surface reflect (Principled low roughness in far/mid water; test EEVEE ray-traced / screen-space reflection on the backdrop and house/lamp lights). If reflections are weak, add a subtle glossy "sky sheet" below the surface or boost specular/coat; document what worked.
   - **Wind patches ("cat's paw"):** two noise fields at different scales/speeds: large calm/dark patches (roughness 0.03–0.08, darker deep) vs breeze patches (roughness 0.18–0.30, lighter teal, stronger micro-bump). Mix driven by a slow noise so it forms organic streaks across the lake.
   - **Fine ripple bump:** high-frequency noise (scale ~6–14) in object/world space feeding Bump, strength animated subtly (0.03–0.06 variation) or just layered.
   - **Shore gradient:** use the passed `shore_y`; shallow teal near shore, deep ink-teal far; optional subtle suspended-silt green near shore.
   - **Wet edge:** thin foam/waterline shimmer band (noise-alpha strip) along the shore + darker wet sand/stone (roughness low) handled with the shore strip in `pokhara_ambience.py`.
   - Keep colour/roughness values in look-tunable params so S14 day/night can override via look keys.
2. **Glint path:** sun-glitter on the water pointing from the camera toward the sun/horizon:
   - Flow `15_glint_strip.jpg` planes (2–3, additive/emission, low alpha 0.15–0.35, stretched along the sun direction on the water near the far-middle lake), plus high-frequency specular sparkle from bump.
   - Must sit on the water plane (tiny z offset 0.03–0.05), fade at edges (gradient/alpha falloff), never read as a hard decal.
3. **Motion (shader drivers, deterministic):**
   - Mapping/animation drivers on ripple noise: two layers scrolling slowly in different directions (~0.15–0.35 studs/s, diagonal to camera); wind-patch noise drifts slower; glint alpha/offset breathes.
   - Drivers on `frame` (`frame/24`) so parallel renders are identical per frame.
4. **Composition check:** water looks right in shots 1, 2, 5, 6, 7. Shot 5 (Bullet hero) sees the lake behind the parapet — verify the water behind is calm and readable, not noisy.
5. **No old-path change:** `lake_mat()` with default args equals S00 output or only differs where new params are passed; other sets in S15 opt in explicitly.
6. Proofs: crops of water in shots 1, 2, 6 (raw + graded); A/B vs S03; glint-path close-up; two frames 12 apart showing ripple/glint change only on water; timing delta.

## Gate

- Water crops show: depth gradient, wind patches, visible reflections (backdrop/peak/sky or lights), glint path with soft sparkle, no tiling bands or noise "static".
- Motion: two frames (e.g. f12 and f24 within shot 1) have the same camera? (camera moves — compare water region shifted/normalised, or take a static camera test frame pair) → visible ripple/glint shift, deterministic hash on repeated frame.
- Frame time delta ≤ +10 % vs S03; render log clean.
- Old `lake_mat()` call (`pokhara_bench` etc. don't use it yet; a test call with defaults) renders as before.

## Risks

- EEVEE Next screen-space reflections need objects on-screen (backdrop plane counts) and proper ray-tracing thickness settings; if reflections smear at grazing angles, fall back to a subtle mirrored emission strip of the backdrop colours (cheap planar cheat) rather than fight SSR.
- Overly strong noise bump reads as "orange peel" → keep bump small and scale fine.
- Glint cards can shimmer/flicker in animation (temporal aliasing) → keep alpha moderate and noise soft; check consecutive frames.
