# 09 — landing recovery (`landing-recovery`)

Module: `bounce/core/realism/landing_recovery.py` · Test: `tests/test_realism_landing_recovery.py`
`NAME = "landing-recovery"`, `RIGS = ("R6", "R15")`, pure stdlib, additive, deterministic, copies input.

## Source spec → our rig

Source (`SOURCE_PROMPTS_THREEJS.md` § "Landing Recovery", three.js runner in metres):

- Play the landing clip from the moment the left foot touches; hips sink 85 → 60 cm (0.25 m) in 0.15 s.
- Left foot stands 0→0.33 s; right foot stands 0.2→0.45 s; left re-plants at 0.525 s, 1.84 m ahead, and he runs on.
- He loses speed on impact and gets it back (the lag stays, ~1.8 m behind the game path).
- Hold both shoes on their spots while planted; fade the correction out in 0.15 s on lift.
- If word 7 (hang time) is off, play this after the first try's jump. Auto-detect the landing.
- Check: one knee almost on the stone, hips down to ~60 cm, sliding < 3 cm.

Unit translation (1 stud = 0.28 m):

- Timings: 0.15 s × 30 fps = **4.5 frames** absorb; (0.525 − 0.15) s × 30 = **11.25 frames** recovery.
- Hip drop: direct metre conversion is 0.25 / 0.28 = 0.893 studs, but `prashna_r15` rest hip is only 2.0609 studs
  (57.7 cm), already below the source character's 60 cm low point. We use the **ratio** 0.25 / 0.85 = 0.294 of hip
  height → **0.606 studs**, so the crouch scales with the rig instead of burying it.
- Knee: default 85° deep fold, R15 amplitude **clamped to 1.60 rad** (the renderer's procedural knee clamp);
  hip flex and ankle follow the clamped angle. `knee_bend_deg > 91.67°` is not representable on R15 and is clamped,
  not faked. Lead leg = left, trail (right) leg folds 15% deeper by default (`leg_asymmetry`) for the low one-knee
  silhouette.
- The 1.84 m / 1.8 m positional offsets are stride-scale outputs of the mocap clip, not a fixed stud offset to
  hard-code; the speed-loss lag accumulates from the actual root path (per-frame steps), so the resulting lag is in
  studs and depends on the approach speed.

## Behaviour

On landing, the character compresses (knee flex, hip/root sink, torso pitches forward, head nods, arms trail
back) and settles back to the pre-landing pose. Offsets are **additive** on top of whatever pose the input frames
already carry (e.g. `jump.py`'s own `land()` crouch), so the solver never key-replaces existing motion.

Envelope per landing, at frame offset `k = i - contact_index`:

- `0 <= k < absorb_frames`: smoothstep `u*u*(3-2u)`, `u = k / absorb_frames` — 0 at contact, 1 at peak.
- `absorb_frames <= k < absorb_frames + recovery_frames`: critically damped decay with zero initial slope,
  `((1+d*v) e^(-d*v) - (1+d) e^(-d)) / (1 - (1+d) e^(-d))`, `v = (k - absorb_frames) / recovery_frames`,
  `d = settle_damping`. Monotone, C1 at the peak, **exactly 0** at `k = absorb_frames + recovery_frames`.
- `k >= absorb_frames + recovery_frames`: 0 (pose equals input again).

If the track ends before recovery finishes, offsets are truncated honestly at the last frame (no clamping to zero,
no error). Multiple contacts take the max envelope (not summed), so chained hops stay bounded.

### Horizontal speed loss (kept lag)

While the envelope is non-zero, each root `x/y` step is scaled by `1 - speed_loss * e_i` and the lost distance is
accumulated into a permanent offset (`root.x/y = original - lag`). The contact frame itself is unchanged, the step
speed returns to the input once the envelope ends, and the accumulated lag stays for the rest of the track (the
actor is behind the game path, as in the spec). Yaw is never touched. With no horizontal motion the lag is zero.
Pass `speed_loss=0.0` to restore the old path-preserving behaviour.

## Contact detection

1. **Explicit**: `params["contacts"] = [t_sec, ...]` (any sequence) — each time maps to the nearest frame
   (ties to the earlier frame). `contacts=[]` means "no landings" and disables auto-detection.
2. **Auto** (no `contacts` key or `None`): scan `root[2]` from the input frames. A flight starts when
   `z > ground_z + 0.18` (walk/run bob ≤ ~0.14 stays under this). Contact is the next descending frame
   (`z < z_prev - 1e-5`) with `z <= ground_z + 0.10`; the flight flag resets until the root rises above the
   airborne threshold again. Tracks that start elevated and drop are detected.

No contact → returned deep copy is identical to the input.

Word 7 off (hang time disabled): no special path needed. The detector keys off the actual descending `root.z`
track (or the caller's `contacts` after the first-try jump), so landing recovery works identically whether the
jump was hang-time-warped or not.

## R6 / R15 mapping (radians, additive on the joint euler lists)

| Channel | R6 (`joints`) | R15 (`r15_joints` unless noted) |
|---|---|---|
| Knee flex (`knee_bend_deg`) | `Left Leg` swing `+0.5*kb*e*sL`, raise `+0.35*kb*e*sL`; `Right Leg` swing `-0.5*kb*e*sR`, raise `-0.35*kb*e*sR` (rigid lunge + outward splay; contract's negated Right raise) | per side `amp = min(kb*sSide, 1.60)*e`: `LowerLeg` x `-amp` (matches renderer sign), `UpperLeg` x `+0.5*amp`, `Foot` x `+0.5*amp` |
| Torso pitch (`torso_pitch_deg`) | `joints["Torso"]` x `-tp*e` | `joints["Torso"]` x `-tp*e` (renderer splits 40/60 Lower/UpperTorso) |
| Head nod | `joints["Head"]` x `-0.55*tp*e` | same channel |
| Arm trail (`arm_trail_deg`) | `joints["Left Arm"]`/`["Right Arm"]` x `-at*e` | same `joints` channels |
| Hip drop (`hip_drop`) | `root[2] = max(z - hd*e, ground_z - hd)` | same |
| Speed loss | `root[0..1]` lag on active envelope, kept | same |

`lead_leg` = left → `sLeft = 1 - leg_asymmetry`, `sRight = 1 + leg_asymmetry` (swap if right is lead). R6 has no
knee bones: knee absorption is approximated by the leg front/back swing split plus outward raise; root sink carries
the crouch. R15 legs are written only to `r15_joints`; the renderer applies them after its procedural knees/ankles,
so explicit values win without double-bending. Missing joints default to `[0, 0, 0]`; missing `r15_joints` is
created on R15 frames when offsets are non-zero; short/missing root vectors are left alone.

## Params (defaults)

| Param | Default | Meaning |
|---|---|---|
| `knee_bend_deg` | 85.0 | Knee flexion at peak (R15 clamped to 1.60 rad per leg; R6 derives swing/splay) |
| `hip_drop` | 0.606 | root.z sink in studs at peak (0.25/0.85 × prashna_r15 hip 2.0609) |
| `torso_pitch_deg` | 24.0 | Forward torso pitch at peak (head nod = 0.55×) |
| `arm_trail_deg` | 25.0 | Arm swing backwards at peak |
| `absorb_frames` | 4.5 | Contact → peak compression, frames (0.15 s @ 30 fps) |
| `recovery_frames` | 11.25 | Peak → original pose, frames (→ 0.525 s total @ 30 fps) |
| `settle_damping` | 5.0 | Critically damped decay rate (clamped ≥ 0.1) |
| `ground_z` | 0.0 | Nominal ground root.z for detection |
| `contacts` | None | Explicit landing times (s); overrides detection; `[]` disables |
| `speed_loss` | 0.35 | Fraction of horizontal step lost at peak; lag kept after recovery; 0 disables |
| `lead_leg` | "Left" | Foot that touches first |
| `leg_asymmetry` | 0.15 | Lead knee scale `1-a`, trail `1+a` (clamped 0..0.6) |

Unknown keys are ignored. `absorb_frames <= 0` puts the peak on the contact frame itself.

### Root z ground clamp

The effective floor is `ground_z - hip_drop`: the root may sink down to the full crouch depth below `ground_z`
and never below it. With `hip_drop = 0` the root never goes below `ground_z`. Input frames already below
`ground_z - hip_drop` are left exactly as they are (never pushed further, never lifted).

## Recommended engine hook

- **`bounce/moves/jump.py::land()`**: pass the landing time into an actor layer calling
  `apply(frames, rig, {"contacts": [t], "ground_z": 0.0, ...})` on baked actor frames, or use it as the additive
  layer for `recover=True` landings. Beware double-crouch with `jump.py`'s own `_zkey` sink when wiring.
- **R15 renderer** (`bounce/render/blender_render.py` ~819–900): r15 overrides (`{**act_ov, **r15_ov}`) are applied
  last, so feed this module's `r15_joints` through that path (or into `st["r15_joints"]`).
- **Generic anim layer** (`bounce/core/anim.py`): post-pass on the baked frame list with `contacts` from
  `scene.events` (`kind == "land"`).

## Known limits / not faked

- **Foot planting is not done here.** The pose-frame contract carries joint eulers, not foot world positions, and
  the source's foot-spot hold (left 0–0.33 s, right 0.2–0.45 s, re-plant 0.525 s, 0.15 s fade on lift) needs foot IK
  and ground contact. No fake "locked" claim: pair with `foot_locking` (feature 02) or an engine foot-IK layer. The
  footprint timing is documented above but not applied as a separate stance per-leg envelope.
- **Run restart / stride phase**: starting the run with the left foot at 0.36 of a stride and the 1.84 m re-plant
  belong to the stride/run system (clips + foot-locking), not this additive landing layer.
- **One shared envelope** for torso/head/arms/knees: no per-joint lag or arm follow-through (feature 04), no
  secondary chains, no dust/audio events.
- `speed_loss` is a root-path lag in studs, not a physical friction model; it never changes yaw or reorders frames.
  It also applies if an explicit contact is placed while the root is still moving horizontally mid-air.
- Auto-detection is a height-band heuristic, not physics: drops that never rise above `ground_z + 0.18` (or land
  more than 0.10 above `ground_z`) are not detected; pass `contacts` for those. Stairs/ledges need their own
  `ground_z`.
- R6 is a 6-joint rigid rig: no real knees/ankles; flexion is faked by leg swing split + outward splay and does not
  geometrically lower the hips (root sink carries the crouch). R15 hip/knee/ankle is a planar squat
  (0.5 / -1 / 0.5 ratio) with knee clamp 1.60 rad, no foot IK; foot world position is not pinned.
- Not yet wired into `anim.py`, `moves/*` or the renderer; nothing changes on screen until the integrator hooks it
  and runs a Blender probe.
