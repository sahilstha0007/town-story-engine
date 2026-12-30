# 06 — Stride warping

Module: `bounce/core/realism/stride_warping.py` · Test: `tests/test_realism_stride_warping.py` · Rigs: R6, R15.

## What it does

Retimes and rescales an **existing** leg-swing signal so the step cycle keeps up with the root's
ground speed. It does **not** synthesise a gait, solve foot contacts, change stance timing, or run IK: it
warps the swing the clip already contains. Root `x/y/z/yaw` are never modified, and inputs are never
mutated (deep copy returned).

Per frame `i`:

1. Ground speed `v_i = hypot(dx/dt, dy/dt)` from central finite differences of `root[0:2]`
   (one-sided at the ends, non-uniform `t` supported; frame index / `fps` fallback if `t` is
   missing, non-finite, or non-increasing).
2. Speed ratio `r_i = v_i / base_speed`.
   Amplitude scale `a_i = clamp(r_i ** stride_gain_amp, 0, max_amp_scale)`.
   Phase-rate scale `k_i = clamp(r_i ** stride_gain_freq, 0, max_freq_scale)`.
   At `r_i <= 0` both scales are `0` (rest pose) even when a gain is `0` (`0 ** 0` is not allowed
   to keep legs whirring while stopped).
3. Gait frequency `omega` estimated from the demeaned anti-phase leg difference `d = L - R`:
   `omega = rms(d') / rms(d)` (for a sinusoid `d = D cos(omega t)` this is exact).
4. Cumulative phase advance `dphi(t) = integral omega * (k(t) - 1) dt` (trapezoid).
5. Each leg's swing `x` is phase-rotated by `dphi` using the derivative quadrature:
   `x_new = a * (x * cos(dphi) + (x' / omega) * sin(dphi))`.
   For a pure sinusoid this is `a * A cos(phi + dphi)`, i.e. exact frequency scaling by `k`
   and amplitude scaling by `a`. The same linear operator is applied to both legs, so exact
   left/right anti-phase (`R = -L`) is preserved. At `r = 1` (`a = 1, dphi = 0`) the result is
   bit-exact identity on the legs.

## Source prompt translation (three.js reference → our studs/rigs)

From `SOURCE_PROMPTS_THREEJS.md` header: **1 stud = 0.28 m**; speeds m/s ÷ 0.28 = studs/s.
`STUD_M = 0.28`, `SOURCE_SPEED_SLOW = 4.71 / 0.28 ≈ 16.82 studs/s`, `SOURCE_SPEED_FAST = 9.77 / 0.28 ≈ 34.89 studs/s`.

| Source spec (metres) | Our units / status |
|---|---|
| run speed 4.71 → 9.77 m/s | 16.82 → 34.89 studs/s. Our default `base_speed = 12.0` is the engine walk gait (`walk.py`: ~12 walk, ~21.4 run). Pass `params={"base_speed": SOURCE_SPEED_SLOW}` to match the source clip. |
| stride length 2.89 → 4.2 m (ratio ×1.453) | 10.32 → 15.0 studs. With default gains `0.5 / 0.5` and source base speed: `a = sqrt(34.89/16.82) ≈ 1.440`, within ~1% of 1.453. |
| cadence 1.6 → 2.3 strides/s (ratio ×1.438) | `k = sqrt(ratio) ≈ 1.440`, within ~0.2% of 1.438. Both work only up to `max_*_scale = 1.6`, so the source sprint (`1.44`) is not clamped by default. |
| "count strides by distance, or his legs jump" | Implemented as a continuous, distance-equivalent phase integral `∫ omega*k(t) dt`: no discrete stride boundary, so no jump. Constant speed is exactly `distance / stride_length`; varying speed is integrated smoothly. |
| stance shrinks 29% → 19% of a stride, each leg gets its own clock, change spread over the whole way | **Not implemented** (would be faked from pose frames). Uniform phase rotation preserves the existing stance/swing duty factor; pose frames carry no foot-contact/stance phase metadata. Needs gait-level integration in `walk.py`'s distance-driven `_feet` clock (or contact data), not a post-pass guess. |
| feet further apart front/back ≈ +1/5; heels fly up higher | Swing amplitude scaling moves the leg swing further front/back (`a` grows). On R15 the renderer's procedural knee formula depends on `|swing|`, so heel/knee lift rises with larger swing (capped by `max_amp_scale`). **R6 has no knee/ankle DOF**, so it cannot raise heels; no extra bones are invented. |
| 9 cm foot-lock correction shrinks to nothing | Owned by feature `02_foot-locking`; stride warping changes the swing that foot locking must lock. This module does not re-plant feet. |
| lean 8° → 55° (hips > half, spine/chest rest), neck/head lift to look ahead, arms hang/free arm wider, staff level, hips same height, feet still locked; check tilt 48–62°, sliding < 3 cm | **Not applied here / missing DOF.** Source asks for hips/spine/chest/neck/arm/staff control. R6 has only one rigid `Torso` + `Head` (no hips/spine/chest/neck split, no staff); R15 has `LowerTorso`/`UpperTorso` (renderer 40/60 split) + `Head` (no separate hips/spine/chest/neck/staff bones), and root `z` is untouched so hip height is unchanged by construction. Additive speed/bank pitch belongs to feature `05_additive-lean` (default cap 9°); do not fake 55° by overloading leg swing. The 48–62° tilt check and 3 cm sliding check are not measured by this feature. |

## Derivation (speed ratio → phase rate + amplitude)

Stance foot ground speed ≈ step frequency × step length, and step length scales with
`sin(swing amplitude)`. To avoid skating when root speed changes by `r`:

    f_new * sin(amp_new) ≈ r * f_old * sin(amp_old)

The gains split that requirement: `k = r ** stride_gain_freq` controls cadence and
`a = r ** stride_gain_amp` controls stride length. With the default `0.5 / 0.5`, each
contributes about `sqrt(r)`, so their product tracks `r`. Setting `gain_freq = 1,
gain_amp = 0` gives pure cadence scaling (closest to constant step length); the reverse gives
pure stride-length scaling. At `r = 1` (base speed) `a = 1`, `dphi = 0`: identity.
At `r = 0` (stopped) `a = 0`, `k = 0`: the swing decays to the zero-speed rest pose (unless the
whole track has no root motion, in which case it is returned unchanged).

## R6 / R15 mapping

- **R6**: only `joints["Left Leg"][0]` and `joints["Right Leg"][0]` (swing, radians; raise and
  twist untouched). Arms, torso, head untouched.
- **R15**: same semantic `Left Leg`/`Right Leg` swing warp (the renderer maps these to
  `UpperLeg`), plus consistency in `r15_joints` when present:
  - `LeftUpperLeg`/`RightUpperLeg` x receives the same delta as the semantic leg swing
    (preserves any pre-existing offset).
  - `LeftLowerLeg`/`RightLowerLeg` x receives the delta of the renderer's procedural knee
    curve `-min(1.60, 0.14 + max(0,s)*0.85 + max(0,-s)*1.25)` between old and new swing,
    clamped to `[-1.60, 0]`.
  - `LeftFoot`/`RightFoot` x receives `-0.32 * (actual clamped knee delta)`, matching the
    renderer's flat-ankle `-0.32 * knee` formula and staying consistent when the knee clamps.
  - Missing `r15_joints` or missing/malformed bones are skipped safely (semantic legs still
    warp; no bones are created). Only `r15_joints` keys that already exist are updated.
  - R15 knee/foot deltas assume the renderer's default procedural bend (`dz = 0`, stride > 0.1
    ankle branch). If the renderer adds `dz = max(0, -loc[2]) * 2.2` (root below ground) or uses
    the small-stride rest ankle, the delta is approximate. Explicit action overrides are adjusted
    relative to `joints["Left/Right Leg"]`.
- **Fail-safe copy:** empty/short (<3 frames), unsupported rig, or any frame with missing/malformed
  semantic `Left Leg`/`Right Leg` x or root x/y returns an unmodified deep copy.

## Params (`PARAMS`)

| key | default | meaning |
|---|---|---|
| `base_speed` | `12.0` | studs/s the input gait was authored at (engine walk ≈ 12; run ≈ 21.4; source slow run `16.82` = `SOURCE_SPEED_SLOW`) |
| `stride_gain_amp` | `0.5` | exponent for amplitude scale `r ** gain` |
| `stride_gain_freq` | `0.5` | exponent for phase-rate scale `r ** gain` |
| `max_amp_scale` | `1.6` | upper clamp on amplitude scale (lower clamp 0) |
| `max_freq_scale` | `1.6` | upper clamp on phase-rate scale (lower clamp 0) |
| `fps` | `30.0` | fallback frame rate if `t` is missing/non-finite/non-increasing |

Malformed/non-finite params fall back to defaults; negative clamps become `0`; `base_speed <= 0`
falls back to default; `fps <= 0` falls back to 30.0.

## Recommended engine hook (integrator)

- **Preferred (baked pose frames):** call `apply(frames, rig=rig, params=...)` after
  `Scene.bake()` for a shot/actor, before `blender_render.py`. It needs root translation and leg
  swing, both present in baked frames.
- **Move layer (`walk.py`):** `walk()` already drives phase by distance (`phi_at`) and stance
  offsets via `_feet`, so stance rarely skates; the only gap is per-gait fixed step/amp when a
  character is pushed or blends between gaits. For that, expose `base_speed = d0 / G["step"]`
  per gait, compute `ratio = v_of(t - t0) / vc` (already present as `w`), and scale `phi_at`
  integration and `G["amp"]` with the same `k` / `a` formula instead of post-warping. Keep the
  distance-driven `_feet` stance lock authoritative.
- Do not apply on top of `bounce/moves/fall.py` or `jump.py` airborne spans (no ground gait).
- If feature `05_additive-lean` is also applied for sprint pitch, note that it adds its own
  torso/head offset on top; this module does not touch torso/head, so they compose without
  double-counting legs.

## Known limits (honest)

- Approximate: a single-fundamental phase rotation of the existing swing curve. Non-sinusoidal
  stride shapes (hard contacts, fast swing ease) get slight harmonic distortion; amplitude is
  not exactly `a` for those curves.
- Not full IK: feet are not re-planted, heel-toe roll is not adjusted, and stance-foot ground
  speed is not solved — only step cadence and swing amplitude are warped. Residual skate remains
  on sharp accelerations, turns, and clips whose leg motion is not periodic (e.g. kick, stagger).
- Stance duty factor (source 29% → 19%) is unchanged; changing it needs a non-uniform per-leg
  phase clock based on contact data, which is not available in pose frames.
- `omega` is one global estimate per track (from demeaned `d`); a clip with genuinely different
  cadences (walk then run baked into one track) is bounded by the global frequency and the clamps.
- Amplitude scaling multiplies the full swing value around zero by `a * cos(dphi)`; a non-zero
  mean leg offset (fixed forward lean at the hip) also scales, except where phase rotation mixes
  it with the derivative. Rest pose at exactly zero swing is preserved.
- Very short tracks (<3 frames), no root motion, no leg cycle, missing leg joints/root fields return
  an unmodified copy. Speed is horizontal magnitude, so backpedalling/side-stepping warps the same way.
- R6 has no knee/ankle DOF: heels cannot fly higher and no knee bend is synthesised. R15 knee/foot
  deltas assume `dz = 0` and the default procedural ankle branch; explicit per-bone action
  overrides are adjusted relative to that assumption.
- 55° sprint lean, spine/chest/hips/neck distribution, staff level and hip-height drop are out of
  scope and not fabricated (missing DOFs; see table above).
- Not wired into the engine yet (P1 integrator, P2 Blender probe pending).
