"""pokhara_props: reusable deterministic vegetation & Nepali street-pocket props for Pokhara sets.

All builders merge geometry into caller-supplied ``sets.Batch`` instances so scene
object count stays low (one mesh per material per batch). Colours are muted olive,
straw, and cool deep forest greens tuned for warm AgX dusk light — no neon tints,
no stacked uniform cones, and no alpha billboard cards.

Public API:
    props_materials(pfx="pkp") -> dict[str, Material]
    broadleaf_tree(B, M, x, y, z, scale=1.0, seed=0)
    pine_tree(B, M, x, y, z, scale=1.0, seed=0)
    shrub(B, M, x, y, z, scale=1.0, seed=0)
    grass_clump(B, M, x, y, z=0.0, radius=0.45, count=14, height=0.48, seed=0)
    grass_field(B, M, rect, z_fn=None, density=0.35, min_dist=0.9, keep_clear_fn=None, seed=0) -> int
    reeds(B, M, x, y, z=-0.08, count=18, height=1.25, seed=0)
    wildflower_patch(B, M, x, y, z=0.0, radius=0.9, count=8, seed=0)
    chautari_platform(B, M, x, y, z=0.0, size=5.2, seed=0)
    ticket_kiosk(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    kayak_rack(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    lifejacket_rack(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    cafe_umbrella(B, M, x, y, z=0.0, yaw=0.0, color="red", table=True, chairs=2, seed=0)
    lantern_bollard(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    signpost(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    trash_bin(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    bazaar_arch(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    bus_shelter(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    street_cart(B, M, x, y, z=0.0, yaw=0.0, seed=0)
    rooftop_kit(B, M, x, y, z=0.0, yaw=0.0, seed=0, crates=True, laundry_B=None)
    paraglider_v2(B, M, x, y, z=0.0, yaw=0.0, colors=("red", "gold"), seed=0)
    bird_flock(B, M, x, y, z=0.0, yaw=0.0, count=7, spread=5.0, seed=0)
    cow_v2(B, M, x, y, z=0.0, yaw=0.0, pose="rest", variant="tan", seed=0)
    street_dog(B, M, x, y, z=0.0, yaw=0.0, pose="sit", seed=0)
    parked_bus(B, M, x, y, z=0.0, yaw=0.0, livery="flow/30_bus_livery.jpg", seed=0)
    shanti_stupa(B, M, x, y, z=0.0, scale=1.0, seed=0)
    aarati_pavilion(B, M, x, y, yaw=0.0, seed=0)
    floating_diya(B, M, x, y, seed=0, z=0.03)
    diyas(B, M, spots, z=0.03)
    weeping_willow(B, M, x, y, z=0.0, scale=1.0, seed=0)
    lotus_patch(B, M, x, y, z=0.03, radius=3.0, seed=0)
    BUILDERS: dict[str, callable] of all public builders above.
"""
import math
import os
import random
import sys

import bpy

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)
from sets import Batch, hexcol  # noqa: E402

_ROOT = os.path.abspath(os.path.join(_RENDER, "..", ".."))


# ------------------------------------------------------------------ materials

# Cool deep forest greens keep hillside pines and canopies from washing into
# flat tan-brown under warm AgX dusk haze; grass/reed stay olive/straw.
PALETTE = {
    "bark": ("#5a4636", 0.90, 0.18, 0.15, 2.8, False),
    "leaf_dark": ("#153023", 0.88, 0.16, 0.14, 1.4, True),
    "leaf_mid": ("#264c34", 0.84, 0.19, 0.15, 1.3, True),
    "leaf_sun": ("#3d6338", 0.80, 0.21, 0.14, 1.2, True),
    "pine_a": ("#0d261c", 0.90, 0.14, 0.14, 1.1, True),
    "pine_b": ("#173828", 0.86, 0.17, 0.15, 1.1, True),
    "grass_root": ("#394728", 0.82, 0.18, 0.12, 2.2, True),
    "grass_tip": ("#6d7f44", 0.74, 0.22, 0.15, 1.9, True),
    "grass_straw": ("#92844b", 0.76, 0.20, 0.16, 2.0, True),
    "reed": ("#4b5c36", 0.78, 0.19, 0.14, 1.7, True),
    "flower_w": ("#ded7c4", 0.72, 0.24, 0.08, 3.0, True),
    "flower_y": ("#c9892a", 0.70, 0.25, 0.10, 3.0, True),
    "flower_p": ("#b56b77", 0.72, 0.24, 0.10, 3.0, True),
    "moss_stone": ("#59614c", 0.92, 0.20, 0.22, 1.6, False),
    "lightstone": ("#9b9384", 0.86, 0.25, 0.18, 1.8, False),
}

# Built/man-made prop palette: (color, rough, spec, noise_var, noise_scale, two_sided, emit)
PROP_PALETTE = {
    "wood": ("#7a5433", 0.78, 0.22, 0.16, 2.2, False, 0.0),
    "darkwood": ("#3c2919", 0.74, 0.25, 0.14, 2.4, False, 0.0),
    "sign_cream": ("#d8c59a", 0.80, 0.18, 0.10, 1.8, False, 0.0),
    "brick": ("#8f4a35", 0.90, 0.16, 0.20, 2.0, False, 0.0),
    "slate": ("#4e5660", 0.82, 0.25, 0.16, 2.0, False, 0.0),
    "tin": ("#7c8896", 0.55, 0.50, 0.14, 1.8, False, 0.0),
    "metal_dark": ("#2c3038", 0.48, 0.55, 0.10, 2.0, False, 0.0),
    "rubber_dark": ("#1d2024", 0.82, 0.18, 0.06, 2.5, False, 0.0),
    "glass_dark": ("#1e2a2e", 0.18, 0.75, 0.05, 1.5, False, 0.0),
    "bulb_warm": ("#ffb45e", 0.40, 0.30, 0.0, 1.5, False, 3.2),
    "window_warm": ("#e8a95a", 0.60, 0.30, 0.08, 1.5, False, 0.9),
    "canvas_cream": ("#cbbd9c", 0.88, 0.15, 0.12, 1.8, True, 0.0),
    "canvas_red": ("#9c3b2e", 0.88, 0.15, 0.12, 1.8, True, 0.0),
    "canvas_teal": ("#2f6a66", 0.88, 0.15, 0.12, 1.8, True, 0.0),
    "canvas_blue": ("#38557a", 0.88, 0.15, 0.12, 1.8, True, 0.0),
    "canvas_white": ("#ddd6c4", 0.88, 0.15, 0.10, 1.8, True, 0.0),
    "marigold": ("#d98a1f", 0.78, 0.20, 0.10, 2.5, False, 0.0),
    "terracotta": ("#9a5433", 0.84, 0.20, 0.14, 2.0, False, 0.0),
    "kayak_red": ("#a8372c", 0.45, 0.50, 0.08, 2.0, False, 0.0),
    "kayak_yellow": ("#c9a22e", 0.45, 0.50, 0.08, 2.0, False, 0.0),
    "kayak_teal": ("#26706b", 0.45, 0.50, 0.08, 2.0, False, 0.0),
    "vest_orange": ("#d4661c", 0.78, 0.20, 0.10, 2.0, False, 0.0),
    "vest_red": ("#a8322a", 0.78, 0.20, 0.10, 2.0, False, 0.0),
    "vest_blue": ("#2f5d8a", 0.78, 0.20, 0.10, 2.0, False, 0.0),
    "cow_white": ("#d6cdb8", 0.86, 0.18, 0.12, 2.0, False, 0.0),
    "cow_tan": ("#9a7452", 0.86, 0.18, 0.12, 2.0, False, 0.0),
    "cow_dark": ("#2e2621", 0.84, 0.18, 0.08, 2.0, False, 0.0),
    "rope": ("#8a7752", 0.90, 0.12, 0.14, 3.0, False, 0.0),
    # shrine / aarati / aquatic flora
    "stupa_white": ("#f4f1e8", 0.78, 0.22, 0.04, 1.8, False, 0.0),
    "stupa_shade": ("#d8d2c2", 0.84, 0.20, 0.08, 2.0, False, 0.0),
    "gold": ("#e6b43c", 0.34, 0.82, 0.04, 2.2, False, 0.28),
    "gold_bright": ("#f6cd55", 0.28, 0.86, 0.02, 2.2, False, 0.55),
    "brass": ("#b8862f", 0.36, 0.72, 0.07, 2.4, False, 0.0),
    "flame": ("#ffc65a", 0.40, 0.30, 0.0, 1.5, False, 6.0),
    "diya_glow": ("#ffd88a", 0.50, 0.25, 0.0, 1.5, False, 2.2),
    "lotus_pad": ("#1f4a34", 0.70, 0.32, 0.12, 2.2, True, 0.0),
    "lotus_pink": ("#e58fb0", 0.62, 0.26, 0.06, 3.0, True, 0.0),
    "lotus_lav": ("#b295d4", 0.62, 0.26, 0.06, 3.0, True, 0.0),
    "willow_a": ("#4f6f31", 0.80, 0.20, 0.14, 1.8, True, 0.0),
    "willow_b": ("#7d9a45", 0.76, 0.22, 0.14, 1.8, True, 0.0),
}


def _scale_rgba(rgba, k):
    return (min(1.0, rgba[0] * k), min(1.0, rgba[1] * k), min(1.0, rgba[2] * k), 1.0)


def _cached_mat(name, color, rough=0.85, spec=0.2, noise_var=0.14, noise_scale=1.6, two_sided=False, emit=0.0):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not two_sided
    base = hexcol(color)
    m.diffuse_color = base
    nt = m.node_tree
    L = nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError:
        pass
    if emit > 0.0:
        try:
            b.inputs["Emission Color"].default_value = base
            b.inputs["Emission Strength"].default_value = emit
        except KeyError:
            pass
    if noise_var > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = noise_scale
        nz.inputs["Detail"].default_value = 3.0
        nz.inputs["Roughness"].default_value = 0.60
        L(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.28
        ramp.color_ramp.elements[1].position = 0.74
        ramp.color_ramp.elements[0].color = _scale_rgba(base, 1.0 - noise_var)
        ramp.color_ramp.elements[1].color = _scale_rgba(base, 1.0 + noise_var)
        L(nz.outputs["Fac"], ramp.inputs[0])
        L(ramp.outputs["Color"], b.inputs["Base Color"])
        if not two_sided:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.16
            bump.inputs["Distance"].default_value = 0.03
            L(nz.outputs["Fac"], bump.inputs["Height"])
            L(bump.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = base
    return m


def props_materials(pfx="pkp"):
    """Return a cached dict of vegetation, chautari and street-prop materials prefixed with ``pfx``."""
    out = {}
    for key, (col, rough, spec, nvar, nscale, two_sided) in PALETTE.items():
        out[key] = _cached_mat(f"{pfx}_{key}", col, rough, spec, nvar, nscale, two_sided)
    for key, (col, rough, spec, nvar, nscale, two_sided, emit) in PROP_PALETTE.items():
        out[key] = _cached_mat(f"{pfx}_{key}", col, rough, spec, nvar, nscale, two_sided, emit)
    return out


def recolor(M, key, color):
    """Override one palette material's base colour (prefixed set only), keeping its noise breakup."""
    m = M[key]
    base = hexcol(color)
    m.diffuse_color = base
    for n in m.node_tree.nodes:
        if n.type == "VALTORGB":
            e = n.color_ramp.elements
            e[0].color = _scale_rgba(base, 0.86)
            e[1].color = _scale_rgba(base, 1.14)
    return m


# ------------------------------------------------------------------ geometry primitives

def _add(B, mat, verts, faces):
    vs, fs = B.parts.setdefault(mat, ([], []))
    o = len(vs)
    vs.extend(verts)
    fs.extend(tuple(o + i for i in f) for f in faces)


def _norm(v):
    ln = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if ln < 1e-8:
        return (0.0, 0.0, 1.0)
    return (v[0] / ln, v[1] / ln, v[2] / ln)


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _make_ico(subdiv=0):
    t = (1.0 + 5.0 ** 0.5) / 2.0
    vs = [
        _norm((-1, t, 0)), _norm((1, t, 0)), _norm((-1, -t, 0)), _norm((1, -t, 0)),
        _norm((0, -1, t)), _norm((0, 1, t)), _norm((0, -1, -t)), _norm((0, 1, -t)),
        _norm((t, 0, -1)), _norm((t, 0, 1)), _norm((-t, 0, -1)), _norm((-t, 0, 1)),
    ]
    fs = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    for _ in range(subdiv):
        mid = {}
        new_fs = []

        def midpoint(i, j):
            key = (i, j) if i < j else (j, i)
            idx = mid.get(key)
            if idx is None:
                a, b = vs[i], vs[j]
                vs.append(_norm(((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5)))
                idx = len(vs) - 1
                mid[key] = idx
            return idx

        for a, b, c in fs:
            ab = midpoint(a, b)
            bc = midpoint(b, c)
            ca = midpoint(c, a)
            new_fs.extend(((a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)))
        fs = new_fs

    # Ensure every face winds outward.
    clean_fs = []
    for a, b, c in fs:
        va, vb, vc = vs[a], vs[b], vs[c]
        n = _cross(_sub(vb, va), _sub(vc, va))
        ctr = (va[0] + vb[0] + vc[0], va[1] + vb[1] + vc[1], va[2] + vb[2] + vc[2])
        clean_fs.append((a, b, c) if _dot(n, ctr) >= 0.0 else (a, c, b))
    return vs, clean_fs


_ICO0_V, _ICO0_F = _make_ico(0)
_ICO1_V, _ICO1_F = _make_ico(1)


def _add_tube(B, mat, pts, radii, sides=6, cap_bot=False, cap_top=True):
    """Tapered multi-segment tube following ``pts`` with parallel-transport rings."""
    if len(pts) < 2:
        return
    t0 = _norm(_sub(pts[1], pts[0]))
    ref = (1.0, 0.0, 0.0) if abs(t0[0]) < 0.85 else (0.0, 1.0, 0.0)
    u = _norm(_cross(t0, ref))
    v = _norm(_cross(t0, u))
    prev_t = t0

    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            tan = t0
        elif i == len(pts) - 1:
            tan = _norm(_sub(pts[i], pts[i - 1]))
        else:
            tan = _norm(_sub(pts[i + 1], pts[i - 1]))
        # Project previous u onto the plane orthogonal to the new tangent.
        d = _dot(u, tan)
        u_proj = (u[0] - d * tan[0], u[1] - d * tan[1], u[2] - d * tan[2])
        if math.sqrt(_dot(u_proj, u_proj)) < 1e-5:
            alt = (1.0, 0.0, 0.0) if abs(tan[0]) < 0.85 else (0.0, 1.0, 0.0)
            u = _norm(_cross(tan, alt))
        else:
            u = _norm(u_proj)
        v = _norm(_cross(tan, u))
        prev_t = tan
        r = radii[i]
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            ca, sa = math.cos(a), math.sin(a)
            ring.append((
                p[0] + (u[0] * ca + v[0] * sa) * r,
                p[1] + (u[1] * ca + v[1] * sa) * r,
                p[2] + (u[2] * ca + v[2] * sa) * r,
            ))
        rings.append(ring)
    _ = prev_t

    vs = [q for ring in rings for q in ring]
    fs = []
    for i in range(len(rings) - 1):
        b0 = i * sides
        b1 = (i + 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    if cap_bot:
        fs.append(tuple(range(sides - 1, -1, -1)))
    if cap_top:
        top = (len(rings) - 1) * sides
        fs.append(tuple(top + k for k in range(sides)))
    _add(B, mat, vs, fs)


def _organic_clump(B, mat, center, rx, ry, rz, rng, subdiv=1, lobe_amp=0.20, flatten_bot=0.78):
    """Smoothly lobe-displaced organic icosahedron clump (foliage cloud / shrub)."""
    base_v, base_f = (_ICO1_V, _ICO1_F) if subdiv >= 1 else (_ICO0_V, _ICO0_F)
    cx, cy, cz = center
    yaw = rng.uniform(0.0, 2.0 * math.pi)
    pitch = rng.uniform(-0.22, 0.22)
    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    p3 = rng.uniform(0.0, 6.28)
    f1 = rng.uniform(2.2, 3.4)
    f2 = rng.uniform(2.6, 4.1)

    vs = []
    for vx, vy, vz in base_v:
        lobe = (
            math.sin(vx * f1 + p1) * math.cos(vy * f2 + p2)
            + 0.55 * math.sin(vz * 3.1 + vx * 1.9 + p3)
        )
        k = 1.0 + lobe_amp * 0.65 * lobe + rng.uniform(-0.045, 0.045)
        sx = vx * rx * k
        sy = vy * ry * k
        sz = vz * rz * k * (flatten_bot if vz < 0.0 else 1.0)
        # Apply gentle pitch then yaw.
        py = sy * cp - sz * sp
        pz = sy * sp + sz * cp
        wx = sx * cyaw - py * syaw
        wy = sx * syaw + py * cyaw
        vs.append((cx + wx, cy + wy, cz + pz))
    _add(B, mat, vs, base_f)


def _pine_skirt(B, mat, center, radius, drop, thickness, tilt_x, tilt_y, rng, n_boughs=8):
    """Irregular scalloped drooping Himalayan pine canopy whorl (not a crisp cone)."""
    cx, cy, cz = center
    yaw0 = rng.uniform(0.0, 2.0 * math.pi)
    steps = n_boughs * 2
    apex = (cx + tilt_x * 0.05 * radius, cy + tilt_y * 0.05 * radius, cz + drop * 0.68)

    mid_r_ring = []
    out_r_ring = []
    bot_r_ring = []
    for i in range(steps):
        a = yaw0 + 2.0 * math.pi * i / steps + rng.uniform(-0.09, 0.09)
        ca, sa = math.cos(a), math.sin(a)
        is_tip = (i % 2 == 0)
        rmod = rng.uniform(0.95, 1.24) if is_tip else rng.uniform(0.58, 0.78)
        r_out = radius * rmod
        r_mid = radius * (rng.uniform(0.46, 0.58) if is_tip else rng.uniform(0.32, 0.44))
        z_droop = drop * (rng.uniform(0.84, 1.16) if is_tip else rng.uniform(0.40, 0.64))
        z_mid = drop * (rng.uniform(0.16, 0.30) if is_tip else rng.uniform(0.06, 0.18))
        tilt_off_mid = r_mid * (ca * tilt_x + sa * tilt_y)
        tilt_off_out = r_out * (ca * tilt_x + sa * tilt_y)
        mid_r_ring.append((cx + ca * r_mid, cy + sa * r_mid, cz - z_mid + tilt_off_mid))
        out_r_ring.append((cx + ca * r_out, cy + sa * r_out, cz - z_droop + tilt_off_out))
        bot_r_ring.append((
            cx + ca * r_out * 0.74,
            cy + sa * r_out * 0.74,
            cz - z_droop - thickness * (0.65 if is_tip else 0.90) + tilt_off_out * 0.75,
        ))
    bot_center = (cx, cy, cz - drop * 0.42 - thickness)

    vs = [apex] + mid_r_ring + out_r_ring + bot_r_ring + [bot_center]
    i_mid = 1
    i_out = 1 + steps
    i_bot = 1 + 2 * steps
    i_bc = 1 + 3 * steps
    fs = []
    for i in range(steps):
        j = (i + 1) % steps
        # Upper crown cone-to-shoulder & shoulder-to-drooping boughs.
        fs.append((0, i_mid + i, i_mid + j))
        fs.append((i_mid + i, i_out + i, i_out + j, i_mid + j))
        # Outer edge lip and shaded underside closure.
        fs.append((i_out + i, i_bot + i, i_bot + j, i_out + j))
        fs.append((i_bot + i, i_bc, i_bot + j))
    _add(B, mat, vs, fs)


def _blade_strip(B, mat_root, mat_tip, base, yaw, lean, curl, height, width, segs=3, root_segs=1):
    """Curved tapered ribbon blade with darker lower segment(s) and lighter upper/tip segment(s)."""
    bx, by, bz = base
    dx, dy = math.cos(yaw), math.sin(yaw)
    ds = height / segs
    rows = []
    cx, cy, cz = bx, by, bz
    for i in range(segs + 1):
        t = i / segs
        w = width * (0.76 + 0.30 * math.sin(math.pi * min(1.0, t * 2.0))) * (1.0 - 0.95 * (t ** 1.65))
        if i == segs:
            rows.append(((cx, cy, cz),))
        else:
            twist = (0.30 * lean + 0.70 * curl * t) * 0.40
            ct, st = math.cos(twist), math.sin(twist)
            sx, sy, sz = -dy * ct, dx * ct, st * 0.85
            hw = 0.5 * max(w, 0.004)
            rows.append((
                (cx + sx * hw, cy + sy * hw, cz + sz * hw),
                (cx - sx * hw, cy - sy * hw, cz - sz * hw),
            ))
        if i < segs:
            th = lean + curl * ((i + 0.5) / segs)
            cx += ds * math.sin(th) * dx
            cy += ds * math.sin(th) * dy
            cz += ds * math.cos(th)

    for i in range(segs):
        m = mat_root if i < root_segs else mat_tip
        r0 = rows[i]
        r1 = rows[i + 1]
        if len(r1) == 1:
            _add(B, m, [r0[0], r0[1], r1[0]], [(0, 1, 2)])
        else:
            _add(B, m, [r0[0], r0[1], r1[1], r1[0]], [(0, 1, 2, 3)])


# ------------------------------------------------------------------ public builders

def broadleaf_tree(B, M, x, y, z, scale=1.0, seed=0):
    """Pipal/banyan-style broadleaf tree: bent tapered trunk, 3-5 branches, 10-16 organic clumps."""
    rng = random.Random(seed)
    s = float(scale)
    bark = M["bark"]
    l_dark, l_mid, l_sun = M["leaf_dark"], M["leaf_mid"], M["leaf_sun"]

    trunk_h = s * rng.uniform(3.2, 3.8)
    lean_a = rng.uniform(0.0, 2.0 * math.pi)
    lean_m = s * rng.uniform(0.22, 0.52)
    dx, dy = math.cos(lean_a), math.sin(lean_a)

    # Tapered slightly curved trunk rooted just below z for slope tolerance.
    trunk_pts = [
        (x, y, z - 0.05 * s),
        (x + dx * lean_m * 0.12, y + dy * lean_m * 0.12, z + trunk_h * 0.24),
        (x + dx * lean_m * 0.55, y + dy * lean_m * 0.55, z + trunk_h * 0.54),
        (x + dx * lean_m * 0.88 + dy * 0.08 * s, y + dy * lean_m * 0.88 - dx * 0.08 * s, z + trunk_h * 0.82),
        (x + dx * lean_m, y + dy * lean_m, z + trunk_h),
    ]
    trunk_r = [0.44 * s, 0.31 * s, 0.26 * s, 0.22 * s, 0.17 * s]
    _add_tube(B, bark, trunk_pts, trunk_r, sides=7, cap_bot=True, cap_top=True)

    # Short flared root buttresses around base collar (iconic pipal/banyan feel).
    n_roots = rng.randint(3, 4)
    r0_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_roots):
        a = r0_ang + 2.0 * math.pi * k / n_roots + rng.uniform(-0.32, 0.32)
        ca, sa = math.cos(a), math.sin(a)
        _add_tube(
            B, bark,
            [
                (x + ca * 0.22 * s, y + sa * 0.22 * s, z + rng.uniform(0.60, 0.95) * s),
                (x + ca * 0.52 * s, y + sa * 0.52 * s, z + 0.22 * s),
                (x + ca * rng.uniform(0.72, 0.96) * s, y + sa * rng.uniform(0.72, 0.96) * s, z - 0.04 * s),
            ],
            [0.14 * s, 0.12 * s, 0.07 * s], sides=5, cap_bot=True, cap_top=True,
        )

    # 3-5 angled spreading primary limbs carrying canopy anchor points.
    n_br = rng.randint(3, 5)
    b0_ang = rng.uniform(0.0, 2.0 * math.pi)
    canopy_anchors = [(trunk_pts[-1][0], trunk_pts[-1][1], trunk_pts[-1][2] + 1.35 * s)]
    for k in range(n_br):
        a = b0_ang + 2.0 * math.pi * k / n_br + rng.uniform(-0.35, 0.35)
        ca, sa = math.cos(a), math.sin(a)
        t_idx = 2 if (k % 3 == 0) else 3
        p_start = trunk_pts[t_idx]
        reach = s * rng.uniform(1.85, 2.75)
        rise = s * rng.uniform(1.25, 2.15)
        p_mid = (p_start[0] + ca * reach * 0.52, p_start[1] + sa * reach * 0.52, p_start[2] + rise * 0.60)
        p_end = (p_start[0] + ca * reach, p_start[1] + sa * reach, p_start[2] + rise)
        _add_tube(B, bark, [p_start, p_mid, p_end], [0.16 * s, 0.11 * s, 0.06 * s], sides=5, cap_top=True)
        canopy_anchors.append(p_end)

    # 10-16 overlapping displaced organic canopy clumps in 3 cool forest greens.
    crown_cx, crown_cy, crown_cz = trunk_pts[-1][0], trunk_pts[-1][1], z + trunk_h + 1.55 * s
    n_clumps = rng.randint(12, 15)
    # Place lower shaded anchor clumps on branches first so the canopy connects organically.
    for i, anc in enumerate(canopy_anchors):
        if i == 0:
            _organic_clump(
                B, l_mid, (anc[0], anc[1], anc[2] + 0.35 * s),
                1.95 * s, 1.85 * s, 1.35 * s, rng, subdiv=1, lobe_amp=0.22,
            )
        else:
            _organic_clump(
                B, l_dark if (i % 2 == 0) else l_mid,
                (anc[0], anc[1], anc[2] + rng.uniform(0.15, 0.55) * s),
                s * rng.uniform(1.30, 1.75), s * rng.uniform(1.20, 1.65), s * rng.uniform(0.88, 1.20),
                rng, subdiv=1, lobe_amp=0.22,
            )
    rem = max(0, n_clumps - len(canopy_anchors))
    for k in range(rem):
        a = rng.uniform(0.0, 2.0 * math.pi)
        ring_r = s * rng.uniform(0.35, 2.65)
        ox, oy = math.cos(a) * ring_r, math.sin(a) * ring_r
        z_off = s * rng.uniform(-0.35, 1.65)
        # Upper sunlit crown clumps in leaf_sun; lower rim in leaf_dark; body in leaf_mid.
        if z_off > 0.72 * s:
            cm = l_sun
        elif z_off < 0.05 * s and ring_r > 1.3 * s:
            cm = l_dark
        else:
            cm = l_mid if rng.random() < 0.65 else l_sun
        rx = s * rng.uniform(1.15, 1.85) * (1.0 - 0.14 * max(0.0, z_off / (1.8 * s)))
        ry = rx * rng.uniform(0.82, 1.15)
        rz = s * rng.uniform(0.75, 1.15)
        _organic_clump(B, cm, (crown_cx + ox, crown_cy + oy, crown_cz + z_off), rx, ry, rz, rng, subdiv=1, lobe_amp=0.22)


def pine_tree(B, M, x, y, z, scale=1.0, seed=0):
    """Irregular layered Himalayan pine: 5-7 offset/tilted scalloped skirts, bark trunk, small branches."""
    rng = random.Random(seed)
    s = float(scale)
    bark = M["bark"]
    pa, pb = M["pine_a"], M["pine_b"]

    h = s * rng.uniform(8.2, 9.6)
    lean_a = rng.uniform(0.0, 2.0 * math.pi)
    lean_m = s * rng.uniform(0.14, 0.36)
    dx, dy = math.cos(lean_a), math.sin(lean_a)

    trunk_pts = [
        (x, y, z - 0.06 * s),
        (x + dx * lean_m * 0.25, y + dy * lean_m * 0.25, z + h * 0.24),
        (x + dx * lean_m * 0.62, y + dy * lean_m * 0.62, z + h * 0.56),
        (x + dx * lean_m * 0.88, y + dy * lean_m * 0.88, z + h * 0.78),
        (x + dx * lean_m, y + dy * lean_m, z + h * 0.91),
    ]
    _add_tube(B, bark, trunk_pts, [0.36 * s, 0.26 * s, 0.18 * s, 0.11 * s, 0.05 * s], sides=6, cap_bot=True)

    # 5-7 irregular offset/tilted scalloped canopy skirts from lower crown to apex.
    n_tiers = rng.randint(5, 7)
    for t in range(n_tiers):
        u = t / max(1, n_tiers - 1)  # 0 = lowest wide tier, 1 = crown tier
        zc = z + h * (0.28 + 0.64 * u + rng.uniform(-0.025, 0.025))
        # Center follows slight trunk lean plus irregular tier drift.
        drift = 1.0 - 0.72 * u
        cx = x + dx * lean_m * (0.30 + 0.70 * u) + rng.uniform(-0.26, 0.26) * s * drift
        cy = y + dy * lean_m * (0.30 + 0.70 * u) + rng.uniform(-0.26, 0.26) * s * drift
        rad = s * (2.92 * ((1.0 - u) ** 0.80) + 0.46) * rng.uniform(0.88, 1.12)
        drop = s * (1.42 * (1.0 - 0.42 * u)) * rng.uniform(0.88, 1.16)
        thick = s * (0.34 - 0.12 * u)
        tilt_x = rng.uniform(-0.16, 0.16)
        tilt_y = rng.uniform(-0.16, 0.16)
        mat_tier = pa if (t % 2 == 0) else pb
        _pine_skirt(B, mat_tier, (cx, cy, zc), rad, drop, thick, tilt_x, tilt_y, rng, n_boughs=7 + (t < 3))

        # Small angled bark limbs peeking under lower/mid tiers.
        if t < n_tiers - 2:
            n_stubs = 2 if t < 2 else 1
            for _ in range(n_stubs):
                ba = rng.uniform(0.0, 2.0 * math.pi)
                bl = rad * rng.uniform(0.45, 0.72)
                p0 = (cx, cy, zc - drop * 0.62)
                p1 = (cx + math.cos(ba) * bl, cy + math.sin(ba) * bl, zc - drop * 0.90)
                _add_tube(B, bark, [p0, p1], [0.09 * s, 0.04 * s], sides=4, cap_top=True)

        # Asymmetric needle-pad puffs tucked around skirt lobes to break any cone outline.
        n_pads = 3 if t < 3 else (2 if t < n_tiers - 1 else 1)
        for p in range(n_pads):
            pa_ang = rng.uniform(0.0, 2.0 * math.pi)
            pr = rad * rng.uniform(0.28, 0.62) if n_pads > 1 else rad * 0.14
            _organic_clump(
                B, pb if ((t + p) % 2 == 0) else pa,
                (cx + math.cos(pa_ang) * pr, cy + math.sin(pa_ang) * pr, zc - drop * rng.uniform(0.25, 0.65)),
                rad * rng.uniform(0.36, 0.54), rad * rng.uniform(0.30, 0.46), drop * rng.uniform(0.28, 0.40),
                rng, subdiv=0, lobe_amp=0.22, flatten_bot=0.72,
            )

    # Tapered overlapping spire whorl + slim crown shoot seated firmly into the top tier.
    top_x = x + dx * lean_m
    top_y = y + dy * lean_m
    _pine_skirt(
        B, pb, (top_x, top_y, z + h * 0.925),
        0.44 * s, 0.76 * s, 0.15 * s,
        rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08),
        rng, n_boughs=5,
    )
    _organic_clump(
        B, pb, (top_x, top_y, z + h * 0.945),
        0.19 * s, 0.17 * s, 0.42 * s, rng, subdiv=0, lobe_amp=0.16, flatten_bot=0.90,
    )


def shrub(B, M, x, y, z, scale=1.0, seed=0):
    """Small clustered broadleaf bush: 4-6 organic clumps with airy sunlit crown & leaf sprigs."""
    rng = random.Random(seed)
    s = float(scale)
    l_dark, l_mid, l_sun = M["leaf_dark"], M["leaf_mid"], M["leaf_sun"]
    n_clumps = rng.randint(4, 6)
    for k in range(2):
        a = rng.uniform(0.0, 2.0 * math.pi)
        _add_tube(
            B, M["bark"],
            [(x, y, z - 0.03 * s), (x + math.cos(a) * 0.24 * s, y + math.sin(a) * 0.24 * s, z + 0.40 * s)],
            [0.055 * s, 0.028 * s], sides=4, cap_bot=True, cap_top=True,
        )
    for i in range(n_clumps):
        a = (2.0 * math.pi * i / n_clumps) + rng.uniform(-0.38, 0.38)
        rr = 0.0 if i == 0 else s * rng.uniform(0.32, 0.56)
        rx = s * rng.uniform(0.48, 0.68)
        ry = rx * rng.uniform(0.82, 1.16)
        rz = s * rng.uniform(0.38, 0.56)
        is_top = (i == 0 or i == 1)
        cz = z + rz * (1.02 if i == 0 else (0.94 if i == 1 else rng.uniform(0.66, 0.86))) - 0.03 * s
        # Keep only one lower/inner base lobe dark so shrubs stay leafy instead of boulder-like.
        if is_top:
            cm = l_sun
        elif i == n_clumps - 1:
            cm = l_dark
        else:
            cm = l_mid
        _organic_clump(
            B, cm, (x + math.cos(a) * rr, y + math.sin(a) * rr, cz),
            rx, ry, rz, rng, subdiv=1, lobe_amp=0.26, flatten_bot=0.72,
        )
    # Feathery upper leaf sprigs breaking up the silhouette up close.
    for j in range(6):
        sa = (2.0 * math.pi * j / 6.0) + rng.uniform(-0.35, 0.35)
        sr = s * rng.uniform(0.28, 0.54)
        bx = x + math.cos(sa) * sr
        by = y + math.sin(sa) * sr
        bz = z + s * rng.uniform(0.46, 0.72)
        _blade_strip(
            B, l_mid, l_sun if (j % 2 == 0) else l_mid,
            (bx, by, bz), sa + rng.uniform(-0.4, 0.4),
            rng.uniform(0.48, 0.88), rng.uniform(0.32, 0.58),
            s * rng.uniform(0.24, 0.38), s * 0.085, segs=2, root_segs=1,
        )


def grass_clump(B, M, x, y, z=0.0, radius=0.45, count=14, height=0.48, seed=0):
    """Natural grass tuft built from tapered curved 3-segment blade strips (root + tip/straw)."""
    rng = random.Random(seed)
    g_root, g_tip, g_straw = M["grass_root"], M["grass_tip"], M["grass_straw"]
    w_scale = max(0.75, min(1.55, height / 0.48))
    for _ in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = radius * math.sqrt(rng.uniform(0.0, 1.0))
        bx = x + math.cos(ang) * dist
        by = y + math.sin(ang) * dist
        # Blades bias outward slightly from clump center.
        yaw = ang + rng.uniform(-0.95, 0.95)
        bh = height * rng.uniform(0.58, 1.24)
        bw = rng.uniform(0.032, 0.056) * w_scale
        lean = rng.uniform(0.14, 0.48)
        curl = rng.uniform(0.18, 0.56)
        tip_m = g_straw if rng.random() < 0.30 else g_tip
        _blade_strip(B, g_root, tip_m, (bx, by, z - 0.02), yaw, lean, curl, bh, bw, segs=3, root_segs=1)


def grass_field(B, M, rect, z_fn=None, density=0.35, min_dist=0.9, keep_clear_fn=None, seed=0):
    """Deterministically scatter grass clumps over ``(x0, y0, x1, y1)`` with min-distance spacing."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = rect
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    area = (x1 - x0) * (y1 - y0)
    if area <= 0.0 or density <= 0.0:
        return 0
    target = max(1, int(round(area * density)))
    md = max(0.05, float(min_dist))
    md2 = md * md
    inv_cell = 1.0 / md
    grid = {}
    placed = 0
    max_attempts = max(target * 8, 64)
    p1 = rng.uniform(0.0, 6.28)
    p2 = rng.uniform(0.0, 6.28)
    use_drift = area > 40.0

    for _ in range(max_attempts):
        if placed >= target:
            break
        px = rng.uniform(x0, x1)
        py = rng.uniform(y0, y1)
        if use_drift:
            # Gentle organic clumpiness so open lawns don't read as uniform wallpaper.
            drift = 0.5 + 0.25 * math.sin(px * 0.27 + p1) + 0.25 * math.cos(py * 0.23 + p2)
            if rng.random() > (0.42 + 0.58 * drift):
                continue
        if keep_clear_fn is not None and keep_clear_fn(px, py):
            continue
        cx_i = int(math.floor(px * inv_cell))
        cy_i = int(math.floor(py * inv_cell))
        too_close = False
        for gx in range(cx_i - 1, cx_i + 2):
            for gy in range(cy_i - 1, cy_i + 2):
                for ox, oy in grid.get((gx, gy), ()):
                    dx = px - ox
                    dy = py - oy
                    if dx * dx + dy * dy < md2:
                        too_close = True
                        break
                if too_close:
                    break
            if too_close:
                break
        if too_close:
            continue
        grid.setdefault((cx_i, cy_i), []).append((px, py))
        pz = float(z_fn(px, py)) if z_fn is not None else 0.0
        clump_r = rng.uniform(0.36, 0.62)
        clump_n = rng.randint(11, 17)
        clump_h = rng.uniform(0.36, 0.62)
        grass_clump(B, M, px, py, z=pz, radius=clump_r, count=clump_n, height=clump_h, seed=rng.randint(0, 10**6))
        placed += 1
    return placed


def reeds(B, M, x, y, z=-0.08, count=18, height=1.25, seed=0):
    """Tall curved shoreline reed cluster rooted slightly below water with occasional cattail plumes."""
    rng = random.Random(seed)
    g_root, reed_m, straw_m, bark = M["grass_root"], M["reed"], M["grass_straw"], M["bark"]
    for i in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = 0.52 * math.sqrt(rng.uniform(0.0, 1.0))
        bx = x + math.cos(ang) * dist
        by = y + math.sin(ang) * dist
        yaw = ang + rng.uniform(-0.85, 0.85)
        bh = height * rng.uniform(0.72, 1.25)
        bw = rng.uniform(0.044, 0.068)
        lean = rng.uniform(0.05, 0.24)
        curl = rng.uniform(0.14, 0.38)
        tip_m = straw_m if rng.random() < 0.24 else reed_m
        _blade_strip(B, g_root, tip_m, (bx, by, z), yaw, lean, curl, bh, bw, segs=4, root_segs=1)

        # Add slender cattail seed head on ~30% of taller reeds.
        if bh > height * 0.90 and (i % 3 == 0):
            dx, dy = math.cos(yaw), math.sin(yaw)
            sx, sy, sz = bx, by, z
            ds = (bh * 0.92) / 4.0
            for s_i in range(4):
                th = lean + curl * ((s_i + 0.5) / 4.0)
                sx += ds * math.sin(th) * dx
                sy += ds * math.sin(th) * dy
                sz += ds * math.cos(th)
            th_end = lean + curl
            p0 = (sx, sy, sz - 0.14)
            p1 = (sx + 0.16 * math.sin(th_end) * dx, sy + 0.16 * math.sin(th_end) * dy, sz + 0.05 * math.cos(th_end))
            _add_tube(B, bark, [p0, p1], [0.026, 0.022], sides=5, cap_bot=True, cap_top=True)


def wildflower_patch(B, M, x, y, z=0.0, radius=0.9, count=8, seed=0):
    """Clustered bent olive stems, basal leaf tufts, and cupped 5-petal wildflowers."""
    rng = random.Random(seed)
    g_root, g_tip = M["grass_root"], M["grass_tip"]
    colors = (M["flower_y"], M["flower_w"], M["flower_p"])
    # Bias patch toward one dominant flower hue plus a few accents for natural clusters.
    dom = colors[rng.randrange(3)]
    for _ in range(int(count)):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = radius * (rng.uniform(0.0, 1.0) ** 0.65)
        fx = x + math.cos(ang) * dist
        fy = y + math.sin(ang) * dist
        sh = rng.uniform(0.28, 0.52)
        lean_a = rng.uniform(0.0, 2.0 * math.pi)
        lean_d = rng.uniform(0.08, 0.22)
        ldx, ldy = math.cos(lean_a), math.sin(lean_a)
        px_s, py_s = -ldy, ldx
        sway = rng.uniform(-0.04, 0.04)
        p1 = (fx + ldx * lean_d * 0.16 + px_s * sway * 0.5, fy + ldy * lean_d * 0.16 + py_s * sway * 0.5, z + sh * 0.34)
        p2 = (fx + ldx * lean_d * 0.52 + px_s * sway, fy + ldy * lean_d * 0.52 + py_s * sway, z + sh * 0.68)
        tx = fx + ldx * lean_d
        ty = fy + ldy * lean_d
        tz = z + sh
        # Lighter olive-green curved stems avoid dark toothpick reads under dusk shadow.
        _add_tube(
            B, g_tip,
            [(fx, fy, z - 0.02), p1, p2, (tx, ty, tz)],
            [0.011, 0.010, 0.0085, 0.006], sides=4, cap_top=False,
        )
        # 3-blade arching basal leaf tuft + 1 small mid-stem leaf.
        l0 = lean_a + rng.uniform(-0.6, 0.6)
        for li in range(3):
            lyaw = l0 + 2.0 * math.pi * li / 3.0 + rng.uniform(-0.35, 0.35)
            _blade_strip(
                B, g_tip, g_tip, (fx, fy, z - 0.01), lyaw,
                rng.uniform(0.42, 0.66), rng.uniform(0.32, 0.54),
                sh * rng.uniform(0.42, 0.62), rng.uniform(0.032, 0.044), segs=2, root_segs=0,
            )
        _blade_strip(
            B, g_tip, g_tip, p1, lean_a + rng.choice((-1.15, 1.15)),
            rng.uniform(0.60, 0.85), rng.uniform(0.28, 0.48),
            sh * 0.30, 0.030, segs=2, root_segs=0,
        )
        petal_m = dom if rng.random() < 0.62 else colors[rng.randrange(3)]
        center_m = M["flower_y"] if petal_m != M["flower_y"] else M["bark"]
        pr = rng.uniform(0.062, 0.098)
        p0_ang = rng.uniform(0.0, 2.0 * math.pi)
        tilt_u = ldx * 0.32
        tilt_v = ldy * 0.32
        for pi in range(5):
            pa = p0_ang + 2.0 * math.pi * pi / 5.0 + rng.uniform(-0.12, 0.12)
            rx, ry = math.cos(pa), math.sin(pa)
            sx, sy = -ry * pr * 0.36, rx * pr * 0.36
            z_tilt = (rx * tilt_u + ry * tilt_v) * pr
            cup = pr * rng.uniform(0.22, 0.44)
            tip_dip = pr * rng.uniform(-0.08, 0.22)
            v0 = (tx + rx * pr * 0.12, ty + ry * pr * 0.12, tz + 0.004)
            v1 = (tx + rx * pr * 0.54 + sx, ty + ry * pr * 0.54 + sy, tz + cup + z_tilt * 0.6)
            v2 = (tx + rx * pr, ty + ry * pr, tz + cup * 0.85 + tip_dip + z_tilt)
            v3 = (tx + rx * pr * 0.54 - sx, ty + ry * pr * 0.54 - sy, tz + cup + z_tilt * 0.6)
            _add(B, petal_m, [v0, v1, v2, v3], [(0, 1, 2, 3)])
        _organic_clump(B, center_m, (tx, ty, tz + 0.018), pr * 0.20, pr * 0.20, pr * 0.14, rng, subdiv=0, lobe_amp=0.05)


def chautari_platform(B, M, x, y, z=0.0, size=5.2, seed=0):
    """Traditional Nepali square stone resting platform with steps and centered pipal/banyan tree."""
    rng = random.Random(seed)
    s = float(size)
    ms, ls, bark = M["moss_stone"], M["lightstone"], M["bark"]

    # Foundation plinth sunk slightly below z so mild slope edges never float.
    B.box((x, y, z + 0.07), (s + 0.56, s + 0.56, 0.30), ms)
    # Main stone masonry body.
    B.box((x, y, z + 0.47), (s, s, 0.50), ms)
    # Dressed corner quoins for Nepali stonework rhythm.
    qh = s * 0.5 - 0.14
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            B.box((x + sx * qh, y + sy * qh, z + 0.47), (0.38, 0.38, 0.52), ls)
    # Wide overhanging flat stone seating cap.
    B.box((x, y, z + 0.80), (s + 0.36, s + 0.36, 0.16), ls)

    # Opposite two-step flights on -y (lake side) and +y (street side).
    step_w = max(1.4, min(2.1, s * 0.33))
    for sgn in (-1.0, 1.0):
        y_body = y + sgn * (s * 0.5)
        B.box((x, y_body + sgn * 0.22, z + 0.28), (step_w, 0.46, 0.56), ms)
        B.box((x, y_body + sgn * 0.24, z + 0.55), (step_w + 0.06, 0.50, 0.07), ls)
        B.box((x, y_body + sgn * 0.68, z + 0.11), (step_w + 0.10, 0.46, 0.30), ms)
        B.box((x, y_body + sgn * 0.70, z + 0.27), (step_w + 0.16, 0.50, 0.07), ls)
        if sgn < 0.0:
            for cx in (-1.0, 1.0):
                B.box((x + cx * (step_w * 0.5 + 0.14), y_body - 0.46, z + 0.24), (0.24, 0.90, 0.56), ms)
                B.box((x + cx * (step_w * 0.5 + 0.14), y_body - 0.46, z + 0.54), (0.28, 0.94, 0.07), ls)

    # Raised central tree bed collar holding the sacred pipal/banyan.
    bed = max(1.55, min(2.25, s * 0.37))
    B.box((x, y, z + 0.98), (bed, bed, 0.20), ms)
    B.box((x, y, z + 1.11), (bed + 0.14, bed + 0.14, 0.08), ls)
    B.box((x, y, z + 1.10), (bed - 0.34, bed - 0.34, 0.09), bark)

    # Small grass tufts tucked around platform corners for grounded integration.
    off = s * 0.5 + 0.38
    for ci, (sx, sy) in enumerate(((-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0))):
        grass_clump(
            B, M, x + sx * off, y + sy * off, z=z,
            radius=0.34, count=8, height=0.34, seed=seed + 101 + ci,
        )

    tree_scale = 1.18 * (s / 5.2) * rng.uniform(0.95, 1.06)
    broadleaf_tree(B, M, x, y, z + 1.08, scale=tree_scale, seed=seed + 31)


# ------------------------------------------------------------------ prop helpers

def _xf_pt(x, y, z, yaw, lx, ly, lz):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)


def _pbox(L, mat, ox, oy, oz, yaw_deg, lx, ly, lz, sx, sy, sz):
    """Box at rotated-local offset (lx, ly, lz) around (ox, oy, oz), oriented to yaw_deg."""
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    L.box((ox + lx * c - ly * s, oy + lx * s + ly * c, oz + lz), (sx, sy, sz), mat, yaw=yaw_deg)


def _ground(L):
    """Shift a local Batch so its lowest vertex sits at exactly z=0."""
    mz = min(v[2] for vs, _fs in L.parts.values() for v in vs)
    if abs(mz) > 1e-9:
        for mat in list(L.parts.keys()):
            vs, fs = L.parts[mat]
            L.parts[mat] = ([(vx, vy, vz - mz) for vx, vy, vz in vs], fs)


def _flush(B, L, x, y, z, yaw):
    """Merge local-coordinate Batch ``L`` into world Batch ``B`` (translated + rotated about Z)."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for mat, (vs, fs) in L.parts.items():
        wvs = [(x + vx * c - vy * s, y + vx * s + vy * c, z + vz) for vx, vy, vz in vs]
        _add(B, mat, wvs, fs)


def _ellipsoid(L, mat, center, rx, ry, rz, subdiv=1, yaw=0.0):
    base_v, base_f = (_ICO1_V, _ICO1_F) if subdiv >= 1 else (_ICO0_V, _ICO0_F)
    cx, cy, cz = center
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    vs = []
    for vx, vy, vz in base_v:
        sx, sy, sz = vx * rx, vy * ry, vz * rz
        vs.append((cx + sx * c - sy * s, cy + sx * s + sy * c, cz + sz))
    _add(L, mat, vs, base_f)


def _quad(L, mat, pts):
    _add(L, mat, list(pts), [(0, 1, 2, 3)])


def _prism_xz(L, mat, cx, cy, cz, pts, thick):
    """Extruded polygon in local X-Z plane, thickness along Y (polygon CCW viewed from -Y)."""
    n = len(pts)
    y0, y1 = cy - thick * 0.5, cy + thick * 0.5
    vs = [(cx + p[0], y0, cz + p[1]) for p in pts] + [(cx + p[0], y1, cz + p[1]) for p in pts]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for i in range(n):
        j = (i + 1) % n
        fs.append((i, n + i, n + j, j))
    _add(L, mat, vs, fs)


def _hip_roof(L, mat, cx, cy, z_eave, w, d, ridge_len, ridge_h):
    """Four-face hipped roof centered at (cx, cy), ridge along local X."""
    hw, hd, hr = w * 0.5, d * 0.5, ridge_len * 0.5
    v = [
        (cx - hw, cy - hd, z_eave), (cx + hw, cy - hd, z_eave),
        (cx + hw, cy + hd, z_eave), (cx - hw, cy + hd, z_eave),
        (cx - hr, cy, z_eave + ridge_h), (cx + hr, cy, z_eave + ridge_h),
    ]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)]
    _add(L, mat, v, f)


def _sloped_slab(L, mat, x0, x1, y0, y1, z_back, z_front, thick=0.08):
    """Thin sloped roof slab: +Y (back) edge at z_back, -Y (front) edge at z_front."""
    vs = [
        (x0, y0, z_front), (x1, y0, z_front), (x1, y1, z_back), (x0, y1, z_back),
        (x0, y0, z_front - thick), (x1, y0, z_front - thick),
        (x1, y1, z_back - thick), (x0, y1, z_back - thick),
    ]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    _add(L, mat, vs, fs)


def _wheel_y(L, mat_tyre, mat_hub, cx, cz, y0, y1, r, sides=12, hub_r=0.22):
    """Solid disc wheel, axle along local Y, bottom at z=0 when cz == r."""
    ring = [(cx + r * math.cos(-math.pi * 0.5 + 2.0 * math.pi * k / sides),
             cz + r * math.sin(-math.pi * 0.5 + 2.0 * math.pi * k / sides)) for k in range(sides)]
    vs = [(px, y0, pz) for px, pz in ring] + [(px, y1, pz) for px, pz in ring]
    fs = []
    for k in range(sides):
        k2 = (k + 1) % sides
        fs.append((k, k2, sides + k2, sides + k))
    fs.append(tuple(reversed(range(sides))))
    fs.append(tuple(sides + k for k in range(sides)))
    _add(L, mat_tyre, vs, fs)
    if mat_hub is not None and hub_r > 0.0:
        hv = []
        for yy in (y0 - 0.02, y1 + 0.02):
            for k in range(8):
                a = 2.0 * math.pi * k / 8
                hv.append((cx + hub_r * math.cos(a), yy, cz + hub_r * math.sin(a)))
        hf = []
        for k in range(8):
            k2 = (k + 1) % 8
            hf.append((k, k2, 8 + k2, 8 + k))
        hf.append(tuple(reversed(range(8))))
        hf.append(tuple(8 + k for k in range(8)))
        _add(L, mat_hub, hv, hf)


def _spoked_wheel_y(L, mat_rim, mat_spoke, mat_hub, cx, cz, y, r, width=0.10, spokes=10, tube_r=0.045):
    """Spoked cart wheel in local X-Z plane at y, bottom at z=0 when cz == r."""
    ring_r = r - tube_r
    n = 16
    pts = [(cx + ring_r * math.cos(-math.pi * 0.5 + 2.0 * math.pi * i / n), y,
            cz + ring_r * math.sin(-math.pi * 0.5 + 2.0 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        _add_tube(L, mat_rim, [pts[i], pts[(i + 1) % n]], [tube_r, tube_r], sides=5, cap_bot=False, cap_top=False)
    _add_tube(L, mat_hub, [(cx, y - width * 0.65, cz), (cx, y + width * 0.65, cz)],
              [0.075, 0.075], sides=7, cap_bot=True, cap_top=True)
    for i in range(spokes):
        a = -math.pi * 0.5 + 2.0 * math.pi * i / spokes
        p1 = (cx + (ring_r - 0.01) * math.cos(a), y, cz + (ring_r - 0.01) * math.sin(a))
        _add_tube(L, mat_spoke, [(cx, y, cz), p1], [0.022, 0.018], sides=4, cap_bot=False, cap_top=False)


def _qname(prefix, x, y, z, yaw):
    return f"{prefix}_{int(round(x * 10))}_{int(round(y * 10))}_{int(round(z * 10))}_{int(round(yaw)) % 360}"


def _world_tex_mat(name, rel, fallback, center, right, up, width, height, rough=0.74):
    """Planar world-position-mapped texture material for a Batch quad (no UV layer needed).

    Returns ``fallback`` material unchanged when ``rel`` is missing under assets/textures/.
    """
    name = f"{name}_{os.path.splitext(os.path.basename(rel))[0]}"
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    path = rel if os.path.isabs(rel) else os.path.join(_ROOT, "assets", "textures", rel)
    if not os.path.exists(path):
        return fallback
    try:
        img = bpy.data.images.load(path, check_existing=True)
    except Exception:
        return fallback
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    try:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    except KeyError:
        pass
    L(bsdf.outputs[0], out.inputs["Surface"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = center
    L(geo.outputs["Position"], sub.inputs[0])

    def axis_uv(vec, span):
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = vec
        L(sub.outputs["Vector"], dot.inputs[0])
        div = nt.nodes.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.inputs[1].default_value = float(span)
        L(dot.outputs["Value"], div.inputs[0])
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.inputs[1].default_value = 0.5
        L(div.outputs[0], add.inputs[0])
        return add.outputs[0]

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    L(axis_uv(up, height), comb.inputs[1])
    L(axis_uv(right, width), comb.inputs[0])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    tex.interpolation = "Linear"
    L(comb.outputs[0], tex.inputs["Vector"])
    L(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def _kayak_hull(L, mat, cx, cy, cz, length=3.0, width=0.58, height=0.30):
    """Lofted rounded kayak hull along local X centered at (cx, cy, cz)."""
    stations = [(-0.50, 0.10, 0.08), (-0.36, 0.72, 0.72), (-0.18, 0.94, 0.94),
                (0.02, 1.0, 1.0), (0.22, 0.94, 0.94), (0.38, 0.72, 0.72), (0.50, 0.10, 0.08)]
    sides = 6
    rings = []
    for sx, wf, hf in stations:
        x = cx + sx * length
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            yy = math.cos(a) * (width * 0.5) * wf
            zz = math.sin(a) * (height * 0.5) * hf
            if zz > 0.0:
                zz *= 0.82
            ring.append((x, cy + yy, cz + zz))
        rings.append(ring)
    vs = [p for ring in rings for p in ring]
    fs = []
    for i in range(len(rings) - 1):
        b0, b1 = i * sides, (i + 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    fs.append(tuple(range(sides - 1, -1, -1)))
    top = (len(rings) - 1) * sides
    fs.append(tuple(top + k for k in range(sides)))
    _add(L, mat, vs, fs)


# ------------------------------------------------------------------ street / lakeside prop builders

def ticket_kiosk(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Boat-rental ticket kiosk: wooden cabin, hipped slate/tin roof, service window, sign board, warm bulb.

    Args: x,y,z ground-centre origin (z=0 ground); yaw degrees (front = -Y at yaw=0).
    Local footprint: 3.34 x 2.80 m incl. front step (3.34 x 2.52 m roof, 2.9 x 2.1 m base), height 3.56 m.
    Pivot: ground centre.
    Sign uses flow/26_sign_lodge.jpg when present, else cream painted board. Builds into B.
    """
    L = Batch("_kiosk")
    wood, dwood = M["wood"], M["darkwood"]
    stone, stone2 = M["moss_stone"], M["lightstone"]
    slate, tin, bulb, warm = M["slate"], M["tin"], M["bulb_warm"], M["window_warm"]
    # stone plinth + front step
    L.box((0, 0, 0.14), (3.0, 2.3, 0.28), stone)
    L.box((0, 0, 0.29), (3.06, 2.36, 0.05), stone2)
    L.box((0, -1.28, 0.09), (1.2, 0.42, 0.18), stone2)
    # cabin walls + corner posts
    L.box((0, 0.05, 1.30), (2.62, 1.92, 1.98), wood)
    for sx in (-1.28, 1.28):
        for sy in (-0.93, 1.03):
            L.box((sx, sy, 1.34), (0.16, 0.16, 2.12), dwood)
    # wainscot trim + service window front (-Y): warm recessed panel, mullions, frame, open shutters
    L.box((0, -0.93, 0.72), (2.62, 0.08, 0.72), dwood)
    L.box((0, -0.925, 1.54), (1.50, 0.03, 0.78), warm)
    for mx in (-0.50, 0.0, 0.50):
        L.box((mx, -0.95, 1.54), (0.045, 0.05, 0.78), dwood)
    L.box((0, -0.95, 1.54), (1.50, 0.05, 0.045), dwood)
    for (bx, bz, sx_, sz_) in ((0, 1.95, 1.86, 0.09), (0, 1.13, 1.86, 0.09),
                               (-0.88, 1.54, 0.09, 0.95), (0.88, 1.54, 0.09, 0.95)):
        L.box((bx, -0.96, bz), (sx_, 0.10, sz_), dwood)
    L.box((0, -1.12, 1.05), (2.0, 0.36, 0.08), wood)       # service counter shelf
    for sgn in (-1.0, 1.0):
        L.box((sgn * 1.07, -0.97, 1.54), (0.34, 0.05, 0.90), dwood, yaw=sgn * 18.0)
    # side window (+X) with warm glow
    L.box((1.325, 0.05, 1.60), (0.05, 0.74, 0.64), dwood)
    L.box((1.345, 0.05, 1.60), (0.04, 0.58, 0.48), warm)
    # sign board above window front and hanging warm bulb under eave
    L.box((0, -0.99, 2.16), (1.90, 0.10, 0.54), dwood)
    L.box((0, -1.05, 2.16), (1.74, 0.04, 0.42), M["sign_cream"])
    _add_tube(L, dwood, [(0.58, -0.86, 2.30), (0.58, -1.04, 2.12)], [0.025, 0.02], sides=5)
    _ellipsoid(L, bulb, (0.58, -1.04, 2.03), 0.09, 0.09, 0.11, subdiv=0)
    L.box((0.58, -1.04, 2.15), (0.13, 0.13, 0.05), M["metal_dark"])
    # hipped slate roof with overhanging eaves, tin ridge cap and finial
    L.box((0, 0.05, 2.31), (3.16, 2.34, 0.12), dwood)
    _hip_roof(L, slate, 0, 0.05, 2.36, 3.34, 2.52, 1.45, 0.98)
    L.box((0, 0.05, 3.355), (1.50, 0.14, 0.10), tin)
    L.cone((0, 0.05, 3.40), 0.09, 0.02, 0.16, dwood, sides=4, rot=math.pi / 4)
    _ground(L)
    _flush(B, L, x, y, z, yaw)
    # textured sign card mounted on the sign board front (guarded fallback when texture missing)
    cr, sr = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cw = _xf_pt(x, y, z, yaw, 0.0, -1.085, 2.16)
    sm = _world_tex_mat(_qname("pkp_kiosk_sign", x, y, z, yaw), "flow/26_sign_lodge.jpg",
                        M["sign_cream"], cw, (cr, sr, 0.0), (0.0, 0.0, 1.0), 1.66, 0.38, rough=0.70)
    Ls = Batch("_kiosk_sign")
    _quad(Ls, sm, [(-0.83, -1.085, 1.97), (0.83, -1.085, 1.97),
                   (0.83, -1.085, 2.35), (-0.83, -1.085, 2.35)])
    _flush(B, Ls, x, y, z, yaw)


def kayak_rack(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Three stacked kayaks resting on timber A-frames.

    Args: x,y,z ground-centre origin; yaw degrees; seed rotates kayak colour order.
    Local footprint: 3.30 x 1.31 m, height 2.66 m; kayaks run along local X. Pivot: ground centre. Builds into B.
    """
    L = Batch("_kayak_rack")
    wood, dwood, dark = M["wood"], M["darkwood"], M["rubber_dark"]
    for ax in (-1.25, 1.25):
        for sy in (-1.0, 1.0):
            _add_tube(L, dwood, [(ax, sy * 0.60, 0.0), (ax, 0.0, 2.62)],
                      [0.065, 0.055], sides=5, cap_bot=True, cap_top=True)
        L.box((ax, 0.0, 0.07), (0.12, 1.30, 0.10), wood)
        for rz in (0.72, 1.50, 2.28):
            L.box((ax, 0.0, rz), (0.10, 0.86, 0.09), wood)
    for rz in (0.72, 1.50, 2.28):
        for ry in (-0.21, 0.21):
            L.box((0.0, ry, rz - 0.02), (3.30, 0.09, 0.08), dwood)
    cols = [M["kayak_red"], M["kayak_teal"], M["kayak_yellow"]]
    for i, rz in enumerate((0.72, 1.50, 2.28)):
        km = cols[(i + int(seed)) % 3]
        kx = 0.06 if i % 2 == 0 else -0.06
        cz = rz + 0.02 + 0.17
        _kayak_hull(L, km, kx, 0.0, cz, length=3.0, width=0.58, height=0.32)
        _ellipsoid(L, dark, (kx - 0.15, 0.0, cz + 0.135), 0.36, 0.20, 0.04, subdiv=0)
        for strap_x in (-0.72, 0.72):
            L.box((kx + strap_x, 0.0, cz + 0.155), (0.05, 0.54, 0.035), dark)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def lifejacket_rack(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Timber rack of orange/red/blue life jackets hung from a horizontal bar.

    Args: x,y,z ground-centre origin; yaw degrees (front = -Y at 0); seed shifts vest colour cycle.
    Local footprint: 2.44 x 0.46 m, height 1.69 m. Pivot: ground centre. Builds into B.
    """
    L = Batch("_lifejacket_rack")
    wood, dwood, dark = M["wood"], M["darkwood"], M["rubber_dark"]
    for px in (-1.05, 1.05):
        L.box((px, 0.0, 0.07), (0.34, 0.46, 0.14), dwood)
        L.box((px, 0.0, 0.86), (0.11, 0.11, 1.62), dwood)
    L.box((0.0, 0.0, 1.64), (2.36, 0.10, 0.11), wood)
    L.box((0.0, 0.0, 0.56), (2.20, 0.07, 0.07), wood)
    vests = [M["vest_orange"], M["vest_red"], M["vest_blue"]]
    for i, vx in enumerate((-0.86, -0.52, -0.17, 0.17, 0.52, 0.86)):
        vm = vests[(i + int(seed)) % 3]
        L.box((vx, 0.0, 1.59), (0.07, 0.14, 0.10), dark)
        for sgn in (-1.0, 1.0):
            L.box((vx + sgn * 0.10, -0.02, 1.47), (0.055, 0.05, 0.16), vm)
        L.box((vx, -0.02, 1.11), (0.42, 0.17, 0.62), vm)
        L.box((vx, -0.11, 1.01), (0.44, 0.05, 0.07), dark)
        L.box((vx, -0.11, 1.15), (0.06, 0.04, 0.50), dark)
        L.box((vx, -0.03, 0.80), (0.36, 0.15, 0.08), vm)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def cafe_umbrella(B, M, x, y, z=0.0, yaw=0.0, color="red", table=True, chairs=2, seed=0):
    """Lakeside café terrace umbrella with pole, octagonal canopy, optional table and chairs.

    Args: x,y,z ground-centre at pole base; yaw degrees; color in red|teal|blue|cream|yellow;
    table adds pedestal table; chairs = 0..4 chairs around table. seed rotates panel accent order.
    Local footprint: 2.77 x 2.77 m across (canopy 3.0 m diagonal, chairs to ~2.6 m), height 2.98 m.
    Pivot: pole base. Builds into B.
    """
    L = Batch("_cafe_umbrella")
    wood, dwood, metal = M["wood"], M["darkwood"], M["metal_dark"]
    cmap = {"red": M["canvas_red"], "teal": M["canvas_teal"], "blue": M["canvas_blue"],
            "cream": M["canvas_cream"], "yellow": M["flower_y"]}
    cmat = cmap.get(color, M["canvas_red"])
    c2 = M["canvas_cream"] if cmat != M["canvas_cream"] else M["canvas_red"]
    # weighted base + pole
    L.box((0, 0, 0.06), (0.58, 0.58, 0.12), dwood)
    L.box((0, 0, 0.14), (0.42, 0.42, 0.06), metal)
    _add_tube(L, metal, [(0, 0, 0.12), (0, 0, 2.78)], [0.038, 0.032], sides=6, cap_bot=True, cap_top=True)
    # octagonal canopy: alternating panels, hanging valance, underside ribs
    n = 8
    apex = (0.0, 0.0, 2.85)
    for k in range(n):
        a0 = 2.0 * math.pi * k / n + math.pi / 8.0
        a1 = 2.0 * math.pi * (k + 1) / n + math.pi / 8.0
        r = 1.50
        p0 = (r * math.cos(a0), r * math.sin(a0), 2.30)
        p1 = (r * math.cos(a1), r * math.sin(a1), 2.30)
        q0 = (1.47 * math.cos(a0), 1.47 * math.sin(a0), 2.14)
        q1 = (1.47 * math.cos(a1), 1.47 * math.sin(a1), 2.14)
        mp = cmat if ((k + int(seed)) % 2 == 0) else c2
        _add(L, mp, [apex, p0, p1], [(0, 1, 2)])
        _add(L, mp, [p0, q0, q1, p1], [(0, 1, 2, 3)])
        _add_tube(L, dwood, [(0.0, 0.0, 2.80), (r * 0.98 * math.cos(a0), r * 0.98 * math.sin(a0), 2.29)],
                  [0.018, 0.014], sides=4, cap_bot=False, cap_top=False)
    L.cone((0, 0, 2.84), 0.075, 0.02, 0.14, dwood, sides=6)
    if table:
        _add_tube(L, wood, [(0, 0, 0.72), (0, 0, 0.78)], [0.52, 0.52], sides=10, cap_bot=True, cap_top=True)
        _add_tube(L, metal, [(0, 0, 0.06), (0, 0, 0.72)], [0.045, 0.045], sides=6)
        _add_tube(L, metal, [(0, 0, 0.0), (0, 0, 0.06)], [0.30, 0.28], sides=10, cap_bot=True, cap_top=True)
    n_ch = max(0, min(4, int(chairs)))
    for j in range(n_ch):
        if n_ch == 1:
            ang = 0.0
        elif n_ch == 2:
            ang = 0.0 if j == 0 else math.pi
        elif n_ch == 3:
            ang = math.pi * 0.5 * (j * 2 + 0.5)
        else:
            ang = math.pi * 0.5 * j + math.pi * 0.25
        rr = 1.02
        ox, oy = rr * math.cos(ang), rr * math.sin(ang)
        cyaw = math.degrees(math.atan2(-ox, oy))
        for lx, ly in ((-0.17, -0.17), (0.17, -0.17), (-0.17, 0.17), (0.17, 0.17)):
            _pbox(L, dwood, ox, oy, 0.0, cyaw, lx, ly, 0.225, 0.05, 0.05, 0.45)
        _pbox(L, wood, ox, oy, 0.0, cyaw, 0.0, 0.0, 0.47, 0.42, 0.42, 0.06)
        _pbox(L, wood, ox, oy, 0.0, cyaw, 0.0, 0.20, 0.72, 0.42, 0.06, 0.46)
        for lx in (-0.17, 0.17):
            _pbox(L, dwood, ox, oy, 0.0, cyaw, lx, 0.20, 0.62, 0.05, 0.05, 0.30)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def lantern_bollard(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Low warm stone lantern bollard with emissive lantern housing and hipped stone cap.

    Args: x,y,z ground-centre origin; yaw degrees.
    Local footprint: 0.46 x 0.46 m, height 1.45 m. Pivot: ground centre. Builds into B.
    """
    L = Batch("_lantern_bollard")
    stone, stone2, slate = M["moss_stone"], M["lightstone"], M["slate"]
    bulb, dwood = M["bulb_warm"], M["darkwood"]
    L.box((0, 0, 0.08), (0.46, 0.46, 0.16), stone)
    L.box((0, 0, 0.20), (0.36, 0.36, 0.10), stone2)
    L.box((0, 0, 0.52), (0.26, 0.26, 0.56), stone)
    L.box((0, 0, 0.84), (0.42, 0.42, 0.09), stone2)
    L.box((0, 0, 1.02), (0.22, 0.22, 0.28), bulb)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            L.box((sx * 0.145, sy * 0.145, 1.02), (0.06, 0.06, 0.32), stone2)
    L.box((0, 0, 1.19), (0.42, 0.42, 0.08), stone2)
    L.cone((0, 0, 1.23), 0.31, 0.03, 0.17, slate, sides=4, rot=math.pi / 4)
    L.cone((0, 0, 1.39), 0.045, 0.012, 0.06, dwood, sides=6)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def signpost(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Wooden directional signpost with three arrow boards (Tal Barahi / Jetty / Bazaar).

    Args: x,y,z ground-centre origin; yaw degrees (boards face -Y at 0).
    Local footprint: 0.88 x 0.50 m, height 2.26 m. Pivot: ground centre.
    Boards carry painted colour pictograms (saffron=temple/Tal Barahi, blue=jetty, red=bazaar), no text geometry.
    """
    L = Batch("_signpost")
    wood, dwood, stone = M["wood"], M["darkwood"], M["moss_stone"]
    cream = M["sign_cream"]
    L.box((0, 0, 0.09), (0.50, 0.50, 0.18), stone)
    L.box((0, 0, 0.20), (0.36, 0.36, 0.06), M["lightstone"])
    L.box((0, 0, 1.16), (0.14, 0.14, 1.94), dwood)
    L.cone((0, 0, 2.10), 0.11, 0.02, 0.16, M["slate"], sides=4, rot=math.pi / 4)
    boards = [
        (1.94, -1.0, M["marigold"]),
        (1.60, 1.0, M["canvas_blue"]),
        (1.26, 1.0, M["vest_red"]),
    ]
    h = 0.22
    for cz, direction, paint in boards:
        Lb = 0.44
        tip = 0.16
        pts = [(-Lb, -h * 0.5), (Lb - tip, -h * 0.5), (Lb, 0.0), (Lb - tip, h * 0.5), (-Lb, h * 0.5)]
        if direction < 0.0:
            pts = [(-px_, pz_) for (px_, pz_) in pts]
            pts.reverse()
        _prism_xz(L, cream, 0.0, -0.10, cz, pts, 0.06)
        # painted pictogram chips on board face (-Y)
        for k in range(3):
            px_ = direction * (-0.24 + k * 0.22)
            L.box((px_, -0.135, cz), (0.13, 0.012, 0.07), paint if k == 0 else dwood)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def trash_bin(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Wooden slatted barrel trash bin with dark metal hoops and open dark interior.

    Args: x,y,z ground-centre origin; yaw degrees.
    Local footprint: 0.62 x 0.64 m, height 0.90 m. Pivot: ground centre. Builds into B.
    """
    L = Batch("_trash_bin")
    wood, dwood, dark = M["wood"], M["darkwood"], M["rubber_dark"]
    _add_tube(L, dark, [(0, 0, 0.05), (0, 0, 0.84)], [0.22, 0.23], sides=10, cap_bot=True, cap_top=True)
    _add_tube(L, dwood, [(0, 0, 0.0), (0, 0, 0.06)], [0.27, 0.27], sides=10, cap_bot=True, cap_top=True)
    n_slats = 10
    for k in range(n_slats):
        a = 2.0 * math.pi * k / n_slats
        rr = 0.265
        L.box((rr * math.cos(a), rr * math.sin(a), 0.46), (0.15, 0.045, 0.80), wood,
              yaw=math.degrees(a) + 90.0)
    for hz in (0.24, 0.68):
        for k in range(n_slats):
            a = 2.0 * math.pi * k / n_slats
            rr = 0.295
            L.box((rr * math.cos(a), rr * math.sin(a), hz), (0.165, 0.028, 0.055), dwood,
                  yaw=math.degrees(a) + 90.0)
    _add_tube(L, M["metal_dark"], [(0, 0, 0.86), (0, 0, 0.90)], [0.27, 0.26], sides=10, cap_bot=False)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def bazaar_arch(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Carved Nepali timber/brick welcome arch spanning ~7 m with welcome board and marigold garland.

    Args: x,y,z ground-centre origin; yaw degrees. Local beam spans X (legs at x=±3.35); passage runs along Y.
    Local footprint: 8.30 m roof span (X, legs at ±3.35) x 1.90 m depth (Y), height 7.21 m. Pivot: ground centre.
    Clearance: beam underside z=5.35 m; garland lowest point >= 5.26 m (>= 5.2 m clear). Builds into B.
    For a bazaar street running along X, place with yaw=90 so span is across Y.
    """
    L = Batch("_bazaar_arch")
    wood, dwood, brick = M["wood"], M["darkwood"], M["brick"]
    stone, slate, cream = M["moss_stone"], M["slate"], M["sign_cream"]
    red, mar, mar_y, rope = M["canvas_red"], M["marigold"], M["flower_y"], M["rope"]
    for sgn in (-1.0, 1.0):
        px = sgn * 3.35
        L.box((px, 0, 0.275), (0.96, 0.96, 0.55), stone)
        L.box((px, 0, 0.33), (0.86, 0.86, 0.10), M["lightstone"])
        L.box((px, 0, 2.55), (0.78, 0.78, 4.00), brick)
        # carved timber capital block + carved diamond accents
        L.box((px, 0, 4.95), (0.86, 0.86, 0.80), wood)
        for sy in (-1.0, 1.0):
            L.box((px, sy * 0.40, 4.95), (0.56, 0.06, 0.22), dwood)
            L.box((px, sy * 0.40, 4.95), (0.22, 0.07, 0.56), dwood)
        # timber corbel bracket under beam
        L.box((px - sgn * 0.42, 0, 5.275), (0.50, 0.34, 0.15), dwood)
        # small brick crenellations on pier top under roof
        L.box((px, 0, 6.42), (0.50, 0.50, 0.30), brick)
    # main carved timber lintel beam (underside 5.35)
    L.box((0, 0, 5.66), (7.8, 0.72, 0.62), wood)
    for bx in (-3.84, -1.30, 0.0, 1.30, 3.84):
        L.box((bx, 0, 5.66), (0.16 if bx != 0.0 else 0.22, 0.80, 0.66), dwood)
    for sy in (-1.0, 1.0):
        L.box((0, sy * 0.37, 5.49), (7.3, 0.06, 0.10), dwood)
        L.box((0, sy * 0.37, 5.83), (7.3, 0.06, 0.10), dwood)
    # frieze + hipped slate roof
    L.box((0, 0, 6.12), (7.4, 0.80, 0.30), brick)
    _hip_roof(L, slate, 0, 0, 6.27, 8.30, 1.90, 6.50, 0.88)
    L.box((0, 0, 7.16), (6.55, 0.16, 0.10), dwood)
    # welcome board mounted on both faces of the beam (within beam height, no headroom loss)
    for sy in (-1.0, 1.0):
        yb = sy * 0.385
        L.box((0, yb, 5.66), (2.90, 0.06, 0.52), cream)
        L.box((0, yb + sy * 0.02, 5.92), (2.96, 0.05, 0.07), red)
        L.box((0, yb + sy * 0.02, 5.40), (2.96, 0.05, 0.07), red)
        for k in range(7):
            L.box((-1.14 + k * 0.38, yb + sy * 0.045, 5.66), (0.17, 0.025, 0.22),
                  dwood if k % 2 == 0 else mar)
    # marigold garland strung on the front (-Y) face with clearance >= 5.2 m
    nseg = 16
    pts = []
    for i in range(nseg + 1):
        t = i / nseg
        gx = -3.0 + 6.0 * t
        gz = 5.60 - 0.16 * math.sin(math.pi * t)
        pts.append((gx, -0.45, gz))
    for i in range(nseg):
        _add_tube(L, rope, [pts[i], pts[i + 1]], [0.018, 0.018], sides=4, cap_bot=False, cap_top=False)
    for i in range(1, nseg):
        p = pts[i]
        _ellipsoid(L, mar if i % 2 == 0 else mar_y, (p[0], p[1], p[2] - 0.09),
                   0.085, 0.085, 0.085, subdiv=0)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def bus_shelter(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Roadside bus shelter: four posts, tin roof, wooden bench back, route sign board.

    Args: x,y,z ground-centre origin; yaw degrees (open front faces -Y at 0).
    Local footprint: 4.90 x 2.28 m, height 2.58 m. Pivot: ground centre. Builds into B.
    """
    L = Batch("_bus_shelter")
    wood, dwood, stone = M["wood"], M["darkwood"], M["moss_stone"]
    tin, cream, blue, metal = M["tin"], M["sign_cream"], M["canvas_blue"], M["metal_dark"]
    for px in (-2.15, 2.15):
        for py in (-0.75, 0.75):
            L.box((px, py, 0.06), (0.28, 0.28, 0.12), stone)
            L.box((px, py, 1.28), (0.12, 0.12, 2.40), dwood)
    # back wall lower wood + slatted upper panel; half side walls
    L.box((0, 0.78, 0.62), (4.18, 0.08, 1.10), wood)
    L.box((0, 0.78, 1.45), (4.18, 0.06, 0.44), wood)
    for k in range(6):
        L.box((-1.75 + k * 0.70, 0.79, 1.45), (0.05, 0.08, 0.52), dwood)
    for sgn in (-1.0, 1.0):
        L.box((sgn * 2.15, 0.0, 0.62), (0.08, 1.45, 1.10), wood)
        L.box((sgn * 2.15, 0.0, 1.22), (0.10, 1.52, 0.07), dwood)
    # bench seat, backrest slats, legs
    L.box((0, 0.34, 0.48), (3.60, 0.46, 0.08), wood)
    for bz in (0.68, 0.88):
        L.box((0, 0.65, bz), (3.60, 0.06, 0.16), wood)
    for bx in (-1.55, 0.0, 1.55):
        L.box((bx, 0.34, 0.24), (0.12, 0.42, 0.48), dwood)
    # roof slab (back slightly higher) + fascia + cross beams
    _sloped_slab(L, tin, -2.45, 2.45, -1.12, 1.12, 2.58, 2.42, thick=0.07)
    for py in (-0.75, 0.75):
        L.box((0, py, 2.40), (4.55, 0.10, 0.10), dwood)
    L.box((0, -1.12, 2.38), (4.90, 0.07, 0.14), dwood)
    # roof route sign board (front edge) + small timetable board on back wall
    L.box((-1.15, -1.10, 2.10), (1.55, 0.07, 0.46), cream)
    L.box((-1.15, -1.14, 2.22), (1.43, 0.03, 0.07), blue)
    for k in range(3):
        L.box((-1.62 + k * 0.46, -1.14, 2.03), (0.26, 0.03, 0.10), metal)
    L.box((2.0, -0.90, 2.02), (0.58, 0.06, 0.62), dwood)
    for k in range(3):
        L.box((2.0, -0.935, 2.20 - k * 0.16), (0.46, 0.02, 0.06), cream)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def street_cart(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Wooden handcart with two spoked wheels, pull handles, and vegetable crates.

    Args: x,y,z ground-centre origin; yaw degrees (cart length along local X, handles at +X).
    Local footprint: 2.92 x 1.41 m, height 1.13 m. Pivot: ground centre. Builds into B.
    """
    L = Batch("_street_cart")
    wood, dwood, metal = M["wood"], M["darkwood"], M["metal_dark"]
    cream, leaf = M["sign_cream"], M["leaf_mid"]
    # cart bed + side/end boards + undercarriage
    L.box((0.05, 0.0, 0.72), (2.00, 0.95, 0.10), wood)
    for sy in (-1.0, 1.0):
        L.box((0.05, sy * 0.47, 0.82), (2.00, 0.06, 0.22), dwood)
        L.box((0.05, sy * 0.34, 0.62), (1.90, 0.08, 0.10), dwood)
    L.box((-0.94, 0.0, 0.82), (0.06, 0.95, 0.22), dwood)
    L.box((1.04, 0.0, 0.82), (0.06, 0.95, 0.22), dwood)
    # axle + two spoked wheels (rims bottom at z=0)
    _add_tube(L, metal, [(0.12, -0.68, 0.48), (0.12, 0.68, 0.48)], [0.04, 0.04], sides=6,
              cap_bot=True, cap_top=True)
    for sy in (-0.64, 0.64):
        _spoked_wheel_y(L, dwood, wood, metal, 0.12, 0.48, sy, 0.48, width=0.10, spokes=10, tube_r=0.045)
    # pull handles + prop legs grounded at z=0
    for sy in (-0.40, 0.40):
        _add_tube(L, wood, [(1.0, sy, 0.80), (1.95, sy, 0.92)], [0.04, 0.035], sides=6,
                  cap_bot=True, cap_top=True)
        L.box((1.03, sy * 0.80, 0.30), (0.08, 0.08, 0.60), dwood, yaw=0.0)
        L.box((1.02, sy * 0.80, 0.03), (0.16, 0.12, 0.06), dwood)
    _add_tube(L, wood, [(1.85, -0.42, 0.91), (1.85, 0.42, 0.91)], [0.035, 0.035], sides=6,
              cap_bot=True, cap_top=True)
    # three wooden crates of vegetables on the bed (top of bed z=0.77)
    crate_xs = (-0.62, 0.0, 0.62)
    veg_sets = [
        [("vest_orange", 0.07), ("vest_orange", -0.05), ("leaf_mid", 0.04), ("vest_orange", 0.0)],
        [("leaf_sun", 0.0), ("leaf_mid", 0.06), ("leaf_sun", -0.05), ("flower_y", 0.03)],
        [("vest_red", 0.04), ("vest_red", -0.06), ("vest_red", 0.01), ("vest_orange", 0.0)],
    ]
    for ci, cx0 in enumerate(crate_xs):
        cz0 = 0.77
        L.box((cx0, 0.02, cz0 + 0.03), (0.54, 0.54, 0.06), dwood)
        for sy in (-0.25, 0.25):
            L.box((cx0, 0.02 + sy, cz0 + 0.17), (0.56, 0.045, 0.26), wood)
        for sx in (-0.25, 0.25):
            L.box((cx0 + sx, 0.02, cz0 + 0.17), (0.045, 0.54, 0.26), wood)
        for k, (mk, off) in enumerate(veg_sets[ci]):
            ox = -0.13 + (k % 2) * 0.26
            oy = -0.11 + (k // 2) * 0.24 + off
            _ellipsoid(L, M[mk], (cx0 + ox, 0.02 + oy, cz0 + 0.28), 0.105, 0.105, 0.095, subdiv=0)
    # small price board on front side
    L.box((0.55, -0.505, 0.86), (0.42, 0.035, 0.28), cream)
    for k in range(2):
        L.box((0.55, -0.53, 0.92 - k * 0.11), (0.32, 0.02, 0.045), dwood)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def rooftop_kit(B, M, x, y, z=0.0, yaw=0.0, seed=0, crates=True, laundry_B=None):
    """Courtyard/rooftop cluster: water tank on stand, clothesline with laundry quads, terracotta pots, crates.

    Args: x,y,z ground-centre origin; yaw degrees; seed shifts laundry colours/positions;
    crates adds two stacked wooden crates; laundry_B optional separate Batch for the clothesline+laundry
    (for lifelib sway); when None laundry merges into B like everything else.
    Local footprint: 3.80 x 1.97 m, height 2.11 m. Pivot: ground centre. Builds into B (and optional laundry_B).
    """
    L = Batch("_rooftop_core")
    LL = Batch("_rooftop_laundry")
    wood, dwood, stone = M["wood"], M["darkwood"], M["moss_stone"]
    tank, metal, tin, terra = M["rubber_dark"], M["metal_dark"], M["tin"], M["terracotta"]
    rope = M["rope"]
    # --- water tank on timber stand (left)
    tx, ty = -1.35, 0.12
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_tube(L, dwood, [(tx + sx * 0.36, ty + sy * 0.36, 0.0), (tx + sx * 0.24, ty + sy * 0.24, 1.02)],
                      [0.045, 0.040], sides=5, cap_bot=True, cap_top=True)
    for bz, sp in ((0.30, 0.335), (0.76, 0.295)):
        for sy in (-1.0, 1.0):
            _add_tube(L, wood, [(tx - sp, ty + sy * sp, bz), (tx + sp, ty + sy * sp, bz)],
                      [0.028, 0.028], sides=4, cap_bot=False, cap_top=False)
        for sx in (-1.0, 1.0):
            _add_tube(L, wood, [(tx + sx * sp, ty - sp, bz), (tx + sx * sp, ty + sp, bz)],
                      [0.028, 0.028], sides=4, cap_bot=False, cap_top=False)
    L.box((tx, ty, 1.06), (0.74, 0.74, 0.09), wood)
    _add_tube(L, tank, [(tx, ty, 1.10), (tx, ty, 1.98)], [0.35, 0.35], sides=10, cap_bot=True, cap_top=False)
    _add_tube(L, tank, [(tx, ty, 1.98), (tx, ty, 2.10)], [0.35, 0.14], sides=10, cap_bot=False, cap_top=True)
    for bz in (1.25, 1.74):
        _add_tube(L, tin, [(tx, ty, bz), (tx, ty, bz + 0.06)], [0.365, 0.365], sides=10,
                  cap_bot=False, cap_top=False)
    L.box((tx + 0.37, ty, 1.20), (0.10, 0.10, 0.16), metal)
    # --- terracotta water pots
    pots = ((0.18, -0.58, 1.0), (0.58, -0.34, 0.82), (-0.22, -0.78, 0.72))
    for pi, (px, py, s) in enumerate(pots):
        prof = [(0.0, 0.12), (0.04, 0.17), (0.24, 0.235), (0.40, 0.17), (0.44, 0.155)]
        pts = [(px, py, pz * s) for pz, _r in prof]
        rad = [r * s for _pz, r in prof]
        _add_tube(L, terra, pts, rad, sides=8, cap_bot=True, cap_top=False)
        _add_tube(L, M["rubber_dark"], [(px, py, 0.38 * s), (px, py, 0.40 * s)], [0.145 * s, 0.145 * s],
                  sides=8, cap_bot=False, cap_top=True)
        if pi == 0:
            _ellipsoid(L, M["leaf_mid"], (px, py, 0.50 * s), 0.19 * s, 0.19 * s, 0.14 * s, subdiv=0)
    # --- clothesline with laundry (optional separate batch for lifelib sway)
    cl_img = LL if laundry_B is not None else L
    p0 = (0.42, 0.92, 1.74)
    p1 = (1.95, 0.92, 1.74)
    for (pole_x, pole_y) in ((p0[0], p0[1]), (p1[0], p1[1])):
        _add_tube(L, wood, [(pole_x, pole_y, 0.0), (pole_x, pole_y, 1.80)], [0.045, 0.038],
                  sides=5, cap_bot=True, cap_top=True)
        L.box((pole_x, pole_y, 0.05), (0.20, 0.20, 0.10), stone)
    nseg = 8
    rpts = []
    for i in range(nseg + 1):
        t = i / nseg
        rpts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1], p0[2] - 0.14 * math.sin(math.pi * t)))
    for i in range(nseg):
        _add_tube(cl_img, rope, [rpts[i], rpts[i + 1]], [0.014, 0.014], sides=4,
                  cap_bot=False, cap_top=False)
    laundry_mats = [M["canvas_blue"], M["canvas_red"], M["canvas_white"],
                    M["flower_y"], M["canvas_teal"], M["vest_orange"]]
    for i, t in enumerate((0.14, 0.32, 0.50, 0.68, 0.86)):
        lx = p0[0] + (p1[0] - p0[0]) * t
        lz = p0[2] - 0.14 * math.sin(math.pi * t)
        w = 0.34 + (0.04 if i % 2 == 0 else 0.0)
        h = 0.46 + (0.10 if i % 2 == 0 else 0.0)
        lm = laundry_mats[(i + int(seed)) % len(laundry_mats)]
        yq = p0[1] - 0.02
        _quad(cl_img, lm, [(lx - w * 0.5, yq, lz - 0.015), (lx + w * 0.5, yq, lz - 0.015),
                           (lx + w * 0.5, yq, lz - h), (lx - w * 0.5, yq, lz - h)])
        for sgn in (-1.0, 1.0):
            cl_img.box((lx + sgn * w * 0.44, yq - 0.01, lz + 0.01), (0.035, 0.035, 0.07), dwood)
    # --- optional crates
    if crates:
        for (cx, cy, cz, cyaw, cs) in ((1.72, -0.55, 0.17, 0.0, 0.56), (1.66, -0.48, 0.48, 14.0, 0.52)):
            L.box((cx, cy, cz), (cs, cs, 0.32 if cz < 0.4 else 0.30), wood, yaw=cyaw)
            for sy in (-1.0, 1.0):
                L.box((cx, cy + sy * (cs * 0.5 - 0.015), cz + 0.02), (cs + 0.02, 0.04, 0.06), dwood, yaw=cyaw)
            L.box((cx, cy, cz + 0.16), (cs * 0.72, cs * 0.72, 0.02), dwood, yaw=cyaw)
    _ground(L)
    _flush(B, L, x, y, z, yaw)
    if laundry_B is not None:
        _flush(laundry_B, LL, x, y, z, yaw)


def paraglider_v2(B, M, x, y, z=0.0, yaw=0.0, colors=("red", "gold"), seed=0):
    """Multi-cell curved paraglider canopy with suspension lines and seated pilot.

    Args: x,y,z pilot feet/base origin (place at flight height); yaw degrees (heading = local -Y at 0);
    colors = two palette names in red|gold|blue|white|teal|ochre|orange; seed shifts cell striping phase.
    Local footprint: 6.00 m span (X) x 1.60 m chord (Y), height 3.49 m; pilot sits at origin z=0. Builds into B.
    """
    L = Batch("_paraglider")
    cmap = {"red": M["canvas_red"], "gold": M["flower_y"], "blue": M["canvas_blue"],
            "white": M["canvas_white"], "teal": M["canvas_teal"],
            "ochre": M["marigold"], "orange": M["vest_orange"]}
    c0 = cmap.get(colors[0] if len(colors) > 0 else "red", M["canvas_red"])
    c1 = cmap.get(colors[1] if len(colors) > 1 else "gold", M["flower_y"])
    dark = M["rubber_dark"]
    # canopy: 12 chordwise cells, each 3 spanwise stations with mid-cell bulge (scalloped multi-cell arc)
    cells = 12
    half_span = 3.0
    base_z = 3.25
    profile = [(-0.82, 0.02), (-0.38, 0.20), (0.10, 0.22), (0.78, 0.06), (0.10, 0.00), (-0.38, 0.02)]
    np_ = len(profile)

    def ring(x, bulge):
        arc = -0.55 * (x / half_span) ** 2
        out = []
        for (py, pz) in profile:
            out.append((x, py, base_z + arc + pz * (1.0 + bulge)))
        return out

    for ci in range(cells):
        xa = -half_span + 6.0 * ci / cells
        xb = -half_span + 6.0 * (ci + 1) / cells
        xm = 0.5 * (xa + xb)
        ra, rm, rb = ring(xa, 0.0), ring(xm, 0.10), ring(xb, 0.0)
        cm = c0 if ((ci + int(seed)) % 2 == 0) else c1
        for rr0, rr1 in ((ra, rm), (rm, rb)):
            vs = rr0 + rr1
            fs = []
            for k in range(np_):
                k2 = (k + 1) % np_
                fs.append((k, k2, np_ + k2, np_ + k))
            _add(L, cm, vs, fs)
        # end cell caps at the two wingtips
        if ci == 0:
            _add(L, cm, ra, [tuple(reversed(range(np_)))])
        if ci == cells - 1:
            _add(L, cm, rb, [tuple(range(np_))])
    # suspension lines: 4 stations per side down to harness shoulders
    for sgn in (-1.0, 1.0):
        for ax in (1.05, 2.45):
            for ay in (-0.36, 0.24):
                wx = sgn * ax
                wz = base_z - 0.55 * (wx / half_span) ** 2 - 0.02
                _add_tube(L, dark, [(wx, ay, wz), (sgn * 0.23, 0.0, 0.96)],
                          [0.011, 0.011], sides=4, cap_bot=False, cap_top=False)
        # brake line to hand
        wx = sgn * 2.9
        _add_tube(L, dark, [(wx, 0.72, base_z - 0.55 * (wx / half_span) ** 2 + 0.02),
                              (sgn * 0.44, -0.06, 1.18)], [0.010, 0.010], sides=4,
                  cap_bot=False, cap_top=False)
    # pilot: seated harness, legs/boots, torso, raised arms, head + helmet + visor
    L.box((0.0, 0.16, 0.52), (0.42, 0.46, 0.42), dark)
    L.box((0.0, 0.26, 0.80), (0.36, 0.12, 0.46), dark)
    for sgn in (-1.0, 1.0):
        L.box((sgn * 0.14, -0.24, 0.30), (0.16, 0.42, 0.14), M["canvas_teal"])
        L.box((sgn * 0.14, -0.50, 0.08), (0.16, 0.24, 0.16), dark)
        _add_tube(L, M["vest_red"], [(sgn * 0.25, 0.02, 0.98), (sgn * 0.44, -0.06, 1.18)],
                  [0.065, 0.055], sides=5, cap_bot=True, cap_top=True)
        _ellipsoid(L, M["cow_tan"], (sgn * 0.46, -0.07, 1.18), 0.06, 0.06, 0.06, subdiv=0)
    L.box((0.0, 0.02, 0.80), (0.42, 0.26, 0.52), M["vest_red"])
    L.box((0.0, -0.115, 0.82), (0.30, 0.04, 0.30), M["canvas_white"])
    _ellipsoid(L, M["cow_tan"], (0.0, -0.03, 1.28), 0.13, 0.14, 0.15, subdiv=1)
    _ellipsoid(L, M["canvas_white"], (0.0, -0.01, 1.34), 0.155, 0.165, 0.13, subdiv=1)
    L.box((0.0, -0.155, 1.28), (0.22, 0.045, 0.10), M["glass_dark"])
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def bird_flock(B, M, x, y, z=0.0, yaw=0.0, count=7, spread=5.0, seed=0):
    """Small dark V-wing bird flock flying in loose V formation.

    Args: x,y,z formation-base origin (z=0 is lowest bird tip); yaw degrees (heading = local -Y at 0);
    count birds; spread formation width scale (m); seed jitters offsets & wing angles deterministically.
    Local footprint: ~spread x (spread*0.3) m, height up to ~1.0 m (count=7, spread=5: 4.81 x 1.36 x 0.78 m).
    Pivot: formation base. Builds into B.
    """
    rng = random.Random(seed)
    L = Batch("_bird_flock")
    mat = M["rubber_dark"]
    n = max(1, int(count))
    sp = float(spread)
    for i in range(n):
        k = (i + 1) // 2
        side = 0.0 if i == 0 else (1.0 if i % 2 == 1 else -1.0)
        bx = side * k * sp * 0.14 + rng.uniform(-0.22, 0.22)
        by = -k * sp * 0.075 + rng.uniform(-0.18, 0.18)
        bz = 0.10 + (i % 3) * 0.22 + k * 0.07 + rng.uniform(0.0, 0.10)
        span = rng.uniform(0.62, 0.84)
        tip_lift = rng.uniform(0.08, 0.16)
        _ellipsoid(L, mat, (bx, by, bz + 0.045), 0.048, 0.15, 0.045, subdiv=0)
        for sgn in (-1.0, 1.0):
            # swept V wing: front root -> mid leading -> tip -> rear root
            vr = [
                (bx, by - 0.10, bz + 0.04),
                (bx + sgn * span * 0.26, by - 0.01, bz + 0.03 + tip_lift * 0.4),
                (bx + sgn * span * 0.50, by + 0.07, bz + 0.03 + tip_lift),
                (bx, by + 0.11, bz + 0.03),
            ]
            if sgn < 0.0:
                vr.reverse()
            _add(L, mat, vr, [(0, 1, 2), (0, 2, 3)])
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def cow_v2(B, M, x, y, z=0.0, yaw=0.0, pose="rest", variant="tan", seed=0):
    """Rounded Nepali street cow (resting or standing) with hump, horns, ears, tail and colour patches.

    Args: x,y,z ground-centre origin; yaw degrees (head toward -Y at 0);
    pose = "rest" (folded legs) | "stand"; variant = "tan" | "white"; seed varies nothing heavy (deterministic).
    Local footprint: rest 1.20 x 2.35 m, height 1.16 m; stand ~0.95 x 2.30 m, height ~1.86 m. Pivot: ground centre.
    Builds into B.
    """
    rng = random.Random(seed)  # noqa: F841 - reserved for deterministic variation
    L = Batch("_cow")
    if variant == "white":
        base, patch, muzzle = M["cow_white"], M["cow_tan"], M["cow_tan"]
    else:
        base, patch, muzzle = M["cow_tan"], M["cow_white"], M["cow_white"]
    dark, horn = M["cow_dark"], M["sign_cream"]
    if pose == "stand":
        _ellipsoid(L, base, (0, 0.0, 1.04), 0.45, 0.90, 0.45, subdiv=1)
        _ellipsoid(L, base, (0, -0.42, 1.38), 0.20, 0.30, 0.16, subdiv=1)
        _ellipsoid(L, patch, (0.30, 0.24, 1.16), 0.18, 0.34, 0.22, subdiv=1)
        _ellipsoid(L, patch, (-0.28, -0.20, 1.12), 0.16, 0.28, 0.18, subdiv=1)
        for sy in (-0.55, 0.62):
            for sx in (-0.27, 0.27):
                L.box((sx, sy, 0.36), (0.17, 0.17, 0.72), base)
                L.box((sx, sy, 0.05), (0.19, 0.19, 0.10), dark)
        _ellipsoid(L, muzzle, (0, 0.30, 0.64), 0.16, 0.20, 0.14, subdiv=0)
        _ellipsoid(L, base, (0, -0.82, 1.20), 0.22, 0.32, 0.26, subdiv=1)
        _ellipsoid(L, base, (0, -1.10, 1.38), 0.21, 0.25, 0.23, subdiv=1)
        _ellipsoid(L, muzzle, (0, -1.31, 1.28), 0.16, 0.14, 0.12, subdiv=1)
        for sgn in (-1.0, 1.0):
            L.box((sgn * 0.165, -1.20, 1.48), (0.05, 0.05, 0.05), dark)
            L.box((sgn * 0.26, -1.02, 1.50), (0.15, 0.07, 0.08), base, yaw=sgn * 20.0)
            _add_tube(L, horn, [(sgn * 0.11, -1.06, 1.58), (sgn * 0.20, -1.06, 1.76),
                                (sgn * 0.28, -1.04, 1.81)], [0.045, 0.032, 0.012], sides=5, cap_top=True)
        _add_tube(L, base, [(0.0, 0.86, 1.28), (0.0, 1.00, 0.86), (0.0, 1.02, 0.50)],
                  [0.04, 0.03, 0.02], sides=5, cap_top=True)
        _ellipsoid(L, dark, (0.0, 1.02, 0.46), 0.055, 0.06, 0.10, subdiv=0)
    else:
        _ellipsoid(L, base, (0, 0.08, 0.54), 0.50, 0.86, 0.42, subdiv=1)
        _ellipsoid(L, base, (0, -0.42, 0.86), 0.22, 0.30, 0.18, subdiv=1)
        _ellipsoid(L, patch, (0.30, 0.28, 0.76), 0.20, 0.34, 0.17, subdiv=1)
        _ellipsoid(L, patch, (-0.24, -0.30, 0.80), 0.18, 0.26, 0.14, subdiv=1)
        _ellipsoid(L, patch, (0.12, 0.72, 0.62), 0.20, 0.20, 0.16, subdiv=1)
        for sx in (-0.40, 0.40):
            _ellipsoid(L, base, (sx, -0.50, 0.12), 0.16, 0.22, 0.12, subdiv=0)
            _ellipsoid(L, base, (sx, 0.48, 0.14), 0.16, 0.24, 0.14, subdiv=0)
        _ellipsoid(L, base, (0, -0.78, 0.74), 0.24, 0.30, 0.27, subdiv=1)
        _ellipsoid(L, base, (0, -1.06, 0.76), 0.21, 0.25, 0.23, subdiv=1)
        _ellipsoid(L, muzzle, (0, -1.27, 0.66), 0.16, 0.14, 0.12, subdiv=1)
        for sgn in (-1.0, 1.0):
            L.box((sgn * 0.165, -1.16, 0.86), (0.05, 0.05, 0.05), dark)
            L.box((sgn * 0.26, -0.98, 0.87), (0.15, 0.07, 0.08), base, yaw=sgn * 20.0)
            _add_tube(L, horn, [(sgn * 0.11, -1.02, 0.94), (sgn * 0.20, -1.02, 1.12),
                                (sgn * 0.28, -1.00, 1.17)], [0.045, 0.032, 0.012], sides=5, cap_top=True)
        _add_tube(L, base, [(0.44, 0.76, 0.42), (0.58, 0.84, 0.18), (0.62, 0.60, 0.08)],
                  [0.04, 0.032, 0.02], sides=5, cap_top=True)
        _ellipsoid(L, dark, (0.62, 0.55, 0.09), 0.055, 0.09, 0.05, subdiv=0)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def street_dog(B, M, x, y, z=0.0, yaw=0.0, pose="sit", seed=0):
    """Small street dog (sitting or standing) with tan coat, dark ears, pale muzzle and red collar.

    Args: x,y,z ground-centre origin; yaw degrees (head toward -Y at 0); pose = "sit" | "stand".
    Local footprint: sit 0.39 x 0.88 m, height 0.72 m; stand ~0.30 x 0.90 m, height ~0.70 m. Pivot: ground centre.
    Builds into B.
    """
    rng = random.Random(seed)  # noqa: F841 - reserved
    L = Batch("_street_dog")
    base, dark, pale, collar = M["cow_tan"], M["cow_dark"], M["cow_white"], M["vest_red"]
    if pose == "stand":
        _ellipsoid(L, base, (0, 0.02, 0.36), 0.13, 0.32, 0.15, subdiv=1)
        _ellipsoid(L, base, (0, -0.22, 0.38), 0.14, 0.15, 0.16, subdiv=1)
        for sx in (-0.085, 0.085):
            for sy in (-0.25, 0.28):
                L.box((sx, sy, 0.15), (0.06, 0.07, 0.30), base)
                L.box((sx, sy - 0.02, 0.025), (0.075, 0.12, 0.05), base)
        _ellipsoid(L, base, (0, -0.40, 0.53), 0.12, 0.14, 0.12, subdiv=1)
        _ellipsoid(L, pale, (0, -0.53, 0.49), 0.065, 0.10, 0.06, subdiv=0)
        L.box((0, -0.62, 0.50), (0.05, 0.04, 0.04), dark)
        for sgn in (-1.0, 1.0):
            L.box((sgn * 0.09, -0.37, 0.63), (0.075, 0.045, 0.13), dark, yaw=sgn * 14.0)
            L.box((sgn * 0.075, -0.495, 0.57), (0.035, 0.035, 0.035), dark)
        L.box((0, -0.29, 0.44), (0.24, 0.09, 0.05), collar)
        _add_tube(L, base, [(0.0, 0.33, 0.43), (0.0, 0.46, 0.52), (0.0, 0.52, 0.64)],
                  [0.03, 0.025, 0.02], sides=5, cap_top=True)
    else:
        _ellipsoid(L, base, (0, 0.14, 0.24), 0.17, 0.22, 0.23, subdiv=1)
        _ellipsoid(L, base, (0, -0.06, 0.36), 0.14, 0.16, 0.21, subdiv=1)
        for sgn in (-1.0, 1.0):
            L.box((sgn * 0.085, -0.16, 0.17), (0.07, 0.08, 0.34), base)
            L.box((sgn * 0.085, -0.20, 0.025), (0.09, 0.14, 0.05), base)
            L.box((sgn * 0.15, -0.02, 0.035), (0.09, 0.20, 0.07), base)
        _ellipsoid(L, base, (0, -0.16, 0.55), 0.125, 0.14, 0.125, subdiv=1)
        _ellipsoid(L, pale, (0, -0.29, 0.51), 0.065, 0.11, 0.06, subdiv=0)
        L.box((0, -0.395, 0.52), (0.05, 0.04, 0.04), dark)
        for sgn in (-1.0, 1.0):
            L.box((sgn * 0.095, -0.13, 0.65), (0.075, 0.045, 0.13), dark, yaw=sgn * 14.0)
            L.box((sgn * 0.08, -0.255, 0.59), (0.035, 0.035, 0.035), dark)
        L.box((0, -0.05, 0.455), (0.25, 0.20, 0.045), collar)
        _add_tube(L, base, [(0.0, 0.34, 0.16), (0.13, 0.44, 0.20), (0.18, 0.42, 0.36)],
                  [0.035, 0.028, 0.02], sides=5, cap_top=True)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


def parked_bus(B, M, x, y, z=0.0, yaw=0.0, livery="flow/30_bus_livery.jpg", seed=0):
    """Parked intercity tourist bus with rounded roof, grounded wheels, lamps and side livery.

    Args: x,y,z ground-centre origin; yaw degrees (bus length along local X, front = +X at yaw=0;
    aligns with ROAD X axis at yaw=0); livery = texture path under assets/textures/ (missing file falls back
    to red painted sides); seed reserved.
    Local footprint: 8.76 m long incl. bumpers (X, 8.40 m body) x 2.60 m wide (Y, 2.94 m incl. mirrors),
    height 3.25 m; wheels touch z=0. Pivot: ground centre.
    Builds into B.
    """
    L = Batch("_parked_bus")
    cream, red, dark, metal = M["canvas_cream"], M["canvas_red"], M["rubber_dark"], M["metal_dark"]
    tin, glass, bulb, tail = M["tin"], M["glass_dark"], M["bulb_warm"], M["vest_red"]
    # livery side cards (world-mapped planar texture; guarded fallback material)
    cr, sr = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    axis_x = (cr, sr, 0.0)
    center_w = _xf_pt(x, y, z, yaw, 0.0, 0.0, 1.87)
    bname = _qname("pkp_bus_livery", x, y, z, yaw)
    mat_ny = _world_tex_mat(bname + "_a", livery, red, center_w, axis_x, (0.0, 0.0, 1.0),
                            8.36, 1.82, rough=0.48)
    mat_py = _world_tex_mat(bname + "_b", livery, red, center_w, (-axis_x[0], -axis_x[1], 0.0),
                            (0.0, 0.0, 1.0), 8.36, 1.82, rough=0.48)
    # main body + rounded roof + skirt/chassis
    L.box((0, 0, 1.85), (8.40, 2.40, 2.00), cream)
    _ellipsoid(L, cream, (0, 0, 2.82), 4.28, 1.22, 0.42, subdiv=1)
    L.box((0, 0, 0.70), (8.28, 2.34, 0.44), metal)
    L.box((0, 0, 0.94), (8.44, 2.44, 0.07), tin)
    L.box((0, 0, 2.81), (8.44, 2.44, 0.07), tin)
    L.box((-1.15, 0, 3.20), (0.62, 0.62, 0.10), tin)
    # livery cards on both flanks (normals outward)
    _quad(L, mat_ny, [(-4.18, -1.208, 0.96), (4.18, -1.208, 0.96),
                      (4.18, -1.208, 2.78), (-4.18, -1.208, 2.78)])
    _quad(L, mat_py, [(4.18, 1.208, 0.96), (-4.18, 1.208, 0.96),
                      (-4.18, 1.208, 2.78), (4.18, 1.208, 2.78)])
    # windshield, destination board, headlights, grille, front bumper (+X)
    L.box((4.215, 0, 2.15), (0.05, 1.94, 0.92), glass)
    for sy in (-0.50, 0.0, 0.50):
        L.box((4.235, sy, 2.15), (0.03, 0.06, 0.94), cream)
    L.box((4.235, 0, 2.70), (0.055, 1.40, 0.26), M["sign_cream"])
    for k in range(4):
        L.box((4.266, -0.45 + k * 0.30, 2.70), (0.012, 0.18, 0.09), dark)
    for sy in (-0.82, 0.82):
        L.box((4.24, sy, 1.16), (0.07, 0.34, 0.20), bulb)
    L.box((4.235, 0, 1.14), (0.06, 1.05, 0.26), metal)
    L.box((4.30, 0, 0.72), (0.16, 2.46, 0.26), metal)
    # rear window, tail lamps, plate, bumper (-X)
    L.box((-4.215, 0, 2.12), (0.05, 1.88, 0.82), glass)
    for sy in (-0.94, 0.94):
        L.box((-4.24, sy, 1.18), (0.06, 0.20, 0.28), tail)
    L.box((-4.235, 0, 1.55), (0.05, 0.52, 0.17), M["sign_cream"])
    L.box((-4.30, 0, 0.72), (0.16, 2.46, 0.26), metal)
    # side door seams + mirrors (front +X)
    for sx in (2.95, 3.55):
        L.box((sx, -1.215, 1.82), (0.035, 0.02, 1.78), dark)
        L.box((sx, 1.215, 1.82), (0.035, 0.02, 1.78), dark)
    for sy in (-1.0, 1.0):
        _add_tube(L, dark, [(4.05, sy * 1.18, 2.26), (4.12, sy * 1.38, 2.34)],
                  [0.025, 0.025], sides=4, cap_bot=False, cap_top=False)
        L.box((4.12, sy * 1.40, 2.22), (0.09, 0.14, 0.30), dark)
    # four wheels, bottoms exactly at z=0
    for wx in (2.65, -2.55):
        for sgn in (-1.0, 1.0):
            y0, y1 = (1.02, 1.30) if sgn > 0 else (-1.30, -1.02)
            _wheel_y(L, dark, tin, wx, 0.52, y0, y1, 0.52, sides=12, hub_r=0.22)
    _ground(L)
    _flush(B, L, x, y, z, yaw)


# ------------------------------------------------------------------ landmarks & aarati / aquatic props

def _scale_local(L, s):
    if abs(s - 1.0) > 1e-9:
        for mat in list(L.parts.keys()):
            vs, fs = L.parts[mat]
            L.parts[mat] = ([(vx * s, vy * s, vz * s) for vx, vy, vz in vs], fs)


def _dome(B, mat, cx, cy, cz, radius, height, sides=24, rings=7):
    """Smooth hemispherical dome sitting on z=cz, apex at cz+height."""
    vs = []
    for i in range(rings):
        phi = (math.pi * 0.5) * (i / rings)
        r = radius * math.cos(phi)
        z = cz + height * math.sin(phi)
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            vs.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    top_i = len(vs)
    vs.append((cx, cy, cz + height))
    fs = []
    for i in range(rings - 1):
        b0, b1 = i * sides, (i + 1) * sides
        for k in range(sides):
            k2 = (k + 1) % sides
            fs.append((b0 + k, b0 + k2, b1 + k2, b1 + k))
    b0 = (rings - 1) * sides
    for k in range(sides):
        fs.append((b0 + k, b0 + (k + 1) % sides, top_i))
    _add(B, mat, vs, fs)


def _prayer_flags(L, M, p0, p1, count, rng, sag=0.6, flag_h=0.44, flag_w=0.36):
    """Rope line with alternating five-colour Tibetan prayer flags hanging along it."""
    mats = (M["canvas_blue"], M["canvas_white"], M["canvas_red"], M["leaf_sun"], M["flower_y"])
    pts = []
    for i in range(count + 1):
        t = i / count
        pts.append((
            p0[0] + (p1[0] - p0[0]) * t,
            p0[1] + (p1[1] - p0[1]) * t,
            p0[2] + (p1[2] - p0[2]) * t - sag * math.sin(math.pi * t),
        ))
    for i in range(count):
        _add_tube(L, M["rope"], [pts[i], pts[i + 1]], [0.020, 0.020], sides=3, cap_bot=False, cap_top=False)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = max(1e-6, math.hypot(dx, dy))
    nx, ny = -dy / ln, dx / ln
    for i in range(count):
        a, b = pts[i], pts[i + 1]
        mx, my, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2]) - 0.02
        hw = flag_w * 0.5
        sway = rng.uniform(-0.07, 0.07)
        v = [
            (mx - nx * hw, my - ny * hw, mz),
            (mx + nx * hw, my + ny * hw, mz),
            (mx + nx * (hw + sway), my + ny * (hw + sway), mz - flag_h),
            (mx - nx * (hw + sway), my - ny * (hw + sway), mz - flag_h),
        ]
        _add(L, mats[i % 5], v, [(0, 1, 2, 3)])


def shanti_stupa(B, M, x, y, z=0.0, scale=1.0, seed=0):
    """World Peace Pagoda: two-tier white stepped plinth, hemisphere dome, 4 gold Buddha niches, gilded spire.

    Args: x,y,z base-centre origin; scale uniform (1.0 = ~29 m tall, 27 m base spread); seed varies flag flutter.
    Local footprint: 27.0 x 27.0 m plinth + 4 corner flag poles, height ~29.3 m. Pivot: ground centre. Builds into B.
    """
    rng = random.Random(seed)
    L = Batch("_shanti_stupa")
    white, shade, stone = M["stupa_white"], M["stupa_shade"], M["lightstone"]
    gold, bright, dark = M["gold"], M["gold_bright"], M["darkwood"]

    # Base slab + two white tiers with wider circumambulation terrace floors
    L.box((0, 0, 0.45), (27.0, 27.0, 0.90), shade)
    L.box((0, 0, 1.90), (22.0, 22.0, 2.00), white)
    L.box((0, 0, 3.10), (23.2, 23.2, 0.40), stone)
    L.box((0, 0, 4.55), (17.2, 17.2, 2.50), white)
    L.box((0, 0, 6.00), (18.4, 18.4, 0.40), stone)
    # Low white parapet lips around both terraces
    for sgn in (-1.0, 1.0):
        L.box((0, sgn * 11.40, 3.52), (23.2, 0.36, 0.46), white)
        L.box((sgn * 11.40, 0, 3.52), (0.36, 23.2, 0.46), white)
        L.box((0, sgn * 9.02, 6.42), (18.4, 0.32, 0.46), white)
        L.box((sgn * 9.02, 0, 6.42), (0.32, 18.4, 0.46), white)
    # Cardinal stair flights up both tiers (local front = -Y, rotated 4 ways)
    for k in range(4):
        yaw = 90.0 * k
        for i in range(6):
            h = (i + 1) * 0.55
            _pbox(L, shade, 0, 0, 0, yaw, 0.0, -13.15 + i * 0.43, h * 0.5, 2.6, 0.46, h)
        for i in range(5):
            h = (i + 1) * 0.58
            _pbox(L, white, 0, 0, 0, yaw, 0.0, -10.30 + i * 0.36, 3.30 + h * 0.5, 2.0, 0.40, h)

    # Cylindrical drum + moulding collar + smooth white dome
    L.cone((0, 0, 6.20), 6.90, 6.90, 0.45, stone, sides=24)
    L.cone((0, 0, 6.55), 6.40, 6.40, 1.65, white, sides=24)
    L.cone((0, 0, 8.10), 6.58, 6.58, 0.30, white, sides=24)
    _dome(L, white, 0.0, 0.0, 8.30, 6.25, 5.60, sides=24, rings=7)

    # Four cardinal gilded Buddha niche recesses on the drum/dome face
    for k in range(4):
        N = Batch("_stupa_niche")
        outer = [(-1.25, 0.0), (1.25, 0.0), (1.25, 2.30), (0.95, 2.95), (0.0, 3.45),
                 (-0.95, 2.95), (-1.25, 2.30)]
        inner = [(-0.95, 0.12), (0.95, 0.12), (0.95, 2.22), (0.70, 2.76), (0.0, 3.12),
                 (-0.70, 2.76), (-0.95, 2.22)]
        _prism_xz(N, gold, 0.0, -6.55, 6.75, outer, 0.40)
        _prism_xz(N, dark, 0.0, -6.62, 6.75, inner, 0.10)
        bz = 6.75
        _ellipsoid(N, bright, (0.0, -6.86, bz + 0.38), 0.72, 0.30, 0.24, subdiv=1)   # lotus seat / lap
        _ellipsoid(N, bright, (0.0, -6.86, bz + 1.40), 0.46, 0.28, 0.62, subdiv=1)   # torso
        _ellipsoid(N, gold, (0.0, -6.84, bz + 2.28), 0.34, 0.06, 0.34, subdiv=0)     # halo
        _ellipsoid(N, bright, (0.0, -6.88, bz + 2.28), 0.24, 0.22, 0.26, subdiv=1)   # head
        _flush(L, N, 0.0, 0.0, 0.0, 90.0 * k)

    # Gilded harmika on dome apex + stacked tiered golden spire + finial
    L.box((0, 0, 13.82), (3.30, 3.30, 0.40), gold)
    L.box((0, 0, 14.75), (2.40, 2.40, 1.70), gold)
    for k in range(4):
        for sgn in (-1.0, 1.0):
            _pbox(L, dark, 0, 0, 0, 90.0 * k, sgn * 0.55, -1.21, 14.78, 0.42, 0.05, 0.80)
    L.box((0, 0, 15.70), (3.05, 3.05, 0.34), bright)
    zz = 15.88
    for i in range(11):
        t = i / 10.0
        r = 1.68 * (1.0 - 0.80 * t)
        L.cone((0, 0, zz), r, r * 0.82, 0.92, gold if i % 2 == 0 else bright, sides=14)
        zz += 0.92 + 0.06
        L.cone((0, 0, zz - 0.06), r * 0.95, r * 0.95, 0.09, bright, sides=14)
    _ellipsoid(L, gold, (0.0, 0.0, zz + 0.28), 0.46, 0.46, 0.46, subdiv=1)
    L.cone((0, 0, zz + 0.62), 0.24, 0.02, 1.85, bright, sides=8)
    _ellipsoid(L, bright, (0.0, 0.0, zz + 2.55), 0.12, 0.12, 0.12, subdiv=0)

    # Four corner poles with drooping prayer-flag lines from the spire
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 10.7, sy * 10.7
            L.box((px, py, 6.35), (0.26, 0.26, 6.10), dark)          # pole z 3.30..9.40
            _ellipsoid(L, gold, (px, py, 9.52), 0.17, 0.17, 0.17, subdiv=0)
            _prayer_flags(L, M, (sx * 1.15, sy * 1.15, 18.70), (px, py, 9.55), 10, rng, sag=1.05)

    _scale_local(L, float(scale))
    _ground(L)
    _flush(B, L, x, y, z, 0.0)


def _bell(L, M, cx, cy, top_z, size=1.0, chain=0.30):
    """Hanging ceremonial brass bell with dark clapper on a short chain."""
    brass, gold, dark = M["brass"], M["gold"], M["metal_dark"]
    zt = top_z - chain * size
    _add_tube(L, dark, [(cx, cy, top_z), (cx, cy, zt)], [0.022 * size, 0.022 * size],
              sides=4, cap_bot=True, cap_top=True)
    L.cone((cx, cy, zt - 0.16 * size), 0.10 * size, 0.15 * size, 0.16 * size, brass, sides=8)
    L.cone((cx, cy, zt - 0.44 * size), 0.24 * size, 0.11 * size, 0.28 * size, brass, sides=10)
    L.cone((cx, cy, zt - 0.48 * size), 0.27 * size, 0.25 * size, 0.05 * size, gold, sides=10)
    _ellipsoid(L, dark, (cx, cy, zt - 0.51 * size), 0.06 * size, 0.06 * size, 0.08 * size, subdiv=0)


def _aarati_cup(L, M, ox, oy, tz):
    """Small brass oil-lamp cup with teardrop flame and warm glow disc."""
    brass, gold, flame, glow = M["brass"], M["gold"], M["flame"], M["diya_glow"]
    L.cone((ox, oy, tz), 0.055, 0.115, 0.09, brass, sides=8)
    L.cone((ox, oy, tz + 0.09), 0.118, 0.104, 0.028, gold, sides=8)
    _ellipsoid(L, glow, (ox, oy, tz + 0.115), 0.090, 0.090, 0.045, subdiv=0)
    L.cone((ox, oy, tz + 0.115), 0.036, 0.0, 0.19, flame, sides=5)
    _ellipsoid(L, flame, (ox, oy, tz + 0.185), 0.050, 0.050, 0.105, subdiv=0)


def _aarati_lamp(L, M, cx, cy, base_z, height=1.45):
    """Multi-tiered brass aarati lamp stand: pedestal pole, 3 tiers of 7 flaming cups, finial."""
    brass, gold, dark = M["brass"], M["gold"], M["darkwood"]
    L.cone((cx, cy, base_z), 0.34, 0.30, 0.10, brass, sides=10)
    L.cone((cx, cy, base_z + 0.10), 0.24, 0.16, 0.14, gold, sides=10)
    L.cone((cx, cy, base_z + 0.24), 0.10, 0.068, height - 0.24, brass, sides=8)
    top = base_z + height
    tiers = (
        (base_z + height * 0.60, 0.38, 3, 0.0),
        (base_z + height * 0.80, 0.25, 3, math.pi / 3.0),
        (base_z + height * 0.97, 0.0, 1, 0.0),
    )
    for tz, radius, count, phase in tiers:
        if radius > 0.0:
            for k in range(count):
                a = phase + 2.0 * math.pi * k / count
                ox, oy = cx + radius * math.cos(a), cy + radius * math.sin(a)
                _add_tube(L, brass, [(cx, cy, tz - 0.10), (ox, oy, tz)], [0.024, 0.018],
                          sides=4, cap_bot=False, cap_top=False)
                _aarati_cup(L, M, ox, oy, tz)
        else:
            _aarati_cup(L, M, cx, cy, tz)
    _add_tube(L, dark, [(cx, cy, top), (cx, cy, top + 0.16)], [0.032, 0.022], sides=5,
              cap_bot=True, cap_top=True)
    _ellipsoid(L, gold, (cx, cy, top + 0.22), 0.055, 0.055, 0.085, subdiv=0)


def _garland_swag(L, M, p0, p1, sag=0.34, step=0.23):
    """Marigold garland swag (rope + alternating orange/gold bloom balls)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = max(1e-6, math.hypot(dx, dy))
    n = max(6, int(round(ln / step)))
    pts = [(p0[0] + dx * i / n, p0[1] + dy * i / n,
            p0[2] + (p1[2] - p0[2]) * i / n - sag * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        _add_tube(L, M["rope"], [pts[i], pts[i + 1]], [0.018, 0.018], sides=4, cap_bot=False, cap_top=False)
    for i in range(1, n):
        p = pts[i]
        m = (M["marigold"], M["flower_y"], M["marigold"], M["leaf_sun"])[i % 4]
        r = 0.095 if m is not M["leaf_sun"] else 0.062
        _ellipsoid(L, m, (p[0], p[1], p[2] - 0.075), r, r, r, subdiv=0)


def _railing(L, M, p0, p1, z0, spacing=0.55):
    """Brass railing segment with top/mid rails, balusters and gold ball finials."""
    brass, gold = M["brass"], M["gold"]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy)
    top = z0 + 0.95
    for z, r in ((top, 0.046), (z0 + 0.58, 0.028), (z0 + 0.20, 0.028)):
        _add_tube(L, brass, [(p0[0], p0[1], z), (p1[0], p1[1], z)], [r, r], sides=6, cap_bot=True, cap_top=True)
    n = max(2, int(round(ln / spacing)))
    for i in range(n + 1):
        t = i / n
        bx, by = p0[0] + dx * t, p0[1] + dy * t
        _add_tube(L, brass, [(bx, by, z0 + 0.02), (bx, by, top - 0.04)], [0.028, 0.022], sides=5,
                  cap_bot=True, cap_top=True)
        if i in (0, n):
            _ellipsoid(L, gold, (bx, by, top + 0.12), 0.075, 0.075, 0.085, subdiv=0)
            _add_tube(L, brass, [(bx, by, top), (bx, by, top + 0.08)], [0.045, 0.035], sides=6,
                      cap_bot=True, cap_top=True)


def aarati_pavilion(B, M, x, y, z=0.0, yaw=0.0, seed=0):
    """Carved stone lakeside aarati platform: open pillared pavilion, brass railings, bells, marigold toran, 3 flame lamps.

    Args: x,y,z ground-centre origin; yaw degrees (front steps/lamps face -Y at 0); seed varies garland/gold accents.
    Local footprint: 8.2 x 6.0 m roof (deck 7.8 x 5.6 + front steps), height ~5.4 m. Pivot: ground centre.
    Lamps: 3 multi-tiered brass stands, 7 flaming cups each (21 flames). Builds into B.
    """
    L = Batch("_aarati_pavilion")
    stone, stone2, slate = M["moss_stone"], M["lightstone"], M["slate"]
    wood, dwood, brick = M["wood"], M["darkwood"], M["brick"]
    brass, gold = M["brass"], M["gold"]
    deck = 0.54
    # Low carved stone deck: plinth body, overhanging dressed cap, front steps
    L.box((0, 0, 0.11), (7.8, 5.6, 0.22), stone)
    L.box((0, 0, 0.33), (7.4, 5.2, 0.22), stone)
    L.box((0, 0, 0.49), (7.7, 5.5, 0.10), stone2)
    # carved pilaster strips + corner quoins on deck face
    for cx in (-3.55, -1.8, 0.0, 1.8, 3.55):
        for sy in (-1.0, 1.0):
            L.box((cx, sy * 2.62, 0.32), (0.22, 0.10, 0.38), stone2)
    L.box((0, -2.98, 0.18), (2.4, 0.42, 0.36), stone2)
    L.box((0, -3.40, 0.09), (2.7, 0.42, 0.18), stone)
    # Four carved stone/wood posts with capitals and brackets
    for px in (-3.20, 3.20):
        for py in (-2.10, 2.10):
            L.box((px, py, deck + 0.21), (0.60, 0.60, 0.42), stone2)
            L.box((px, py, deck + 0.46), (0.50, 0.50, 0.08), stone)
            L.box((px, py, deck + 1.64), (0.36, 0.36, 2.30), brick)
            for sy in (-1.0, 1.0):
                L.box((px, py + sy * 0.185, deck + 1.30), (0.42, 0.05, 0.18), stone2)
            L.box((px, py, deck + 2.94), (0.48, 0.48, 0.36), dwood)
            L.box((px, py, deck + 3.14), (0.62, 0.62, 0.12), stone2)
    beam_z = deck + 2.96
    L.box((0, -2.10, beam_z), (7.0, 0.30, 0.36), dwood)
    L.box((0, 2.10, beam_z), (7.0, 0.30, 0.36), dwood)
    for px in (-3.20, 3.20):
        L.box((px, 0, beam_z), (0.30, 4.5, 0.36), dwood)
    L.box((0, 0, beam_z + 0.12), (7.2, 4.9, 0.10), wood)
    # Hipped slate roof with timber ridge and gold finial
    _hip_roof(L, slate, 0, 0, beam_z + 0.20, 8.3, 6.0, 5.5, 1.28)
    L.box((0, 0, beam_z + 1.52), (5.9, 0.18, 0.12), dwood)
    L.cone((0, 0, beam_z + 1.56), 0.16, 0.04, 0.42, dwood, sides=6)
    _ellipsoid(L, gold, (0, 0, beam_z + 2.04), 0.10, 0.10, 0.14, subdiv=0)

    # Brass railings: back + both sides + short front returns flanking the steps
    _railing(L, M, (-3.20, 2.10), (3.20, 2.10), deck)
    _railing(L, M, (-3.20, -2.10), (-3.20, 2.10), deck)
    _railing(L, M, (3.20, -2.10), (3.20, 2.10), deck)
    _railing(L, M, (-3.20, -2.10), (-1.45, -2.10), deck)
    _railing(L, M, (1.45, -2.10), (3.20, -2.10), deck)

    # Hanging ceremonial brass bells under the front lintel
    for bx in (-2.35, -0.80, 0.80, 2.35):
        _bell(L, M, bx, -2.22, beam_z - 0.16, size=1.0, chain=0.22)

    # Marigold toran swags across front lintel and both side beams
    for a, b in ((-3.20, -1.08), (-1.08, 1.08), (1.08, 3.20)):
        _garland_swag(L, M, (a, -2.28, beam_z - 0.10), (b, -2.28, beam_z - 0.10), sag=0.36)
    for sx in (-1.0, 1.0):
        _garland_swag(L, M, (sx * 3.28, -2.10, beam_z - 0.10), (sx * 3.28, 2.10, beam_z - 0.10), sag=0.32)

    # Offering table with brass thali, kalash, vermilion bowls and marigold basket
    ty = 1.15
    L.box((0, ty, deck + 0.78), (1.95, 0.85, 0.11), wood)
    L.box((0, ty, deck + 0.72), (1.85, 0.75, 0.05), dwood)
    for lx in (-0.82, 0.82):
        for ly in (ty - 0.31, ty + 0.31):
            L.box((lx, ly, deck + 0.36), (0.11, 0.11, 0.72), dwood)
    tz = deck + 0.84
    L.cone((-0.55, ty, tz), 0.27, 0.27, 0.045, brass, sides=12)
    L.cone((-0.55, ty, tz + 0.045), 0.21, 0.17, 0.05, gold, sides=10)
    L.cone((-0.22, ty + 0.05, tz), 0.11, 0.07, 0.17, brass, sides=10)
    _ellipsoid(L, gold, (-0.22, ty + 0.05, tz + 0.20), 0.045, 0.045, 0.06, subdiv=0)
    for bx, by, bm in ((0.22, ty - 0.12, M["terracotta"]), (0.48, ty + 0.14, brass)):
        L.cone((bx, by, tz), 0.085, 0.105, 0.085, bm, sides=10)
        _ellipsoid(L, M["canvas_red"] if bm is M["terracotta"] else M["diya_glow"],
                   (bx, by, tz + 0.095), 0.075, 0.075, 0.025, subdiv=0)
    L.cone((0.72, ty - 0.10, tz), 0.16, 0.23, 0.14, wood, sides=10)
    _ellipsoid(L, M["marigold"], (0.72, ty - 0.10, tz + 0.18), 0.23, 0.23, 0.12, subdiv=1)
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0 + 0.4
        _ellipsoid(L, M["flower_y"] if k % 2 == 0 else M["marigold"],
                   (0.72 + 0.14 * math.cos(a), ty - 0.10 + 0.14 * math.sin(a), tz + 0.25),
                   0.075, 0.075, 0.075, subdiv=0)

    # Three multi-tiered flaming brass aarati lamp stands on the front deck
    _aarati_lamp(L, M, -1.95, -0.75, deck, height=1.45)
    _aarati_lamp(L, M, 0.0, -1.10, deck, height=1.58)
    _aarati_lamp(L, M, 1.95, -0.75, deck, height=1.45)

    _ground(L)
    _flush(B, L, x, y, z, yaw)


def _willow_frond(B, mat_a, mat_b, top, yaw, out, length, width, segs=4, sway=0.0):
    """One drooping willow curtain ribbon: arcs outward from top then hangs straight down."""
    bx, by, bz = top
    dx, dy = math.cos(yaw), math.sin(yaw)
    sx, sy = -dy, dx
    rows = []
    for i in range(segs + 1):
        t = i / segs
        h = out * (1.0 - (1.0 - t) ** 2.2)
        px = bx + dx * h + sx * sway * math.sin(t * math.pi)
        py = by + dy * h + sy * sway * math.sin(t * math.pi)
        pz = bz + 0.05 * length * math.sin(math.pi * min(1.0, t * 1.4)) - length * (t ** 1.25)
        w = width * (0.55 + 0.75 * math.sin(math.pi * min(1.0, t * 1.15))) * (1.0 - 0.90 * (t ** 2.0))
        hw = 0.5 * max(w, 0.014)
        rows.append(((px + sx * hw, py + sy * hw, pz), (px - sx * hw, py - sy * hw, pz)))
    for i in range(segs):
        m = mat_a if i < segs - 2 else mat_b
        r0, r1 = rows[i], rows[i + 1]
        _add(B, m, [r0[0], r0[1], r1[1], r1[0]], [(0, 1, 2, 3)])


def weeping_willow(B, M, x, y, z=0.0, scale=1.0, seed=0):
    """Graceful weeping willow: leaning furrowed trunk, arching boughs, crown clumps, drooping curtain fronds.

    Args: x,y,z ground/water-edge origin; scale uniform (1.0 ~ 7.4 m tall, 6-7 m frond skirt); seed varies lean/fronds.
    Frond tips stop ~0.1-1.5 m above z so they brush a water edge. Pivot: trunk base. Builds into B.
    """
    rng = random.Random(seed)
    s = float(scale)
    bark = M["bark"]
    w_a, w_b = M["willow_a"], M["willow_b"]
    l_dark, l_mid, l_sun = M["leaf_dark"], M["leaf_mid"], M["leaf_sun"]

    trunk_h = s * rng.uniform(3.4, 4.0)
    lean_a = rng.uniform(0.0, 2.0 * math.pi)
    lean_m = s * rng.uniform(0.35, 0.70)
    dx, dy = math.cos(lean_a), math.sin(lean_a)
    trunk_pts = [
        (x, y, z - 0.05 * s),
        (x + dx * lean_m * 0.14, y + dy * lean_m * 0.14, z + trunk_h * 0.25),
        (x + dx * lean_m * 0.52, y + dy * lean_m * 0.52, z + trunk_h * 0.58),
        (x + dx * lean_m, y + dy * lean_m, z + trunk_h),
    ]
    _add_tube(B, bark, trunk_pts, [0.46 * s, 0.34 * s, 0.27 * s, 0.20 * s], sides=7,
              cap_bot=True, cap_top=True)
    n_roots = rng.randint(3, 4)
    r0_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_roots):
        a = r0_ang + 2.0 * math.pi * k / n_roots + rng.uniform(-0.3, 0.3)
        ca, sa = math.cos(a), math.sin(a)
        _add_tube(
            B, bark,
            [
                (x + ca * 0.24 * s, y + sa * 0.24 * s, z + rng.uniform(0.55, 0.90) * s),
                (x + ca * 0.58 * s, y + sa * 0.58 * s, z + 0.22 * s),
                (x + ca * rng.uniform(0.78, 1.02) * s, y + sa * rng.uniform(0.78, 1.02) * s, z - 0.04 * s),
            ],
            [0.15 * s, 0.12 * s, 0.07 * s], sides=5, cap_bot=True, cap_top=True,
        )

    # Arching boughs spreading into the crown
    cx, cy, cz = trunk_pts[-1]
    crown = (cx, cy, z + trunk_h + 0.85 * s)
    n_br = 5
    b0 = rng.uniform(0.0, 2.0 * math.pi)
    tips = []
    for k in range(n_br):
        a = b0 + 2.0 * math.pi * k / n_br + rng.uniform(-0.28, 0.28)
        ca, sa = math.cos(a), math.sin(a)
        p_start = trunk_pts[2] if k % 2 == 0 else trunk_pts[3]
        reach = s * rng.uniform(2.2, 3.1)
        rise = s * rng.uniform(1.3, 2.0)
        p_mid = (p_start[0] + ca * reach * 0.5, p_start[1] + sa * reach * 0.5, p_start[2] + rise * 0.85)
        p_end = (p_start[0] + ca * reach, p_start[1] + sa * reach, p_start[2] + rise)
        _add_tube(B, bark, [p_start, p_mid, p_end], [0.17 * s, 0.11 * s, 0.06 * s], sides=5, cap_top=True)
        tips.append(p_end)

    # Crown clumps
    _organic_clump(B, l_mid, (crown[0], crown[1], crown[2] + 0.25 * s), 2.0 * s, 1.9 * s, 1.15 * s,
                   rng, subdiv=1, lobe_amp=0.20)
    for i, tp in enumerate(tips):
        m = (l_dark, l_mid, l_sun, l_mid, l_sun)[i % 5]
        _organic_clump(B, m, (tp[0], tp[1], tp[2] + 0.25 * s),
                       s * rng.uniform(1.15, 1.55), s * rng.uniform(1.05, 1.45), s * rng.uniform(0.72, 0.95),
                       rng, subdiv=1, lobe_amp=0.22)

    # Drooping curtain fronds around the crown perimeter (fronds anchor at crown to branch tips)
    n_curtain = 16
    a0 = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_curtain):
        a = a0 + 2.0 * math.pi * k / n_curtain + rng.uniform(-0.14, 0.14)
        rad = s * rng.uniform(1.0, 2.75)
        top_z = crown[2] + rng.uniform(-0.45, 0.45) * s
        top = (crown[0] + math.cos(a) * rad, crown[1] + math.sin(a) * rad, top_z)
        max_len = max(0.4 * s, top_z - (z + 0.08 * s))
        base_len = min(s * rng.uniform(3.1, 5.0), max_len)
        for j in (-1, 1):
            fy = a + j * rng.uniform(0.16, 0.34)
            length = base_len * rng.uniform(0.82, 1.0)
            out = s * rng.uniform(0.22, 0.60)
            width = s * rng.uniform(0.17, 0.25)
            _willow_frond(B, w_a, w_b, top, fy, out, length, width, segs=4, sway=rng.uniform(-0.25, 0.25) * s)


def _lotus_pad(B, mat, cx, cy, z, r, rng):
    """Flat notched lily pad fan at water level (top faces up, slight centre dome)."""
    sides = 9
    notch = rng.uniform(0.45, 0.80)
    a0 = rng.uniform(0.0, 2.0 * math.pi)
    vs = [(cx, cy, z + 0.018 + r * 0.04)]
    for k in range(sides + 1):
        a = a0 + notch * 0.5 + (2.0 * math.pi - notch) * k / sides
        rr = r * (1.0 + rng.uniform(-0.06, 0.06))
        vs.append((cx + rr * math.cos(a), cy + rr * math.sin(a), z + rng.uniform(0.0, 0.012)))
    fs = [(0, k + 1, k + 2) for k in range(sides)]
    _add(B, mat, vs, fs)


def _lotus_blossom(B, M, cx, cy, z, size, rng, mat):
    """Cupped lotus blossom: 8 outer + 6 inner petals around a small gold seed pod."""
    for ring_i, (count, tilt, length, width, dz) in enumerate(
            ((8, 0.95, 0.26, 0.15, 0.0), (6, 0.48, 0.21, 0.12, 0.03))):
        a0 = rng.uniform(0.0, 2.0 * math.pi)
        for k in range(count):
            a = a0 + 2.0 * math.pi * k / count + ring_i * 0.3
            ca, sa = math.cos(a), math.sin(a)
            tx, ty = -sa, ca
            Ln = length * size
            W = width * size
            base = (cx + ca * 0.03 * size, cy + sa * 0.03 * size, z + 0.02 + dz)
            out_r = Ln * math.sin(tilt)
            up = Ln * math.cos(tilt)
            mid = (base[0] + ca * out_r * 0.45, base[1] + sa * out_r * 0.45, base[2] + up * 0.55)
            tip = (base[0] + ca * out_r, base[1] + sa * out_r, base[2] + up)
            hw = 0.5 * W
            v = [
                (base[0] - tx * hw * 0.5, base[1] - ty * hw * 0.5, base[2]),
                (base[0] + tx * hw * 0.5, base[1] + ty * hw * 0.5, base[2]),
                (mid[0] + tx * hw, mid[1] + ty * hw, mid[2]),
                tip,
                (mid[0] - tx * hw, mid[1] - ty * hw, mid[2]),
            ]
            _add(B, mat, v, [(0, 1, 2, 3, 4)])
    _ellipsoid(B, M["flower_y"], (cx, cy, z + 0.10 * size + 0.03), 0.055 * size, 0.055 * size, 0.06 * size, subdiv=0)


def lotus_patch(B, M, x, y, z=0.03, radius=3.0, seed=0):
    """Floating lily pads + pink/lavender lotus blossoms scattered deterministically inside radius.

    Args: x,y patch centre; z water surface height; radius scatter radius (m); seed scatter/blossom variation.
    Pivot: water-level centre. Builds into B.
    """
    rng = random.Random(seed)
    r = max(0.4, float(radius))
    pad_mats = (M["lotus_pad"], M["lotus_pad"], M["leaf_dark"])
    n_pads = max(5, min(70, int(round(2.4 * r * r))))
    for _ in range(n_pads):
        a = rng.uniform(0.0, 2.0 * math.pi)
        d = r * (rng.uniform(0.0, 1.0) ** 0.62)
        pr = rng.uniform(0.20, 0.46) * (0.75 + 0.25 * min(1.5, r / 3.0))
        _lotus_pad(B, pad_mats[rng.randrange(3)], x + math.cos(a) * d, y + math.sin(a) * d, z, pr, rng)
    blossom_mats = (M["lotus_pink"], M["lotus_pink"], M["lotus_lav"], M["flower_w"])
    n_bl = max(1, int(round(1.25 * r)))
    for i in range(n_bl):
        a = 2.0 * math.pi * i / n_bl + rng.uniform(-0.5, 0.5)
        d = r * rng.uniform(0.15, 0.72)
        cx, cy = x + math.cos(a) * d, y + math.sin(a) * d
        _lotus_pad(B, M["lotus_pad"], cx, cy, z, rng.uniform(0.28, 0.42), rng)
        _lotus_blossom(B, M, cx, cy, z + 0.02, rng.uniform(0.85, 1.25), rng,
                       blossom_mats[(i + int(seed)) % len(blossom_mats)])


def floating_diya(B, M, x, y, seed=0, z=0.03):
    """Tiny leaf-boat diya: green hull, marigold petal ring, cream wick flower, emissive flame + warm glow disc.

    Args: x,y water-level centre; seed sets drift yaw; z water surface height (default 0.03).
    Local footprint: ~0.46 x 0.24 m, height ~0.30 m. Pivot: waterline centre. Builds into B.
    """
    rng = random.Random(seed)
    L = Batch("_floating_diya")
    leaf_a, leaf_b = M["willow_a"], M["leaf_mid"]
    _kayak_hull(L, leaf_b, 0.0, 0.0, 0.042, length=0.46, width=0.24, height=0.085)
    # pointed upturned leaf tips curling fore and aft
    for sgn in (-1.0, 1.0):
        _add_tube(L, leaf_a, [(sgn * 0.17, 0.0, 0.045), (sgn * 0.235, 0.0, 0.10)],
                  [0.035, 0.012], sides=4, cap_bot=True, cap_top=True)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0 + rng.uniform(-0.15, 0.15)
        px, py = 0.085 * math.cos(a), 0.060 * math.sin(a)
        _ellipsoid(L, M["marigold"] if k % 2 == 0 else M["flower_y"], (px, py, 0.078),
                   0.052, 0.032, 0.020, subdiv=0, yaw=math.degrees(a))
    L.cone((0.0, 0.0, 0.074), 0.068, 0.055, 0.026, M["sign_cream"], sides=8)
    L.cone((0.0, 0.0, 0.10), 0.014, 0.010, 0.045, M["darkwood"], sides=5)
    _ellipsoid(L, M["diya_glow"], (0.0, 0.0, 0.12), 0.095, 0.095, 0.035, subdiv=0)
    L.cone((0.0, 0.0, 0.14), 0.036, 0.0, 0.17, M["flame"], sides=5)
    _ellipsoid(L, M["flame"], (0.0, 0.0, 0.205), 0.045, 0.045, 0.085, subdiv=0)
    _flush(B, L, x, y, z, math.degrees(rng.uniform(0.0, 2.0 * math.pi)))


def diyas(B, M, spots, z=0.03):
    """Batched floating diyas merged by material into B.

    Args: spots = iterable of (x, y) or (x, y, seed). Partners with lifelib drift animation.
    """
    for i, sp in enumerate(spots):
        seed = int(sp[2]) if len(sp) > 2 else i
        floating_diya(B, M, float(sp[0]), float(sp[1]), seed=seed, z=z)


# ------------------------------------------------------------------ registry

BUILDERS = {
    "broadleaf_tree": broadleaf_tree,
    "pine_tree": pine_tree,
    "shrub": shrub,
    "grass_clump": grass_clump,
    "grass_field": grass_field,
    "reeds": reeds,
    "wildflower_patch": wildflower_patch,
    "chautari_platform": chautari_platform,
    "ticket_kiosk": ticket_kiosk,
    "kayak_rack": kayak_rack,
    "lifejacket_rack": lifejacket_rack,
    "cafe_umbrella": cafe_umbrella,
    "lantern_bollard": lantern_bollard,
    "signpost": signpost,
    "trash_bin": trash_bin,
    "bazaar_arch": bazaar_arch,
    "bus_shelter": bus_shelter,
    "street_cart": street_cart,
    "rooftop_kit": rooftop_kit,
    "paraglider_v2": paraglider_v2,
    "bird_flock": bird_flock,
    "cow_v2": cow_v2,
    "street_dog": street_dog,
    "parked_bus": parked_bus,
    "shanti_stupa": shanti_stupa,
    "aarati_pavilion": aarati_pavilion,
    "floating_diya": floating_diya,
    "diyas": diyas,
    "weeping_willow": weeping_willow,
    "lotus_patch": lotus_patch,
}
