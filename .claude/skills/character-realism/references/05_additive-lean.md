# 05 — additive-lean (Additive lean into turns)

Module: `bounce/core/realism/additive_lean.py` · Test: `tests/test_realism_additive_lean.py`
Rigs: **R6 + R15** · `NAME = "additive-lean"`

Source: `SOURCE_PROMPTS_THREEJS.md` → **Additive Lean**. Units from its header: **1 stud = 0.28 m**
(`STUD_M`), **g = 9.81 m/s²**. Speeds in m/s = studs/s × 0.28.

## Behaviour

The body tilts sideways into a bend on top of the existing pose frames, by the angle physics asks for:

```
tan(lean) = v_m² · bend / g        bend = 1 / R, signed (+ = left turn)
=> lean = atan(v_m · yaw_rate / g)  with v_m = speed_studs · 0.28
```

- Source check: 4.71 m/s on a 9 m radius (bend = 1/9 m⁻¹, yaw_rate = 0.523 rad/s) →
  `atan(4.71² / 9 / 9.81) = 14.1°`, reproduced by `test_source_example_14_degrees`.
- `place.bend` ramp: the physical bend grows over the **first 3 m** of a turn (`bend_ramp_m = 3.0`),
  measured as horizontal arc length travelled in the current continuous bend. The lean target is
  multiplied by `clamp(arc_m / bend_ramp_m, 0, 1)` before `atan`. A straight frame or a turn-sign
  change resets the arc counter.
- Turns only: **on a straight line nothing changes** (source: "On the straight part, at gait, not one
  thing may have changed"). The old forward speed-pitch is kept only as a legacy opt-in
  (`max_pitch_deg > 0`, default now `0`).
- Additive pass over pose frames: existing torso/head keys are preserved and the lean deltas are
  summed on top. Root translation and yaw are never modified. Straight / static / bucket frames stay
  a bit-exact copy of the input.

## Derived quantities and sign conventions

Frame contract: `root = [x, y, z, yaw]` (studs/radians; x right, y forward, z up; **yaw 0 faces +y**,
**forward = (-sin yaw, cos yaw)**, **yaw + = turn left**). Torso euler `[x, y, z] = [-pitch, roll, twist]`
with **pitch + = lean forward**, **roll + = lean toward own right**.

Per frame (central finite difference, one-sided at clip ends, horizontal only; z bob excluded):
- `speed = hypot(vx, vy)` studs/s; `yaw_rate = wrap(yaw[b] - yaw[a]) / dt` rad/s.
- Physical roll target (default): `roll_deg = clamp(degrees(atan(-ramp · speed·0.28 · yaw_rate / 9.81)), -max_roll_deg, +max_roll_deg)`.
  - left turn `yaw_rate > 0` → negative euler roll → **lean left (into the turn)**
  - right turn `yaw_rate < 0` → positive euler roll → **lean right (into the turn)**
  - in-place spin (`speed = 0`) → lean 0 (no radius / no lateral acceleration)
- Magnitude only enters through `yaw_rate × speed`, so a sharper or faster bend leans more, with
  `atan` saturation rather than a linear gain.
- Legacy linear roll: if `turn_gain` is explicitly passed a number (not `None`), the old
  `roll_deg = -turn_gain · yaw_rate · speed` (deg per rad/s · studs/s) is used and the 3 m ramp is
  skipped. Default `turn_gain = None` → source physics.
- Smoothing: first-order exponential filter on the derived pitch/roll targets, time constant
  `tau = response_frames · nominal_dt` (first positive `dt`, fallback 1/30 s),
  `alpha = 1 - exp(-dt / tau)`; `response_frames = 0` disables smoothing.
- Counter-rotation (source: "turn his neck back by 30 percent and his head by another 35 percent"):
  `counter_roll = clamp(neck_counter + head_counter, 0, 1)` (default 0.30 + 0.35 = **0.65**);
  applied as `hy = -counter_roll · dy` on `Head` (35 % of the body lean remains on the head).

Euler deltas: `dx = -radians(pitch_deg)`, `dy = +radians(roll_deg)`.

## R6 / R15 joint mapping (missing DOF clamps)

| Rig | Body tilt | Head |
|---|---|---|
| **R6** | `joints["Torso"]` += `(dx, dy, 0)` — Torso is the body root in R6, so arms/legs/head tilt with it | `joints["Head"]` += `(hx, hy, 0)` |
| **R15** | `r15_joints["LowerTorso"]` += `(0.4·dx, dy, 0)` — hips carry the **whole-body sideways tilt**; `r15_joints["UpperTorso"]` += `(0.6·dx, 0, 0)` (legacy pitch keeps the renderer's 40/60 split) | `joints["Head"]` += `(hx, hy, 0)`, and `r15_joints["Head"]` += `(hx, hy, 0)` when that key exists (renderer applies R15 overrides last) |

- **No neck bone on either rig**: the source's 30 % neck and 35 % head counters cannot be keyed
  separately; they are summed onto `Head` (65 % total, clamp to 1.0). This is a documented clamp,
  not a faked neck joint.
- **No hips translation / ground pivot**: pose frames have no hip position channel and the source
  forbids moving the root ("not king.root, because the camera follows the root"). The tilt is
  therefore a rotation about the hips (`LowerTorso` / `Torso`), not a true pivot about the ground
  point under the character: there is no lateral hip shift or hip drop.
- **No foot re-plant**: source also asks to put the standing foot back on its spot and keep the shoe
  edge out of the stone. This module does no leg IK and does not fake it; the integrator must run
  feature 02 `foot-locking` **after** this pass (order: additive-lean → foot-locking).
- R15 base preservation: `r15_joints` overrides replace the renderer's 40/60 torso split. If
  `LowerTorso` / `UpperTorso` are absent, the module seeds them from the semantic `joints["Torso"]`
  split (`0.4` / `0.6`) before adding the deltas; if already present, deltas are added on top. The
  renderer's procedural sprint-lean, counter-twist and breathing on those bones are still replaced
  on frames carrying the override (integrator note).
- Missing joints default to `[0, 0, 0]`; missing/non-finite root = rest; missing `r15_joints` is
  created only on frames with a non-zero delta. Empty list, 1-frame input, unknown rig (unmodified
  copy) never raise. No other joints are modified.

## Params (`PARAMS` defaults)

| Key | Default | Meaning |
|---|---|---|
| `max_pitch_deg` | `0.0` | **legacy** forward speed-pitch cap; `0` = off (source: straight line unchanged) |
| `speed_ref` | `20.0` | legacy horizontal speed (studs/s) where forward pitch reaches `max_pitch_deg` |
| `turn_gain` | `None` | `None` = source physics `tan(lean)=v²·bend/g`; number = legacy linear deg per (rad/s × studs/s), no 3 m ramp |
| `max_roll_deg` | `25.0` | clamp on `|lean|` into a turn (source example 14° fits; old default was 10°) |
| `bend_ramp_m` | `3.0` | metres of turn arc over which the physical bend/lean grows (`0` = instant) |
| `response_frames` | `3.0` | exponential filter time constant in frames (`0` = off) |
| `neck_counter` | `0.30` | source neck counter share (merged onto Head) |
| `head_counter` | `0.35` | source head counter share added to `neck_counter` for roll; **also the legacy pitch counter** |

`params` partially overrides `PARAMS`; unknown keys are ignored; non-finite values fall back to
defaults. Magnitudes are clamped per axis (`|pitch| ≤ max_pitch_deg`, `|roll| ≤ max_roll_deg`);
smoothing is a convex filter, so the caps hold on every frame.

## Recommended engine hook (integrator, P1)

Post-pass over each actor's baked pose frames at the end of `bounce/core/anim.py::Scene.bake` (or
where the per-actor frame list is assembled):

```python
from bounce.core.realism import additive_lean, foot_locking

rig = "R15" if actor_is_r15 else "R6"
actor_frames = additive_lean.apply(actor_frames, rig=rig)   # optionally params
# then re-plant standing feet (feature 02) to compensate the whole-body tilt
```

Do **not** wire it inside `walk.py` layers: it is a frame-list pass (needs root finite differences
over neighbours). For R15, either feed the R15 base torso into `r15_joints` (so 0.4/0.6 offsets sum
correctly) or apply the lean delta into the split in `bounce/render/blender_render.py` instead of via
`r15_joints` overrides. Verify the look in a Blender probe before enabling by default.

## Known limits

- Bend detection uses root yaw finite differences over the clip; if a clip starts mid-bend the 3 m
  ramp starts from zero at the clip start (history before the clip is unknown), and `response_frames`
  smoothing leaves a decaying tail after an abrupt stop or sign change.
- Turn-sign change resets the ramp; the 30 fps `response_frames` filter then smooths the transition.
- `speed` is horizontal magnitude only; no slope alignment (feature 11) and no distinction between
  forward/backpedal/sidestep.
- No foot IK here: feet tilt with the body and can leave/lose contact until feature 02 runs; no leg
  tripod/inside-leg load or foot re-plant.
- R6 has only a rigid `Torso`; R15's renderer procedural torso split additions are overridden on
  frames where `LowerTorso`/`UpperTorso` are written (see above).
- Not verified in Blender here (agent phase P0) — solver + unit test only.
