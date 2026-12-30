# 11 — surface-normal

Module: `bounce/core/realism/surface_normal.py` · Test: `tests/test_realism_surface_normal.py` (22 tests) · Rigs: R6, R15

## Behaviour

Aligns the character's up vector to a surface normal (slopes, uneven ground, walls) over one or more time
windows, and shifts root height so the feet sit on the tilted plane. An optional `max_tilt_deg` caps how far the
body tilts from world up toward the normal (models gravity still pulling the character down). Each window eases in
over `blend` seconds from `t0` and out over `blend` seconds before `t1`; outside windows the frame is an untouched
copy. A flat normal `[0, 0, 1]` with default `ground_z = 0` is exactly identity. Deterministic, stdlib only,
never mutates inputs.

## Source spec mapping (SOURCE_PROMPTS_THREEJS.md — Surface Normal)

The source scene puts the wall on the character's right with `WALL.normal` pointing away from the wall (world `+x`
for yaw 0). It tilts the whole body **52°** away from the wall, not the full 90°, "because his weight still pulls
him down", and turns the feet the other 38° so the soles lie flat on the stone. In this module:

- **Torso tilt 22–52°:** pass `max_tilt_deg: 52` (global or per window) with a wall normal — exact 52° body tilt
  from world up along the normal's azimuth, equivalent to tilting 52° away from the wall. Default `None` keeps the
  original full alignment (90° on a wall).
- **Feet / soles (38° counter, flat on stone):** **not applied — documented clamp, not faked.** R6 exposes rigid
  leg joints only and R15's feet are procedural in the renderer; there is no foot-plant / sole IK here. The module
  never writes `Left Leg`/`Right Leg`, `LeftFoot`/`RightFoot` or adds foot keys.
- **Hips 67 cm off the wall / course carrying the body:** root x/y translation along the wall stays with the move's
  trajectory; this module only adds a plane-height root z on slopes (`|nz| >= min_nz`) and leaves root x/y/yaw and
  wall root z untouched.
- **Hold the ball of each standing shoe on one spot / sliding < 3 cm / nothing in the wall:** foot locking on the
  wall frame is feature 02 (`foot-locking`) plus collision checks, not this solver; no sliding metric is solved or
  asserted here.
- **"Play the recorded Run even if word 1 is off":** this feature has no word-1 gate; it simply transforms whatever
  frames are given (`apply` with no surfaces returns an exact copy).

## Maths and sign conventions

World axes: `x` right, `y` forward, `z` up; root yaw in radians, yaw 0 faces `+y`.
Character frame for yaw `y`:

- right = `(cos y, sin y, 0)`, forward = `(-sin y, cos y, 0)`, up = `(0, 0, 1)`

Normalise the world normal `n = (nx, ny, nz)` and project it into the yaw frame:

- `nr = n·right = nx cos y + ny sin y`
- `nf = n·forward = -nx sin y + ny cos y`
- `nu = nz`

Torso euler is `[-pitch, +roll, twist]` with matrix `Rz(twist)·Ry(roll)·Rx(-pitch)` (anim.py `_euler`, order XYZ):
positive pitch leans forward (up tips toward +forward), positive roll leans to the character's own right (up tips
toward +right). Solving `Ry(roll)·Rx(-pitch)·(0,0,1) = (nr, nf, nu)`:

- `pitch = atan2(nf, hypot(nr, nu))`
- `roll  = atan2(nr, nu)` (0 when the normal is exactly ±forward; pitch then carries the full ±90°)

Optional tilt cap (`max_tilt_deg` in `[0, 180]`, converted to radians): let `θ = acos(clamp(nu, -1, 1))` be the
full tilt from world up (`+z`) toward the normal. If `θ > cap`, the normal is rotated toward `+z` along the same
azimuth to angle `cap`: horizontal `(nr, nf)` is scaled by `sin(cap) / sin(θ)` and `nu = cos(cap)`, then `pitch`
and `roll` are solved from that capped vector. This is an exact cap on the up-vector angle that preserves the
normal's horizontal azimuth; `cap = 0` leaves the body upright, `cap >= θ` equals uncapped alignment. The cap
affects **tilt only** — plane height still uses the true uncapped normal. (A ceiling normal `[0,0,-1]` has
undefined azimuth; capping it gives upright body `pitch = roll = 0` rather than guessing an axis.)

Torso euler delta = `[-pitch, +roll, 0]`; head counter delta = `[+pitch, -roll, 0]` (approximately keeps the head's
gaze level; exact only for a single tilt axis, second-order residual for combined pitch+roll on large tilts).
The twist channel is never touched.

Plane height at the character's root `(x, y)`: with anchor `(ax, ay, az)`,

- `z_plane = az - (nx (x - ax) + ny (y - ay)) / nz`
- anchor = window `point` if given, else `(0, 0, ground_z)`
- weight `w(t) = clamp(min((t - t0)/blend, (t1 - t)/blend), 0, 1)` (1 inside when `blend <= 0`)
- root z += `w · z_plane`. Root height is relative to z = 0, so a plane anchored at z = 3 lifts the feet by 3.

## R6 / R15 mapping

| Rig | Torso tilt delta | Head counter | Root height |
|---|---|---|---|
| R6 | `joints["Torso"] += [-pitch, +roll, 0]` (legs are children, so they tilt with it) | `joints["Head"] += [+pitch, -roll, 0]` | `root[2] += w · z_plane` |
| R15 | `r15_joints["LowerTorso"] += 0.4 · [-pitch, +roll, 0]`, `r15_joints["UpperTorso"] += 0.6 · [-pitch, +roll, 0]` | `r15_joints["Head"] += [+pitch, -roll, 0]` | `root[2] += w · z_plane` |

R15 uses the same 40/60 lower/upper torso split as `bounce/render/blender_render.py` (R15 torso branch, ~lines
822–828); both bones are XYZ and their rotations accumulate, so the torso as a whole tilts by the full angle
(second-order error for combined pitch+roll). Semantic `joints["Torso"]` is left unchanged on R15 because the
renderer's explicit `r15_joints` overrides are applied last and would replace it. Missing joints default to
`[0, 0, 0]`.

## Params

```python
PARAMS = {
    "surfaces": [],    # [{"t0": s, "t1": s, "normal": [x, y, z],
                       #   "point": [x, y, z]?, "blend": s?}, ...]
    "blend": 0.25,     # default ease in/out per window edge, seconds
    "ground_z": 0.0,   # plane anchor height at the origin when a window has no "point"
    "min_nz": 0.25,    # |normal.z| below this = wall/ceiling: tilt only, root z untouched
    "max_tilt_deg": None,  # optional cap on body tilt from world up (deg); None = full alignment
}
```

- `normal` need not be unit; zero / non-finite normals and invalid windows (`t1 < t0`, bad `point`) are skipped.
- `max_tilt_deg` may be set globally or per window (`"max_tilt_deg"` key in the surface dict). A numeric finite
  window value wins (clamped to `[0, 180]`); an explicit window `None` means uncapped for that window; an invalid
  window value (string / NaN / inf) falls back to the global value. An invalid global value falls back to `None`.
- Invalid `blend` values (non-numeric / non-finite global or per-window) fall back to the default `0.25` (or the
  valid global value for a window), and negative / zero blend means a hard step.
- Multiple windows accumulate additively (evaluated in sorted `t0, t1` order; list order does not matter).
  Overlapping windows sum their tilts and height shifts — keep them non-overlapping in practice.
- `t0 == t1` with `blend = 0` applies for that exact instant only.
- Source wall preset: `{"normal": [1, 0, 0], "max_tilt_deg": 52}` (wall on character's right).

## Recommended engine hook

In `bounce/core/anim.py::Scene.bake`, after the per-actor pose is assembled for each frame, gather each actor's
frames as pose frames (`t`, `root = [x, y, z, yaw]`, `joints = eul`, plus `r15_joints` for R15) and run
`surface_normal.apply(actor_frames, rig=..., params={...})` once per actor over the baked timeline, then write the
returned root z and joints back into `fr["actors"][name]`. Alternatively wrap the finished `frames` list of
`bake.json` (same shape) before serialising. Per-surface params should come from the scene/move definition
(terrain or prop normal + point, window times, blend). The Blender renderer's R15 `z_pin` (stance knee flex) is
applied on top of root z and composes with the height shift.

## Known limits and clamps (missing DOF is documented, never faked)

- **No root pitch/roll channels:** the root only carries `(x, y, z, yaw)`, so the full-body tilt goes through the
  torso. That works for slopes (legs are torso children on R6 and inherit the tilt); on R15 the legs sit under the
  root/lower body and inherit only the LowerTorso 40% share, and the rendered knee/ankle procedural bends are not
  re-solved for the slope. For walls or steep surfaces the pose is approximate / stylistic: feet do not stick to a
  vertical plane, and foot placement on slopes is not IK-solved (feet follow the tilted torso, not the plane).
- **No foot counter-rotation / sole IK:** with `max_tilt_deg` below the surface angle (source wall: 52° torso,
  remaining 38° on the feet), the remaining foot tilt is intentionally **not** written. R6 has no foot joint, and
  R15 foot/ankle orientation is procedural in the renderer; existing leg/foot channels are left untouched. Soles
  therefore do not lie flat on a wall — add foot IK / foot locking for that.
- **No foot sliding solve:** holding the ball of a standing shoe on one spot of the wall/plane (source < 3 cm
  sliding check) is feature 02 `foot-locking` in the surface frame; this module only tilts the torso and translates
  root z. It does no collision check against the wall/props.
- **Head counter is additive euler negation** (see above), not a full look-at; existing look-at / head keys are
  preserved and simply counter-tilted.
- **Walls and ceilings:** when `|nz| < min_nz` (default 0.25, i.e. steeper than ~75° from horizontal, including
  vertical walls), the tilt still applies (up to ±90° uncapped, or `max_tilt_deg` if set) but the plane height
  solve is skipped and root z is left unchanged, so a wall cannot divide by near-zero `nz` or push/pull root
  height. On a steep-but-not-wall ramp (`|nz| >= min_nz`) the height shift is exact and can be large far from the
  plane anchor; place `point` near the action or raise `min_nz` to treat it as a wall. An exact vertical normal
  (`nz = 0`, even with `min_nz = 0`) still skips the height solve.
- **Ceiling normal `[0, 0, -1]`:** uncapped, roll = 180° flips the torso upside down; not a supported use case.
  Capped (any finite `max_tilt_deg <= 90°`), the azimuth is undefined, so the result is an upright body with no
  NaN (documented clamp).
- **R15 torso split 40/60** matches the renderer but pitch and roll do not commute, so for large combined tilts
  the accumulated two-bone rotation differs slightly from one exact rotation; torso twist is never changed.
- Surface changes at window edges are smoothed only within `blend`; a frame jump at a window with `blend = 0` is
  an intentional hard switch.
- Tests cover both rigs, the 52° wall preset with untouched feet, azimuth/plane-height under cap, cap clamping,
  invalid blend/cap fallbacks, determinism, non-mutation and malformed inputs; no Blender probe has been run by the
  feature agent.
