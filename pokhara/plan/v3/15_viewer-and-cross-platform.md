# 15 — Web Viewer, Export Parity, Accessibility

**Goal:** Keep the Three.js/Jolt viewer as a credible companion to the film, not a worse mirror: credible water/sky for the lake, acceptable mobile performance, corrected flat-colour exports where cheap, and basic accessibility.

**Owner:** Viewer Builder. **Reviewers:** Independent Code/Viewer seat; Motion & Sound for audio cue consistency.
**Skills:** `threejs-scene`, `threejs-shaders`, `threejs-performance`, `site-check`, `browser`, `better-accessibility`, `blender-export-pipelines` (for export side).
**Depends on:** R3 measurements; stabilised geometry for new GLB exports (late). **Not required for film lock.**

## Files (write)

- `pokhara/viewer/` (`main.js`, `index.html`, `src/*`, `public/*` except generated exports shared with Pipeline).
- `bounce/tools/export_town_web.py`, `bounce/tools/export_town_glb.py` (export side).
- CI: `.github/workflows/check-pokhara-viewer.yml` only by Pipeline Engineer, using Viewer Builder's results.
- Viewer README limits section: update to current truth.

Do not touch: Blender set code, story/camera, audio source files, workflow for render.

## Current gaps (verify at Gate 0)

- GLBs are flat-colour merged meshes; real materials/textures lost. Effort to export vertex colours vs baked textures vs Three.js triplanar unknown — R3 decides.
- No terrain LOD; mobile budget unproven; only limited docs.
- Water/sky improved in commits `925e4a1`, `66b0577`, but parity and reflection limits unmeasured; README text may be stale.
- Viewer audio/README mentions motorbike pass while bike is parked — make cues match film (parked bike, no pass-bys).
- Accessibility baselines (keyboard, focus, reduced motion, sound opt-in/mute, loading state) not audited.
- `public/town.json` can drift from Blender layout; need parity test/export step (section 21).

## Tasks and gates

### V1 — Viewer budget and baseline
Run existing build/smoke in headless browser or `site-check` if available; record GLB sizes, draw calls, tris, frame time desktop + phone viewport, console/network errors. Set budget targets with R3.

**Gate V1:** `research/R3_viewer.md` updated with measured baseline and budget table; no build errors; screenshots desktop + phone.

### V2 — Water and sky parity
Match the film's water color/depth, horizon, reflections (within viewer limits), sky/sun/fog per TOD. Use the cheapest Three.js approach that reads right (env/Reflector/shader) — R3 ranks.

**Gate V2:** viewer screenshots at the same camera/TODs as film stills; lake is blue-green, not tan; no hard seam; frame time within budget.

### V3 — Export fidelity where it pays
If R3 shows vertex colours or baked atlas is cheap and small, export them for hero kits; otherwise triplanar/vertex-colour shader in Three.js. Keep total payload within agreed MB budget. Do not chase 1:1 Blender materials if cost breaks mobile.

**Gate V3:** before/after viewer screenshot; GLB total size delta; no missing materials (pink/white default); export command documented.

### V4 — Controls, audio, accessibility
Keyboard: WASD/arrows, look, reset, presets; visible focus, touch controls; `prefers-reduced-motion` stops idle camera sway; sound muted by default with clear toggle; HUD readable on mobile; loading/error states. Audio cues match section 12 (no parked-bike pass-by). Ensure presets use the current lake/sky framing.

**Gate V4:** `site-check`/manual checklist with screenshots + keyboard-only pass notes; reduced-motion verified; no console errors.

### V5 — Export parity gate
One script/command regenerates `public/town.json` and GLBs from the Blender source, and a test/CI check compares key layout values (house count, Harley count, lake bounds, spawn/presets) so drift fails.

**Gate V5:** test passes; regenerated data matches source; PR note records what changed in `public/`.

## Proof required

- `pokhara/proofs/viewer/{baseline,after}_desktop.png`, `_phone.png`
- `pokhara/proofs/viewer/tod_{day,dusk,night}.png`
- performance table (fps/frame ms, draw calls, tris, MB)
- accessibility checklist + focus screenshots

## Risks / limits

- Viewer is a companion, not the film; don't spend film schedule on heavy WebGL features that only work on desktop.
- Terrain LOD/decimation can create seams with water; check shoreline from walk level.
- No new npm dependencies without approval and R3 justification; install commands not run in Plan mode.
- Local `npm run build` is fine; publishing/deploy is out of scope unless user names a host.
