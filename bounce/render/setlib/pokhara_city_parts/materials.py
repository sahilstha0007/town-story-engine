"""Shared kit materials + geometry helpers for pokhara_city parts."""
import math
import os

import bpy

from sets import mat, emit_mat, concrete_mat, grass_mat, tex_mat, pic_mat, hexcol
from nepalikit import materials as nep_mats
import pokhara_props
from . import palette

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", "..", ".."))


def rod(B, matl, p0, p1, w, h=None):
    """Oriented rectangular rod between two points (zero-gap sagging cords/wires)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    pad = min(0.03, ln * 0.1)
    a0 = (p0[0] - dx * pad, p0[1] - dy * pad, p0[2] - dz * pad)
    a1 = (p1[0] + dx * pad, p1[1] + dy * pad, p1[2] + dz * pad)
    sl = math.hypot(dy, dx)
    if sl < 1e-5:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = dy / sl, -dx / sl, 0.0
    ux = dy * sz - dz * sy
    uy = dz * sx - dx * sz
    uz = dx * sy - dy * sx
    sw, hw = w / 2.0, h / 2.0
    vs, fs = B.parts.setdefault(matl, ([], []))
    o = len(vs)
    for (px, py, pz) in (a0, a1):
        for (a, c) in ((-sw, -hw), (sw, -hw), (sw, hw), (-sw, hw)):
            vs.append((px + sx * a + ux * c, py + sy * a + uy * c, pz + sz * a + uz * c))
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fs.append(tuple(o + i for i in f))


def pic_safe(name, rel, strength=1.0):
    path = os.path.join(_ROOT, "assets", "textures", rel)
    if not os.path.exists(path):
        rel = "flow/23_sign_tea.jpg"
        if not os.path.exists(os.path.join(_ROOT, "assets", "textures", rel)):
            return mat(name + "_flat", "#e8b93a", 0.5)
    return pic_mat(name, rel, strength)


# ------------------------------------------------------------------ procedural detail helpers
# All texture lookups use object coordinates (batch geometry sits in world space), so scale is in metres.

def _bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _rebuild(name, two_sided=False):
    """Get-or-create a material with a clean node tree + one Principled BSDF."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not two_sided
    for key in ("hazed", "no_haze"):
        if key in m:
            del m[key]
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m, nt, b


def _noise(nt, scale=1.0, detail=2.0, rough=0.55, map_scale=None, loc=(0.0, 0.0, 0.0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vec = tc.outputs["Object"]
    if map_scale is not None or loc != (0.0, 0.0, 0.0):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = map_scale or (1.0, 1.0, 1.0)
        mp.inputs["Location"].default_value = loc
        nt.links.new(vec, mp.inputs["Vector"])
        vec = mp.outputs["Vector"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = rough
    nt.links.new(vec, nz.inputs["Vector"])
    return nz


def _color_ramp(nt, lo, hi, pos=(0.28, 0.72), source=None):
    rp = nt.nodes.new("ShaderNodeValToRGB")
    e = rp.color_ramp.elements
    e[0].position, e[1].position = pos
    e[0].color = (min(1.0, lo[0]), min(1.0, lo[1]), min(1.0, lo[2]), 1.0)
    e[1].color = (min(1.0, hi[0]), min(1.0, hi[1]), min(1.0, hi[2]), 1.0)
    if source is not None:
        nt.links.new(source, rp.inputs[0])
    return rp


def _tone_ramp(nt, base, var, pos=(0.28, 0.72), source=None):
    k0, k1 = 1.0 - var, 1.0 + var
    lo = (base[0] * k0, base[1] * k0, base[2] * k0)
    hi = (base[0] * k1, base[1] * k1, base[2] * k1)
    return _color_ramp(nt, lo, hi, pos, source)


def _gray_ramp(nt, lo, hi, pos=(0.30, 0.70), source=None):
    return _color_ramp(nt, (lo, lo, lo), (hi, hi, hi), pos, source)


def _mul_color(nt, b, color_socket, mult_socket):
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(color_socket, mix.inputs[6])
    nt.links.new(mult_socket, mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return mix


def _to_normal(nt, b, height_socket, strength, distance):
    """Bump node chained after any normal map already feeding the BSDF."""
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, bp.inputs["Height"])
    try:
        nlink = b.inputs["Normal"].links
        if nlink:
            src = nlink[0].from_socket
            nt.links.remove(nlink[0])
            nt.links.new(src, bp.inputs["Normal"])
    except (KeyError, IndexError):
        pass
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return bp


def _rough_var(nt, b, lo, hi, scale=1.4, map_scale=None):
    nz = _noise(nt, scale=scale, detail=2.0, rough=0.55, map_scale=map_scale)
    mp = nt.nodes.new("ShaderNodeMath")
    mp.operation = "MULTIPLY_ADD"
    nt.links.new(nz.outputs["Fac"], mp.inputs[0])
    mp.inputs[1].default_value = hi - lo
    mp.inputs[2].default_value = lo
    nt.links.new(mp.outputs[0], b.inputs["Roughness"])


def _grain_mat(name, color, rough=0.8, spec=0.25, var=0.14, nscale=1.0, nstretch=None,
               bump_scale=18.0, bump_strength=0.25, bump_dist=0.015, bump_stretch=None,
               two_sided=False, seed=0.0, rough_var=None, ramp_pos=(0.28, 0.72)):
    m, nt, b = _rebuild(name, two_sided)
    base = hexcol(color) if isinstance(color, str) else tuple(color)
    m.diffuse_color = base
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    loc = (seed, seed * 1.7, seed * 0.6)
    nz = _noise(nt, scale=nscale, detail=3.0, rough=0.6, map_scale=nstretch, loc=loc)
    nt.links.new(_tone_ramp(nt, base, var, pos=ramp_pos, source=nz.outputs["Fac"]).outputs["Color"],
                 b.inputs["Base Color"])
    bn = _noise(nt, scale=bump_scale, detail=2.0, rough=0.55, map_scale=bump_stretch, loc=loc)
    _to_normal(nt, b, bn.outputs["Fac"], bump_strength, bump_dist)
    if rough_var:
        _rough_var(nt, b, rough_var[0], rough_var[1], scale=1.1, map_scale=nstretch)
    return m


def _wood_mat(name, color, rough=0.7, var=0.22):
    """Vertical grain: noise compressed across X/Y and stretched along Z (poles, beams, trim)."""
    return _grain_mat(name, color, rough=rough, spec=0.2, var=var, nscale=1.0,
                      nstretch=(22.0, 22.0, 1.5), bump_scale=1.0,
                      bump_stretch=(60.0, 60.0, 2.0), bump_strength=0.75, bump_dist=0.022,
                      rough_var=(rough - 0.15, rough + 0.2), seed=1.3, ramp_pos=(0.40, 0.62))


def _sine(nt, axis, period, xy=False):
    """Sine of object-space coordinate (period in local units); returns the sine socket."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    src = sep.outputs[axis]
    if xy:
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        src = add.outputs[0]
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(src, mul.inputs[0])
    mul.inputs[1].default_value = 2.0 * math.pi / period
    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    nt.links.new(mul.outputs[0], sn.inputs[0])
    return sn.outputs[0]


def _remap01(nt, socket):
    mp = nt.nodes.new("ShaderNodeMath")
    mp.operation = "MULTIPLY_ADD"
    nt.links.new(socket, mp.inputs[0])
    mp.inputs[1].default_value = 0.5
    mp.inputs[2].default_value = 0.5
    return mp.outputs[0]


def _cloth(name, color, rough=0.9, two_sided=True, tone=1.0, weave=16.0, var_w=0.10, var_t=0.16,
           seed=0.0, bump_strength=0.34, bump_dist=0.018, panel=False):
    """Woven cloth: cross-thread weave (bump + thread shading) over a soft large-scale tone breakup.
    ``panel=True`` adds visible stitched ribs (~0.26 m) and panel seams (~1.0 m) in local X for awnings."""
    m, nt, b = _rebuild(name, two_sided)
    base = hexcol(color) if isinstance(color, str) else tuple(color)
    base = (min(1.0, base[0] * tone), min(1.0, base[1] * tone), min(1.0, base[2] * tone), 1.0)
    m.diffuse_color = base
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = 0.2
    except KeyError:
        pass
    loc = (seed, seed * 1.7, seed * 0.6)
    if panel:
        rib = _sine(nt, "X", 0.26)
        diag = _sine(nt, "X", 0.13, xy=True)
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(rib, add.inputs[0])
        nt.links.new(diag, add.inputs[1])
        half = nt.nodes.new("ShaderNodeMath")
        half.operation = "MULTIPLY"
        nt.links.new(add.outputs[0], half.inputs[0])
        half.inputs[1].default_value = 0.5
        h_out = half.outputs[0]
    else:
        # crossed threads: one long in X, periodic in Y/Z; one long in Y, periodic in X/Z
        w1 = _noise(nt, scale=1.0, detail=1.5, rough=0.5, map_scale=(0.45, weave, weave), loc=loc)
        w2 = _noise(nt, scale=1.0, detail=1.5, rough=0.5, map_scale=(weave, 0.45, weave),
                    loc=(loc[0] + 3.1, loc[1] + 1.7, loc[2]))
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(w1.outputs["Fac"], add.inputs[0])
        nt.links.new(w2.outputs["Fac"], add.inputs[1])
        half = nt.nodes.new("ShaderNodeMath")
        half.operation = "MULTIPLY"
        nt.links.new(add.outputs[0], half.inputs[0])
        half.inputs[1].default_value = 0.5
        h_out = half.outputs[0]
    weave_col = _tone_ramp(nt, base, var_w, pos=(0.30, 0.70), source=h_out)
    big = _noise(nt, scale=0.9, detail=3.0, rough=0.6, loc=loc)
    tone_ramp = _gray_ramp(nt, 1.0 - var_t, 1.0 + var_t, pos=(0.30, 0.70), source=big.outputs["Fac"])
    cur = _mul_color(nt, b, weave_col.outputs["Color"], tone_ramp.outputs["Color"]).outputs[2]
    if panel:
        rib_shade = _gray_ramp(nt, 0.90, 1.10, pos=(0.20, 0.80), source=_remap01(nt, rib))
        cur = _mul_color(nt, b, cur, rib_shade.outputs["Color"]).outputs[2]
        seam = _gray_ramp(nt, 0.66, 1.0, pos=(0.0, 0.16),
                          source=_remap01(nt, _sine(nt, "X", 1.05)))
        _mul_color(nt, b, cur, seam.outputs["Color"])
    _to_normal(nt, b, h_out, bump_strength, bump_dist)
    return m


def _paver_brick(nt, width=0.8, row=0.4, mortar=0.025):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    for k_, v_ in (("Color1", (1.0, 1.0, 1.0, 1.0)), ("Color2", (0.82, 0.82, 0.82, 1.0)),
                   ("Mortar", (0.0, 0.0, 0.0, 1.0)), ("Scale", 1.0), ("Brick Width", width),
                   ("Row Height", row), ("Mortar Size", mortar), ("Mortar Smooth", 0.2)):
        try:
            br.inputs[k_].default_value = v_
        except KeyError:
            pass
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    return br


def _augment_tex_mat(m, tone_amt=0.16, tone_scale=0.35, rough_range=(0.5, 1.0), bump_scale=18.0,
                     bump_strength=0.3, bump_dist=0.015):
    """Add large-scale tone breakup, roughness variation and an extra grain bump on top of a tex_mat."""
    nt = m.node_tree
    b = _bsdf(m)
    base_sock = None
    try:
        links = b.inputs["Base Color"].links
        if links:
            base_sock = links[0].from_socket
            nt.links.remove(links[0])
            nz = _noise(nt, scale=tone_scale, detail=3.0, rough=0.6)
            ramp = _gray_ramp(nt, 1.0 - tone_amt, 1.0 + tone_amt, pos=(0.30, 0.70),
                              source=nz.outputs["Fac"])
            _mul_color(nt, b, base_sock, ramp.outputs["Color"])
    except (KeyError, IndexError):
        pass
    if rough_range:
        _rough_var(nt, b, rough_range[0], rough_range[1], scale=1.2)
    bn = _noise(nt, scale=bump_scale, detail=2.0, rough=0.55)
    _to_normal(nt, b, bn.outputs["Fac"], bump_strength, bump_dist)
    return b


def _walk_mat():
    m = tex_mat("pct_walk", "concrete", tile=6.0, tint=palette.WALK_TINT, tint_mix=0.25,
                bright=1.0, rough=0.88, normal=0.55)
    b = _augment_tex_mat(m, tone_amt=0.18, tone_scale=0.45, rough_range=(0.50, 1.05),
                         bump_scale=24.0, bump_strength=0.28, bump_dist=0.012)
    nt = m.node_tree
    br = _paver_brick(nt)
    grout = _gray_ramp(nt, 0.55, 1.0, pos=(0.0, 0.28), source=br.outputs["Color"])
    try:
        src = b.inputs["Base Color"].links[0].from_socket
        nt.links.remove(b.inputs["Base Color"].links[0])
        _mul_color(nt, b, src, grout.outputs["Color"])
    except (KeyError, IndexError):
        pass
    _to_normal(nt, b, br.outputs["Color"], 0.45, 0.025)
    return m


def make_kit(lit):
    """Create the shared material kit for the set; returns the ``k`` dict."""
    NM = nep_mats("pct", real=True, detail=True)
    PM = pokhara_props.props_materials("pct_pkp")
    grass = grass_mat("pct_grass")

    road = tex_mat("pct_road", "asphalt", tile=10.0, tint=palette.ROAD_TINT, tint_mix=0.2,
                   bright=1.0, rough=0.85, normal=0.5)
    _augment_tex_mat(road, tone_amt=0.24, tone_scale=0.28, rough_range=(0.42, 1.05),
                     bump_scale=24.0, bump_strength=0.38, bump_dist=0.014)
    walk = _walk_mat()
    wood = _wood_mat("pct_wood", "#6b4423", rough=0.68, var=0.34)
    darkwood = _wood_mat("pct_darkwood", "#3a2415", rough=0.72, var=0.42)
    stone = tex_mat("pct_stone", "stone", tile=3.0, tint=palette.STONE_TINT, tint_mix=0.22,
                    bright=1.0, rough=0.88, normal=0.6)
    _augment_tex_mat(stone, tone_amt=0.20, tone_scale=0.5, rough_range=(0.62, 1.05),
                     bump_scale=26.0, bump_strength=0.28, bump_dist=0.014)
    slate = tex_mat("pct_slate_tex", "slate", tile=5.0, tint=palette.SLATE_TINT, tint_mix=0.3,
                    rough=0.8, normal=0.7)
    _augment_tex_mat(slate, tone_amt=0.18, tone_scale=0.65, rough_range=(0.55, 1.0),
                     bump_scale=22.0, bump_strength=0.28, bump_dist=0.012)
    white = _grain_mat("pct_white", "#e8e2d4", rough=0.82, var=0.10, nscale=0.8,
                       bump_scale=16.0, bump_strength=0.18, bump_dist=0.012)
    mark = _grain_mat("pct_mark", palette.MARK_TINT, rough=0.82, var=0.10, nscale=1.2,
                      bump_scale=30.0, bump_strength=0.15, bump_dist=0.008)
    lampglow = emit_mat("pct_lamp", palette.LAMP_GLOW, 1.8)
    wirem = mat("pct_wire", "#1c1c22", 0.7)

    # flags: woven cloth with per-flag tone/phase variation (blue, white, red, green, yellow)
    flag_tones = (0.92, 1.05, 0.96, 0.90, 1.04)
    flagm = [_cloth("pct_flag%d" % i, c, rough=0.9, two_sided=True, tone=flag_tones[i % 5],
                    weave=36.0, var_w=0.18, var_t=0.10, seed=2.1 + i * 1.37,
                    bump_strength=0.30, bump_dist=0.010)
             for i, c in enumerate(palette.FLAG)]

    # painted shop boards: soft paint mottling + fine plaster grain
    shopmats = [_grain_mat("pct_shop%d" % i, c, rough=0.8, var=0.12, nscale=1.4,
                           bump_scale=14.0, bump_strength=0.22, bump_dist=0.014, two_sided=False,
                           seed=0.6 + i * 1.9)
                for i, c in enumerate(palette.SHOP)]

    # awning canvas in PM: rebuild the pct_pkp_canvas_* materials in place as woven cloth
    for i, key in enumerate(("canvas_cream", "canvas_red", "canvas_teal", "canvas_blue", "canvas_white")):
        old = PM.get(key)
        if old is None:
            continue
        base = tuple(old.diffuse_color)
        PM[key] = _cloth(old.name, base, rough=0.88, two_sided=True, weave=16.0, var_w=0.12,
                         var_t=0.16, seed=0.7 + i * 1.9, bump_strength=0.65, bump_dist=0.030,
                         panel=True)

    # reuse the grained kit woods for prop timber too (awning trim, crates, furniture)
    PM["wood"] = wood
    PM["darkwood"] = darkwood

    return dict(lit=lit, NM=NM, PM=PM, grass=grass, road=road, walk=walk, wood=wood,
                darkwood=darkwood, stone=stone, slate=slate, white=white, mark=mark,
                lampglow=lampglow, wirem=wirem, flagm=flagm, shopmats=shopmats)
