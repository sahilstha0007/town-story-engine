"""Self-check for bounce/render/setlib/himalaya.py.

    blender -b --factory-startup --python-exit-code 1 --python tests/test_himalaya.py
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))

import bpy
from mathutils import Vector
import himalaya

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

objs = himalaya.build()
meshes = [o for o in objs if o.type == "MESH"]
assert objs and len(objs) == len(set(objs)), "build must return distinct objects"
assert len(meshes) == len(objs), "all returned objects must be meshes"
assert len(meshes) >= 2, f"expected DEM + far skyline layers, got {len(meshes)}"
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
assert hi[1] <= 0.0, f"skyline pokes behind the north town hill (max y {hi[1]:.1f})"
assert peak_z >= 520.0, f"peak apex {peak_z:.1f} too low to fill the 9:16 frame"
if has_dem:
    # far telephoto placement: summit ~4.2 km out, ~1.3 km high; ~17 deg above the hero eye
    assert abs(peak_x - (-1350.0)) <= 120.0, f"peak x {peak_x:.1f} not near -1350"
    assert 1180.0 <= peak_z <= 1450.0, f"DEM summit z {peak_z:.1f} outside 1180-1450"
    assert lo[1] >= -6200.0, f"DEM extends too far back (min y {lo[1]:.1f})"
else:
    assert abs(peak_x - (-250.0)) <= 160.0, f"fallback peak x {peak_x:.1f} not near -250"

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

# sky presets + palette override (default dusk must stay the default)
for _tod in ("day", "morning", "night"):
    himalaya.build_sky(tod=_tod)
    _bgs = [n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND"]
    assert _bgs and any(n.inputs["Color"].is_linked for n in _bgs), f"sky preset {_tod} has no linked background"
himalaya.build_sky(palette={"warm_col": "#ffbe86"})
assert any(n.inputs["Color"].is_linked for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
try:
    himalaya.build_sky(tod="not_a_tod")
    raise AssertionError("build_sky must reject unknown tod")
except ValueError:
    pass
himalaya.build_sky()  # restore default dusk

# reusable placement API: origin/scale/yaw transform the whole assembly, defaults are identity
for _ob in list(objs2):
    bpy.data.objects.remove(_ob, do_unlink=True)
_objs3 = himalaya.build(origin=(100.0, 0.0, 0.0), scale=1.0, yaw=90.0)
assert len(_objs3) == len(objs2) and all(o.type == "MESH" for o in _objs3)
bpy.context.view_layer.update()
_pts = [o.matrix_world @ Vector(c) for o in _objs3 for c in o.bound_box]
_xlo, _xhi = min(p.x for p in _pts), max(p.x for p in _pts)
_ylo, _yhi = min(p.y for p in _pts), max(p.y for p in _pts)
# yaw 90: x' = 100 - y -> [100 - hi_y, 100 - lo_y]; y' = x
assert abs(_xlo - (100.0 - hi[1])) <= 12.0 and abs(_xhi - (100.0 - lo[1])) <= 12.0, (_xlo, _xhi, lo[1], hi[1])
assert abs(_ylo - lo[0]) <= 12.0 and abs(_yhi - hi[0]) <= 12.0, (_ylo, _yhi, lo[0], hi[0])
try:
    himalaya.build(scale=0.0)
    raise AssertionError("build must reject scale <= 0")
except ValueError:
    pass

# relief smoothing guardrail: must trim small spikes without flattening crests/ramps
_N = 24
_ii, _jj = np.meshgrid(np.arange(_N), np.arange(_N))
_z = (np.sin(_ii / 3.0) * 4.0 + np.cos(_jj / 4.0) * 3.0 + 0.8 * np.sin(_ii * 1.7 + _jj * 0.9)).ravel()
_spike = (_N // 2) * _N + (_N // 2)
_z[_spike] += 18.0
_tris = []
for _j in range(_N - 1):
    for _i in range(_N - 1):
        _a = _j * _N + _i
        _tris += [(_a, _a + 1, _a + _N + 1), (_a, _a + _N + 1, _a + _N)]
_z1 = himalaya._smooth_dem_spikes(_z.copy(), np.array(_tris, dtype=np.int32))
_delta = np.abs(_z1 - _z)
assert _delta.max() <= 1.2, f"smoothing changed relief by {_delta.max():.2f} (>1.2): crests flattened"
assert _delta[_spike] < 2.0, f"smoothing trimmed spike by {_delta[_spike]:.2f} (>=2.0)"

# strict asset guard: POKHARA_ASSETS_STRICT=1 searches only POKHARA_ASSETS and fails loudly
_oa, _os = os.environ.get("POKHARA_ASSETS"), os.environ.get("POKHARA_ASSETS_STRICT")
try:
    os.environ["POKHARA_ASSETS"] = "/tmp/pokhara_no_such_assets_dir"
    os.environ["POKHARA_ASSETS_STRICT"] = "1"
    try:
        himalaya._find_glb()
        raise AssertionError("strict asset lookup must raise RuntimeError when the GLB is missing")
    except RuntimeError:
        pass
finally:
    for _k, _v in (("POKHARA_ASSETS", _oa), ("POKHARA_ASSETS_STRICT", _os)):
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v
_loose = himalaya._find_glb()
assert _loose is None or _loose.lower().endswith(".glb"), "non-strict lookup must fall back gracefully"

print(f"himalaya self-check OK | meshes {len(meshes)} | verts {verts} | tris {tris} | "
      f"bounds x[{lo[0]:.1f},{hi[0]:.1f}] y[{lo[1]:.1f},{hi[1]:.1f}] z[{lo[2]:.2f},{hi[2]:.2f}] | "
      f"peak ({peak_x:.1f},{peak_z:.1f})")
