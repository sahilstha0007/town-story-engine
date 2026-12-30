# 13 — Inertialization (moves flow into each other)

Module: `bounce/core/realism/inertialization.py` (`NAME = "inertialization"`, `RIGS = ("R6", "R15")`)
Test: `tests/test_realism_inertialization.py` — `python3 -m unittest tests.test_realism_inertialization`

## Behaviour

Bridges a pose/animation switch with decaying offsets instead of a crossfade or a hard pop (Unreal-style
inertialization):

- At the blend start `t`, the outgoing pose is `pose(t-)` (the last frame before `t`) and the incoming is
  `target(t)`.
- Pose offset `d0 = pose(t-) - target(t)`; velocity offset `v0 = v_current - v_target`, where `v_current` is a
  finite difference of the two pre-blend frames and `v_target` is the target clip's first-frame slope (0 for a
  single target pose).
- For each frame in the window, `result = target + P_g(u_g) * d0 + Dv * Q(u_v) * v0`, with per-group pose
  duration `Dg` and velocity duration `Dv` (`u_g = elapsed / Dg`, `u_v = elapsed / Dv`). With only
  `duration`, all groups and velocity use `Dg = Dv = duration` (original behaviour).
  - At `u = 0`: `P = 1`, `Q = 0` → `result = pose(t-)`, so the seam is continuous with the pre-blend frame.
  - Derivative at `u = 0`: `P'(0) = 0`, `Q'(0) = 1` → result velocity equals the outgoing velocity
    (`v_target + v0 = v_current`), so motion carries through the switch.
  - At `elapsed >= Dg` the pose offset is exactly zero; at `elapsed >= Dv` the velocity offset is exactly
    zero; once both have passed, the frame is the target pose (`<= 1e-9`).
- Frames before `t` are untouched; frame count and `t` values are unchanged.
- `duration <= 0`: immediate switch to the target from `t` on.
- Multiple transitions are applied in ascending `t` order; overlapping ones chain (each measures its offsets
  from the already-blended frames). No transitions → unchanged deep copy.

## Decay formula

- Pose envelope (quintic, monotone, zero slope at both ends):
  `P(u) = 1 - u^3 * (10 - 15u + 6u^2)` (1 − smootherstep).
- Optional bounce (`bounce >= 0`, clamped to `[0, 1]`, default `0.0`):
  `P(u) += bounce * 16u^2(1-u)^2 sin(2πu)` — value **and slope** stay 0 at both `u = 0` and `u = 1`,
  peak wobble is `<= bounce` times `d0` (the `u^2(1-u)^2` window kills the velocity kick the earlier
  `u(1-u)^2` form had at `u = 0`). Keep it small (0.1–0.3) for a soft overshoot; 0 = standard inertialization.
- Velocity envelope (quadratic×linear integral): `Q(u) = u * (1 - u)^2` (0 and slope 1 at `u = 0`, value and
  slope 0 at `u = 1`; max 4/27 ≈ 0.148 at `u = 1/3`).

## Data layout

Pose frames are the contract frames: `{"t", "root": [x, y, z, yaw], "joints": {...}, "r15_joints": {...}}`
(root studs/radians, x right, y forward, z up; joints radians). All numeric fields except `t` are blended
generically via a flattened `(path -> float)` view, so `root`, `joints`, `r15_joints` and any extra numeric
secondary lists (e.g. `staff`, cape/chain vectors) are handled without rig-specific code; strings/bools/None
(e.g. `face`, `vis`) are preserved. A numeric path missing from a pose reads as `0.0` (neutral, matching the
framework's missing-joint default); a single target pose dict never injects paths that are not already in the
outgoing frames. A target clip does bring in paths it contains (starting from `d0 = v0 = 0`). `root[3]` (yaw)
offsets are wrapped to `[-π, π]` so a yaw seam never spins the long way round.

`params["transitions"]` entries:

```python
{
  "t": 0.5,              # blend start, seconds
  "duration": 0.35,      # blend length, seconds (<= 0 = instant switch; fallback for groups without a duration)
  "target": [...],       # target CLIP: list of pose frames; frame index k after the blend start (first
                         # frame with t >= transition t) maps to target[k]; shorter clips clamp to last frame
             {...},      # OR a single target POSE dict {"root": ..., "joints": ..., "r15_joints": ...}:
                         # constant target, target velocity 0; never injects new paths
  "bounce": 0.0,         # optional per-transition override of params["bounce"]
  "durations": {...},    # optional per-transition override of params["durations"]
  "clear_fall_velocity": False,  # optional per-transition override of params["clear_fall_velocity"]
}
```

Alignment detail: the blend index `i0` is the first frame with `t >= transition.t`; elapsed time is measured
from the transition `t` (`u = (frame.t - t) / duration`), so if `t` falls between frames the seam is evaluated
slightly into the curve rather than at `u = 0`.

## Source spec mapping (three.js "Inertialization")

The course leaves a per-bone turn + hips/staff distance offset that dies on a soft curve with different
times per group, speed dies in `.2` s, and on landing the falling speed is forgotten. Mapping to this solver:

- `SOURCE_DURATIONS = {"legs": 0.4, "upper": 0.46, "staff": 0.5, "hips": 0.55, "velocity": 0.2}`.
  Pass `params["durations"] = SOURCE_DURATIONS` (or a per-transition `"durations"`) to enable them. Missing
  groups fall back to `"duration"`; `"velocity"` absent means velocity follows the pose group duration.
- Group classification is by flattened path/name, no rig table: `root` and `LowerTorso`/`pelvis`/`hip` paths
  → `hips`; joint names containing `leg`/`foot`/`toe`/`knee`/`thigh`/`shin` → `legs`; any path key containing
  `staff` → `staff`; everything else (`Torso`, `Head`, arms, hands, extras, `UpperTorso`) → `upper`.
  R6 has no `LowerTorso`, so its hips group is `root` only.
- `clear_fall_velocity` (default `False`) drops the outgoing vertical `root[2]` velocity offset at the seam;
  use it when entering a landing/guard so falling speed does not carry the root down. Other axes keep their
  outgoing velocity.

## R6 / R15 notes

- Both rigs are handled by the same generic numeric blend; `rig` is validated against `("R6", "R15")` and an
  unknown rig returns an unmodified copy.
- R6: `root` + six semantic `joints` only.
- R15: `root` + `joints` + all 15 `r15_joints` (elbows, knees, feet, hands included) are blended per channel.
  Because `blender_render.py` applies `r15_joints` overrides after its procedural bends, blending
  `r15_joints` lets a transition carry explicit R15 action-strip poses through the switch.
- Neither rig has a separate staff bone or a physical hip-height DOF. The source's staff channel only works
  if the caller supplies a numeric field such as `"staff"` on frames; no synthetic `staff`/hips bone or
  ground-height clamp (e.g. 80 cm hip floor) is invented. Missing DOF stays missing, not faked.
- Source scene checks (feet 4 cm above stone while stepping, 25 cm right-foot step, 20 cm guard-jump limit)
  are owned by foot locking / ground constraints, not this pose-space solver.

## Params

| key | default | meaning |
|---|---|---|
| `transitions` | `[]` | list of transition dicts above |
| `bounce` | `0.0` | overshoot amount (`>= 0`, clamped to 1.0); 0 = standard inertialization |
| `durations` | `None` | optional `{legs, upper, staff, hips, velocity}` seconds; `None` uses each transition's `duration` |
| `clear_fall_velocity` | `False` | drop outgoing root z velocity offset at the seam (landing) |

Invalid numbers are ignored safely: non-finite `t`/`duration` skips the transition, non-finite `bounce`
behaves as `0.0`, non-finite duration entries fall back to `duration`.

## Recommended engine hook (integrator)

- **`bounce/core/anim.py::Actor`**: add `Actor.transition(t, duration, target_clip_or_pose, bounce=0.0)`
  storing transition specs, and expose a `frames`-level helper; or apply post-bake in `Scene.bake` on the
  per-actor joint dicts (`root`/`joints`/`r15_joints`) right after the look-at pass.
- **`bounce/render/blender_render.py`** (~753–790): when an actor's `action_spans` switch an R15 action strip
  at time `t` (or `joints` switches between moves), sample the outgoing and incoming clips' joints at 30 fps
  and pass them as a transition `target` clip so the action change inertializes instead of popping. Pass
  `durations=SOURCE_DURATIONS` and `clear_fall_velocity=True` on landings if matching the course look.
- Default off / pass-through when `transitions` is empty so existing scenes do not change.

## Known limits

- Pure pose-space (Euler/root component) blend, not a root-motion or quaternion slerp solver; large yaw/limb
  rotations still blend component-wise (yaw offset is wrapped, joint Euler angles are not).
- Target clip alignment is by **frame index**, not target timestamps (`target[k]` for the k-th frame after the
  blend start); target clip's own 30 fps spacing only drives `v_target`. Clips shorter than the window clamp
  to their last frame (no looping).
- Linear blend over `joints` + `r15_joints` can double-apply if a caller supplies both rigs' joint sets for
  the same semantic joint; the renderer's override order still applies.
- Missing paths default to neutral `0.0`, so a joint present in the outgoing pose but absent from the target
  blends to `0`, not left stale.
- No automatic transition detection: the caller/integrator must supply the transition time, duration and
  target clip/pose. Foot contacts/ground penetration are not enforced during the blend.
- `bounce` is a bounded wobble on the pose offset only, not a physical spring; it is clamped to `<= 1.0`.
- `clear_fall_velocity` only zeroes `root[2]` vertical velocity; there is no ground clamp or hip-height floor.
- Nothing changes on screen until wired in `anim.py` / `blender_render.py` and checked in Blender.
