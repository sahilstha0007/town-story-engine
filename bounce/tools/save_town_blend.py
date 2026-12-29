"""Build the pokhara_town set and save it as a self-contained .blend (optionally render one still).

    blender -b --factory-startup --python bounce/tools/save_town_blend.py -- --out <blend> [--still <png>]
        [--view hero|pan|jetty] [--pitch <deg>]

--view picks a QA camera preset from the walk route (default hero = route[0]); --pitch overrides its
upward tilt in degrees from horizontal.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import sets  # noqa: E402
import townplan  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def resolve(path):
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(ROOT, path))


out = opt("--out")
if not out:
    sys.exit("error: --out <blend> is required")
out = resolve(out)
still = opt("--still")
still = resolve(still) if still else None
os.makedirs(os.path.dirname(out), exist_ok=True)
if still:
    os.makedirs(os.path.dirname(still), exist_ok=True)

LOOK = sets.apply_tod_style(sets.look_for("pokhara_town", "dusk_real"), tod=None, style="cinematic_real")
sets.EMIT_GAIN = float(LOOK.get("emit_gain", 1.0))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
sets.build("pokhara_town", scene, LOOK)
sets.finish(LOOK)

route = townplan.walk_route()
VIEWS = {"hero": 0, "pan": 2, "jetty": 3}
view = opt("--view", "hero")
if view not in VIEWS:
    sys.exit("error: --view must be one of: " + ", ".join(VIEWS))
key = route[VIEWS[view]]
eye, look = key[1:4], key[4:7]
pitch = opt("--pitch")
if pitch is not None:
    look = (look[0], look[1],
            eye[2] + math.hypot(look[0] - eye[0], look[1] - eye[1]) * math.tan(math.radians(float(pitch))))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.data.angle = math.radians(55)
cam.location = eye
cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()

r = scene.render
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
r.engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), r.engine)
r.resolution_x, r.resolution_y = 1080, 1920
r.resolution_percentage = 100
scene.eevee.taa_render_samples = 8
if os.environ.get("POKHARA_HIMALAYA", "").strip().lower() in ("1", "true", "yes", "on"):
    # 3D-env-only tuning overrides (default photo path stays 1080x1920 @ 8 samples)
    r.resolution_percentage = int(os.environ.get("POKHARA_STILL_SCALE", "100"))
    scene.eevee.taa_render_samples = int(os.environ.get("POKHARA_STILL_SAMPLES", "8"))
r.use_motion_blur = False
r.film_transparent = False
r.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = LOOK.get("view", "Standard")
except Exception:
    scene.view_settings.view_transform = "Standard"
try:
    scene.view_settings.look = LOOK.get("agx_look", "None") if scene.view_settings.view_transform == "AgX" else "None"
except Exception:
    scene.view_settings.look = "None"
scene.view_settings.exposure = (float(LOOK.get("exposure", 0.0))
                                if scene.view_settings.view_transform != "Standard" else 0.0)

bpy.ops.wm.save_as_mainfile(filepath=out)
house_names = {"town_" + n for n in townplan.TEMPLATES} | {"town_hill_a", "town_hill_b"}
house_meshes = {ob.data.name for ob in bpy.data.objects
                if ob.type == "MESH" and ob.data and ob.data.name in house_names}
print(f"saved -> {out} | objects {len(bpy.data.objects)} | house_meshes {len(house_meshes)}")

if still:
    r.filepath = still
    bpy.ops.render.render(write_still=True)
    print(f"still -> {still}")
