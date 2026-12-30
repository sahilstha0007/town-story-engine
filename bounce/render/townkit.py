import bpy
import math


class Template:
    """A mesh built once and linked as many times as needed (instances share one bpy Mesh datablock)."""

    def __init__(self, name):
        self.name = name
        self._verts = []
        self._faces = []
        self._fidx = []     # material index per face
        self._fuvs = []     # list of per-loop (u, v) tuples per face
        self._mats = []     # materials in first-use order
        self._mesh = None

    def _mat(self, material):
        if material not in self._mats:
            self._mats.append(material)
        return self._mats.index(material)

    @staticmethod
    def _face_box_uvs(pts):
        """World-space cubic/planar UVs (1 UV unit = 1 stud) for any quad/ngon."""
        ax, ay, az = pts[0]
        bx, by, bz = pts[1]
        cx, cy, cz = pts[2]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx = abs(uy * vz - uz * vy)
        ny = abs(uz * vx - ux * vz)
        nz = abs(ux * vy - uy * vx)
        if nz >= nx and nz >= ny:
            return [(p[0], p[1]) for p in pts]
        if ny >= nx:
            return [(p[0], p[2]) for p in pts]
        return [(p[1], p[2]) for p in pts]

    def box(self, center, size, material, yaw=0.0):
        cx, cy, cz = center
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        o = len(self._verts)
        for (x, y, z) in ((-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                          (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)):
            self._verts.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
        mi = self._mat(material)
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            pts = [self._verts[o + i] for i in f]
            self._faces.append(tuple(o + i for i in f))
            self._fidx.append(mi)
            self._fuvs.append(self._face_box_uvs(pts))

    def cone(self, center, r0, r1, h, material, sides=7, rot=0.0):
        """Frustum (r1=0: cone) standing on center (bottom centre)."""
        cx, cy, cz = center
        o = len(self._verts)
        for k in range(sides):
            a = rot + 2 * math.pi * k / sides
            self._verts.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cz))
        mi = self._mat(material)
        if r1 > 1e-4:
            for k in range(sides):
                a = rot + 2 * math.pi * k / sides
                self._verts.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cz + h))
            for k in range(sides):
                k2 = (k + 1) % sides
                f = (o + k, o + k2, o + sides + k2, o + sides + k)
                self._faces.append(f)
                self._fidx.append(mi)
                self._fuvs.append(self._face_box_uvs([self._verts[i] for i in f]))
            top = tuple(o + sides + k for k in range(sides))
            self._faces.append(top)
            self._fidx.append(mi)
            self._fuvs.append(self._face_box_uvs([self._verts[i] for i in top]))
        else:
            self._verts.append((cx, cy, cz + h))
            for k in range(sides):
                f = (o + k, o + (k + 1) % sides, o + sides)
                self._faces.append(f)
                self._fidx.append(mi)
                self._fuvs.append(self._face_box_uvs([self._verts[i] for i in f]))
        bot = tuple(o + k for k in reversed(range(sides)))
        self._faces.append(bot)
        self._fidx.append(mi)
        self._fuvs.append(self._face_box_uvs([self._verts[i] for i in bot]))

    def mesh(self):
        if self._mesh is not None:
            return self._mesh
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self._verts, [], self._faces)
        for m in self._mats:
            me.materials.append(m)
        uvl = me.uv_layers.new(name="UVMap")
        for i, poly in enumerate(me.polygons):
            poly.material_index = self._fidx[i]
            uvs = self._fuvs[i]
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
        me.update()
        self._mesh = me
        return me

    def place(self, x, y, yaw=0.0, z=0.0, scale=1.0, name=None):
        ob = bpy.data.objects.new(name or self.name, self.mesh())
        ob.location = (x, y, z)
        ob.rotation_euler[2] = math.radians(yaw)
        ob.scale = (scale, scale, scale)
        bpy.context.scene.collection.objects.link(ob)
        return ob
