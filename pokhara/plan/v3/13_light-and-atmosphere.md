# 13 — Light, Materials, Atmosphere, Color

**Goal:** Kill the flat/plasticky read and the bland sky. Give the walkthrough a coherent time-of-day arc with readable materials, soft valley mist, actual sun glow/clouds, and consistent grade — without blowing render cost.

**Owner:** Look & Atmosphere Builder. **Reviewers:** Independent World & Materials; Form.
**Skills:** `blender-lighting-lookdev`, `blender-pbr-materials`, `lookdev`, `color-expert`, `realistic-style`, `blender-compositing`, `blender-weather-fx` if mist/clouds are procedural.
**Depends on:** World/architecture geometry close, R2 shader/EEVEE findings, TOD beats from `story.py`.

## Files (write)

- `bounce/render/setlib/pokhara_atmosphere.py` (new) for sky, sun, mist, cloud volumes/shaders, TOD presets.
- Look entries in `bounce/render/sets.py` for the Pokhara set only — do not disturb sibling looks. There is uncommitted work elsewhere in `sets.py`/`prepare`; check ownership before editing.
- Material tweaks in owned files (`nepalikit.py`, `himalaya*.py`, `pokhara_town.py` materials) go through their owners; provide exact parameter diffs instead of editing concurrently.
- `bounce/clips/pokhara_town/finish.py` grade/encode changes if the look needs a final pass (coordinate with 14).

Do not touch: geometry topology, camera keys, audio, viewer.

## Current gaps (verify at Gate 0)

- Roofs/walls/paving read flat and plastic; few wet/wear cues.
- Sky is a plain gradient with little cloud structure or sun glow.
- TOD color science and valley mist were listed in old T37/T38; current status unknown.
- Four TODs drive day → dusk → night story beats; night aarati needs warm vs cool contrast.

## Tasks and gates

### L1 — Material readability pass
Fix the worst offenders first: roof sheet, house walls, paving/ghat stone, wood, metal, water edge. Add roughness variation, bump/normal break-up, subtle color variation, edge/wet cues. Priorities from 100% crops, not from material count. No procedural node soup that never shows in frame.

**Gate L1:** 100% crops before/after for 4 materials under the same light; no flat single-color surface in the hero frames; material count didn't explode; sample render cost delta recorded.

### L2 — Sky, sun, clouds, haze
Replace flat gradient with a built sky model: sun disc/glow, clouds (procedural volume/shader), horizon haze and aerial perspective between mountain ranges. Keep it cheap in EEVEE; if volume cost is high, use layered procedural planes only if still all-3D (no photo cards) and R2 confirms.

**Gate L2:** hero sky still at day and dusk; clouds visible with variation; sun glow present; no banding; cost delta recorded.

### L3 — TOD arc and valley mist
Define 4 TOD presets (names from story beats) with consistent exposure, white balance, sky/fog colors, practical lights. Mist should sit in valley/lake in morning/dusk, not blanket the whole frame. Ensure transition timing follows `story.py` beats; fix color pops at transitions.

**Gate L3:** one still per TOD at the same camera; contact sheet reads as one continuous day; night has readable silhouettes + aarati glow; mist budget/speed recorded.

### L4 — Final grade
Apply one grade across the film through `finish.py` (or agreed node). Protect skin/wood, avoid crushing blacks in night shots, avoid orange-teal cliché unless references justify. Check with chart/eyebrow test on sample frames.

**Gate L4:** grade applied in a single place; before/after contact sheet; final frames match grade in CI output (grade runs in finish step).

## Visual proof required

- `pokhara/proofs/look/l1_materials_{before,after}_{roof,wall,paving,wood}.png`
- `pokhara/proofs/look/l2_sky_{day,dusk}.png`
- `pokhara/proofs/look/l3_tod_contact_sheet.png`
- `pokhara/proofs/look/l4_grade_{before,after}.png`
- Frame-time probe numbers per TOD from R2/build (single probe frames, not a local film render).

## Risks / limits

- EEVEE on CI (Blender 5.0.1) may render volumes differently than local 5.3.1; smoke one frame through CI before the full run.
- Shared kit material changes affect sibling sets; section 20 decides propagation.
- Do not add bloom/glare as a substitute for missing light/material detail.
