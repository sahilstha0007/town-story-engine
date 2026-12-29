"""pokhara_town walkthrough clip: timing constants + the one camera path used by renderer and make.py.

Pure Python (no bpy). The eye smoothsteps along each straight route segment (staying exactly on the line
townplan's clearance test checks). The look direction interpolates as yaw/pitch (shortest turn) between the
direction of each key; on the two stretches that walk beside a house row (lane x=-55 and bazaar -> lane
x=55) the turn is held until the walker reaches the open junction, otherwise the camera stares into the
adjacent wall for most of the segment (shortcut: fixed hold per segment, hand-tune if route keys change). The
end pan into the houses is likewise held to t=84 so the lane view survives instead of staring at a near corner,
and the 12-22 pan carries a small left yaw bump mid-segment so the temple stays in frame.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(os.path.dirname(HERE))
RENDER = os.path.join(B, "render")
if RENDER not in sys.path:
    sys.path.insert(0, RENDER)
import townplan  # noqa: E402

FPS = 24
STILL_TIMES = [2, 15, 25, 45, 58, 70, 84]
ROUTE = townplan.walk_route()
DUR = float(ROUTE[-1][0])
# (start key t, end key t) -> fraction of the segment the look direction holds at the start key
LOOK_HOLD = {(37.0, 50.0): 0.68, (62.0, 74.0): 0.68, (81.0, 86.0): 0.6}
# (start key t, end key t) -> degrees added to yaw mid-segment (negative = pan left, zero at both keys)
LOOK_BUMP = {(12.0, 22.0): -8.0}


def _ease(u):
    return u * u * (3.0 - 2.0 * u)


def still_name(t):
    """Output file name for a still at global time t (2 -> still_02s.png, 2.5 -> still_02.5s.png)."""
    return "still_%ss.png" % (("%05.2f" % float(t)).rstrip("0").rstrip("."))


def _yaw_pitch(a, b):
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    return math.atan2(dx, dy), math.atan2(dz, math.hypot(dx, dy))


def eye_look(t):
    """(eye, look) tuples at global time t seconds."""
    t = max(float(ROUTE[0][0]), min(float(t), DUR))
    for a, b in zip(ROUTE, ROUTE[1:]):
        if t > b[0]:
            continue
        u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
        eye = tuple(a[i] + (b[i] - a[i]) * _ease(u) for i in (1, 2, 3))
        hold = LOOK_HOLD.get((a[0], b[0]), 0.0)
        el = 0.0 if u <= hold else _ease((u - hold) / (1.0 - hold))
        y0, p0 = _yaw_pitch(a[1:4], a[4:7])
        y1, p1 = _yaw_pitch(b[1:4], b[4:7])
        dy = (y1 - y0 + math.pi) % (2.0 * math.pi) - math.pi
        yaw, pitch = y0 + dy * el, p0 + (p1 - p0) * el
        yaw += math.radians(LOOK_BUMP.get((a[0], b[0]), 0.0)) * math.sin(math.pi * u) ** 2
        c = math.cos(pitch)
        look = (eye[0] + 10.0 * math.sin(yaw) * c, eye[1] + 10.0 * math.cos(yaw) * c, eye[2] + 10.0 * math.sin(pitch))
        return eye, look
    return tuple(ROUTE[-1][1:4]), tuple(ROUTE[-1][4:7])
