# 03 — counter-rotation (shoulders vs hips)

Module: `bounce/core/realism/counter_rotation.py` · Test: `tests/test_realism_counter_rotation.py`
Status: solver only (integrator wires it; see "Engine hook" below).

## Behaviour

Adds the missing pelvis-vs-chest opposition to existing poses, on top of the input values (never replaces them):

- **Drive** (signed scalar `C`, radians, positive = left leg forward / left turn / chest-led twist):
  - stride: `rad(stride_twist_deg) * (Left Leg swing x - Right Leg swing x)` — matches the renderer's existing
    `counter_z = 0.14 * (lleg_e[0] - rleg_e[0])` sign (positive diff → pelvis +z, chest −z).
  - turn: `rad(turn_twist_deg) * yaw_step_30fps`, where `yaw_step_30fps = wrap(dyaw) / dt / 30` using centered yaw
    differences over the frame list (so a left turn also gives pelvis +, chest −).
  - existing torso twist: `-rad(punch_twist_deg) * Torso.twist z` — counter to the chest lead already in the pose
    (punches/gestures in `moves/combat.py`).
  - total `C` is clamped to `±max_twist_deg` (default `28°` relative pelvis-vs-chest).
- **Split** (relative twist `C` is pelvis-vs-shoulder world yaw):
  - pelvis world twist `L = +hip_share * C`; local chest twist `U = -C_lagged`.
  - world shoulder twist `S = L + U = hip_share * C - C_lagged` (for constant `C` and default `hip_share = 0.5`:
    pelvis `+14°`, shoulders `-14°`, `28°` apart at full stride, inside the spec's 24–32° window).
  - `C_lagged` samples `C` at `t - lag_frames/30` by linear interpolation (clamped at the first/last frame), so hips
    lead shoulders. Default `lag_frames = 3.0` ≈ 0.14 stride on a ~21-frame run cycle (30 fps).
- **Roll counter**: `lower_roll = -roll_ratio * L`, `shoulder_world_roll = -roll_ratio * S`,
  `upper_roll = shoulder_world_roll - lower_roll` (local chest roll so world roll matches the shoulder counter).
- **Head counter**: `head_dz = -head_counter * S` (default `head_counter = 1.0` → 0° residual face yaw, well under the
  spec's 7° cap).
- **Rest**: if stride, yaw rate and torso twist are all zero (or all drives cancel under 1e-12), frames are returned
  as exact deep copies (no added keys, no offsets). Empty input returns `[]`; 1-frame input is valid; missing joints
  default to `[0, 0, 0]`; unknown rigs return an unmodified deep copy; invalid/non-finite params fall back to defaults.

## R6 / R15 mapping

All pose joint values are **radians**; all `PARAMS` gains/limits are **degrees** (converted with `math.radians`).
`Torso` euler = `[x = -pitch, y = roll, z = twist]`; `Head` = `[x = -nod, y = tilt, z = turn]`.

### R6 (`joints` only)

R6 has one body bone (`Torso`) and no pelvis/chest split, so the shoulder share is applied to `Torso`:

- `joints["Torso"][2] += S` (world shoulder twist, `= hip_share * C - C_lagged`)
- `joints["Torso"][1] += shoulder_world_roll` (`= -roll_ratio * S`)
- `joints["Head"][2] += head_dz` (`= -head_counter * S`) — preserves gaze yaw (`Torso.z + Head.z`)
- Nothing else touched locally: `root`, legs and arms stay as authored. `Left Arm` / `Right Arm` are children of
  `Torso` in the R6 rig (`ben`), so they follow the shoulders through hierarchy inheritance; adding a local arm
  twist here would double-rotate them.
- Clamp: pelvis share has no bone on R6 and is clamped away; the spec's "hips up to 14°" is not visible on R6. Roll
  counter is single-joint (no opposite pelvis roll).

### R15 (`joints` + `r15_joints`)

Hierarchy (`prashna_r15`): `LowerTorso` (root, pelvis, carries legs) → `UpperTorso` (spine/chest, carries arms and
head) → `Head`.

- Writes `r15_joints["LowerTorso"]` and `r15_joints["UpperTorso"]`, modifying **y** (roll) and **z** (twist) only.
- Base values: if the frame already has `r15_joints["LowerTorso"]` / `["UpperTorso"]`, their existing x/y/z are
  used; otherwise base is the renderer's 40/60 split of `joints["Torso"]` (`Lower = 0.4 * Torso`,
  `Upper = 0.6 * Torso`).
- `LowerTorso.y += lower_roll`, `LowerTorso.z += L`
- `UpperTorso.y += upper_roll`, `UpperTorso.z += U` (local to pelvis; renderer accumulates `L + U = S`)
- Head counter: `joints["Head"][2] += head_dz`; if `r15_joints` already has a `"Head"` override, `head_dz` is also
  added there because the renderer applies `r15_joints` last (same convention as `additive_lean` / `surface_normal`).
  If `r15_joints["Head"]` is absent, the semantic `joints["Head"]` still carries the counter.
- `root`, legs and all other R15 bones are left untouched locally. `LeftUpperArm`/`RightUpperArm` are children of
  `UpperTorso`, so arms follow the shoulders through hierarchy inheritance.
- Clamps: only 2 spine bones exist — "shared between hips, spine and chest" is the 2-bone pelvis/chest split, not a
  multi-bone spine chain. If the rig has no `Head` bone the renderer drops the semantic head counter and the residual
  shoulder yaw remains uncorrected (missing DOF, not faked).

## Params (defaults in `PARAMS`)

| Param | Default | Unit | Meaning |
|---|---|---|---|
| `stride_twist_deg` | `28.0` | deg per rad of leg-swing diff | Relative pelvis-vs-chest twist per rad of `Left Leg x - Right Leg x`. At 1 rad diff → 28° total (14° each side at `hip_share=0.5`). |
| `turn_twist_deg` | `10.0` | deg per rad of 30 fps yaw step | Turn drive. 180° in 2 frames (1.57 rad/frame) → ≈15.7°. |
| `punch_twist_deg` | `20.0` | deg per rad of `Torso.z` | Existing torso-twist drive; 32° punch twist → ≈11° counter-rotation. |
| `hip_share` | `0.50` | 0..1 | Fraction of relative twist on pelvis (`LowerTorso`); world shoulders get `1 - hip_share` the other way. Clamped. |
| `roll_ratio` | `0.25` | ratio | Subtle roll counter relative to twist. |
| `lag_frames` | `3.0` | 30 fps frames | Upper-body (chest) phase lag; hips lead shoulders (~0.14 stride on a 21-frame run cycle). |
| `max_twist_deg` | `28.0` | deg | Clamp on total pelvis-vs-chest relative twist `|C|`. |
| `head_counter` | `1.0` | 0..1 | Fraction of shoulder world yaw cancelled by the head (1.0 = 0° residual; spec cap is 7°). Clamped. |

`apply(frames, rig="R6", params=None)` accepts a partial dict; missing/`None` entries use defaults.

## Recommended engine hook (integrator)

- Call once on the baked frame list per actor, before export/render overrides:
  `frames = counter_rotation.apply(frames, rig="R15" if rig.type == "R15" else "R6")`.
- In `bounce/render/blender_render.py` (~lines 827–839) the R15 `Torso` branch currently computes the 40/60 split
  and stride `counter_z` directly on `j`/`lt`. To avoid double-counting and the last-write `r15_joints` override
  clobbering `sprint_lean`/`breath`, fold `LowerTorso`/`UpperTorso` y/z from `st["r15_joints"]` into `ut_e`/`lt_e`
  (or pass solver offsets to that branch) rather than letting the generic `r15_ov` loop at ~889 overwrite x/pitch.
- For R6, frames flow straight through `joints`; no renderer change is needed beyond calling the solver.
- Drive inputs are already in the semantic `joints` (`Left Leg`, `Right Leg`, `Torso`), which `walk.py` and
  `combat.py` produce; `walk.py` turn lag (`turn_body_lag`/`turn_twist_max`) and `blender_render.py` `counter_z`
  overlap in intent — wire one or disable the old `counter_z` to avoid stacking the same twist twice.
- Run `foot_locking` after this pass (spec's "put feet and knees back where they were, lock the standing foot last"
  is not solved here).

## Known limits

- R6 cannot split pelvis/chest or roll between them: only `Torso` (shoulder share) + `Head` gaze counter. The pelvis
  share is clamped to zero on R6.
- R15 spine is two bones (`LowerTorso`/`UpperTorso`); no real per-vertebra distribution, and the renderer's
  procedural `sprint_lean`/`breath` must be merged by the integrator (see hook above).
- Feet/knees are not restored: pelvis twist (`LowerTorso` on R15, `Torso` on R6) rotates the legs through hierarchy,
  so large twists need `foot_locking`/leg compensation afterward; the solver itself never edits legs or feet.
- Arms follow shoulders only through rig hierarchy (children of `Torso`/`UpperTorso`); no clavicle/shoulder
  follow-through or local arm counter is added.
- Turn drive uses centered finite differences on frame times; very jittery or non-monotonic `t` or yaw wrapping more
  than 180° between samples is approximate. First frame of a list has no prior yaw, so a turn starting before frame 0
  is not seen.
- Punch drive is a linear counter to existing `Torso.z`; very large authored twists saturate at `max_twist_deg` and
  can leave total pelvis twist slightly same-sign as chest rather than fully opposite.
- Phase lead is a fixed frame lag, not normalized to each clip's stride period; tune `lag_frames` for clips whose
  stride cycle differs from ~21 frames at 30 fps.
- Additive only: does not re-solve feet/legs, so large `hip_share`/`max_twist_deg` values may shear at the waist
  without foot-locking or leg compensation. Missing `Head` bone on a rig leaves the shoulder residual uncorrected.
