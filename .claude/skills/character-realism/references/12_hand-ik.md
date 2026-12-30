# 12 — hand-ik

Module: `bounce/core/realism/hand_ik.py`
Test: `tests/test_realism_hand_ik.py` (`python3 -m unittest tests.test_realism_hand_ik`)
Rigs: `RIGS = ("R6", "R15")`
Source spec: `SOURCE_PROMPTS_THREEJS.md` § "Hand IK" (three.js Red/Blue, metres; converted here with
`STUD_M = 0.28`: 1 stud = 0.28 m, 1 m = 3.571 studs).

## Behaviour

Places a hand on a static world-space target over a time window. Pure stdlib, deterministic,
never mutates input frames; returns a deep copy when there are no targets, the rig is unknown,
or the input is empty.

```python
apply(frames, rig="R6", params=None)                # -> new list of pose frames
hand_position(frame, side, rig="R6", params=None)   # -> solved hand-tip world [x, y, z] (FK of frame)
```

`params["targets"]` is a list of:

| key | type | meaning |
|---|---|---|
| `hand` | `"left"` / `"right"` | arm to solve (case-insensitive, `l…`/`r…`) |
| `t0`, `t1` | seconds | active window; outside `t0 < t < t1` the frame is untouched |
| `target` | `[x, y, z]` | world hand-tip position (studs; root x right, y forward, z up) |
| `pole` | `[x, y, z]` | optional world elbow pole point (R15 only) |
| `palm_down` | bool (default `False`) | R15: orient palm normal toward world `-z` with fingers horizontal |
| `pitch` | degrees (default `0`) | R15 `palm_down` only: tilt fingers below flat (`+30` = source spec 30° down) |
| `blend` | seconds (default `params["blend"]` = 0.15) | smoothstep ease in over `[t0, t0+blend]` and out over `[t1-blend, t1]`, clamped to half the window |
| `tip` | `[lx, ly, lz]` | optional hand-local tip offset in studs (R15; default `[0, 0, -r15_hand]`) |

Top-level additions (backward compatible defaults):

| key | default | meaning |
|---|---|---|
| `hip_sink` | `0.0` studs | optional smooth root.z drop over the combined target span (off by default); source spec 12 cm = `0.12 / 0.28 = 0.4286` studs |
| `hip_sink_ramp` | `0.27` s | smoothstep ramp in/out around `[min(t0), max(t1)]` across all targets |

Blend weight is `min(smoothstep((t-t0)/blend), smoothstep((t1-t)/blend))`; `t <= t0` or `t >= t1`
gives weight 0 and leaves the frame byte-for-byte unchanged. Joint eulers are linearly blended from
the frame's existing values toward the solved values by that weight. When `hip_sink > 0`, `root.z`
is lowered by `hip_sink * sink_weight(t)` before the IK solve (full across the combined target span,
smoothstep over `hip_sink_ramp` before/after); frames outside that larger window stay byte-for-byte
unchanged. Negative/non-finite `hip_sink` is ignored.

`hand_position` runs forward kinematics on the pose frame that is passed in (normally a frame returned
by `apply`) using the same bone lengths and conventions as the solver. For R15 it reads
`Left/RightUpperArm`, `Left/RightLowerArm`, `Left/RightHand` from `r15_joints`; for R6 it reads
`Left Arm` / `Right Arm` from `joints`. Non-finite / malformed targets are skipped, never raise.

## R15 — analytic 2-bone arm IK

Writes `LeftUpperArm`, `LeftLowerArm`, `LeftHand` (or `Right*`) into `frame["r15_joints"]`. The renderer
applies explicit `r15_joints` overrides after its procedural elbow/wrist (`bounce/render/blender_render.py`
~887–905), so these values win without touching the renderer.

- Rest pose: every bone hangs along local `-z`; joint rotation order matches Blender `XYZ` =
  `Rz(z) * Ry(y) * Rx(x)` in the parent frame (same as `anim._euler(order="XYZ")`).
- Shoulder anchor: `root + Rz(yaw) * (±shoulder_x, 0, shoulder_z)`. **Assumes the torso is upright**:
  torso pitch/roll/twist and `LowerTorso`/`UpperTorso` joints are ignored for the shoulder position.
- Bone lengths (PARAMS, for the 4.92-stud character): upper arm `1.05`, lower arm `1.0`, hand `0.42`
  → straight hand-tip reach `2.47` studs. Shoulder offset estimate: `shoulder_x = 0.82`, `shoulder_z = 3.44`
  (hip height `2.0609` from `rig_meta.json` + ~1.38 torso; ≈ 0.70 × total height `4.9217`).
- Default (no `palm_down`): hand continues straight along the forearm (`Hand = [0, 0, 0]`). The chain is
  solved as 2 bones with effective lower length `lower + hand` (`+ -tip[2]` when `tip` is pure `-z`).
- `palm_down`: fingers point along the horizontal shoulder→target direction then are pitched down by
  `pitch` (`fingers = cos(pitch)·h_dir + (0, 0, -sin(pitch))`), local palm normal (`+x` for left, `-x`
  for right, assumed from the side-hanging rest pose) is projected perpendicular to the fingers and
  mapped toward world `-z`; wrist target is `target - H_desired * tip`. Hand local rotation is
  `(U*L)^T * H_desired`. `pitch` is ignored when `palm_down` is false.
- 2-bone solve: `v = target - shoulder`, `d` clamped to `[|a-b|, a+b]`, law of cosines for the elbow
  angle, elbow placed in the plane of the pole vector (`pole - shoulder` projected perpendicular to `v`;
  default local pole `(±0.55, -0.35, -0.75)` = out, back, down). `UpperArm` frame `U` maps `-z` to the
  upper-arm direction and `+y` to the elbow bend direction; `LowerArm = [beta, 0, 0]` (`Rx(beta)`).
- Unreachable target: distance clamps to `a + b` (or `a + lower + hand` for the straight hand), so the arm
  extends straight toward the target ray without NaN. A target closer than `|a-b|` clamps to the minimum
  reach.
- Custom lateral `tip` (with `palm_down=False`): 8 fixed-point iterations of
  `wrist = target - (U*L)*tip` (deterministic, no state).

## R6 — single-joint aim clamp (best effort, no elbow)

R6 has only rigid limb boxes, so true reach IK is impossible. `Left Arm` / `Right Arm` are aimed toward
the target with `[swing, raise, 0]` in the pose-frame euler convention (`M = Ry(ey) Rz(0) Rx(ex)`, arm
rest direction `-z`), using the `PARTS` shoulder pivot `(±1.0, 0, 3.5)` above the feet (`TORSO_H = 3.0`,
arm pivot `z = +0.5`). Max reach `r6_arm_reach = 1.9` studs. `twist` is set to 0. Targets beyond reach are
clamped at 1.9 studs along the shoulder→target ray. No elbow, no palm orientation; `pole`/`palm_down`/`tip`/
`pitch` are ignored. Because a rigid arm cannot shorten, `hand_position(..., "R6")` reports the tip on the FK
arm ray at `min(target distance, 1.9)` while a target is active (otherwise at 1.9), which lets tests assert
both the reachable hit and the max-reach clamp. `joints` only; `r15_joints` is untouched on R6.

## PARAMS (defaults)

```python
{
  "targets": [], "blend": 0.15,
  "hip_sink": 0.0, "hip_sink_ramp": 0.27,
  "r6_arm_reach": 1.9, "r6_shoulder_x": 1.0, "r6_shoulder_z": 3.5,
  "r15_upper_arm": 1.05, "r15_lower_arm": 1.0, "r15_hand": 0.42,
  "r15_shoulder_x": 0.82, "r15_shoulder_z": 3.44,
}
```

## Source-spec mapping (metres → studs)

Source Floor clip: right palm `t0=0.335, t1=0.455`, left palm `t0=0.480, t1=0.600`, hand travel
`.09 s`, wrist 7.8 cm above floor, palm down, hand 30° lower than flat, hips sink up to 12 cm over
about `.27 s` before/after the two-hand span. Expressed with this module:

```python
{"blend": 0.09,
 "hip_sink": 0.12 / 0.28,      # 0.4286 studs
 "hip_sink_ramp": 0.27,
 "targets": [
   {"hand": "right", "t0": 0.335, "t1": 0.455, "palm_down": True, "pitch": 30.0,
    "target": [x_right, y_right, z_floor]},
   {"hand": "left", "t0": 0.480, "t1": 0.600, "palm_down": True, "pitch": 30.0,
    "target": [x_left, y_left, z_floor]},
 ]}
```

- Targets are caller-supplied world hand-tip spots (choose under the recorded palm mid-window, z=0 on
  the floor); no recording/frame extraction is baked into this module.
- 7.8 cm = `0.078 / 0.28 = 0.2786` studs. With the R15 hand bone `0.42` studs and `pitch=30`, a tip
  target at z=0 puts the wrist at `0.42 * sin(30°) = 0.21` studs ≈ 5.9 cm above the floor (not 7.8 cm);
  use a custom `tip` or accept the R15 proportion difference. See limits.
- 12 cm hip sink is off by default for backward compatibility; pass `hip_sink` explicitly.
- "Check at hands ≈ 2 cm" is a Blender/render measurement against the recorded clips; the unit tests
  assert exact world-tip placement, clamps, blends and orientation instead.

## Recommended engine hook (integrator)

- Performer/Scene bake: call `hand_ik.apply(baked_frames, rig, {"targets": [...]})` as a post-pass after
  `Scene.bake` (like other realism layers); only scenes that declare hand-plant targets should pass a
  non-empty target list so existing scenes stay unchanged.
- Move authors (`bounce/moves/act.py`, `walk.py`, `combat.py`) can emit targets for a move: e.g. a ground
  plant uses `blend` 0.09–0.2 s, `palm_down` + `pitch` 30 and a target at hand height, a slap/wall touch
  uses the contact point. `hip_sink` can be passed when the arm cannot reach without lowering the root.
- R15 needs no renderer change: explicit `r15_joints` overrides already win over procedural elbow/wrist.
  R6 aim lands on `joints` (`Left Arm`/`Right Arm`) and is additive with existing keys by time window.
- To keep targets reachable for a 4.92-stud R15 character on the ground, lower `root.z`/crouch (the source
  asks for 12 cm = 0.43 studs via `hip_sink`) or adjust shoulder/arm params; upright R15 reaches only down
  to `z ≈ 0.97`, with 12 cm sink `z ≈ 0.54`, still short of the floor.

## Known limits (missing DOF is clamped, never faked)

- **Fingers / knuckles are absent** from the 15-joint R15 rig: there is one rigid hand bone. The source's
  "hands are fists, open them (turn zero open hand)", "fingers bend back and lie on the stone" and
  "fingers open upward as they leave" cannot be represented. The module writes only wrist/hand rotation
  (`Left/RightHand`); palm contact is approximated by `palm_down` + `pitch` + `tip`.
- **Wrist height 7.8 cm** is not enforced as a separate constraint; the target is the hand-tip point.
  With R15 hand length `0.42` studs and 30° pitch the wrist sits ≈ 5.9 cm above a z=0 tip target.
- **Torso is assumed upright**: `LowerTorso`/`UpperTorso` rotation (and any spine/torso bend that would
  add reach) is not applied to the shoulder anchor or chest width. Only root x/y/z/yaw are honored.
- **No leg IK / foot locking**: `hip_sink` lowers `root.z` of the whole character, so feet go down with
  it unless another layer (foot-locking / leg IK) compensates. The source's "keep his shoes out of the
  ground" is not done here.
- **Hip sink is one shared span** over `[min(t0), max(t1)]` of all targets and a flat amount; it does not
  compute per-hand reach deficits or clip to a maximum except via the caller's `hip_sink` value.
- **Floor reach on R15**: default upright shoulder `z=3.44` minus arm reach `2.47` gives min `z≈0.97`;
  12 cm sink gives `z≈0.54`, so a z=0 floor plant still clamps at max reach unless root is crouched further
  or shoulder/arm params match the character. Unreachable targets clamp along the ray without NaN.
- **Shoulder offsets/lengths** (`0.82`, `3.44`, `1.05`, `1.0`, `0.42`) are estimates for `prashna_r15`;
  per-character rigs need overriding via `params`.
- **R6** is aim-only: no elbow, fixed rigid length, no palm/tip/pitch control, and a closer-than-max target
  is represented by direction only in `joints` (visual box arm stays 2 studs long) while `hand_position`
  reports the clamped-to-target ray distance. `pole`/`palm_down`/`tip`/`pitch` are ignored.
- **`palm_down` palm-normal sign** (`+x` left / `-x` right) is assumed from the hanging rest pose; verify
  in Blender on `prashna_r15` (P2 probe) before relying on wrist roll visually.
- **Blending** interpolates euler components linearly; very large angle changes near ±π can take the long
  path (no quaternion/angle-wrap blend). Overlapping targets on the same hand are applied sequentially
  (each blended toward its solved angles in list order), not averaged; `hand_position` uses the last
  active target for `tip` / R6 distance.
- **No collision avoidance** with torso/ground/obstacles, no moving-target interpolation (each target is
  static over its window; use multiple staggered targets for motion), and no Blender probe has been run
  by the feature agent.
