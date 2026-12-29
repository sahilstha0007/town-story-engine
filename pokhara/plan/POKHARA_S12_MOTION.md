# S12 — Living motion: `lifelib`, shader drivers, `Camera.life`, people

Status: planned · Depends on: S04 (water drivers), S08 boats, S11 flags/paragliders/birds · Commit: `pokhara realism S12: lifelib + living scene motion`
Proofs: `proofs/realism/s12/` · Files: `bounce/render/lifelib.py` (new), `bounce/render/blender_render.py` (call `lifelib.update(t)` in `_apply_frame`, no-op when empty), `bounce/render/sets.py` (prop `"life"` support, additive), `bounce/core/anim.py` (`Camera.life`, additive), `bounce/render/setlib/pokhara_ambience.py`, `bounce/clips/pokhara_ambience/story.py`

## Goal

The frame is alive without being a windstorm: water glints and ripples, flags and bunting flutter, awnings and tree crowns sway, boats bob on the water, paragliders circle over the lake, birds cross the sky, clouds and mist drift, steam curls from the kettle, walkers stroll the promenade, and the camera has a slow breathing motion. All deterministic per frame and cheap.

## Design (pure functions of `t = (frame - 1) / fps`)

### 1. `bounce/render/lifelib.py` (new, ~150–200 lines)

- `clear()`, `register(obj, kind, **params) -> obj` (returns obj for chaining), `update(t)`, `count()`.
- Registry stores `(obj, kind, params, base_loc, base_rot, base_scale)`. `update(t)` computes offsets and writes object transforms; no carried state.
- Kinds:
  - `sway`: rotation around object origin pivot: `amp * (sin(2π f t + ph) + 0.35 sin(2π 2.3 f t + ph2)) * (0.75 + 0.25 sin(2π 0.08 t + ph3))` applied to the chosen axis (param `axis="x"|"y"|"rot_z"` etc.). Per-object phase from `hash(name)` or explicit `ph`.
  - `bob`: additive loc z + rot x (roll) + rot y (pitch) with small amps (boats: z 0.03–0.06, roll 1.5–3°, pitch 0.8–1.5°, freq 0.25–0.5 Hz; phases varied). Parent an empty around keyframed boats; for static boats bob directly (store base loc at registration).
  - `flap`: wing objects rotate ± around local axis at given freq (birds 1.5–2.5 Hz, phase per bird).
  - `drift`: translation along vector with wrap/sine over period (clouds/mist cards: slow 0.3–0.8 studs/s with long period; alpha not needed).
  - `spin`: continuous rotation around axis (prayer wheels, optional).
  - `steam`: plane(s) scaling/offsetting slowly + phase (or shader driver).
  - `pulse`: subtle emission/scale pulse for lamp glow (optional, ≤ ±4 %).
- `update(t)` no-ops when registry is empty (old clips unaffected, zero cost).
- Determinism: no `random` at update time; phases seeded at registration.

### 2. `blender_render.py` hook

- In `_apply_frame()` (around line 899 where time is applied) import and call `lifelib.update(t)` after base transforms; nothing else changes. Wrap in try/except only to log — do not swallow silently.

### 3. Shader drivers (water/steam/glint)

- On `lake_mat` nodes: Mapping location X/Y offset drivers with expression `frame/24 * speed` (two layers at different angles/speeds); wind-patch noise location slow; glint alpha/strip offset subtle. Ensure drivers evaluate identically in parallel segment renders (scene frame is set by render loop; drivers read scene frame → deterministic).
- Steam: noise 4D W or mapping offset driver `frame/24 * 0.15` on the steam card material; alpha gradient.
- Verify with a repeated-frame hash test.

### 4. `Camera.life()` in `bounce/core/anim.py` (additive)

- `Camera.life(t0, t1, amp_deg=0.14, amp_z=0.02, rate=0.2, seed=0, keys=...)` → emits smooth sine/sum-of-sines keys on `tx`, `ty` (yaw drift), `tz`/`el` micro-drift; uses existing `Cam.key`/sample pipeline (check how keys are stored: `self.keys[channel]` with `ease`). Validate by sampling camera at several frames (no jumps, small amplitudes).
- Add a smooth key helper for replacement of mechanical linear pans if the existing `ease` options don't cover it (`ease="cam"` if such a value exists — read `Cam.sample` first; otherwise add a new ease name only, defaults unchanged).
- Used in `story.py` for shots 1, 2, 6, 7 (breathing), lighter/off for 3/4/5 to keep product/detail shots steady.

### 5. Scene life in `pokhara_ambience.py`

- Flags: each string's flags registered `sway` (amp 4–10°, freq 2.2–3.2 Hz small, gust envelope) with phases varying along the string.
- Awnings/tarp, tree crowns/small branches (amp 1–2.5°, freq 0.35–0.7 Hz), reeds/grass clumps near camera only if cheap (small amp; skip if they are static-merged batches — do not add cost unless they read).
- Moored boats: `bob` (small); gliding boats: parent empty → bob while child keeps its path keys (never key the same transform twice).
- Steam card at kettle: `steam` + driver.
- Clouds/mist: `drift` on existing cloud/mist cards (from S10/S11).
- Keep subtle amplitudes — the benchmark is a calm living postcard.

### 6. `story.py` motion

- **Paragliders:** 2–3 on closed ellipse/circle paths over the lake (8–12 `path` keys per loop, radius 10–20, z ±1.5, yaw following tangent, speed slow enough to visibly travel within 4 s), plus gentle canopy sway object.
- **Birds:** 2 groups of 3–5 crossing diagonally over the lake (path keys over 3–5 s, wing flap via `flap`), visible in shots 1/2/7 (not every shot).
- **Walkers:** 3–4 existing R6 walk moves (check available walk verbs in `bounce/core/anim.py` / clips) on promenade and footpath — e.g. one strolling toward ghat, one pausing at waterfront facing lake, one passing the tea stall; R15 walker variants if supported (verify in S13). Keep them out of shot 4/5 hero lanes and off the jetty centre in shot 6.
- Camera life via `Camera.life` per §4; keep cut timings intact.
- Optional: one moored boat gently nudging against jetty cleat, prayer flags at temple.

### 7. Proofs

- Motion strips: for shots 1, 5, 7 render 6 frames at 0.5 s spacing (e.g. 1, 13, 25, ...), tile into a strip — visible change in water/glint/flags/boats/paragliders/clouds.
- Numeric diff: two frames 12 apart → difference image (save small JPEG heatmap) showing multiple moving regions beyond camera global motion (compare against S11 still).
- Determinism: render frame 24 twice → `sha256sum` identical. (Render two separate processes.)
- Timing & object count; no smear/ghosting artefacts.

## Gate

- Motion strips + diff map show visible motion in water, flags, at least one boat, paraglider/bird, clouds; motion is subtle, not chaotic.
- Determinism hash identical; repeated frame without lifelib (old clip e.g. `bench_wait` frame) renders identical to before (diff 0) — old path unaffected.
- Frame time delta ≤ **+15 %** vs S11; `--blur`/motion blur doesn't smear across cuts.
- Walkers grounded, non-clipping, not blocking hero subjects.

## Risks

- Drivers + parallel jobs: confirm segments rendered in parallel processes each evaluate at their own frame (drivers use scene frame → fine; do not cache time in globals).
- Object-count from per-flag objects → if heavy, group flags per string into one mesh with vertex-group/shape-key sway or per-string object sway.
- `Camera.life` must not break existing key sampling or camera cuts; add tests by sampling at several frames.
