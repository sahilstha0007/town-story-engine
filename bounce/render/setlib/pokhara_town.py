"""pokhara_town: full Phewa lakeside town (opt-in saved set, dusk look).

Instanced Newari/ghar/shop houses along the street rows, 220 instanced hill
houses on terraced slabs, lake + promenade + road + lanes + bazaar, ghat,
jetty, Tal Barahi pagoda island, grassy headlands, and the all-3D Himalaya
massif + layered foothills with a per-look procedural sky (himalaya.py).

Coords: x east, y north, z up; the lake is on the -y side.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

from sets import (Batch, mat, emit_mat, plane, point, concrete_mat, asphalt_mat,
                  tex_mat, pic_mat, pic_plane, box_tex_mat, lake_mat, tex_pick, hexcol,
                  _drive_socket)
from nepalikit import materials as nep_mats, ghar, far_house
from townkit import Template
import townplan
import proplib
import lifelib
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import tal_barahi
import pokhara_props
import himalaya
import himalaya_hills
from phewa import buoyancy as _phewa_buoyancy, cloth as _phewa_cloth, lake as _phewa_lake
from phewa import lightning as _phewa_lightning, particles as _phewa_particles, pbr as _phewa_pbr
from phewa import sky as _phewa_sky, vegetation as _phewa_vegetation
from phewa import town_ao as _town_ao, town_atmosphere as _town_atmosphere, town_bevel as _town_bevel
from phewa import town_kit as _town_kit, town_normal as _town_normal, town_props as _town_props
from phewa import town_roughness as _town_roughness, town_shadows as _town_shadows
from phewa import town_variation as _town_variation, town_weathering as _town_weathering
from phewa import mountain_atmosphere as _mountain_atmosphere, mountain_clouds as _mountain_clouds
from phewa import mountain_far_ranges as _mountain_far_ranges, mountain_finish as _mountain_finish
from phewa import mountain_forest as _mountain_forest, mountain_massif as _mountain_massif
from phewa import mountain_skyline as _mountain_skyline

SHORE_Y = townplan.SHORE_Y
TEMPLE = (-40.0, -95.0)
JETTY_X = -75.0


def _polyline_dist(x, y, pts):
    """Shortest horizontal distance from (x, y) to a polyline given as (x, y) points."""
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        u = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / l2))
        best = min(best, math.hypot(x - (ax + u * dx), y - (ay + u * dy)))
    return best


def _boat(name, x, y, yaw, z=-0.02):
    r = proplib.build(name)
    r.location = (x, y, z)
    r.rotation_euler = (0, 0, math.radians(yaw))
    return r


def _rod(B, matl, p0, p1, w, h=None):
    """Oriented rectangular rod between two world points (matches tal_barahi._rod)."""
    h = w if h is None else h
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    ln = math.sqrt(dx * dx + dy * dy + dz * dz)
    if ln < 1e-6:
        return
    dx, dy, dz = dx / ln, dy / ln, dz / ln
    # slight axial overlap so consecutive angled curve segments leave zero gaps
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


def _pic_card(name, loc, sx, sy, material, yaw_deg=0.0):
    """Vertical picture card rotated cleanly around Z (0:-Y, 90:+X, 180:+Y, -90:-X; unmirrored)."""
    ob = pic_plane(name, loc, sx, sy, material, flip=False)
    ob.rotation_euler = (math.radians(90), 0.0, math.radians(yaw_deg))
    return ob


def _ridge_mat(name, low, high, mottle, mottle_mix=0.45):
    """Smooth forested-hill shader: dark at the waterline, lighter/bluer at the crest, soft mottling."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 1.0
    try:
        b.inputs["Specular IOR Level"].default_value = 0.0
    except KeyError:
        pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, hexcol(low)
    els[1].position, els[1].color = 1.0, hexcol(high)
    L(sep.outputs["Z"], ramp.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.045
    noise.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], noise.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.36
    mr.inputs["From Max"].default_value = 0.68
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = mottle_mix
    L(noise.outputs["Fac"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MIX"
    L(mr.outputs["Result"], mx.inputs[0])
    L(ramp.outputs["Color"], mx.inputs[6])
    mx.inputs[7].default_value = hexcol(mottle)
    L(mx.outputs[2], b.inputs["Base Color"])
    # subtle forested texture breakup so enclosing valley hills don't read plastic-smooth
    bnoise = nt.nodes.new("ShaderNodeTexNoise")
    bnoise.inputs["Scale"].default_value = 0.22
    bnoise.inputs["Detail"].default_value = 4.0
    bnoise.inputs["Roughness"].default_value = 0.65
    L(tc.outputs["Object"], bnoise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 1.4
    L(bnoise.outputs["Fac"], bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    m["no_haze"] = True
    return m


def _slope_mat(name):
    """Meadow/scrub hillside shader (3D path): grass + forest patches, contour terrace bands, mottle."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.96
    try:
        b.inputs["Specular IOR Level"].default_value = 0.15
    except KeyError:
        pass
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sy = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(pos, sy.inputs[0])

    def noise(scale, detail=3.0):
        n = nt.nodes.new("ShaderNodeTexNoise")
        L(pos, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        return n.outputs["Fac"]

    def ramp(fac, stops):
        r = nt.nodes.new("ShaderNodeValToRGB")
        els = r.color_ramp.elements
        els[0].position, els[0].color = stops[0][0], hexcol(stops[0][1])
        els[1].position, els[1].color = stops[-1][0], hexcol(stops[-1][1])
        for p, c in stops[1:-1]:
            e = els.new(p)
            e.color = hexcol(c)
        L(fac, r.inputs[0])
        return r.outputs["Color"]

    def mix(fac, a, c):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        if isinstance(fac, float):
            n.inputs[0].default_value = fac
        else:
            L(fac, n.inputs[0])
        n.inputs[6].default_value = hexcol(a) if isinstance(a, str) else (0, 0, 0, 1)
        n.inputs[7].default_value = hexcol(c) if isinstance(c, str) else (0, 0, 0, 1)
        if not isinstance(a, str):
            L(a, n.inputs[6])
        if not isinstance(c, str):
            L(c, n.inputs[7])
        return n.outputs[2]

    big = noise(0.0105, 4.0)
    col = ramp(big, [(0.36, "#465c38"), (0.50, "#6a7f4e"), (0.64, "#8a8c5a")])
    scrub = nt.nodes.new("ShaderNodeMapRange")
    L(noise(0.028, 3.0), scrub.inputs["Value"])
    scrub.inputs["From Min"].default_value = 0.42
    scrub.inputs["From Max"].default_value = 0.64
    scrub.inputs["To Min"].default_value = 0.0
    scrub.inputs["To Max"].default_value = 0.55
    col = mix(scrub.outputs["Result"], col, "#2f4630")
    # contour terrace bands every ~11 m in y
    terr = nt.nodes.new("ShaderNodeMath")
    terr.operation = "MULTIPLY"
    L(sy.outputs["Y"], terr.inputs[0])
    terr.inputs[1].default_value = 0.55
    sn = nt.nodes.new("ShaderNodeMath")
    sn.operation = "SINE"
    L(terr.outputs[0], sn.inputs[0])
    tr = nt.nodes.new("ShaderNodeMapRange")
    L(sn.outputs[0], tr.inputs["Value"])
    tr.inputs["From Min"].default_value = -0.6
    tr.inputs["From Max"].default_value = 1.0
    tr.inputs["To Min"].default_value = 0.0
    tr.inputs["To Max"].default_value = 0.22
    col = mix(tr.outputs["Result"], col, "#3d5236")
    fine = nt.nodes.new("ShaderNodeMapRange")
    L(noise(0.16, 3.0), fine.inputs["Value"])
    fine.inputs["From Min"].default_value = 0.35
    fine.inputs["From Max"].default_value = 0.65
    fine.inputs["To Min"].default_value = 0.0
    fine.inputs["To Max"].default_value = 0.40
    col = mix(fine.outputs["Result"], col, "#a3a26a")
    L(col, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 1.2
    L(noise(0.55, 3.0), bump.inputs["Height"])
    L(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _hill_pt(cx, cy, rx, ry, h, seed, t, a):
    wob = 1.0 + (0.10 * math.sin(3 * a + seed) + 0.06 * math.sin(5 * a + 2 * seed)) * t
    return (cx + math.cos(a) * rx * t * wob, cy + math.sin(a) * ry * t * wob,
            h * (1.0 - t ** 1.6) - (2.0 if t >= 0.999 else 0.0))


def _hill(name, cx, cy, rx, ry, h, seed, matl, rings=5, seg=20):
    """Low-poly dome headland (base at z=-2 sits in the lake)."""
    verts = [(cx, cy, h)]
    for ring in range(1, rings + 1):
        for s in range(seg):
            verts.append(_hill_pt(cx, cy, rx, ry, h, seed, ring / rings, 2 * math.pi * s / seg))
    faces = [(0, 1 + s, 1 + (s + 1) % seg) for s in range(seg)]
    for ring in range(rings - 1):
        a0, b0 = 1 + ring * seg, 1 + (ring + 1) * seg
        for s in range(seg):
            s2 = (s + 1) % seg
            faces.append((a0 + s, b0 + s, b0 + s2, a0 + s2))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    me.materials.append(matl)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def _bank_strip(name, xs, ya, yb, z, material, rows=1):
    """Quad strip following the shaped lake-side shoreline between y=ya(x, sy) and y=yb(x, sy)."""
    sy = _phewa_lake.shore_y(xs)
    n = len(xs)
    verts = []
    for r in range(rows + 1):
        f = r / float(rows)
        for i, x in enumerate(xs):
            a, b = ya(x, sy[i]), yb(x, sy[i])
            verts.append((float(x), float(a + (b - a) * f), z))
    faces = [(r * n + i, r * n + i + 1, (r + 1) * n + i + 1, (r + 1) * n + i)
             for r in range(rows) for i in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    return bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def _shaped_lake_banks(grass, sand, wetsand):
    """Curved bays / rocky points / tree-lined banks on both sides, |x| 180..SHORE_BANK_END."""
    half = _phewa_lake.SHORE_TOWN_HALF
    end = _phewa_lake.SHORE_BANK_END
    for sgn, tag in ((-1.0, "w"), (1.0, "e")):
        span = [sgn * (half + (end - half) * i / 124.0) for i in range(125)]
        xs = span if sgn > 0 else span[::-1]
        _bank_strip("town_bank_grass_" + tag, xs, lambda x, sy: sy + 2.4, lambda x, sy: 300.0,
                    0.012, grass, rows=5)
        _bank_strip("town_bank_sand_" + tag, xs, lambda x, sy: sy + 0.7, lambda x, sy: sy + 3.0,
                    0.024, sand)
        _bank_strip("town_bank_wet_" + tag, xs, lambda x, sy: sy - 0.55, lambda x, sy: sy + 0.8,
                    0.028, wetsand)


_SKY_PALETTES = {
    # horizon, lower-mid, mid, upper, zenith, cloud tint, cloud lo, cloud hi, strength
    "dusk": ("#e6aa90", "#dfa092", "#a68598", "#636283", "#2f3557", "#f0b8a2", 0.34, 1.15),
    "morning": ("#ffd6b0", "#ffc0a4", "#e2a8b2", "#a99ac9", "#6279ae", "#ffe0cc", 0.30, 1.05),
    "day": ("#d6ecfa", "#b6dcf6", "#83baec", "#4a8edc", "#255fae", "#ffffff", 0.22, 1.00),
    "night": ("#1a2c4c", "#12223e", "#0b1830", "#081324", "#040b18", "#2b3f61", 0.28, 0.70),
}


def _sky_world(lk, strength=None):
    """360-degree procedural sky gradient on camera rays only (lighting background untouched).

    Palette is picked from the look name (dusk/morning/day/night); dusk keeps a twilight mauve/rose/peach
    horizon so town, bazaar, lake, and north views all share the same 3D sky.
    """
    name = str(lk.get("name", "dusk")) if isinstance(lk, dict) else "dusk"
    pal = _SKY_PALETTES.get(name, _SKY_PALETTES["dusk"])
    c0, c1, c2, c3, c4, cloud_col, cl_hi, st = pal
    strength = st if strength is None else strength
    w = bpy.context.scene.world
    if not w or not w.use_nodes:
        return
    nt = w.node_tree
    L = nt.links.new
    for n in nt.nodes:
        if n.type != "MIX_SHADER" or not n.inputs[2].links:
            continue
        lk_ = n.inputs[2].links[0]
        if lk_.from_node.type != "BACKGROUND":
            continue
        bg = lk_.from_node
        for ln in list(bg.inputs["Color"].links):
            nt.links.remove(ln)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        L(tc.outputs["Generated"], sep.inputs[0])
        # elevation ramp: horizon glow -> lower band -> mid -> upper -> zenith
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        els = ramp.color_ramp.elements
        els[0].position, els[0].color = 0.00, hexcol(c0)
        els[1].position, els[1].color = 0.52, hexcol(c4)
        for pos, col in ((0.055, c1), (0.14, c2), (0.28, c3)):
            e = els.new(pos)
            e.color = hexcol(col)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = -0.02
        mr.inputs["From Max"].default_value = 0.58
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 0.55
        L(sep.outputs["Z"], mr.inputs["Value"])
        L(mr.outputs["Result"], ramp.inputs[0])
        # soft stretched cloud wisps in the low/mid sky band
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.6, 1.6, 9.5)
        L(tc.outputs["Generated"], mp.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 3.2
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.58
        L(mp.outputs["Vector"], nz.inputs["Vector"])
        cm = nt.nodes.new("ShaderNodeMapRange")
        cm.interpolation_type = "SMOOTHSTEP"
        cm.clamp = True
        cm.inputs["From Min"].default_value = 0.50
        cm.inputs["From Max"].default_value = 0.74
        cm.inputs["To Min"].default_value = 0.0
        cm.inputs["To Max"].default_value = cl_hi
        L(nz.outputs["Fac"], cm.inputs["Value"])
        band_lo = nt.nodes.new("ShaderNodeMapRange")
        band_lo.clamp = True
        band_lo.inputs["From Min"].default_value = 0.03
        band_lo.inputs["From Max"].default_value = 0.11
        L(sep.outputs["Z"], band_lo.inputs["Value"])
        band_hi = nt.nodes.new("ShaderNodeMapRange")
        band_hi.clamp = True
        band_hi.inputs["From Min"].default_value = 0.36
        band_hi.inputs["From Max"].default_value = 0.16
        L(sep.outputs["Z"], band_hi.inputs["Value"])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        L(band_lo.outputs["Result"], m1.inputs[0])
        L(band_hi.outputs["Result"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        L(cm.outputs["Result"], m2.inputs[0])
        L(m1.outputs[0], m2.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MIX"
        L(m2.outputs[0], mx.inputs[0])
        L(ramp.outputs["Color"], mx.inputs[6])
        mx.inputs[7].default_value = hexcol(cloud_col)
        L(mx.outputs[2], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = strength
        break


def _dusk_sky_world(strength=1.15):
    """Backward-compatible dusk entry point (other Pokhara sets import this)."""
    _sky_world({"name": "dusk"}, strength)


def _glint_material(name, rel="flow/15_glint_strip.jpg", strength=1.0, alpha=0.30):
    """Sun-glitter card: keeps only bright gold glint pixels of the Flow strip, fades all four UV edges,
    and shimmers with a frame-driven noise. Never hazed."""
    path = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "assets", "textures", rel))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol("#ffd79a")
    em.inputs["Strength"].default_value = strength * 1.4
    _drive_socket(em.inputs["Strength"], None, "%g*(1+0.10*sin(frame*0.10))" % (strength * 1.4))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    L(tc.outputs["UV"], tex.inputs["Vector"])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    L(tex.outputs["Color"], bw.inputs[0])
    mask = nt.nodes.new("ShaderNodeMapRange")
    mask.interpolation_type = "SMOOTHSTEP"
    L(bw.outputs["Val"], mask.inputs["Value"])
    mask.inputs["From Min"].default_value = 0.16
    mask.inputs["From Max"].default_value = 0.55
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["UV"], sep.inputs[0])

    def fade(val_sock, a, b, flip=False):
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        L(val_sock, mr.inputs["Value"])
        mr.inputs["From Min"].default_value = a
        mr.inputs["From Max"].default_value = b
        if flip:
            mr.inputs["To Min"].default_value = 1.0
            mr.inputs["To Max"].default_value = 0.0
        return mr

    f = mask.outputs["Result"]
    for mr in (fade(sep.outputs[0], 0.0, 0.14), fade(sep.outputs[0], 0.86, 1.0, True),
               fade(sep.outputs[1], 0.0, 0.18), fade(sep.outputs[1], 0.82, 1.0, True)):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L(f, mul.inputs[0])
        L(mr.outputs["Result"], mul.inputs[1])
        f = mul.outputs[0]
    mp = nt.nodes.new("ShaderNodeMapping")
    L(tc.outputs["UV"], mp.inputs["Vector"])
    _drive_socket(mp.inputs["Location"], 0, "frame*0.012")
    _drive_socket(mp.inputs["Location"], 1, "-frame*0.005")
    shim = nt.nodes.new("ShaderNodeTexNoise")
    shim.inputs["Scale"].default_value = 5.0
    shim.inputs["Detail"].default_value = 2.0
    L(mp.outputs["Vector"], shim.inputs["Vector"])
    smr = nt.nodes.new("ShaderNodeMapRange")
    L(shim.outputs["Fac"], smr.inputs["Value"])
    smr.inputs["From Min"].default_value = 0.35
    smr.inputs["From Max"].default_value = 0.65
    smr.inputs["To Min"].default_value = 0.55
    smr.inputs["To Max"].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    L(f, mul.inputs[0])
    L(smr.outputs["Result"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    L(mul.outputs[0], mul2.inputs[0])
    mul2.inputs[1].default_value = alpha
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    L(mul2.outputs[0], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m["no_haze"] = True
    return m


def _uv_plane(name, x0, y0, x1, y1, z, material):
    """Flat horizontal quad with 0..1 UVs (glint cards lying on the lake)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.polygons[0].loop_indices, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        uvl.data[li].uv = uv
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(ob, a, False)
        except Exception:
            pass
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hill_path(PM, stone, lightstone, seed=0):
    """Winding paved stone hill footpath with continuous stone steps along townplan.hill_path_points().

    Each tread overlaps its uphill/downhill neighbours and extends down into the slope; side retaining
    walls on the first leg and low kerbs higher up are continuous overlapping stringers, with lantern
    bollards along the way.
    """
    pts = townplan.hill_path_points()
    width = townplan.HILL_PATH_WIDTH
    B = Batch("town_hill_path")
    stations = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg_len = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(round(seg_len / 1.1)))
        for i in range(n):
            u = i / float(n)
            stations.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u))
    stations.append(pts[-1])
    nst = len(stations)
    tangents = []
    for i, (x, y) in enumerate(stations):
        if i == 0:
            tx, ty = stations[1][0] - x, stations[1][1] - y
        elif i == nst - 1:
            tx, ty = x - stations[i - 1][0], y - stations[i - 1][1]
        else:
            tx, ty = stations[i + 1][0] - stations[i - 1][0], stations[i + 1][1] - stations[i - 1][1]
        tl = math.hypot(tx, ty) or 1.0
        tangents.append((tx / tl, ty / tl))
    for i, (x, y) in enumerate(stations):
        tx, ty = tangents[i]
        nx, ny = -ty, tx
        yaw = math.degrees(math.atan2(ty, tx))
        if i < nst - 1:
            step = math.hypot(stations[i + 1][0] - x, stations[i + 1][1] - y)
        else:
            step = math.hypot(x - stations[i - 1][0], y - stations[i - 1][1])
        seg_l = max(1.45, step * 1.32)  # overlap neighbours so bends and risers never open a gap
        # top clears the undulating terrain over its own footprint (the overlap zone is under the next tread)
        top_z = max(townplan.hill_z(x + nx * ox + tx * ot, y + ny * ox + ty * ot)
                    for ox in (-width / 2.0, 0.0, width / 2.0)
                    for ot in (-step * 0.5, 0.0, step * 0.5))
        top_z += 0.02 + 0.08 * min(1.0, i / 4.0)  # flush at the foot, full clearance higher up
        B.box((x, y, top_z - 0.80), (seg_l, width, 1.60), stone, yaw=yaw)
        if y < 164.0:
            rise = 0.28 * min(1.0, (i + 1) / 4.0)  # wall emerges flush at the foot
            for sgn in (-1.0, 1.0):
                ex, ey = x + sgn * nx * (width / 2.0 + 0.22), y + sgn * ny * (width / 2.0 + 0.22)
                mat_w = lightstone if ((i // 3) + (sgn > 0)) % 2 == 0 else stone
                B.box((ex, ey, top_z + rise - 0.90), (seg_l * 1.04, 0.46, 1.80), mat_w, yaw=yaw)
        else:
            for sgn in (-1.0, 1.0):
                ex, ey = x + sgn * nx * (width / 2.0 + 0.15), y + sgn * ny * (width / 2.0 + 0.15)
                mat_k = lightstone if ((i // 2) + (sgn > 0)) % 3 == 0 else stone
                B.box((ex, ey, top_z + 0.14 - 0.70), (seg_l * 1.04, 0.36, 1.40), mat_k, yaw=yaw)
        if i % 9 == 3:
            sgn = -1.0 if (i // 9) % 2 else 1.0
            lx, ly = x + sgn * nx * (width / 2.0 + 1.05), y + sgn * ny * (width / 2.0 + 1.05)
            pokhara_props.lantern_bollard(B, PM, lx, ly, z=townplan.hill_z(lx, ly) - 0.04,
                                          yaw=0.0, seed=seed + i)
    return B.build()


def build(rng, lk):
    lifelib.clear()
    look_name = lk.get("name", "dusk")
    lit = look_name in ("dusk", "night")
    NM = nep_mats("town", real=True, detail=True)
    PM = pokhara_props.props_materials("town_pkp")
    # Match _ridge_mat: keep distant tree canopies/bark out of dusk_real peach haze so hills stay cool forest green.
    for _pk in ("pine_a", "pine_b", "leaf_dark", "leaf_mid", "leaf_sun", "bark"):
        PM[_pk]["no_haze"] = True
    # Dusk foliage: lift the very dark legacy greens so hillside trees read dark-green instead of black
    for _pk, _col in (("leaf_dark", "#2c4d38"), ("leaf_mid", "#3f6645"), ("leaf_sun", "#5a7c4b"),
                      ("pine_a", "#214030"), ("pine_b", "#2c543d"), ("bark", "#64503d")):
        pokhara_props.recolor(PM, _pk, _col)

    # ---- materials
    w = lk.get("water", {})
    water = lake_mat("town_lake", deep=w.get("deep", "#07161f"), shallow=w.get("shallow", "#0f2c36"),
                     rough_far=w.get("rough_far", 0.04), rough_near=w.get("rough_near", 0.22),
                     shore_y=SHORE_Y, bump=w.get("bump", 0.11), wind=w.get("wind", 1.0),
                     breeze=w.get("breeze", "#1d3d47"), breeze_rough=w.get("breeze_rough", (0.18, 0.32)),
                     fine=w.get("fine", 0.30), animate=w.get("animate", True))
    # Haze must not wash the lake toward beige at the far shore (apply_haze runs in sets.finish after build).
    water["no_haze"] = True
    grass = tex_mat("town_grass", "grass", tile=8.0, tint="#7c8f5e", tint_mix=0.38, bright=1.0, rough=0.95,
                    normal=0.5)
    sand = box_tex_mat("town_sand", "pebbles", tile=4.5, tint="#d6bf96", tint_mix=0.38, bright=1.08, rough=0.9,
                       normal=0.35, rough_tex=True)
    wetsand = box_tex_mat("town_wetsand", "pebbles", tile=4.5, tint="#7b6a55", tint_mix=0.50, bright=0.82,
                          rough=0.32, normal=0.22, rough_tex=True)
    st_k, st_m = tex_pick("flow/65_stonepave", "stone", 0.12, 0.22)
    stone = box_tex_mat("town_stone", st_k, tile=3.6, tint="#a39c90", tint_mix=st_m, rough=0.88, normal=0.6,
                        grime=0.35, grime_height=1.2, rough_tex=True)
    ls_k, ls_m = tex_pick("flow/65_stonepave", "stone", 0.42, 0.42)
    lightstone = box_tex_mat("town_lightstone", ls_k, tile=2.8, tint="#c7bda9", tint_mix=ls_m, bright=1.08,
                             rough=0.86, normal=0.5, rough_tex=True)
    wood = box_tex_mat("town_wood", "wood", tile=2.4, tint="#77502e", tint_mix=0.45, rough=0.72, normal=0.45,
                       grime=0.18, grime_height=0.8)
    darkwood = box_tex_mat("town_darkwood", "wood", tile=2.2, tint="#3c2716", tint_mix=0.68, rough=0.68,
                           normal=0.45)
    tn_k, tn_m = tex_pick("flow/62_tin_rust", "tin", 0.08, 0.50)
    tin = box_tex_mat("town_tin", tn_k, tile=2.0, tint="#7c8896", tint_mix=tn_m, bright=0.82, rough=0.5,
                      normal=0.5, metal=0.3, spec=0.55, rough_tex=True)
    gold = mat("town_gold", "#dfb040", 0.24, spec=0.85)
    leaf = mat("town_leaf", "#0f2e22", 0.92, spec=0.15)
    leaf2 = mat("town_leaf2", "#183e2b", 0.92, spec=0.15)
    hillm = _ridge_mat("town_hill", "#1a2328", "#2c3a3a", "#223033", 0.55)
    trunkm = box_tex_mat("town_trunk", "wood", tile=1.2, tint="#3c2a1c", tint_mix=0.75, rough=0.9, normal=0.45)
    road = asphalt_mat("town_road")
    paint = mat("town_paintline", "#e8e2d2", 0.80)
    drainm = mat("town_drain", "#2b3036", 0.65, spec=0.45)
    puddle_m = mat("town_puddle", "#233340", 0.06, spec=0.95)
    pk_k, pk_m = tex_pick("flow/65_stonepave", "stone", 0.40, 0.40)
    pave = box_tex_mat("town_pave", pk_k, tile=2.6, tint="#8d8375", tint_mix=pk_m, bright=0.78,
                       rough=0.90, normal=0.55, rough_tex=True)
    kerb = concrete_mat("town_kerb", tint="#d8d2c6")
    tactile = mat("town_tactile", "#d8b24a", 0.75)
    lampglow = emit_mat("town_lamp", "#ffc27a", 3.0)
    wallmap = {"brick": NM["brick"], "slate": NM["slate"], "ochre": NM["ochre"],
               "tile": NM["tile"], "white": NM["white"], "tin": tin}

    # ---- ground + water
    plane("town_lake", *townplan.LAKE, 0.02, water)
    plane("town_ground", -180, SHORE_Y, 180, 260, 0.0, grass)
    plane("town_sand", -180, SHORE_Y - 0.2, 180, SHORE_Y + 1.8, 0.024, sand)
    plane("town_wetsand", -180, SHORE_Y - 0.6, 180, SHORE_Y + 0.5, 0.028, wetsand)
    _shaped_lake_banks(grass, sand, wetsand)
    plane("town_prom", *townplan.PROMENADE, 0.040, pave)
    plane("town_road", *townplan.ROAD, 0.045, road)
    plane("town_foot", *townplan.FOOTPATH, 0.042, pave)
    plane("town_bazaar", *townplan.BAZAAR, 0.043, stone)
    plane("town_ghat_apron", -22.0, -7.0, 22.0, -5.5, 0.055, lightstone)
    for cx in townplan.LANES:
        h = townplan.LANE_WIDTH / 2.0
        plane("town_lane", cx - h, townplan.LANE_Y0, cx + h, townplan.LANE_Y1, 0.038, pave)
    _hb = townplan.HARLEY_BAY
    plane("town_harley_bay", _hb[0], _hb[1], _hb[2], _hb[3], 0.046, pave)

    # subtle waterline foam along the lake shore (matches pokhara_ambience S04 polish)
    _foam = bpy.data.materials.new("town_shore_foam")
    _foam.use_nodes = True
    _fnt = _foam.node_tree
    _fnt.nodes.clear()
    _fL = _fnt.links.new
    _fout = _fnt.nodes.new("ShaderNodeOutputMaterial")
    _fem = _fnt.nodes.new("ShaderNodeEmission")
    _fem.inputs["Color"].default_value = hexcol("#d5e6e2")
    _fem.inputs["Strength"].default_value = 0.42
    _fgeo = _fnt.nodes.new("ShaderNodeNewGeometry")
    _fn = _fnt.nodes.new("ShaderNodeTexNoise")
    _fn.inputs["Scale"].default_value = 2.8
    _fn.inputs["Detail"].default_value = 3.0
    _fn.inputs["Roughness"].default_value = 0.6
    _fL(_fgeo.outputs["Position"], _fn.inputs["Vector"])
    _fmr = _fnt.nodes.new("ShaderNodeMapRange")
    _fmr.interpolation_type = "SMOOTHSTEP"
    _fmr.inputs["From Min"].default_value = 0.42
    _fmr.inputs["From Max"].default_value = 0.66
    _fmr.inputs["To Max"].default_value = 0.30
    _fL(_fn.outputs["Fac"], _fmr.inputs["Value"])
    _fmix = _fnt.nodes.new("ShaderNodeMixShader")
    _ftr = _fnt.nodes.new("ShaderNodeBsdfTransparent")
    _fL(_fmr.outputs["Result"], _fmix.inputs[0])
    _fL(_ftr.outputs[0], _fmix.inputs[1])
    _fL(_fem.outputs[0], _fmix.inputs[2])
    _fL(_fmix.outputs[0], _fout.inputs["Surface"])
    try:
        _foam.surface_render_method = "BLENDED"
    except Exception:
        pass
    _foam["no_haze"] = True
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0.0, SHORE_Y - 0.15, 0.048))
    _fob = bpy.context.object
    _fob.name = "town_shore_foam"
    _fob.data.materials.append(_foam)
    _fob.scale = (210.0, 0.55, 1.0)
    for _a in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        try:
            setattr(_fob, _a, False)
        except Exception:
            pass

    # ---- far Himalaya: all-3D massif + layered foothills, per-look sky, lake reflection
    _bd_root = bpy.data.objects.new("town_backdrop", None)
    _bd_root.empty_display_type = "PLAIN_AXES"
    _bd_root.empty_display_size = 1.0
    bpy.context.scene.collection.objects.link(_bd_root)
    _him_objs = list(himalaya.build() or ())
    # shortcut: DEM mesh is ~720k tris for a distant backdrop; collapse to 22% to stay in the town tri budget
    _dem = bpy.data.objects.get("him_machhapuchhre")
    if _dem is not None and _dem.type == "MESH":
        _mod = _dem.modifiers.new("town_lod", "DECIMATE")
        _mod.ratio = 0.22
        _mod.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        _dg = bpy.context.evaluated_depsgraph_get()
        _new_me = bpy.data.meshes.new_from_object(_dem.evaluated_get(_dg))
        _old_me = _dem.data
        _dem.modifiers.clear()
        _dem.data = _new_me
        _new_me.name = _old_me.name
        # the old flat procedural foothill/mid bands are superseded by the textured himalaya_hills bands
    _him_objs = [_ob for _ob in _him_objs if _ob.name not in ("him_foothills", "him_mid")]
    for _old in ("him_foothills", "him_mid"):
        _ob = bpy.data.objects.get(_old)
        if _ob is not None:
            bpy.data.objects.remove(_ob, do_unlink=True)
    _him_objs += list(himalaya_hills.build() or ())
    # ---- mountain upgrade: far ranges, redesigned skyline, cloud veils, forest belt, surface passes
    _him_objs = [_ob for _ob in _him_objs if _ob is not None and getattr(_ob, "name", "") != "him_range"]
    _him_objs += list(_mountain_far_ranges.build(rng, lk) or ())
    _him_objs += list(_mountain_skyline.build(rng, lk) or ())
    _him_objs += list(_mountain_clouds.build(rng, lk) or ())
    _him_objs += list(_mountain_forest.build(rng, lk) or ())
    _mountain_massif.apply(lk)
    _mountain_atmosphere.apply(lk)
    _mountain_finish.apply(lk)
    for _ob in _him_objs:
        if _ob is not None and getattr(_ob, "parent", None) is None:
            _ob.parent = _bd_root
    _sky_world(lk)
    _lake_reflection()

    # ---- night extras: moon halo card + far-shore lights + junkiri (night_real look only)
    if look_name == "night":
        try:
            moon_m = pic_mat("town_moon", "flow/02b_moon_halo.png", 2.2)
            _pic_card("town_moon", (-789.0, -1900.0, 1508.0), 102.0, 102.0, moon_m, yaw_deg=0.0)
        except Exception:
            pass
        Bnl = Batch("town_night_lights")
        _warm = emit_mat("town_far_lights", "#ffd08a", 5.5)
        _junk = emit_mat("town_junkiri", "#e6ffa0", 4.0)
        _nr = random.Random(77)
        for i in range(46):
            lx = -900.0 + i * 40.0 + _nr.uniform(-10.0, 10.0)
            ly = -760.0 + _nr.uniform(-18.0, 18.0)
            lz = 1.4 + _nr.uniform(0.0, 3.4)
            Bnl.box((lx, ly, lz), (1.1, 1.1, 1.1), _warm)
        for i in range(48):
            jx = _nr.uniform(-130.0, 130.0)
            jy = _nr.uniform(SHORE_Y - 10.0, SHORE_Y - 1.0)
            jz = _nr.uniform(0.4, 2.6)
            Bnl.box((jx, jy, jz), (0.08, 0.08, 0.08), _junk)
        Bnl.build(shadows=False)

    # ---- near layer: grassy headlands closing both ends of the widened lake, with dark pines
    hills = [(-870.0, -140.0, 150.0, 125.0, 42.0, 5, 28), (-800.0, -330.0, 120.0, 95.0, 32.0, 9, 18),
             (-930.0, -360.0, 135.0, 110.0, 38.0, 4, 18), (870.0, -150.0, 145.0, 120.0, 40.0, 7, 24),
             (800.0, -340.0, 110.0, 92.0, 30.0, 3, 16)]
    hillm = _ridge_mat("town_hill_3d", "#0e181c", "#2b3c36", "#38452f", 0.50)
    for cx, cy, rx, ry, h, seed, _ in hills:
        _hill("town_hill", cx, cy, rx, ry, h, seed, hillm, rings=7, seg=26)
    # low grassy mounds on the land behind the side banks
    bank_hills = [(-360.0, 78.0, 95.0, 58.0, 15.0, 61, 10),
                  (-545.0, 64.0, 110.0, 72.0, 22.0, 63, 14),
                  (372.0, 82.0, 92.0, 56.0, 14.0, 65, 10),
                  (552.0, 68.0, 105.0, 70.0, 20.0, 67, 14)]
    for cx, cy, rx, ry, h, seed, _np in bank_hills:
        _hill("town_bank_hill", cx, cy, rx, ry, h, seed, hillm, rings=6, seg=22)
    Bhp = Batch("town_headland_pines")
    hr = random.Random(41)
    hp_idx = 0
    for cx, cy, rx, ry, h, seed, npines in hills + bank_hills:
        for k in range(npines * 2):
            t, a = hr.uniform(0.22, 0.78), hr.uniform(0.0, 2 * math.pi)
            x, y, z = _hill_pt(cx, cy, rx, ry, h, seed, t, a)
            sc = hr.uniform(1.3, 2.2)
            if k % 3 == 0:
                pokhara_props.broadleaf_tree(Bhp, PM, x, y, z - 0.5, scale=sc * 0.90, seed=2000 + hp_idx)
            else:
                pokhara_props.pine_tree(Bhp, PM, x, y, z - 0.5, scale=sc, seed=3000 + hp_idx)
            hp_idx += 1
    Bhp.build()

    # ---- ghat steps (x -22..22, promenade down to the water) + jetty + temple island
    Bg = Batch("town_ghat")
    for i in range(8):
        top = 0.32 - i * 0.075
        Bg.box((0.0, -7.1 - (i + 0.5) * 0.68, (top - 0.6) / 2.0), (44.0, 0.68, top + 0.6),
               stone if i % 2 else lightstone)
    Bg.build()
    # ghat trim: stepped stone coping cheeks, moss streaks, oil-lamp pillars, marigold pots
    moss_m = mat("town_ghat_moss", "#3d5228", 0.95, spec=0.15)
    terracotta_m = mat("town_ghat_pot", "#96512f", 0.82)
    Bgt = Batch("town_ghat_trim")
    for i in range(8):
        top = 0.32 - i * 0.075
        gy = -7.1 - (i + 0.5) * 0.68
        for sgn in (-1.0, 1.0):
            Bgt.box((sgn * 22.35, gy, (top + 0.16) / 2.0), (0.82, 0.72, top + 0.16),
                    lightstone if i % 2 else stone)
            # moss drape over alternating cheek tops + step nosings near the edges
            if i % 2 == 0:
                Bgt.box((sgn * 22.2, gy + 0.18, top + 0.17), (0.55, 0.30, 0.035), moss_m)
            if i in (1, 4, 6):
                Bgt.box((sgn * 15.5, gy - 0.24, top + 0.012), (5.2, 0.18, 0.02), moss_m)
        # moss streaks across central lower steps
        if i >= 4:
            Bgt.box(((-1.0 if i % 2 else 1.0) * 4.5, gy - 0.25, top + 0.012), (7.5, 0.16, 0.02), moss_m)
    for sgn in (-1.0, 1.0):
        for (py, ph) in ((-6.35, 1.62), (-12.35, 1.15)):
            Bgt.box((sgn * 23.05, py, 0.09), (0.56, 0.56, 0.18), stone)
            Bgt.box((sgn * 23.05, py, ph * 0.5), (0.38, 0.38, ph), lightstone)
            Bgt.box((sgn * 23.05, py, ph + 0.06), (0.50, 0.50, 0.12), stone)
            Bgt.box((sgn * 23.05, py, ph + 0.30), (0.26, 0.26, 0.36), lampglow)
            Bgt.box((sgn * 23.05, py, ph + 0.52), (0.46, 0.46, 0.08), stone)
        for px_ in (19.2, 15.0):
            Bgt.box((sgn * px_, -6.12, 0.19), (0.34, 0.34, 0.38), terracotta_m)
            Bgt.box((sgn * px_, -6.12, 0.50), (0.46, 0.46, 0.26), leaf)
            Bgt.box((sgn * px_, -6.12, 0.71), (0.38, 0.38, 0.18), NM["mari1"] if sgn > 0 else NM["mari2"])
    Bgt.build()

    Bj = Batch("town_jetty")
    for i in range(19):
        Bj.box((JETTY_X, -12.9 - i * 1.7, 0.46), (2.6, 1.62, 0.18), wood)
    for py in (-13.0, -18.0, -23.0, -28.0, -33.0, -38.0, -43.0):
        for px in (JETTY_X - 1.15, JETTY_X + 1.15):
            Bj.box((px, py, 0.25), (0.28, 0.28, 1.4), darkwood)
    Bj.box((JETTY_X + 1.05, -43.4, 2.05), (0.14, 0.14, 4.1), darkwood)
    Bj.box((JETTY_X + 0.75, -43.4, 3.95), (0.7, 0.08, 0.08), darkwood)
    Bj.box((JETTY_X + 0.42, -43.4, 3.82), (0.3, 0.26, 0.22), lampglow)
    for by_ in (-17.5, -22.0, -27.0, -32.5):
        for px in (JETTY_X - 1.12, JETTY_X + 1.12):
            Bj.box((px, by_, 0.66), (0.24, 0.24, 0.40), darkwood)
            Bj.box((px, by_, 0.89), (0.30, 0.30, 0.07), darkwood)
    Bj.build()
    point((JETTY_X + 0.42, -43.4, 3.7), "#ffc27a", 40, 0.5)

    # ---- Tal Barahi temple island: hand-built three-tier pagoda, terrace, shrines, flags, boats
    IX, IY = TEMPLE
    tal_pal = {
        "stone": stone, "lightstone": lightstone, "darkstone": mat("town_darkstone", "#4a463f", 0.92, spec=0.2),
        "gold": gold, "timber": NM["timber"], "white": NM["white"], "red": NM["red"], "win": NM["win"],
        "winlit": NM["winlit"], "slate": NM["slate"], "leaf": leaf, "leaf2": leaf2, "trunk": trunkm,
        "moss": mat("town_moss", "#3d5228", 0.95, spec=0.15), "lampglow": lampglow,
        "flags": [NM["blue"], NM["white"], NM["red"], NM["green"], NM["mari1"], NM["mari2"]],
    }
    # modestly enlarge the island/pagoda so it reads huge in the wide ghat reveal and hill overlook
    _temple_s = 1.22
    for _ob in tal_barahi.build(IX, IY, tal_pal,
                                add_point=lambda x, y, z, c, e, r: point((x, y, z), c, e, r),
                                style="lush") or ():
        _m = _ob.matrix_world.copy()
        _ob.matrix_world = (Matrix.Translation((IX, IY, 0.0)) @ Matrix.Scale(_temple_s, 4)
                            @ Matrix.Translation((-IX, -IY, 0.0)) @ _m)

    # ---- boats: moored by jetty/ghat + a few out on the lake (foreground life)
    kinds = ("rowboat", "rowboat_red", "rowboat_yellow", "rowboat_blue")
    moored_specs = ((JETTY_X - 2.2, -17.5, 8), (JETTY_X + 2.3, -22.0, 188),
                    (JETTY_X - 2.3, -27.0, 174), (JETTY_X + 2.2, -32.5, 8),
                    (25.5, -13.8, 82), (-27.0, -13.6, 96))
    Bmoor = Batch("town_mooring_ropes")
    for k, (bx, by, yaw) in enumerate(moored_specs):
        ob = _boat(kinds[k % 4], bx, by, yaw)
        lifelib.register(ob, "bob", amp_z=0.035, amp_roll=2.4, amp_pitch=1.3, freq=0.42,
                         seed=10 + k)
        # sagging mooring line from the nearest jetty bollard down to the boat bow/gunwale
        if k < 4:
            boll_x = JETTY_X + (1.12 if bx > JETTY_X else -1.12)
            p0 = (boll_x, by, 0.86)
            p1 = (bx + (0.75 if bx > JETTY_X else -0.75), by + 0.25, 0.52)
            pm = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0, min(p0[2], p1[2]) - 0.16)
            _rod(Bmoor, PM["rope"], p0, pm, 0.035, 0.035)
            _rod(Bmoor, PM["rope"], pm, p1, 0.035, 0.035)
    Bmoor.build(shadows=False)
    _lake_red = _boat("rowboat_red", -16.5, -62.0, 38)
    _lake_man = _boat("rowboat_man", -49.0, -76.0, -24)
    _lake_blue = _boat("rowboat_blue", -15.0, -86.0, 62)
    for k, ob in enumerate((_lake_red, _lake_man, _lake_blue)):
        lifelib.register(ob, "bob", amp_z=0.05, amp_roll=2.8, amp_pitch=1.6, freq=0.36,
                         seed=30 + k)
    # one boat actually rowing a slow loop across the lake (visible motion in the hero lake pan)
    _glider = _boat("rowboat_man_red", 0.0, 0.0, 0.0)
    lifelib.register(_glider, "cruise",
                     points=((-270.0, -110.0, 0.0), (-320.0, -185.0, 0.0), (-205.0, -245.0, 0.0),
                             (-55.0, -215.0, 0.0), (-22.0, -128.0, 0.0), (-88.0, -84.0, 0.0),
                             (-185.0, -72.0, 0.0)),
                     closed=True, speed=2.1, face=True, yaw_offset=0.0, phase=0.18)

    # K4: two floating diyas drifting on the near water (small warm glows in the ghat reveal)
    for di, (dx_, dy_, dseed) in enumerate(((-8.0, -44.0, 3), (-13.5, -49.5, 8))):
        Ld = Batch("_diya_%d" % di)
        pokhara_props.floating_diya(Ld, PM, 0.0, 0.0, seed=dseed, z=0.03)
        for ob in Ld.build():
            ob.location = (dx_, dy_, 0.0)
            lifelib.register(ob, "bob", amp_z=0.018, amp_roll=3.0, amp_pitch=1.5,
                             freq=0.5, seed=40 + di)

    # sun-glitter cards on open water (far-west glitter path toward the low sun, clear of boats/temple)
    glint_m = _glint_material("town_glint", strength=1.0, alpha=0.30)
    for gi, (gx0, gy0, gx1, gy1) in enumerate((
            (-620.0, -320.0, -380.0, -200.0), (-560.0, -190.0, -380.0, -140.0),
            (-420.0, -150.0, -260.0, -112.0), (-300.0, -260.0, -150.0, -150.0),
            (-260.0, -130.0, -110.0, -104.0), (-100.0, -168.0, -8.0, -140.0),
            (20.0, -156.0, 120.0, -130.0), (60.0, -300.0, 240.0, -210.0),
            (-520.0, -112.0, -400.0, -84.0))):
        _uv_plane("town_glint_%d" % gi, gx0, gy0, gx1, gy1, 0.045, glint_m)

    # ---- town house templates + instances (all-sides lane windows via side_windows=True)
    plots = townplan.house_plots()
    for index, (name, spec) in enumerate(townplan.TEMPLATES.items()):
        tpl = Template("town_" + name)
        ghar(tpl, NM, 0, 0, w=spec["w"], d=spec["d"], floors=spec["floors"], kind=spec["kind"],
             face=-1, lit=lit, wall=wallmap[spec["wall"]], roof=wallmap[spec["roof"]], seed=index,
             side_windows=True, detail=True)
        for p in plots:
            if p["template"] == name:
                tpl.place(p["x"], p["y"], p["yaw"], z=0.03, name=p["id"])

    # ---- hill houses on a grassy undulating slope that rises north behind the town rows
    # Shared heightfield townplan.hill_z(x, y) keeps Blender and the web viewer grounded identically.
    HY0 = townplan.HILL_Y0
    hxs = [-250.0 + i * 20.0 for i in range(26)]
    hys = [HY0 + i * 9.0 for i in range(16)]  # 128 .. 263
    hverts = [(x, y, townplan.hill_z(x, y)) for y in hys for x in hxs]
    hfaces = [(j * len(hxs) + i, j * len(hxs) + i + 1, (j + 1) * len(hxs) + i + 1, (j + 1) * len(hxs) + i)
              for j in range(len(hys) - 1) for i in range(len(hxs) - 1)]
    hme = bpy.data.meshes.new("town_hill_terrain")
    hme.from_pydata(hverts, [], hfaces)
    uvl = hme.uv_layers.new(name="UVMap")
    for poly in hme.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            v = hme.vertices[hme.loops[li].vertex_index].co
            uvl.data[li].uv = (v.x * 0.12, v.y * 0.12)
    hme.materials.append(_slope_mat("town_hill_meadow"))
    hme.update()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("town_hill_terrain", hme))

    # ---- 360-degree valley perimeter ridges (north Sarangkot + east/west forested wings)
    # Keeps town, bazaar, and hill views enclosed inside a dusk Pokhara valley instead of open void.
    valley_m = _ridge_mat("town_valley_ridge", "#162027", "#363e52", "#26333a", 0.50)
    valley_far_m = _ridge_mat("town_valley_far", "#2b3044", "#5a536b", "#3e3e56", 0.45)
    valley_hills = [
        # north Sarangkot-inspired foothills behind y=256 (near band)
        (-280.0, 345.0, 175.0, 110.0, 62.0, 13, valley_m),
        (-95.0,  365.0, 165.0, 115.0, 74.0, 17, valley_m),
        (95.0,   355.0, 170.0, 112.0, 68.0, 21, valley_m),
        (285.0,  340.0, 180.0, 112.0, 64.0, 25, valley_m),
        # north far haze ridge
        (-210.0, 480.0, 280.0, 140.0, 108.0, 31, valley_far_m),
        (180.0,  495.0, 290.0, 145.0, 114.0, 37, valley_far_m),
        # east forested wing closing the widened lake / bank east end (+X)
        (675.0,   65.0, 125.0, 145.0, 48.0, 43, valley_m),
        (705.0,  190.0, 135.0, 130.0, 60.0, 47, valley_m),
        (795.0,  125.0, 160.0, 210.0, 78.0, 53, valley_far_m),
        # west forested wing closing the widened lake / bank west end (-X)
        (-675.0,   65.0, 125.0, 145.0, 46.0, 59, valley_m),
        (-705.0,  190.0, 135.0, 130.0, 58.0, 61, valley_m),
        (-795.0,  125.0, 160.0, 210.0, 76.0, 67, valley_far_m),
    ]
    for cx, cy, rx, ry, h, seed, vm in valley_hills:
        _hill("town_valley_hill", cx, cy, rx, ry, h, seed, vm, rings=6, seg=24)
    # ridge-crest silhouette trees snapped to the low-poly dome vertices (grounded, no float)
    Bvt = Batch("town_valley_trees")
    vt_idx = 0
    for hi, (cx, cy, rx, ry, h, seed, vm) in enumerate(valley_hills):
        for k in range(2):
            a = 2.0 * math.pi * ((hi * 2 + k * 3) % 12) / 12.0
            x, y, z = _hill_pt(cx, cy, rx, ry, h, seed, 4 / 6.0, a)
            sc = 2.7 + 0.45 * ((k + seed) % 3)
            if (hi + k) % 3 == 0:
                pokhara_props.broadleaf_tree(Bvt, PM, x, y, z - 0.7, scale=sc * 0.9,
                                             seed=7100 + vt_idx)
            else:
                pokhara_props.pine_tree(Bvt, PM, x, y, z - 0.7, scale=sc, seed=7200 + vt_idx)
            vt_idx += 1
    Bvt.build()

    ha = Template("town_hill_a")
    far_house(ha, NM["white"], NM["slate"], 0, 0, lit=NM["winlit"] if lit else None, detail=True)
    hb = Template("town_hill_b")
    far_house(hb, NM["ochre"], NM["tile"], 0, 0, lit=NM["winlit"] if lit else None, detail=True)
    hill_plots = townplan.hill_plots()
    for p in hill_plots:
        z = townplan.hill_z(p["x"], p["y"]) - 0.35   # sink slightly into slope so no edge floats
        (ha if p["template"] == "hill_a" else hb).place(p["x"], p["y"], p["yaw"], z=z, scale=p["scale"], name=p["id"])

    # scatter pines & broadleaf trees across the north hillside (kept clear of hill houses and lane sightlines)
    Bhi = Batch("town_hill_pines")
    hpr = random.Random(59)
    placed = 0
    for _ in range(1400):
        if placed >= 150:
            break
        x, y = hpr.uniform(-236.0, 236.0), hpr.uniform(133.0, 256.0)
        if y < 175.0 and any(abs(x - lx) < 9.0 for lx in townplan.LANES):
            continue
        if any(abs(x - p["x"]) < 5.5 and abs(y - p["y"]) < 5.0 for p in hill_plots):
            continue
        sc = hpr.uniform(1.3, 2.5)
        if _polyline_dist(x, y, townplan.hill_path_points()) < 15.0:
            continue
        hz = townplan.hill_z(x, y) - 0.25
        if placed % 3 == 0:
            pokhara_props.broadleaf_tree(Bhi, PM, x, y, hz, scale=sc * 0.92, seed=4000 + placed)
        else:
            pokhara_props.pine_tree(Bhi, PM, x, y, hz, scale=sc, seed=5000 + placed)
        placed += 1
    Bhi.build()

    # ---- town dressing: kerbs, road markings, bazaar/lane borders, compound walls, lamps, stalls, benches
    B = Batch("town_dressing")
    for x0, x1 in ((-150.0, -23.0), (23.0, 150.0)):
        cx, ln = (x0 + x1) / 2.0, x1 - x0
        B.box((cx, -11.35, 0.10), (ln, 0.28, 0.14), kerb)
        B.box((cx, -6.1, 0.11), (ln, 0.3, 0.16), kerb)
        B.box((cx, -10.0, 0.052), (ln, 0.4, 0.024), tactile)
    B.box((0.0, 0.86, 0.11), (360.0, 0.3, 0.16), kerb)

    # Phase 3: lakeside road markings (dashed center, edge lines, zebra crosswalks at cross lanes)
    for rx in range(-175, 176, 6):
        B.box((float(rx), -2.5, 0.051), (2.6, 0.14, 0.012), paint)
    for ry in (-5.55, 0.55):
        B.box((0.0, ry, 0.051), (360.0, 0.12, 0.012), paint)
    for lx in townplan.LANES:
        for zi in range(-2, 3):
            B.box((lx + zi * 1.15, -2.5, 0.052), (0.62, 5.2, 0.012), paint)

    # Phase 3: bazaar stone kerbs + drainage strips (broken across the 5 cross-lane junctions)
    bz_spans = [(-180.0, -114.2), (-105.8, -59.2), (-50.8, -4.2), (4.2, 50.8), (59.2, 105.8), (114.2, 180.0)]
    for x0, x1 in bz_spans:
        cx, ln = (x0 + x1) / 2.0, x1 - x0
        for ky, dy_drain in ((60.82, 0.30), (69.18, -0.30)):
            B.box((cx, ky, 0.095), (ln, 0.34, 0.14), kerb)
            B.box((cx, ky + dy_drain, 0.049), (ln, 0.24, 0.014), drainm)
        # subtle rain puddles near bazaar curbs + stone transition edges
        if ln > 40.0:
            B.box((cx - 8.0, 61.8, 0.048), (2.8, 1.3, 0.008), puddle_m)
            B.box((cx + 11.0, 68.1, 0.048), (2.2, 1.0, 0.008), puddle_m)

    # Phase 3: cross-lane concrete kerbs + stepping borders + courtyard compound walls between rows
    lh = townplan.LANE_WIDTH / 2.0
    lane_y_spans = [(4.0, 60.5), (69.5, 140.0)]
    for lx in townplan.LANES:
        for y0, y1 in lane_y_spans:
            cy, ln = (y0 + y1) / 2.0, y1 - y0
            for sgn in (-1.0, 1.0):
                B.box((lx + sgn * (lh + 0.14), cy, 0.085), (0.28, ln, 0.12), kerb)
        # low drainage grate at the north end of each lane meeting the hillside slope
        B.box((lx, 139.6, 0.048), (townplan.LANE_WIDTH - 0.6, 0.5, 0.014), drainm)

    # low Nepali stone/brick courtyard walls between parallel rows (turn bare grass strips into plots)
    for row_y in (21.0, 43.0, 87.0, 109.0):
        for x0, x1 in bz_spans:
            cx, ln = (x0 + x1) / 2.0, x1 - x0
            B.box((cx, row_y, 0.48), (ln - 0.6, 0.34, 0.96), stone)
            B.box((cx, row_y, 1.00), (ln - 0.4, 0.44, 0.10), lightstone)
    # short courtyard front-garden strips along bazaar edges (leave plenty of open access gaps)
    for row_y in (57.9, 72.1):
        for x0, x1 in bz_spans:
            for seg in range(3):
                sx0 = x0 + 2.5 + seg * ((x1 - x0 - 5.0) / 3.0)
                B.box((sx0 + 4.5, row_y, 0.046), (9.0, 5.4, 0.022), lightstone)
    # wet stone puddle patches near the ghat apron
    B.box((-11.0, -6.3, 0.060), (2.4, 0.9, 0.008), puddle_m)
    B.box((9.5, -6.4, 0.060), (1.9, 0.75, 0.008), puddle_m)

    lamp_pos = [((x, -7.3), 1) for x in (-135, -100, -40, 40, 100, 135)]
    lamp_pos += [((x, 4.4), -1) for x in (-130, -60, 0, 30, 85, 130)]
    lamp_pos += [((x, 69.6), -1) for x in (-140, -100, -70, -35, 0, 35, 70, 100, 140)]
    lamp_pos += [((x, 60.4), 1) for x in (-118, -42, 18, 82, 128)]
    for (lx, ly), arm in lamp_pos:
        # stepped lamp plinth + slender dark pole + bracket + lantern housing
        B.box((lx, ly, 0.22), (0.30, 0.30, 0.44), darkwood)
        B.box((lx, ly, 2.05), (0.13, 0.13, 3.65), darkwood)
        B.box((lx + arm * 0.34, ly, 3.82), (0.72, 0.08, 0.08), darkwood)
        B.box((lx + arm * 0.62, ly, 3.70), (0.32, 0.22, 0.20), lampglow)
        B.box((lx + arm * 0.62, ly, 3.84), (0.40, 0.30, 0.06), darkwood)
    # balanced warm dusk practical pools across promenade and bazaar
    for px in (-100.0, -40.0, 0.0, 40.0, 100.0):
        point((px, -7.0, 3.3), "#ffc27a", 46, 0.6)
    for px in (-105.0, -52.0, -12.0, 26.0, 68.0, 112.0):
        point((px, 65.0, 3.5), "#ffb86c", 54, 0.65)

    # Phase 4: per-plot Devanagari shop signs, awnings, marigold pots & corner posters along hero rows
    sign_rels = ("flow/23_sign_tea.jpg", "flow/24_sign_food.jpg", "flow/25_sign_momo.jpg",
                 "flow/26_sign_lodge.jpg", "flow/27_sign_guest.jpg")
    sign_mats = [pic_mat("town_sign_%d" % i, rel, 1.1) for i, rel in enumerate(sign_rels)]
    poster_mats = [pic_mat("town_post_0", "flow/32_poster_festival.jpg", 0.95),
                   pic_mat("town_post_1", "flow/33_poster_movie.jpg", 0.95)]
    stall_board_m = pic_mat("town_stall_board", "flow/28_stall_board.jpg", 1.05)
    awning_cols = (NM["red"], NM["blue"], NM["green"], NM["ochre"], NM["teal"])
    terracotta = mat("town_pot", "#96512f", 0.82)
    kettle_m = mat("town_kettle", "#3a3d44", 0.4, spec=0.6)
    glass_m = mat("town_glass", "#d8e4e6", 0.2, spec=0.6)

    sign_idx = 0
    for p in plots:
        if p["y"] not in (10.0, 54.0, 76.0):
            continue
        face = p["face"]
        fy = p["y"] + face * (p["d"] / 2.0)
        is_shop = p["template"] in ("shop_lakeside", "shop_small")
        if is_shop:
            # textured Devanagari sign mounted cleanly over shutter, narrowed & lifted clear of awning posts
            if abs(p["x"]) <= 155.0:
                sx_off = -p["w"] * 0.08 * (1.0 if face == -1 else -1.0)
                sg_sx = min(1.38, p["w"] * 0.25)
                sg_sy = 0.34 if p["w"] >= 5.5 else 0.28
                _pic_card("town_sign_%s" % p["id"],
                          (p["x"] + sx_off, fy + face * 0.22, 2.46),
                          sg_sx, sg_sy,
                          sign_mats[sign_idx % len(sign_mats)],
                          yaw_deg=180.0 if face == 1 else 0.0)
            # sloped projecting awning over shop door/counter
            B.box((p["x"], fy + face * 0.78, 2.98), (p["w"] * 0.78, 1.35, 0.09),
                  awning_cols[sign_idx % len(awning_cols)])
            for sx_p in (-p["w"] * 0.36, p["w"] * 0.36):
                B.box((p["x"] + sx_p, fy + face * 1.36, 1.48), (0.07, 0.07, 2.92), darkwood)
            sign_idx += 1
        # marigold pots flanking front entries along bazaar & promenade
        if abs(p["x"]) <= 125.0 and (p["y"] in (54.0, 76.0) or (p["y"] == 10.0 and sign_idx % 2 == 0)):
            for sgn in (-1.0, 1.0):
                px_ = p["x"] + sgn * (p["w"] * 0.34)
                py_ = fy + face * 0.44
                B.box((px_, py_, 0.17), (0.30, 0.30, 0.34), terracotta)
                B.box((px_, py_, 0.45), (0.40, 0.40, 0.24), leaf)
                B.box((px_, py_, 0.64), (0.32, 0.32, 0.16), NM["mari1"] if sign_idx % 2 else NM["mari2"])
    # festival/movie posters mounted flush on verified solid masonry piers (clear of doors/windows/gaps):
    # 0: house_081 (newari_wide, fy=56.20, pier [-46.78,-45.86]) facing +Y
    # 1: house_118 (newari_wide, fy=73.80, pier [-29.86,-28.94]) facing -Y
    # 2: house_127 (newari_tall, west gable x=61.26, south corner pier y=[73.90,75.44]) facing -X
    for pi, (px_, py_, yaw_) in enumerate(((-46.32, 56.28, 180.0), (-29.40, 73.72, 0.0), (61.18, 74.68, -90.0))):
        _pic_card("town_poster_%d" % pi, (px_, py_, 1.55), 0.36, 0.48,
                  poster_mats[pi % len(poster_mats)], yaw_deg=yaw_)

    # Phase 4: upgraded bazaar tea & market stalls (awning fascia, kettle, glasses, menu board, stools, bulb)
    for k, (sx, sy) in enumerate(((-150, 63.6), (-100, 66.4), (-70, 64.0), (26, 63.1), (95, 66.4), (145, 63.6))):
        B.box((sx, sy, 0.55), (3.4, 1.35, 1.1), wood)
        B.box((sx, sy, 1.14), (3.7, 1.60, 0.10), darkwood)
        for px in (-1.62, 1.62):
            for py in (-0.65, 0.65):
                B.box((sx + px, sy + py, 1.92), (0.10, 0.10, 3.84), darkwood)
        roof_m = (tin, NM["red"], NM["blue"], NM["green"], awning_cols[k % len(awning_cols)])[k % 5]
        B.box((sx, sy, 3.76), (4.1, 2.25, 0.12), roof_m)
        B.box((sx, sy - 0.95, 3.60), (4.1, 0.08, 0.24), darkwood)
        B.box((sx, sy + 0.95, 3.60), (4.1, 0.08, 0.24), darkwood)
        # counter-top kettle, glasses, snacks, crates & stools
        B.box((sx - 0.95, sy, 1.40), (0.34, 0.34, 0.40), kettle_m)
        B.box((sx - 0.68, sy, 1.46), (0.24, 0.09, 0.09), kettle_m)
        for gi in range(3):
            B.box((sx - 0.1 + gi * 0.28, sy + 0.18, 1.30), (0.12, 0.12, 0.20), glass_m)
        B.box((sx + 0.85, sy, 1.32), (0.58, 0.44, 0.24), NM["mari1"] if k % 2 else leaf)
        B.box((sx, sy, 3.45), (0.22, 0.22, 0.22), lampglow)
        for stx in (-0.95, 0.95):
            B.box((sx + stx, sy + 1.15, 0.28), (0.38, 0.38, 0.56), darkwood)
        if k in (2, 3, 4):
            _pic_card("town_stall_menu_%d" % k, (sx, sy + 0.72, 2.86), 0.72, 0.50, stall_board_m, yaw_deg=180.0)
            _pic_card("town_stall_menub_%d" % k, (sx, sy - 0.72, 2.86), 0.72, 0.50, stall_board_m, yaw_deg=0.0)
            # east/west (+/-X) side-facing mini menu boards with solid timber backing
            for side_tag, sgn, yaw_d in (("e", 1.0, 90.0), ("w", -1.0, -90.0)):
                B.box((sx + sgn * 1.70, sy, 2.74), (0.04, 1.04, 0.78), darkwood)
                _pic_card("town_stall_menu%s_%d" % (side_tag, k),
                          (sx + sgn * 1.73, sy, 2.74), 0.48, 0.36, stall_board_m, yaw_deg=yaw_d)

    # Phase 4: overhead Tibetan prayer-flag catenary strings + festoon bulbs across the bazaar
    wire_m = mat("town_wire", "#1e2228", 0.75)
    flag_cols = [NM["blue"], NM["white"], NM["red"], NM["green"], NM["mari2"]]
    for s_idx, fx in enumerate((-122.0, -82.0, -32.0, 14.0, 42.0, 78.0, 122.0)):
        y0, y1, z_end = 56.2, 73.8, 6.2
        sag = 1.15
        cord_pts = [(fx, y0 + (y1 - y0) * (j / 18.0),
                     z_end - sag * math.sin(math.pi * (j / 18.0)) + 0.13) for j in range(19)]
        # lead-in segments anchor the cord into adjacent facades even on narrower d=3.8 houses
        _rod(B, wire_m, (fx, y0 - 0.32, z_end + 0.13), cord_pts[0], 0.032, 0.032)
        for p0, p1 in zip(cord_pts, cord_pts[1:]):
            _rod(B, wire_m, p0, p1, 0.032, 0.032)
        _rod(B, wire_m, cord_pts[-1], (fx, y1 + 0.32, z_end + 0.13), 0.032, 0.032)
        for i in range(18):
            t = (i + 0.5) / 18.0
            fy = y0 + (y1 - y0) * t
            fz = z_end - sag * math.sin(math.pi * t)
            B.box((fx, fy, fz), (0.08, 0.32, 0.26), flag_cols[(i + s_idx) % len(flag_cols)])
    # warm festoon bulb strands zig-zagging the core bazaar (keeps clear headroom z >= 5.2)
    for bx0, bx1 in ((-32.0, 14.0), (14.0, 42.0), (42.0, 78.0)):
        bulb_pts = []
        for i in range(9):
            t = (i + 0.5) / 9.0
            x_ = bx0 + (bx1 - bx0) * t
            y_ = 59.5 if (i % 2 == 0) else 70.5
            z_ = 5.45 - 0.35 * math.sin(math.pi * t)
            B.box((x_, y_, z_), (0.14, 0.14, 0.16), lampglow)
            bulb_pts.append((x_, y_, z_ + 0.08))
        for p0, p1 in zip(bulb_pts, bulb_pts[1:]):
            _rod(B, wire_m, p0, p1, 0.022, 0.022)

    # utility poles + continuous sagging overhead wires along the north bazaar curb
    pole_xs = [-155.0, -118.0, -76.0, -32.0, 14.0, 50.0, 92.0, 134.0, 168.0]
    for px in pole_xs:
        B.box((px, 69.8, 3.6), (0.20, 0.20, 7.2), darkwood)
        B.box((px, 69.8, 6.95), (0.12, 1.35, 0.12), darkwood)
    for p0, p1 in zip(pole_xs, pole_xs[1:]):
        for wy in (69.3, 70.3):
            wpts = [(p0 + (p1 - p0) * (seg / 12.0), wy,
                     6.90 - 0.55 * math.sin(math.pi * (seg / 12.0))) for seg in range(13)]
            for a, b in zip(wpts, wpts[1:]):
                _rod(B, wire_m, a, b, 0.045, 0.045)

    # balanced promenade benches facing the lake
    for bx in (-125.0, -90.0, -60.0, -34.0, 34.0, 60.0, 90.0, 125.0):
        B.box((bx, -6.9, 0.54), (3.8, 0.55, 0.16), wood)
        for zz in (0.96, 1.26):
            B.box((bx, -6.6, zz), (3.8, 0.11, 0.32), wood)
        for sx in (-1.55, 1.55):
            B.box((bx + sx, -6.9, 0.26), (0.18, 0.5, 0.56), darkwood)
    B.build()

    # ---- lakeside waterfront props (T07): ticket kiosk, kayak & lifejacket racks, lantern bollards,
    # signpost, trash bins, parked bus. Cinema camera route (t=0..28) and hero lake/peak sightline stay clear.
    Bwf = Batch("town_waterfront")
    pokhara_props.ticket_kiosk(Bwf, PM, -80.6, -9.6, z=0.04, yaw=180.0, seed=0)
    pokhara_props.kayak_rack(Bwf, PM, -63.2, -10.6, z=0.04, yaw=0.0, seed=1)
    pokhara_props.lifejacket_rack(Bwf, PM, -58.0, -10.95, z=0.04, yaw=0.0, seed=0)
    pokhara_props.signpost(Bwf, PM, -59.8, -5.85, z=0.04, yaw=0.0)
    pokhara_props.parked_bus(Bwf, PM, -86.0, -2.3, z=0.045, yaw=180.0)
    for tx, ty in ((-123.0, -6.35), (-62.2, -6.35), (86.0, -6.35), (122.0, -6.35),
                   (-98.4, 60.15), (-34.0, 60.15), (18.0, 60.15), (62.0, 60.15)):
        pokhara_props.trash_bin(Bwf, PM, tx, ty, z=0.045, yaw=0.0)
    for bi, bx in enumerate((-146.0, -115.0, -84.0, -52.0, -26.0, 25.0, 48.0, 72.0, 108.0, 145.0)):
        pokhara_props.lantern_bollard(Bwf, PM, bx, -6.35, z=0.04, yaw=0.0, seed=bi)
    for lx in townplan.LANES:
        for dx, dy in ((-3.4, 61.2), (3.4, 61.2), (-3.4, 68.8), (3.4, 68.8)):
            pokhara_props.lantern_bollard(Bwf, PM, lx + dx, dy, z=0.045, yaw=0.0, seed=int(lx) + 7)
    Bwf.build()

    # ---- T12 bazaar / street life: welcome arches, bus shelter, vendor cart, street dog, cows
    Bp = Batch("town_street_life")
    for ai, (ax, ay, ayaw) in enumerate(townplan.bazaar_arch_placements()):
        pokhara_props.bazaar_arch(Bp, PM, ax, ay, z=0.045, yaw=ayaw, seed=ai)
    pokhara_props.bus_shelter(Bp, PM, -84.0, 3.0, z=0.045, yaw=0.0, seed=0)
    pokhara_props.street_cart(Bp, PM, -46.5, 66.55, z=0.045, yaw=6.0, seed=0)
    pokhara_props.street_dog(Bp, PM, 30.8, 66.3, z=0.045, yaw=35.0, pose="sit", seed=0)
    pokhara_props.cow_v2(Bp, PM, -47.5, 38.2, z=0.02, yaw=75.0, pose="rest", variant="tan", seed=1)
    pokhara_props.cow_v2(Bp, PM, 60.5, 148.5, z=townplan.hill_z(60.5, 148.5) - 0.06,
                         yaw=100.0, pose="stand", variant="white", seed=2)
    Bp.build()

    # swaying café terrace umbrellas built as standalone objects (pivot at pole base) for lifelib
    for ui, (ux, uy, ucol) in enumerate(((-86.4, -7.0, "red"), (-91.6, -7.15, "teal"),
                                         (-96.8, -7.0, "yellow"), (-47.0, -7.15, "blue"))):
        Lu = Batch("_umbrella_%d" % ui)
        pokhara_props.cafe_umbrella(Lu, PM, 0.0, 0.0, z=0.0, yaw=20.0 * ui,
                                    color=ucol, table=True, chairs=2, seed=ui)
        for ob in Lu.build():
            ob.location = (ux, uy, 0.04)
            lifelib.register(ob, "sway", amp=1.5, freq=0.34, axis="xy", gust=0.65, seed=50 + ui)

    # two pipal trees framing the ghat promenade (standalone for lifelib sway)
    for ti, (tx, ty, tsc) in enumerate(((-30.5, -6.4, 1.05), (29.0, -6.4, 0.95))):
        Lt = Batch("_prom_tree_%d" % ti)
        pokhara_props.broadleaf_tree(Lt, PM, 0.0, 0.0, 0.0, scale=tsc, seed=6400 + ti)
        for ob in Lt.build():
            ob.location = (tx, ty, 0.04)
            lifelib.register(ob, "sway", amp=1.1, freq=0.29, axis="xy", gust=0.6, seed=60 + ti)

    # K4: weeping willow row along the water edge (clear of the camera corridor, ghat and jetty)
    for wi, (wx, wsc) in enumerate(((-140.0, 1.15), (-128.0, 1.05), (-118.0, 1.10),
                                    (34.0, 1.15), (48.0, 1.05), (63.0, 1.12), (79.0, 1.02),
                                    (96.0, 1.14), (112.0, 1.04), (128.0, 1.10), (144.0, 1.0))):
        Lw = Batch("_willow_%d" % wi)
        pokhara_props.weeping_willow(Lw, PM, 0.0, 0.0, 0.0, scale=wsc, seed=7600 + wi)
        for ob in Lw.build():
            ob.location = (wx, SHORE_Y + 1.15, 0.04)
            lifelib.register(ob, "sway", amp=1.8, freq=0.36, axis="xy", gust=0.7, seed=80 + wi)

    # aarati platform on the west promenade facing the lake (inside the jetty look-back)
    Bap = Batch("town_aarati_pavilion")
    pokhara_props.aarati_pavilion(Bap, PM, -106.0, -9.1, z=0.045, yaw=0.0, seed=3)
    Bap.build()

    # swaying prayer-flag strings across the two cross-lanes (local X spans the lane, pivot at cord centre)
    for fi, (fx, fy) in enumerate(((-55.0, 8.5), (-55.0, 23.0), (55.0, 8.5), (55.0, 23.0))):
        Lf = Batch("_flag_string_%d" % fi)
        for seg in range(9):
            x0_ = -3.0 + seg * (6.0 / 9.0)
            x1_ = x0_ + 6.0 / 9.0
            z0_ = -0.16 * math.sin(math.pi * (seg / 9.0))
            z1_ = -0.16 * math.sin(math.pi * ((seg + 1) / 9.0))
            _rod(Lf, wire_m, (x0_, 0.0, z0_), (x1_, 0.0, z1_), 0.03, 0.03)
            xc = 0.5 * (x0_ + x1_)
            zc = 0.5 * (z0_ + z1_)
            Lf.box((xc, 0.0, zc - 0.16), (0.36, 0.035, 0.28), flag_cols[(seg + fi) % len(flag_cols)])
        for ob in Lf.build():
            ob.location = (fx, fy, 4.45)
            lifelib.register(ob, "sway", amp=2.2, freq=0.48, axis="y", gust=0.8, seed=70 + fi)

    Bt = Batch("town_trees")
    t_idx = 0
    for sx in (-1, 1):
        for k, py in enumerate((-6.0, 25.0, 55.0, 85.0, 115.0)):
            sc = 1.5 + 0.12 * k
            if (k + (0 if sx < 0 else 1)) % 3 == 0:
                pokhara_props.broadleaf_tree(Bt, PM, sx * 200.0, py, -0.05, scale=sc * 0.95, seed=6000 + t_idx)
            else:
                pokhara_props.pine_tree(Bt, PM, sx * 200.0, py, -0.05, scale=sc, seed=6100 + t_idx)
            t_idx += 1
    for k, px in enumerate(range(-225, 226, 30)):
        sc = 1.8 + 0.1 * (k % 4)
        hz = townplan.hill_z(float(px), 256.0) - 0.35
        if k % 3 == 0:
            pokhara_props.broadleaf_tree(Bt, PM, float(px), 256.5, hz, scale=sc * 0.95, seed=6200 + t_idx)
        else:
            pokhara_props.pine_tree(Bt, PM, float(px), 256.5, hz, scale=sc, seed=6300 + t_idx)
        t_idx += 1
    Bt.build()

    # Phase 6: traditional Nepali chautari stone platforms + broad pipal/banyan trees in open courtyard pockets
    # All verified clear of ROAD, FOOTPATH, PROMENADE, BAZAAR, LANES, house_plots(), courtyard walls, and WALK.
    chautaris = townplan.chautari_spots()
    Bch = Batch("town_chautari")
    for cx, cy, sz, cseed in chautaris:
        pokhara_props.chautari_platform(Bch, PM, cx, cy, z=0.0, size=sz, seed=cseed)
    Bch.build()

    # courtyard life beside each chautari: water-tank + clothesline kit, stone-edged veg bed, terracotta pots
    Bcy = Batch("town_courtyard")
    _cy_specs = (
        (-48.3, 48.6, 0.0, 5, -48.0, 45.0, 0.0, ((-46.2, 46.9), (-45.7, 48.3))),
        (72.6, 82.0, 180.0, 6, 73.8, 85.0, 0.0, ((72.8, 79.5), (74.7, 84.3))),
        (35.5, 102.0, 0.0, 8, 36.0, 105.4, 0.0, ((37.8, 100.5), (34.3, 105.2))),
    )
    _soil = mat("town_soil", "#3b2c1e", 0.96, spec=0.12)
    for kx, ky, kyaw, kseed, vx, vy, vyaw, pots in _cy_specs:
        pokhara_props.rooftop_kit(Bcy, PM, kx, ky, z=0.015, yaw=kyaw, seed=kseed)
        # raised stone-bordered veg bed (1.8 x 1.0) with leafy rows
        Bcy.box((vx, vy, 0.11), (1.80, 1.00, 0.18), _soil, yaw=vyaw)
        for sgn in (-1.0, 1.0):
            Bcy.box((vx, vy + sgn * 0.52, 0.12), (1.90, 0.12, 0.24), lightstone, yaw=vyaw)
            Bcy.box((vx + sgn * 0.92, vy, 0.12), (0.12, 1.12, 0.24), lightstone, yaw=vyaw)
        for row in range(2):
            for c in range(3):
                px_, py_ = vx - 0.52 + c * 0.52, vy - 0.20 + row * 0.40
                Bcy.box((px_, py_, 0.27), (0.30, 0.24, 0.16), leaf2 if (row + c) % 2 else leaf,
                        yaw=vyaw)
        for px_, py_ in pots:
            Bcy.cone((px_, py_, 0.015), 0.20, 0.31, 0.44, terracotta, sides=8)
            Bcy.cone((px_, py_, 0.44), 0.34, 0.34, 0.08, terracotta, sides=8)
            Bcy.cone((px_, py_, 0.52), 0.16, 0.02, 0.30, leaf, sides=6)
    Bcy.build()

    # winding paved stone hill footpath with steps, retaining walls, kerbs and lantern bollards
    hill_path(PM, stone, lightstone, seed=11)

    # Phase 6: merged vegetation — grass verges/courtyards/hillside foreground, shrubs, wildflowers & shore reeds
    bikes_spec = townplan.harley_spots()
    bikes = tuple((bx, by) for _, bx, by, _ in bikes_spec)
    lane_rects = [(lx - 3.95, 4.0, lx + 3.95, 140.0) for lx in townplan.LANES]
    house_rects = [(p["x"] - p["w"] / 2.0 - 0.55, p["y"] - p["d"] / 2.0 - 0.55,
                    p["x"] + p["w"] / 2.0 + 0.55, p["y"] + p["d"] / 2.0 + 0.55) for p in plots]
    hill_rects = [(p["x"] - 3.4, p["y"] - 2.9, p["x"] + 3.4, p["y"] + 2.9) for p in hill_plots]
    paved_blocks = (townplan.PROMENADE, townplan.ROAD, townplan.FOOTPATH, townplan.GHAT, townplan.BAZAAR)

    hb = townplan.HARLEY_BAY
    hill_path_pts = townplan.hill_path_points()

    def _veg_clear(x, y):
        if hb[0] <= x <= hb[2] and hb[1] <= y <= hb[3]:
            return True
        if _polyline_dist(x, y, hill_path_pts) < townplan.HILL_PATH_WIDTH / 2.0 + 0.55:
            return True
        for x0, y0, x1, y1 in paved_blocks:
            if (x0 - 0.25) <= x <= (x1 + 0.25) and (y0 - 0.25) <= y <= (y1 + 0.25):
                return True
        for x0, y0, x1, y1 in lane_rects:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return True
        if any(abs(y - ry) < 0.55 for ry in (21.0, 43.0, 87.0, 109.0)):
            return True
        # paved courtyard front-garden strips along bazaar edges
        if (55.0 <= y <= 60.9) or (69.1 <= y <= 75.0):
            return True
        for cx, cy, sz, _ in chautaris:
            if abs(x - cx) < sz * 0.5 + 0.75 and abs(y - cy) < sz * 0.5 + 1.15:
                return True
        for bx, by in bikes:
            if math.hypot(x - bx, y - by) < 1.8:
                return True
        for x0, y0, x1, y1 in house_rects:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return True
        for x0, y0, x1, y1 in hill_rects:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return True
        return False

    Bveg = Batch("town_vegetation")
    town_z = lambda x, y: 0.015
    # footpath/housefront verge running north of the lakeside footpath (clear of parked Bullets & doors)
    pokhara_props.grass_field(Bveg, PM, (-145.0, 4.3, 145.0, 7.3), z_fn=town_z,
                              density=0.16, min_dist=1.45, keep_clear_fn=_veg_clear, seed=401)
    # courtyard grass along hero WALK route (lanes x=-55, x=55, chautaris, and hill approach)
    # (wet lakeside shore/cobble edge is left strictly for reeds at y <= SHORE_Y - 0.35)
    for ri, (rx0, ry0, rx1, ry1, dens, mdist) in enumerate((
            (-86.0, 43.6, -24.0, 51.4, 0.14, 1.45),
            (24.0,  78.6,  86.0, 86.4, 0.14, 1.45),
            (16.0, 100.6,  86.0, 108.4, 0.16, 1.35),
            (16.0, 118.2,  86.0, 127.4, 0.14, 1.45),
            (-65.0, 13.0, -45.0, 42.2, 0.10, 1.75),
            (45.0,  87.8,  65.0, 95.6, 0.12, 1.60),
            (-90.0, 128.6, 105.0, 162.0, 0.045, 2.50))):
        zfn = townplan.hill_z if ry0 >= townplan.HILL_Y0 else town_z
        pokhara_props.grass_field(Bveg, PM, (rx0, ry0, rx1, ry1), z_fn=zfn,
                                  density=dens, min_dist=mdist, keep_clear_fn=_veg_clear, seed=410 + ri)

    # shrubs & wildflower patches tucked on real soil/grass beds (chautaris, lane/courtyard walls, footpath verge)
    shrub_spots = (
        (-45.2, 45.1, 0.95), (-38.8, 49.7, 0.85),
        (63.8, 80.3, 0.95),  (70.2, 84.9, 0.88),
        (38.8, 102.3, 1.00), (45.2, 106.9, 0.86),
        (-50.0, 39.2, 0.90), (-60.2, 44.2, 0.95),
        (49.5, 89.2, 0.92),  (60.6, 95.8, 0.96),
        (49.5, 111.4, 0.90), (28.5, 124.8, 1.05),
        (-34.2, 6.2, 0.82),  (33.8, 6.2, 0.82),
    )
    for si, (sx_, sy_, ssc) in enumerate(shrub_spots):
        pokhara_props.shrub(Bveg, PM, sx_, sy_, 0.015, scale=ssc, seed=700 + si)

    flower_spots = (
        (-45.1, 49.6, 0.85, 8), (-38.9, 45.2, 0.80, 7),
        (63.9, 84.8, 0.85, 8),  (70.1, 80.4, 0.80, 7),
        (38.9, 106.8, 0.90, 9), (45.1, 102.4, 0.85, 8),
        (-50.1, 43.9, 0.80, 7), (49.6, 108.0, 0.85, 8),
        (-31.5, 5.5, 0.80, 8),  (28.5, 5.5, 0.80, 8),
        (-61.5, 48.2, 0.80, 7), (59.8, 81.2, 0.80, 7),
        (-8.5, 5.6, 0.80, 7),   (31.5, 5.6, 0.85, 8),
    )
    for fi, (fx_, fy_, frad, fcnt) in enumerate(flower_spots):
        pokhara_props.wildflower_patch(Bveg, PM, fx_, fy_, z=0.02, radius=frad, count=fcnt, seed=800 + fi)
    Bveg.build()

    # shoreline reeds flanking the ghat and jetty (y ≈ SHORE_Y - 0.35, clear of ghat steps, jetty & moored boats)
    # built as standalone clumps (pivot at the root) and registered for wind sway in lifelib
    reed_xs = (-118.0, -110.0, -96.0, -86.0, -82.0, -67.0, -61.0, -53.0, -46.0, -39.0, -33.0,
               31.0, 36.0, 44.0, 52.0, 61.0, 70.0, 82.0, 96.0, 112.0)
    for r_i, rx in enumerate(reed_xs):
        Lr = Batch("_reed_%d" % r_i)
        pokhara_props.reeds(Lr, PM, 0.0, 0.0, z=-0.06,
                            count=16 + (r_i % 5), height=1.18 + 0.12 * (r_i % 3), seed=900 + r_i)
        for ob in Lr.build():
            ob.location = (rx, SHORE_Y - 0.35, 0.0)
            lifelib.register(ob, "sway", amp=2.6, freq=0.55, axis="xy", gust=0.85, seed=900 + r_i)

    for nm, bx, by, byaw in bikes_spec:
        # harley_rider keeps the harley_rider catalog probe; its blocky rider is stripped for the real Sahil rig
        r = proplib.build("harley_rider" if nm == "harley" else nm)
        if nm == "harley":
            for c in list(r.children):
                if c.get("prop_role") == "rider":
                    bpy.data.objects.remove(c, do_unlink=True)
        r.location = (bx, by, 0.06)
        r.rotation_euler = (0, 0, math.radians(byaw))
        if nm == "harley":
            _sahil_on_harley(r)

    # ---- T15 living motion: kettle steam, birds, paragliders, cruising Harley riders, opt-in population
    steam_m = emit_mat("town_steam", "#eef2f2", 0.55, alpha=0.42)
    for si, ph in enumerate((0.0, 0.34, 0.67)):
        Ls = Batch("_steam_%d" % si)
        Ls.box((0.0, 0.0, 0.0), (0.20, 0.20, 0.20), steam_m)
        for ob in Ls.build():
            ob.location = (-70.95, 64.0 + 0.06 * si, 1.70)
            lifelib.register(ob, "steam", rise=1.25, sway=0.08, period=3.1, grow=0.85, seed=si,
                             phase=ph)

    bird_spots = ((-92.0, -118.0, 24.0), (-74.0, -126.0, 26.5), (-58.0, -112.0, 23.0),
                  (36.0, -132.0, 25.0), (52.0, -146.0, 28.0), (-20.0, -156.0, 30.0))
    for bi, (bx_, by_, bz_) in enumerate(bird_spots):
        Lb = Batch("_bird_%d" % bi)
        pokhara_props.bird_flock(Lb, PM, 0.0, 0.0, 0.0, yaw=0.0, count=1, spread=2.0, seed=310 + bi)
        for ob in Lb.build(shadows=False):
            ob.location = (bx_, by_, bz_)
            ob.rotation_euler = (0, 0, math.radians((-25.0 if bi % 2 else 15.0)))
            lifelib.register(ob, "flap", amp=19.0, freq=2.15 + 0.1 * (bi % 3), axis="y", seed=320 + bi)

    if lk.get("paragliders") is not False:
        for pi, (pcx, pcy, pcz, prx, pry, pcols) in enumerate((
                (60.0, -190.0, 48.0, 42.0, 24.0, ("red", "gold")),
                (130.0, -250.0, 62.0, 32.0, 20.0, ("blue", "white")))):
            Lp = Batch("_paraglider_%d" % pi)
            pokhara_props.paraglider_v2(Lp, PM, 0.0, 0.0, 0.0, yaw=0.0, colors=pcols, seed=pi)
            ring = [(pcx + prx * math.cos(2 * math.pi * k / 8.0),
                     pcy + pry * math.sin(2 * math.pi * k / 8.0),
                     pcz + 2.2 * math.sin(2 * math.pi * k / 8.0 + 0.8)) for k in range(8)]
            for ob in Lp.build():
                ob.location = ring[0]
                lifelib.register(ob, "cruise", points=ring, closed=True, speed=4.2 - 0.4 * pi,
                                 face=True, yaw_offset=180.0, phase=0.11 * pi + 0.25 * pi)

    if os.environ.get("POKHARA_POPULATION", "").strip().lower() in ("1", "true", "yes", "on"):
        _population(Batch("town_population"), lk)

    # ---- Phewa effects (12 core 3D keywords adapted to the lake town; all deterministic in lifelib t)
    _phewa_vegetation.build(rng, lk)
    _phewa_lake.build(rng, lk)
    _phewa_sky.build(rng, lk)
    _phewa_lightning.build(rng, lk)
    _phewa_buoyancy.build(rng, lk, glider=_glider)
    _phewa_cloth.build(rng, lk)
    _phewa_particles.build(rng, lk)
    _phewa_pbr.upgrade_materials(lk, rng)

    # ---- town craft upgrade (10 items): modular kit, extra props, layered material craft, decals, mist, shadows, bevels
    _town_kit.build(rng, lk, PM=PM)
    _town_props.build(rng, lk, PM=PM)
    _town_variation.apply(lk, rng)
    _town_roughness.apply(lk)
    _town_normal.apply(lk)
    _town_weathering.apply(lk)
    _town_ao.apply(lk)
    _town_weathering.build_decals(rng, lk)
    _town_atmosphere.build(rng, lk)
    _town_shadows.apply(lk)
    _town_bevel.bake_bevels()


def _sahil_on_harley(harley_root, scale=0.68):
    """Seat the real Sahil avatar on the parked Harley (bike-local front +Y, seat z=1.44)."""
    from mathutils import Vector
    _bl_dir = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "blender"))
    if _bl_dir not in sys.path:
        sys.path.insert(0, _bl_dir)
    import rbx_import
    _avatar = os.path.abspath(os.path.join(_HERE, "..", "..", "..", "assets", "avatars_classic", "sahil"))
    rig = rbx_import.import_avatar(_avatar, "sahil_rider")
    root = rig["root"]
    root.scale = (scale * 0.94, scale, scale)
    root.location = (0.0, -0.30, 1.44 - 2.0 * scale)
    root.parent = harley_root
    joints = rig["joints"]
    torso = joints["Torso"]
    torso.rotation_mode = "XYZ"
    torso.rotation_euler = (-0.14, 0.0, 0.0)
    joints["Head"].rotation_mode = "XYZ"
    joints["Head"].rotation_euler = (-0.06, 0.0, 0.0)
    bpy.context.view_layer.update()

    def aim(joint, local_target):
        target = harley_root.matrix_world @ Vector(local_target)
        jw = joint.matrix_world.translation
        d = target - jw
        if d.length < 1e-5:
            return
        pr = joint.parent.matrix_world.to_quaternion()
        dl = pr.inverted() @ d.normalized()
        joint.rotation_mode = "QUATERNION"
        joint.rotation_quaternion = Vector((0.0, 0.0, -1.0)).rotation_difference(dl)

    for sgn, side in ((1.0, "Right"), (-1.0, "Left")):
        aim(joints[side + " Arm"], (sgn * 0.71, 0.82, 2.35))
        aim(joints[side + " Leg"], (sgn * 0.70, 0.72, 0.60))
    bpy.context.view_layer.update()


def _population(B, lk):
    """Opt-in (POKHARA_POPULATION=1) blocky locals & tourists grounded on promenade, ghat, lanes and bazaar."""
    _cache = {}

    def em(col):
        key = "town_pop_" + col.strip("#")
        m = _cache.get(key) or bpy.data.materials.get(key)
        if m is None:
            m = mat(key, col, 0.86, spec=0.15)
            m["no_haze"] = True
        _cache[key] = m
        return m

    def person(x, y, z, yaw, shirt, pants, skin, h=1.68, hair="#1c1612", skirt=False,
               hat=False, bag=None):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def P(lx, ly, lz):
            return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)

        def bx(lx, ly, lz, sx, sy, sz, col):
            B.box(P(lx, ly, lz), (sx, sy, sz), em(col), yaw=yaw)

        for sgn in (-1.0, 1.0):
            bx(sgn * 0.11, 0.0, h * 0.23, 0.16, 0.19, h * 0.46, pants)
            bx(sgn * 0.11, -0.05, 0.045, 0.17, 0.28, 0.09, "#2a2119")
            bx(sgn * 0.29, 0.0, h * 0.65, 0.12, 0.15, h * 0.32, shirt)
            bx(sgn * 0.29, 0.0, h * 0.49, 0.11, 0.13, h * 0.05, skin)
        bx(0.0, 0.0, h * 0.66, 0.46, 0.25, h * 0.35, shirt)
        if skirt:
            bx(0.0, 0.0, h * 0.40, 0.56, 0.36, h * 0.34, shirt)
        bx(0.0, 0.0, h * 0.855, 0.13, 0.13, 0.07, skin)
        bx(0.0, 0.0, h * 0.925, 0.28, 0.28, h * 0.145, skin)
        bx(0.0, 0.025, h * 0.985, 0.30, 0.30, 0.075, hair)
        if hat:
            bx(0.0, 0.0, h * 1.015, 0.42, 0.42, 0.035, "#d9c59a")
            bx(0.0, 0.0, h * 1.045, 0.27, 0.27, 0.09, "#cdb582")
        if bag:
            bx(0.34, 0.02, h * 0.60, 0.13, 0.30, 0.28, bag)

    S1, S2, S3 = "#a06a44", "#c58f66", "#7a4e30"
    people = (
        # promenade / ghat (z=0.04)
        (-52.6, -7.7, 0.04, 150, "#b23a3a", "#222a44", S1, 1.66, "#1c1612", True, False, None),
        (-38.6, -7.9, 0.04, 210, "#2f7f8f", "#2b2b33", S2, 1.72, "#241a14", False, True, None),
        (-30.8, -7.9, 0.04, 110, "#d8b24a", "#3a2c22", S1, 1.60, "#1c1612", False, False, None),
        (12.6, -8.2, 0.04, 195, "#e0d8c8", "#334455", S3, 1.58, "#1c1612", False, True, "#8a3b2c"),
        (-78.0, -8.0, 0.04, 25, "#3e5c3a", "#40352c", S2, 1.74, "#241a14", False, True, None),
        (-66.0, -6.2, 0.04, 100, "#7a3b7a", "#2c2c2c", S3, 1.62, "#1c1612", True, False, None),
        (-17.0, -6.2, 0.04, 240, "#c84b11", "#22262e", S1, 1.70, "#1c1612", False, False, None),
        # bazaar (z=0.045)
        (-22.0, 62.7, 0.045, 75, "#c84b11", "#22262e", S2, 1.64, "#1c1612", True, False, None),
        (6.0, 67.3, 0.045, -90, "#2f4f8f", "#3a3028", S1, 1.70, "#241a14", False, True, None),
        (34.0, 67.2, 0.045, -105, "#2f6f5f", "#3b2d20", S3, 1.68, "#1c1612", False, False, "#4a3520"),
        (-44.0, 67.3, 0.045, -80, "#8a4a6a", "#2c2c2c", S2, 1.62, "#1c1612", True, False, None),
        (68.0, 62.6, 0.045, 95, "#d8b24a", "#2b2b33", S1, 1.66, "#241a14", False, True, None),
        # cross-lanes (camera walks x=-55 and x=55; people stand off the centreline)
        (-53.4, 18.0, 0.04, 0, "#3e5c3a", "#40352c", S2, 1.72, "#1c1612", False, False, None),
        (-56.6, 44.0, 0.04, 180, "#e0d8c8", "#334455", S1, 1.60, "#241a14", True, False, "#8a3b2c"),
        (56.5, 24.0, 0.04, 180, "#b23a3a", "#222a44", S3, 1.66, "#1c1612", False, True, None),
        (53.5, 78.0, 0.04, 0, "#2f7f8f", "#2b2b33", S2, 1.71, "#1c1612", False, False, None),
    )
    for (x, y, z, yaw, shirt, pants, skin, h, hair, skirt, hat, bag) in people:
        person(x, y, z, yaw, shirt, pants, skin, h, hair, skirt, hat, bag)
    B.build()


def _lake_reflection():
    """3D-path only: fake sky/mist reflection on the calm far water so the lake reads as a reflecting pond.
    Fresnel-ish emission gradient: deep blue in the foreground fading to hazy sky blue mid-lake and a rose/
    peach reflection band hugging the far shore, plus a soft warm temple/lit-shore glow under the pagoda,
    broken by depth-stretched (vertical) streak noise + calm bands."""
    m = bpy.data.materials.get("town_lake")
    if m is None or not m.use_nodes:
        return
    nt = m.node_tree
    L = nt.links.new
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or "Emission Color" not in b.inputs:
        return
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0])
    px, py = sep.outputs["X"], sep.outputs["Y"]

    def math(op, a, c=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def maprange(v, fmin, fmax, tmin, tmax, interp="SMOOTHSTEP"):
        n = nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = interp
        n.clamp = True
        L(v, n.inputs["Value"])
        n.inputs["From Min"].default_value = fmin
        n.inputs["From Max"].default_value = fmax
        n.inputs["To Min"].default_value = tmin
        n.inputs["To Max"].default_value = tmax
        return n.outputs["Result"]

    def streak(sx, sy, scale, detail, lo, hi):
        mp = nt.nodes.new("ShaderNodeMapping")
        L(geo.outputs["Position"], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = (sx, sy, 1.0)
        nn = nt.nodes.new("ShaderNodeTexNoise")
        nn.inputs["Scale"].default_value = scale
        nn.inputs["Detail"].default_value = detail
        nn.inputs["Roughness"].default_value = 0.56
        L(mp.outputs["Vector"], nn.inputs["Vector"])
        return maprange(nn.outputs["Fac"], 0.32, 0.70, lo, hi)

    # far-shore weights: 0 at camera -> 1 at the far shore; extra warm band right at the shore
    w_far = math("POWER", maprange(py, -70.0, -700.0, 0.0, 1.0), 1.15)
    w_shore = maprange(py, -340.0, -700.0, 0.0, 1.0)
    # tall vertical smears (noise stretched along world y = depth) + long calm horizontal bands
    sv = streak(0.24, 0.013, 1.0, 3.0, 0.55, 1.30)
    sv2 = streak(0.09, 0.045, 1.6, 2.0, 0.70, 1.20)
    sh = streak(0.020, 0.55, 1.0, 2.0, 0.72, 1.16)
    tex = math("MULTIPLY", math("MULTIPLY", sv, sv2), sh)
    tex_soft = maprange(tex, 0.55, 1.45, 0.62, 1.22)

    # reflection colour: deep blue foreground -> hazy sky blue -> warm rose/peach band at the far shore
    def mixc(fac, a, c):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        if isinstance(fac, (int, float)):
            n.inputs[0].default_value = fac
        else:
            L(fac, n.inputs[0])
        for idx, v in ((6, a), (7, c)):
            if isinstance(v, str):
                n.inputs[idx].default_value = hexcol(v)
            elif isinstance(v, tuple):
                n.inputs[idx].default_value = v
            elif isinstance(v, (int, float)):
                n.inputs[idx].default_value = (v, v, v, 1.0)
            else:
                L(v, n.inputs[idx])
        return n.outputs[2]

    col = mixc(w_far, hexcol("#27466b"), hexcol("#8fa9c6"))
    col = mixc(math("MULTIPLY", w_shore, 0.78), col, hexcol("#e2b4ae"))
    # pagoda + lit shore glow: soft warm vertical column on the water below the temple island
    dx = math("ABSOLUTE", math("SUBTRACT", px, TEMPLE[0]))
    w_ty = math("MULTIPLY", maprange(py, -12.0, -78.0, 0.0, 1.0),
                maprange(py, -230.0, -120.0, 0.0, 1.0))
    w_t = math("MULTIPLY", maprange(dx, 46.0, 4.0, 0.0, 1.0), w_ty)
    col = mixc(math("MULTIPLY", w_t, 0.62), col, hexcol("#d99c94"))
    # strength: subtle dark foreground, sky lift mid-far, strongest warm sheen at the far shore;
    # the temple glow is broken by the vertical streaks so it shimmers instead of reading as a blob
    str_sky = math("MULTIPLY", math("MULTIPLY", w_far, tex_soft), 0.12)
    str_shore = math("MULTIPLY", math("MULTIPLY", maprange(py, -390.0, -700.0, 0.0, 1.0), tex), 0.23)
    str_t = math("MULTIPLY", math("MULTIPLY", w_t, maprange(sv, 0.55, 1.30, 0.40, 1.25)), 0.36)
    strength = math("ADD", math("ADD", str_sky, str_shore), math("ADD", str_t, 0.035))
    L(col, b.inputs["Emission Color"])
    L(strength, b.inputs["Emission Strength"])
