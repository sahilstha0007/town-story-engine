"""Export a baked bounce scene as a standalone .blend for external render farms.

    blender -b --python bounce/render/export_blend.py -- <bake.json> <out.blend>

Builds the scene exactly like blender_render.py (everything up to the render
call), then BAKES the per-frame handler state into keyframes: the handler
(_apply_frame) toggles hide_render for actors/held props/holes/bugs/shot-hides,
swaps face images, and moves hole pits every frame. None of that survives in a
plain .blend, so we step frame by frame, let the handler run, and record:
  - hide_render for every object (frame 1 baseline + on change)
  - hole root location/scale, belly scale, bug pivot rotation/scale
  - face TEX_IMAGE node images (keyframed "image" property)
The handler is then removed and the packed scene saved. Captions are NOT in
the .blend (post.captions burns them onto PNGs afterwards, same as locally);
ship the bake.json alongside the .blend for that step.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
RENDER_PY = os.path.join(HERE, "blender_render.py")

argv = sys.argv[sys.argv.index("--") + 1:]
bake_path, out_blend = os.path.abspath(argv[0]), os.path.abspath(argv[1])

src = open(RENDER_PY).read()
cut = src.index("\nos.makedirs(outdir, exist_ok=True)")
build_src = src[:cut]

sys.argv = [RENDER_PY, "--", bake_path, "/tmp/export_frames",
            "--res", "1080x1920", "--samples", "24", "--quality", "final"]
ns = {"__file__": RENDER_PY, "__name__": "__main__"}
exec(compile(build_src, RENDER_PY, "exec"), ns)

scene = ns["scene"]
frames = ns["frames"]
handler = ns["_apply_frame"]
HOLES = ns.get("HOLES") or {}
BELLY = ns.get("BELLY") or {}
BUGS = ns.get("BUGS") or {}
face_nodes = ns.get("face_nodes") or {}

prev_hide = {}
prev_face = {}
face_ok = True
face_fail_logged = False
nkeys = 0
for f in range(1, len(frames) + 1):
    scene.frame_set(f)  # fires _apply_frame handler
    for ob in bpy.data.objects:
        if f == 1 or prev_hide.get(ob.name) != ob.hide_render:
            ob.keyframe_insert(data_path="hide_render", frame=f)
            nkeys += 1
        prev_hide[ob.name] = ob.hide_render
    for root, _objs in HOLES.values():
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="scale", frame=f)
        nkeys += 2
    for shell in BELLY.values():
        shell.keyframe_insert(data_path="scale", frame=f)
        nkeys += 1
    for bd in BUGS.values():
        for piv, _objs in (bd.get("ant") or []) + (bd.get("wings") or []):
            piv.keyframe_insert(data_path="rotation_euler", frame=f)
            piv.keyframe_insert(data_path="scale", frame=f)
            nkeys += 2
    for name, (node, _orig) in face_nodes.items():
        cur = node.image.name if node.image else None
        if face_ok and (f == 1 or prev_face.get(name) != cur):
            try:
                node.keyframe_insert(data_path="image", frame=f)
                nkeys += 1
            except Exception as e:
                face_ok = False
                if not face_fail_logged:
                    print("FACE_KEYFRAME_UNSUPPORTED", type(e).__name__, e, flush=True)
                    face_fail_logged = True
        prev_face[name] = cur
    if f % 10 == 0 or f == len(frames):
        print(f"EXPORT BAKE {f}/{len(frames)} keys={nkeys} face_ok={face_ok}", flush=True)

bpy.app.handlers.frame_change_pre[:] = [h for h in bpy.app.handlers.frame_change_pre if h is not handler]
scene.frame_set(1)
scene.frame_start, scene.frame_end = 1, len(frames)
scene.render.filepath = "//renders/frame_"
scene.render.use_file_extension = True
scene["bounce_export"] = "built by bounce/render/export_blend.py from %s; frames 1-%d @ %s fps, %dx%d; captions applied in post from bake.json" % (
    os.path.basename(bake_path), len(frames), scene.render.fps,
    scene.render.resolution_x, scene.render.resolution_y)
try:
    bpy.ops.file.pack_all()
    print("PACKED ALL", flush=True)
except Exception as e:
    print("PACK FAILED (non-fatal)", type(e).__name__, e, flush=True)
os.makedirs(os.path.dirname(out_blend), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
print("EXPORT_BLEND_DONE", out_blend, os.path.getsize(out_blend), "face_ok=", face_ok, flush=True)
