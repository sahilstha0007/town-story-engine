# 08 — Jump hang time (`jump-hang-time`)

Module: `bounce/core/realism/jump_hang_time.py`
Test: `tests/test_realism_jump_hang_time.py`
Rigs: `("R6", "R15")`

## Behaviour

Holds the jump apex by warping pose time inside the airborne window instead of rewriting the ballistic curve.
The solver reads root `z`, takes the pre-jump ground level from frame 0, finds the global peak and the contiguous
run of frames above ground (`z > ground + ground_eps`) around that peak. With that airborne window `[t0, t1]`
(`t0` = last ground frame before takeoff, `t1` = first ground frame after landing, or clip end if the clip stops
in the air) it resamples every pose channel (root, `joints`, `r15_joints`) at warped source times while output
frame timestamps, count and fps stay unchanged.

- Near the apex, source time advances slower than target time → pose and root arc evolve slowly (floaty hold).
- Outside the apex window, source time advances faster so `s(t0)=t0`, `s(t1)=t1` (airborne duration preserved).
- At the apex `s(ta)=ta`, so apex height and apex pose stay exactly on the apex frame.
- Takeoff/landing frame times and heights are unchanged; window boundary frames are exact copies; `s` is
  continuous so pose values do not jump at window boundaries.
- The input track is never mutated; output is a deep copy. Empty, 1–3 frame, non-jump, unsupported-rig,
  below-`min_air_frames`, non-increasing-timestamp and `enabled=False` (word 7 off) inputs return an equal copy.
- Poses are resampled only on the fields present in the destination frame's template (`root`, `joints`,
  `r15_joints`); extra per-frame keys are copied unchanged from the destination frame.

## Source spec ("Hang Time", three.js course, word 7)

Source is in metres and seconds: the character leaves at 3.95 m/s, gravity stays 9.81 m/s² while |vz| > 2.4 m/s,
falls off softly below 2.4 and is 4.7 m/s² under 1.4 m/s; the reference flight goes 0.83 s → 1.23 s and its
top rises 1.75 → 1.94 m, with the recording slowed by `g_eff / 9.81` at each moment. Translation to R6/R15:

- `1 stud = 0.28 m`. Reference thresholds in our units: 2.4 m/s = 8.57 studs/s, 1.4 m/s = 5.0 studs/s,
  takeoff 3.95 m/s = 14.11 studs/s, forward 4.1 m/s = 14.64 studs/s. Gravity 9.81 m/s² = 35.04 studs/s².
- The source's `g_eff / 9.81` time scale is 1.0 at fast/ground phases and `4.7 / 9.81 = 0.479` at the top.
  `SOURCE_GRAVITY_MPS2`, `SOURCE_HANG_GRAVITY_MPS2` and `SOURCE_HANG_TIME_SCALE` are exported for reference.
  Our default `hang_strength = 0.6` gives `k = 1 - 0.85*0.6 = 0.49` in the apex window, matching that ratio;
  `hang_strength = 1` goes further to `k = 0.15` (cartoon hang), never a dead stop.
- We do not re-integrate gravity or change flight time / forward travel / apex height: this solver is a pose-time
  warp over an existing baked jump clip (airborne duration `[t0, t1]` is preserved by the catch-up segments).
  `flatten_z` is the only optional height change. The source's 1.23 s flight / 1.94 m top / 1.6 m extra reach
  belong to its own recorded `Leap` clip and physics trajectory, not to a retime of our jump arc.
- "If word 7 is off, do nothing here" maps to `params["enabled"] = False` (also accepts `"false"`, `"0"`, `"off"`,
  `0`), which returns an exact deep copy of the input frames. Default is on (`True`).

## Time-warp formula

Window `[t0, t1]`, apex time `ta`. Clamped params `hang_strength` (`h`), `apex_window_frac` (`f`):

```
hw = 0.5 * f * (t1 - t0)                       # apex window half-width
a = ta - min(hw, 0.5 * (ta - t0))              # leave half of each side for compensation
b = ta + min(hw, 0.5 * (t1 - ta))
k = 1 - 0.85 * h                               # slope inside apex window; k in [0.15, 1]
sa = ta - k * (ta - a)
sb = ta + k * (b - ta)

s(t) = t                                             t <= t0 or t >= t1
     = t0 + (sa - t0) * (t - t0) / (a - t0)          t0 < t < a       (slope > 1, compensation)
     = sa + k * (t - a)                              a <= t <= ta     (slope k < 1, hang)
     = sb + k * (t - b)                              ta < t <= b      (slope k < 1, hang)
     = sb + (t1 - sb) * (t - b) / (t1 - b)           b < t < t1       (slope > 1, compensation)
```

`s` is continuous, strictly increasing (when `t1 > t0` and `k > 0`), identity at `t0`, `t1` and `ta`, and maps
`[t0, t1]` onto itself. Outside slopes are `1 + (1-k) * apex_half / outside_half`, so the energy lost in the hang
is paid back in the approach and fall.

Resampling is linear between adjacent source frames. Output frame `j` keeps its own `t` and non-pose keys; `root`,
`joints` and each `r15_joints` triple are blended from the two source frames bracketing `s(t_j)`. Missing joints
in a neighbour default to `[0, 0, 0]`; a field absent from the frame template stays absent.

### Optional `flatten_z`

Default `False` (time warp only). When true, frames inside `(a, b)` lift root `z` toward the original peak by
`flatten_amount * w * (peak - z)`, with `w` a cosine bell that is 0 at `a`/`b` and 1 at `ta`. Apex height and
boundaries are preserved; this only rounds the shoulders of the z arc into a flatter plateau.

## R6 / R15 notes

Generic resampling: R6 frames with only `joints` work, R15 frames with `joints` + `r15_joints` resample both
dictionaries with the same warp. No rig-specific bone is required; R6 never gains `r15_joints` and the solver
does not synthesize elbows/knees/feet (that remains the renderer's job). Both rigs use identical params/timing.

Missing-DOF clamp (documented, not faked): output joint key sets always equal the destination frame's template.
- R6 frames without `r15_joints` never gain it; R15 frames without `r15_joints` are resampled on `joints` only.
- A joint absent from a bracketing source frame is treated as `[0, 0, 0]` per the contract; a joint absent from
  the destination template is never added, even if a neighbour carries it. No elbow/knee/foot rotation is
  invented for R6 and no missing R15 bone is filled with a guessed angle.
- Frames missing `root` keep it absent; frames missing `joints`/`r15_joints` keep them absent.
- Non-finite numeric params (`nan`/`inf`) and malformed values fall back to `PARAMS` defaults; `flatten_z`
  accepts booleans or `"true"/"false"/"1"/"0"/"yes"/"no"/"on"/"off"`. `min_air_frames` is at least 1.

## Params (`PARAMS`)

| key | default | meaning |
|---|---|---|
| `enabled` | True | word-7 gate; falsy / `"false"` returns an exact copy of the input |
| `hang_strength` | 0.6 | 0..1; 0 disables the warp; 1 gives k = 0.15 (85% slower apex) |
| `apex_window_frac` | 0.4 | fraction of airborne duration in the slowed apex window (0..1) |
| `min_air_frames` | 3 | fewer airborne frames than this returns an unchanged copy |
| `flatten_z` | False | optional root-z shoulder lift at apex (default off) |
| `flatten_amount` | 0.15 | 0..1 strength for `flatten_z` |
| `ground_eps` | 1e-4 | studs above frame-0 ground level to count as airborne |

## Recommended engine hook

No engine wiring yet (integrator does this after unit test + Blender check).

- `bounce/moves/jump.py` air path / `jump()` (`air_fr = 5.5`, `_arc` with `arc_pow = 2.6`, `air_drift`, apex
  hang ~2.5 fr) and `bounce/moves/basic.py::jump()` timing: the solver is a post-pass on a contiguous pose-frame
  track, so the cleanest integration is in the bake/export layer: build the actor's contract frames per frame
  (root loc/yaw + joint eulers from `anim.py::joint_eulers`, plus R15 joints when present) and call
  `jump_hang_time.apply(frames, rig=..., params=...)` for jump actions/hops whose airborne window should be
  extended. `min_air_frames=3` skips tiny moves; `hang_strength` can be keyed per move (e.g. larger for the big
  jump, smaller for kid hops).
- If the integrator prefers actor-channel level wiring in `bounce/core/anim.py`, evaluate the warped source time
  inside the actor layer only while inside `[t0, t1]` and sample channels at that shifted time; do not warp scene
  camera/effects, only the jumping actor's pose channels and attached dust/event timing stays on original contact
  times `t_land`.
- `moves/jump.py` already flattens the top via `arc_pow=2.6`; use the default `flatten_z=False` there to avoid
  double-flattening the root z.

## Known limits

- Ground level is taken from frame 0's root z; a clip that starts already airborne (no pre-jump ground frame) or
  a multi-jump clip is treated as one largest contiguous run around the global peak. Use one call per jump clip.
- Linear interpolation between source frames; no spline/arc fit and no shortest-arc yaw unwrap (small per-frame
  yaw steps are fine, a 2π wrap inside the airborne window is not special-cased).
- Time map is C0 piecewise-linear: value-continuous everywhere and identity at boundaries, but the time derivative
  jumps at `a`, `ta`, `b`, `t0`, `t1`.
- `hang_strength` is capped so the apex never fully freezes (`k >= 0.15`); a dead stop would need a different
  hold/pose-blend solver.
- Only affects the pose frame fields (`root`, `joints`, `r15_joints`); extra per-frame keys (faces, visibility,
  events, effects) are copied from the destination frame unchanged and must stay keyed to real contact times.
- `flatten_z` is a cosmetic shoulder lift on root z only; it does not re-solve feet, IK or pelvis height.
- The source's velocity-dependent gravity profile (9.81 → 4.7 between 2.4 and 1.4 m/s, ~smoothstep) is not
  evaluated frame by frame; the apex window with constant `k` is a piecewise-linear approximation. Consequence:
  flight time, forward landing distance and apex height from the source (1.23 s, +1.6 m, 1.94 m hips) are not
  reproduced by a retime of an existing clip; only the duration-preserving hold is.
- The source expects its recorded `Leap` clip and hips measurement (1.75 → 1.94 m); our acceptance tests assert on
  R6/R15 synthetic pose frames (near-apex frame count, apex/boundary preservation, resampling of joints/r15_joints)
  rather than hips height in metres.
- `enabled=False` returns an exact deep copy, but the integrator must still avoid wiring the solver when word 7 is
  absent so downstream event/dust/contact timing stays untouched.
