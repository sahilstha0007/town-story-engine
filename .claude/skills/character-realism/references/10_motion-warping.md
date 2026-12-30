# 10 — Motion warping (`motion-warping`)

Solver: `bounce/core/realism/motion_warping.py` · test: `tests/test_realism_motion_warping.py`
Plan row: 10 (flight-window retime + root trajectory/yaw warp so a body landmark hits a world target at a hit time).

## Source mapping (SOURCE_PROMPTS_THREEJS.md "Motion Warping")

The source uses motion warping for a dive-roll over a low rail:

- **Flight retime:** only the flight may change — old `.442 → .802 s` stretched to `.36 → .56 s`, poses stay the
  recorded ones, played evenly slower; steps before and the roll after keep their recorded timing (everything
  after moves on by the same time shift). Implemented by `params["retimes"]` (changes frame `t` only; poses
  untouched). The caller/renderer must sample by `t` for the retime to affect playback.
- **Move the flight to fit:** send the dive further (palms 1 m behind the rail) and higher (hips follow a
  gravity arc in `.56 s`), then carry the difference into the roll. Implemented by a warp with
  `"hold": true`, which keeps the position/yaw delta for the rest of the clip; set `t_hit` to the palm-touch /
  landing time on the retimed track. Retail source uses metres; our root is studs
  (`1 stud = 0.28 m`, so 1 m = `3.5714` studs), yaw radians, z up.
- **Not done here (documented, not faked):** reshaping the vertical flight into a real gravity parabola
  (`0.5 * 35.04 studs/s² * t²`) and solving body/limb pose (head clearance under the rail, roll hand plants).
  The solver applies a constant translation/yaw delta over the window, so vertical clearance must come from the
  target `z` / separate root keys; the source's "palms 1 m behind, hips on gravity arc" is a root-key/path
  problem above this solver. Collision/reachability and ground clamping are also out of scope.
- **Missing DOF clamps:** root translation `[x,y,z]` and yaw only. No hip/spine/chest/neck/limb DOF exists in
  this solver (it never invents joint keys); joints are copied verbatim. R6 and R15 are both supported
  identically because the solver only touches `root`, not any rig-specific bone. Landmark offsets for the
  specific rig (head/hand/foot) must be supplied by the caller; on R6 there is no 15-joint data, which does not
  matter here.

## Behaviour

- **Retime pass first**, then **warps** (additive root warp): translate root `[x, y, z]` and add to `root[3]`
  (yaw) over `[t0, t1]` so a landmark hits a world target at `t_hit` (vault, reach, step-over, hand plant,
  head clearance). Warps compose sequentially: each warp samples the frames already warped by earlier warps, so
  `target`/`yaw` of warp N are measured on the once-warped track; order matters and overlapping warps stack.
- Landmark = root + yaw-rotated local offset `landmark = [lx, ly, lz]` (default `[0, 0, 0]`, i.e. root origin).
  World axes: x right, y forward, z up; yaw 0 faces +y; forward = `(-sin yaw, cos yaw)`,
  right = `(cos yaw, sin yaw)`; rotation: `dx = lx*cos(yaw) - ly*sin(yaw)`, `dy = lx*sin(yaw) + ly*cos(yaw)`,
  `dz = lz`.
- **Root only.** Joints (`joints`, `r15_joints`) are copied untouched. Pair with `hand-ik` (12) /
  `foot-locking` (02) / `additive-lean` (05) for the rest of the body.
- No retimes/warps (or empty frames / unsupported rig) returns an unmodified deep copy. Input frames and params
  are never mutated. Deterministic, stdlib only (`copy`, `math`).
- Tracks are sampled by time, not list order; frames with non-finite/malformed `t` are ignored for sampling and
  skipped during warps/retimes; non-dict frames are passed through unchanged.

## Retime maths

For each retime dict (all times in seconds; invalid windows are skipped: missing/non-finite bounds,
`t1 <= t0`, `to1 <= to0`):

- `t0`, `t1`: original window; `to0` (default `t0`) and `to1` (default `t1`): new window.
- Frame time mapping (poses unchanged):
  - `t <= t0`: `t' = t + (to0 - t0)`
  - `t0 < t < t1`: `t' = to0 + (t - t0) * (to1 - to0) / (t1 - t0)` (uniformly stretched/compressed)
  - `t >= t1`: `t' = t + (to1 - t1)`
- Continuous at both edges; timing before/after the window is shifted by a constant (not scaled), so only the
  window changes speed. Multiple retimes in a list apply sequentially to the current `t` values.

## Warp maths

For each warp (all times in seconds, angles radians):

1. Sample the current track at `t_hit` (`_sample`): linear interpolation of root between bracketing frames,
   clamped to the ends; yaw interpolates along the shortest signed step (`_wrap_angle` of the frame-to-frame
   difference), so a track crossing ±π does not spin the long way.
2. Yaw delta: `dyaw = wrap(yaw_target - yaw_hit)` (`[-pi, pi]`, shortest path; +170° → -170° turns +20°).
3. Landmark offset rotated by the **post-yaw** heading `yaw_hit + dyaw` (so turning and moving together puts the
   landmark of the warped body on `target`).
4. Position delta: `delta = target - (pos_hit + rot(landmark, yaw_hit + dyaw))`.
5. Per-frame weight `s(t)` (`smootherstep(u) = u^3 * (6u^2 - 15u + 10)`, monotone, slope 0 at both ends,
   max slope 1.875 at u = 0.5):
   - `t < t0`: `s = 0`
   - `t0 ≤ t < t_hit`: `s = smootherstep((t - t0) / (t_hit - t0))`
   - `t_hit ≤ t ≤ t1`: `s = 1` (held)
   - `t > t1` and `hold` true: `s = 1` forever (delta carried for the rest of the clip, ignores `release`)
   - `t1 < t < t1 + release`: `s = 1 - smootherstep((t - t1) / release)` (eases back out, rejoins the track)
   - `t ≥ t1 + release`, or `release <= 0` without `hold`: `s = 0`
6. Apply: `root[:3] += delta * s`, `root[3] += dyaw * s` (stored yaw not re-normalised; equivalent mod 2π and
   continuous frame to frame).

Defaults / clamps: `t0` missing or `> t_hit` → `t0 = t_hit`; `t1` missing or `< t_hit` → `t1 = t_hit`;
`target` must be a list/tuple of ≥3 finite numbers (otherwise treated as absent); invalid `landmark` →
`[0, 0, 0]`; invalid `yaw` → absent; a warp with neither valid `target` nor valid `yaw` is skipped. Missing root,
short root, scalar root or bad root components → padded `[0, 0, 0, 0]` for that frame; non-finite/missing yaw →
0. Non-finite `release` falls back to the default. Malformed warp/retime entries and non-dict frames are skipped
without raising. If `t_hit` is before the first frame or after the last, sampling clamps to the track end (ramp
may stay partial; safe). Scalar/non-finite targets are skipped, never coerced into a fake target.

## Params

```python
PARAMS = {
    "warps": [],      # list of warp dicts below
    "release": 0.25,  # seconds to ease the delta back to 0 after t1; <= 0 = hard drop at t1 (unless hold)
    "retimes": [],    # list of retime dicts below, applied before warps
}
# retime dict:
{
    "t0": float, "t1": float,     # original window
    "to0": float, "to1": float,   # new window (defaults t0 / t1; to1 must be > to0)
}
# warp dict:
{
    "t0": float,                 # warp starts (weight 0 at/before t0)
    "t_hit": float,              # landmark hits target/yaw here; ramp is [t0, t_hit]
    "t1": float,                 # hold ends; default t_hit. After t1 the delta releases over `release` s
    "hold": bool,                # true = keep delta forever after t1 (source "everything after"); default false
    "target": [x, y, z],         # world position for the landmark (optional)
    "yaw": float,                # absolute target yaw in radians (optional; shortest-angle additive delta)
    "landmark": [lx, ly, lz],    # local offset from root, yaw-rotated (optional, default [0, 0, 0])
}
```

A warp with both `target` and `yaw` does both in one step (landmark uses the post-yaw heading). Use separate
warps for waypoints, e.g. reach then step-over. Backward compatible: existing `warps`/`release` calls without
`retimes`/`hold` behave exactly as before.

## R6 / R15 notes

Root-level and rig-agnostic: identical behaviour on `"R6"` and `"R15"`, `RIGS = ("R6", "R15")`. Both `joints`
and `r15_joints` are copied unchanged; missing joints on either rig are irrelevant here. Any other rig value
returns an unmodified deep copy. No bone/height dependence — landmark offsets are passed by the caller (e.g.
head centre ≈ `[0, 0, 4]` studs on R6 at neutral, hand/foot contact points from the move or IK solver). No
DOF beyond root x/y/z/yaw is faked or synthesized.

## Recommended engine hook (integrator wires this; not wired here)

- Best fit: a post-pass over the baked pose frames at the end of `Scene.bake()` / before renderer handoff in
  `bounce/core/anim.py`, where `frames` already match the pose-frame contract. Pass per-move warps in params.
  If retiming is used, ensure the downstream renderer/sampler indexes by frame `t` (not fixed FPS list order).
- Alternative: compute warps in the move builders (`bounce/moves/act.py`, `combat.py`, `basic.py`) where the
  timing windows already exist, then hand `{"warps": [...]}` to the bake post-pass. Existing wind-up → strike
  windows to align `t_hit` with:
  - `act.py`: `slap` wind-up `slap_wind_fr=1.5` fr → `slap_contact_fr=3.2` fr after strike start (set `t0` at
    wind-up start, `t_hit` at contact, `t1` at follow-through start); `point` whip `point_fr=1.5` fr;
    `slap_slide=0.5` studs lunge is the existing hand-authored root slide this replaces/absorbs.
  - `combat.py`: `jab_cross` chamber `0.09 s` then `t_hit = t + 0.18`; `uppercut` crouch `0.14 s` then
    `t_hit = t + 0.26`; recovery starts `~0.08–0.10 s` after hit (suggested `t1`).
  - `basic.py` / `jump.py`: reach/step-over/vault — `t0` at anticipation start, `t_hit` at plant/clearance,
    `t1` at the recovery key; use `hold: true` when the post-move run/roll must keep the shifted root.
- Ordering: apply retime + motion warping **before** limb solvers (`hand-ik`, `foot-locking`) and before any
  consumer that expects the final root (camera look-at, prop attach, contact events): the limb solvers then
  solve against the warped root. Re-sample events/positions keyed on the pre-warp root if they matter.

## Known limits

- Root translation + yaw only; no limb solve, no spine/hip bend, no body lean, no gravity-arc reshaping. Feet
  can slide — pair with foot-locking; hands do not reach the target without hand-ik; head clearance needs the
  caller's target/root keys.
- The delta is a constant offset held across the window: path shape is preserved and shifted, not bent along an
  arc; no obstacle avoidance, no ground clamp, no collision check, no reachability check (a large delta slides
  the whole body). Only one target per warp; use multiple warps for waypoints.
- Retiming changes frame `t` only; it does not resample/add frames. Renderers or consumers that ignore `t`
  (iterating frames at a fixed FPS) will not see the stretch. Retiming before a window shifts frames before it
  by `to0 - t0` (past the clip start if negative) — callers placing the clip should account for the start
  offset. Beyond a clip's last frame, a `hold` warp has no frames to carry into; the caller must run/append the
  post-move frames.
- `t_hit` frame-aligned → landmark equals target to float precision. Between frames, the warp is evaluated at
  frame times and the interpolated landmark has O(dt²) error (a few 1e-3 studs at 30 fps for ~1 stud deltas;
  ~1.5e-6 studs for the test's sub-frame retimed hit).
- Per-frame speed is bounded by `1.875 * |delta| / min(ramp, release)` plus base motion (smootherstep slope).
  With `release = 0` and `hold` false the delta drops to 0 at `t1` (pop if the body was moved); a very short
  `release` or ramp with a big delta still moves fast. `t_hit <= t0` degenerates to a step at `t_hit`.
- With both `target` and `yaw`, landmark heading uses the post-yaw orientation at `t_hit`; intermediate frames
  blend yaw and position with the same weight, so intermediate poses are not a solved trajectory.
- Default `release = 0.25 s` releases the offset after `t1` (rejoins the original track, which is `.0` after
  `t1 + release`). Use `hold: true` (or set `t1` beyond the last frame) to keep the offset to the end.
