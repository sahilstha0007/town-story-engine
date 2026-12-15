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
face_ok = True
nkeys = 0


def _pick(socks, name, type_):
    for s in socks:
        if s.name == name and s.type == type_:
            return s
    return None


def bake_faces():
    """Face TEX_IMAGE switching cannot be keyframed directly (property "image"
    is not animatable), so rewire each face material into a chain of MixRGB
    nodes, one per face image after the first, each driven by a Value node
    whose default_value IS keyframed (0 before that face starts, 1 from its
    first frame on). Integer-frame renders then show the baked expression."""
    for name, (node, orig) in list(face_nodes.items()):
        seq = []  # (start_frame, image)
        for i, fr in enumerate(frames):
            st = (fr.get("actors") or {}).get(name) or {}
            fn = st.get("face")
            img = (ns["face_image"](fn) if fn else None) or orig
            if not seq or seq[-1][1] is not img:
                seq.append((i + 1, img))
        if len(seq) <= 1:
            print("FACE_SOLO", name, seq[0][1].name if seq and seq[0][1] else None, flush=True)
            continue
        nt = node.id_data  # a shader node's id_data IS its ShaderNodeTree
        mat = next((m for m in bpy.data.materials if m.node_tree is nt), None)
        color_out = node.outputs.get("Color")
        targets = [l.to_socket for l in nt.links if l.from_node == node and l.from_socket == color_out]
        print("FACE_MIX", name, "mat=", mat.name if mat else nt.name,
              "seq=", [(f, im.name if im else None) for f, im in seq], "targets=", len(targets), flush=True)
        if not targets:
            continue
        base_loc = node.location.copy()
        for l in list(nt.links):
            if l.from_node == node:
                nt.links.remove(l)
        nt.nodes.remove(node)
        texouts = []
        for idx, (_f0, img) in enumerate(seq):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            t.location = (base_loc.x - 320, base_loc.y - idx * 220)
            texouts.append(t.outputs["Color"])
        cur = texouts[0]
        masks = []
        for idx in range(1, len(seq)):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MIX"
            mix.location = (base_loc.x - 160 + idx * 90, base_loc.y - idx * 110)
            a_sock = _pick(mix.inputs, "A", "RGBA")
            b_sock = _pick(mix.inputs, "B", "RGBA")
            f_sock = _pick(mix.inputs, "Factor", "FLOAT")
            print("MIX_SOCKETS", [(s.name, s.type) for s in mix.inputs],
                  [(s.name, s.type) for s in mix.outputs], flush=True)
            val = nt.nodes.new("ShaderNodeValue")
            val.location = (mix.location.x - 220, mix.location.y + 130)
            val.outputs[0].default_value = 0.0
            nt.links.new(cur, a_sock)
            nt.links.new(texouts[idx], b_sock)
            nt.links.new(val.outputs[0], f_sock)
            cur = _pick(mix.outputs, "Result", "RGBA") or mix.outputs[-1]
            masks.append((val, seq[idx][0]))
        for tgt in targets:
            nt.links.new(cur, tgt)
        for val, start in masks:
            for fr_, vx in ((1, 0.0), (start, 1.0)):
                if start == 1 and fr_ == 1:
                    vx = 1.0
                val.outputs[0].default_value = vx
                val.outputs[0].keyframe_insert(data_path="default_value", frame=fr_)
                nkeys += 1
        print("FACE_MIX_DONE", name, flush=True)


try:
    bake_faces()
except Exception:
    import traceback
    traceback.print_exc()
    face_ok = False
    print("FACE_MIX_FAILED", flush=True)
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
    # faces are baked into materials by bake_faces() above; the handler still
    # assigns images onto the (now orphaned) original tex node - harmless.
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
