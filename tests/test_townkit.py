import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))

import bpy
from townkit import Template

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

mat1 = bpy.data.materials.new("selfcheck_a")
mat2 = bpy.data.materials.new("selfcheck_b")

t = Template("selfcheck")
t.box((0, 0, 0.5), (1, 1, 1), mat1)
t.cone((2, 0, 0), 0.5, 0, 1, mat2, sides=4)

m1 = t.mesh()
m2 = t.mesh()
assert m1 is m2
assert len(m1.materials) == 2
assert len(m1.polygons) == 11, len(m1.polygons)
assert len(m1.vertices) == 13, len(m1.vertices)
used = {p.material_index for p in m1.polygons}
assert used == {0, 1}, used
assert "UVMap" in m1.uv_layers
uvd = m1.uv_layers["UVMap"].data
assert len(uvd) == len(m1.loops)
for poly in m1.polygons:
    uvs = [tuple(uvd[li].uv) for li in poly.loop_indices]
    assert all(math.isfinite(u) and math.isfinite(v) for u, v in uvs)
    area = 0.5 * abs(sum(uvs[i][0] * uvs[(i + 1) % len(uvs)][1] - uvs[(i + 1) % len(uvs)][0] * uvs[i][1]
                         for i in range(len(uvs))))
    assert area > 1e-4, ("zero UV area", uvs)

before = [tuple(v.co) for v in m1.vertices]

a = t.place(1, 2, yaw=90, z=0.5, scale=1.5)
b = t.place(4, 5, yaw=0)
assert a.data is b.data
assert a.location != b.location
assert math.isclose(a.rotation_euler.z, math.radians(90), abs_tol=1e-5)  # float32 storage
assert math.isclose(a.scale.x, 1.5) and math.isclose(a.scale.y, 1.5) and math.isclose(a.scale.z, 1.5)
assert math.isclose(b.scale.x, 1.0)

bx, by, bz = b.location.x, b.location.y, b.location.z
a.location.x += 5
assert (b.location.x, b.location.y, b.location.z) == (bx, by, bz)

after = [tuple(v.co) for v in m1.vertices]
assert before == after, "placement mutated shared mesh"

print("townkit self-check OK")
