"""harley.frame: blacked-out frame, swingarm, rear coil-over shocks, kickstand, brackets.

Owns: steering head tube + bearing cups, backbone, twin down tubes, cradle rails,
seat post, rear subframe / fender struts, side gussets, battery box, coil bracket,
swingarm + axle plates + adjusters + pivot caps, twin rear shocks, left kickstand.
"""
import math
from mathutils import Vector


def _rot_to(a, b):
    d = Vector(b) - Vector(a)
    e = d.to_track_quat("Z", "Y").to_euler()
    return (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))


def _cyl_between(k, a, b, r, mat, sides=12, r2=None):
    a = Vector(a)
    b = Vector(b)
    mid = (a + b) * 0.5
    return k.cyl(r, (b - a).length, tuple(mid), rot=_rot_to(a, b), r2=r2, sides=sides, bevel=0.0, **mat)


def _helix(k, a, b, radius, wire, turns, mat, n_per_turn=9, segs=4, phase=0.0):
    a = Vector(a)
    b = Vector(b)
    d = b - a
    q = d.to_track_quat("Z", "Y")
    u = q @ Vector((1.0, 0.0, 0.0))
    v = q @ Vector((0.0, 1.0, 0.0))
    n = max(2, int(round(turns * n_per_turn)))
    pts = []
    for i in range(n + 1):
        t = i / n
        ang = 2.0 * math.pi * turns * t + phase
        pts.append(tuple(a + d * t + (u * math.cos(ang) + v * math.sin(ang)) * radius))
    return k.tube(pts, wire, segs=segs, **mat)


def _prism_x(k, yz, x0, x1, mat):
    secs = [[(x0, y, z) for (y, z) in yz], [(x1, y, z) for (y, z) in yz]]
    return k.loft(secs, **mat)


def _prism_y(k, xz, y0, y1, mat):
    secs = [[(x, y0, z) for (x, z) in xz], [(x, y1, z) for (x, z) in xz]]
    return k.loft(secs, **mat)


def _oct_ring(sx, y, cx, cz, hx, hz, ch=0.34):
    c = ch * min(hx, hz)
    pts = ((hx - c, hz), (hx, hz - c), (hx, -hz + c), (hx - c, -hz),
           (-hx + c, -hz), (-hx, -hz + c), (-hx, hz - c), (-hx + c, hz))
    return [(sx * (cx + dx), y, cz + dz) for (dx, dz) in pts]


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, **kw):
    role = P.R_METAL
    SAT = dict(color=P.SATIN_C, role=role, **P.SATIN)
    STL = dict(color=P.STEEL_C, role=role, **P.STEEL)
    TIT = dict(color=P.TITAN_C, role=role, **P.TITAN)
    MCH = dict(color=P.MACH_C, role=role, **P.MACH)
    CHN = dict(color=P.CHAIN_C, role=role, **P.CHAIN_F)
    WRP = dict(color=P.WRAP_C, role=role, **P.WRAP)
    tx = S.FORK_TRIPLE_TOP
    bx = S.FORK_TRIPLE_BOT

    # ---------------- steering head tube on the rake axis ----------------
    rake = math.radians(S.RAKE_DEG)
    ax = Vector((0.0, -math.sin(rake), math.cos(rake)))      # bottom -> top
    hc = Vector((0.0, 1.138, 1.955))
    k.cyl(0.057, 0.30, tuple(hc), rot=(S.RAKE_DEG, 0, 0), sides=14, bevel=0.0, **SAT)
    for s in (-1, 1):
        k.cyl(0.071, 0.038, tuple(hc + ax * (s * 0.156)), rot=(S.RAKE_DEG, 0, 0), sides=14, bevel=0.0, **TIT)
        k.cyl(0.061, 0.014, tuple(hc + ax * (s * 0.182)), rot=(S.RAKE_DEG, 0, 0), sides=12, bevel=0.0, **MCH)
    k.sphere(0.074, (0.0, 1.195, 1.80), scale=(1.35, 1.0, 0.95), u=8, v=4, **SAT)

    # ---------------- backbone + neck gusset ----------------
    k.tube([(0, 1.14, 1.78), (0, 1.02, 1.57), (0, 0.86, 1.425), (0, 0.62, 1.365),
            (0, 0.22, 1.352), (0, -0.18, 1.34)],
           [0.045, 0.044, 0.042, 0.042, 0.042, 0.042], segs=8, **SAT)
    # webbed neck gusset between backbone and down tubes
    _prism_x(k, [(1.13, 1.66), (0.88, 1.37), (0.90, 1.10), (0.99, 1.24), (1.06, 1.46)],
             -0.032, 0.032, SAT)

    # ---------------- twin down tubes + cradle rails ----------------
    for sx in (-1, 1):
        k.tube([(sx * 0.035, 1.19, 1.77), (sx * 0.078, 1.155, 1.68), (sx * 0.088, 1.06, 1.42),
                (sx * 0.098, 0.92, 1.08), (sx * 0.112, 0.78, 0.74), (sx * 0.135, 0.66, 0.54),
                (sx * 0.150, 0.56, 0.44)],
               [0.048, 0.045, 0.042, 0.042, 0.042, 0.042, 0.042], segs=8, **SAT)
        k.tube([(sx * 0.150, 0.56, 0.44), (sx * 0.152, 0.25, 0.425), (sx * 0.155, -0.08, 0.425),
                (sx * 0.160, -0.26, 0.47), (sx * 0.162, -0.34, 0.60), (sx * 0.160, -0.36, 0.68)],
               [0.040, 0.036, 0.036, 0.036, 0.038, 0.042], segs=7, **SAT)
        k.sphere(0.052, (sx * 0.150, 0.56, 0.44), u=8, v=4, **SAT)
        # seat-post side struts down to the swingarm pivot
        k.tube([(sx * 0.060, -0.16, 1.30), (sx * 0.120, -0.27, 1.10), (sx * 0.155, -0.34, 0.82),
                (sx * 0.160, -0.36, 0.68)],
               [0.034, 0.032, 0.032, 0.036], segs=7, **SAT)
        k.sphere(0.050, (sx * 0.062, -0.24, 1.27), u=8, v=4, **SAT)
        # side gusset plate around the pivot
        _prism_x(k, [(-0.24, 0.555), (-0.425, 0.60), (-0.445, 0.78), (-0.30, 0.93), (-0.20, 0.79)],
                 sx * 0.152, sx * 0.174, SAT)
        # frame-side pivot boss
        k.cyl(0.060, 0.045, (sx * 0.120, -0.36, 0.68), rot=(0, 90, 0), sides=12, bevel=0.0, **SAT)

    # front + rear cradle crossmembers with engine mount tabs
    _cyl_between(k, (-0.15, 0.545, 0.44), (0.15, 0.545, 0.44), 0.028, SAT, sides=10)
    _cyl_between(k, (-0.155, -0.10, 0.428), (0.155, -0.10, 0.428), 0.026, SAT, sides=10)
    for sx in (-1, 1):
        k.box((0.060, 0.085, 0.036), (sx * 0.065, 0.545, 0.452), rot=(0, 0, 0), bevel=0.0, **STL)
        k.cyl(0.016, 0.04, (sx * 0.060, 0.545, 0.458), sides=8, bevel=0.0, **MCH)
    # pivot cross tube
    _cyl_between(k, (-0.16, -0.36, 0.68), (0.16, -0.36, 0.68), 0.040, SAT, sides=10)

    # ---------------- seat post ----------------
    k.tube([(0, -0.18, 1.34), (0, -0.23, 1.12), (0, -0.29, 0.88), (0, -0.345, 0.70)],
           [0.044, 0.042, 0.040, 0.040], segs=8, **SAT)
    k.sphere(0.058, (0, -0.18, 1.34), u=8, v=4, **SAT)

    # ---------------- rear subframe + fender struts ----------------
    for sx in (-1, 1):
        k.tube([(sx * 0.050, -0.205, 1.29), (sx * 0.160, -0.48, 1.245), (sx * 0.205, -0.78, 1.21),
                (sx * 0.215, -1.04, 1.19)],
               [0.038, 0.034, 0.032, 0.030], segs=7, **SAT)
        k.tube([(sx * 0.155, -0.34, 0.84), (sx * 0.200, -0.62, 0.99), (sx * 0.225, -0.88, 1.09),
                (sx * 0.231, -1.06, 1.16)],
               [0.032, 0.032, 0.031, 0.030], segs=7, **SAT)
        k.sphere(0.040, (sx * 0.155, -1.03, 1.185), u=8, v=4, **SAT)
        # fender strut
        k.tube([(sx * 0.222, -1.00, 1.18), (sx * 0.238, -1.36, 1.13), (sx * 0.242, -1.82, 1.06)],
               0.022, segs=6, **SAT)
        for (fy, fz) in ((-1.16, 1.158), (-1.72, 1.082)):
            k.box((0.048, 0.09, 0.048), (sx * 0.236, fy, fz), bevel=0.0, **STL)
            k.cyl(0.015, 0.026, (sx * 0.264, fy, fz), rot=(0, 90, 0), sides=8, bevel=0.0, **MCH)
        # shock top mount bracket
        k.box((0.058, 0.075, 0.075), (sx * 0.212, -0.92, 1.245), bevel=0.0, **STL)

    # ---------------- battery box, coil/ECU bracket ----------------
    k.box((0.26, 0.34, 0.24), (0.0, -0.55, 0.95), bevel=0.0, **WRP)
    k.box((0.285, 0.365, 0.022), (0.0, -0.55, 1.076), bevel=0.0, **STL)
    k.cyl(0.016, 0.022, (0.0, -0.55, 1.095), sides=8, bevel=0.0, **MCH)
    k.box((0.20, 0.10, 0.022), (0.0, -0.32, 1.092), bevel=0.0, **STL)
    for sx in (-1, 1):
        k.cyl(0.013, 0.03, (sx * 0.07, -0.32, 1.112), sides=8, bevel=0.0, **MCH)
        k.box((0.05, 0.08, 0.07), (sx * 0.09, -0.32, 1.06), bevel=0.0, **WRP)

    # ---------------- swingarm ----------------
    arm_st = [(-0.36, 0.170, 0.680, 0.038, 0.078),
              (-0.64, 0.202, 0.692, 0.034, 0.064),
              (-0.98, 0.218, 0.700, 0.030, 0.050),
              (-1.50, 0.222, 0.700, 0.032, 0.060)]
    for sx in (-1, 1):
        secs = [_oct_ring(sx, y, cx, cz, hx, hz) for (y, cx, cz, hx, hz) in arm_st]
        k.loft(secs, **SAT)
        # cast axle plate
        _prism_x(k, [(-1.385, 0.70), (-1.44, 0.785), (-1.56, 0.785), (-1.60, 0.70),
                     (-1.56, 0.615), (-1.44, 0.615)], sx * 0.207, sx * 0.243, SAT)
        # pivot cover + bolt
        k.cyl(0.056, 0.036, (sx * 0.222, -0.36, 0.68), rot=(0, 90, 0), sides=12, bevel=0.0, **TIT)
        k.cyl(0.021, 0.022, (sx * 0.248, -0.36, 0.68), rot=(0, 90, 0), sides=8, bevel=0.0, **MCH)
        # axle nut + washer
        k.cyl(0.056, 0.012, (sx * 0.247, -1.54, 0.70), rot=(0, 90, 0), sides=12, bevel=0.0, **TIT)
        k.cyl(0.043, 0.036, (sx * 0.266, -1.54, 0.70), rot=(0, 90, 0), sides=6, bevel=0.0, **MCH)
        # belt/chain adjuster block + bolt
        k.box((0.048, 0.085, 0.062), (sx * 0.224, -1.662, 0.70), bevel=0.0, **TIT)
        _cyl_between(k, (sx * 0.224, -1.60, 0.70), (sx * 0.224, -1.80, 0.70), 0.011, TIT, sides=8)
        k.cyl(0.020, 0.022, (sx * 0.224, -1.808, 0.70), rot=(90, 0, 0), sides=6, bevel=0.0, **MCH)
        # pivot brace tab to crossmember
        k.box((0.055, 0.05, 0.13), (sx * 0.184, -0.52, 0.692), bevel=0.0, **SAT)
    # cross brace behind transmission
    _cyl_between(k, (-0.185, -0.52, 0.675), (0.185, -0.52, 0.675), 0.036, SAT, sides=10)
    _cyl_between(k, (-0.215, -0.98, 0.72), (0.215, -0.98, 0.72), 0.028, SAT, sides=10)

    # ---------------- twin rear coil-over shocks ----------------
    for sx in (-1, 1):
        top = Vector((sx * S.SHOCK_TOP[0], S.SHOCK_TOP[1], S.SHOCK_TOP[2]))
        bot = Vector((sx * S.SHOCK_BOT[0], S.SHOCK_BOT[1], S.SHOCK_BOT[2]))
        d = top - bot
        L = d.length
        u = d / L

        def at(t):
            return tuple(bot + u * (t * L))

        # eyelets + mounting bolts
        k.cyl(0.036, 0.052, tuple(top), rot=(0, 90, 0), sides=10, bevel=0.0, **STL)
        k.cyl(0.034, 0.046, tuple(bot), rot=(0, 90, 0), sides=10, bevel=0.0, **STL)
        k.cyl(0.016, 0.092, tuple(top), rot=(0, 90, 0), sides=8, bevel=0.0, **MCH)
        k.cyl(0.015, 0.080, tuple(bot), rot=(0, 90, 0), sides=8, bevel=0.0, **MCH)
        # damper body + lower cap
        _cyl_between(k, at(0.07), at(0.58), 0.033, STL, sides=12)
        _cyl_between(k, at(0.055), at(0.085), 0.039, TIT, sides=12)
        # shaft + upper cover
        _cyl_between(k, at(0.57), at(0.94), 0.022, TIT, sides=8)
        _cyl_between(k, at(0.80), at(0.935), 0.031, STL, sides=10)
        # coil spring (5.25 turns)
        turns = 5.0 if detail >= 2 else 4.0
        _helix(k, at(0.175), at(0.825), 0.050, 0.012, turns, CHN,
               n_per_turn=7 if detail >= 2 else 6, segs=4, phase=0.4)
        # preload collar + lock ring + top seat
        _cyl_between(k, at(0.125), at(0.16), 0.058, TIT, sides=12)
        _cyl_between(k, at(0.164), at(0.176), 0.061, MCH, sides=10)
        _cyl_between(k, at(0.835), at(0.865), 0.052, TIT, sides=10)

    # ---------------- kickstand (left side) ----------------
    k.box((0.046, 0.095, 0.11), (-0.174, -0.08, 0.50), bevel=0.0, **SAT)
    k.sphere(0.042, (-0.20, -0.08, 0.48), u=8, v=4, **SAT)
    k.cyl(0.036, 0.026, (-0.224, -0.08, 0.48), rot=(0, 90, 0), sides=12, bevel=0.0, **TIT)
    k.cyl(0.026, 0.022, (-0.242, -0.08, 0.48), rot=(0, 90, 0), sides=6, bevel=0.0, **MCH)
    if not rider:
        arm = [(-0.20, -0.08, 0.48), (-0.275, -0.108, 0.385), (-0.355, -0.138, 0.27),
               (-0.425, -0.164, 0.14), (-0.462, -0.177, 0.06)]
        k.tube(arm, [0.030, 0.028, 0.026, 0.024, 0.022], segs=7, **SAT)
        k.box((0.105, 0.155, 0.028), (-0.47, -0.18, 0.015), bevel=0.0, **STL)
        k.box((0.055, 0.04, 0.022), (-0.40, -0.235, 0.03), rot=(0, 0, 35), bevel=0.0, **SAT)
        sp_a, sp_b = (-0.262, -0.104, 0.40), (-0.172, -0.155, 0.462)
    else:
        arm = [(-0.20, -0.08, 0.48), (-0.222, -0.19, 0.465), (-0.236, -0.34, 0.45),
               (-0.243, -0.48, 0.44), (-0.245, -0.55, 0.43)]
        k.tube(arm, [0.030, 0.028, 0.026, 0.024, 0.022], segs=7, **SAT)
        k.box((0.030, 0.135, 0.090), (-0.252, -0.585, 0.425), bevel=0.0, **STL)
        sp_a, sp_b = (-0.232, -0.285, 0.458), (-0.175, -0.20, 0.50)
    _helix(k, sp_a, sp_b, 0.013, 0.0045, 6.0, CHN, n_per_turn=6, segs=4, phase=0.0)
