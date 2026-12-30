# 15 — active-ragdoll (`bounce/core/realism/active_ragdoll.py`)

`NAME = "active-ragdoll"` · `RIGS = ("R6", "R15")` · pure stdlib, deterministic.

Two modes share `active_ragdoll.apply(frames, rig="R6", params=None)`:

1. **Legacy impulse/torque reaction** (default): an impact dict with `impulse` / `torque` drives a springy
   deviation from the animated pose that recovers exactly at `t + duration`.
2. **Full 23-weight ragdoll** (`"mode": "ragdoll"` or `"ragdoll": True`): a muscle-driven point-mass body built
   from the pose at the blow + `build_delay`, blown back, folded toward a fall-clip goal, landed, slid to rest,
   and held settled (no spring back to the animation).

`apply` never mutates input and returns a deep copy; every frame is finite.

## Legacy mode (kept unchanged)

Each impact is simulated independently on a fixed-step grid (`substep = 1/240 s`) and superposed linearly:
damped root translation + yaw spring, damped torso pitch/roll/twist spring with push coupling, follow springs for
head/arms/legs, R15 kneecap/elbow/wrist/ankle deviations, ground clamp at `ground_z`, and a smoothstep recovery
fade over the last `recovery_blend` of `duration` so frames at `t + duration` are bit-identical to the input.
R6 gets the 6 semantic joints only (no elbows/wrists/knees/ankles, no left/right limb asymmetry).

Legacy impact keys: `t` (absolute s), `impulse` `[ix,iy,iz]` studs/s, `torque` `[pitch,roll,yaw]` rad/s
(`+pitch` forward, `+roll` toward own right, `+yaw` left), `duration` (0.8 s), `strength` (1.0), `mass` (1.0),
`damping` (1.0). Legacy params: `duration`, `ground_z`, `gravity` (120), `fps` (30), `substep`, `max_substeps`,
`mass`, `height`, `linear_stiffness`/`linear_damping` (50/12), `angular_stiffness`/`angular_damping` (80/14),
`ground_friction` (8), `torso_push_gain` (0.25), `twist_lag`/`twist_stiffness`/`twist_damping` (0.35/90/10),
`head_follow`/`head_stiffness`/`head_damping` (0.55/110/7),
`arm_swing_gain`/`arm_raise_gain`/`arm_stiffness`/`arm_damping` (0.7/0.35/130/6),
`leg_swing_gain`/`leg_spread_gain`/`leg_stiffness`/`leg_damping` (0.45/0.25/150/9),
`knee_gain`/`elbow_gain`/`ankle_gain`/`hand_gain` (0.8/0.6/0.32/0.25), `max_root_offset` (3.0 studs),
`max_joint_dev` (1.0 rad), `recovery_blend` (0.25).

## Full ragdoll mode

Trigger: any impact dict with `"mode": "ragdoll"` or `"ragdoll": True`. Such impacts bypass the legacy path;
other impact dicts in the same list still run through the legacy path. `gate` defaults to `True`; if a ragdoll
impact has `"gate": False`, `apply` returns an exact untouched deep copy of the input frames.

Impact keys for ragdoll mode: `t` (blow time), `attacker_yaw` (default 0, engine yaw convention: yaw 0 faces
`+y`, forward `(-sin yaw, cos yaw)`, attacker's right `(cos yaw, sin yaw)`), `strength` (1.0), `mass` (1.0),
`duration` (ragdoll window after build, default 2.5 s), `build_delay` (0.085 s), `staff` or `holds_staff`
(default `True`; adds `"staff_released": True` to every frame at `t >= t_blow`), `gate` (default `True`).

### Units and exported tables

- 1 stud = 0.28 m (`STUD_M`). Speeds `m/s -> studs/s` divide by `STUD_M`; gravity `9.81 m/s^2 = 35.0357 studs/s^2`.
- Source unit mass 1.0 per weight; muscle force cap 260 source units (`m/s^2` equivalent at unit mass) is stored
  as `260 / STUD_M = 928.57 studs/s^2` and documented as source units in `RAGDOLL_PARAMS["ragdoll_force_cap"]`.
- R15 dimensions from `prashna_r15`: height 4.9217 (`RAGDOLL_HEIGHT`), hip height 2.0609 (`RAGDOLL_HIP`).
- `WEIGHTS` (23, order fixed), `WI` (name -> index), `WEIGHT_REST` (local rest positions, x right / y forward /
  z up, origin on the ground under the standing character), `WEIGHT_LINKS` (24 distance constraints),
  `WEIGHT_IMPACT_SCALE` (23), `ARM_WEIGHT_IDS` (8: shoulder/upper_arm/forearm/hand).

| # | weight | parent bone (R15) | impact scale |
|---|---|---|---|
| 0 | `hips` | LowerTorso | 1.55 |
| 1 | `spine` | LowerTorso | 1.75 |
| 2 | `chest` | UpperTorso | 1.05 |
| 3 | `neck` | UpperTorso | 0.60 |
| 4 | `head` | Head | 0.50 |
| 5 | `left_hip` | LowerTorso | 1.55 |
| 6 | `right_hip` | LowerTorso | 1.55 |
| 7 | `left_shoulder` | UpperTorso | 0.80 |
| 8 | `right_shoulder` | UpperTorso | 0.80 |
| 9 | `left_upper_arm` | LeftUpperArm | 0.80 |
| 10 | `right_upper_arm` | RightUpperArm | 0.80 |
| 11 | `left_forearm` | LeftLowerArm | 0.40 |
| 12 | `right_forearm` | RightLowerArm | 0.40 |
| 13 | `left_hand` | LeftHand | 0.00 |
| 14 | `right_hand` | RightHand | 0.00 |
| 15 | `left_thigh` | LeftUpperLeg | 0.95 |
| 16 | `right_thigh` | RightUpperLeg | 0.95 |
| 17 | `left_shin` | LeftLowerLeg | 0.40 |
| 18 | `right_shin` | RightLowerLeg | 0.40 |
| 19 | `left_foot` | LeftFoot | 0.00 |
| 20 | `right_foot` | RightFoot | 0.00 |
| 21 | `left_toe` | LeftFoot | 0.00 |
| 22 | `right_toe` | RightFoot | 0.00 |

`WEIGHT_LINKS`: hips-spine-chest-neck-head; hips-left_hip, hips-right_hip, left_hip-right_hip; chest-left/right
shoulder, left_shoulder-right_shoulder; shoulder-upper_arm-forearm-hand per arm; hip-thigh-shin-foot-toe per leg
(24 links). Link rest lengths are measured from the built pose at the blow so authored bends are preserved.

### Blow velocities (`initial_velocities(attacker_yaw, strength, mass)`)

Every weight gets `3.4 m/s` upward (`/0.28 = 12.1429 studs/s`). The `8.4 m/s` along-attacker component is rotated
22 deg toward the attacker's right (`RAGDOLL_RIGHT_DEG = 22`), multiplied by the weight's impact scale, divided
by `STUD_M`, and scaled by `strength / mass`:

```
forward = (-sin attacker_yaw, cos attacker_yaw)
right   = ( cos attacker_yaw, sin attacker_yaw)
dir     = cos(22 deg) * forward + sin(22 deg) * right
v_i     = [dir.x * 8.4 * scale_i / STUD_M, dir.y * 8.4 * scale_i / STUD_M, 3.4 / STUD_M] * (strength/mass)
```

At yaw 0 the body travels `+y` and `+x` (about 22 deg right of the attacker's facing).

### Goal clip and `bestTurn`

- `load_fall_places(path="assets/anims/r15.json", clip="fall")` returns a list of 23-weight goal positions in the
  character's local frame (same units/axes as `WEIGHT_REST`), with `.duration` attached. It reads the clip's
  per-bone CFrame tracks (pos(3) + rot(3x3), translations already in studs) and FK's the `prashna_r15` pivots.
  `load_fall_clip(path, clip)` returns `(places, duration)`. Missing/unreadable clip falls back to a synthetic
  on-the-back goal (`_fallback_fall_places`, duration 1.0 s).
- `params["fall_places"]` overrides the clip: a list of 23-vector frames (or `_FallPlaces` with `.duration`), with
  optional `params["fall_duration"]`. The goal is sampled from `t = 0` and wrapped (`s % duration`).
- `best_turn(positions, goal, samples=36)` searches periodic yaw turns in `[0, 2pi)` (grid of `samples`) about
  the vertical axis after co-translating both COMs; minimizes sum of squared distances over all 23 weights.
  In the solver it re-runs every `ragdoll_best_turn_interval` (0.05 s), then the goal is translated to the body's
  current COM each step (`_place_goal`). No continuous refinement past the grid (`k=samples`).

### Muscles and cancellation

Per weight force is a critically damped spring (`zeta = ragdoll_zeta`, default 1):

```
w_i(s) = muscle_omega(s) (rad/s),  or * (2/3) for ARM_WEIGHT_IDS
F_i = w_i^2 * (goal_i - p_i) - 2 * zeta * w_i * v_i
```

capped at `ragdoll_force_cap / STUD_M` per weight before cancellation. `muscle_omega(s)` is 4 rad/s at the blow
(`s = 0`), smoothsteps (`u^2(3-2u)`) to 15 rad/s over 0.3 s, stays 15 rad/s, then fades smoothly to 0 from
`ragdoll_muscle_release` (1.0 s) over `ragdoll_release_blend` (0.12 s); 0 afterwards (arms release at 2/3 scale).

`muscle_forces(positions, velocities, goal, s, params)` builds the 23 pulls and passes them through
`cancel_internal_forces(positions, forces)`: remove the mean (net) force from every pull, compute total torque
about the COM, solve the 3x3 unit-mass inertia system `I * omega = torque` and subtract `omega x r` from every
pull. Net force and net torque over all 23 weights are then ~0, so muscles only bend/deform the body; translation
and spin come from the initial blow, gravity and contact. This runs every substep before integration.

### Integration, links, floor, settle

- Fixed substep `dt = 1/960 s` (`ragdoll_dt`), semi-implicit Euler, velocity drag `ragdoll_damping` (0.25 /s),
  gravity along `-z`, speed safety clamp `ragdoll_max_speed` (200 studs/s).
- Per substep after integration: `ragdoll_link_iterations` (4) passes of 24 pairwise distance constraints
  (equal half-corrections), with a hard per-weight floor clamp `z >= ground_z` inside every pass.
- Floor response: weights at the floor get `vz = 0` (no bounce) and horizontal velocity decays by
  `ragdoll_friction` (6 /s) with tiny velocities zeroed. This is what slides then stops the body.
- Separating relative velocity on links is damped (wire-constant snap) so chains do not stretch/oscillate.
- Rest detection starts after muscles have released (`s > release + blend`): max speed <= `ragdoll_rest_speed`
  (0.06) for `ragdoll_rest_time` (0.2 s) stops the simulation; the settled snapshot is held for every remaining
  frame in the active window (no spring back). The simulation is also bounded by `duration` from
  `t_start = t + build_delay`.
- Build snapshot: the pose at `t_start` (interpolated pose frames) is converted by `build_weights`; the frame at
  `t_start` itself is the built pose; earlier frames are untouched except `staff_released` added from `t` onward
  when the staff is held. If the blow arrives after the last frame time, nothing changes.
- If a non-finite state ever appears, the solver rolls back to the previous snapshot and freezes finite.
- Determinism: pure stdlib loops, deterministic order, no random/time input; repeated calls return identical
  frames.

### Building and mapping weights (`build_weights` / `map_weights`)

- `build_weights(pose, rig, ground_z)` FK's 23 world positions from a pose frame. R15 frames with `r15_joints`
  use the 15-bone `prashna_r15` hierarchy (local XYZ eulers, rest pivots); R6 or R15 without `r15_joints` uses the
  semantic 6-joint hierarchy with torso-relative arms/legs, limb XZY euler (`Ry*Rz*Rx`), and hinge joints
  (elbow/wrist/knee/ankle) from `r15_joints` when present. Zero pose maps exactly to zero eulers and `WEIGHT_REST`.
- `map_weights(positions, rig, ground_z)` returns `(root, joints, r15_joints|None)`:
  - `root = [x, y, z, yaw]`: x/y at the `hips` weight; **z = pelvis (hips) height above `ground_z`**; yaw from the
    body's right axis (shoulders, or hips if longer) projected to xy; if the body is on its side, forward =
    up x right. `root` z therefore differs from the input frame convention (input root z is a base offset, usually
    0 standing) — reconstructing weights from a mapped frame uses `build_weights(frame, rig, ground_z - RAGDOLL_HIP)`.
  - `joints` always has the 6 semantic keys `Torso, Head, Left Arm, Right Arm, Left Leg, Right Leg`.
    `Torso` euler XYZ from the orthonormal torso frame `[right, forward, up]` built from chest-hips and the
    shoulder line; `+pitch` (lean forward) is `Torso.x` **negative**, `+roll` toward own right is `Torso.y`
    positive, twist `Torso.z`. `Head` from the neck->head up vector in the torso frame (`-x` nod forward).
    Arms are torso-relative, legs torso-relative, using the downward-vector swing/raise extraction.
  - Limb conventions: `XZY` (`Ry(raise)*Rz(twist)*Rx(swing)`); swing `x` positive forward; outward raise `y`
    positive for the **left** side and negative for the **right** side (semantic `Left/Right Arm` and
    `Left/Right Leg` carry their signed euler value; R15 `UpperArm`/`UpperLeg` equal the semantic arm/leg).
  - R15 also returns all 15 `r15_joints`: `LowerTorso = 0.4 * torso`, `UpperTorso` = remainder rotation so the
    hierarchy composes back to the torso frame (for pure pitch this is 0.6 * torso), `Head`, UpperArm/LowerArm/
    Hand and UpperLeg/LowerLeg/Foot (hinge joints about local x, with elbow/wrist/knee/ankle angle extraction
    from consecutive segment vectors; R15 legs are in the LowerTorso parent frame).
  - Clamps (rad): torso ±3.1 each, limb swing/raise ±3.1, elbow [-1.8, 2.8], wrist ±1.2, knee [-2.6, 0.6],
    ankle ±1.4, head ±2.6. NaNs/infinities never emitted.
  - Grounding: because mapping is approximate (euler clamps, dropped twist, vector-extracted hinges), FK of the
    mapped pose can dip a weight slightly below `ground_z`; `map_weights` checks the rebuilt 23 weights and, if
    needed, lifts `root.z` by the deficit so the mapped pose stays on/above the floor. The solver's own positions
    satisfy `z >= ground_z` at every substep; mapped poses can be lifted a few centimetres relative to the
    solver's true pelvis height.

### Ragdoll params (defaults in `RAGDOLL_PARAMS`, merged into `PARAMS`)

| key | default | meaning |
|---|---|---|
| `build_delay` | 0.085 s | delay from blow to building the body from the animated pose |
| `ragdoll_duration` | 2.5 s | max simulated window after build; settled pose is held afterwards |
| `ragdoll_dt` | 1/960 s | integration substep |
| `ragdoll_gravity` | 9.81 / 0.28 | gravity (studs/s²) |
| `ragdoll_damping` | 0.25 /s | linear velocity drag |
| `ragdoll_friction` | 6.0 /s | horizontal velocity decay while touching ground |
| `ragdoll_freq_stunned` | 4.0 rad/s | muscle spring frequency at blow |
| `ragdoll_freq_active` | 15.0 rad/s | muscle spring frequency after ramp |
| `ragdoll_freq_ramp` | 0.3 s | smooth ramp time 4 -> 15 |
| `ragdoll_arm_freq_scale` | 2/3 | arm frequency multiplier |
| `ragdoll_muscle_release` | 1.0 s | time after build when muscles start releasing |
| `ragdoll_release_blend` | 0.12 s | smooth fade to zero muscle strength |
| `ragdoll_force_cap` | 260.0 | source-unit force cap per weight (m/s² at unit mass; /0.28 applied) |
| `ragdoll_zeta` | 1.0 | spring damping ratio (critically damped) |
| `ragdoll_link_iterations` | 4 | distance-constraint relaxation passes per substep |
| `ragdoll_rest_speed` | 0.06 studs/s | max speed counted as rest (after release) |
| `ragdoll_rest_time` | 0.2 s | time at rest before stopping integration |
| `ragdoll_max_speed` | 200 studs/s | velocity safety clamp |
| `ragdoll_fall_path` / `ragdoll_fall_clip` | `assets/anims/r15.json` / `fall` | goal clip |
| `ragdoll_best_turn_samples` | 36 | yaw grid for `best_turn` |
| `ragdoll_best_turn_interval` | 0.05 s | re-search interval for goal alignment |
| `ragdoll_staff_release` | True | master switch for the staff release flag |
| `fall_places` / `fall_duration` | None | optional custom 23-weight goal frames / duration |

### Public helpers (stdlib, reusable/tested)

`initial_velocities`, `load_fall_clip`, `load_fall_places`, `best_turn`, `muscle_omega`, `muscle_forces`,
`cancel_internal_forces`, `build_weights`, `map_weights`, `apply_ragdoll`. Constants `WEIGHTS`, `WI`,
`WEIGHT_REST`, `WEIGHT_LINKS`, `WEIGHT_IMPACT_SCALE`, `ARM_WEIGHT_IDS`, `RAGDOLL_PARAMS`, `STUD_M`, `RAGDOLL_HIP`.

## Known limits / approximations

- **Not a rigid-body solver**: no inertia tensors (unit-mass points, scalar drag), no angular joint limits or
  rotational constraints, no self-collision. Bodies couple only through 24 distance constraints + floor; limbs
  can fold through the torso and the settle pose is a point-cloud equilibrium, not a validated anatomically
  plausible pose.
- **`best_turn` grid** is discrete (36 samples = 10 deg steps by default) and only re-searched every 0.05 s; no
  sub-grid refinement, so goal orientation can jitter by up to half a step when the search changes. The fall clip
  skeleton is FK'd onto the 23 proxy weights, not the full R15 mesh.
- **Pose mapping is approximate**: joint extraction uses segment direction vectors, so it loses axial twist
  (e.g. head yaw, torso twist when the whole torso rotates; root yaw absorbs shoulder/hip facing), drops
  coupled raise/swing terms in elbow/knee/ankle estimates, and clamps euler angles. R15 torso split is forced
  40/60 in mapping and only reproduces 60% exactly for simple pitch; R6 has only 6 joints and cannot represent
  elbow/wrist/knee/ankle, so those DOFs are dropped on R6 output.
- **Root z convention differs from legacy/input frames**: mapped output root z = pelvis height above `ground_z`
  (≈2.06 standing), not the input base offset (0 standing). Rebuilding weights from mapped output requires the
  `-RAGDOLL_HIP` ground shift; the mapped pose can be lifted up to a few cm to keep reconstructed weights above
  the floor.
- **Ground/rest behaviour**: floor is a hard plane at `ground_z`; no body-part friction anisotropy, no bounce,
  no self-support. Rest detection uses max weight speed after muscle release; if speeds never drop below
  `ragdoll_rest_speed` within `duration`, the last simulated state is simply held. The default friction (6 /s)
  slides a standing hit several studs; tune `ragdoll_friction` / `ragdoll_duration` per scene.
- **Multiple ragdoll impacts** in one call are applied sequentially, each overwriting active frame poses from its
  own built pose (not superposed); a gated-off ragdoll impact returns the whole original copy before legacy
  impacts run.
- **Staff release** only adds the flag key `staff_released: True`; it does not detach/remove a staff prop itself
  (renderer/integrator must read the key). Frames before `t` are untouched.
- Legacy limits still apply to legacy mode (simplified compliant joints, no topple, linear superposition).
- Not wired into the renderer/engine and not Blender-probed; only the solver and unit tests exist. Visual tuning
  of the fall clip alignment, joint extraction and friction needs a P2 probe on `ben` (R6) and `prashna_r15`
  (R15).

Tests: `python3 -m unittest tests.test_realism_active_ragdoll -v` (legacy 20 + full ragdoll tests).
