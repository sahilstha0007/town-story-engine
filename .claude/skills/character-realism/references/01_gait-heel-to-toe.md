# 01 — gait-heel-to-toe

Module: `bounce/core/realism/gait_heel_to_toe.py`
Test: `tests/test_realism_gait_heel_to_toe.py`
Rigs: `R6`, `R15`

## Behaviour

Rolls each foot through stance from the stride phase:

```
phase 0.0   heel strike      toe up    +heel_deg
phase ~0.12 foot flat        0
phase ~0.37 ball roll starts 0
phase 0.60  toe-off          toe down  -toe_deg
phase 0.60-1.0 swing recovery: -toe_deg -> +heel_deg (eases through neutral)
```

The cycle is split into `flat_frac` / `ball_frac` fractions of the stance window (`stance_frac`), eased with
smoothstep. Phase is per leg: phase 0 is that leg's heel strike. A stride-activity gate multiplies the roll by a
weight derived from the leg-swing signal, so rest / zero-stride frames get exactly zero offsets (frames are left
untouched in that case). Root is never modified. Input frames are deep-copied and never mutated.

## Phase source (priority order)

The three.js source drives the stride by ground covered, not by the clock: one full stride per 2.89 m.
With `STUD_M = 0.28` m/stud that is `stride_length = 2.89 / 0.28 = 10.3214` studs (default in `PARAMS`).

1. **Explicit clock** — `params["step_period"]` (seconds per **step**, > 0):
   phase = `(t - frames[0].t) / (2 * step_period) + phase_offset + leg_half`, where `leg_half = 0.0` for
   Left and `0.5` for Right. Stride cycle = 2 steps. Explicit `step_period` always wins (back-compatible).
2. **Distance** — `step_period` is `None` (default) and cumulative horizontal root travel
   (`root[0..1]`, `hypot` of frame-to-frame deltas, direction-agnostic / backwards also counts) exceeds
   `1e-6` studs, with `stride_length > 0`:
   phase = `cum_distance / stride_length + phase_offset + leg_half` (`leg_half = 0.5` for Right).
   Same ground covered at any frame rate gives the same phases (speed fits the legs, not a fixed beat).
   If `stride_length <= 0`, distance drive is disabled and step 3 is used.
3. **Leg swing** — fallback when the root does not move (in-place walk, fixed-root clips):
   phase is derived per leg from the semantic leg swing signal
   (`joints["Left Leg"][0]` / `joints["Right Leg"][0]`, falling back to `r15_joints["LeftUpperLeg"][0]` /
   `["RightUpperLeg"][0]`). The signal is centred on its mean, its time derivative is taken by central difference,
   and phase = `atan2(-d/dt, x)` (so max forward swing = heel strike = phase 0). `phase_offset` is still added.

In all three modes a **leg-swing activity gate** multiplies the roll: if peak leg-swing deviation is below
0.5 deg the whole sequence is treated as rest (exact copy, zero offsets, no new keys). Moving the root
without swinging the legs therefore produces no fake foot roll.

`stance_frac` below `0.5` gives a running-style flight phase (both feet in swing simultaneously). The source
uses about `0.29` at 4.71 m/s and `0.19` at 9.77 m/s; the default `0.60` is a walking double-support stance.
`stance_frac` is clamped `0.10..0.90`.

## R15 mapping

Writes `frame["r15_joints"]["LeftFoot"][0]` / `["RightFoot"][0]` (radians), **added** to any existing value
(missing joint defaults to `[0, 0, 0]`; `r15_joints` is created if absent and the offset is non-zero).

Sign convention: positive ankle x = toe up. In the renderer's world (x right, y forward, z up, yaw 0 faces +y),
a positive rotation about +x lifts the forward-pointing (+y) foot toward +z, so `+x` is heel strike (dorsiflexion)
and `-x` is toe-off (plantarflexion). The existing procedural ankle in `blender_render.py` (`-0.32 * knee`,
negative knee flex -> positive/toe-up during swing) follows the same sign, so the two are additive in sign.

## R6 mapping (clamp)

R6 has 6 semantic joints and no ankle/foot bone. The roll is approximated on the rigid leg joint, documented as a
visual cue rather than a real ankle:

| joint field | channel | offset |
|---|---|---|
| `Left Leg[2]` / `Right Leg[2]` | leg twist (`z`; Left = -twist, Right = +twist) | `-/+ 0.35 * roll` (mirrored pivot cue) |
| `Left Leg[0]` / `Right Leg[0]` | swing | `+ 0.10 * roll` (toe-up pitches leg slightly forward, toe-down back) |
| `Left Leg[1]` / `Right Leg[1]` | raise (`y`; Left = +raise, Right = -raise) | `+/- 0.12 * |roll|` (slight outward roll cue) |

All offsets are additive on existing joint values. At heel strike (roll = +18 deg) the twist cue is ~6.3 deg.
R6 cannot express true ankle pitch, toe lift, or heel/ball contact; this is a bounded approximation.

## Params (`PARAMS`)

| key | default | meaning |
|---|---|---|
| `step_period` | `None` | seconds per step (stride = 2 steps); `None` = distance phase, then leg-swing fallback |
| `stride_length` | `10.3214` | studs per full stride for distance phase (`2.89 m / 0.28 m/stud`; `<= 0` disables) |
| `heel_deg` | `18.0` | toe-up angle at heel strike (clamped 0..60) |
| `toe_deg` | `25.0` | toe-down magnitude at toe-off (clamped 0..60) |
| `stance_frac` | `0.60` | stance fraction of stride cycle (clamped 0.10..0.90) |
| `phase_offset` | `0.0` | stride-cycle fraction added to phase (mod 1) |
| `flat_frac` | `0.20` | fraction of stance easing heel strike -> flat (clamped 0..0.95) |
| `ball_frac` | `0.62` | fraction of stance where heel lift begins (clamped >= flat_frac, <= 0.99) |

R6 mapping constants `_R6_TWIST=0.35`, `_R6_SWING=0.10`, `_R6_RAISE=0.12` are module constants (not params).

Invalid/missing param values (non-numeric, `None` where a number is expected, NaN/inf) fall back to defaults;
the `params` dict is not mutated. Missing/invalid joint vectors and non-finite `t` are treated as zero /
frame index, never raise and never emit NaN. Non-dict frame entries pass through untouched.

## Recommended engine hook

- Solver: `bounce/core/realism/gait_heel_to_toe.py::apply(frames, rig, params)` works on the flat per-actor pose-frame
  list (`{"t", "root", "joints", "r15_joints"}`), i.e. the actor entries of `Scene.bake()["frames"]`.
- Baked pass: in `bounce/core/anim.py::Scene.bake` just before returning `frames` (~line 840), post-process each
  actor's frame entries (adapt `fr["actors"][name]` into the pose-frame shape, call `apply`, write back
  `joints`/`r15_joints`). This keeps walk / scurry / run / turn all covered without move-specific code.
- Phase-aware pass (preferred once wired): `bounce/moves/walk.py::_walk(actor, tt)` already knows the step
  coordinate `ph` and step duration `G["step"]`; pass `step_period=G["step"]` and compute roll per leg from the
  stance phase there, then expose as an additive ankle channel. Also `_plant` / turns can stay at zero.
- Renderer: `bounce/render/blender_render.py` lines ~882–894. Note the explicit `r15_ov` loop currently **overwrites**
  `LeftFoot`/`RightFoot` rotation after the procedural `ankle = -0.32 * knee` is set. To make this feature additive
  at render time, add `r15_ov` x onto the procedural ankle for the Foot bones instead of replacing it (or have the
  integrator merge in bake). Without that merge, an `r15_joints` foot override replaces the procedural swing ankle.
- No engine files are modified by this module; the integrator owns wiring.

## Source-spec check (three.js "Gait") vs this solver

| Source requirement | Here |
|---|---|
| Stride driven by distance covered, one stride per 2.89 m | Implemented: `stride_length = 10.3214` studs, cumulative root xy travel (distance wins over leg swing; explicit `step_period` overrides) |
| Foot lands, rolls over it, pushes off, flight | Roll profile + `stance_frac < 0.5` for flight; no ground contact solve (see limits) |
| Hips bob 86–92 cm once per step (Blue stays 94 cm) | **Not done**: root is never changed here. Hip bob belongs to root/locomotion or a separate pass; those cm values are for the source character, not our R15 (`hip 2.0609` studs ≈ 57.7 cm above foot min z 0 in normalized studs; convert with `STUD_M` before comparing) |
| No joint moves more than 10 cm between pictures | **Not guaranteed by this pass alone**: offsets are bounded in angle here (heel/toe ≤ 60°, R6 twist ≤ 21°, swing ≤ 6°, raise ≤ 7.2°); linear joint travel depends on rig limb lengths, frame rate and the input clip |
| Knee up in front, heel up behind, two short flights | Knee/heel swing comes from the input locomotion clip, not this additive foot-roll pass |

## Known limits

- Not an IK/foot-lock: the foot rotates about the ankle; heel and ball are not pinned to the floor, so the planted
  stance sole can dip/float unless `foot-locking` (02) or a root/leg compensation is wired too. No toe bone exists,
  so toe bend within the foot is not modeled. Root is never altered (no hip bob, no root height or slope).
- R6 has no ankle/foot DOF and no heel/ball: the roll is only the rigid-leg twist/swing/raise cue above, bounded
  to small angles (`_R6_*` constants). This is an approximation clamped to the available leg DOF, not a real
  ankle pitch; R6 cannot show heel-strike/toe-off contact, flight, or hip bob.
- R15 has the Foot bone only (no toe bone; `LeftFoot`/`RightFoot` x is ankle pitch). Overwriting caveat with the
  renderer's procedural swing ankle is described under "Recommended engine hook".
- Distance phase uses cumulative horizontal root travel, so sideways/backpedalling motion advances the cycle;
  the leg-swing gate only suppresses frames where the legs barely move. Root teleports between frames count as
  distance. Missing root on a frame contributes no travel.
- Swing-derived phase (fallback, fixed root) assumes alternating leg swing with clear fore/aft amplitude;
  irregular or non-walking leg motion (crouch, kick, turn kick) can produce a phase estimate.
- `phase_offset` is in stride-cycle fractions (0.5 = one step), not degrees.
- Clamps: heel/toe 0..60 deg, stance_frac 0.10..0.90, flat_frac 0..0.95, ball_frac in [flat_frac, 0.99];
  unsupported rig strings return an unmodified deep copy. No visual Blender check has been run here.
