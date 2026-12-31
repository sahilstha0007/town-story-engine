"""Street lamp posts, festoon bulbs and practical point lights."""
import math

import bpy
from sets import Batch, emit_mat, point
from .materials import rod


def build(k):
    darkwood, lampglow, wirem = k["darkwood"], k["lampglow"], k["wirem"]
    posts = [(lx, ly) for lx in (-20, -7, 7, 20) for ly in (-7.5, 8.5)]
    Bl = Batch("pct_lamp_posts")
    for lx, ly in posts:
        Bl.box((lx, ly, 2.0), (0.16, 0.16, 4.0), darkwood)
        # lantern roof cap on top of the post (4.28 .. 4.44)
        Bl.cone((lx, ly, 4.28), 0.34, 0.0, 0.16, darkwood, sides=4, rot=math.pi / 4)
    # wall hooks for the festoon cord anchors on the shopfront wall
    for fx0 in (-19.5, 6.5):
        for ax in (fx0 - 0.3, fx0 + 13.3):
            Bl.box((ax, -11.17, 4.4), (0.10, 0.10, 0.26), darkwood)
    Bl.build()

    # lantern glow panes (non-shadow-casting so they never block their own practical light)
    Bg = Batch("pct_lamp_lanterns")
    for lx, ly in posts:
        Bg.box((lx, ly, 4.14), (0.28, 0.28, 0.28), lampglow)
    Bg.build(shadows=False)

    # festoon cords (catenary rods) + bulbs hanging just under the wire
    festmat = emit_mat("pct_festoonm", "#ffb85c", 1.7)
    Bw = Batch("pct_festoonwires")
    for fx0 in (-19.5, 6.5):
        pts = [(fx0 - 0.3, -11.2, 4.4)]
        for i in range(10):
            t = i / 9.0
            wz = 4.1 - 0.5 * (1 - (2 * t - 1) ** 2)
            pts.append((fx0 + 13.0 * t, -9.6, wz))
        pts.append((fx0 + 13.3, -11.2, 4.4))
        for a, b in zip(pts, pts[1:]):
            rod(Bw, wirem, a, b, 0.035, 0.035)
    Bw.build()
    for fx0 in (-19.5, 6.5):
        for i in range(10):
            t = i / 9.0
            bz = 4.1 - 0.5 * (1 - (2 * t - 1) ** 2) - 0.10
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(fx0 + 13.0 * t, -9.6, bz))
            ob = bpy.context.object
            ob.name = "pct_festoonbulb"
            ob.data.materials.append(festmat)

    # warm practical pools at the lamps: strong on the shop side, softer on the camera side
    for lx, ly in posts:
        if ly < 0:
            energy, radius = (420, 1.8) if abs(lx) == 20 else (520, 2.0)
        elif lx in (-20, 20):
            energy, radius = 260, 1.6
        else:
            continue
        point((lx, ly, 3.6), "#ffc27a", energy, radius)
    for lx, ly in [(-17.0, 8.6), (16.0, 8.6)]:
        point((lx, ly, 1.45), "#ffc27a", 20, 0.4)
    # low warm fills under the hero shopfront awnings to lift the facades
    for fx in (-12.0, 0.0):
        point((fx, -10.15, 2.25), "#ffb870", 28, 0.8)
    # kerb-level pools along the shop-side kerb, visible in street/shop/lane frames
    for fx in (-16.5, -3.5, 3.5, 13.5):
        point((fx, -6.9, 1.4), "#ffc27a", 70, 0.8)
