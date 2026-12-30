"""Character animation-realism solvers (R6 + R15), one pure-Python module per feature.

Contract (see .claude/skills/character-realism/SKILL.md):
    apply(frames, rig="R6", params=None) -> list[pose frame]

A pose frame is:
    {"t": float seconds,
     "root": [x, y, z, yaw],            # studs, radians; x right, y forward, z up, yaw 0 faces +y
     "joints": {<semantic joint>: [x, y, z] radians},   # Torso, Head, Left Arm, Right Arm, Left Leg, Right Leg
     "r15_joints": {<R15 bone>: [x, y, z] radians}}     # optional, 15-joint rig_meta names

Modules never import bpy and never mutate their input. The renderer hooks (anim.py / moves / blender_render.py)
are wired by the integrator after each module passes its own unit test.
"""
import importlib

FEATURES = {
    "gait-heel-to-toe": ("01", "bounce.core.realism.gait_heel_to_toe", "Heel-to-toe gait roll"),
    "foot-locking": ("02", "bounce.core.realism.foot_locking", "Planted-foot IK locking"),
    "counter-rotation": ("03", "bounce.core.realism.counter_rotation", "Shoulder/hip counter-rotation"),
    "overlapping-action": ("04", "bounce.core.realism.overlapping_action", "Cape/feathers overlapping action"),
    "additive-lean": ("05", "bounce.core.realism.additive_lean", "Additive lean into turns"),
    "stride-warping": ("06", "bounce.core.realism.stride_warping", "Stride warping under speed change"),
    "jump-anticipation": ("07", "bounce.core.realism.jump_anticipation", "Jump anticipation crouch"),
    "jump-hang-time": ("08", "bounce.core.realism.jump_hang_time", "Jump apex hang time"),
    "landing-recovery": ("09", "bounce.core.realism.landing_recovery", "Knee-absorbed landing recovery"),
    "motion-warping": ("10", "bounce.core.realism.motion_warping", "Motion warping to targets/obstacles"),
    "surface-normal": ("11", "bounce.core.realism.surface_normal", "Slope/wall surface-normal alignment"),
    "hand-ik": ("12", "bounce.core.realism.hand_ik", "Analytic hand IK"),
    "inertialization": ("13", "bounce.core.realism.inertialization", "Inertialization pose blending"),
    "kinetic-chain": ("14", "bounce.core.realism.kinetic_chain", "Bottom-up kinetic chain"),
    "active-ragdoll": ("15", "bounce.core.realism.active_ragdoll", "Active ragdoll impact response"),
}


def load(name):
    """Return the module for a feature slug or return None if it is not implemented yet."""
    entry = FEATURES.get(name)
    if not entry:
        raise KeyError("unknown realism feature %r" % (name,))
    try:
        return importlib.import_module(entry[1])
    except ModuleNotFoundError as exc:
        if exc.name == entry[1]:
            return None
        raise


def apply(name, frames, rig="R6", params=None):
    """Run one feature solver over pose frames. Raises LookupError if the module is not written yet."""
    mod = load(name)
    if mod is None:
        raise LookupError("realism feature %r has no module yet" % (name,))
    return mod.apply(frames, rig=rig, params=params)
