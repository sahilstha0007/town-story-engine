"""Self-check for bounce/render/setlib/tal_barahi.py.

    blender -b --factory-startup --python-exit-code 1 --python tests/test_tal_barahi.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render", "setlib"))

import bpy
from sets import mat, emit_mat
import tal_barahi

bpy.ops.wm.read_factory_settings(use_empty=True)

palette = dict(
    stone=mat("t_stone", "#8a847c", 0.9),
    lightstone=mat("t_lightstone", "#b3ab9c", 0.88),
    darkstone=mat("t_darkstone", "#4a4742", 0.9),
    gold=mat("t_gold", "#c99a3a", 0.3, spec=0.8),
    timber=mat("t_timber", "#3d2a1b", 0.8),
    white=mat("t_white", "#d8cfbd", 0.84),
    red=mat("t_red", "#93382d", 0.78),
    win=mat("t_win", "#1b2735", 0.25, spec=0.7),
    winlit=emit_mat("t_winlit", "#ffca7a", 2.0),
    slate=mat("t_slate", "#3f4a56", 0.72),
    leaf=mat("t_leaf", "#27452b", 0.92),
    leaf2=mat("t_leaf2", "#182e1f", 0.92),
    trunk=mat("t_trunk", "#3a2a1c", 0.9),
    moss=mat("t_moss", "#3d5228", 0.95),
    lampglow=emit_mat("t_lamp", "#ffc27a", 3.0),
    flags=[mat("t_fblue", "#345fa8", 0.9), None,
           mat("t_fred", "#a8382e", 0.9), mat("t_fgreen", "#2f7a42", 0.9),
           mat("t_fyellow", "#d39a30", 0.9)],
)
# share the white material so the white flags do not create an extra object
palette["flags"][1] = palette["white"]

calls = []


def add_point(x, y, z, color, energy, radius):
    calls.append((x, y, z, color, energy, radius))
    return None


IX, IY = -40.0, -95.0
objs = tal_barahi.build(IX, IY, palette, add_point=add_point)
meshes = [o for o in objs if o.type == "MESH"]
assert objs and len(objs) == len(set(objs)), "build must return distinct objects"
assert len(meshes) == len(objs), "all returned objects must be meshes when add_point returns None"
assert 10 <= len(meshes) <= 20, f"mesh object count {len(meshes)} outside 10..20"
assert len(meshes) <= 25
assert set(bpy.data.objects) == set(objs), "created objects must all be returned"

lo = [1e9, 1e9, 1e9]
hi = [-1e9, -1e9, -1e9]
tris = verts = 0
for ob in meshes:
    me = ob.data
    assert len(me.materials) >= 1 and all(m is not None for m in me.materials), ob.name
    for p in me.polygons:
        assert 0 <= p.material_index < len(me.materials), (ob.name, p.material_index)
        tris += len(p.vertices) - 2
    verts += len(me.vertices)
    for v in me.vertices:
        w = ob.matrix_world @ v.co
        for k in range(3):
            lo[k] = min(lo[k], w[k])
            hi[k] = max(hi[k], w[k])

assert lo[2] <= -1.2, f"island bottom z {lo[2]:.2f} must reach below water"
assert 12.0 <= hi[2] <= 15.5, f"finial top z {hi[2]:.2f} outside 12..15.5"
assert hi[0] - lo[0] <= 34.0 and hi[1] - lo[1] <= 34.0, f"footprint {hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} too wide"
assert tris < 120000, f"triangle count {tris} too high"
assert abs((lo[0] + hi[0]) / 2 - IX) < 2.0 and abs((lo[1] + hi[1]) / 2 - IY) < 2.0, "not centred on (ix, iy)"
# front (+y) dressing reaches further than the back (-y): stairs/boats on the +y side
assert (hi[1] - IY) > (IY - lo[1]), "entrance should face +y"

assert len(calls) == 3, f"expected 3 point-light calls, got {len(calls)}"
for (_, _, _, color, energy, radius) in calls:
    assert color == "#ffc27a" and 30.0 <= energy <= 60.0 and radius == 0.5, calls

for name in ("tb_stone_worn", "tb_slate_aged", "tb_gold_aged", "tb_moss_worn"):
    assert bpy.data.materials.get(name) is not None, f"missing procedural material {name}"

# rebuilding in the same file must reuse the procedural materials (no .001 duplicates)
n_mats = len(bpy.data.materials)
for ob in list(objs):
    bpy.data.objects.remove(ob, do_unlink=True)
objs2 = tal_barahi.build(IX + 100.0, IY, palette)
assert len(objs2) == len(objs), (len(objs2), len(objs))
assert len(bpy.data.materials) == n_mats, "rebuild duplicated materials"
assert not [m.name for m in bpy.data.materials if m.name.startswith("tb_") and ".0" in m.name]

# an empty palette must fall back to the built-in defaults
for ob in list(objs2):
    bpy.data.objects.remove(ob, do_unlink=True)
objs3 = tal_barahi.build(0.0, 0.0, {})
m3 = [o for o in objs3 if o.type == "MESH"]
assert len(m3) == len(objs3) and 12 <= len(m3) <= 21, f"default-palette mesh count {len(m3)}"
assert all(len(o.data.materials) >= 1 for o in m3)
top = max((o.matrix_world @ v.co).z for o in m3 for v in o.data.vertices)
assert 12.0 <= top <= 15.5, f"default-palette top z {top:.2f}"

print(f"tal_barahi self-check OK | meshes {len(meshes)} | verts {verts} | tris {tris} | "
      f"bounds x[{lo[0]:.1f},{hi[0]:.1f}] y[{lo[1]:.1f},{hi[1]:.1f}] z[{lo[2]:.2f},{hi[2]:.2f}]")
