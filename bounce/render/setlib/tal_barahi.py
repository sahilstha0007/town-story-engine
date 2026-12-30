"""tal_barahi: hand-built Tal Barahi island temple (three-tier Newari pagoda) for Phewa Lake.

Standalone builder: build(ix, iy, palette, add_point=None) creates the island drum, ghat stairs,
three-tier pagoda with upturned eaves and gold finial, two mini shrines, prayer flags, railing,
lamp posts, trees and moored boats around (ix, iy), rising from lake level z=0 (bottom z=-1.6).
Orientation: yaw 0, entrance/ghat on the +y (promenade) side.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)
from sets import Batch  # noqa: E402
import proplib  # noqa: E402

DEFAULTS = dict(
    stone="#7d7870", lightstone="#a8a092", darkstone="#45423e", gold="#c99a3a",
    timber="#3d2a1b", white="#cfc6b2", red="#8f362c", win="#1b2735", slate="#39424e",
    leaf="#27452b", leaf2="#182e1f", trunk="#3a2a1c", moss="#3d5228", moss2="#2b3d22",
    lampglow="#ffc27a",
)
FLAG_DEFAULTS = ("#345fa8", "#d8d2c4", "#a8382e", "#2f7a42", "#d39a30", "#c96a28")
Z_TERRACE = 0.82
WATER_Z = 0.0


# ------------------------------------------------------------------ colours / materials


def _lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [(v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return (c[0], c[1], c[2], 1.0)


def _scale(c, k):
    return (min(1.0, c[0] * k), min(1.0, c[1] * k), min(1.0, c[2] * k), 1.0)


def _base_rgba(m, fallback):
    """Best-effort base colour of a palette material; falls back when its colour is texture-driven."""
    if m is not None:
        if getattr(m, "use_nodes", False) and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    inp = n.inputs["Base Color"]
                    if not inp.is_linked:
                        return tuple(inp.default_value)
                    break
        dc = tuple(m.diffuse_color)
        if abs(dc[0] - 0.8) + abs(dc[1] - 0.8) + abs(dc[2] - 0.8) > 0.08:
            return (dc[0], dc[1], dc[2], 1.0)
    return _lin(fallback)


def _import_rgb(h):
    """sRGB hex -> linear RGB tuple (opaque)."""
    return _lin(h)[:3]


def _def_mat(key, default, rough=0.82, spec=0.35, emit=0.0):
    name = "tb_def_" + key
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = _lin(default)
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit:
        b.inputs["Emission Color"].default_value = _lin(default)
        b.inputs["Emission Strength"].default_value = emit
    return m


def _pal(palette, key, rough=0.82, spec=0.35, emit=0.0):
    m = palette.get(key) if palette else None
    if m is not None:
        return m
    return _def_mat(key, DEFAULTS.get(key, "#808080"), rough, spec, emit)


def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m, False
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    return m, True


def _principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _stone_mat(base):
    """Weathered stone: mottled noise colour, speckle grime, dark wet/mossy band near the waterline."""
    m, fresh = _new_mat("tb_stone_worn")
    if not fresh:
        return m
    nt = m.node_tree
    L = nt.links.new
    b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.55
    n1.inputs["Detail"].default_value = 4.0
    n1.inputs["Roughness"].default_value = 0.62
    L(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 4.6
    n2.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], n2.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[0].color = _scale(base, 0.62)
    ramp.color_ramp.elements[1].color = _scale(base, 1.25)
    L(n1.outputs["Fac"], ramp.inputs[0])
    gr = nt.nodes.new("ShaderNodeValToRGB")
    gr.color_ramp.elements[0].position = 0.30
    gr.color_ramp.elements[1].position = 0.72
    gr.color_ramp.elements[0].color = (0.52, 0.55, 0.48, 1.0)
    gr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    L(n2.outputs["Fac"], gr.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    L(ramp.outputs[0], mix.inputs[6])
    L(gr.outputs[0], mix.inputs[7])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 1.15
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    L(sep.outputs["Z"], mr.inputs["Value"])
    wet = nt.nodes.new("ShaderNodeMix")
    wet.data_type = "RGBA"
    wet.blend_type = "MIX"
    L(mr.outputs[0], wet.inputs[0])
    L(mix.outputs[2], wet.inputs[6])
    wet.inputs[7].default_value = (0.022, 0.034, 0.026, 1.0)
    L(wet.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    try:
        b.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.04
    L(n2.outputs["Fac"], bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _slate_mat(base):
    """Aged slate roof: subtle fine shingle courses blended with slate grain and soft mottling."""
    m, fresh = _new_mat("tb_slate_aged")
    if not fresh:
        return m
    nt = m.node_tree
    L = nt.links.new
    b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    try:
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
    except Exception:
        pass
    wave.inputs["Scale"].default_value = 5.4
    wave.inputs["Distortion"].default_value = 0.85
    wave.inputs["Detail"].default_value = 3.5
    wave.inputs["Detail Scale"].default_value = 2.2
    L(tc.outputs["Object"], wave.inputs["Vector"])
    shingle = nt.nodes.new("ShaderNodeTexNoise")
    shingle.inputs["Scale"].default_value = 11.0
    shingle.inputs["Detail"].default_value = 5.0
    shingle.inputs["Roughness"].default_value = 0.65
    L(tc.outputs["Object"], shingle.inputs["Vector"])
    mottle = nt.nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 1.25
    mottle.inputs["Detail"].default_value = 3.0
    mottle.inputs["Roughness"].default_value = 0.58
    L(tc.outputs["Object"], mottle.inputs["Vector"])
    wramp = nt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.elements[0].position = 0.25
    wramp.color_ramp.elements[1].position = 0.80
    wramp.color_ramp.elements[0].color = _scale(base, 0.86)
    wramp.color_ramp.elements[1].color = _scale(base, 1.12)
    L(wave.outputs["Fac"], wramp.inputs[0])
    sramp = nt.nodes.new("ShaderNodeValToRGB")
    sramp.color_ramp.elements[0].position = 0.28
    sramp.color_ramp.elements[1].position = 0.74
    sramp.color_ramp.elements[0].color = _scale(base, 0.78)
    sramp.color_ramp.elements[1].color = _scale(base, 1.18)
    L(shingle.outputs["Fac"], sramp.inputs[0])
    mramp = nt.nodes.new("ShaderNodeValToRGB")
    mramp.color_ramp.elements[0].position = 0.28
    mramp.color_ramp.elements[1].position = 0.76
    mramp.color_ramp.elements[0].color = (0.78, 0.80, 0.84, 1.0)
    mramp.color_ramp.elements[1].color = (1.14, 1.12, 1.10, 1.0)
    L(mottle.outputs["Fac"], mramp.inputs[0])
    mix1 = nt.nodes.new("ShaderNodeMix")
    mix1.data_type = "RGBA"
    mix1.blend_type = "MIX"
    mix1.inputs[0].default_value = 0.62
    L(wramp.outputs[0], mix1.inputs[6])
    L(sramp.outputs[0], mix1.inputs[7])
    mix2 = nt.nodes.new("ShaderNodeMix")
    mix2.data_type = "RGBA"
    mix2.blend_type = "MULTIPLY"
    mix2.inputs[0].default_value = 0.55
    L(mix1.outputs[2], mix2.inputs[6])
    L(mramp.outputs[0], mix2.inputs[7])
    L(mix2.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.74
    try:
        b.inputs["Specular IOR Level"].default_value = 0.34
    except KeyError:
        pass
    h_mix = nt.nodes.new("ShaderNodeMix")
    h_mix.data_type = "FLOAT"
    h_mix.inputs[0].default_value = 0.68
    L(wave.outputs["Fac"], h_mix.inputs[2])
    L(shingle.outputs["Fac"], h_mix.inputs[3])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.025
    L(h_mix.outputs[0], bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _gold_mat(base):
    """Aged gilded brass: warm, slightly rough metal with a faint warm glow so the finial reads at dusk."""
    m, fresh = _new_mat("tb_gold_aged")
    if not fresh:
        return m
    nt = m.node_tree
    L = nt.links.new
    b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.6
    nz.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[0].color = _scale(base, 0.62)
    ramp.color_ramp.elements[1].color = _scale(base, 1.22)
    L(nz.outputs["Fac"], ramp.inputs[0])
    L(ramp.outputs[0], b.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.26
    mr.inputs["To Max"].default_value = 0.46
    L(nz.outputs["Fac"], mr.inputs["Value"])
    L(mr.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.82
    try:
        b.inputs["Specular IOR Level"].default_value = 0.75
    except KeyError:
        pass
    b.inputs["Emission Color"].default_value = _scale(base, 1.0)
    b.inputs["Emission Strength"].default_value = 0.22
    return m


def _moss_mat(base):
    """Damp moss: dark green mottled noise, very rough."""
    m, fresh = _new_mat("tb_moss_worn")
    if not fresh:
        return m
    nt = m.node_tree
    L = nt.links.new
    b = _principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[0].color = _scale(base, 0.50)
    ramp.color_ramp.elements[1].color = _scale(base, 1.30)
    L(nz.outputs["Fac"], ramp.inputs[0])
    L(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.98
    try:
        b.inputs["Specular IOR Level"].default_value = 0.15
    except KeyError:
        pass
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.04
    L(nz.outputs["Fac"], bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ------------------------------------------------------------------ geometry helpers


def _add(B, mat, verts, faces):
    vs, fs = B.parts.setdefault(mat, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _rod(B, mat, p0, p1, w, h=None):
    """Oriented box between two world points (w across, h in the other cross axis)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    sl = math.hypot(dy, dx)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    sw, hw = w / 2.0, h / 2.0
    vs = []
    for (px, py, pz) in (p0, p1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    fs = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    _add(B, mat, vs, fs)


def _icosa():
    t = (1.0 + 5.0 ** 0.5) / 2.0
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
          (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    ln = math.sqrt(1.0 + t * t)
    vs = [(x / ln, y / ln, z / ln) for (x, y, z) in vs]
    fs = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
          (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
          (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
    return vs, fs


def _subdiv_icosa(vs, fs):
    """One-level geodesic subdivision of a unit icosahedron (42 verts, 80 tris)."""
    vs = list(vs)
    mid_cache = {}

    def midpoint(i, j):
        key = (i, j) if i < j else (j, i)
        if key not in mid_cache:
            mx = vs[i][0] + vs[j][0]
            my = vs[i][1] + vs[j][1]
            mz = vs[i][2] + vs[j][2]
            ln = math.sqrt(mx * mx + my * my + mz * mz) or 1.0
            mid_cache[key] = len(vs)
            vs.append((mx / ln, my / ln, mz / ln))
        return mid_cache[key]

    new_fs = []
    for (a, b, c) in fs:
        ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
        new_fs.extend(((a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)))
    return vs, tuple(new_fs)


_ICO_V, _ICO_F = _icosa()
_ROCK_V, _ROCK_F = _subdiv_icosa(_ICO_V, _ICO_F)


def _blob(B, mat, center, rx, ry, rz, rng, jitter=0.10):
    """Low-poly 20-triangle organic blob (foliage clump, shrub)."""
    cx, cy, cz = center
    yaw = rng.uniform(0.0, 2 * math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    vs = []
    for (x, y, z) in _ICO_V:
        k = 1.0 + rng.uniform(-jitter, jitter)
        x, y, z = x * rx * k, y * ry * k, z * rz * k
        vs.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
    _add(B, mat, vs, _ICO_F)


def _boulder(B, mat, center, rx, ry, rz, rng, smooth_map=None):
    """Subdivided 80-tri displaced mossy boulder tucked solidly at the waterline (flat lower base)."""
    cx, cy, cz = center
    yaw = rng.uniform(0.0, 2 * math.pi)
    c, s = math.cos(yaw), math.sin(yaw)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    p3 = rng.uniform(0.0, 6.28)
    vs = []
    for (x, y, z) in _ROCK_V:
        # Coherent multi-frequency displacement so faces read as weathered rock facets/planes.
        disp = (1.0
                + 0.16 * math.sin(2.9 * x + 2.1 * y + p1)
                + 0.12 * math.cos(3.4 * y - 2.6 * z + p2)
                + 0.08 * math.sin(4.7 * z + 3.1 * x + p3))
        dx, dy, dz = x * rx * disp, y * ry * disp, z * rz * disp
        if dz < -0.18 * rz:
            dz = -0.18 * rz + 0.35 * (dz + 0.18 * rz)
        vs.append((cx + dx * c - dy * s, cy + dx * s + dy * c, cz + dz))
    if smooth_map is not None:
        _, fs0 = B.parts.setdefault(mat, ([], []))
        smooth_map.setdefault((id(B), mat), []).append((len(fs0), len(_ROCK_F)))
    _add(B, mat, vs, _ROCK_F)


def _eave_bell(Bp, gold, timber, x, y, z_attach, scale=1.0):
    """Small hanging brass temple bell attached solidly to the timber eave underside at z_attach."""
    cord_len = 0.17 * scale
    _rod(Bp, timber, (x, y, z_attach + 0.03), (x, y, z_attach - cord_len), 0.022 * scale, 0.022 * scale)
    zb = z_attach - cord_len
    Bp.cone((x, y, zb - 0.035 * scale), 0.045 * scale, 0.024 * scale, 0.055 * scale, gold, 8, 0.0)
    Bp.cone((x, y, zb - 0.135 * scale), 0.086 * scale, 0.045 * scale, 0.105 * scale, gold, 10, 0.0)
    Bp.cone((x, y, zb - 0.275 * scale), 0.125 * scale, 0.084 * scale, 0.145 * scale, gold, 10, 0.0)
    Bp.cone((x, y, zb - 0.305 * scale), 0.138 * scale, 0.122 * scale, 0.034 * scale, gold, 10, 0.0)
    Bp.cone((x, y, zb - 0.385 * scale), 0.022 * scale, 0.036 * scale, 0.085 * scale, gold, 6, 0.0)


def _frustum_ellipse(B, mat, cx, cy, z0, z1, rx0, ry0, rx1, ry1, n=20, cap_top=False, cap_bot=False):
    a = [2 * math.pi * k / n for k in range(n)]
    bot = [(cx + rx0 * math.cos(t), cy + ry0 * math.sin(t), z0) for t in a]
    top = [(cx + rx1 * math.cos(t), cy + ry1 * math.sin(t), z1) for t in a]
    vs = bot + top
    fs = []
    for k in range(n):
        k2 = (k + 1) % n
        fs.append((k, k2, n + k2, n + k))
    if cap_top:
        fs.append(tuple(n + k for k in range(n)))
    if cap_bot:
        fs.append(tuple(k for k in reversed(range(n))))
    _add(B, mat, vs, fs)


def _side_pt(side, lat, dist, cx, cy, z):
    if side == 0:
        return (cx + lat, cy + dist, z)
    if side == 1:
        return (cx + dist, cy - lat, z)
    if side == 2:
        return (cx - lat, cy - dist, z)
    return (cx - dist, cy + lat, z)


def _square_pt(side, t, half, cx, cy, z):
    return _side_pt(side, t * half, half, cx, cy, z)


def _ellipse_band(B, mat, cx, cy, z, rxi, ryi, rxo, ryo, n=22):
    """Flat horizontal elliptical ring (paving inlay / flush border)."""
    vs, fs = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, s = math.cos(a), math.sin(a)
        vs.append((cx + rxi * c, cy + ryi * s, z))
        vs.append((cx + rxo * c, cy + ryo * s, z))
    for k in range(n):
        k2 = (k + 1) % n
        fs.append((2 * k, 2 * k2, 2 * k2 + 1, 2 * k + 1))
        fs.append((2 * k + 1, 2 * k2 + 1, 2 * k2, 2 * k))
    _add(B, mat, vs, fs)


def _roof(Br, Bp, mats, cx, cy, z0, h_eave, h_top, rise, thick, lift, wall_half,
          n_struts=5, strut_drop=0.55, t_seg=6, eave_bells=False):
    """Square pagoda roof tier: curved concave top, upturned corner tips, thick eave with timber underside,
    gold hip ridges and corner horns, diagonal timber struts under the eave."""
    slate, timber, gold = mats["slate"], mats["timber"], mats["gold"]
    us = (0.0, 0.28, 0.55, 0.79, 1.0)

    def pt(side, t, u, dz=0.0):
        e = (1.0 - u) ** 2
        corner = abs(t) ** 4
        hw = (h_top + (h_eave - h_top) * (1.0 - u)) * (1.0 + 0.035 * e * corner)
        lat = hw * t
        z = z0 + rise * (u ** 1.1) + lift * e * corner + dz
        return _side_pt(side, lat, hw, cx, cy, z)

    ts = [-1.0 + 2.0 * i / t_seg for i in range(t_seg + 1)]
    m = t_seg + 1
    for side in range(4):
        top = [[pt(side, t, u) for t in ts] for u in us]
        bot = [[pt(side, t, u, -thick * (1.0 - 0.25 * u)) for t in ts] for u in us]
        top_f = []
        for ui in range(len(us) - 1):
            for i in range(t_seg):
                a = ui * m + i
                b = (ui + 1) * m + i
                top_f.append((a, b, b + 1, a + 1))
        _add(Br, slate, [p for row in top for p in row], top_f)
        bot_f = [(ui * m + i, ui * m + i + 1, (ui + 1) * m + i + 1, (ui + 1) * m + i)
                 for ui in range(len(us) - 1) for i in range(t_seg)]
        _add(Bp, timber, [p for row in bot for p in row], bot_f)
        rim_v = top[0] + bot[0]
        _add(Bp, timber, rim_v, [(i, i + 1, m + i + 1, m + i) for i in range(t_seg)])
        # flat ring closing the roof around the next wall
        zt = top[-1][0][2]
        inner_h = max(wall_half - 0.03, 0.02)
        out_e = top[-1]
        in_e = [_square_pt(side, t, inner_h, cx, cy, zt) for t in ts]
        _add(Br, slate, out_e + in_e, [(i, m + i, m + i + 1, i + 1) for i in range(t_seg)])
        ob = [(p[0], p[1], p[2] - thick * 0.75) for p in out_e]
        ib = [(p[0], p[1], p[2] - thick * 0.75) for p in in_e]
        _add(Bp, timber, ob + ib, [(i, i + 1, m + i + 1, m + i) for i in range(t_seg)])

    # gold hip ridges + upturned corner horn tips
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        prev = None
        for k in range(7):
            u = k / 6.0
            hw = (h_top + (h_eave - h_top) * (1.0 - u)) * (1.0 + 0.035 * ((1.0 - u) ** 2))
            z = z0 + rise * (u ** 1.1) + lift * ((1.0 - u) ** 2) + 0.05
            p = (cx + sx * hw, cy + sy * hw, z)
            if prev is not None:
                _rod(Bp, gold, prev, p, 0.11, 0.09)
            prev = p
        hw0 = h_eave * 1.035
        hs = max(0.42, h_eave / 4.1)
        c0 = (cx + sx * hw0, cy + sy * hw0, z0 + lift - 0.02)
        c1 = (c0[0] + sx * 0.30 * hs, c0[1] + sy * 0.30 * hs, c0[2] + 0.28 * hs)
        c2 = (c1[0] + sx * 0.30 * hs, c1[1] + sy * 0.30 * hs, c1[2] + 0.30 * hs)
        _rod(Bp, gold, c0, c1, 0.20 * hs, 0.15 * hs)
        _rod(Bp, gold, c1, c2, 0.10 * hs, 0.08 * hs)

    # timber struts from the wall up under the eave
    if n_struts > 0:
        spread = 0.82 * wall_half / h_eave
        for side in range(4):
            for j in range(n_struts):
                t = 0.0 if n_struts == 1 else (-spread + 2 * spread * j / (n_struts - 1))
                p_out = pt(side, t, 0.035)
                p_out = (p_out[0], p_out[1], p_out[2] - thick - 0.04)
                lat = t * h_eave * 0.88
                p_in = _side_pt(side, lat, wall_half + 0.03, cx, cy, p_out[2] - strut_drop)
                _rod(Bp, timber, p_in, p_out, 0.13, 0.11)

    if eave_bells:
        # Four larger brass corner bells + two smaller bells along each eave face
        for side in range(4):
            pc = pt(side, 0.94, 0.045, -thick)
            _eave_bell(Bp, gold, timber, pc[0], pc[1], pc[2], scale=1.05)
            for t in (-0.36, 0.36):
                ps = pt(side, t, 0.045, -thick)
                _eave_bell(Bp, gold, timber, ps[0], ps[1], ps[2], scale=0.72)


def _window(B, mats, cx, cy, zc, side, face, w, h, pane, lattice=(1, 1)):
    """Framed lattice window on one wall face (side: 0=+y, 1=+x, 2=-y, 3=-x)."""
    frame, timber = mats["gold"], mats["timber"]

    def bx(lat, out, z, sw, sd, sh, mat):
        if side == 0:
            B.box((cx + lat, cy + out, z), (sw, sd, sh), mat)
        elif side == 1:
            B.box((cx + out, cy - lat, z), (sd, sw, sh), mat)
        elif side == 2:
            B.box((cx - lat, cy - out, z), (sw, sd, sh), mat)
        else:
            B.box((cx - out, cy + lat, z), (sd, sw, sh), mat)

    o = face
    bx(0, o + 0.015, zc, w, 0.05, h, pane)
    ft = 0.10
    bx(0, o + 0.04, zc + h / 2 + ft / 2, w + 2 * ft, 0.12, ft, frame)
    bx(0, o + 0.04, zc - h / 2 - ft / 2, w + 2 * ft, 0.12, ft, frame)
    bx(-w / 2 - ft / 2, o + 0.04, zc, ft, 0.12, h, frame)
    bx(w / 2 + ft / 2, o + 0.04, zc, ft, 0.12, h, frame)
    for k in range(lattice[0]):
        bx(-w / 2 + w * (k + 1) / (lattice[0] + 1), o + 0.07, zc, 0.055, 0.06, h, timber)
    for k in range(lattice[1]):
        zz = zc - h / 2 + h * (k + 1) / (lattice[1] + 1)
        bx(0, o + 0.07, zz, w, 0.06, 0.055, timber)


def _clerestory(Bp, mats, cx, cy, z0, half, h, lit_sides=(0, 1, 3)):
    white, red, timber = mats["white"], mats["red"], mats["timber"]
    Bp.box((cx, cy, z0 + h / 2), (2 * half, 2 * half, h), white)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Bp.box((cx + sx * (half - 0.05), cy + sy * (half - 0.05), z0 + h / 2),
                   (0.24, 0.24, h + 0.02), red)
    Bp.box((cx, cy, z0 + 0.075), (2 * half + 0.12, 2 * half + 0.12, 0.15), timber)
    Bp.box((cx, cy, z0 + h - 0.075), (2 * half + 0.16, 2 * half + 0.16, 0.16), timber)
    w = min(half * 1.3, 1.45)
    wh = h * 0.54
    zc = z0 + h * 0.52
    lat_n = 2 if half > 1.1 else 1
    for side in range(4):
        _window(Bp, mats, cx, cy, zc, side, half, w, wh, mats["winlit"] if side in lit_sides else mats["win"],
                lattice=(1, lat_n))


def _shrine(Bs, Bp, Br, mats, x, y, z0, s=1.0):
    """Small two-tier Newari side shrine on the terrace."""
    stone, light = mats["stone"], mats["lightstone"]
    white, red, timber, gold = mats["white"], mats["red"], mats["timber"], mats["gold"]
    # stepped plinth
    Bs.box((x, y, z0 + 0.15 * s), (2.35 * s, 2.15 * s, 0.30 * s), light)
    Bs.box((x, y, z0 + 0.41 * s), (1.85 * s, 1.75 * s, 0.22 * s), stone)
    Bs.box((x, y + 1.28 * s, z0 + 0.07 * s), (1.0 * s, 0.42 * s, 0.14 * s), stone)
    z = z0 + 0.52 * s
    hw = 0.58 * s
    wh = 1.05 * s
    Bp.box((x, y, z + wh / 2), (2 * hw, 2 * hw, wh), white)
    Bp.box((x, y, z + 0.19 * s), (2 * hw + 0.06, 2 * hw + 0.06, 0.30 * s), red)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Bp.box((x + sx * (hw - 0.04 * s), y + sy * (hw - 0.04 * s), z + wh / 2),
                   (0.17 * s, 0.17 * s, wh + 0.02), red)
    Bp.box((x, y, z + wh - 0.06 * s), (2 * hw + 0.10 * s, 2 * hw + 0.10 * s, 0.12 * s), timber)
    # front door + side lit windows
    Bp.box((x, y + hw + 0.03 * s, z + 0.47 * s), (0.62 * s, 0.08 * s, 0.80 * s), gold)
    Bp.box((x, y + hw + 0.06 * s, z + 0.45 * s), (0.42 * s, 0.07 * s, 0.64 * s), red)
    for side, pane in ((1, mats["winlit"]), (3, mats["win"]), (2, mats["win"])):
        _window(Bp, mats, x, y, z + 0.56 * s, side, hw, 0.34 * s, 0.42 * s, pane, lattice=(1, 1))
    # two roofs + finial
    zr = z + wh - 0.05 * s
    _roof(Br, Bp, mats, x, y, zr, 1.48 * s, 0.52 * s, 0.66 * s, 0.14 * s, 0.26 * s, 0.42 * s,
          n_struts=3, strut_drop=0.26 * s, t_seg=4)
    z2 = zr + 0.66 * s + 0.34 * s
    Bp.box((x, y, z2 - 0.17 * s), (0.78 * s, 0.78 * s, 0.36 * s), white)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Bp.box((x + sx * 0.33 * s, y + sy * 0.33 * s, z2 - 0.17 * s),
                   (0.13 * s, 0.13 * s, 0.38 * s), red)
    _window(Bp, mats, x, y, z2 - 0.17 * s, 0, 0.39 * s, 0.36 * s, 0.20 * s, mats["winlit"], lattice=(1, 0))
    _roof(Br, Bp, mats, x, y, z2, 0.86 * s, 0.16 * s, 0.46 * s, 0.11 * s, 0.18 * s, 0.30 * s,
          n_struts=0, t_seg=4)
    zf = z2 + 0.46 * s
    Bp.box((x, y, zf + 0.06 * s), (0.34 * s, 0.34 * s, 0.12 * s), gold)
    Bp.cone((x, y, zf + 0.12 * s), 0.19 * s, 0.08 * s, 0.16 * s, gold, 8, 0.0)
    Bp.cone((x, y, zf + 0.28 * s), 0.13 * s, 0.0, 0.62 * s, gold, 8, 0.0)


def _flag_string(Bp, Bd, mats, p0, p1, sag, n_flags, colors, seed=0, size=(0.36, 0.27)):
    """Sagging prayer-flag line from p0 to p1: thin timber cord + hanging colour quads (both faces)."""
    rng = random.Random(seed)

    def curve(t):
        return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
                p0[2] + (p1[2] - p0[2]) * t - sag * math.sin(math.pi * t))

    prev = curve(0.0)
    for k in range(1, 9):
        p = curve(k / 8.0)
        _rod(Bp, mats["timber"], prev, p, 0.045, 0.045)
        prev = p
    fw, fh = size
    for k in range(n_flags):
        t = (k + 0.5) / n_flags
        c = curve(t)
        a, b = curve(t - 0.015), curve(t + 0.015)
        tx, ty = b[0] - a[0], b[1] - a[1]
        tl = math.hypot(tx, ty) or 1.0
        tx, ty = tx / tl, ty / tl
        nx, ny = -ty, tx
        wind = rng.uniform(0.03, 0.13)
        drop = fh * rng.uniform(0.9, 1.1)
        hw = fw * 0.46
        q = [(c[0] - tx * hw, c[1] - ty * hw, c[2] - 0.02),
             (c[0] + tx * hw, c[1] + ty * hw, c[2] - 0.02),
             (c[0] + tx * hw + nx * wind, c[1] + ty * hw + ny * wind, c[2] - 0.02 - drop),
             (c[0] - tx * hw + nx * wind, c[1] - ty * hw + ny * wind, c[2] - 0.02 - drop)]
        _add(Bd, colors[k % len(colors)], q, [(0, 1, 2, 3), (3, 2, 1, 0)])


def _lamp_post(Bs, Bp, mats, x, y, z0, h=1.25, base=0.44):
    """Stone oil-lamp pillar with brass bowl, glowing pan and small gold cap."""
    Bs.box((x, y, z0 + 0.17), (base, base, 0.34), mats["stone"])
    Bs.box((x, y, z0 + 0.34 + h / 2), (0.17, 0.17, h), mats["stone"])
    zt = z0 + 0.34 + h
    Bs.box((x, y, zt + 0.04), (0.34, 0.34, 0.09), mats["stone"])
    Bp.cone((x, y, zt + 0.08), 0.32, 0.24, 0.14, mats["gold"], 8, math.pi / 8)
    Bp.box((x, y, zt + 0.30), (0.24, 0.24, 0.20), mats["lampglow"])
    Bp.cone((x, y, zt + 0.44), 0.30, 0.05, 0.18, mats["gold"], 8, math.pi / 8)
    Bp.cone((x, y, zt + 0.62), 0.06, 0.0, 0.16, mats["gold"], 6, 0.0)


def _railing(Bs, Bp, mats, cx, cy, rx, ry, z, n=28, gap_c=math.pi / 2, gap_h=0.42):
    """Low stone posts with timber double rails around the terrace edge, open toward the front stairs."""
    for k in range(n):
        a = 2 * math.pi * k / n
        da = abs((a - gap_c + math.pi) % (2 * math.pi) - math.pi)
        if da < gap_h:
            continue
        px, py = cx + rx * math.cos(a), cy + ry * math.sin(a)
        Bs.box((px, py, z + 0.42), (0.19, 0.19, 0.84), mats["stone"])
        Bs.box((px, py, z + 0.88), (0.27, 0.27, 0.10), mats["stone"])
        Bp.cone((px, py, z + 0.93), 0.11, 0.0, 0.16, mats["gold"], 4, math.pi / 4)
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        mid = (a0 + a1) / 2
        da = abs((mid - gap_c + math.pi) % (2 * math.pi) - math.pi)
        if da < gap_h + 0.08:
            continue
        p0 = (cx + rx * math.cos(a0), cy + ry * math.sin(a0))
        p1 = (cx + rx * math.cos(a1), cy + ry * math.sin(a1))
        _rod(Bp, mats["timber"], (p0[0], p0[1], z + 0.70), (p1[0], p1[1], z + 0.70), 0.12, 0.10)
        _rod(Bp, mats["timber"], (p0[0], p0[1], z + 0.36), (p1[0], p1[1], z + 0.36), 0.09, 0.08)


def _ring_wall(B, mats, cx, cy, z0, z1, rxi, ryi, rxo, ryo, n=34,
               gap_c=math.pi / 2, gap_h=0.42):
    """Low stone retaining wall ring around the terrace edge, open toward the front stairs."""
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        am = 0.5 * (a0 + a1)
        if abs((am - gap_c + math.pi) % (2 * math.pi) - math.pi) < gap_h:
            continue
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)

        def p(rx, ry, c, s, z):
            return (cx + rx * c, cy + ry * s, z)

        vs = [p(rxo, ryo, c0, s0, z0), p(rxo, ryo, c1, s1, z0),
              p(rxo, ryo, c1, s1, z1), p(rxo, ryo, c0, s0, z1),
              p(rxi, ryi, c0, s0, z0), p(rxi, ryi, c1, s1, z0),
              p(rxi, ryi, c1, s1, z1), p(rxi, ryi, c0, s0, z1)]
        _add(B, mats["stone"], vs,
             [(0, 1, 2, 3), (5, 4, 7, 6), (4, 5, 1, 0), (1, 5, 6, 2), (0, 3, 7, 4)])
        _add(B, mats["lightstone"],
             [p(rxo + 0.08, ryo + 0.08, c0, s0, z1 + 0.02), p(rxo + 0.08, ryo + 0.08, c1, s1, z1 + 0.02),
              p(rxi - 0.04, ryi - 0.04, c1, s1, z1 + 0.02), p(rxi - 0.04, ryi - 0.04, c0, s0, z1 + 0.02)],
             [(0, 1, 2, 3)])


def _slim_railing(B, mats, cx, cy, rx, ry, z, n=36, gap_c=math.pi / 2, gap_h=0.42):
    """Slender post-and-rail railing sitting on the retaining wall, open at the front stairs."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        if abs((a - gap_c + math.pi) % (2 * math.pi) - math.pi) < gap_h:
            pts.append(None)
            continue
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        _rod(B, mats["stone"], (x, y, z), (x, y, z + 0.78), 0.075, 0.075)
        pts.append((x, y, z + 0.78))
    for k in range(n):
        p0, p1 = pts[k], pts[(k + 1) % n]
        if p0 is None or p1 is None:
            continue
        if abs(p0[0] - p1[0]) + abs(p0[1] - p1[1]) > 5.0:
            continue
        _rod(B, mats["timber"], p0, p1, 0.085, 0.07)
        _rod(B, mats["timber"], (p0[0], p0[1], z + 0.42), (p1[0], p1[1], z + 0.42), 0.05, 0.045)


def _broadleaf(Bp, Bd, mats, x, y, z0, height, seed):
    """Clustered low-poly broadleaf tree: tapered trunk, branches, 10 icosahedron foliage clumps in two greens."""
    rng = random.Random(seed)
    trunk, leaf_a, leaf_b = mats["trunk"], mats["leaf"], mats["leaf2"]
    th = height * 0.52
    Bd.cone((x, y, z0), 0.24 + 0.012 * height, 0.15, th, trunk, 6, rng.uniform(0, 1.0))
    R = height * 0.36
    cz = z0 + height * 0.70
    blobs = ((0.0, 0.0, 0.10, 0.62, leaf_a), (-0.60, 0.16, 0.02, 0.52, leaf_b),
             (0.58, 0.28, 0.05, 0.52, leaf_a), (0.16, -0.62, 0.00, 0.54, leaf_b),
             (-0.30, -0.52, 0.02, 0.52, leaf_a), (0.66, -0.28, -0.02, 0.46, leaf_b),
             (-0.14, 0.64, 0.00, 0.48, leaf_a), (-0.50, -0.20, 0.30, 0.44, leaf_b),
             (0.30, 0.20, 0.34, 0.46, leaf_a), (-0.10, -0.18, -0.30, 0.48, leaf_b))
    for (bx_, by_, bz_, rr, mm) in blobs:
        c = (x + bx_ * R + rng.uniform(-0.08, 0.08) * R, y + by_ * R + rng.uniform(-0.08, 0.08) * R,
             cz + bz_ * R)
        _blob(Bd, mm, c, rr * R * 1.06, rr * R * 0.96, rr * R * 0.84, rng, 0.10)
    for _ in range(3):
        a = rng.uniform(0, 2 * math.pi)
        _rod(Bd, trunk, (x, y, z0 + th * 0.86),
             (x + 0.55 * R * math.cos(a), y + 0.55 * R * math.sin(a), cz - 0.05 * R), 0.16, 0.14)


def _pine(Bd, mats, x, y, z0, height, seed):
    """Tiered low-poly pine: 4 slightly offset cones alternating two greens on a short trunk."""
    rng = random.Random(seed)
    Bd.cone((x, y, z0), 0.30, 0.20, height * 0.32, mats["trunk"], 6, rng.uniform(0, 1.0))
    tiers = ((0.18, 0.29, 0.34, mats["leaf2"]), (0.38, 0.235, 0.32, mats["leaf"]),
             (0.58, 0.175, 0.30, mats["leaf2"]), (0.77, 0.115, 0.27, mats["leaf"]))
    for (zf, rf, hf, mm) in tiers:
        ox, oy = rng.uniform(-0.05, 0.05) * height, rng.uniform(-0.05, 0.05) * height
        Bd.cone((x + ox, y + oy, z0 + zf * height), rf * height, 0.0, hf * height, mm, 7, rng.uniform(0, 1.2))


def _place_proplib_boat(Bs, Bp, Bd, mats, boat_name, x, y, yaw_deg, scale=0.86, hull_mat=None, smooth_map=None):
    """Build a unified proplib rowboat and merge its child geometry into tal_barahi batches
    so the temple island and Pokhara shore share ONE boat fleet without extra mesh objects."""
    root = proplib.build(boat_name)
    # proplib rowboats have bow = +y; tal_barahi island mooring yaw_deg aligns bow with (+cos, +sin)
    M_boat = (Matrix.Translation((x, y, WATER_Z))
              @ Euler((0.0, 0.0, math.radians(yaw_deg - 90.0)), "XYZ").to_matrix().to_4x4()
              @ Matrix.Scale(scale, 4))
    hull_mat = hull_mat or mats["red"]
    role_target = {
        "hull": (Bd if hull_mat in mats["flags"] and hull_mat != mats["white"] else Bp, hull_mat),
        "stripe": (Bp, mats["white"]),
        "trim": (Bp, mats["timber"]),
        "wood": (Bp, mats["timber"]),
        "dark": (Bs, mats["darkstone"]),
        "rope": (Bs, mats["lightstone"]),
        "metal": (Bp, mats["gold"]),
    }
    children = list(root.children)
    for ob in children:
        if ob.type != "MESH":
            continue
        role = ob.get("prop_role", "wood")
        B_dst, mat_dst = role_target.get(role, (Bp, mats["timber"]))
        me = ob.data
        xf = M_boat @ Matrix.Translation(ob.location) @ ob.rotation_euler.to_matrix().to_4x4()
        vs = [tuple(xf @ v.co) for v in me.vertices]
        fs = [tuple(p.vertices) for p in me.polygons]
        if smooth_map is not None:
            _, fs0 = B_dst.parts.setdefault(mat_dst, ([], []))
            base_idx = len(fs0)
            runs = smooth_map.setdefault((id(B_dst), mat_dst), [])
            for fi, p in enumerate(me.polygons):
                if p.use_smooth:
                    if runs and runs[-1][0] + runs[-1][1] == base_idx + fi:
                        runs[-1] = (runs[-1][0], runs[-1][1] + 1)
                    else:
                        runs.append((base_idx + fi, 1))
        _add(B_dst, mat_dst, vs, fs)
    for ob in children:
        me = ob.data if ob.type == "MESH" else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me, do_unlink=True)
    bpy.data.objects.remove(root, do_unlink=True)


# ------------------------------------------------------------------ public builder


FLAG_COLORS = FLAG_DEFAULTS


def _materials(palette):
    palette = palette or {}
    stone_p = _pal(palette, "stone", 0.92)
    slate_p = _pal(palette, "slate", 0.72, 0.35)
    gold_p = _pal(palette, "gold", 0.30, 0.80)
    moss_p = _pal(palette, "moss", 0.95, 0.15)
    mats = dict(
        stone=_stone_mat(_base_rgba(stone_p, DEFAULTS["stone"])),
        slate=_slate_mat(_base_rgba(slate_p, DEFAULTS["slate"])),
        gold=_gold_mat(_base_rgba(gold_p, DEFAULTS["gold"])),
        moss=_moss_mat(_base_rgba(moss_p, DEFAULTS["moss"])),
        lightstone=_pal(palette, "lightstone", 0.88),
        darkstone=_pal(palette, "darkstone", 0.90),
        white=_pal(palette, "white", 0.84),
        red=_pal(palette, "red", 0.78),
        timber=_pal(palette, "timber", 0.76),
        win=_pal(palette, "win", 0.22, 0.70),
        winlit=_pal(palette, "winlit", 0.50, 0.40, emit=2.0),
        leaf=_pal(palette, "leaf", 0.92, 0.20),
        leaf2=_pal(palette, "leaf2", 0.92, 0.20),
        trunk=_pal(palette, "trunk", 0.90, 0.20),
        lampglow=_pal(palette, "lampglow", 0.50, 0.30, emit=3.0),
    )
    flags = palette.get("flags")
    if flags:
        mats["flags"] = list(flags)
    else:
        defined = [palette["flag%d" % k] for k in range(1, 7) if palette.get("flag%d" % k) is not None]
        if defined:
            mats["flags"] = defined
        else:
            mats["flags"] = [_def_mat("flag%d" % k, FLAG_COLORS[k - 1], 0.90, 0.25) for k in range(1, 6)]
    return mats


def _stairs(Bs, mats, cx, y_edge, width, z_from, z_to, n, depth, mat_a, mat_b):
    """Flight of n steps protruding toward +y from y_edge, rising z_from -> z_to."""
    for k in range(n):
        top = z_from + (z_to - z_from) * (k + 1) / n
        cy = y_edge + depth * (n - k - 0.5)
        h = top - z_from + 0.12
        Bs.box((cx, cy, top - h / 2), (width, depth, h), mat_a if k % 2 == 0 else mat_b)


def _palm(Bp, Bd, mats, x, y, z0, height, seed):
    """Slender lakeside palm: leaning segmented trunk, crown boss, 9 arching fronds."""
    rng = random.Random(seed)
    trunk, leaf_a, leaf_b = mats["trunk"], mats["leaf"], mats["leaf2"]
    lean = rng.uniform(-0.10, 0.10) * height
    prev = (x, y, z0)
    nseg = 7
    for k in range(1, nseg + 1):
        u = k / nseg
        p = (x + lean * u * u, y + 0.25 * lean * u * u, z0 + height * 0.80 * u)
        w = 0.36 - 0.15 * u
        _rod(Bd, trunk, prev, p, w, w)
        prev = p
    tx, ty, tz = prev
    _blob(Bd, leaf_b, (tx, ty, tz + 0.10), 0.46, 0.46, 0.38, rng, 0.08)
    nf = 9
    for k in range(nf):
        a = 2.0 * math.pi * k / nf + rng.uniform(-0.12, 0.12)
        ca, sa = math.cos(a), math.sin(a)
        r = height * rng.uniform(0.34, 0.46)
        seg_prev = (tx, ty, tz + 0.14)
        mat_k = leaf_a if k % 2 == 0 else leaf_b
        for j in range(1, 5):
            u = j / 4.0
            seg = (tx + ca * r * u, ty + sa * r * u,
                   tz + 0.14 + 0.85 * u - 1.85 * u * u * (height / 9.0))
            _rod(Bp, mat_k, seg_prev, seg, 0.44 * (1.0 - 0.62 * u), 0.09)
            seg_prev = seg


def build(ix, iy, palette=None, add_point=None, style="classic"):
    """Build the Tal Barahi island + pagoda + dressing centred at (ix, iy).
    palette: dict of materials (stone, lightstone, darkstone, gold, timber, white, red, win, winlit,
    slate, leaf, leaf2, trunk, moss, flags/flag1..flag6, lampglow); missing keys get defaults.
    add_point(x, y, z, color, energy, radius) optional light helper (sets.point).
    style: "classic" = three-tier pagoda, pines (original output); "lush" = two-tier pagoda under a
    broadleaf canopy + one tall palm, low stone retaining wall with a slim railing, no pines.
    Returns a list of created Blender objects."""
    mats = _materials(palette)
    rng = random.Random(19)
    Bs = Batch("town_island_stone")
    Bp = Batch("town_island_pagoda")
    Br = Batch("town_island_roofs")
    Bd = Batch("town_island_dressing")
    stone, light, dark = mats["stone"], mats["lightstone"], mats["darkstone"]
    white, red, timber, gold = mats["white"], mats["red"], mats["timber"], mats["gold"]
    ZT = Z_TERRACE

    # ---- 1. stone island drum: stepped elliptical courses, coping ledge, paved terrace
    for (z0, z1, rx0, ry0, rx1, ry1) in (
            (-1.60, -0.95, 13.10, 12.10, 12.92, 11.92),
            (-0.95, -0.32, 12.68, 11.68, 12.52, 11.52),
            (-0.32, 0.30, 12.32, 11.32, 12.20, 11.20)):
        _frustum_ellipse(Bs, stone, ix, iy, z0, z1, rx0, ry0, rx1, ry1, n=22, cap_top=True)
    _frustum_ellipse(Bs, stone, ix, iy, 0.30, 0.44, 12.30, 11.30, 12.46, 11.46, n=22, cap_top=True)
    _frustum_ellipse(Bs, light, ix, iy, 0.44, ZT, 12.12, 11.12, 12.06, 11.06, n=22, cap_top=True)
    # flush stone paving bands + front walkway break up the terrace
    _ellipse_band(Bs, stone, ix, iy, ZT + 0.012, 11.32, 10.32, 11.80, 10.80, n=22)
    _ellipse_band(Bs, stone, ix, iy, ZT + 0.012, 6.15, 5.25, 6.48, 5.58, n=22)
    Bs.box((ix, iy + 7.55, ZT + 0.008), (3.9, 4.9, 0.03), stone)
    for sx in (-1, 1):
        Bs.box((ix + sx * 2.12, iy + 7.55, ZT + 0.014), (0.26, 4.9, 0.04), light)

    # ghat stairs (+y) cutting down the drum to the water, flanked by stepped cheek walls + nosing strips
    y0, sw, sd, n_step = iy + 9.95, 3.2, 0.46, 7
    for i in range(n_step):
        top = ZT - (i + 1) * 0.17
        cy = y0 + (i + 0.5) * sd
        bottom = -1.0
        Bs.box((ix, cy, (top + bottom) / 2), (sw, sd, top - bottom), stone)
        Bs.box((ix, cy + sd / 2 - 0.09, top + 0.025), (sw, 0.18, 0.07), light)
        for sx in (-1, 1):
            cz = top + 0.32
            Bs.box((ix + sx * (sw / 2 + 0.22), cy, (cz + bottom) / 2),
                   (0.44, sd, cz - bottom), stone)
            if i % 2 == 0:
                Bs.box((ix + sx * (sw / 2 + 0.22), cy, cz + 0.04), (0.52, sd + 0.04, 0.09), light)
    Bs.box((ix, iy + 9.65, ZT - 0.02), (3.9, 1.1, 0.10), light)

    # waterline boulder clusters + damp moss cushions tucked cleanly around the drum
    smooth_map = {}
    rock_specs = ((22, 1.08), (46, 0.86), (142, 1.12), (166, 0.82), (198, 1.24), (226, 0.78),
                  (252, 1.08), (292, 0.92), (322, 1.20), (346, 0.80))
    for deg, s in rock_specs:
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        px, py = ix + 12.48 * ca, iy + 11.48 * sa
        _boulder(Bs, dark, (px, py, 0.04), 0.88 * s, 0.74 * s, 0.56 * s, rng, smooth_map)
        # flanking lower river stone
        off_a = a + rng.choice((-1.0, 1.0)) * rng.uniform(0.06, 0.10)
        _boulder(Bs, stone, (ix + 12.78 * math.cos(off_a), iy + 11.78 * math.sin(off_a), -0.02),
                 0.54 * s, 0.46 * s, 0.38 * s, rng, smooth_map)
        # moss-capped shoulder rock tucked inward against the drum course
        _boulder(Bs, mats["moss"] if deg % 60 < 35 else stone,
                 (px - 0.36 * ca, py - 0.36 * sa, 0.22),
                 0.56 * s, 0.50 * s, 0.36 * s, rng, smooth_map)
    for k in range(7):
        a = math.radians(12 + k * 50 + rng.uniform(-8, 8))
        if abs((a - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < 0.42:
            continue
        _boulder(Bs, mats["moss"], (ix + 12.32 * math.cos(a), iy + 11.32 * math.sin(a), -0.04),
                 0.98, 0.68, 0.30, rng, smooth_map)

    # ---- 2. plinth steps + plinths + sanctum
    Bs.box((ix, iy, (ZT + 1.36) / 2), (11.2, 9.2, 1.36 - ZT), light)
    _stairs(Bs, mats, ix, iy + 4.60, 3.9, ZT, 1.36, 3, 0.48, light, stone)
    Bs.box((ix, iy, (1.36 + 1.82) / 2), (8.9, 7.4, 1.82 - 1.36), stone)
    _stairs(Bs, mats, ix, iy + 3.70, 2.9, 1.36, 1.82, 2, 0.48, light, stone)
    Bs.box((ix, iy, (1.82 + 2.14) / 2), (6.4, 5.8, 2.14 - 1.82), light)
    _stairs(Bs, mats, ix, iy + 2.90, 2.5, 1.82, 2.14, 2, 0.42, light, stone)

    ZS = 2.14
    hx, hy = 2.45, 2.25
    Bp.box((ix, iy, ZS + 1.58), (2 * hx, 2 * hy, 3.16), white)                # sanctum walls 2.14..5.30
    Bp.box((ix, iy, ZS + 0.16), (2 * hx + 0.14, 2 * hy + 0.14, 0.32), red)    # brick dado
    Bp.box((ix, iy, ZS + 0.37), (2 * hx + 0.18, 2 * hy + 0.18, 0.10), timber)
    for sx in (-1, 1):
        for sy in (-1, 1):
            Bp.box((ix + sx * (hx - 0.12), iy + sy * (hy - 0.12), ZS + 1.58),
                   (0.38, 0.38, 3.16), red)
            Bp.box((ix + sx * (hx - 0.12), iy + sy * (hy - 0.12), ZS + 2.98),
                   (0.44, 0.44, 0.15), gold)
    Bp.box((ix, iy, 5.08), (2 * hx + 0.38, 2 * hy + 0.38, 0.22), timber)      # cornice under eave

    # front door (+y): red double leaf, gold frame, threshold, toran
    yf = iy + hy
    for sx in (-1, 1):
        Bp.box((ix + sx * 0.86, yf + 0.05, ZS + 1.28), (0.14, 0.20, 2.56), gold)
    Bp.box((ix, yf + 0.05, ZS + 2.62), (1.88, 0.22, 0.20), gold)
    Bp.box((ix, yf + 0.07, ZS + 0.06), (1.92, 0.28, 0.10), gold)
    Bp.box((ix, yf + 0.09, ZS + 1.22), (1.54, 0.09, 2.40), red)
    Bp.box((ix, yf + 0.14, ZS + 1.22), (0.045, 0.055, 2.34), gold)
    for sx in (-1, 1):
        Bp.box((ix + sx * 0.30, yf + 0.15, ZS + 1.16), (0.15, 0.06, 0.15), gold)
        Bp.box((ix + sx * 0.44, yf + 0.095, ZS + 0.85), (0.30, 0.045, 0.08), gold)
        Bp.box((ix + sx * 0.44, yf + 0.095, ZS + 1.62), (0.30, 0.045, 0.08), gold)
    Bp.box((ix, yf + 0.06, ZS + 2.84), (1.80, 0.10, 0.15), gold)             # toran lintel
    for k in range(5):
        Bp.box((ix - 0.60 + k * 0.30, yf + 0.08, ZS + 2.68), (0.11, 0.08, 0.20), gold)
    # front lit lattice windows flanking the door
    for sx in (-1, 1):
        _window(Bp, mats, ix + sx * 1.64, iy, ZS + 1.48, 0, hy, 0.72, 1.05, mats["winlit"], lattice=(1, 2))
    # side windows (+x / -x) and back window
    for side in (1, 3):
        _window(Bp, mats, ix, iy + 1.02, ZS + 1.45, side, hx, 0.66, 1.00, mats["winlit"], lattice=(1, 2))
        _window(Bp, mats, ix, iy - 1.02, ZS + 1.45, side, hx, 0.66, 1.00, mats["win"], lattice=(1, 2))
    _window(Bp, mats, ix, iy, ZS + 1.45, 2, hy, 0.80, 1.05, mats["win"], lattice=(1, 2))

    # ---- 3. stacked roof tiers with clerestories between (two tiers + taller canopy in "lush")
    lush = style == "lush"
    _roof(Br, Bp, mats, ix, iy, 5.30, 4.10, 1.72, 1.28, 0.26, 0.46, 1.55,
          n_struts=7, strut_drop=0.66, eave_bells=True)
    _clerestory(Bp, mats, ix, iy, 6.48, 1.52, 1.50, lit_sides=(0, 1, 3))
    _roof(Br, Bp, mats, ix, iy, 7.98, 2.85, 1.02, 1.00, 0.22, 0.36, 0.92,
          n_struts=5, strut_drop=0.46)
    if lush:
        z_fin = 8.98
    else:
        _clerestory(Bp, mats, ix, iy, 8.90, 0.92, 1.22, lit_sides=(0, 1, 3))
        _roof(Br, Bp, mats, ix, iy, 10.12, 1.78, 0.40, 0.92, 0.20, 0.30, 0.38,
              n_struts=4, strut_drop=0.34)
        z_fin = 11.02

    # gold finial: stepped base, ring stack, kalash, umbrella disc, ringed spire
    z = z_fin
    Bp.box((ix, iy, z + 0.09), (0.92, 0.92, 0.18), gold)
    z += 0.18
    Bp.box((ix, iy, z + 0.04), (0.66, 0.66, 0.08), gold)
    z += 0.08
    Bp.cone((ix, iy, z), 0.46, 0.34, 0.22, gold, 10)
    z += 0.22
    for (r0, r1, h) in ((0.36, 0.27, 0.15), (0.30, 0.21, 0.15), (0.24, 0.17, 0.15)):
        Bp.cone((ix, iy, z), r0, r1, h, gold, 10)
        z += h + 0.02
    Bp.cone((ix, iy, z), 0.17, 0.30, 0.26, gold, 10)
    z += 0.26
    Bp.cone((ix, iy, z), 0.30, 0.12, 0.22, gold, 10)
    z += 0.22
    Bp.box((ix, iy, z + 0.06), (0.14, 0.14, 0.14), gold)
    z += 0.12
    Bp.cone((ix, iy, z), 0.60, 0.17, 0.26, gold, 12)
    z += 0.26
    Bp.cone((ix, iy, z), 0.16, 0.05, 0.34, gold, 8)
    z += 0.34
    Bp.cone((ix, iy, z), 0.22, 0.12, 0.10, gold, 10)
    z += 0.10
    Bp.cone((ix, iy, z), 0.12, 0.03, 0.46, gold, 8)
    z += 0.46
    Bp.cone((ix, iy, z), 0.16, 0.08, 0.09, gold, 10)
    z += 0.09
    Bp.cone((ix, iy, z), 0.08, 0.0, 0.56, gold, 8)

    # ---- 4. dressing: side shrines, railing, lamps, flag poles + strings, trees, shrubs, boats
    _shrine(Bs, Bp, Br, mats, ix - 8.0, iy + 1.7, ZT)
    _shrine(Bs, Bp, Br, mats, ix + 8.0, iy + 1.7, ZT)
    if lush:
        _ring_wall(Bs, mats, ix, iy, ZT, ZT + 0.95, 11.22, 10.22, 11.58, 10.58, n=34)
        _slim_railing(Bs, mats, ix, iy, 11.40, 10.40, ZT + 0.95, n=36)
    else:
        _railing(Bs, Bp, mats, ix, iy, 11.0, 10.0, ZT)

    _lamp_post(Bs, Bp, mats, ix - 2.75, iy + 9.35, ZT, 1.25)
    _lamp_post(Bs, Bp, mats, ix + 2.75, iy + 9.35, ZT, 1.25)
    _lamp_post(Bs, Bp, mats, ix - 2.85, iy + 5.85, ZT, 1.35)
    _lamp_post(Bs, Bp, mats, ix + 2.85, iy + 5.85, ZT, 1.35)
    _lamp_post(Bs, Bp, mats, ix - 2.38, iy + 12.45, -0.45, 1.35, base=0.46)
    _lamp_post(Bs, Bp, mats, ix + 2.38, iy + 12.45, -0.45, 1.35, base=0.46)

    poles = []
    for (px, py, ph) in ((-8.2, 5.5, 7.8), (8.2, 5.5, 7.8), (-9.8, 0.4, 6.3), (9.8, 0.4, 6.3)):
        x, y = ix + px, iy + py
        Bs.box((x, y, ZT + 0.02), (0.62, 0.62, 0.44), stone)
        Bs.box((x, y, ZT + 0.24), (0.44, 0.44, 0.30), light)
        Bp.box((x, y, ZT + ph / 2), (0.15, 0.15, ph), timber)
        Bp.box((x, y, ZT + ph - 0.25), (0.23, 0.23, 0.10), gold)
        Bp.cone((x, y, ZT + ph), 0.15, 0.0, 0.42, gold, 6)
        poles.append((x, y, ZT + ph - 0.05))
    fcols = mats["flags"]
    _flag_string(Bp, Bd, mats, poles[0], (ix - 0.40, iy + 0.35, z_fin + 1.50), 0.55, 16, fcols, 1)
    _flag_string(Bp, Bd, mats, poles[1], (ix + 0.40, iy + 0.35, z_fin + 1.50), 0.55, 16, fcols, 2)
    _flag_string(Bp, Bd, mats, poles[2], (ix - 2.72, iy + 2.72, 8.34), 0.50, 13, fcols, 4)
    _flag_string(Bp, Bd, mats, poles[3], (ix + 2.72, iy + 2.72, 8.34), 0.50, 13, fcols, 5)

    # trees: "classic" = four clustered broadleaf + three tiered pines; "lush" = broadleaf canopy hiding
    # the lower two-tier pagoda + one tall palm (kept low so the gold finial peeks above the crown)
    if lush:
        _broadleaf(Bp, Bd, mats, ix - 8.4, iy - 4.3, ZT, 7.8, 11)
        _broadleaf(Bp, Bd, mats, ix + 8.5, iy - 4.0, ZT, 7.4, 12)
        _broadleaf(Bp, Bd, mats, ix + 2.2, iy - 8.2, ZT, 8.0, 13)
        _broadleaf(Bp, Bd, mats, ix - 4.2, iy - 7.6, ZT, 7.2, 14)
        _broadleaf(Bp, Bd, mats, ix - 10.2, iy + 0.4, ZT, 6.8, 15)
        _broadleaf(Bp, Bd, mats, ix + 10.0, iy - 0.6, ZT, 6.6, 16)
        _broadleaf(Bp, Bd, mats, ix - 0.6, iy - 9.2, ZT, 7.6, 17)
        _palm(Bp, Bd, mats, ix + 7.6, iy + 3.2, ZT, 10.4, 31)
    else:
        _broadleaf(Bp, Bd, mats, ix - 8.4, iy - 4.3, ZT, 6.4, 11)
        _broadleaf(Bp, Bd, mats, ix + 8.5, iy - 4.0, ZT, 5.9, 12)
        _broadleaf(Bp, Bd, mats, ix + 2.2, iy - 8.2, ZT, 6.6, 13)
        _broadleaf(Bp, Bd, mats, ix - 4.2, iy - 7.6, ZT, 5.4, 14)
        _pine(Bd, mats, ix + 5.8, iy - 7.2, ZT, 5.4, 21)
        _pine(Bd, mats, ix - 6.5, iy - 6.8, ZT, 5.0, 22)
        _pine(Bd, mats, ix + 10.1, iy - 1.7, ZT, 4.6, 23)

    # shrubs near the terrace edge and shrines
    for (sx, sy, sc, mm) in ((-9.5, 3.4, 0.95, mats["leaf2"]), (-10.0, 2.6, 0.70, mats["leaf"]),
                             (9.6, 3.3, 0.95, mats["leaf2"]), (10.1, 2.5, 0.68, mats["leaf"]),
                             (-4.6, 7.5, 0.85, mats["leaf"]), (-5.3, 7.0, 0.62, mats["leaf2"]),
                             (4.8, 7.6, 0.90, mats["leaf"]), (5.4, 7.0, 0.60, mats["leaf2"]),
                             (-6.3, 3.1, 0.72, mats["leaf2"]), (6.4, 3.2, 0.70, mats["leaf"])):
        _blob(Bd, mm, (ix + sx, iy + sy, ZT + 0.42 * sc), 1.05 * sc, 0.92 * sc, 0.72 * sc, rng, 0.16)
        _blob(Bd, mm, (ix + sx + 0.5 * sc, iy + sy - 0.1 * sc, ZT + 0.30 * sc),
              0.72 * sc, 0.66 * sc, 0.52 * sc, rng, 0.16)

    # moored unified proplib rowboats at the +y waterline steps
    blue_hull = fcols[0] if len(fcols) > 0 else mats["red"]
    yel_hull = fcols[4] if len(fcols) > 4 else mats["red"]
    _place_proplib_boat(Bs, Bp, Bd, mats, "rowboat_red", ix - 4.9, iy + 12.15, 72,
                        scale=0.86, hull_mat=mats["red"], smooth_map=smooth_map)
    _place_proplib_boat(Bs, Bp, Bd, mats, "rowboat", ix + 5.3, iy + 12.05, 108,
                        scale=0.86, hull_mat=blue_hull, smooth_map=smooth_map)
    _place_proplib_boat(Bs, Bp, Bd, mats, "rowboat_yellow", ix - 8.3, iy + 9.8, 35,
                        scale=0.86, hull_mat=yel_hull, smooth_map=smooth_map)

    objs = []
    for B in (Bs, Bp, Br, Bd):
        built = B.build()
        for ob in built:
            if ob.type == "MESH" and ob.data.materials:
                runs = smooth_map.get((id(B), ob.data.materials[0]))
                if runs:
                    polys = ob.data.polygons
                    for start, count in runs:
                        for idx in range(start, min(start + count, len(polys))):
                            polys[idx].use_smooth = True
                    ob.data.update()
        objs.extend(built)
    if add_point is not None:
        for (lx, ly, lz, energy) in ((0.0, 3.9, 3.3, 50.0), (0.0, 9.2, 2.2, 38.0), (0.0, 6.6, 2.7, 30.0)):
            ob = add_point(ix + lx, iy + ly, lz, "#ffc27a", energy, 0.5)
            if ob is not None:
                objs.append(ob)
    return objs

