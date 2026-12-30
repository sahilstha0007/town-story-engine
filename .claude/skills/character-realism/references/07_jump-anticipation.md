# 07 — Jump anticipation (`jump-anticipation`)

Module: `bounce/core/realism/jump_anticipation.py`
Test: `tests/test_realism_jump_anticipation.py`
Rigs: R6, R15

## Behaviour

Detects takeoff in a pose-frame track and adds a crouch anticipation in the frames before it:
the body sinks (root.z), knees bend, the torso pitches forward, arms swing back, and the pose
releases smoothly into the existing takeoff frame (offset is zero at takeoff, so takeoff timing
and arc are preserved). Root x, y and yaw are never changed, and every frame from takeoff onward
is returned as an unmodified copy, so the engine's landing/gait root position cannot teleport or
lose its offset. Pure stdlib, deterministic, copies input; `apply(frames, rig="R6", params=None)`
returns a new list (empty/shorter-than-3/unsupported-rig input returns an unmodified deep copy).

## Source spec translation (`SOURCE_PROMPTS_THREEJS.md` → Anticipation)

The three.js reference is a recorded real leap on a different character (metres, mocap clip, weights).
What is translated and what is clamped:

| Source requirement | Here |
|---|---|
| Left foot down → hips sink to 66 cm in 0.3 s → right leg drives off at 0.47 s | 30 fps frame counts: `anticipation_frames=14` (0.47 s), `release_frames=5` (0.17 s drive), so the peak sits 9 frames (0.30 s) before takeoff. |
| Hips sink to 66 cm from ~94 cm | Ratio 0.70 standing height (≈30% drop), not an absolute cm. R15 hip is 2.0609 studs (0.577 m), so 66 cm absolute is impossible; the same ratio would be ≈0.61 studs of root.z. Default stays `crouch_depth=0.35` studs (≈17% of hip) because root.z lowers the whole rig and no foot IK is available here; raise it when ground contact is handled. |
| Arms drop | Procedural arm swing back (`arm_back_deg=45`) with a slight outward splay; not a mocap arm curve. |
| Right leg drives him off | Not asymmetric: the crouch/release offsets are symmetric; drive-leg asymmetry remains in the underlying takeoff pose. |
| Last two steps get slower; two steps before the edge hold the shoe | Not retimed here (would change frame count/timestamps/root motion). Horizontal root is untouched, so this pass adds no sliding; actual foot planting is feature 02 (`foot-locking`). |
| Recording ends on the left foot of the other roof, then runs at 4.71 m/s with left foot down (.36 stride), keeping the ~1 m offset | Out of scope: landing/run-off transition and gait phase are not changed; all frames after takeoff are copied unchanged, preserving root continuity and any offset. |
| Check at `crouch`: hips down to ~66 cm, blue never under 93 cm | Tested as relative dip and zero offsets at/after takeoff on both R6 and R15; absolute hip heights are rig-specific. |

## Takeoff detection rule

- Ground baseline = `root.z` of the first frame.
- Takeoff = first frame of the first run of at least `min_air_frames` consecutive frames with
  `root.z - baseline > air_threshold`.
- No such run (walk, idle, standing, landing only) → unmodified copy.
- Track shorter than 3 frames or empty → unmodified copy. `anticipation_frames <= 0` or
  `crouch_depth <= 0` → unmodified copy.

## Existing-crouch blend rule

Before adding anything, the anticipation window `[max(0, takeoff - anticipation_frames), takeoff)`
is measured for an existing root-z dip (`baseline - min(z)`). The added crouch is scaled by
`residual = clamp(1 - existing_dip / crouch_depth, 0, 1)`, so an already-anticipated jump is
not double-dipped: total root-z dip stays ≤ `crouch_depth`; if `existing_dip >= crouch_depth` the
track is returned unchanged. Only root-z dip is used as the existing-crouch signal (an existing
knee/torso crouch with no sink is not detected).

## Anticipation curve

Window frames `k = 0..span-1`, with `n_rel = clamp(release_frames, 0, span-1)` and
`peak = span - max(1, n_rel)`:
- Rise (`k <= peak`): `ease(k / peak)` from 0 to 1 (or 1 at `peak == 0`).
- Release (`k > peak`): `1 - ease((k - peak) / (span - peak))`, reaching 0 at takeoff.
- `release_frames=0` keeps full crouch on the last pre-takeoff frame (`peak = span-1`) and drops
  to the original takeoff pose at takeoff (no unreachable peak).
- `ease` ∈ `smooth` (smoothstep, default), `linear`, `in` (u²), `out` (1-(1-u)²), `heavy` (u³);
  unknown strings fall back to `smooth`. Weights are multiplied by `residual`.

## R6 / R15 mapping

Joint eulers follow `anim.joint_eulers` (radians, importer order; limb x = swing, y = ±raise,
z = ∓twist; Torso x = -pitch; Head x = -nod). All deltas are added to existing values.

| Effect | R6 (`joints`) | R15 (`joints` + `r15_joints`) |
|---|---|---|
| Body sink | `root.z -= crouch_depth * w` | same |
| Torso pitch fwd | `Torso.x -= torso_pitch` | `Torso.x -= torso_pitch` (renderer splits 40/60); if `LowerTorso`/`UpperTorso` already exist in `r15_joints`, also `-= 0.4*pitch` / `-= 0.6*pitch` there because explicit overrides win. Missing `r15_joints` torso keys are not created; the semantic Torso drives the renderer split. |
| Head gaze | `Head.x += 0.35*pitch` | same via `joints`; if `Head` already exists in `r15_joints`, also `+= 0.35*pitch` there. |
| Arms swing back | `Left/Right Arm.x -= arm_back`; raise out `y += ±0.15*arm_back` | same via semantic `joints`; if `LeftUpperArm`/`RightUpperArm` exist in `r15_joints`, the same delta is added there (otherwise the renderer's semantic mapping + procedural elbows apply). |
| Knees | clamp: no knees on R6 → `Left Leg.x += 0.5*knee`, `Right Leg.x -= 0.3*knee`, outward splay `Left Leg.y += 0.25*knee`, `Right Leg.y -= 0.25*knee` | `joints` legs both `+= 0.5*knee`. Leg bones are created/updated per side: existing `UpperLeg.x += 0.5*knee`, `LowerLeg.x -= knee`, `Foot.x += 0.5*knee`; if a leg bone is absent, `UpperLeg` starts from the semantic leg x, `LowerLeg` from `-knee`, and `Foot` is set so `UpperLeg + LowerLeg + Foot = 0` (flat sole). Only these 6 leg bones and any already-present torso/head/upper-arm keys are touched; elbow/wrist/hand bones are never zero-filled, so procedural elbows/wrists keep working. |

Unsupported rig → unmodified copy (rig names are case-insensitive: `r6`/`R6`, `r15`/`R15`).
Missing joints/maps are created as zero triples; tuples and short lists are converted to 3-lists
while preserving their existing components; non-numeric components fall back to `0.0`; non-dict
frames in the window are skipped. Invalid param values fall back to defaults.

## Params (`PARAMS`)

| Key | Default | Meaning |
|---|---|---|
| `anticipation_frames` | 14 | Track frames before takeoff (0.47 s at 30 fps, source left-foot-down → toe-off) |
| `crouch_depth` | 0.35 | root.z sink at peak, studs |
| `torso_pitch_deg` | 28.0 | forward torso pitch at peak |
| `knee_bend_deg` | 55.0 | R15 knee bend; R6 maps to leg swing/splay |
| `arm_back_deg` | 45.0 | arm swing back at peak |
| `release_frames` | 5 | frames from peak back to takeoff pose (0.17 s drive; restores source 9-frame sink) |
| `ease` | `"smooth"` | `smooth`, `linear`, `in`, `out`, `heavy` |
| `air_threshold` | 0.12 | studs above baseline to count as airborne |
| `min_air_frames` | 3 | consecutive airborne frames required |

Legacy values (`anticipation_frames=8`, `release_frames=2`) are still accepted via `params` and
keep their old curve/peak semantics.

## Recommended engine hook

- `bounce/moves/jump.py`: after baking the jump actor's pose frames (or as an additive layer on
  the existing `_zch`/pose keys), run `jump_anticipation.apply` on the jump's frame slice. `P`
  already has a 2 fr crouch (`crouch_sink=0.2`, `crouch_pitch=32`); the existing-dip blend rule
  will scale the added crouch down accordingly. To use the solver as the primary anticipation,
  set `P["crouch_fr"]=0, P["crouch_hold_fr"]=0, P["crouch_sink"]=0` and call `apply` with
  `anticipation_frames=14`, `release_frames=5`, `crouch_depth=0.2`, `torso_pitch_deg=32`.
- `bounce/moves/basic.py::jump`: replace the hand-keyed `jump_crouch` move (`jump_sink=0.55`,
  `jump_crouch=7*F`) with `apply(..., params={"anticipation_frames": round(STYLE["jump_crouch"]*30),
  "crouch_depth": STYLE["jump_sink"], "torso_pitch_deg": 14, "arm_back_deg": 40})`.
- `bounce/core/anim.py::Scene.bake`: optional post-pass per actor after `bake()` builds the
  actor frame list, before handing frames to the renderer.

## Known limits

- Assumes the first frame is on the ground; a clip that starts mid-air treats the first airborne
  height as baseline and will not detect a takeoff.
- Only detects the first sustained airborne run in the track; chained jumps after it are not
  re-anticipated.
- Window clipped at clip index 0: if fewer than `anticipation_frames` exist before takeoff, the
  window is shortened, `release_frames` shrinks to `span-1`, and the peak moves earlier (a
  one-frame window puts full crouch on the single pre-takeoff frame). Params are frame-based at
  30 fps; frame `t` timestamps are not used for retiming.
- Existing-crouch blending uses root-z dip only, not existing torso/knee pose.
- R6 cannot bend knees; `knee_bend_deg` is an approximation via leg swing/splay.
- R15 when `r15_joints` is absent: only leg bones are created, so baseline procedural knee/ankle
  values on those frames are replaced by the solver's explicit flat-sole leg pose; elbows, wrists,
  torso split and head stabilization remain procedural via semantic joints.
- R15 sole flat is a joint-angle sum (`UpperLeg+LowerLeg+Foot = 0` for newly created keys; existing
  explicit legs keep their prior sum), not a ground contact solve: no foot positions are available
  here, so the module cannot enforce "no shoe sinks into stone" or lock a shoe spot. Pair with
  feature 02 (`foot-locking`) and the engine's ground clamp.
- No mocap clip playback/slowdown, no right-leg drive asymmetry, no landing run-off stride phase
  or ~1 m offset handling (post-takeoff frames are untouched).
