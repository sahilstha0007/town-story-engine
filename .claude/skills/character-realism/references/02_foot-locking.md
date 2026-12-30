# 02 — foot-locking

Module: `bounce/core/realism/foot_locking.py`
Test: `tests/test_realism_foot_locking.py` (`python3 -m unittest tests.test_realism_foot_locking`)
Rigs: `RIGS = ("R6", "R15")`, pure stdlib, deterministic, copies input.

## Behaviour

Plants a sole at a static world position over a time window while the root and torso move.

```python
apply(frames, rig="R6", params=None)                # -> new list of pose frames
foot_position(frame, side, rig="R6", params=None)   # -> sole-contact world [x, y, z] (FK of frame)
```

`params["targets"]` is a list of:

| key | type | meaning |
|---|---|---|
| `foot` | `"left"` / `"right"` | leg to solve (case-insensitive, `l…` / `r…`) |
| `t0`, `t1` | seconds | active window; frames with `t < t0` or `t > t1` are untouched |
| `pos` | `[x, y, z]` | optional world sole position (studs; root x right, y forward, z up); omitted or `None` locks the foot at its sole position on the original frame nearest `t0` |
| `blend` | seconds | optional per-target ease; defaults to `params["blend"]` (`0.0`) |

Blend weight is `min(smoothstep((t - t0) / blend), smoothstep((t1 - t) / blend))`, clamped to half the window;
`blend = 0` locks every frame in `[t0, t1]`. Joint eulers are linearly blended from the frame's existing values
toward the solved values by that weight. Outside the window, with no targets, an empty list, or an unknown rig,
`apply` returns an unmodified deep copy. Malformed targets (unknown foot, non-finite `t0`/`t1`, `t1 <= t0`,
explicitly non-finite `pos`) are skipped, never raised. Input frames are never mutated.

`foot_position` runs the same forward kinematics as the solver on a pose frame. R6 reads `Left Leg` / `Right Leg`
from `joints`; R15 reads `Left/RightUpperLeg`, `Left/RightLowerLeg`, `Left/RightFoot` from `r15_joints` (missing
UpperLeg falls back to the semantic leg in XZY order; missing lower/foot default to identity). Invalid
frames/sides/rigs return `[0, 0, 0]`.

## R15 — analytic 2-bone leg IK with flat foot

Writes `LeftUpperLeg`, `LeftLowerLeg`, `LeftFoot` (or `Right*`) into `frame["r15_joints"]` in Blender `XYZ`
order (`Rz(z) Ry(y) Rx(x)` in the parent frame), and writes the matching upper-leg matrix into
`joints["Left Leg"]` / `joints["Right Leg"]` in the semantic `XZY` importer order. The renderer applies explicit
`r15_joints` overrides last (`bounce/render/blender_render.py` ~880), so these bones win over its procedural
knee/ankle bends.

- Rest model (normalized Prashna R15, studs, Blender body axes): hip socket at
  `(±r15_hip_x, r15_hip_forward, hip_height)` relative to the root when upright; `LowerTorso` pivot is
  `r15_hip_drop` above the socket. Defaults: `r15_hip_x = 0.3516`, `r15_hip_forward = 0.0645`,
  `r15_hip_drop = 0.0662`, `hip_height = 1.995`, giving pivot z `2.0612` (matches `rig_meta.json`
  `hip_height` / `root_offset_z ≈ 2.0609`).
- Bone lengths: upper leg `a = 1.042`, lower leg `b = 0.766`, ankle-to-sole `c = 0.187` → straight hip-to-sole
  reach `1.995` studs. **Assumption:** each bone hangs along its local `-z`, with the foot flat at rest. Bone
  lengths are the vertical spans measured from the avatar pivots; the real asset has small rest offsets (the
  lower-leg/foot pivot sits ~0.15 studs behind the straight vertical chain), which this simplified chain ignores.
  `foot_position` uses the same simplified chain as the solver.
- Hip socket in body-local space: `pivot + Rlt * (ss * hx, hf, -drop)`, where `Rlt` is the `LowerTorso` matrix:
  explicit `r15_joints["LowerTorso"]` if present, otherwise `0.4 * joints["Torso"]` (the renderer's 40/60
  split, without its sprint-lean / counter-twist / breathing terms).
- Input target is the sole point. The solver solves the ankle at `sole_target + (0, 0, c)` in body-local space.
  A knee-forward pole `(ss * 0.12, 1.0, 0)` selects the knee plane; law of cosines gives the knee, then the
  upper-leg frame (`-z` down the thigh, `+x` knee hinge) and `LowerLeg = [beta, 0, 0]` with negative `beta` for
  the knee bend. The foot is kept upright in the body frame with
  `Foot = (Rlt * UpperLeg * LowerLeg)^T`.
- Reach: `dmax = (a + b) * clamp(max_reach_frac, 0.05, 1.0)`, `dmin = |a - b|`. A target beyond reach is scaled
  along the ray from the hip so the **flat sole stays on the hip→target ray** at maximum extension, instead of
  merely clamping the ankle (which would slide the sole off the ray). A target closer than `dmin` clamps to the
  minimum reach along the same direction. Never produces NaN.

## R6 — single-joint aim clamp (no knee)

R6 has one rigid leg box per side, so true shortening IK is impossible. `Left Leg` / `Right Leg` is set to
`[swing, raise, 0]` in the semantic `XZY` order (`M = Ry(ey) * Rz(0) * Rx(ex)`, rest direction `-z`).
`r15_joints` is untouched on R6.

- Torso centre is `[0, 0, hip_height + 1.0]` (default `TORSO_H = 3.0`, `hip_height = 2.0`); torso matrix
  `T = Rz(z) Ry(y) Rx(x)` from `joints["Torso"]`.
- Hip pivot is `torso_centre + T * (±0.5, 0, -1.0)` using the pose `PARTS` pivot
  (`Left Leg = -0.5`, `Right Leg = +0.5` in x). Leg length default `leg_len = 2.0`; sole is
  `hip + T * LegMatrix * (0, 0, -leg_len)`.
- Solver aims the fixed-length leg from the hip toward the transformed target direction:
  `ex = asin(d_y)`, `ey = atan2(-d_x, -d_z)` in torso space. Unreachable targets (farther than `leg_len`)
  clamp to the `leg_len` sphere along the hip→target ray. Targets **closer** than `leg_len` cannot be reached
  either: the rigid leg still extends `leg_len` along the ray, so the sole lands past the target. Drift from a
  planted target is therefore `|hip_to_target_distance - leg_len|`, as small as the rigid rig allows.

## PARAMS (defaults)

```python
{
  "targets": [], "blend": 0.0,
  "hip_height": None, "leg_len": None, "max_reach_frac": 1.0,
  "r15_hip_x": 0.3516, "r15_hip_forward": 0.0645, "r15_hip_drop": 0.0662,
  "r15_upper_leg": 1.042, "r15_lower_leg": 0.766, "r15_foot_height": 0.187,
}
```

- `hip_height`: overrides neutral hip-socket height above the root (`None` = 2.0 R6 / `a + b + c` R15).
- `leg_len`: R6 total hip-to-sole length, or R15 total `a + b + c` (R15 scales `a`, `b`, `c` together).
- `max_reach_frac`: R15 reach cap as a fraction of `a + b`; R6 ignores it (fixed rigid length).
- `r15_*` geometry defaults match `assets/avatars_r15/prashna_r15/avatar.json` / `rig_meta.json`; other R15
  presets can override them via `params`.

## Recommended engine hook (integrator)

- Performer/scene bake: call `foot_locking.apply(frames, rig, {"targets": [...]})` as a post-pass after
  `Scene.bake` (like the other realism layers), only for scenes or moves that declare plant targets.
- Move authors (`bounce/moves/walk.py`, `jump.py`, `combat.py`) can emit targets for stance/landing/contact
  intervals: pass `pos` for a known contact point, omit it to hold the current stance sole, and use a short
  `blend` (0.08–0.15 s) at entry/exit. Keep `t0 <= t1` and avoid overlapping windows on the same foot unless
  intentionally sequential.
- R15 needs no renderer change: explicit `r15_joints` overrides already win; semantic `joints[Left/Right Leg]` is
  kept consistent for downstream semantic readers. R6 only writes semantic leg joints. To keep a foot reachable,
  lower `root.z` when the target is beyond `a + b` (R15) or move the root within the rigid `leg_len` sphere (R6).

## Known limits

- R6 has no knee: a rigid leg cannot shorten, so targets closer than `leg_len` overshoot along the ray and
  horizontal root travel away from a planted foot leaves a small residual drift. No root/torso compensation.
- R15 geometry is a simplified straight-bone chain: it ignores the real avatar's rest ankle/lower-leg y offsets,
  and it does not model the renderer's full R15 torso split extras (sprint lean, counter-twist, breathing) or
  its `z_pin` ground adjustment. Calibrate `r15_*` params or add rest bone offsets if visual sole alignment must
  be exact on a specific avatar.
- R15 ignores `Torso` upper-body rotation beyond the 40% `LowerTorso` split; an explicit `r15_joints["LowerTorso"]`
  overrides that split as the renderer does. Only the four R15 names per leg are written; elbow/knee procedural
  values on the other leg are untouched.
- The foot is kept flat in the body frame only: no toe/heel roll, no slope/surface normal, no foot yaw/twist
  control, and no collision avoidance with the other leg, torso, ground or props.
- Targets are static world points. There is no moving-target interpolation and no root adjustment; if the target
  goes out of reach the solver clamps as described. Omitted `pos` locks the original sole position at the frame
  nearest `t0` (not a ground-projected point), and one-frame/empty inputs are handled safely.
- Euler blending is component-wise, so very large rotation changes near ±π can take the long way around.
  Overlapping targets are applied sequentially in input order, not averaged. No Blender probe has been run by
  the feature agent; tests validate the analytic FK/solver in pure Python.
