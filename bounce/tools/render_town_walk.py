"""Render pokhara_town walkthrough frames with one camera following story.eye_look(t).

    blender -b --factory-startup --python-exit-code 1 --python bounce/tools/render_town_walk.py -- \\
        --out <dir> [--fps 24] [--res 1080x1920] [--samples 8] [--engine eevee|cycles] \\
        [--start <frame> --end <frame>] [--times 2,15,25]

Frames are 1-based global numbers -> <out>/0001.png ... ; --times renders stills -> <out>/still_02s.png
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (ROOT, os.path.join(ROOT, "bounce", "render"), os.path.join(ROOT, "bounce", "clips", "pokhara_town")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import sets  # noqa: E402
import story  # noqa: E402
try:
    import lifelib  # noqa: E402
except Exception:
    lifelib = None

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def resolve(path):
    return os.path.normpath(path if os.path.isabs(path) else os.path.join(ROOT, path))


out = opt("--out")
if not out:
    sys.exit("error: --out <dir> is required")
out = resolve(out)
fps = int(opt("--fps", story.FPS))
res = opt("--res", "1080x1920")
samples = int(opt("--samples", 8))
engine = opt("--engine", "eevee")
if engine not in ("eevee", "cycles", "workbench"):
    sys.exit("error: --engine must be eevee, cycles or workbench")
try:
    res_x, res_y = (int(v) for v in res.lower().split("x"))
except ValueError:
    sys.exit("error: --res must be WxH, e.g. 1080x1920")
times = opt("--times")
if times is not None:
    try:
        times = [float(v) for v in times.split(",") if v.strip()]
    except ValueError:
        sys.exit("error: --times must be comma-separated seconds")
    frames = None
else:
    last = int(round(story.DUR * fps)) + 1
    start = max(1, int(opt("--start", 1)))
    end = min(last, int(opt("--end", last)))
    if start > end:
        sys.exit(f"error: empty frame range {start}..{end} (last frame is {last})")
    frames = list(range(start, end + 1))

os.makedirs(out, exist_ok=True)

look_name = opt("--look", "dusk_real")
if look_name not in ("dusk_real", "morning_real", "day_real", "night_real"):
    sys.exit("error: --look must be one of: dusk_real, morning_real, day_real, night_real")
himalaya = opt("--himalaya")
if himalaya is not None:
    if himalaya not in ("photo", "3d"):
        sys.exit("error: --himalaya must be photo or 3d")
    if himalaya == "3d":
        os.environ["POKHARA_HIMALAYA"] = "1"
    else:
        os.environ.pop("POKHARA_HIMALAYA", None)
population = opt("--population")
if population is not None:
    if population not in ("1", "0", "on", "off"):
        sys.exit("error: --population must be 1, 0, on or off")
    if population in ("1", "on"):
        os.environ["POKHARA_POPULATION"] = "1"
    else:
        os.environ.pop("POKHARA_POPULATION", None)

LOOK = sets.apply_tod_style(sets.look_for("pokhara_town", look_name), tod=None, style="cinematic_real")
sets.EMIT_GAIN = float(LOOK.get("emit_gain", 1.0))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
sets.build("pokhara_town", scene, LOOK)
sets.finish(LOOK)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.data.angle = math.radians(55)

r = scene.render
if engine == "cycles":
    try:
        r.engine = "CYCLES"
    except TypeError:
        sys.exit("error: CYCLES engine not available in this Blender build")
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
else:
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if engine == "workbench":
        try:
            r.engine = "BLENDER_WORKBENCH"
        except TypeError:
            sys.exit("error: BLENDER_WORKBENCH engine not available in this Blender build")
        # flat playblast colours: Workbench falls back to material.diffuse_color where there is no image texture
        for m in bpy.data.materials:
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
            if b:
                m.diffuse_color = tuple(b.inputs["Base Color"].default_value)
        sh = scene.display.shading
        sh.light = "STUDIO"
        sh.color_type = "TEXTURE"
        sh.show_shadows = True
        sh.show_cavity = True
    else:
        r.engine = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines), r.engine)
        scene.eevee.taa_render_samples = samples
r.resolution_x, r.resolution_y = res_x, res_y
r.resolution_percentage = 100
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
if engine == "workbench":
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0


def aim(t):
    eye, look = story.eye_look(t)
    cam.location = eye
    cam.data.angle = math.radians(story.lens(t) if hasattr(story, "lens") else 55.0)
    cam.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    if lifelib is not None and lifelib.count():
        lifelib.update(t)


jobs = ([(t, story.still_name(t)) for t in times] if frames is None
        else [((f - 1) / fps, "%04d.png" % f) for f in frames])
t_all = time.time()
for i, (t, name) in enumerate(jobs, 1):
    t0 = time.time()
    aim(t)
    r.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"[{i}/{len(jobs)}] t={t:.2f}s {dt:.1f}s -> {r.filepath}", flush=True)
total = time.time() - t_all
print(f"summary: {len(jobs)} frames ({engine}, {res}, samples {samples}) in {total:.1f}s = {total / max(1, len(jobs)):.2f} s/frame -> {out}",
      flush=True)
