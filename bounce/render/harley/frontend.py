"""Harley front end: forks, triple trees, bars, controls, cables, mirrors,
headlamp, gauges, front signals.  Anchors come from harley.spec (S)."""
import math

from mathutils import Euler, Vector

ROLE = "fe"
D2R = math.pi / 180.0


def _axis_y(z):
    """y of the fork leg centreline at height z (top S.FORK_TOP -> axle)."""
    return 1.16 + (2.05 - z) * (0.70 / 1.35)


def _fork_rot():
    return (math.degrees(math.atan2(0.70, 1.35)), 0.0, 0.0)


def _euler_deg(v):
    return [a / D2R for a in v]


def _rot_along(v):
    return _euler_deg(Vector(v).to_track_quat("Z", "Y").to_euler("XYZ"))


def _smooth(pts, per=4):
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0 = Vector(pts[max(i - 1, 0)])
        p1 = Vector(pts[i])
        p2 = Vector(pts[i + 1])
        p3 = Vector(pts[min(i + 2, n - 1)])
        for j in range(per):
            t = j / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t
                                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)))
    out.append(tuple(pts[-1]))
    return out


def _mirror(pts, s):
    return [(s * p[0], p[1], p[2]) for p in pts]


def build(k, P, S, paint=None, accent=None, stripe=None, rider=False,
          touring=False, detail=2, **kw):
    sfx = S.FORK_X
    axle = S.FRONT_AXLE
    frot = _fork_rot()
    satin = dict(P.SATIN)
    titan = dict(P.TITAN)
    mach = dict(P.MACH)
    r_lo = 5 if detail <= 1 else 6
    r_hi = 8 if detail <= 1 else 10

    def sat(size, loc, rot=(0, 0, 0)):
        return k.box(size, loc, P.SATIN_C, rot=rot, bevel=0.0, role=ROLE, **satin)

    def scly(r, h, loc, rot=(0, 0, 0), sides=16, r2=None, **kw2):
        return k.cyl(r, h, loc, P.SATIN_C, rot=rot, r2=r2, sides=sides, bevel=0.0, role=ROLE, **satin, **kw2)

    def tcly(r, h, loc, rot=(0, 0, 0), sides=16, r2=None):
        return k.cyl(r, h, loc, P.TITAN_C, rot=rot, r2=r2, sides=sides, bevel=0.0, role=ROLE, **titan)

    def mcly(r, h, loc, rot=(0, 0, 0), sides=16):
        return k.cyl(r, h, loc, P.MACH_C, rot=rot, sides=sides, bevel=0.0, role=ROLE, **mach)

    def mtube(pts, rad, color, segs=6, rough=0.42, spec=0.5, metal=0.2):
        return k.tube(pts, rad, color, segs=segs, role=ROLE, rough=rough, spec=spec, metal=metal)

    # ------------------------------------------------------------ forks
    for s in (-1, 1):
        x = s * sfx
        # lower slider (gloss/satin black) from just below the seal to the axle boss
        z0, z1 = 0.735, 1.425
        y0, y1 = _axis_y(z0), _axis_y(z1)
        L = math.hypot(y1 - y0, z1 - z0)
        scly(0.044, L, (x, (y0 + y1) * 0.5, (z0 + z1) * 0.5), rot=frot, sides=16)
        # axle boss + machined axle nut
        scly(0.062, 0.095, (x, axle[1], axle[2]), rot=(0, 90, 0), sides=16)
        mcly(0.030, 0.040, (x + s * 0.062, axle[1], axle[2]), rot=(0, 90, 0), sides=12)
        # top of slider: dust seal + short gaiter rings
        zs = 1.43
        scly(0.050, 0.050, (x, _axis_y(zs), zs), rot=frot, sides=16)
        k.torus(0.037, 0.010, (x, _axis_y(1.48), 1.48), P.RUBBER_HI, rot=frot,
                seg=14, ring=6, role=ROLE, **P.RUBBER)
        k.torus(0.036, 0.009, (x, _axis_y(1.52), 1.52), P.RUBBER_HI, rot=frot,
                seg=14, ring=6, role=ROLE, **P.RUBBER)
        # machined dark stanchion up through the clamps
        za, zb = 1.40, 2.045
        ya, yb = _axis_y(za), _axis_y(zb)
        Ls = math.hypot(yb - ya, zb - za)
        tcly(0.032, Ls, (x, (ya + yb) * 0.5, (za + zb) * 0.5), rot=frot, sides=14)
        # preload cap + machined adjuster nut at S.FORK_TOP
        scly(0.038, 0.050, (x, _axis_y(2.036), 2.036), rot=frot, sides=14)
        mcly(0.020, 0.028, (x, _axis_y(2.068), 2.068), rot=frot, sides=6)
        tcly(0.009, 0.012, (x, _axis_y(2.084), 2.084), rot=frot, sides=8)
        # fender mounting tabs
        sat((0.070, 0.050, 0.040), (s * 0.155, _axis_y(1.05) + 0.030, 1.05))

    # ------------------------------------------------------------ triple trees
    yt = _axis_y(1.985)
    sat((0.53, 0.17, 0.070), (0, yt - 0.015, 1.985))          # top clamp slab
    yb = _axis_y(1.720)
    sat((0.54, 0.19, 0.072), (0, yb - 0.010, 1.720))          # bottom clamp slab
    for s in (-1, 1):
        for zc, yc in ((1.985, yt), (1.720, yb)):
            scly(0.058, 0.074, (s * sfx, yc, zc), sides=16)   # fork boss
            sat((0.045, 0.060, 0.060), (s * 0.255, yc - 0.055, zc))
            tcly(0.013, 0.030, (s * 0.255, yc - 0.088, zc), rot=(90, 0, 0), sides=8)
    # steering stem between clamps + top stem nut
    c_top = Vector((0, yt, 1.985))
    c_bot = Vector((0, yb, 1.720))
    mid = (c_top + c_bot) * 0.5
    scly(0.038, (c_top - c_bot).length + 0.02, tuple(mid), rot=frot, sides=14)
    stem_top = c_top + Vector((0, -0.459, 0.888)) * 0.045
    tcly(0.034, 0.042, tuple(stem_top), rot=frot, sides=12)
    mcly(0.022, 0.034, tuple(stem_top + Vector((0, -0.459, 0.888)) * 0.032), rot=frot, sides=6)

    # ------------------------------------------------------------ handlebars
    d_grip = Vector((0.863, -0.502, 0.060)).normalized()
    gr = Vector(S.GRIP_R)
    g_in = gr - d_grip * 0.08
    g_out = gr + d_grip * 0.08
    r_controls = [
        (0.0, 1.14, 2.18),
        (0.13, 1.14, 2.18),
        (0.27, 1.125, 2.185),
        (0.41, 1.07, 2.215),
        (0.54, 0.985, 2.275),
        (0.62, 0.90, 2.325),
        tuple(g_in),
        tuple(gr),
        tuple(g_out),
        tuple(g_out + d_grip * 0.018),
    ]
    right_pts = _smooth(r_controls, per=3)
    left_pts = _mirror(r_controls[::-1], -1)
    bar_pts = _mirror(right_pts[::-1], -1)[:-1] + right_pts
    k.tube(bar_pts, 0.028, P.SATIN_C, segs=r_hi, role=ROLE, **satin)

    # risers + top clamp + bolts
    rx = 0.105
    scly(0.036, 0.175, (rx, 1.146, 2.098), rot=(3.4, 0, 0), sides=14)
    scly(0.036, 0.175, (-rx, 1.146, 2.098), rot=(3.4, 0, 0), sides=14)
    scly(0.050, 0.026, (rx, 1.152, 2.022), rot=(3.4, 0, 0), sides=14)
    scly(0.050, 0.026, (-rx, 1.152, 2.022), rot=(3.4, 0, 0), sides=14)
    sat((0.33, 0.088, 0.050), (0, 1.14, 2.20))
    mcly(0.016, 0.028, (rx, 1.14, 2.236), sides=10)
    mcly(0.016, 0.028, (-rx, 1.14, 2.236), sides=10)

    g_rot = _rot_along(d_grip)
    l_rot = _rot_along((-d_grip.x, d_grip.y, d_grip.z))  # mirror

    def lrot(s):
        return g_rot if s > 0 else _rot_along((-d_grip.x, d_grip.y, d_grip.z))

    # grips, end caps, throttle/switch housings, levers, perches, mirrors
    for s in (-1, 1):
        r = lrot(s)
        gs = Vector((s * gr.x, gr.y, gr.z))
        gi = Vector((s * g_in.x, g_in.y, g_in.z))
        go = Vector((s * g_out.x, g_out.y, g_out.z))
        d = Vector((s * d_grip.x, d_grip.y, d_grip.z))
        # rubber grip + inner flare + machined end cap
        k.cyl(0.042, 0.16, tuple(gs), P.RUBBER_C, rot=r, sides=16, bevel=0.0, role=ROLE, **P.RUBBER)
        k.cyl(0.046, 0.018, tuple(gi - d * 0.008), P.RUBBER_HI, rot=r, sides=16, bevel=0.0, role=ROLE, **P.RUBBER_MATTE)
        tcly(0.034, 0.034, tuple(go + d * 0.010), rot=r, sides=14)
        mcly(0.016, 0.012, tuple(go + d * 0.030), rot=r, sides=8)
        # switch housing (left) / throttle housing (right)
        hc = gi - d * 0.040
        if s > 0:
            scly(0.046, 0.070, tuple(hc), rot=r, sides=16)
            # master cylinder + reservoir
            sat((0.115, 0.080, 0.062), (0.560, 0.950, 2.310), rot=(0, 0, -42))
            sat((0.078, 0.068, 0.048), (0.552, 0.942, 2.372), rot=(0, 0, -42))
            sat((0.050, 0.046, 0.014), (0.552, 0.942, 2.402), rot=(0, 0, -42))
        else:
            scly(0.046, 0.072, tuple(hc), rot=r, sides=16)
        # tiny switch buttons on the housing front
        for j, bz in enumerate((2.362, 2.338)):
            sat((0.020, 0.018, 0.016), (s * (0.592 - j * 0.006), 0.906 + j * 0.012, bz), rot=(0, 0, s * -35))

        # lever perch + blade + pivot
        px = s * 0.585
        sat((0.075, 0.085, 0.062), (px, 0.925, 2.325), rot=(0, 0, s * -38))
        lv = _smooth([
            (s * 0.585, 0.958, 2.332),
            (s * 0.660, 0.978, 2.344),
            (s * 0.745, 0.968, 2.340),
            (s * 0.805, 0.925, 2.328),
        ], per=3)
        k.tube(lv, 0.0125, P.SATIN_C, segs=6, role=ROLE, **satin)
        mcly(0.014, 0.034, (s * 0.585, 0.958, 2.300), rot=(90, 0, 0), sides=8)
        # mirror stalk + oval head
        stalk = _smooth([
            (s * 0.598, 0.925, 2.350),
            (s * 0.618, 0.930, 2.440),
            (s * 0.650, 0.905, 2.545),
            (s * 0.660, 0.888, 2.610),
        ], per=3)
        k.tube(stalk, 0.011, P.SATIN_C, segs=6, role=ROLE, **satin)
        k.sphere(1.0, (s * 0.660, 0.880, 2.635), P.TITAN_C, scale=(0.080, 0.024, 0.066),
                 role=ROLE, u=14, v=7, **titan)
        k.sphere(1.0, (s * 0.660, 0.896, 2.635), P.SATIN_C, scale=(0.086, 0.022, 0.072),
                 role=ROLE, u=14, v=7, **satin)

    # ------------------------------------------------------------ cables
    # front brake line: right master cylinder -> down right fork -> caliper
    brake = _smooth([
        (0.560, 0.995, 2.330),
        (0.545, 1.070, 2.270),
        (0.480, 1.150, 2.130),
        (0.390, 1.210, 1.940),
        (0.315, 1.290, 1.740),
        (0.280, 1.430, 1.500),
        (0.262, 1.610, 1.230),
        (0.235, 1.790, 0.985),
        (0.185, 1.880, 0.905),
        (0.140, 1.905, 0.895),
    ], per=2)
    mtube(brake, 0.011, P.RUBBER_HI, segs=6)
    # clutch cable: left lever -> down left of frame/tank -> primary cover
    clutch = _smooth([
        (-0.585, 0.955, 2.350),
        (-0.540, 1.070, 2.290),
        (-0.440, 1.140, 2.130),
        (-0.360, 1.150, 1.940),
        (-0.400, 1.070, 1.740),
        (-0.435, 0.930, 1.530),
        (-0.425, 0.790, 1.300),
        (-0.385, 0.660, 1.080),
        (-0.345, 0.560, 0.880),
        (-0.330, 0.480, 0.740),
    ], per=2)
    mtube(clutch, 0.010, P.RUBBER_HI, segs=5)
    # two throttle cables: right throttle -> right side of air cleaner
    for j, off in enumerate((0.0, 0.030)):
        th = _smooth([
            (0.628, 0.915 - j * 0.012, 2.330 + j * 0.010),
            (0.640, 1.020, 2.300 - j * 0.015),
            (0.555, 1.110, 2.175 - j * 0.020),
            (0.455, 1.130, 1.990 - j * 0.020),
            (0.440, 1.030, 1.790 - j * 0.015),
            (0.462, 0.915, 1.580 - j * 0.010),
            (0.470, 0.800, 1.400),
            (0.455, 0.700, 1.265),
            (0.420, 0.620, 1.170 + off * 0.2),
            (0.405, 0.575 - off, 1.130 + off * 0.3),
        ], per=2)
        mtube(th, 0.009, P.RUBBER_HI, segs=5)

    # ------------------------------------------------------------ headlamp
    hc = Vector(S.HEADLAMP_C)
    hr = (-90.0, 0.0, 0.0)

    def hl(p, lz, ly=0.0):
        return (hc.x + p[0], hc.y + lz, hc.z + ly + p[1])

    # gloss black bucket
    bucket = [(0.0, -0.205), (0.050, -0.202), (0.110, -0.190), (0.165, -0.160),
              (0.204, -0.108), (0.224, -0.048), (0.232, 0.006), (0.232, 0.038)]
    k.lathe(bucket, P.BODY, loc=tuple(hc), rot=hr, segs=24, role=ROLE, **P.PAINT)
    # satin bezel ring + machined inner trim
    k.torus(0.226, 0.021, hl((0, 0), 0.036), P.SATIN_C, rot=hr, seg=24, ring=8, role=ROLE, **satin)
    k.torus(0.210, 0.009, hl((0, 0), 0.040), P.MACH_C, rot=hr, seg=20, ring=6, role=ROLE, **mach)
    # warm domed lens + bulb detail
    lens = [(0.0, 0.086), (0.060, 0.081), (0.115, 0.066), (0.160, 0.048),
            (0.190, 0.031), (0.204, 0.020)]
    k.lathe(lens, P.LENS_C, loc=tuple(hc), rot=hr, segs=20, role=ROLE, **P.LENS)
    k.torus(0.200, 0.008, hl((0, 0), 0.034), P.TITAN_C, rot=hr, seg=20, ring=6, role=ROLE, **titan)
    k.sphere(0.030, hl((0, 0.022), 0.050), P.LENS_C, role=ROLE, u=12, v=8, **P.LENS)
    # black side mounting ears + pivot bolts
    for s in (-1, 1):
        sat((0.095, 0.160, 0.050), (s * 0.214, 1.365, 1.732))
        sat((0.070, 0.065, 0.070), (s * 0.214, 1.330, 1.740))
        mcly(0.020, 0.034, (s * 0.262, 1.395, 1.732), rot=(0, 90, 0), sides=10)

    # ------------------------------------------------------------ gauges
    for idx, gc in enumerate(S.GAUGE_POS):
        s = 1 if gc[0] > 0 else -1
        rot = (32.0, 0.0, s * 10.0)
        R = Euler([a * D2R for a in rot], "XYZ").to_matrix()
        n = R @ Vector((0, 0, 1))
        c = Vector(gc) + Vector((-s * 0.015, 0.012, 0.066))   # dial clears clamp + fork caps
        # cup body + bracket stem down onto the clamp bridge
        scly(0.060, 0.078, tuple(c), rot=rot, sides=18, r2=0.054)
        scly(0.018, 0.066, (c.x, gc[1] + 0.005, c.z - 0.070), sides=10)
        # bezel, dial face, ticks, needle, indicator
        k.torus(0.056, 0.009, tuple(c + n * 0.037), P.MACH_C, rot=rot, seg=18, ring=6, role=ROLE, **mach)
        k.cyl(0.051, 0.007, tuple(c + n * 0.039), P.GAUGE_C, rot=rot, sides=18, bevel=0.0, role=ROLE, **P.DIAL)
        for a_deg in (-130, -65, 0, 65, 130):
            a = a_deg * D2R
            loc_l = Vector((0.035 * math.sin(a), 0.035 * math.cos(a), 0.0435))
            Rt = R @ Euler((0, 0, -a), "XYZ").to_matrix()
            tr = _euler_deg(Rt.to_euler("XYZ"))
            k.box((0.006, 0.015, 0.004), tuple(c + R @ loc_l), P.WRAP_C, rot=tr,
                  bevel=0.0, role=ROLE, **P.WRAP)
        phi = (-38.0 if s > 0 else 32.0) * D2R
        dirv = Vector((math.sin(phi), math.cos(phi), 0.0))
        loc_l = dirv * 0.012 + Vector((0, 0, 0.0450))
        Rt = R @ Euler((0, 0, -phi), "XYZ").to_matrix()
        nr = _euler_deg(Rt.to_euler("XYZ"))
        k.box((0.006, 0.042, 0.004), tuple(c + R @ loc_l), P.GAUGE_RED, rot=nr,
              bevel=0.0, role=ROLE, **P.DIAL)
        scly(0.009, 0.006, tuple(c + R @ Vector((0, 0, 0.0455))), rot=rot, sides=8)
        amber_l = Vector((0.030, -0.020, 0.0438))
        k.cyl(0.006, 0.006, tuple(c + R @ amber_l), P.LENS_AMBER, rot=rot, sides=8,
              bevel=0.0, role=ROLE, **P.AMBER)
    # gauge bridge on top clamp
    sat((0.280, 0.085, 0.060), (0, 1.235, 1.995))

    # ------------------------------------------------------------ front signals
    for s in (-1, 1):
        sat((0.070, 0.060, 0.045), (s * 0.190, 1.400, 1.580))
        stalk = [(s * 0.195, 1.395, 1.580), (s * 0.255, 1.420, 1.565), (s * 0.300, 1.430, 1.552)]
        mtube(stalk, 0.012, P.SATIN_C, segs=6, **satin)
        # housing + amber bullet lens (local +z -> +y)
        h_house = [(0.0, -0.072), (0.030, -0.066), (0.044, -0.042), (0.046, -0.005), (0.046, 0.002)]
        k.lathe(h_house, P.SATIN_C, loc=(s * 0.330, 1.430, 1.550), rot=(-90, 0, 0), segs=12, role=ROLE, **satin)
        h_lens = [(0.042, 0.004), (0.044, 0.012), (0.034, 0.034), (0.016, 0.048), (0.0, 0.054)]
        k.lathe(h_lens, P.LENS_AMBER, loc=(s * 0.330, 1.430, 1.550), rot=(-90, 0, 0), segs=12, role=ROLE, **P.AMBER)
