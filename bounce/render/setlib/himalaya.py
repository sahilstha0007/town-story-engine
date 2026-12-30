"""himalaya: realistic 3D Machhapuchhre massif + foothills + dusk sky (pokhara_town far layer).

Real-DEM path (default when the secad GLB is available): the CMPLab Machhapuchhre DEM mesh
(machapuchare-secad.glb, CC-BY 4.0) is grafted with the pokhara-blender plan.py recipe - recentred on
the summit, Y flipped, footprint scaled, z-exaggerated x1.5, fork saddle, tile-edge skirt fade into a
procedural foothill apron (`_apron_z`, from the reference `_apron_z2`) and the satellite texture graded
to a camera-only emission (HSV 0.62 + warm multiply, low-sun alpenglow, aerial haze). Missing GLB ->
the previous procedural ridge-strip massif is kept as fallback.

    import himalaya
    objs = himalaya.build()       # adds meshes to the current scene, returns objects
    himalaya.build_sky()          # rewrites the camera-ray background of scene.world
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

from sets import hexcol  # noqa: E402


# ------------------------------------------------------------------ deterministic noise


def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return n / 4294967295.0


def _vnoise(x, y, seed):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = _hash(ix, iy, seed)
    b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed)
    d = _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def _ridged(x, y, seed, octaves=4):
    s, amp, f, tot = 0.0, 0.5, 1.0, 0.0
    for i in range(octaves):
        n = _vnoise(x * f, y * f, seed + i * 31)
        r = 1.0 - abs(2.0 * n - 1.0)
        s += amp * r * r
        tot += amp
        amp *= 0.5
        f *= 2.07
    return s / tot


def _interp(x, pts):
    """Piecewise-linear crest profile through sorted (x, height) control points."""
    if x <= pts[0][0]:
        return pts[0][1]
    if x >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, h0 = pts[i]
        x1, h1 = pts[i + 1]
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return h0 + (h1 - h0) * t
    return pts[-1][1]


def _xs_grid(segs):
    xs = []
    for a, b, step in segs:
        n = max(1, int(round((b - a) / step)))
        part = [a + (b - a) * i / n for i in range(n + 1)]
        if xs and abs(part[0] - xs[-1]) < 1e-6:
            part = part[1:]
        xs.extend(part)
    return xs


# ------------------------------------------------------------------ geometry layers
# Crest control points (world x, crest height H). Screen-left is +x from the walk route.

_MAIN_PTS = [
    (-1560, 250), (-1340, 290), (-1140, 322), (-980, 350), (-860, 378), (-760, 392),
    (-680, 388), (-600, 394), (-540, 402), (-500, 440), (-470, 470), (-435, 512),
    (-395, 550), (-355, 585), (-325, 612), (-295, 636), (-272, 652), (-250, 656),
    (-228, 622), (-205, 592), (-175, 552), (-140, 512), (-95, 468), (-30, 410),
    (40, 372), (120, 345), (215, 318), (330, 288), (470, 262), (640, 240),
    (820, 214), (980, 186),
]
_MID_PTS = [
    (-1560, 72), (-1300, 87), (-1080, 100), (-900, 115), (-760, 131), (-640, 115),
    (-520, 134), (-420, 122), (-300, 139), (-190, 117), (-80, 129), (40, 111),
    (160, 123), (290, 108), (430, 117), (580, 92), (760, 78), (980, 66),
]
_FOOT_PTS = [
    (-1560, 44), (-1300, 54), (-1080, 64), (-860, 74), (-660, 62), (-480, 78),
    (-300, 64), (-120, 72), (80, 58), (260, 70), (470, 56), (700, 50), (980, 40),
]
_SHOULDER_PTS = [
    (-1560, 145), (-1300, 175), (-1080, 200), (-900, 226), (-720, 250), (-590, 226),
    (-470, 246), (-350, 214), (-240, 232), (-130, 240), (-20, 206), (90, 218),
    (210, 190), (350, 200), (500, 168), (680, 150), (860, 128), (980, 112),
]
# Far Annapurna skyline: peaks behind the main massif, tallest to the screen-right of Machhapuchhre
_RANGE_PTS = [
    (-1560, 330), (-1380, 372), (-1250, 420), (-1120, 392), (-1000, 452), (-890, 412),
    (-780, 462), (-670, 402), (-560, 442), (-470, 372), (-380, 412), (-260, 352),
    (-110, 310), (0, 336), (150, 298), (300, 326), (460, 296), (640, 316),
    (820, 286), (980, 256),
]


def _row_xs(segs, y, front_y, back_y):
    """Column xs, nudged along y only for the crest row (keeps the grid rectangular)."""
    return segs


def _ridge_layer(name, xs, ys, crest_y, pts, matl, seed, noise_amp, crest_freq=0.02,
                 wobble=28.0, front_half=None, back_half=None, sharp=1.22, taper=1.06, crag=0.0, x_taper=0.0):
    nx, ny = len(xs), len(ys)
    y0, y1 = ys[0], ys[-1]
    verts = []
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            # crest drifts a little in depth along x (real ridge meander, gives parallax)
            yc = crest_y + wobble * (0.62 * math.sin(x * 0.0019 + seed * 0.7)
                                     + 0.38 * math.sin(x * 0.0047 + seed * 1.3))
            wf = (yc - y0) if front_half is None else front_half
            wb = (y1 - yc) if back_half is None else back_half
            if y >= yc:
                s = (y - yc) / max(1.0, wf)
            else:
                s = (y - yc) / max(1.0, wb)
            u = min(1.0, abs(s))
            prof = max(0.0, 1.0 - u ** sharp) ** taper
            base = _interp(x, pts)
            # ridged silhouette detail (low-freq shoulders + medium crags)
            n1 = _ridged(x * crest_freq * 0.5, y * 0.004 + 7.3, seed, 3)
            n2 = _ridged(x * crest_freq * 1.35 + 11.1, y * 0.011, seed + 5, 2)
            h = base * (1.0 + noise_amp * (1.40 * (n1 - 0.44) + 0.38 * (n2 - 0.44)))
            if crag:
                # medium-scale buttresses/crags break straight cone facets into a jagged alpine face
                h *= 1.0 + crag * (_ridged(x * 0.012 + 3.7, y * 0.014 + 1.3, seed + 23, 3) - 0.30)
            # spurs/gullies carved down the faces, warped so they branch instead of running straight
            env = prof ** 0.72
            sx = x + 52.0 * math.sin(y * 0.010 + seed * 0.9) + 24.0 * math.sin(y * 0.024 + x * 0.005)
            spur = _ridged(sx * 0.0085, y * 0.016, seed + 11, 4)
            gx = x + 16.0 * math.sin(y * 0.020 + seed * 0.3)
            gully = _ridged(gx * 0.026, y * 0.050, seed + 17, 3)
            z = h * prof * (1.0 + 0.36 * env * (spur - 0.46) + 0.13 * env * (gully - 0.46))
            if x_taper:
                e = max(0.0, min(1.0, min(x - xs[0], xs[-1] - x) / x_taper))
                e = e * e * (3.0 - 2.0 * e)
                z = z * e - 8.0 * (1.0 - e)
            if j == 0 or j == ny - 1:
                z = -8.0
            verts.append((x, y, max(-8.0, z)))
    faces = []
    for j in range(ny - 1):
        a0 = j * nx
        b0 = (j + 1) * nx
        for i in range(nx - 1):
            faces.append((a0 + i, a0 + i + 1, b0 + i + 1, b0 + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me.materials.append(matl)
    ob = bpy.data.objects.new(name, me)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, attr, False)
        except Exception:
            pass
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ node helpers


class _NT:
    def __init__(self, tree):
        self.t = tree
        self.L = tree.links.new

    def node(self, typ, **kw):
        n = self.t.nodes.new(typ)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def val(self, sock, x):
        if hasattr(x, "is_linked"):
            self.L(x, sock)
        else:
            if isinstance(x, (int, float)):
                sock.default_value = x
            elif isinstance(x, tuple) and len(x) == 4 and len(sock.default_value) == 3:
                sock.default_value = x[:3]
            else:
                sock.default_value = x

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.val(n.inputs[0], a)
        if b is not None:
            self.val(n.inputs[1], b)
        if c is not None:
            self.val(n.inputs[2], c)
        return n.outputs[0]

    def maprange(self, v, fmin, fmax, tmin, tmax, smooth=True):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR", clamp=True)
        self.val(n.inputs["Value"], v)
        self.val(n.inputs["From Min"], fmin)
        self.val(n.inputs["From Max"], fmax)
        self.val(n.inputs["To Min"], tmin)
        self.val(n.inputs["To Max"], tmax)
        return n.outputs["Result"]

    def mixc(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.val(n.inputs[0], fac)
        self.val(n.inputs[6], a)
        self.val(n.inputs[7], b)
        return n.outputs[2]

    def noise(self, vec, scale=1.0, detail=5.0, rough=0.6):
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        self.val(n.inputs["Vector"], vec)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs["Fac"]

    def streak(self, pos, sx, sy, sz, detail=5.0, rough=0.62):
        mp = self.node("ShaderNodeMapping", vector_type="POINT")
        self.val(mp.inputs["Vector"], pos)
        mp.inputs["Scale"].default_value = (sx, sy, sz)
        return mp.outputs["Vector"], self.noise(mp.outputs["Vector"], 1.0, detail, rough)

    def ramp(self, fac, stops):
        r = self.node("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        while len(els) < len(stops):
            els.new(0.5)
        for e, (p, c) in zip(els, stops):
            e.position = p
            e.color = hexcol(c) if isinstance(c, str) else c
        self.val(r.inputs[0], fac)
        return r.outputs["Color"]


_WEST_SUN = (-0.85, -0.15, 0.24)  # low sun from frame-right (west, over the lake) -> warm right-hand faces


def _norm3(v):
    l = math.sqrt(sum(c * c for c in v))
    return tuple(c / l for c in v)


def _geo_inputs(nt):
    geo = nt.node("ShaderNodeNewGeometry")
    sp = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Position"], sp.inputs[0])
    sn = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Normal"], sn.inputs[0])
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.L(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = _norm3(_WEST_SUN)
    return geo, sp, sn, dot.outputs["Value"]


def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, False
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    m["no_haze"] = True
    return m, True


def _finish_principled(nt, out, col, emission, base_mul=0.35):
    b = nt.node("ShaderNodeBsdfPrincipled")
    if base_mul != 1.0:
        mul = nt.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        mul.inputs[0].default_value = 1.0
        nt.L(col, mul.inputs[6])
        mul.inputs[7].default_value = (base_mul, base_mul, base_mul, 1.0)
        bc = mul.outputs[2]
    else:
        bc = col
    nt.val(b.inputs["Base Color"], bc)
    b.inputs["Roughness"].default_value = 0.95
    for k in ("Specular IOR Level", "Specular"):
        try:
            b.inputs[k].default_value = 0.0
        except KeyError:
            pass
    nt.val(b.inputs["Emission Color"], col)
    b.inputs["Emission Strength"].default_value = emission
    nt.L(b.outputs[0], out.inputs["Surface"])
    return b


def _warped_uv(nt, vec, sx, sy, angle=0.30, wfreq=0.022, wamp=0.35):
    """Tilted planar (X,Z) UV from a position vector, bent by low-frequency noise.

    The tilt follows real Himalaya strata and the warp bends them, so rock023's horizontal
    bedding never reads as repeating bricks on the 1500 m face."""
    sep = nt.node("ShaderNodeSeparateXYZ")
    nt.L(vec, sep.inputs[0])
    ca, sa = math.cos(angle), math.sin(angle)
    u = nt.math("ADD", nt.math("MULTIPLY", sep.outputs["X"], sx * ca),
                nt.math("MULTIPLY", sep.outputs["Z"], sy * sa))
    v = nt.math("ADD", nt.math("MULTIPLY", sep.outputs["X"], -sx * sa),
                nt.math("MULTIPLY", sep.outputs["Z"], sy * ca))
    mp = nt.node("ShaderNodeMapping", vector_type="POINT")
    nt.L(vec, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (wfreq, wfreq, wfreq * 1.5)
    wn = nt.node("ShaderNodeTexNoise", noise_dimensions="3D")
    nt.L(mp.outputs[0], wn.inputs["Vector"])
    wn.inputs["Scale"].default_value = 1.0
    wn.inputs["Detail"].default_value = 3.0
    wn.inputs["Roughness"].default_value = 0.55
    wsub = nt.node("ShaderNodeVectorMath", operation="SUBTRACT")
    nt.L(wn.outputs["Color"], wsub.inputs[0])
    wsub.inputs[1].default_value = (0.5, 0.5, 0.5)
    wsc = nt.node("ShaderNodeVectorMath", operation="SCALE")
    nt.L(wsub.outputs[0], wsc.inputs[0])
    wsc.inputs[3].default_value = wamp
    wsep = nt.node("ShaderNodeSeparateXYZ")
    nt.L(wsc.outputs[0], wsep.inputs[0])
    comb = nt.node("ShaderNodeCombineXYZ")
    nt.L(nt.math("ADD", u, wsep.outputs["X"]), comb.inputs["X"])
    nt.L(nt.math("ADD", v, wsep.outputs["Y"]), comb.inputs["Y"])
    return comb.outputs[0]


def _materials():
    """Build (or reuse) the procedural layer materials. Returns dict."""
    out = {}

    # ---- main snow/rock massif
    m, fresh = _new_mat("him_snow")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, _lam_west = _geo_inputs(nt)
        pos, nx_z, nx_up = geo.outputs["Position"], sp.outputs["X"], sn.outputs["Z"]
        alt = sp.outputs["Z"]
        alt01 = nt.maprange(alt, 40.0, 430.0, 0.0, 1.0)
        n_big = nt.noise(pos, 0.011, 5.0, 0.62)
        _, n_streak = nt.streak(pos, 0.085, 0.010, 0.006, 5.0, 0.66)
        n_fine = nt.noise(pos, 0.065, 4.0, 0.65)
        # camera-left dusk sun (same vector as the DEM): lights the face we see, gullies fall blue-violet
        dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        nt.L(geo.outputs["Normal"], dot.inputs[0])
        dot.inputs[1].default_value = _norm3((-0.50, 0.72, 0.38))
        lam = dot.outputs["Value"]
        rtex_img = _hm_tex("rock023_alb_ht")
        rtex = rtex_h = None
        if rtex_img is not None:
            rtnode = nt.node("ShaderNodeTexImage")
            rtnode.image = rtex_img
            rtnode.extension = "REPEAT"
            nt.L(_warped_uv(nt, pos, 0.020, 0.016, wfreq=0.012, wamp=0.25), rtnode.inputs["Vector"])
            rbw = nt.node("ShaderNodeRGBToBW")
            nt.L(rtnode.outputs["Color"], rbw.inputs["Color"])
            rtex, rtex_h = rbw.outputs["Val"], rtnode.outputs["Alpha"]
        gentle = nt.maprange(nx_up, 0.05, 0.55, 0.0, 1.0)
        # distant Annapurna peaks are snow-dominant: altitude carries the snow, crags/rock break it into bands
        sm = nt.math("ADD", nt.math("MULTIPLY", gentle, 0.20), nt.math("MULTIPLY", alt01, 0.62))
        sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", n_streak, 0.5), 1.05))
        if rtex is not None:
            sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", rtex, 0.55), 0.85))
            sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", rtex_h, 0.46), 0.65))
        sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", n_big, 0.5), 0.34))
        sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", n_fine, 0.5), 0.30))
        sm = nt.math("SUBTRACT", sm, 0.36)
        snow = nt.maprange(sm, 0.34, 0.50, 0.0, 1.0)
        snow = nt.math("MULTIPLY", snow, nt.maprange(alt, 28.0, 120.0, 0.0, 1.0))
        # rock: dark cool shadow to warmer slate, lit strata turn amber; rtex adds crag grain from rock023
        rn = nt.math("ADD", nt.math("MULTIPLY", n_big, 0.40), nt.math("MULTIPLY", n_fine, 0.45))
        if rtex is not None:
            rn = nt.math("ADD", rn, nt.math("MULTIPLY", nt.math("SUBTRACT", rtex, 0.55), 0.75))
        rock = nt.mixc(nt.maprange(rn, 0.30, 0.72, 0.0, 1.0), hexcol("#1c2038"), hexcol("#46425c"))
        rock = nt.mixc(nt.math("MULTIPLY", alt01, 0.16), rock, hexcol("#4f4358"))
        lam01 = nt.maprange(lam, -0.15, 0.60, 0.0, 1.0)
        rock = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", lam01, alt01), 0.34),
                       rock, hexcol("#8a5c48"))
        # snow: blue-violet shadow -> warm cream alpenglow on sun-facing/high faces
        sg = nt.math("MULTIPLY", nt.math("POWER", lam01, 1.15),
                     nt.math("ADD", 0.22, nt.math("MULTIPLY", alt01, 0.78)))
        sg = nt.math("MINIMUM", nt.math("ADD", sg, 0.06), 1.0)
        snow_col = nt.mixc(sg, hexcol("#868fc0"), hexcol("#fff1dd"))
        # fine streak + grain variation on snow (blue-violet gullies, crusty crag detail, amber tint up high)
        snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_streak, 0.56, 0.30, 0.0, 1.0), 0.58),
                           snow_col, hexcol("#6f79ad"))
        snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_fine, 0.42, 0.72, 0.0, 1.0), 0.24),
                           snow_col, hexcol("#a3add2"))
        if rtex_h is not None:
            snow_col = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", nt.maprange(rtex_h, 0.45, 0.72, 0.0, 1.0), lam01), 0.30),
                               snow_col, hexcol("#f6d6b4"))
            snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(rtex_h, 0.46, 0.22, 0.0, 1.0), 0.34),
                               snow_col, hexcol("#8790bd"))
        base = nt.mixc(snow, rock, snow_col)
        haze = nt.maprange(alt, 0.0, 420.0, 0.42, 0.03)
        base = nt.mixc(haze, base, hexcol("#8e7f95"))
        _finish_principled(nt, out_n, base, 0.78)
    out["snow"] = m

    # ---- lower snow/rock shoulder range
    m, fresh = _new_mat("him_shoulder")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, lam = _geo_inputs(nt)
        pos, alt, up = geo.outputs["Position"], sp.outputs["Z"], sn.outputs["Z"]
        alt01 = nt.maprange(alt, 60.0, 240.0, 0.0, 1.0)
        n_big = nt.noise(pos, 0.020, 5.0, 0.62)
        _, n_streak = nt.streak(pos, 0.090, 0.016, 0.010, 4.0, 0.64)
        gentle = nt.maprange(up, 0.26, 0.62, 0.0, 1.0)
        sm = nt.math("ADD", nt.math("MULTIPLY", gentle, 0.55), nt.math("MULTIPLY", alt01, 0.50))
        sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", n_streak, 0.5), 0.80))
        sm = nt.math("SUBTRACT", sm, 0.26)
        snow = nt.maprange(sm, 0.30, 0.46, 0.0, 1.0)
        rock = nt.mixc(nt.maprange(n_big, 0.32, 0.68, 0.0, 1.0), hexcol("#20253d"), hexcol("#403e56"))
        lam01 = nt.maprange(lam, -0.15, 0.60, 0.0, 1.0)
        rock = nt.mixc(nt.math("MULTIPLY", lam01, 0.42), rock, hexcol("#77564f"))
        snow_col = nt.mixc(nt.math("MULTIPLY", lam01, 0.85), hexcol("#8894c0"), hexcol("#f6dfc8"))
        base = nt.mixc(snow, rock, snow_col)
        base = nt.mixc(nt.maprange(alt, 0.0, 300.0, 0.34, 0.03), base, hexcol("#897c96"))
        _finish_principled(nt, out_n, base, 0.66)
    out["shoulder"] = m

    # ---- warm brown/plum middle ridges
    m, fresh = _new_mat("him_mid")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, lam = _geo_inputs(nt)
        pos, alt = geo.outputs["Position"], sp.outputs["Z"]
        alt01 = nt.maprange(alt, 20.0, 150.0, 0.0, 1.0)
        n_big = nt.noise(pos, 0.030, 5.0, 0.65)
        _, n_streak = nt.streak(pos, 0.09, 0.03, 0.02, 4.0, 0.62)
        lam01 = nt.maprange(lam, -0.18, 0.62, 0.0, 1.0)
        base = nt.mixc(nt.maprange(n_big, 0.30, 0.70, 0.0, 1.0), hexcol("#363754"), hexcol("#5f4b63"))
        base = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", lam01, alt01), 0.50), base, hexcol("#8e6052"))
        base = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_streak, 0.5, 0.25, 0.0, 1.0), 0.50),
                       base, hexcol("#463f62"))
        base = nt.mixc(nt.maprange(alt, 0.0, 150.0, 0.26, 0.03), base, hexcol("#8a7b96"))
        _finish_principled(nt, out_n, base, 0.56)
    out["mid"] = m

    # ---- dark forested foothill ridges at the lake
    m, fresh = _new_mat("him_foothill")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, lam = _geo_inputs(nt)
        pos, alt = geo.outputs["Position"], sp.outputs["Z"]
        alt01 = nt.maprange(alt, 5.0, 80.0, 0.0, 1.0)
        n_big = nt.noise(pos, 0.060, 5.0, 0.68)
        n_fine = nt.noise(pos, 0.25, 3.0, 0.70)
        lam01 = nt.maprange(lam, -0.18, 0.62, 0.0, 1.0)
        base = nt.mixc(nt.maprange(n_big, 0.34, 0.68, 0.0, 1.0), hexcol("#24314a"), hexcol("#3a3748"))
        base = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_fine, 0.45, 0.72, 0.0, 1.0), 0.62),
                       base, hexcol("#1d3830"))
        base = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", lam01, alt01), 0.42), base, hexcol("#5a493e"))
        base = nt.mixc(nt.maprange(alt, 0.0, 90.0, 0.20, 0.04), base, hexcol("#40425e"))
        _finish_principled(nt, out_n, base, 0.52, base_mul=0.45)
    out["foothill"] = m

    # ---- far Annapurna skyline: cool hazy blue-lavender snow/rock, low contrast (sits far back)
    m, fresh = _new_mat("him_range_far")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, lam = _geo_inputs(nt)
        pos, alt = geo.outputs["Position"], sp.outputs["Z"]
        alt01 = nt.maprange(alt, 200.0, 480.0, 0.0, 1.0)
        n_big = nt.noise(pos, 0.016, 5.0, 0.62)
        _, n_streak = nt.streak(pos, 0.075, 0.012, 0.008, 4.0, 0.62)
        lam01 = nt.maprange(lam, -0.20, 0.60, 0.0, 1.0)
        sm = nt.math("ADD", nt.math("MULTIPLY", alt01, 0.45),
                     nt.math("ADD", nt.math("MULTIPLY", nt.math("SUBTRACT", n_streak, 0.5), 0.90),
                             nt.math("MULTIPLY", nt.math("SUBTRACT", n_big, 0.5), 0.40)))
        snow = nt.maprange(sm, 0.30, 0.44, 0.0, 1.0)
        rock = nt.mixc(lam01, hexcol("#4e567a"), hexcol("#7b7fa4"))
        snow_col = nt.mixc(nt.math("MULTIPLY", lam01, 0.75), hexcol("#909fc8"), hexcol("#f0e6ec"))
        base = nt.mixc(snow, rock, snow_col)
        base = nt.mixc(0.38, base, hexcol("#9aa0c2"))
        _finish_principled(nt, out_n, base, 0.60)
    out["range"] = m
    return out


# ------------------------------------------------------------------ real DEM graft (CMPLab machapuchare-secad, CC-BY 4.0)
# Recipe from the pokhara-layers plan.py graft: recentre on the summit, footprint scale, Y flip,
# z x1.5, tile-edge skirt fade into the apron, fork saddle. Placement: summit (-360,-1380,730),
# footprint 950 — apex ~21% down-frame in hero/pan/jetty, flanks inside the frame.

_DEM_PEAK = (-360.0, -1380.0, 820.0)   # highest DEM vertex (world x, y, z): fishtail apex ~26% x, ~11% y in hero
_DEM_WIDTH = 1500.0                     # footprint width in world units (source tile is 100 wide)
_DEM_ZEXAG = 1.5
_DEM_YAW = 150.0                        # rotate mesh about the summit to show the Pokhara fishtail profile
_DEM_CACHE = {}
_HM_TEX_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "textures", "himalaya"))


def _hm_tex(name):
    """Load a CC0 ambientCG albedo+height texture bundled from the Terrain3D demo assets."""
    key = "hm_tex_" + name
    img = bpy.data.images.get(key)
    if img is not None:
        return img
    p = os.path.join(_HM_TEX_DIR, name + ".png")
    if not os.path.exists(p):
        return None
    img = bpy.data.images.load(p)
    img.name = key
    img.colorspace_settings.name = "Non-Color"
    return img


def _find_glb():
    dirs = []
    ea = os.environ.get("POKHARA_ASSETS", "")
    if ea:
        dirs.append(ea)
    strict = os.environ.get("POKHARA_ASSETS_STRICT", "").strip().lower() in ("1", "true", "yes", "on")
    if not (strict and ea):
        dirs += ["/mnt/c/Users/gauta/Downloads/", "C:\\Users\\gauta\\Downloads\\"]
    for d in dirs:
        if not d or not os.path.isdir(d):
            continue
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for n in names:
            nl = n.lower()
            if nl.endswith(".glb") and ("machapuchare" in nl or "machhapuchhre" in nl) and "terraprinter" not in nl:
                return os.path.join(d, n)
    if strict and ea:
        raise RuntimeError(f"POKHARA_ASSETS_STRICT=1: no machapuchare GLB found in POKHARA_ASSETS={ea!r}")
    return None


def _load_dem(glb):
    """Import the GLB once and cache world-space (verts, tri indices, UVs, image, summit, zmax)."""
    if _DEM_CACHE.get("path") == glb:
        return _DEM_CACHE
    bo, bm, bmat, bi = set(bpy.data.objects), set(bpy.data.meshes), set(bpy.data.materials), set(bpy.data.images)
    bpy.ops.import_scene.gltf(filepath=glb)
    bpy.context.view_layer.update()
    new_o = [o for o in bpy.data.objects if o not in bo]
    chunks = [o for o in new_o if o.type == "MESH"
              and any(m and m.name.split(".")[0] == "material_0" for m in o.data.materials)]
    if not chunks:
        chunks = [o for o in new_o if o.type == "MESH" and len(o.data.polygons) > 5000]
    img = None
    for o in chunks:
        for m in o.data.materials:
            if m and m.name.split(".")[0] == "material_0" and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image is not None:
                        img = n.image
    vs, ls, uvs, off, ntri = [], [], [], 0, 0
    for o in chunks:
        me = o.data
        nv, nl = len(me.vertices), len(me.loops)
        if nv == 0 or nl == 0 or nl != 3 * len(me.polygons):
            continue  # triangulated GLB chunks only; skip anything unexpected
        co = np.empty(nv * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        mw = np.array(o.matrix_world, dtype=np.float64)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        lv = np.empty(nl, dtype=np.int32)
        me.loops.foreach_get("vertex_index", lv)
        uv = np.empty(nl * 2, dtype=np.float32)
        uvl = me.uv_layers.active
        if uvl is not None:
            uvl.data.foreach_get("uv", uv)
        vs.append(co)
        ls.append(lv + off)
        uvs.append(uv.reshape(-1, 2))
        off += nv
        ntri += len(me.polygons)
    if not vs:
        for o in new_o:
            bpy.data.objects.remove(o, do_unlink=True)
        raise RuntimeError("no terrain chunks in " + glb)
    V = np.vstack(vs)
    L = np.concatenate(ls)
    UV = np.vstack(uvs)
    sm = int(np.argmax(V[:, 2]))
    if img is not None:
        img.use_fake_user = True  # keep the satellite image alive across rebuilds
    for o in new_o:
        bpy.data.objects.remove(o, do_unlink=True)
    for me in [m for m in bpy.data.meshes if m not in bm]:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for m in [m for m in bpy.data.materials if m not in bmat]:
        if m.users == 0:
            bpy.data.materials.remove(m)
    for im in [i for i in bpy.data.images if i not in bi and i is not img]:
        if im.users == 0:
            bpy.data.images.remove(im)
    _DEM_CACHE.clear()
    _DEM_CACHE.update(path=glb, V=V, L=L, UV=UV, img=img, summit=V[sm].copy(), zmax=float(V[sm, 2]), tris=ntri)
    return _DEM_CACHE


def _smooth_dem_spikes(z, tris, iters=4, tau=None, protect_top=25.0, protect_floor=20.0):
    """Relief smoothing: remove small high-frequency DEM spikes but keep the main crest and valley floor.

    z - blur(z) separates small spikes from the mountain-scale shape; soft-shrinking that residual by tau
    rounds the spikes away while large residuals (main crest, big ribs) survive, and the blur term carries
    the overall relief. Summit cap and valley floor are excluded so both stay exactly where they are.
    """
    tris = np.asarray(tris).reshape(-1, 3)
    E = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]], axis=0)
    E = np.unique(np.sort(E, axis=1), axis=0)
    a, b = E[:, 0], E[:, 1]
    deg = np.bincount(a, minlength=len(z)).astype(np.float64) + np.bincount(b, minlength=len(z)).astype(np.float64)
    deg = np.maximum(deg, 1.0)
    if tau is None:
        tau = max(0.6, float(np.ptp(z)) * 0.0018)  # ~1.5 units on the 1500 m massif: trims small spikes, keeps crags/ribs
    z0 = z.astype(np.float64)
    # low-frequency base = iterative neighbour average (Laplacian blur)
    base = z0.copy()
    for _ in range(iters):
        acc = np.bincount(a, weights=base[b], minlength=len(z)) + np.bincount(b, weights=base[a], minlength=len(z))
        base = base + 0.5 * (acc / deg - base)
    r = z0 - base
    # soft-shrink the spike residual: small bumps collapse, big crest residuals pass through
    shrunk = np.sign(r) * np.maximum(np.abs(r) - tau, 0.0)
    z1 = base + shrunk
    # keep summit cap and valley floor untouched (smooth blend, no seam at the crest)
    top = float(z0.max())
    floor = float(z0.min())
    keep_top = np.clip((z0 - (top - protect_top)) / protect_top, 0.0, 1.0)
    keep_floor = 1.0 - np.clip((z0 - floor) / protect_floor, 0.0, 1.0)
    keep = np.maximum(keep_top, keep_floor)
    keep = keep * keep * (3.0 - 2.0 * keep)
    return (z1 * (1.0 - keep) + z0 * keep).astype(z.dtype)


def _dem_verts(d):
    V = d["V"]
    mn = V.min(axis=0)
    span_x = max(float(V[:, 0].max() - mn[0]), 1e-6)
    span_y = max(float(V[:, 1].max() - mn[1]), 1e-6)
    sx, sy = float(d["summit"][0]), float(d["summit"][1])
    width = float(os.environ.get("POKHARA_DEM_WIDTH", _DEM_WIDTH))
    yaw = math.radians(float(os.environ.get("POKHARA_DEM_YAW", _DEM_YAW)))
    peak = _DEM_PEAK
    if os.environ.get("POKHARA_DEM_PEAK"):
        peak = tuple(float(v) for v in os.environ["POKHARA_DEM_PEAK"].split(","))
    s = width / span_x
    k = s / 62.0  # reference recipe was authored at footprint 6200
    x = (V[:, 0] - sx) * s
    y = -(V[:, 1] - sy) * s  # Y flip: import Y+ is south, flip so the south face looks at the lake
    if yaw:
        ca, sa = math.cos(yaw), math.sin(yaw)
        x, y = x * ca - y * sa, x * sa + y * ca
    z = (V[:, 2] - d["zmax"]) * s * _DEM_ZEXAG
    if os.environ.get("POKHARA_DEM_SMOOTH", "1") != "0":
        z = _smooth_dem_spikes(z, d["L"])
    # fork enhancement v2 (scaled): deeper/wider saddle between twin prongs + lifted east prong
    if os.environ.get("POKHARA_DEM_FORK", "1") != "0":
        z -= 260.0 * k * np.exp(-(x / (300.0 * k)) ** 2) * np.exp(-(y / (550.0 * k)) ** 2)
        z += 100.0 * k * np.exp(-((x - 330.0 * k) / (280.0 * k)) ** 2) * np.exp(-(y / (500.0 * k)) ** 2)
    # land the highest vertex exactly on _DEM_PEAK (independent of the fork tweak), then fade the skirt
    im = int(np.argmax(z))
    x = x - x[im] + peak[0]
    y = y - y[im] + peak[1]
    z = z + (peak[2] - z[im])
    u = (V[:, 0] - mn[0]) / span_x
    v = (V[:, 1] - mn[1]) / span_y
    edge = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v)) * _DEM_WIDTH
    fw = 0.26 * _DEM_WIDTH  # tile-edge skirt fade -> apron
    fr = np.clip(edge / fw, 0.0, 1.0)
    fr = fr * fr * (3.0 - 2.0 * fr)
    apron = 3.0 + 7.0 * np.sin(x * 0.008 + y * 0.005) + 5.0 * np.sin(y * 0.011 - x * 0.003)
    z = z * fr + apron * (1.0 - fr)  # meets the lake plane at the far shore (no sky gap under the skirt)
    return np.stack([x, y, z], axis=1), (1.0 - fr).astype(np.float32)


_DEM_SUN = (0.80, 0.42, 0.22)  # low alpenglow sun from frame-left/front: left faces golden, right flank blue


def _dem_material(img):
    """Camera-only emission material: satellite luminance -> crisp snow/rock palette with
    procedural rib-relief alpenglow shading (no geometry change) and CC0 rock/snow grain."""
    m, fresh = _new_mat("him_dem")
    if not fresh:
        return m
    nt = _NT(m.node_tree)
    out = nt.node("ShaderNodeOutputMaterial")
    tc = nt.node("ShaderNodeTexCoord")
    tex = nt.node("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    tex.interpolation = "Linear"
    nt.L(tc.outputs["UV"], tex.inputs["Vector"])
    bw = nt.node("ShaderNodeRGBToBW")
    nt.L(tex.outputs["Color"], bw.inputs["Color"])
    # perceptual luminance (image is sRGB -> Color is linear): real snow/rock layout from the satellite
    lum = nt.math("POWER", bw.outputs["Val"], 1.0 / 2.2)

    geo = nt.node("ShaderNodeNewGeometry")
    gsp = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Position"], gsp.inputs[0])
    px_, py_, pz_ = gsp.outputs["X"], gsp.outputs["Y"], gsp.outputs["Z"]
    alt = pz_

    # CC0 rock023 / ground037 grain (tilted warped planar X,Z projection) -> zero-mean crag noise
    grain = None
    for tname, tscale, wlum, whgt, wamp in (("rock023_alb_ht", (0.026, 0.021), 0.26, 0.20, 0.38),
                                            ("ground037_alb_ht", (0.060, 0.048), 0.09, 0.05, 0.30)):
        timg = _hm_tex(tname)
        if timg is None:
            continue
        ttex = nt.node("ShaderNodeTexImage")
        ttex.image = timg
        ttex.extension = "REPEAT"
        nt.L(_warped_uv(nt, tc.outputs["Object"], tscale[0], tscale[1], wamp=wamp), ttex.inputs["Vector"])
        tbw = nt.node("ShaderNodeRGBToBW")
        nt.L(ttex.outputs["Color"], tbw.inputs["Color"])
        # texture colour is linearized on load: albedo mean ~0.30, height mean ~0.60
        g = nt.math("ADD", nt.math("MULTIPLY", nt.math("SUBTRACT", tbw.outputs["Val"], 0.30), wlum),
                    nt.math("MULTIPLY", nt.math("SUBTRACT", ttex.outputs["Alpha"], 0.60), whgt))
        grain = g if grain is None else nt.math("ADD", grain, g)

    # world-space fall-line rib field (elongated down-slope in Z, warped) + its X/Z gradient
    def _rib(sx, sy, sz, detail, rough, ox=0.0, oz=0.0, power=3.0):
        cv = nt.node("ShaderNodeCombineXYZ")
        nt.L(nt.math("ADD", nt.math("MULTIPLY", px_, sx), ox), cv.inputs["X"])
        nt.L(nt.math("MULTIPLY", py_, sy), cv.inputs["Y"])
        nt.L(nt.math("ADD", nt.math("MULTIPLY", pz_, sz), oz), cv.inputs["Z"])
        cn = nt.node("ShaderNodeTexNoise", noise_dimensions="3D")
        nt.L(cv.outputs[0], cn.inputs["Vector"])
        cn.inputs["Scale"].default_value = 1.0
        cn.inputs["Detail"].default_value = detail
        cn.inputs["Roughness"].default_value = rough
        cn.inputs["Distortion"].default_value = 0.35
        r = nt.math("SUBTRACT", 1.0, nt.math("ABSOLUTE", nt.math("SUBTRACT", nt.math("MULTIPLY", cn.outputs["Fac"], 2.0), 1.0)))
        return nt.math("POWER", r, power)

    R0 = _rib(0.020, 0.004, 0.0042, 4.0, 0.55, power=2.0)
    RX = _rib(0.020, 0.004, 0.0042, 4.0, 0.55, ox=0.45, power=2.0)
    RZ = _rib(0.020, 0.004, 0.0042, 4.0, 0.55, oz=0.45, power=2.0)
    R1 = _rib(0.0075, 0.003, 0.0020, 3.0, 0.50, power=1.6)  # broad buttress bands
    R1X = _rib(0.0075, 0.003, 0.0020, 3.0, 0.50, ox=0.45, power=1.6)
    R2 = _rib(0.050, 0.009, 0.010, 3.0, 0.55, power=2.0)    # finer snow/rock streaking
    R2X = _rib(0.050, 0.009, 0.010, 3.0, 0.55, ox=0.45, power=2.0)
    R3 = _rib(0.120, 0.022, 0.022, 2.0, 0.55, power=1.6)    # fine strata / gully lines
    R3X = _rib(0.120, 0.022, 0.022, 2.0, 0.55, ox=0.45, power=1.6)

    # rock vs snow: snow dominates; rock shows where the satellite is dark (rock fields), on steep
    # walls and along the down-slope rib crests, while gentle low flanks stay a broad glacier field.
    sn = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Normal"], sn.inputs[0])
    alt01 = nt.maprange(alt, 60.0, 620.0, 0.0, 1.0)
    steep = nt.maprange(sn.outputs["Z"], 0.62, 0.24, 0.0, 1.0)
    rk = nt.math("MULTIPLY", nt.math("SUBTRACT", 0.70, lum), 0.40)
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", alt01, 0.50), 0.18))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", steep, 0.55))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R0, 0.52), 0.25))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R1, 0.48), 0.45))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R2, 0.44), 0.45))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R3, 0.44), 0.25))
    if grain is not None:
        rk = nt.math("ADD", rk, nt.math("MULTIPLY", grain, 0.65))
    rock = nt.maprange(rk, 0.80, 0.90, 0.0, 1.0)
    snow = nt.math("SUBTRACT", 1.0, rock)

    # alpenglow shading: geometry lambert + left->right side bias + sun-facing snow / shaded rock
    # coupling (satellite lum: snowfields catch the light, rock walls sit in slate shadow)
    # + soft rib-relief gradients (fake normal, geometry untouched; broad, not binary islands)
    dotn = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.L(geo.outputs["Normal"], dotn.inputs[0])
    dotn.inputs[1].default_value = _norm3(_DEM_SUN)
    lam = nt.math("ADD", 0.02, nt.math("MULTIPLY", dotn.outputs["Value"], 0.50))
    lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.maprange(px_, -800.0, 200.0, -1.0, 1.0), 0.22))
    lam = nt.math("ADD", lam, nt.maprange(lum, 0.45, 0.72, -0.10, 0.08))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R1X, R1), 0.32))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", RX, R0), 0.38))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", RZ, R0), 0.10))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R2X, R2), 0.20))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R3X, R3), 0.10))
    lit = nt.maprange(lam, 0.32, 0.86, 0.0, 1.0)   # pale blue shadow -> sunlit (broad smooth ramp)
    gold = nt.maprange(lam, 0.60, 1.00, 0.0, 1.0)  # hottest left faces take a pink-gold cast

    # snow: pale periwinkle shadow -> bright warm white, pink-gold only on the sunlit faces
    snow_col = nt.mixc(lit, hexcol("#93a3d4"), hexcol("#fffbf6"))
    gold_f = nt.math("MULTIPLY", nt.math("MULTIPLY", gold, 0.36), lit)
    snow_col = nt.mixc(gold_f, snow_col, hexcol("#ffd4b2"))
    if grain is not None:
        snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(grain, -0.10, 0.10, 0.0, 1.0), 0.26),
                           snow_col, hexcol("#8390bf"))
        snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(grain, -0.10, 0.10, 1.0, 0.0), 0.14),
                           snow_col, hexcol("#fffbf4"))

    # rock: dark slate-violet shadow -> warm rose-tan lit faces; crag highlights only where lit
    rock_col = nt.mixc(lit, hexcol("#34334a"), hexcol("#bd8060"))
    rock_col = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", gold, 0.60), lit), rock_col, hexcol("#d68c5c"))
    if grain is not None:
        rock_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(grain, -0.08, 0.10, 0.0, 1.0),
                                   nt.math("MULTIPLY", lit, 0.42)),
                           rock_col, hexcol("#dfb08a"))
        rock_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(grain, -0.08, 0.10, 1.0, 0.0),
                                   nt.math("MULTIPLY", nt.maprange(lit, 1.0, 0.0, 0.55, 1.0), 0.42)),
                           rock_col, hexcol("#2b2940"))
    col = nt.mixc(snow, rock_col, snow_col)
    # dusk alpenglow grade: slight warmth, shadows keep their cool blue-violet
    col = nt.mixc(1.0, col, (1.05, 0.99, 0.92, 1.0), blend="MULTIPLY")

    # skirt fade: flatten the tile-edge apron into pale blue haze (hides stretched edge texture)
    attr = nt.node("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "skirt"
    col = nt.mixc(nt.math("MULTIPLY", attr.outputs["Fac"], 0.88), col, hexcol("#9aa1bd"))
    haze = nt.maprange(alt, 20.0, 210.0, 0.10, 0.0)
    col = nt.mixc(haze, col, hexcol("#8c8eab"))
    em = nt.node("ShaderNodeEmission")
    nt.L(col, em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.30
    nt.L(em.outputs[0], out.inputs["Surface"])
    return m


def _lambert(nt, geo):
    # sun low over the lake behind-left of camera: lights the face we see (+y normals),
    # west-facing slopes warmest; gullies facing away fall into blue-violet shadow
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.L(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = _norm3((-0.50, 0.72, 0.38))
    return dot.outputs["Value"]


def _build_dem(glb):
    d = _load_dem(glb)
    mat = _dem_material(d["img"])
    P, skirt = _dem_verts(d)
    me = bpy.data.meshes.new("him_dem")
    nv, nl = len(P), len(d["L"])
    npoly = nl // 3
    me.vertices.add(nv)
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.add(nl)
    me.loops.foreach_set("vertex_index", d["L"])
    me.polygons.add(npoly)
    me.polygons.foreach_set("loop_start", np.arange(0, nl, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(npoly, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(npoly, dtype=bool))
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", d["UV"].ravel())
    sk = np.repeat(skirt[:, None], 4, axis=1)
    sk[:, 3] = 1.0
    me.color_attributes.new(name="skirt", type="FLOAT_COLOR", domain="POINT").data.foreach_set("color", sk.ravel())
    me.materials.append(mat)
    me.update(calc_edges=True)
    ob = bpy.data.objects.new("him_machhapuchhre", me)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, attr, False)
        except Exception:
            pass
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ build


def build():
    """Create the 3D Himalaya layers in the current scene. Returns the mesh objects."""
    objs = []
    glb = _find_glb()
    grafted = False
    if glb:
        try:
            objs.append(_build_dem(glb))
            grafted = True
        except Exception as exc:  # bad/partial GLB: keep the scene buildable via the procedural fallback
            print(f"himalaya: DEM graft failed ({exc}); using procedural fallback", flush=True)
    mats = _materials()
    if not grafted:
        # main snow massif (twin fishtail summit near x=-275 at the -950 crest, ~735 tall)
        xs_main = _xs_grid([(-1560.0, -800.0, 11.0), (-800.0, 380.0, 4.6), (380.0, 980.0, 11.0)])
        ys_main = [-1300.0 + i * (650.0 / 52.0) for i in range(53)]
        objs.append(_ridge_layer(
            "him_main", xs_main, ys_main, -950.0, _MAIN_PTS, mats["snow"], seed=17,
            noise_amp=0.052, crest_freq=0.014, wobble=26.0, sharp=1.20, taper=1.05))

        # lower snow/rock shoulder ranges in front
        xs_sh = _xs_grid([(-1560.0, -900.0, 13.0), (-900.0, 420.0, 7.0), (420.0, 980.0, 13.0)])
        ys_sh = [-1080.0 + i * (480.0 / 40.0) for i in range(41)]
        objs.append(_ridge_layer(
            "him_shoulders", xs_sh, ys_sh, -820.0, _SHOULDER_PTS, mats["shoulder"], seed=41,
            noise_amp=0.16, crest_freq=0.024, wobble=22.0, sharp=1.25, taper=1.05))

    # surrounding Annapurna skyline behind/beside Machhapuchhre: Annapurna South + Hiunchuli (west, screen right
    # from the lake), Annapurna III / Gangapurna / Annapurna II / Lamjung Himal stepping down east
    xs_rg = _xs_grid([(-1560.0, -800.0, 12.0), (-800.0, 340.0, 7.0), (340.0, 980.0, 12.0)])
    ys_rg = [-1780.0 + i * (600.0 / 34.0) for i in range(35)]
    objs.append(_ridge_layer(
        "him_range", xs_rg, ys_rg, -1480.0, _RANGE_PTS, mats["range"], seed=59,
        noise_amp=0.17, crest_freq=0.046, wobble=34.0, sharp=1.20, taper=1.05, crag=0.26, x_taper=180.0))

    # warm middle ridges
    xs_mid = _xs_grid([(-1560.0, -900.0, 15.0), (-900.0, 420.0, 8.5), (420.0, 980.0, 15.0)])
    ys_mid = [-860.0 + i * (400.0 / 34.0) for i in range(35)]
    objs.append(_ridge_layer(
        "him_mid", xs_mid, ys_mid, -620.0, _MID_PTS, mats["mid"], seed=73,
        noise_amp=0.17, crest_freq=0.028, wobble=20.0, sharp=1.30, taper=1.05))

    # dark forested foothills at the far shore
    xs_ft = _xs_grid([(-1560.0, -900.0, 17.0), (-900.0, 420.0, 10.0), (420.0, 980.0, 17.0)])
    ys_ft = [-730.0 + i * (310.0 / 28.0) for i in range(29)]
    objs.append(_ridge_layer(
        "him_foothills", xs_ft, ys_ft, -520.0, _FOOT_PTS, mats["foothill"], seed=101,
        noise_amp=0.22, crest_freq=0.034, wobble=18.0, sharp=1.35, taper=1.04))
    return objs


# ------------------------------------------------------------------ procedural dusk sky


def build_sky(scene=None):
    """Rewrite the camera-ray background of scene.world into a procedural dusk gradient sky."""
    scene = scene or bpy.context.scene
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("sky")
        scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = None
    # same camera-ray branch _flat_cam_world patches (keep the lighting background untouched)
    for n in nt.nodes:
        if n.type == "MIX_SHADER" and n.inputs[2].links:
            lk = n.inputs[2].links[0]
            if lk.from_node.type == "BACKGROUND":
                bg = lk.from_node
                break
    if bg is None:
        for n in nt.nodes:
            if n.type == "BACKGROUND":
                bg = n
                break
    if bg is None:
        nt.nodes.clear()
        outw = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        nt.links.new(bg.outputs[0], outw.inputs["Surface"])
    for l in list(bg.inputs["Color"].links):
        nt.links.remove(l)
    bg.inputs["Strength"].default_value = 1.15

    h = _NT(nt)
    tc = h.node("ShaderNodeTexCoord")
    nrm = h.node("ShaderNodeVectorMath", operation="NORMALIZE")
    h.L(tc.outputs["Generated"], nrm.inputs[0])
    sep = h.node("ShaderNodeSeparateXYZ")
    h.L(nrm.outputs[0], sep.inputs[0])
    x, y, z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    zc = h.math("MAXIMUM", z, 0.0)

    # Vertical dusk gradient, compressed into the ray heights the cameras actually see
    # (frame-top rays sit at z~=0.55-0.62, so pale blue-violet must arrive by z~=0.35):
    # warm apricot horizon -> warm rose -> mauve -> pale blue-violet zenith.
    sky = h.ramp(zc, [(0.0, "#fbc7a0"), (0.08, "#f6b795"), (0.16, "#eca59b"),
                      (0.24, "#d39eb0"), (0.32, "#ada0c2"), (0.42, "#9696c4"),
                      (0.55, "#868cc0"), (0.75, "#7c83b8"), (1.0, "#6f78b0")])
    # Directional warm glow low on the sunset side: frame-right in hero/pan is SW (-x,-y),
    # in jetty it is NW (-x,+y); a tight core gives the cream-gold pool over the lake side.
    def _glow(direction, power, weight, z0, z1):
        gd = h.node("ShaderNodeCombineXYZ")
        gvv = _norm3(direction)
        gd.inputs["X"].default_value = gvv[0]
        gd.inputs["Y"].default_value = gvv[1]
        gd.inputs["Z"].default_value = gvv[2]
        dg = h.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        h.L(nrm.outputs[0], dg.inputs[0])
        h.L(gd.outputs[0], dg.inputs[1])
        gl = h.math("MAXIMUM", dg.outputs["Value"], 0.0)
        return h.math("MULTIPLY", h.math("MULTIPLY", h.math("POWER", gl, power),
                                         h.maprange(zc, z0, z1, 1.0, 0.0)), weight)

    warm = h.math("ADD", _glow((-0.70, -0.66, 0.05), 2.2, 0.85, 0.04, 0.46),
                  _glow((-0.85, 0.50, 0.05), 2.2, 0.50, 0.04, 0.40))
    warm = h.math("MINIMUM", warm, 0.85)
    sky = h.mixc(warm, sky, hexcol("#ffbe86"))
    core = h.math("ADD", _glow((-0.72, -0.62, 0.03), 7.0, 0.80, 0.0, 0.22),
                  _glow((-0.88, 0.48, 0.03), 7.0, 0.50, 0.0, 0.20))
    sky = h.mixc(h.math("MINIMUM", core, 0.80), sky, hexcol("#ffe3b6"))
    horizon = h.maprange(zc, 0.04, 0.34, 1.0, 0.0)
    sky = h.mixc(h.math("MULTIPLY", horizon, 0.42), sky, hexcol("#fbb88a"))
    # low dusty-rose warmth low on the left horizon only (top stays pale blue-violet)
    leftw = _glow((0.92, -0.40, 0.05), 1.4, 0.34, 0.0, 0.40)
    sky = h.mixc(leftw, sky, hexcol("#c9928f"))

    # 3 soft painted cloud bands on a dome projection (stretched horizontally, warm-lit)
    zden = h.math("ADD", zc, 0.20)
    px = h.math("DIVIDE", x, zden)
    py = h.math("DIVIDE", y, zden)

    def _band(lo_z, hi_z, fade):
        return h.math("MULTIPLY", h.maprange(zc, lo_z, lo_z + fade, 0.0, 1.0),
                      h.maprange(zc, hi_z - fade, hi_z, 1.0, 0.0))

    def _cloud(sx, sy, sz, scale, detail, rough, dist, lo, hi, bandmask, alpha, off=0.0):
        dom = h.node("ShaderNodeCombineXYZ")
        h.L(h.math("ADD", h.math("MULTIPLY", px, sx), off), dom.inputs["X"])
        h.L(h.math("MULTIPLY", py, sy), dom.inputs["Y"])
        h.L(h.math("MULTIPLY", zc, sz), dom.inputs["Z"])
        cn = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
        h.L(dom.outputs[0], cn.inputs["Vector"])
        cn.inputs["Scale"].default_value = scale
        cn.inputs["Detail"].default_value = detail
        cn.inputs["Roughness"].default_value = rough
        cn.inputs["Distortion"].default_value = dist
        c = h.maprange(cn.outputs["Fac"], lo, hi, 0.0, 1.0)
        return h.math("MULTIPLY", h.math("MULTIPLY", c, bandmask), alpha)

    # crepuscular rays: soft sun-shaft fan streaming up from the low sun behind the right flank,
    # broken into shafts by noise in the angle around the sun azimuth and faded with height.
    def _rays(ax, ay, weight, seed_z=1.7, freq=42.0, lo=0.52, hi=0.62, z_hi=0.50):
        s_ = h.math("ADD", h.math("MULTIPLY", px, ay), h.math("MULTIPLY", py, -ax))
        t_ = h.math("ADD", h.math("ADD", h.math("MULTIPLY", px, ax), h.math("MULTIPLY", py, ay)), 1.0)
        ang = h.math("ARCTAN2", s_, h.math("ADD", t_, 0.18))
        rv = h.node("ShaderNodeCombineXYZ")
        h.L(h.math("MULTIPLY", ang, freq), rv.inputs["X"])
        h.L(h.math("MULTIPLY", t_, 0.22), rv.inputs["Y"])
        rv.inputs["Z"].default_value = seed_z
        rn = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
        h.L(rv.outputs[0], rn.inputs["Vector"])
        rn.inputs["Scale"].default_value = 1.0
        rn.inputs["Detail"].default_value = 0.6
        shaft = h.maprange(rn.outputs["Fac"], lo, hi, 0.0, 1.0)
        mask = h.math("MULTIPLY", h.maprange(zc, 0.02, 0.16, 0.35, 1.0),
                      h.maprange(zc, z_hi * 0.55, z_hi, 1.0, 0.0))
        mask = h.math("MULTIPLY", mask, h.maprange(t_, 0.05, 0.85, 0.25, 1.0))
        return h.math("MULTIPLY", h.math("MULTIPLY", shaft, mask), weight)

    # faint sun-shafts behind the right flank (kept subtle so the gradient stays smooth)
    rays = h.math("ADD",
                  _rays(-0.70, -0.66, 0.10, 1.7, freq=44.0, lo=0.53, hi=0.66, z_hi=0.42),
                  _rays(-0.62, -0.74, 0.05, 3.3, freq=64.0, lo=0.56, hi=0.68, z_hi=0.34))
    rays = h.math("ADD", rays, _rays(-0.85, 0.50, 0.06, 4.3, freq=42.0, lo=0.53, hi=0.65, z_hi=0.40))
    rays = h.math("MINIMUM", rays, 0.18)
    sky = h.mixc(rays, sky, hexcol("#ffe0b4"))

    # low warm-lit band just above the horizon (right of the peak in the photo)
    cl = _cloud(0.40, 0.40, 2.6, 1.4, 6.0, 0.58, 0.4, 0.48, 0.66, _band(0.05, 0.20, 0.05), 0.60, off=1.7)
    sky = h.mixc(cl, sky, hexcol("#ffd9ae"))

    # localized peach cumulus bank low screen-right (hero/pan/jetty: sits just right of the peak flank)
    def _cumulus(cx, cy, rx, ry, lo_z, hi_z, fade, scale, seed, alpha):
        dx = h.math("DIVIDE", h.math("SUBTRACT", px, cx), rx)
        dy = h.math("DIVIDE", h.math("SUBTRACT", py, cy), ry)
        r2 = h.math("ADD", h.math("MULTIPLY", dx, dx), h.math("MULTIPLY", dy, dy))
        fall = h.maprange(r2, 1.0, 0.12, 0.0, 1.0)
        dom = h.node("ShaderNodeCombineXYZ")
        h.L(h.math("ADD", h.math("MULTIPLY", px, 1.5), seed), dom.inputs["X"])
        h.L(h.math("MULTIPLY", py, 1.5), dom.inputs["Y"])
        h.L(h.math("MULTIPLY", zc, 7.5), dom.inputs["Z"])
        cn = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
        h.L(dom.outputs[0], cn.inputs["Vector"])
        cn.inputs["Scale"].default_value = scale
        cn.inputs["Detail"].default_value = 2.2
        cn.inputs["Roughness"].default_value = 0.50
        cn.inputs["Distortion"].default_value = 0.30
        puff = h.maprange(cn.outputs["Fac"], 0.36, 0.54, 0.0, 1.0)
        shape = h.math("MULTIPLY", h.math("MULTIPLY", fall, puff), _band(lo_z, hi_z, fade))
        # sun-lit peach crown, dusty mauve underside
        lit = h.maprange(cn.outputs["Fac"], 0.36, 0.56, 0.0, 1.0)
        up = h.maprange(zc, lo_z + fade, hi_z - fade, 0.55, 1.0)
        col = h.mixc(lit, hexcol("#b98d9d"), hexcol("#ffd6ab"))
        col = h.mixc(up, hexcol("#a98a9f"), col)
        return h.math("MULTIPLY", shape, alpha), col

    cb, cb_col = _cumulus(-0.90, -1.32, 0.46, 0.20, 0.26, 0.44, 0.035, 1.7, 6.7, 1.0)
    sky = h.mixc(cb, sky, cb_col)
    cb2, cb2_col = _cumulus(-1.06, -1.10, 0.26, 0.11, 0.30, 0.42, 0.03, 2.6, 2.3, 0.75)
    sky = h.mixc(cb2, sky, cb2_col)
    # mid rose band (z .28-.44 lands on the open sky right of the peak)
    cm = _cloud(0.55, 0.55, 3.4, 1.8, 6.0, 0.60, 0.5, 0.52, 0.70, _band(0.28, 0.42, 0.05), 0.42, off=4.1)
    sky = h.mixc(cm, sky, hexcol("#eeb2a4"))
    # thin high wisps catching the last light against the violet
    cw = _cloud(0.80, 0.80, 4.8, 2.2, 5.0, 0.60, 0.9, 0.56, 0.72, _band(0.44, 0.62, 0.06), 0.32, off=8.3)
    sky = h.mixc(cw, sky, hexcol("#dfb8c4"))

    h.L(sky, bg.inputs["Color"])
    return w
