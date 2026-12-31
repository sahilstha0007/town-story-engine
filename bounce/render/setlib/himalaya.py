"""himalaya: realistic 3D Machhapuchhre massif + foothills + dusk sky (pokhara_town far layer).

Real-DEM path (default when the secad GLB is available): the CMPLab Machhapuchhre DEM mesh
(machapuchare-secad.glb, CC-BY 4.0) is grafted with the pokhara-blender plan.py recipe - recentred on
the summit, Y flipped, footprint scaled, z-exaggerated x1.5, fork saddle, tile-edge skirt fade into a
procedural foothill apron (`_apron_z`, from the reference `_apron_z2`) and the satellite texture graded
to a camera-only emission (HSV 0.62 + warm multiply, low-sun alpenglow, aerial haze). Missing GLB ->
the previous procedural ridge-strip massif is kept as fallback.

Using from other sets:
    import himalaya, himalaya_hills
    himalaya.build(origin=(0, 0, 0), scale=1.0, yaw=0.0)  # defaults = pokhara_town framing
    himalaya.build_sky(tod="dusk")        # "dusk" | "day" | "morning" | "night" (moon halo)
    himalaya.build_sky(palette={"ramp": [...], "warm_col": "#ffbe86"})  # override preset keys
    himalaya_hills.build(origin=(0, 0, 0), scale=1.0, yaw=0.0)

    Default build_sky() is the warm dusk palette used by pokhara_town (pass palette={"strength": s}
    to change camera-sky exposure; night preset defaults to a low strength so the navy stays dark).
    A sibling set can place the whole assembly from its own hero camera via
    build(origin=..., scale=..., yaw=...), where yaw is degrees about +Z and origin is the new world
    position of the original layout origin. Default layout is the far telephoto massif: summit around
    (-1350, -3985, 1320), sized for a 30-degree vertical lens from the town hero eye; himalaya_hills
    provides the low dark foothills in front so the snow base stays hidden.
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
# Supporting Himalaya skyline: (bearing offset from Machhapuchhre in deg, apparent elevation
# ratio vs Machhapuchhre summit). Negative = screen left (Annapurna South / Hiunchuli, Dhaulagiri),
# positive = screen right (Annapurna III / Gangapurna, Annapurna IV / II / Lamjung, Manaslu / Himalchuli).
_SKYLINE_PTS = [
    (-30.00, 0.3180), (-29.75, 0.3280), (-29.50, 0.3380), (-29.25, 0.3480), (-29.00, 0.3580),
    (-28.95, 0.3600), (-28.75, 0.3741), (-28.61, 0.3840), (-28.50, 0.3809), (-28.25, 0.3740),
    (-28.00, 0.3670), (-27.75, 0.3600), (-27.50, 0.3706), (-27.25, 0.3812), (-27.00, 0.3919),
    (-26.95, 0.3940), (-26.75, 0.3968), (-26.52, 0.4000), (-26.25, 0.3936), (-26.00, 0.3877),
    (-25.75, 0.3818), (-25.50, 0.3759), (-25.25, 0.3700), (-25.00, 0.3731), (-24.75, 0.3762),
    (-24.50, 0.3794), (-24.45, 0.3800), (-24.25, 0.3867), (-24.00, 0.3950), (-23.75, 0.4033),
    (-23.70, 0.4050), (-23.50, 0.3997), (-23.25, 0.3932), (-23.00, 0.3866), (-22.75, 0.3800),
    (-22.50, 0.3925), (-22.25, 0.4050), (-22.00, 0.4175), (-21.95, 0.4200), (-21.75, 0.4588),
    (-21.50, 0.5073), (-21.45, 0.5170), (-21.25, 0.5007), (-21.00, 0.4804), (-20.75, 0.4600),
    (-20.50, 0.4392), (-20.25, 0.4183), (-20.15, 0.4100), (-20.00, 0.4062), (-19.75, 0.4000),
    (-19.50, 0.3937), (-19.35, 0.3900), (-19.25, 0.3925), (-19.00, 0.3988), (-18.75, 0.4050),
    (-18.55, 0.4100), (-18.50, 0.4092), (-18.25, 0.4050), (-18.00, 0.4008), (-17.95, 0.4000),
    (-17.75, 0.3987), (-17.50, 0.3970), (-17.25, 0.3953), (-17.00, 0.3937), (-16.75, 0.3920),
    (-16.50, 0.3903), (-16.45, 0.3900), (-16.25, 0.3933), (-16.00, 0.3975), (-15.75, 0.4017),
    (-15.55, 0.4050), (-15.50, 0.4061), (-15.25, 0.4118), (-15.00, 0.4174), (-14.84, 0.4210),
    (-14.75, 0.4189), (-14.50, 0.4130), (-14.25, 0.4071), (-14.00, 0.4012), (-13.95, 0.4000),
    (-13.75, 0.3857), (-13.50, 0.3679), (-13.25, 0.3500), (-13.00, 0.3250), (-12.95, 0.3200),
    (-12.75, 0.3320), (-12.50, 0.3470), (-12.25, 0.3620), (-12.00, 0.3770), (-11.95, 0.3800),
    (-11.75, 0.3987), (-11.50, 0.4220), (-11.25, 0.4453), (-11.00, 0.4687), (-10.75, 0.4920),
    (-10.50, 0.5153), (-10.45, 0.5200), (-10.25, 0.5440), (-10.00, 0.5740), (-9.75, 0.6040),
    (-9.50, 0.6340), (-9.25, 0.6640), (-9.00, 0.6940), (-8.95, 0.7000), (-8.75, 0.7133),
    (-8.50, 0.7300), (-8.25, 0.7467), (-8.00, 0.7633), (-7.75, 0.7800), (-7.50, 0.7967),
    (-7.45, 0.8000), (-7.25, 0.8073), (-7.00, 0.8165), (-6.75, 0.8257), (-6.50, 0.8348),
    (-6.25, 0.8440), (-6.00, 0.8532), (-5.95, 0.8550), (-5.75, 0.8592), (-5.50, 0.8644),
    (-5.25, 0.8696), (-5.00, 0.8749), (-4.85, 0.8780), (-4.75, 0.8768), (-4.50, 0.8739),
    (-4.25, 0.8709), (-4.00, 0.8680), (-3.75, 0.8650), (-3.50, 0.8577), (-3.25, 0.8504),
    (-3.00, 0.8431), (-2.75, 0.8358), (-2.55, 0.8300), (-2.50, 0.8288), (-2.25, 0.8231),
    (-2.00, 0.8173), (-1.75, 0.8115), (-1.50, 0.8058), (-1.25, 0.8000), (-1.00, 0.7932),
    (-0.75, 0.7864), (-0.50, 0.7795), (-0.25, 0.7727), (-0.15, 0.7700), (0.00, 0.7650),
    (0.25, 0.7567), (0.50, 0.7483), (0.75, 0.7400), (1.00, 0.7754), (1.25, 0.8108),
    (1.35, 0.8250), (1.50, 0.8194), (1.75, 0.8100), (2.00, 0.8006), (2.25, 0.7913),
    (2.50, 0.7819), (2.55, 0.7800), (2.75, 0.7720), (3.00, 0.7620), (3.25, 0.7520),
    (3.50, 0.7420), (3.75, 0.7320), (4.00, 0.7220), (4.05, 0.7200), (4.25, 0.7080),
    (4.50, 0.6930), (4.75, 0.6780), (5.00, 0.6630), (5.05, 0.6600), (5.25, 0.6520),
    (5.50, 0.6420), (5.75, 0.6320), (6.00, 0.6220), (6.25, 0.6120), (6.50, 0.6020),
    (6.55, 0.6000), (6.75, 0.5920), (7.00, 0.5820), (7.25, 0.5720), (7.50, 0.5620),
    (7.75, 0.5520), (8.00, 0.5420), (8.05, 0.5400), (8.25, 0.5333), (8.50, 0.5250),
    (8.75, 0.5167), (9.00, 0.5083), (9.25, 0.5000), (9.50, 0.4900), (9.75, 0.4800),
    (10.00, 0.4700), (10.25, 0.4600), (10.50, 0.4475), (10.75, 0.4350), (11.00, 0.4225),
    (11.05, 0.4200), (11.25, 0.4000), (11.50, 0.4000), (11.75, 0.4000), (12.00, 0.4000),
    (12.25, 0.4000), (12.50, 0.4000), (12.75, 0.4000), (13.00, 0.4000), (13.25, 0.4000),
    (13.50, 0.4000), (13.75, 0.4000), (14.00, 0.4000), (14.25, 0.4000), (14.50, 0.4000),
    (14.75, 0.4000), (15.00, 0.4000), (15.25, 0.4000), (15.50, 0.4000), (15.75, 0.4000),
    (16.00, 0.4000), (16.25, 0.4000), (16.50, 0.4000), (16.75, 0.4000), (17.00, 0.4000),
    (17.25, 0.4000), (17.50, 0.4000), (17.75, 0.4000), (18.00, 0.4000), (18.25, 0.4000),
    (18.50, 0.4000), (18.55, 0.5800), (18.65, 0.6550), (18.75, 0.6950), (18.85, 0.7200),
    (19.00, 0.7480), (19.17, 0.7680), (19.25, 0.7665), (19.50, 0.7617), (19.75, 0.7569),
    (19.85, 0.7550), (20.00, 0.7512), (20.25, 0.7450), (20.45, 0.7400), (20.50, 0.7385),
    (20.75, 0.7310), (20.95, 0.7250), (21.00, 0.7235), (21.25, 0.7160), (21.45, 0.7100),
    (21.50, 0.7140), (21.75, 0.7340), (21.95, 0.7500), (22.00, 0.7557), (22.25, 0.7843),
    (22.30, 0.7900), (22.50, 0.8046), (22.71, 0.8200), (23.00, 0.8087), (23.25, 0.7989),
    (23.35, 0.7950), (23.50, 0.7890), (23.75, 0.7790), (24.00, 0.7690), (24.25, 0.7590),
    (24.35, 0.7550), (24.50, 0.7516), (24.75, 0.7459), (25.00, 0.7402), (25.25, 0.7345),
    (25.45, 0.7300), (25.50, 0.7292), (25.75, 0.7255), (26.00, 0.7218), (26.25, 0.7180),
    (26.45, 0.7150), (26.50, 0.7142), (26.75, 0.7105), (27.00, 0.7067), (27.25, 0.7030),
    (27.45, 0.7000), (27.50, 0.7014), (27.75, 0.7086), (28.00, 0.7157), (28.25, 0.7229),
    (28.50, 0.7300), (28.75, 0.7217), (29.00, 0.7133), (29.25, 0.7050), (29.40, 0.7000),
    (29.50, 0.6987), (29.75, 0.6956), (30.00, 0.6925), (30.20, 0.6900), (30.25, 0.6880),
    (30.50, 0.6780), (30.75, 0.6680), (31.00, 0.6580), (31.20, 0.6500), (31.25, 0.6483),
    (31.50, 0.6400), (31.75, 0.6317), (32.00, 0.6233), (32.25, 0.6150), (32.40, 0.6100),
    (32.50, 0.6140), (32.75, 0.6240), (33.00, 0.6340), (33.25, 0.6440), (33.40, 0.6500),
    (33.50, 0.6563), (33.75, 0.6719), (34.00, 0.6875), (34.20, 0.7000), (34.25, 0.7050),
    (34.50, 0.7300), (34.75, 0.7550), (34.90, 0.7700), (35.00, 0.7789), (35.25, 0.8011),
    (35.35, 0.8100), (35.50, 0.8196), (35.75, 0.8357), (36.00, 0.8518), (36.05, 0.8550),
    (36.25, 0.8658), (36.50, 0.8793), (36.55, 0.8820), (36.75, 0.8860), (37.00, 0.8910),
    (37.25, 0.8868), (37.50, 0.8825), (37.65, 0.8800), (37.75, 0.8789), (38.00, 0.8760),
    (38.25, 0.8731), (38.35, 0.8720), (38.50, 0.8694), (38.75, 0.8651), (39.00, 0.8609),
    (39.05, 0.8600), (39.25, 0.8570), (39.50, 0.8532), (39.75, 0.8495), (39.85, 0.8480),
    (40.00, 0.8538), (40.25, 0.8634), (40.50, 0.8731), (40.55, 0.8750), (40.75, 0.8818),
    (41.00, 0.8902), (41.25, 0.8986), (41.35, 0.9020), (41.50, 0.9044), (41.75, 0.9083),
    (42.00, 0.9122), (42.24, 0.9160), (42.50, 0.9083), (42.75, 0.9009), (42.95, 0.8950),
    (43.00, 0.8911), (43.25, 0.8714), (43.50, 0.8518), (43.65, 0.8400), (43.75, 0.8328),
    (44.00, 0.8147), (44.25, 0.7967), (44.50, 0.7786), (44.55, 0.7750), (44.75, 0.7628),
    (45.00, 0.7475), (45.25, 0.7322), (45.45, 0.7200), (45.50, 0.7180), (45.75, 0.7080),
    (46.00, 0.6980), (46.25, 0.6880), (46.45, 0.6800), (46.50, 0.6785), (46.75, 0.6713),
    (47.00, 0.6640), (47.25, 0.6567), (47.50, 0.6494), (47.65, 0.6450), (47.75, 0.6432),
    (48.00, 0.6387), (48.25, 0.6343), (48.50, 0.6298), (48.75, 0.6254), (49.00, 0.6209),
    (49.05, 0.6200), (49.25, 0.6167), (49.50, 0.6125), (49.75, 0.6083), (50.00, 0.6042),
    (50.25, 0.6000), (50.50, 0.6068), (50.75, 0.6136), (51.00, 0.6205), (51.25, 0.6273),
    (51.35, 0.6300), (51.50, 0.6400), (51.75, 0.6567), (52.00, 0.6733), (52.25, 0.6900),
    (52.50, 0.7067), (52.55, 0.7100), (52.75, 0.7233), (53.00, 0.7400), (53.25, 0.7567),
    (53.45, 0.7700), (53.50, 0.7725), (53.75, 0.7850), (54.00, 0.7975), (54.25, 0.8100),
    (54.41, 0.8180), (54.50, 0.8133), (54.75, 0.8004), (54.95, 0.7900), (55.00, 0.7913),
    (55.25, 0.7975), (55.50, 0.8038), (55.55, 0.8050), (55.75, 0.7968), (56.00, 0.7866),
    (56.25, 0.7764), (56.50, 0.7661), (56.65, 0.7600), (56.75, 0.7543), (57.00, 0.7400),
    (57.25, 0.7257), (57.50, 0.7114), (57.75, 0.6971), (58.00, 0.6829), (58.05, 0.6800),
    (58.25, 0.6667), (58.50, 0.6500), (58.75, 0.6333), (59.00, 0.6167), (59.25, 0.6000),
    (59.50, 0.5833), (59.55, 0.5800), (59.75, 0.5667), (60.00, 0.5500), (60.25, 0.5333),
    (60.50, 0.5167), (60.75, 0.5000), (61.00, 0.4833), (61.05, 0.4800), (61.25, 0.4680),
    (61.50, 0.4530), (61.75, 0.4380), (62.00, 0.4230), (62.25, 0.4080), (62.50, 0.3930),
    (62.75, 0.3780), (63.00, 0.3630), (63.05, 0.3600), (63.25, 0.3520), (63.50, 0.3420),
    (63.75, 0.3320), (64.00, 0.3220), (64.25, 0.3120), (64.50, 0.3020), (64.75, 0.2920),
    (65.00, 0.2820), (65.05, 0.2800), (65.25, 0.2790), (65.50, 0.2777), (65.75, 0.2765),
    (66.00, 0.2752), (66.25, 0.2740), (66.50, 0.2727), (66.75, 0.2715), (67.00, 0.2702),
    (67.05, 0.2700), (67.25, 0.2709), (67.50, 0.2720), (67.75, 0.2732), (68.00, 0.2743),
]
_RANGE_EYE = (-14.0, -9.0, 3.6)     # midpoint of hero/pan camera positions
_RANGE_LOOK = (-40.0, -95.0, 22.0)
_RANGE_RADIUS = 4300.0              # horizontal distance to the crest (far telephoto wall behind the DEM)
_RANGE_CAMS = ((0.0, -9.0, 1.0), (-28.0, -9.0, 0.25))   # hero/pan eye x,y + error weight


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


def _range_ref():
    """Hero frame vectors, Machhapuchhre bearing and apparent summit elevation (radians)."""
    ex, ey, ez = _RANGE_EYE
    fx, fy = _RANGE_LOOK[0] - ex, _RANGE_LOOK[1] - ey
    fl = math.hypot(fx, fy)
    fh = (fx / fl, fy / fl)
    rh = (fh[1], -fh[0])
    dx, dy = _DEM_PEAK[0] - ex, _DEM_PEAK[1] - ey
    az_peak = math.atan2(dx * rh[0] + dy * rh[1], dx * fh[0] + dy * fh[1])
    hx, hy = _RANGE_CAMS[0][:2]
    m_el = math.atan2(_DEM_PEAK[2] - ez, math.hypot(_DEM_PEAK[0] - hx, _DEM_PEAK[1] - hy))
    return fh, rh, az_peak, m_el


def _skyline_layer(name, segs, pts, matl, seed, radius=_RANGE_RADIUS, nv=33,
                   depth_front=420.0, depth_back=430.0, sharp=1.22, taper=1.05,
                   face_noise=0.18, crag=0.15, spur_amp=0.36, gully_amp=0.13):
    """Polar far-range wall: crest profile given directly as elevation ratio vs bearing offset.

    The crest sits on an arc of `radius` around the lakeside camera so every massif keeps its
    real apparent height (ratio * Machhapuchhre elevation) while staying below the DEM summit.
    `pts` = sorted (offset_deg, ratio) control points; faces drop radially front/back with ridged
    spurs, gullies and crag noise (kept zero at the crest so the skyline profile stays exact).
    """
    fh, rh, az_peak, m_el = _range_ref()
    ex, ey, ez = _RANGE_EYE
    deltas = _xs_grid(segs)
    nd = len(deltas)
    ws = [-1.0 + 2.0 * j / (nv - 1) for j in range(nv)]
    verts = []
    for j, w in enumerate(ws):
        aw = abs(w)
        rad = radius + (w * depth_back if w >= 0.0 else w * depth_front)
        prof = max(0.0, 1.0 - aw ** sharp) ** taper
        for d in deltas:
            az = az_peak + math.radians(d)
            ca, sa = math.cos(az), math.sin(az)
            x = ex + rad * (ca * fh[0] + sa * rh[0])
            y = ey + rad * (ca * fh[1] + sa * rh[1])
            if j == 0 or j == nv - 1:
                verts.append((x, y, -8.0))
                continue
            ratio = max(0.0, _interp(d, pts))
            # height that minimises weighted apparent-elevation error for hero + pan eyes
            sw = sd = 0.0
            for cx, cy, cw in _RANGE_CAMS:
                dc = math.hypot(x - cx, y - cy)
                sw += cw / dc
                sd += cw / (dc * dc)
            zc = ez + math.tan(ratio * m_el) * (sw / sd)
            drop = 1.0 - prof
            n1 = _ridged(d * 0.42, w * 0.9 + 7.3, seed, 3)
            n2 = _ridged(d * 1.15 + 11.1, w * 1.8 + 0.6, seed + 5, 2)
            n3 = _ridged(d * 0.85 + 3.7, w * 1.5 + 1.3, seed + 23, 3)
            dr = min(1.0, drop * 6.0)
            nf = 1.0 + dr * drop * (face_noise * (1.35 * (n1 - 0.48) + 0.40 * (n2 - 0.48))
                                    + crag * (n3 - 0.48))
            env = dr * (prof ** 0.72) * drop * 3.2
            sx = d + 0.55 * w + 0.9 * math.sin(w * 2.4 + seed * 0.4)
            spur = _ridged(sx * 0.50, w * 1.1, seed + 11, 4)
            gx = d - 0.45 * w + 0.35 * math.sin(w * 3.7 + seed * 0.3)
            gully = _ridged(gx * 1.5, w * 2.8, seed + 17, 3)
            z = zc * prof * nf * (1.0 + env * (spur_amp * (spur - 0.45) + gully_amp * (gully - 0.45)))
            verts.append((x, y, max(-8.0, z)))
    faces = []
    for j in range(nv - 1):
        a0 = j * nd
        b0 = (j + 1) * nd
        for i in range(nd - 1):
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


def _geo_inputs(nt, sun=_WEST_SUN):
    geo = nt.node("ShaderNodeNewGeometry")
    sp = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Position"], sp.inputs[0])
    sn = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Normal"], sn.inputs[0])
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.L(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = _norm3(sun)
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
        _, n_streak = nt.streak(pos, 0.032, 0.022, 0.038, 4.0, 0.62)
        gentle = nt.maprange(up, 0.26, 0.62, 0.0, 1.0)
        sm = nt.math("ADD", nt.math("MULTIPLY", gentle, 0.55), nt.math("MULTIPLY", alt01, 0.50))
        sm = nt.math("ADD", sm, nt.math("MULTIPLY", nt.math("SUBTRACT", n_streak, 0.5), 0.50))
        sm = nt.math("SUBTRACT", sm, 0.14)
        snow = nt.maprange(sm, 0.28, 0.44, 0.0, 1.0)
        rock = nt.mixc(nt.maprange(n_big, 0.32, 0.68, 0.0, 1.0), hexcol("#3a415c"), hexcol("#625d78"))
        lam01 = nt.maprange(lam, -0.15, 0.60, 0.0, 1.0)
        rock = nt.mixc(nt.math("MULTIPLY", lam01, 0.42), rock, hexcol("#84665d"))
        snow_col = nt.mixc(nt.math("MULTIPLY", lam01, 0.85), hexcol("#95a2cc"), hexcol("#f8e6d4"))
        base = nt.mixc(snow, rock, snow_col)
        base = nt.mixc(nt.maprange(alt, 0.0, 420.0, 0.40, 0.10), base, hexcol("#949bc0"))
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

    # ---- far Himalayan skyline: snow + dark rock ribs with warm alpenglow, strong aerial haze
    m, fresh = _new_mat("him_range_far")
    if fresh:
        nt = _NT(m.node_tree)
        out_n = nt.node("ShaderNodeOutputMaterial")
        geo, sp, sn, lam = _geo_inputs(nt, sun=(-0.68, 0.40, 0.28))
        pos, px_, py_, pz_ = (geo.outputs["Position"], sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"])
        alt = pz_
        alt01 = nt.maprange(alt, 260.0, 1150.0, 0.0, 1.0)
        steep = nt.maprange(sn.outputs["Z"], 0.74, 0.32, 0.0, 1.0)
        # polar (bearing, height) coords around the lakeside eye so fall-line ribs run down each
        # peak's face wherever it sits on the skyline arc; world position keeps them fixed.
        dx = nt.math("SUBTRACT", px_, _RANGE_EYE[0])
        dy = nt.math("SUBTRACT", py_, _RANGE_EYE[1])
        bear = nt.math("MULTIPLY", nt.math("ARCTAN2", dy, dx), -1.0)  # increases screen-right
        rad = nt.math("SQRT", nt.math("ADD", nt.math("MULTIPLY", dx, dx), nt.math("MULTIPLY", dy, dy)))

        def _couloir(k_ang, k_z, detail, rough, du=0.0, power=2.0, dist=0.42):
            cv = nt.node("ShaderNodeCombineXYZ")
            nt.L(nt.math("ADD", nt.math("MULTIPLY", bear, k_ang), du), cv.inputs["X"])
            nt.L(nt.math("MULTIPLY", rad, 0.0022), cv.inputs["Y"])
            nt.L(nt.math("MULTIPLY", pz_, k_z), cv.inputs["Z"])
            cn = nt.node("ShaderNodeTexNoise", noise_dimensions="3D")
            nt.L(cv.outputs[0], cn.inputs["Vector"])
            cn.inputs["Scale"].default_value = 1.0
            cn.inputs["Detail"].default_value = detail
            cn.inputs["Roughness"].default_value = rough
            cn.inputs["Distortion"].default_value = dist
            r = nt.math("SUBTRACT", 1.0, nt.math("ABSOLUTE", nt.math("SUBTRACT", nt.math("MULTIPLY", cn.outputs["Fac"], 2.0), 1.0)))
            return nt.math("POWER", r, power)

        C0 = _couloir(165.0, 0.0058, 5.0, 0.62, power=2.0)     # tall couloirs / rock ribs
        C0X = _couloir(165.0, 0.0058, 5.0, 0.62, du=0.0040, power=2.0)
        C1 = _couloir(62.0, 0.0032, 4.0, 0.58, power=1.7)      # broad buttress bands
        C1X = _couloir(62.0, 0.0032, 4.0, 0.58, du=0.0070, power=1.7)
        C2 = _couloir(390.0, 0.011, 4.0, 0.60, power=1.8)      # fine rock/snow streaks
        C2X = _couloir(390.0, 0.011, 4.0, 0.60, du=0.0025, power=1.8)
        n_big = nt.noise(pos, 0.016, 5.0, 0.64)
        n_fine = nt.noise(pos, 0.050, 4.0, 0.66)

        # bimodal rock/snow: rock on steep faces and rib crests, snow in couloirs and fields.
        # The smooth crest dome has little steepness, so a cross-slope rock field independent of
        # `steep` (n_big + C2 + n_fine) breaks it up instead of leaving a flat snow cap.
        rk = nt.math("ADD", nt.math("MULTIPLY", nt.math("SUBTRACT", steep, 0.52), 0.55),
                     nt.math("MULTIPLY", nt.math("SUBTRACT", C0, 0.64), 1.15))
        rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", C1, 0.64), 0.95))
        rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", C2, 0.60), 0.85))
        rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", n_big, 0.48), 1.25))
        rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", n_fine, 0.50), 0.70))
        rk = nt.math("SUBTRACT", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", alt01, 0.55), 0.08))
        rk = nt.math("ADD", rk, 0.02)
        rock = nt.maprange(rk, 0.08, 0.21, 0.0, 1.0)
        snow = nt.math("SUBTRACT", 1.0, rock)

        # alpenglow: sun from frame-left + side bias toward screen-left (+x) + rib-relief fake normals
        lam = nt.math("ADD", 0.05, nt.math("MULTIPLY", lam, 0.55))
        lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.maprange(px_, -2600.0, 700.0, -1.0, 1.0), 0.16))
        lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", C1X, C1), 0.55))
        lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", C0X, C0), 0.62))
        lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", C2X, C2), 0.30))
        lit = nt.maprange(lam, 0.14, 0.78, 0.0, 1.0)
        gold = nt.maprange(lam, 0.58, 1.00, 0.0, 1.0)

        rock_col = nt.mixc(lit, hexcol("#2d2f4a"), hexcol("#b98872"))
        rock_col = nt.mixc(nt.math("MULTIPLY", nt.math("MULTIPLY", gold, 0.55), lit), rock_col, hexcol("#d69a68"))
        rock_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_fine, 0.38, 0.70, 0.0, 1.0), 0.35), rock_col, hexcol("#6c5f74"))

        snow_col = nt.mixc(lit, hexcol("#7f8cc0"), hexcol("#fff4e6"))
        gold_f = nt.math("MULTIPLY", nt.math("MULTIPLY", gold, 0.40), lit)
        snow_col = nt.mixc(gold_f, snow_col, hexcol("#ffd0a6"))
        coul = nt.maprange(C0, 0.44, 0.10, 0.0, 1.0)
        snow_col = nt.mixc(nt.math("MULTIPLY", coul, 0.62), snow_col, hexcol("#5c679c"))
        snow_col = nt.mixc(nt.math("MULTIPLY", nt.maprange(n_fine, 0.42, 0.72, 0.0, 1.0), 0.22),
                           snow_col, hexcol("#a9b2d6"))

        base = nt.mixc(snow, rock_col, snow_col)
        # aerial haze: cool blue-lavender veil, stronger low down, kept light enough for ribs to read
        haze = nt.maprange(alt, 1150.0, 280.0, 0.16, 0.42)
        base = nt.mixc(haze, base, hexcol("#99a5cc"))
        _finish_principled(nt, out_n, base, 0.44, base_mul=0.55)
    out["range"] = m
    return out


# ------------------------------------------------------------------ real DEM graft (CMPLab machapuchare-secad, CC-BY 4.0)
# Recipe from the pokhara-layers plan.py graft: recentre on the summit, footprint scale, Y flip,
# z x1.5, tile-edge skirt fade into the apron, fork saddle. Placement: summit (-360,-1380,730),
# footprint 950 — apex ~21% down-frame in hero/pan/jetty, flanks inside the frame.

_DEM_PEAK = (-1350.0, -3985.0, 1320.0)  # far telephoto placement: big massif, summit ~17 deg above the hero eye
_DEM_WIDTH = 2400.0                     # footprint width in world units (source tile is 100 wide)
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
    glb = os.environ.get("POKHARA_DEM_GLB", "").strip()
    if glb:
        if os.path.isfile(glb):
            return glb
        if os.path.isdir(glb):
            dirs.append(glb)
    ea = os.environ.get("POKHARA_ASSETS", "")
    if ea:
        dirs.append(ea)
    strict = os.environ.get("POKHARA_ASSETS_STRICT", "").strip().lower() in ("1", "true", "yes", "on")
    if not (strict and ea):
        dirs.append(os.path.expanduser("~/Downloads"))
        userprof = os.environ.get("USERPROFILE")
        if userprof:
            dirs.append(os.path.join(userprof, "Downloads"))
        if os.name != "nt":  # WSL: Windows user Downloads folders
            try:
                dirs += [os.path.join("/mnt/c/Users", u, "Downloads") for u in sorted(os.listdir("/mnt/c/Users"))]
            except OSError:
                pass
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

    # fine diagonal crag / rock-rib streaks across the Fishtail face (XZ rotated projection)
    def _rib_diag(angle, sx, sy, sz, detail, rough, ox=0.0, oz=0.0, power=3.0):
        ca, sa = math.cos(angle), math.sin(angle)
        cv = nt.node("ShaderNodeCombineXYZ")
        nt.L(nt.math("ADD", nt.math("ADD", nt.math("MULTIPLY", px_, sx * ca),
                                    nt.math("MULTIPLY", pz_, sx * sa)), ox), cv.inputs["X"])
        nt.L(nt.math("MULTIPLY", py_, sy), cv.inputs["Y"])
        nt.L(nt.math("ADD", nt.math("ADD", nt.math("MULTIPLY", px_, -sz * sa),
                                    nt.math("MULTIPLY", pz_, sz * ca)), oz), cv.inputs["Z"])
        cn = nt.node("ShaderNodeTexNoise", noise_dimensions="3D")
        nt.L(cv.outputs[0], cn.inputs["Vector"])
        cn.inputs["Scale"].default_value = 1.0
        cn.inputs["Detail"].default_value = detail
        cn.inputs["Roughness"].default_value = rough
        cn.inputs["Distortion"].default_value = 0.28
        r = nt.math("SUBTRACT", 1.0, nt.math("ABSOLUTE", nt.math("SUBTRACT", nt.math("MULTIPLY", cn.outputs["Fac"], 2.0), 1.0)))
        return nt.math("POWER", r, power)

    _da = 0.38
    D0 = _rib_diag(_da, 0.017, 0.0035, 0.0034, 4.0, 0.58, power=2.3)
    D0X = _rib_diag(_da, 0.017, 0.0035, 0.0034, 4.0, 0.58, ox=0.30, power=2.3)
    D1 = _rib_diag(_da, 0.052, 0.0085, 0.0095, 3.0, 0.58, power=2.0)
    D1X = _rib_diag(_da, 0.052, 0.0085, 0.0095, 3.0, 0.58, ox=0.30, power=2.0)

    # rock vs snow: snow dominates; rock shows where the satellite is dark (rock fields), on steep
    # walls and along the down-slope rib crests, while gentle low flanks stay a broad glacier field.
    sn = nt.node("ShaderNodeSeparateXYZ")
    nt.L(geo.outputs["Normal"], sn.inputs[0])
    alt01 = nt.maprange(alt, 100.0, 1000.0, 0.0, 1.0)
    steep = nt.maprange(sn.outputs["Z"], 0.62, 0.24, 0.0, 1.0)
    rk = nt.math("MULTIPLY", nt.math("SUBTRACT", 0.70, lum), 0.40)
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", alt01, 0.50), 0.18))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", steep, 0.55))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R0, 0.52), 0.25))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R1, 0.48), 0.45))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R2, 0.44), 0.45))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", R3, 0.44), 0.25))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", D0, 0.50), 0.34))
    rk = nt.math("ADD", rk, nt.math("MULTIPLY", nt.math("SUBTRACT", D1, 0.46), 0.26))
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
    lam = nt.math("ADD", lam, nt.math("MULTIPLY", nt.maprange(px_, -2050.0, -450.0, -1.0, 1.0), 0.22))
    lam = nt.math("ADD", lam, nt.maprange(lum, 0.45, 0.72, -0.10, 0.08))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R1X, R1), 0.32))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", RX, R0), 0.38))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", RZ, R0), 0.10))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R2X, R2), 0.20))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", R3X, R3), 0.10))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", D0X, D0), 0.34))
    lam = nt.math("SUBTRACT", lam, nt.math("MULTIPLY", nt.math("SUBTRACT", D1X, D1), 0.22))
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
    # crisp diagonal rock-rib streaks cut through the snow
    dstreak = nt.math("MULTIPLY", nt.maprange(D0, 0.60, 0.92, 0.0, 1.0),
                      nt.maprange(lit, 0.05, 0.65, 0.55, 1.0))
    snow_col = nt.mixc(nt.math("MULTIPLY", dstreak, 0.34), snow_col, hexcol("#7d86b2"))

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
    col = nt.mixc(nt.math("MULTIPLY", attr.outputs["Fac"], 0.88), col, hexcol("#9ba8cc"))
    # far aerial perspective: cool blue-lavender haze, strongest low on the hidden base
    haze = nt.maprange(alt, 40.0, 980.0, 0.54, 0.20)
    col = nt.mixc(haze, col, hexcol("#97a6cc"))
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


def _apply_xform(objs, origin, scale, yaw):
    """Transform standalone mesh objects as one assembly (identity defaults are a no-op)."""
    if tuple(origin) == (0.0, 0.0, 0.0) and scale == 1.0 and yaw == 0.0:
        return
    if scale <= 0.0:
        raise ValueError("himalaya: scale must be > 0")
    xf = (Matrix.Translation(origin) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
          @ Matrix.Scale(scale, 4))
    bpy.context.view_layer.update()
    for ob in objs:
        ob.matrix_world = xf @ ob.matrix_world.copy()
    bpy.context.view_layer.update()


def build(origin=(0.0, 0.0, 0.0), scale=1.0, yaw=0.0):
    """Create the 3D Himalaya layers in the current scene. Returns the mesh objects.

    origin/scale/yaw transform the whole assembly rigidly+uniformly (yaw in degrees about +Z);
    the defaults leave the pokhara_town framing untouched.
    """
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

    # supporting Himalaya skyline encircling Machhapuchhre: Annapurna South + Hiunchuli left,
    # Annapurna III + Gangapurna right, Annapurna IV/II + Lamjung wider right, Dhaulagiri left,
    # Manaslu + Himalchuli far right
    # +68 deg end: any wider and the polar arc wraps to y > 0, poking behind the north town hill.
    objs.append(_skyline_layer(
        "him_range", [(-30.0, -13.0, 0.22), (-13.0, 28.0, 0.10), (28.0, 68.0, 0.22)],
        _SKYLINE_PTS, mats["range"], seed=59,
        face_noise=0.16, crag=0.16, spur_amp=0.40, gully_amp=0.18))

    # Old flat foothill/mid/east-spur strips are retired: himalaya_hills supplies the textured
    # layered foothills in front, and keeping stale objects here breaks pokhara_town's backdrop loop.
    _apply_xform(objs, origin, scale, yaw)
    return objs


# ------------------------------------------------------------------ procedural sky

# Preset sky palettes for build_sky(tod=..., palette=...). "dusk" matches the original pokhara_town
# sky; any key can be overridden through build_sky(palette={...}).
SKY_PRESETS = {
    "dusk": dict(
        ramp=[(0.0, "#fbc7a0"), (0.08, "#f6b795"), (0.16, "#eca59b"),
              (0.24, "#d39eb0"), (0.32, "#ada0c2"), (0.42, "#9696c4"),
              (0.55, "#868cc0"), (0.75, "#7c83b8"), (1.0, "#6f78b0")],
        warm_col="#ffbe86", core_col="#ffe3b6", horizon_col="#fbb88a", left_col="#c9928f",
        rays_col="#ffe0b4", rays_w=1.0,
        veil_col="#eeb2a4", veil_w=0.15,
        cum_under="#a9869f", cum_lit="#ffd9b0", cum_low="#9f87a2", cum_w=1.0,
        wisp_col="#dfb8c4", wisp_w=0.32,
        moon=None,
    ),
    "morning": dict(
        ramp=[(0.0, "#ffd8b2"), (0.08, "#ffd1bc"), (0.16, "#f8c6c8"),
              (0.24, "#e2c4d8"), (0.32, "#c2cbe6"), (0.42, "#aac4e6"),
              (0.55, "#96bade"), (0.75, "#83abda"), (1.0, "#6f99ce")],
        warm_col="#ffd5a2", core_col="#fff0d2", horizon_col="#ffcf9f", left_col="#e8b6b8",
        rays_col="#ffe6c2", rays_w=0.7,
        veil_col="#f2c2b8", veil_w=0.20,
        cum_under="#c99aa6", cum_lit="#ffe0bd", cum_low="#b694a8", cum_w=0.95,
        wisp_col="#eed0d8", wisp_w=0.34,
        moon=None,
    ),
    "day": dict(
        ramp=[(0.0, "#d6e5f2"), (0.08, "#c6dced"), (0.16, "#b2cfe9"),
              (0.24, "#9cc2e5"), (0.32, "#88b4de"), (0.42, "#75a5d6"),
              (0.55, "#6496cd"), (0.75, "#5283bc"), (1.0, "#4171a8")],
        warm_col="#fff6e0", core_col="#fffdf4", horizon_col="#eef5fa", left_col="#dbe8f2",
        rays_col="#fff6dc", rays_w=0.15,
        veil_col="#f4f8fc", veil_w=0.12,
        cum_under="#b9c8da", cum_lit="#ffffff", cum_low="#a9bdd4", cum_w=0.85,
        wisp_col="#f2f7fc", wisp_w=0.35,
        moon=None,
    ),
    "night": dict(
        ramp=[(0.0, "#1c2a4c"), (0.08, "#192644"), (0.16, "#161f3c"),
              (0.24, "#121b34"), (0.32, "#0f172d"), (0.42, "#0c1327"),
              (0.55, "#0a1020"), (0.75, "#080c19"), (1.0, "#050812")],
        warm_col="#6e84b8", core_col="#9fb2dc", horizon_col="#26365c", left_col="#1d2b4e",
        rays_col="#8fa4d0", rays_w=0.35,
        veil_col="#203055", veil_w=0.18,
        cum_under="#2a3658", cum_lit="#aebfe0", cum_low="#233050", cum_w=0.75,
        wisp_col="#52648c", wisp_w=0.30,
        strength=0.38,
        moon=dict(dir=(-0.55, -0.72, 0.42), halo_col="#9db2e0", halo_w=0.55, halo_pow=11.0,
                  disc_col="#f0f4ff", disc_lo=0.9991, disc_hi=0.9997),
    ),
}


def build_sky(scene=None, tod="dusk", palette=None):
    """Rewrite the camera-ray background of scene.world into a procedural gradient sky.

    tod: "dusk" (default, pokhara_town look), "day", "morning" or "night" (navy + moon halo).
    palette: optional dict overriding any key of SKY_PRESETS[tod] (colours, ramp, cloud weights...).
    """
    if tod not in SKY_PRESETS:
        raise ValueError(f"build_sky: tod must be one of {sorted(SKY_PRESETS)}, got {tod!r}")
    pal = dict(SKY_PRESETS[tod])
    if palette:
        pal.update(palette)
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
    bg.inputs["Strength"].default_value = float(pal.get("strength", 1.15))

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
    sky = h.ramp(zc, pal["ramp"])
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
    sky = h.mixc(warm, sky, hexcol(pal["warm_col"]))
    core = h.math("ADD", _glow((-0.72, -0.62, 0.03), 7.0, 0.80, 0.0, 0.22),
                  _glow((-0.88, 0.48, 0.03), 7.0, 0.50, 0.0, 0.20))
    sky = h.mixc(h.math("MINIMUM", core, 0.80), sky, hexcol(pal["core_col"]))
    horizon = h.maprange(zc, 0.04, 0.34, 1.0, 0.0)
    sky = h.mixc(h.math("MULTIPLY", horizon, 0.42), sky, hexcol(pal["horizon_col"]))
    # low dusty-rose warmth low on the left horizon only (top stays pale blue-violet)
    leftw = _glow((0.92, -0.40, 0.05), 1.4, 0.34, 0.0, 0.40)
    sky = h.mixc(leftw, sky, hexcol(pal["left_col"]))
    # optional moon halo + disc (night preset)
    moon = pal.get("moon")
    if moon:
        md = h.node("ShaderNodeCombineXYZ")
        mv = _norm3(moon["dir"])
        md.inputs["X"].default_value = mv[0]
        md.inputs["Y"].default_value = mv[1]
        md.inputs["Z"].default_value = mv[2]
        mdot = h.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        h.L(nrm.outputs[0], mdot.inputs[0])
        h.L(md.outputs[0], mdot.inputs[1])
        mf = h.math("MAXIMUM", mdot.outputs["Value"], 0.0)
        mhalo = h.math("MULTIPLY", h.math("POWER", mf, moon.get("halo_pow", 11.0)), moon.get("halo_w", 0.55))
        mouter = h.math("MULTIPLY", h.math("POWER", mf, 3.0), moon.get("halo_w", 0.55) * 0.35)
        mhalo = h.math("MINIMUM", h.math("ADD", mhalo, mouter), 0.85)
        sky = h.mixc(mhalo, sky, hexcol(moon["halo_col"]))
        mdisc = h.maprange(mf, moon.get("disc_lo", 0.9991), moon.get("disc_hi", 0.9997), 0.0, 1.0)
        sky = h.mixc(mdisc, sky, hexcol(moon["disc_col"]))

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
    rw = pal["rays_w"]
    rays = h.math("ADD",
                  _rays(-0.70, -0.66, 0.10 * rw, 1.7, freq=44.0, lo=0.53, hi=0.66, z_hi=0.42),
                  _rays(-0.62, -0.74, 0.05 * rw, 3.3, freq=64.0, lo=0.56, hi=0.68, z_hi=0.34))
    rays = h.math("ADD", rays, _rays(-0.85, 0.50, 0.06 * rw, 4.3, freq=42.0, lo=0.53, hi=0.65, z_hi=0.40))
    rays = h.math("MINIMUM", rays, 0.18)
    sky = h.mixc(rays, sky, hexcol(pal["rays_col"]))

    # thin rose horizon veil (subtle; the main low cloud is sculpted cumulus puffs below)
    cm = _cloud(0.55, 0.55, 3.4, 1.8, 6.0, 0.60, 0.5, 0.54, 0.72, _band(0.30, 0.40, 0.04),
                pal["veil_w"], off=4.1)
    sky = h.mixc(cm, sky, hexcol(pal["veil_col"]))

    # localized dusk cumulus puffs screen-right (hero/pan/jetty: right of the peak flank).
    # Overlapping round lobes with a crisp noise edge instead of one wide horizontal smear.
    def _cumulus(cx, cy, rx, ry, lo_z, hi_z, fade, scale, seed, alpha):
        dx = h.math("DIVIDE", h.math("SUBTRACT", px, cx), rx)
        dy = h.math("DIVIDE", h.math("SUBTRACT", py, cy), ry)
        r2 = h.math("ADD", h.math("MULTIPLY", dx, dx), h.math("MULTIPLY", dy, dy))
        fall = h.maprange(r2, 1.0, 0.18, 0.0, 1.0)
        dom = h.node("ShaderNodeCombineXYZ")
        h.L(h.math("ADD", h.math("MULTIPLY", px, 2.4), seed), dom.inputs["X"])
        h.L(h.math("MULTIPLY", py, 2.4), dom.inputs["Y"])
        h.L(h.math("MULTIPLY", h.math("SUBTRACT", zc, lo_z), 7.0), dom.inputs["Z"])
        cn = h.node("ShaderNodeTexNoise", noise_dimensions="3D")
        h.L(dom.outputs[0], cn.inputs["Vector"])
        cn.inputs["Scale"].default_value = scale
        cn.inputs["Detail"].default_value = 3.6
        cn.inputs["Roughness"].default_value = 0.58
        cn.inputs["Distortion"].default_value = 0.42
        v = cn.outputs["Fac"]
        puff = h.maprange(v, 0.43, 0.58, 0.0, 1.0)
        shape = h.math("MULTIPLY", h.math("MULTIPLY", fall, puff), _band(lo_z, hi_z, fade))
        # sun-lit peach crown on the noise crest, dusty mauve underside
        lit = h.maprange(v, 0.44, 0.60, 0.0, 1.0)
        up = h.maprange(zc, lo_z + fade * 0.5, hi_z - fade, 0.35, 1.0)
        col = h.mixc(lit, hexcol(pal["cum_under"]), hexcol(pal["cum_lit"]))
        col = h.mixc(up, hexcol(pal["cum_low"]), col)
        return h.math("MULTIPLY", shape, alpha * pal["cum_w"]), col

    for _cx, _cy, _rx, _ry, _lo, _hi, _fd, _sc, _sd, _al in (
            (-0.85, -1.45, 0.36, 0.34, 0.255, 0.400, 0.028, 1.55, 7.3, 0.95),
            (-1.16, -1.62, 0.34, 0.30, 0.225, 0.355, 0.026, 1.85, 2.1, 0.90),
            (-0.60, -1.36, 0.24, 0.24, 0.300, 0.420, 0.025, 2.25, 4.7, 0.82),
            (-1.38, -1.42, 0.24, 0.22, 0.270, 0.400, 0.030, 2.55, 9.1, 0.62)):
        cb, cb_col = _cumulus(_cx, _cy, _rx, _ry, _lo, _hi, _fd, _sc, _sd, _al)
        sky = h.mixc(cb, sky, cb_col)
    # thin high wisps catching the last light against the violet
    cw = _cloud(0.80, 0.80, 4.8, 2.2, 5.0, 0.60, 0.9, 0.56, 0.72, _band(0.44, 0.62, 0.06),
                pal["wisp_w"], off=8.3)
    sky = h.mixc(cw, sky, hexcol(pal["wisp_col"]))

    h.L(sky, bg.inputs["Color"])
    return w
