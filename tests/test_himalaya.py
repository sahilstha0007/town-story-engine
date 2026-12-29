"""Self-check for bounce/render/setlib/himalaya.py.

    blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))

import bpy
import himalaya

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

objs = himalaya.build()
meshes = [o for o in objs if o.type == "MESH"]
assert objs and len(objs) == len(set(objs)), "build must return distinct objects"
assert len(meshes) == len(objs), "all returned objects must be meshes"
assert len(meshes) >= 3, f"expected layered ranges, got {len(meshes)}"
assert set(bpy.data.objects) == set(objs), "created objects must all be returned"

lo = [1e9, 1e9, 1e9]
hi = [-1e9, -1e9, -1e9]
tris = verts = 0
peak_z, peak_x = -1e9, 0.0
has_dem = False
for ob in meshes:
    me = ob.data
    assert len(me.materials) >= 1 and all(m is not None for m in me.materials), ob.name
    mat = me.materials[0]
    assert mat.use_nodes and len(mat.node_tree.nodes) > 8, f"{mat.name} has no procedural node tree"
    is_dem = ob.name.startswith("him_machhapuchhre")
    if is_dem:  # real DEM: graded satellite + rock texture emission
        has_dem = True
        assert any(n.type == "EMISSION" for n in mat.node_tree.nodes), f"{mat.name} lacks Emission"
        assert any(n.type == "TEX_IMAGE" for n in mat.node_tree.nodes), f"{mat.name} lacks DEM texture"
    else:
        assert any(n.type == "BSDF_PRINCIPLED" for n in mat.node_tree.nodes), f"{mat.name} lacks Principled BSDF"
        assert any(n.type in ("TEX_NOISE", "VALTORGB", "TEX_IMAGE") for n in mat.node_tree.nodes), f"{mat.name} lacks material nodes"
    for p in me.polygons:
        assert 0 <= p.material_index < len(me.materials), (ob.name, p.material_index)
        tris += len(p.vertices) - 2
    verts += len(me.vertices)
    for v in me.vertices:
        w = ob.matrix_world @ v.co
        for k in range(3):
            lo[k] = min(lo[k], w[k])
            hi[k] = max(hi[k], w[k])
        if w.z > peak_z:
            peak_z, peak_x = w.z, w.x

glb = himalaya._find_glb()
if glb:
    assert has_dem, "secad GLB present but build() did not graft the real DEM mesh"
    assert any(o.type == "MESH" and o.name.startswith("him_machhapuchhre") for o in objs), "DEM object missing"
assert verts > 12000, f"vertex count {verts} too low for real 3D relief"
assert tris < (900000 if has_dem else 400000), f"triangle count {tris} too high"
assert hi[0] - lo[0] >= 1200.0, f"x span {hi[0] - lo[0]:.1f} narrower than 1200"
assert hi[2] >= 250.0, f"z top {hi[2]:.1f} too low"
assert lo[1] <= -700.0, f"range not far behind the lake (min y {lo[1]:.1f})"
assert abs(peak_x - (-250.0)) <= 160.0, f"peak x {peak_x:.1f} not near -250"
assert peak_z >= 520.0, f"peak apex {peak_z:.1f} too low to fill the 9:16 frame"
if has_dem:
    assert 700.0 <= peak_z <= 860.0, f"DEM summit z {peak_z:.1f} outside 700-860"
    assert lo[1] >= -2500.0, f"DEM extends too far back (min y {lo[1]:.1f})"

# rebuild in the same file reuses the procedural materials (no .001 duplicates)
n_mats = len(bpy.data.materials)
for ob in list(objs):
    bpy.data.objects.remove(ob, do_unlink=True)
objs2 = himalaya.build()
assert len(objs2) == len(objs), (len(objs2), len(objs))
assert len(bpy.data.materials) == n_mats, "rebuild duplicated materials"
assert not [m.name for m in bpy.data.materials if m.name.startswith("him_") and ".0" in m.name]

# procedural sky world works with no world and with a sets-style camera/lighting mix world
himalaya.build_sky()
assert scene.world is not None and scene.world.use_nodes
himalaya.build_sky()
ws = [n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"]
assert ws and any(n.inputs["Color"].is_linked for n in ws), "sky background has no procedural gradient"
assert all(n.inputs["Color"].is_linked for n in ws if n.inputs["Strength"].default_value > 1.0)

print(f"himalaya self-check OK | meshes {len(meshes)} | verts {verts} | tris {tris} | "
      f"bounds x[{lo[0]:.1f},{hi[0]:.1f}] y[{lo[1]:.1f},{hi[1]:.1f}] z[{lo[2]:.2f},{hi[2]:.2f}] | "
      f"peak ({peak_x:.1f},{peak_z:.1f})")
