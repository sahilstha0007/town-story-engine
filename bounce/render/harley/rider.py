"""Roblox-style blocky rider in full black riding gear (helmet, leather jacket, jeans, gloves, boots).

Seated on S.RIDER_SEAT, gripping S.GRIP_R / S.GRIP_L, boots on the footboards at S.RIDER_FEET.
All geometry is static and deterministic; role="rider" so the kit merges into ~8 objects.
"""
import math

from mathutils import Vector

HELMET_C = "#0a0b0d"
VISOR_C = "#0a1626"
PANEL_C = "#1d1b19"
PANTS_C = "#14161f"
BOOT_C = "#08090b"

VISOR = dict(rough=0.06, spec=0.88, metal=0.12, coat=0.7)
PANEL = dict(rough=0.56, spec=0.42)
PANTS = dict(rough=0.74, spec=0.30)
BOOT = dict(rough=0.34, spec=0.55)

LEAN_DEG = -7.0
LEAN = math.radians(LEAN_DEG)
TC = (0.0, -0.36, 1.88)     # torso centre
HC = (0.0, -0.32, 2.50)     # helmet centre
R = "rider"


def _tp(dx, dy, dz):
    """Torso-local offset (x right, y forward, z up) -> world point."""
    c, s = math.cos(LEAN), math.sin(LEAN)
    return (TC[0] + dx, TC[1] + dy * c - dz * s, TC[2] + dy * s + dz * c)


def _seg(k, p0, p1, w, t, color, ext=0.04, role=R, **kw):
    """Box limb segment from p0 to p1 with section w (sideways) x t."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    mid = (p0 + p1) * 0.5
    rot = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized()).to_euler()
    k.box((w, t, d.length + ext), tuple(mid), color,
          rot=tuple(math.degrees(a) for a in rot), bevel=0.0, role=role, **kw)


def _helmet(k, P, accent):
    k.sphere(0.235, HC, HELMET_C, scale=(1.0, 1.06, 1.02), role=R, u=20, v=12, **P.PAINT)
    # chin guard bulge
    k.sphere(0.175, (HC[0], HC[1] + 0.155, 2.41), HELMET_C, scale=(1.0, 0.62, 0.58),
             role=R, u=14, v=8, **P.PAINT)
    # tinted visor band wrapping the front of the shell
    def band(z0, z1, rx, ry, a_span, color, **mat):
        steps = 10
        secs = []
        for i in range(steps + 1):
            a = math.radians(-a_span + 2.0 * a_span * i / steps)
            sx, cy = math.sin(a), math.cos(a)
            ring = []
            for rr, z in ((1.0, z1), (1.0, z0), (0.85, z0), (0.85, z1)):
                ring.append((rx * rr * sx, HC[1] + ry * rr * cy, z))
            secs.append(ring)
        k.loft(secs, color, closed_ring=True, cap_ends=True, smooth=True, role=R, **mat)

    band(2.445, 2.570, 0.247, 0.263, 66.0, VISOR_C, **VISOR)
    band(2.574, 2.594, 0.244, 0.260, 66.0, accent, **P.TRIM)
    # graphite crown stripe from brow to back
    pts = []
    for t_deg in (72, 55, 35, 12, -12, -35, -58, -80, -100):
        t = math.radians(t_deg)
        pts.append((HC[0], HC[1] + 0.256 * math.sin(t), HC[2] + 0.249 * math.cos(t)))
    k.tube(pts, 0.020, accent, segs=6, role=R, **P.TRIM)
    # chin vent slots
    for dx in (-0.055, 0.055):
        k.box((0.07, 0.02, 0.024), (dx, -0.058, 2.405), accent, bevel=0.0, role=R, **P.TRIM)
    # neck
    k.cyl(0.10, 0.16, (0.0, -0.325, 2.24), PANTS_C, sides=12, bevel=0.0, role=R, **PANTS)


def _torso(k, P, accent):
    k.box((0.60, 0.34, 0.68), TC, P.LEATHER_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **P.LEATHER_DK)
    # upper chest panel + accent piping + zipper
    k.box((0.50, 0.018, 0.115), _tp(0, 0.172, 0.115), PANEL_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **PANEL)
    for dz in (0.180, 0.050):
        k.box((0.50, 0.024, 0.016), _tp(0, 0.173, dz), accent, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **P.TRIM)
    k.box((0.020, 0.020, 0.44), _tp(0, 0.177, -0.02), accent, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **P.TRIM)
    k.box((0.036, 0.028, 0.05), _tp(0, 0.188, 0.19), accent, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **P.TRIM)
    # side panels + back yoke
    for sx in (-1, 1):
        k.box((0.018, 0.28, 0.36), _tp(sx * 0.297, 0.0, -0.07), PANEL_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **PANEL)
    k.box((0.44, 0.018, 0.15), _tp(0, -0.172, 0.10), PANEL_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **PANEL)
    # hem / belt with buckle
    k.box((0.63, 0.365, 0.075), _tp(0, 0.0, -0.305), BOOT_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **BOOT)
    k.box((0.095, 0.03, 0.065), _tp(0, 0.190, -0.305), accent, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **P.TRIM)
    # collar
    k.box((0.42, 0.37, 0.09), _tp(0, 0.0, 0.345), PANEL_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **PANEL)


def _arms(k, P, accent, grips):
    for sx, grip in ((1, grips[0]), (-1, grips[1])):
        sh = Vector((sx * 0.335, -0.34, 2.19))
        el = Vector((sx * 0.505, 0.20, 2.15))
        wr = Vector((sx * 0.64, 0.74, 2.325))
        g = Vector(grip)
        k.box((0.205, 0.27, 0.15), (sx * 0.325, -0.35, 2.20), PANEL_C, rot=(LEAN_DEG, 0, 0), bevel=0.0, role=R, **PANEL)
        _seg(k, sh, el, 0.19, 0.215, P.LEATHER_C, **P.LEATHER_DK)
        _seg(k, el, wr, 0.175, 0.20, P.LEATHER_C, **P.LEATHER_DK)
        # upper-arm panel band
        c = sh.lerp(el, 0.42)
        d = (el - sh).normalized() * 0.055
        _seg(k, c - d, c + d, 0.205, 0.23, PANEL_C, ext=0.0, **PANEL)
        k.sphere(0.096, tuple(el), P.LEATHER_C, role=R, u=12, v=8, **P.LEATHER_DK)
        # gauntlet cuff at wrist
        cd = (wr - el).normalized()
        _seg(k, wr - cd * 0.10, wr + cd * 0.05, 0.205, 0.22, BOOT_C, ext=0.0, **BOOT)
        # gloved hand wrapped around the grip (grips sweep outward/back ~32 deg)
        yaw = -sx * 32.0
        k.box((0.235, 0.20, 0.175), tuple(g), BOOT_C, rot=(0, 0, yaw), bevel=0.0, role=R, **BOOT)
        k.box((0.15, 0.11, 0.04), (g.x - sx * 0.005, g.y + 0.01, g.z + 0.095), PANEL_C,
              rot=(0, 0, yaw), bevel=0.0, role=R, **PANEL)
        k.box((0.19, 0.07, 0.085), (g.x - sx * 0.01, g.y + 0.065, g.z - 0.07), BOOT_C,
              rot=(0, 0, yaw), bevel=0.0, role=R, **BOOT)
        k.box((0.036, 0.02, 0.03), (g.x, g.y + 0.10, g.z + 0.045), accent, bevel=0.0, role=R, **P.TRIM)


def _legs(k, P, accent, feet):
    # pelvis sits on the seat
    k.box((0.55, 0.40, 0.25), (0.0, -0.28, 1.44), PANTS_C, bevel=0.0, role=R, **PANTS)
    for sx, foot in ((1, feet[0]), (-1, feet[1])):
        # thigh: hip -> knee around the tank
        k.box((0.235, 0.47, 0.25), (sx * 0.245, 0.09, 1.445), PANTS_C,
              rot=(2, 0, -sx * 25.6), bevel=0.0, role=R, **PANTS)
        kn = Vector((sx * 0.335, 0.29, 1.43))
        an = Vector((sx * 0.36, 0.62, 0.90))
        k.sphere(0.122, (sx * 0.335, 0.278, 1.445), PANTS_C, role=R, u=12, v=8, **PANTS)
        # knee panel
        k.box((0.20, 0.075, 0.185), (sx * 0.34, 0.37, 1.452), PANEL_C, rot=(-22, 0, 0), bevel=0.0, role=R, **PANEL)
        # shin down to boot
        _seg(k, kn, an, 0.22, 0.24, PANTS_C, ext=0.06, **PANTS)
        # boot shaft
        k.box((0.225, 0.235, 0.29), (sx * 0.358, 0.63, 0.86), BOOT_C, rot=(32, 0, 0), bevel=0.0, role=R, **BOOT)
        k.box((0.232, 0.055, 0.03), (sx * 0.358, 0.615, 0.915), accent, rot=(32, 0, 0), bevel=0.0, role=R, **P.TRIM)
        # boot on the footboard
        k.box((0.22, 0.38, 0.205), (sx * foot[0], 0.74, 0.7075), BOOT_C, bevel=0.0, role=R, **BOOT)
        k.box((0.215, 0.10, 0.155), (sx * foot[0], 0.895, 0.70), PANEL_C, bevel=0.0, role=R, **PANEL)
        k.box((0.238, 0.40, 0.045), (sx * foot[0], 0.745, 0.623), P.RUBBER_C, bevel=0.0, role=R, **P.RUBBER)
        k.box((0.238, 0.11, 0.055), (sx * foot[0], 0.60, 0.688), P.RUBBER_C, bevel=0.0, role=R, **P.RUBBER)


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, **kw):
    accent = accent or P.ACCENT
    _helmet(k, P, accent)
    _torso(k, P, accent)
    _arms(k, P, accent, (S.GRIP_R, S.GRIP_L))
    _legs(k, P, accent, S.RIDER_FEET)
