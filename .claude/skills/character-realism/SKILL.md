---
name: character-realism
description: Add realistic character animation behaviours (gait, foot locking, counter-rotation, overlapping action, lean, stride/motion warping, jump phases, surface normal, hand IK, inertialization, kinetic chain, active ragdoll) to R6 and R15 characters. Use when animating or reviewing Town Story character motion, building realism solvers, or wiring them into bounce/core/anim.py, bounce/moves/* or bounce/render/blender_render.py.
---

# Character realism (R6 + R15)

One pure-Python solver per behaviour in `bounce/core/realism/<slug>.py`, one reference sheet per behaviour in
`references/NN_<slug>.md`, one unit test per behaviour in `tests/test_realism_<slug>.py`.
Pending work and ownership: `~/ai_content_creation/notes/characters/R6_R15_REALISM_PENDING_PLAN_2026-12-30.md`.

## Contract

Every module exposes:

```python
NAME = "<slug>"
TITLE = "<short title>"
RIGS = ("R6", "R15")          # subset if a rig cannot express it; document the clamp
PARAMS = { ... }               # default tunables

def apply(frames, rig="R6", params=None):
    """Return a new list of pose frames; never mutate inputs; deterministic; stdlib only."""
```

Pose frame (same numbers the engine bakes in `bounce/core/anim.py::Scene.bake`):

```python
{
  "t": float,                          # seconds
  "root": [x, y, z, yaw],              # studs, radians; x right, y forward, z up; yaw 0 faces +y
  "joints": {                          # radians, importer euler order (JOINT_ORDER per part)
      "Torso": [x, y, z],              # x=-pitch, y=roll, z=twist
      "Head": [x, y, z],
      "Left Arm": [swing, raise, -twist], "Right Arm": [swing, -raise, twist],
      "Left Leg": [swing, raise, -twist], "Right Leg": [swing, -raise, twist],
  },
  "r15_joints": {                      # optional, R15 15-joint names from rig_meta.joints
      "LowerTorso": [...], "UpperTorso": [...], "Head": [...],
      "LeftUpperArm": [...], "LeftLowerArm": [...], "LeftHand": [...],
      "RightUpperArm": [...], "RightLowerArm": [...], "RightHand": [...],
      "LeftUpperLeg": [...], "LeftLowerLeg": [...], "LeftFoot": [...],
      "RightUpperLeg": [...], "RightLowerLeg": [...], "RightFoot": [...],
  },
}
```

R6 frames use `joints` only. R15 frames use `joints` + `r15_joints`; the renderer maps the six semantic joints to
`UpperTorso/UpperArm/UpperLeg` via `blender/rbx_import.py::R6_TO_R15` and fills elbows/knees/feet procedurally in
`bounce/render/blender_render.py` (~lines 819–900). A solver that needs a bone that does not exist on R6 must clamp
sensibly (e.g. hand IK drops to arm aim on R6) and say so in its reference sheet.

## Rules

- Pure Python stdlib (`math`, no numpy, no bpy) so tests run outside Blender in milliseconds.
- Deterministic: no random, no clock, no global state between `apply` calls.
- Empty / 1-frame input returns an equal-shape result; missing joints default to `[0, 0, 0]`; never raise on them.
- `apply` returns new frame dicts/lists (copy before editing).
- Unsupported rigs: return an unmodified copy and document the clamp.
- No new engine wiring from feature agents: the integrator wires modules into `bounce/core/anim.py`,
  `bounce/moves/*.py` and `bounce/render/blender_render.py`.
- Unit test must cover both R6 and R15 where claimed, plus the failure/edge case named in the reference sheet.
  Run from repo root: `python3 -m unittest tests.test_realism_<slug>`.

## Existing engine hooks to read first

- `bounce/core/anim.py` — `Actor` channels, springs, per-group `lag`, `layer(fn)` additive layers, `Scene.bake`.
- `bounce/moves/walk.py` — planted-feet layer, distance-driven step phase, gaits (`walk carry stagger scurry run`),
  turn lag/counter-twist, stop weight-forward.
- `bounce/render/blender_render.py` (~753–900) — R15 action sampling, torso 40/60 split, sprint lean, knee/elbow/ankle
  procedural bends, R15 `joints` application.
- `bounce/moves/jump.py`, `bounce/moves/basic.py`, `bounce/moves/combat.py`, `bounce/moves/fall.py` — existing
  anticipation / apex / landing and hit timing heuristics.
- `tools/r15_rig.py`, `tools/r15_build.py`, `assets/avatars_r15/<name>/rig_meta.json` — R15 15-joint names/heights.
- `assets/anims/r15.json`, `assets/r15_actions.blend`, `tools/retarget_action.py` — R15 action strips.

## Feature map

| # | Slug | Reference |
|---|---|---|
| 01 | gait-heel-to-toe | `references/01_gait-heel-to-toe.md` |
| 02 | foot-locking | `references/02_foot-locking.md` |
| 03 | counter-rotation | `references/03_counter-rotation.md` |
| 04 | overlapping-action | `references/04_overlapping-action.md` |
| 05 | additive-lean | `references/05_additive-lean.md` |
| 06 | stride-warping | `references/06_stride-warping.md` |
| 07 | jump-anticipation | `references/07_jump-anticipation.md` |
| 08 | jump-hang-time | `references/08_jump-hang-time.md` |
| 09 | landing-recovery | `references/09_landing-recovery.md` |
| 10 | motion-warping | `references/10_motion-warping.md` |
| 11 | surface-normal | `references/11_surface-normal.md` |
| 12 | hand-ik | `references/12_hand-ik.md` |
| 13 | inertialization | `references/13_inertialization.md` |
| 14 | kinetic-chain | `references/14_kinetic-chain.md` |
| 15 | active-ragdoll | `references/15_active-ragdoll.md` |

Status is tracked in the pending plan; do not mark a feature integrated until its module is called from the engine
and a Blender check has been run.
