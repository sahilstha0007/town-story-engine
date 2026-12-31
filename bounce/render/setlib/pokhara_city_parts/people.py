"""Pedestrians on the sidewalks: varied ages, outfits and poses."""
import math

from sets import Batch, mat


def build(k):
    Bp = Batch("pct_people")
    _pcache = {}

    def pmat(col):
        m = _pcache.get(col)
        if m is None:
            m = _pcache[col] = mat("pct_pop_" + col.strip("#"), col, 0.86, spec=0.15)
        return m

    def person(x, y, z, yaw, shirt, pants, skin, h=1.68, hair="#1c1612", skirt=False,
               hat=False, bag=None, pose="stand", shawl=None, basket=False, stick=False):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        k = 1.22 if h < 1.4 else 1.0          # children get a larger head ratio
        lean = 0.0                            # forward (-ly) torso lean

        def P(lx, ly, lz):
            return (x + lx * c - ly * s, y + lx * s + ly * c, z + lz)

        def bx(lx, ly, lz, sx, sy, sz, col):
            Bp.box(P(lx, ly, lz), (sx, sy, sz), pmat(col), yaw=yaw)

        if pose == "sit":
            # seated on a low stool: hips at 0.46, bent thighs/shins, torso shifted down
            dz, seat = -0.42, True
            bx(0.0, 0.02, 0.21, 0.44, 0.40, 0.42, "#6b4a30")
            for sg in (-1.0, 1.0):
                bx(sg * 0.11, -0.20, 0.45, 0.16, 0.40, 0.14, pants)
                bx(sg * 0.11, -0.36, 0.21, 0.16, 0.16, 0.42, pants)
                bx(sg * 0.11, -0.42, 0.045, 0.17, 0.28, 0.09, "#2a2119")
        else:
            dz, seat = 0.0, False
            if pose == "walk":
                stride = [(-0.13, h * 0.225, pants), (0.12, h * 0.235, pants)]
                lean = 0.05
            elif pose == "browse":
                stride = [(-0.06, h * 0.23, pants), (0.05, h * 0.23, pants)]
                lean = 0.14
            else:
                stride = [(0.0, h * 0.23, pants), (0.0, h * 0.23, pants)]
                lean = 0.05 if pose == "talk" else 0.0
            for i, sg in enumerate((-1.0, 1.0)):
                ly, lz, col = stride[i]
                bx(sg * 0.11, ly, lz, 0.16, 0.19, h * 0.46, col)
                bx(sg * 0.11, ly - 0.05, 0.045, 0.17, 0.28, 0.09, "#2a2119")

        # torso
        tz = h * 0.66 + dz
        ty = -lean
        bx(0.0, ty, tz, 0.46, 0.25, h * 0.35, shirt)
        if skirt:
            bx(0.0, ty * 0.4, h * 0.40 + dz + (0.30 if seat else 0.0), 0.56, 0.36,
               (h * 0.34) if not seat else 0.24, shirt)
        if shawl:
            bx(0.0, ty - 0.01, h * 0.75 + dz, 0.60, 0.34, h * 0.17, shawl)
            bx(0.0, ty - 0.02, h * 0.61 + dz, 0.20, 0.30, h * 0.20, shawl)

        # arms
        for sg in (-1.0, 1.0):
            ax, az = sg * 0.29, h * 0.65 + dz
            ay = ty + (sg * 0.13 if pose == "walk" else 0.0)
            if pose == "talk" and sg > 0:
                bx(sg * 0.31, ty - 0.14, h * 0.73 + dz, 0.12, 0.15, h * 0.24, shirt)
                bx(sg * 0.32, ty - 0.30, h * 0.82 + dz, 0.11, 0.30, 0.11, skin)
                continue
            if pose == "browse":
                bx(ax, ty - 0.08, az, 0.12, 0.15, h * 0.32, shirt)
                bx(ax, ty - 0.24, h * 0.62 + dz, 0.11, 0.30, 0.11, skin)
                continue
            if pose == "sit":
                bx(ax, ty - 0.06, h * 0.74 + dz, 0.12, 0.15, h * 0.22, shirt)
                bx(ax, ty - 0.22, h * 0.66 + dz, 0.11, 0.28, 0.11, skin)
                continue
            bx(ax, ay, az, 0.12, 0.15, h * 0.32, shirt)
            bx(ax, ay, h * 0.49 + dz, 0.11, 0.13, h * 0.05, skin)

        # neck, head, hair (hair offset hints at a turned head)
        hz = h * 0.855 + dz
        hy = ty - (0.10 if pose == "browse" else 0.0)
        turn = {"talk": (0.05, 0.03), "browse": (0.0, 0.05), "walk": (-0.03, 0.04)}.get(pose, (0.0, 0.0))
        bx(0.0, hy, hz, 0.13, 0.13, 0.07, skin)
        bx(0.0, hy, h * 0.925 + dz, 0.28 * k, 0.28 * k, h * 0.145, skin)
        bx(turn[0], hy + 0.025 + turn[1], h * 0.985 + dz, 0.30 * k, 0.30 * k, 0.075, hair)
        if k > 1.0 or hat:
            bx(turn[0], hy + 0.02 + turn[1], h * 0.935 + dz, 0.31 * k, 0.10 * k, h * 0.12, hair)

        if hat:
            bx(0.0, hy, h * 1.015 + dz, 0.42 * k, 0.42 * k, 0.035, "#d9c59a")
            bx(0.0, hy, h * 1.045 + dz, 0.27 * k, 0.27 * k, 0.09, "#cdb582")
        if bag:
            bx(0.34, ty + 0.02, h * 0.60 + dz, 0.13, 0.30, 0.28, bag)
        if basket:
            bx(-0.36, ty + 0.02, h * 0.44 + dz, 0.26, 0.26, 0.22, "#b08a4a")
        if stick:
            bx(0.40, ty - 0.10, h * 0.28, 0.05, 0.05, h * 0.58, "#5a3d24")

    S1, S2, S3 = "#a06a44", "#c58f66", "#7a4e30"
    GREY, WHITE = "#cfcac2", "#e2ddd4"
    # (x, y, z, yaw, shirt, pants, skin, h, hair, skirt, hat, bag, pose, shawl, basket, stick)
    people = (
        # camera-side sidewalk (+y); x -22..-11 shows at the right edge of the lane frame
        (-21.5, 8.7, 0.03, 250, "#c84b11", "#22262e", S1, 1.70, "#1c1612", False, False, None, "stand", None, False, False),
        (-14.6, 9.0, 0.03, 160, "#2f7f8f", "#2b2b33", S2, 1.62, "#241a14", True, False, "#8a3b2c", "talk", None, False, False),
        (3.2, 9.4, 0.03, 300, "#d8b24a", "#334455", S3, 1.66, "#1c1612", False, True, None, "stand", None, False, False),
        (13.0, 9.8, 0.03, 40, "#8a4a6a", "#2c2c2c", S1, 1.60, "#241a14", True, False, None, "walk", None, False, False),
        (-17.2, 9.8, 0.03, 200, "#3e5c3a", "#40352c", S2, 1.74, "#1c1612", False, False, "#4a3520", "walk", None, False, False),
        # shop-side sidewalk (-y), street + shop frames
        (-16.2, -8.7, 0.03, 90, "#c84b11", "#2b2b33", S2, 1.68, "#1c1612", False, False, "#8a3b2c", "walk", None, False, False),
        (-14.2, -9.05, 0.03, 110, "#2f7f8f", "#2b2b33", S1, 1.62, "#241a14", True, False, None, "talk", None, False, False),
        (-13.4, -8.5, 0.03, 270, "#e0b83a", "#334455", S3, 1.25, "#1c1612", False, False, None, "walk", None, False, False),
        (-11.5, -8.6, 0.03, 20, "#b23a3a", "#222a44", S3, 1.72, "#1c1612", False, False, "#4a3520", "browse", None, False, False),
        (-9.8, -9.0, 0.03, 320, "#2f6f5f", "#3b2d20", S1, 1.68, "#241a14", False, True, None, "stand", None, False, False),
        (-6.1, -8.9, 0.03, 250, "#a2457a", "#2c2c2c", S2, 1.58, "#1c1612", True, False, None, "talk", None, False, False),
        (-3.9, -8.4, 0.03, 180, "#3aa0b0", "#3a3028", S1, 1.30, "#241a14", False, False, None, "stand", None, False, False),
        (-2.5, -9.1, 0.03, 160, "#d8cfc0", "#cfc6b4", S3, 1.56, GREY, False, False, None, "stand", "#7a3b2c", False, True),
        (-1.5, -8.6, 0.03, 270, "#2f4f8f", "#3a3028", S2, 1.76, "#1c1612", False, False, "#4a3520", "walk", None, False, False),
        # shop-side near lane camera (lower-left of lane frame)
        (7.6, -9.1, 0.03, 180, "#8a3b52", "#334455", S1, 1.62, "#241a14", True, False, None, "sit", "#e0d8c8", False, False),
        (5.8, -8.9, 0.03, 270, "#7aa03a", "#40352c", S2, 1.22, "#1c1612", False, False, None, "walk", None, False, False),
        (3.6, -8.5, 0.03, 100, "#2f5fa8", "#22262e", S3, 1.74, "#1c1612", False, False, None, "talk", None, False, False),
        (1.4, -8.9, 0.03, 350, "#d98a2b", "#3b2d20", S2, 1.64, "#241a14", True, False, "#8a3b2c", "browse", None, False, False),
        (-0.4, -8.5, 0.03, 200, "#5a4a7a", "#2c2c2c", S1, 1.55, WHITE, True, False, None, "stand", "#8a2f6a", True, True),
    )
    for row in people:
        person(*row)
    Bp.build()
