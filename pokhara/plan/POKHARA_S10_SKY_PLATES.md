# S10 — Sky & peaks: portrait plates 41–44, seam fix, composition

Status: planned (needs user Q8 plates; code works with `01_peak_dusk.jpg` fallback until they arrive)
Depends on: S03 (layout), user Q8 images · Commit: `pokhara realism S10: portrait peak plates + seam + composition`
Proofs: `proofs/realism/s10/` · Files: `bounce/render/setlib/pokhara_ambience.py` (backdrop builder), `bounce/render/sets.py` (optional additive `backdrop_mat` params), `bounce/clips/pokhara_ambience/story.py` (composition nudges), `assets/textures/flow/41–44_*.jpg` (user)

## Goal

The Machhapuchhre backdrop fills the 9:16 frame like a real vista: portrait plate with the peak lower-left and clean open sky upper-right, no cropped 16:9 centre strip, no visible plate edge, and no hard seam where the lake/far shore meets the bottom of the plate. Night/day/morning plates ready for other looks.

## Current state

`pokhara_ambience.py` uses `assets/textures/flow/01_peak_dusk.jpg` (16:9) on a 110×48 plane at y −78, z 30, plus two side extension planes sampling the outer 3 % columns. `backdrop_mat(name, img_path, strength=1.15, sky_key=(0.16, 0.36), sky_tint=[...])` does emission + sky colour handling. In 9:16 the 16:9 plate is cropped to the middle ~43 %, so the peak fills the top and sky is scarce.

## User action — Q8 plates (already queued in FLOW_QUEUE.md lines 128–139)

Generate in Flow (model NB3, 2K, 9:16, count 1 each, `@peakref`):
- `41_peak_dusk_9x16.jpg` (needed now)
- `42_peak_night_9x16.jpg` (no baked moon!)
- `43_peak_morning_9x16.jpg`
- `44_peak_day_9x16.jpg`
Save into `~/town-story-engine/assets/textures/flow/` with those exact names.

Q8 acceptance: peak lower-left, clean open sky upper-right (room for composition), no baked moon / people / text; bottom horizon blends into hazy lake/far shore.

## Do

1. **Plate selection helper `peak_plate(lk)`** in `pokhara_ambience.py` (or shared in `sets.py` as new helper `look_plate(root, base, look_name)`):
   - look `dusk_real` / `dusk` → `flow/41_peak_dusk_9x16.jpg`; `night_real`/`night` → `42`; `morning*` → `43`; `day_real`/`day` → `44`; if the portrait file is missing → fallback `flow/01_peak_dusk.jpg` (dusk) or `04/05/06_peak_*.jpg` accordingly → then `pokhara-backdrop.jpg`.
2. **Portrait backdrop plane:** size/position the plane so the entire 9:16 plate covers every shot's view frustum at the S03 camera distances (fov 42–60, camera moves ±dist/az): compute or test at extreme camera keys; plane must overfill the frame with margin (no edge visible even in the widest shot 1/7 and during pans). Plane aspect stays 1:9/16? Actually plate aspect 9:16 with plane scale matched (h = 16/9·w).
   - Emission material like `backdrop_mat` (unaffected by scene light/haze), strength ~1.1–1.25 tinted to `dusk_real`; never hazed.
   - Side/lower extensions only if a pan exposes them; prefer computing plane big enough and anchored at y = far plane (behind far shore and hills).
3. **Sample plate horizon colours** in Python (Pillow/numpy): average colour rows around the lake/horizon band of the plate; feed into:
   - far-shore strip material tint + lake haze colour,
   - haze/mist cards,
   - `lake_mat` horizon haze if relevant.
   Store sampled hex values in code comments/REPORT so the look is reproducible.
4. **Seam fix (layered cards in front of the plate bottom):**
   - `17_hills_silhouette.png` as a hazy far ridge card at y between far shore and plate, tinted toward plate horizon colour (alpha/luminance mix).
   - `40_terraces.png` as mid hills/terraces card, hazier/softer, lower opacity.
   - thin mist band card along the horizon (soft gradient, plate horizon colour, low alpha) to hide the bottom edge of the plate.
   - near ridge/treeline silhouette at the far shore (from S06/S07 styles), so the eye reads lake → far shore → hill layers → mountains with atmospheric perspective (each layer lighter/bluer toward the plate).
   - For `night_real`: cards dark blue-grey with tiny far-shore lights (no moon baked).
5. **Composition pass (`story.py` SHOTS + backdrop):** with S03 layout, check each of the 7 shots: peak sits lower-left, sky opens upper-right, horizon level, foreground subject has lead room; tune `tx/ty/tz/dist/az/el/fov` minimally and record before/after values. Verify parallax between plate plane (far), hill cards (mid-far), far shore (mid), set (near) reads during camera moves (no sliding "pasted" look).
6. **Day/morning/night plate check:** use placeholder look overrides / `--look day` etc. or temporary test values to confirm 42–44 swap correctly and horizon sampling works per plate; final look tuning in S14.
7. **Fallback test:** temporarily rename 41 → renders with `01_peak_dusk.jpg` (or 04–06 for other looks) without error.
8. Proofs: 7-shot sheet with 41; seam crop (lake/horizon at 1080 width); fallback test frame; composition before/after table.

## Gate

- 7-shot sheet: no plate edge, no visible seam/step at horizon in any shot, peak lower-left / sky upper-right, lake haze matches the plate horizon colour.
- Seam crop at 1080 width clean; fallback path tested and restored.
- Q8 acceptance items confirmed (no baked moon/text; peak placement).
- Frame time delta ≈ 0 (emission planes); deterministic.

## Risks

- If the user's 41–44 don't share peak placement, composition must be tuned per plate, or regenerate only that plate.
- Large emission plane may dominate the sky behind 3D clouds; cloud cards / HDRI sky should sit in front of the plate's sky band if needed.
- AgX Punchy can shift the plate's colour; tune emission strength/tint in the backdrop material, not in the shared grade.
