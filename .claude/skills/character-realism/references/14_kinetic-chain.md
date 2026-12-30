# 14 — kinetic-chain (bottom-up pulse wave)

Module: `bounce/core/realism/kinetic_chain.py` · Test: `tests/test_realism_kinetic_chain.py`
Status: solver only (integrator wires it; see "Engine hook" below).

## Behaviour

`apply(frames, rig="R6", params=None)` adds one additive pulse wave per entry in `params["chains"]` on top of the
existing pose values. Nothing is replaced, keys not touched by an active chain are left as-is, and the input list /
frames / joint dicts are deep-copied before editing.

- **Chain entry** (`params["chains"]` is a list of dicts):

  | Key | Default | Meaning |
  |---|---|---|
  | `t` | `0.0` | chain start time in seconds (frame-time axis, same as `frame["t"]`) |
  | `kind` | `"strike"` | `"strike"`, `"throw"`, `"reach"`, `"step"` (unknown kind -> chain skipped) |
  | `side` | `"right"` | acting side (`"left"` / `"right"`; anything else falls back to `"right"`) |
  | `strength` | `1.0` | scalar gain on the whole chain (clamped `>= 0`) |
  | `delay_frames` | `1.0` | time step between consecutive joints, in frames at `fps` |
  | `duration_frames` | `6.0` | length of each joint pulse, in frames at `fps` |
  | `amplitude_scale` | `1.0` | second gain on the whole chain (clamped `>= 0`) |
  | `hit_t` | `None` | absolute impact time (seconds, frame time axis). On a `strike`, switches the peak schedule to the source-spec offsets below and ignores `t`/`delay_frames`; on other kinds it is ignored for timing (only enables `hitstop`) |
  | `hitstop` | `0.0` | freeze seconds starting at `hit_t` (source spec `0.085`, constant `HITSTOP_SEC`); ignored without a finite `hit_t` or when `<= 0` |

  `strength == 0`, `amplitude_scale == 0` or `duration_frames <= 0` -> chain skipped. Missing/None entries use the
  defaults; non-numeric values fall back to the defaults; non-finite values are discarded.

- **Source-spec strike timing (`hit_t`)**: when a `strike` chain has a finite `hit_t`, each joint's pulse **peak**
  is placed at `hit_t + spec_offset_i` instead of `t + i * delay_frames / fps` (so `start_i = peak_i - peak_pos *
  dur`, with `dur = duration_frames / fps` unchanged). Offsets come from the source prompt ("hips fastest about
  .16 seconds before the hit, upper arm .11, forearm .06, hand .04, and the end of the staff comes last"):

  | role / bone (R15) | peak offset (s) | R6 bone (collapsed) |
  |---|---|---|
  | `FOOT` (opposite Foot) | `-0.22` | — (no foot bone) |
  | `LOWERLEG` (opposite LowerLeg) | `-0.19` | — (collapsed into Leg) |
  | `UPPERLEG` (opposite UpperLeg; **hips**) | `-0.16` | opposite `Leg` (`-0.16`) |
  | `LOWER_TORSO` | `-0.148` | — (collapsed into Torso) |
  | `UPPER_TORSO` | `-0.132` | `Torso` (`-0.132`) |
  | `COUNTER_ARM` (opposite UpperArm) | `-0.122` | opposite `Arm` (`-0.122`) |
  | `HEAD` | `-0.115` | `Head` (`-0.095`) |
  | `UPPER_ARM` (acting UpperArm) | `-0.11` | acting `Arm` (`-0.11`) |
  | `LOWER_ARM` (acting LowerArm) | `-0.06` | — (collapsed into Arm) |
  | `HAND` (acting Hand) | `-0.04` | — (collapsed into Arm) |

  Only `strike` has source-spec offsets; `throw` / `reach` / `step` keep the uniform `delay_frames` schedule even
  when `hit_t` is set. R6 has no foot/knee/pelvis/forearm/hand bones, so its schedule has 5 peaks; the missing
  joints are clamped, not faked. **Staff tip**: no staff bone exists on R6 or R15 (the hand is the last articulated
  joint), so "the end of the staff comes last" is documented as a limit — the staff is rigidly attached to the
  hand in the renderer and cannot peak later than it here.
- **Hitstop (`hit_t` + `hitstop`)**: time freezes for `hitstop` seconds at `hit_t`, as in the source ("stop him
  for .085 seconds, as if the staff got stuck, and only then let him follow through"). Implemented as a time
  remap on the input track: output time `t` samples source pose time `s(t) = hit_t` inside `[hit_t, hit_t +
  hitstop)` and `s(t) = t - hitstop` after it (identity before). Frame count and every frame `t` are unchanged;
  `root`, `joints` and `r15_joints` are linearly interpolated at `s(t)` (extra keys preserved from the output
  frame). Overlapping hitstop windows merge. Pulses are evaluated at the same remapped source time, so they
  freeze too. With `hitstop == 0` or no `hit_t`, frames are not resampled at all.
  `hitAt = WHEN.fight.lastRightStep + 1.84` from the source maps to passing `hit_t = that absolute time` on the
  chain; nothing is written back to frames (other modules read the same clock from the integrator).
- **Timing**: `fps = params["fps"]` if positive, else inferred as `1 / median(positive frame dt)`, else `24.0`.
  Joint at position `i` (0 = bottom) starts at `start_i = t + i * delay_frames / fps` and runs for
  `dur = duration_frames / fps`. The last joint ends at `t + (n - 1) * delay_frames / fps + dur`.
- **Pulse**: for local time `u = (frame_t - start_i) / dur` in `(0, 1)`, `pulse(u) = smooth(u / peak_pos)` for
  `u < peak_pos`, else `smooth((1 - u) / (1 - peak_pos))`, with `smooth(x) = x*x*(3 - 2*x)`. It is 0 at
  `start_i`, 1 at `start_i + peak_pos * dur` (default `peak_pos = 0.35`, clamped to 0.05..0.95), and 0 again at
  `start_i + dur`; the slope is zero at all three points, so there is no step at chain start/end. Frames at or
  outside `[start_i, end_i]` are not modified.
- **Amplitude**: `gain = weight_i * strength * amplitude_scale * pulse(u)`. Each chain has an explicit per-joint
  weight schedule (tables below) and a per-role euler direction vector (radians at weight 1, see module
  `_PROFILES`). The added offset is `vec * gain` per component, clamped to `±max_rad` (`1.5 rad` default).
  Clamping applies to the **added offset only** — the authored pose value is kept, so a joint already at 2.4 rad
  stays at 2.4 rad plus at most `max_rad`.
- **Signs** (frame coords, radians): limbs are `[swing, raise, twist]` with `Right Arm/Leg = [swing, -raise, twist]`
  and `Left Arm/Leg = [swing, +raise, -twist]` (`anim.joint_eulers`); `Torso = [-pitch, roll, twist]`;
  `Head = [-nod, tilt, turn]`. In the profiles `s = +1` for `side="right"`, `s = -1` for `side="left"`; the
  opposite side is `-s`. So for a right-side strike: opposite (left) leg drives, torso twists +z, acting arm
  swings +x and twists across the chest (+z), counter (left) arm swings back (-x).
- **Safety**: empty input -> `[]`; 1-frame input is valid; unknown rig (`rig.upper()` not in `("R6","R15")`) -> deep
  copy unchanged; no chains / empty chains / non-list chains -> deep copy unchanged; chain entirely outside the
  track or a track too short to contain any joint start -> deep copy equal to input; deterministic (no random,
  clock or module state).

## R6 / R15 mapping

All frame joint values and all profile vectors are **radians**; `max_rad` and `peak_pos` are the only scalar
`PARAMS` tunables (`fps` optional). R15 writes only `frame["r15_joints"]` (15-joint `rig_meta` names, importer
`XYZ` order as applied by `blender_render.py`); R6 writes only `frame["joints"]` (6 semantic joints, `JOINT_ORDER`
per part). Neither rig writes the other's dict; `joints` on R15 frames is untouched (the renderer's 40/60 torso
split and procedural elbow/knee/ankle are not re-solved).

### R15 joint orders (bottom -> top)

| kind | order (index 0 -> last) | lead | ends at |
|---|---|---|---|
| `strike` | `OFoot -> OLowerLeg -> OUpperLeg -> LowerTorso -> UpperTorso -> OUpperArm (counter) -> Head -> SUpperArm -> SLowerArm -> SHand` | opposite foot/leg | acting hand |
| `throw` | same order as `strike` | opposite foot/leg | acting hand |
| `reach` | `SFoot -> SLowerLeg -> SUpperLeg -> LowerTorso -> UpperTorso -> OUpperArm (counter) -> Head -> SUpperArm -> SLowerArm -> SHand` | same-side foot/leg | acting hand |
| `step` | `SFoot -> SLowerLeg -> SUpperLeg -> LowerTorso -> UpperTorso -> OUpperArm -> OLowerArm -> OHand -> Head` | stepping (same-side) foot/leg | opposite arm swing, then head follow |

`S` = acting side (`Left`/`Right` prefix from `side`), `O` = the opposite side. `Head` in `step` is the trailing
passive follow after the opposite arm; in the other kinds it sits between the spine and the acting arm so the
acting hand stays the end of the chain. `OPP_*` roles differ from `UPPER_ARM`/`LOWER_ARM`/`HAND`: for `step` the
arm on the opposite side swings **forward** (+x) and the torso shoulders counter-rotate opposite to the pelvis.

### R6 collapsed orders

R6 has no foot, knee, elbow, hand, or separate pelvis bones. The collapse is: `Foot+LowerLeg+UpperLeg -> Leg`
(uses the `UPPERLEG` profile: hip drive swing +x), `LowerTorso+UpperTorso -> Torso` (uses the `UPPER_TORSO`
profile), `UpperArm+LowerArm+Hand -> Arm` (uses the acting arm / opposite arm profile; no wrist snap possible),
`Head -> Head`. The counter arm is kept as a single `Arm` joint (`COUNTER_ARM` profile).

| kind | order (index 0 -> last) |
|---|---|
| `strike` / `throw` | `OLeg -> Torso -> OArm (counter) -> SArm -> Head` |
| `reach` | `SLeg -> Torso -> OArm (counter) -> SArm -> Head` |
| `step` | `SLeg -> Torso -> OArm (forward swing) -> SArm (counter back) -> Head` |

R6 has 5 entries instead of R15's 9–10, so with the same `delay_frames` the whole R6 chain finishes ~4–5 frames
earlier at 24 fps. R6 `step` uses a `COUNTER_ARM` profile entry (same-side arm pulls back) that only exists in
the `step` profile table.

### Source spec checklist (word 14, "Kinetic Chain")

| Source requirement | Status in this solver |
|---|---|
| Order bottom-up: leg -> hip -> torso -> shoulder -> elbow -> hand | Implemented via chain orders + uniform delay, or exact offsets with `hit_t` |
| Hips fastest ~.16 s before hit, upper arm .11, forearm .06, hand .04 | Implemented as `hit_t` spec peak schedule (R15); R6 collapses forearm/hand into `Arm` |
| "the end of the staff comes last" | **Clamped**: no staff joint/bone in R6 or R15 contract; hand (`-0.04`) is the last joint |
| Hit stop `.085` s at hit, then follow-through | Implemented via optional `hitstop` (`HITSTOP_SEC = 0.085`) time freeze; see limit on track tail |
| `hitAt = WHEN.fight.lastRightStep + 1.84` | Caller passes `hit_t`; solver does not compute clip/clip timing |
| "If word 13 is off, cut from run into guard and strike anyway" | Not a gate on word 14: there is no on/off gate for kinetic chain; the condition concerns inertialization (13) and the caller's clip choice. This solver has no gate param, so it always runs when chains are supplied |
| Hold feet on spots (right until 1.2 s and from 1.833 s, left from .333 s) | **Not implemented**: needs world-space foot contact / leg IK, which this joint-rotation-only solver does not have; pair with `02_foot-locking`. Feet are never faked as locked |
| "No foot slides more than 5 cm" | Acceptance check for the integrated Blender probe, not measurable from pose radians alone here |
| Units | Only time quantities are used (seconds, `fps`, `hit_t`, `hitstop`); angles are radians. Source metres/studs do not enter this solver |

### Amplitude weight schedules (aligned with each chain order)

| kind | R15 weights (by index) | R6 weights (by index) |
|---|---|---|
| `strike` | `[0.55, 0.65, 0.85, 0.70, 1.00, 0.50, 0.35, 0.95, 0.80, 0.90]` | `[0.70, 0.95, 0.50, 1.00, 0.35]` |
| `throw` | `[0.60, 0.75, 1.00, 0.80, 1.05, 0.45, 0.35, 1.00, 0.80, 0.95]` | `[0.80, 1.00, 0.45, 1.05, 0.35]` |
| `reach` | `[0.45, 0.50, 0.65, 0.55, 0.85, 0.40, 0.35, 1.00, 0.85, 0.80]` | `[0.55, 0.80, 0.40, 1.00, 0.35]` |
| `step` | `[0.60, 0.75, 0.95, 0.55, 0.85, 0.80, 0.70, 0.60, 0.35]` | `[0.85, 0.70, 0.85, 0.55, 0.35]` |

Force builds from the ground through the hip/pelvis into the spine / acting limb and falls off on the head and
counter-limb; the wave travels upward in time (delay) while the torso and acting arm carry the peak amplitude,
and the hand/forearm carry a smaller, delayed whip.

Base direction vectors (radians at weight 1, `s = +1` right / `-1` left):

| role | `strike` | `throw` | `reach` | `step` |
|---|---|---|---|---|
| `FOOT` | `(-0.25, 0, 0)` | `(-0.30, 0, 0)` | `(-0.18, 0, 0)` | `(0.20, 0, 0)` |
| `LOWERLEG` | `(0.45, 0, 0)` extend | `(0.55, 0, 0)` | `(-0.30, 0, 0)` soften | `(-0.45, 0, 0)` flex |
| `UPPERLEG` | `(0.55, 0, 0)` | `(0.65, 0, 0)` | `(0.28, 0, 0)` | `(0.55, 0, 0)` |
| `LOWER_TORSO` | `(-0.15, 0.05s, 0.30s)` | `(-0.20, 0.05s, 0.35s)` | `(-0.08, 0.03s, 0.15s)` | `(0.05, 0, 0.14s)` |
| `UPPER_TORSO` | `(-0.35, 0.10s, 0.50s)` | `(-0.45, 0.10s, 0.55s)` | `(-0.22, 0.08s, 0.28s)` | `(-0.12, -0.04s, -0.24s)` |
| `COUNTER_ARM` | `(-0.55, 0.20s, -0.15s)` | `(-0.45, 0.25s, -0.20s)` | `(-0.30, 0.18s, -0.10s)` | `(-0.55, -0.20s, -0.15s)` |
| `OPP_ARM` / `OPP_FOREARM` / `OPP_HAND` | — | — | — | `(0.55, 0.10s, -0.15s)` / `(0.25, 0, 0)` / `(0.20, 0, 0)` |
| `HEAD` | `(-0.15, 0, -0.20s)` | `(-0.10, 0, -0.15s)` | `(-0.08, 0, 0.18s)` | `(-0.04, 0, 0.08s)` |
| `UPPER_ARM` | `(1.00, -0.15s, 0.30s)` | `(1.15, -0.10s, 0.20s)` | `(0.85, -0.22s, 0.18s)` | — |
| `LOWER_ARM` | `(-0.40, 0, 0)` | `(-0.30, 0, 0)` | `(-0.35, 0, 0)` | — |
| `HAND` | `(0.50, 0, 0)` | `(0.60, 0, 0)` | `(0.25, 0, 0)` | — |

## Params (defaults in `PARAMS`)

| Param | Default | Meaning |
|---|---|---|
| `chains` | `[]` | list of chain dicts (see schema above); absent/empty -> unmodified copy |
| `fps` | `None` | explicit fps override; `None` -> median frame-dt inference, else `24.0` |
| `max_rad` | `1.5` | per-component clamp on the added rotation (radians); authored pose is not clamped |
| `peak_pos` | `0.35` | pulse peak position inside `duration_frames`, clamped to `0.05..0.95` |

`CHAIN_DEFAULTS` holds the per-chain defaults (`t=0.0, kind="strike", side="right", strength=1.0,
delay_frames=1.0, duration_frames=6.0, amplitude_scale=1.0, hit_t=None, hitstop=0.0`).
`HITSTOP_SEC = 0.085` is exported as the source-spec freeze length (not a default: `hitstop` stays `0.0` so
existing callers are unchanged unless they opt in).

## Recommended engine hook (integrator)

- Call once per actor on the baked/exported frame list, after the move's own keys and before render overrides:
  `frames = kinetic_chain.apply(frames, rig="R15" if rig.type == "R15" else "R6", params={"chains": [...]})`.
  For R15, the renderer's generic `r15_ov` loop (~`blender_render.py` lines 889–900) overwrites
  `rj[bname].rotation_euler` for any bone present in `st["r15_joints"]`; the chain offsets added to
  `r15_joints` therefore win over the procedural elbow/knee/ankle bends for those bones on active frames. That
  is the intended additive-on-joints behaviour, but it means the chain pulses replace the procedural bend
  during the pulse window and missing bones default to `[0, 0, 0]`. For R6 the offsets flow straight through
  `joints`.
- **`bounce/moves/combat.py`** (`jab_cross`, `uppercut`, `roundhouse_kick`): the timings are already wind-up ->
  strike -> follow-through. Anchor `t` at the wind-up start (`t` in `jab_cross`, `t` in `uppercut`, `t` in
  `roundhouse_kick`) with `kind="strike"`, `side` from `hand`/`leg`, `strength=0.6` for `jab_cross`, `0.85` for
  `uppercut`/`roundhouse_kick`, `duration_frames=5`, `delay_frames=1.0`. Note `roundhouse_kick` is a leg-led kick
  whose authored leg is the kicking leg, while the solver's strike profile starts on the opposite foot and ends on
  the acting arm — for a kick either use the chain only for the torso/arm counter or add a kick-specific profile
  in the integrator.
- **`bounce/moves/act.py`**:
  - `slap(a, t, side)`: anchor a `"strike"` chain at the strike key `ts = t + (slap_wind_fr + slap_hold_fr) * F`
    with `side` = `"right"` if `side == "r"` else `"left"` and `duration_frames=2.5` (strike keys run 1 fr
    ease-in to +5 then 2.5 fr to +28; the spring carries the follow-through). Anchoring at `t` instead puts the
    foot/hip lead into the 1.5 fr wind-up, which is also valid for a heavier slap (`strength=0.8`).
  - `point(a, t, ...)` / `wave` / `pose(...)` arm gestures: use `kind="reach"` with the acting `side`; anchor at
    the gesture key time minus ~2 frames so the foot/torso lead arrives with the arm keys (`strength=0.5`,
    `delay_frames=0.5` for the 1.5 fr whip).
  - `weight` / `lift` / carry transitions: `kind="step"` is for walk-style steps (`bounce/moves/walk.py` emits
    steps); for act.py's brief weight dips use `kind="reach"` or skip — the chain is not a load solver.

## Known limits

- Additive accents only: the solver does not create or retime keys, does not change `root`, and does not solve
  foot contact. Large `strength`/`amplitude_scale` values can slide or shear the feet because there is no
  foot-locking here (pair with `02_foot-locking` if used at high gain).
- R6 cannot express knee, elbow, wrist, or pelvis/chest separation: `Foot+LowerLeg+UpperLeg` collapse into one
  `Leg` rotation, `LowerTorso+UpperTorso` into one `Torso` rotation, and the hand snap disappears into `Arm`.
  Amplitude weights are indexed per rig (5 R6 entries vs 9–10 R15 entries), so identical `strength` produces
  different absolute angles on R6 and R15.
- R15 frames without `r15_joints` are skipped (the solver does not invent the dict); a missing bone inside an
  existing `r15_joints` dict defaults from `[0, 0, 0]`. R15 `joints` (the semantic 6) is never edited, so a
  consumer that reads only `joints` on an R15 character will not see the chain.
- Pulse is evaluated at frame timestamps only (no sub-frame resampling and no interpolation between frames);
  `fps` inference uses the median positive frame spacing, so jittery/non-uniform frame times are approximated.
  Explicit `fps` is recommended for variable-fps tracks. Two chains overlapping in time sum linearly and can
  hit `max_rad` on the same component.
- The pulse is a single smooth bump per joint; there is no spring overshoot, hitstop, recoil, or return-to-rest
  key. If the authored pose already moved by the next frame, the additive pulse simply rides on top of it.
- No `roundhouse_kick` / leg-strike profile: `strike` always starts at the opposite foot and ends at the acting
  hand. A same-side-leg kick uses the generic profile as an approximation or needs a dedicated profile.
- Unknown `kind` is skipped silently; an invalid `side` silently falls back to `"right"`; an unknown `rig` returns
  an unmodified copy.
- **Hitstop tail**: because frame count and timestamps are fixed, a hitstop window delays the source content after
  `hit_t + hitstop` by `hitstop` seconds; without extra frames at the end, the final `hitstop` seconds of the
  source track are not shown (the output ends at source time `t_end - hitstop`). For a mid-scene impact this is
  the intended "freeze then follow through" on the shared absolute clock; extend the frame list past the
  follow-through if the last pose must be reached. Resampling is linear per Euler/root component (no quaternion
  slerp); frames without a `t` (or non-monotonic `t`) skip the hitstop remap rather than crashing.
- **No foot locking / no staff bone**: the source's foot spot holds are not solved here (no FK/IK or world foot
  positions in the frame contract), and there is no staff joint in R6/R15, so the staff tip cannot be the final
  element of the chain. Pair with `02_foot-locking` for contact; attach visual staff timing in the renderer.
- **No gate**: the source's "if word 13 is off" is an inertialization/blend condition, not a kinetic-chain gate;
  `apply` has no enable/trigger flag and always applies supplied chains. Pass `chains=[]` to disable.
- **Timing is per contract, not per source clip**: `hit_t = WHEN.fight.lastRightStep + 1.84` and the `.92` s
  wind-up / `1.84` s hit / "seventh picture" checks belong to the integrator/clip `Strike`; the solver's
  `hit_t` offsets are applied on whatever absolute time axis the caller passes. R6/R15 heights (4.9217 / studs)
  and the source metres do not enter this solver; only time (seconds) and Euler radians do.
- `hit_t` on non-`strike` kinds does not switch timing (uniform delay stays); only `strike` has spec offsets.
