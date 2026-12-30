"""pokhara_town walkthrough clip: timing constants + the one camera path used by renderer and make.py.

Pure Python (no bpy), deterministic functions of t. 86 s at 24 fps.

The eye smoothsteps along key positions through the walkable corridors:
  0-14 s  ghat promenade reveal over Phewa Tal / Tal Barahi / Himalaya
 14-28 s  lakeside glide past cafe terrace and moored boats to jetty + ticket kiosk
 28-38 s  turn onto cross lane x=-55, passing the chautari square
 38-62 s  bazaar arch (-55, 59.5) then east along the bazaar centreline to arch (55, 65)
 62-74 s  north up lane x=+55 (sidestepping the arch's north leg) and onto the winding hill footpath
 74-86 s  climb the footpath to the elevated south overlook, gentle end pan

The look target smoothsteps in yaw/pitch between world-space interest points (each measured from
the eye at that key time), so there is no yaw wrap and no fixed hold/bump hacks. From t=69.8 s
the eye height follows townplan.hill_z(x, y) + 2.2 m.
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
DUR = 86.0
STILL_TIMES = [2, 15, 25, 29, 34, 45, 58, 70, 84]
EYE_H = 2.2          # hill footpath eye height above terrain
TOWN_EYE_H = 2.4     # lakeside / lane / bazaar eye height
HILL_T0 = 69.8       # from here the eye z follows townplan.hill_z(x, y) + EYE_H


def _ease(u):
    return u * u * (3.0 - 2.0 * u)


def _hill(t, x, y):
    return (t, x, y, max(0.0, townplan.hill_z(x, y)) + EYE_H)


def _hill_look(t, x, y, up=3.0):
    return (t, x, y, max(0.0, townplan.hill_z(x, y)) + up)


# (t, x, y, z) eye keys
EYE_KEYS = (
    (0.0, 8.0, -9.2, 2.65),          # ghat / promenade start
    (14.0, -44.0, -9.4, 2.45),       # west past the ghat and cafe terrace
    (19.0, -57.5, -9.3, TOWN_EYE_H), # approaching jetty / kiosk
    (22.0, -64.0, -6.6, TOWN_EYE_H), # curve north around kiosk (-68, -9.2)
    (25.5, -71.0, -6.5, TOWN_EYE_H), # jetty head / lake landing
    (28.0, -66.5, -6.5, TOWN_EYE_H), # turn back from jetty
    (30.5, -56.5, -8.0, TOWN_EYE_H), # lane x=-55 mouth (road pass visible)
    (38.0, -55.0, 34.0, TOWN_EYE_H), # north up cross lane past chautari (-42, 47.4)
    (42.5, -55.0, 65.0, TOWN_EYE_H), # under west bazaar arch (-55, 59.5) into bazaar
    (62.0, 55.0, 65.0, TOWN_EYE_H),  # under east bazaar arch (55, 65); jog east of north leg
    (62.4, 56.5, 67.7, TOWN_EYE_H),
    (62.8, 56.4, 70.5, TOWN_EYE_H),
    (63.2, 55.5, 74.5, TOWN_EYE_H),
    (68.5, 55.0, 128.0, TOWN_EYE_H), # lane x=+55 reaching the hill foot
    _hill(69.8, 55.0, 140.0),        # hill footpath start (55, 140)
    _hill(71.8, 55.0, 152.0),
    _hill(74.0, 61.0, 164.0),
    _hill(77.5, 67.0, 177.0),
    _hill(81.0, 70.0, 189.0),
    _hill(84.0, 71.0, 199.0),
    _hill(86.0, 71.4, 202.5),        # elevated overlook drift
)

# (t, x, y, z) world-space look targets
LOOK_KEYS = (
    (0.0, -40.0, -100.0, 12.0),      # Phewa Tal, Tal Barahi, Himalaya
    (5.0, -20.0, -105.0, 10.0),      # pan across open water
    (14.0, -58.0, -92.0, 9.5),       # lake / moored boats ahead-left
    (19.0, -78.0, -45.0, 6.0),       # jetty and boats
    (22.0, -84.0, -30.0, 5.0),       # jetty / kiosk terrace
    (24.5, -79.0, -34.0, 4.0),       # jetty landing, moored rowboats
    (29.0, -72.0, 4.7, 1.8),         # turn back: kiosk, road, lakeside Harley bay
    (31.0, -55.0, 25.0, 3.5),        # north up lane x=-55
    (38.0, -55.0, 65.0, 4.5),        # lane straight to bazaar arch
    (42.5, 120.0, 65.0, 3.5),        # east along lit bazaar
    (58.0, 120.0, 65.0, 3.8),
    (62.0, 55.0, 110.0, 4.5),        # north under arch (55, 65) up lane x=+55
    (68.5, 55.0, 135.0, 4.0),
    _hill_look(69.8, 56.0, 165.0),   # winding hill footpath ahead
    _hill_look(74.0, 66.0, 178.0, 3.2),
    _hill_look(77.5, 69.0, 194.0),   # north along footpath, then pan left
    (84.0, -40.0, -95.0, 30.0),      # south overlook: bazaar, lake, Tal Barahi, full summit
    (86.0, -28.0, -95.0, 30.0),      # gentle end pan
)


# vertical camera FOV (degrees) keys: telephoto on the Himalaya reveals, wider in lanes/bazaar
LENS_KEYS = (
    (0.0, 30.0),     # telephoto lake + Machhapuchhre reveal
    (14.0, 36.0),    # lakeside glide
    (20.0, 44.0),    # jetty / kiosk
    (29.0, 40.0),    # Sahil's Harley pullout bay
    (33.0, 52.0),    # lane x=-55
    (42.0, 54.0),    # bazaar arches + stalls
    (62.0, 50.0),    # lane x=+55
    (70.0, 44.0),    # hill footpath
    (80.0, 35.0),    # elevated south overlook, telephoto Himalaya
    (86.0, 33.0),
)


def lens(t):
    """Vertical camera FOV in degrees at global time t (telephoto where the Himalaya is the subject)."""
    t = max(0.0, min(float(t), DUR))
    for a, b in zip(LENS_KEYS, LENS_KEYS[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            return a[1] + (b[1] - a[1]) * _ease(u)
    return LENS_KEYS[-1][1]


def still_name(t):
    """Output file name for a still at global time t (2 -> still_02s.png, 2.5 -> still_02.5s.png)."""
    return "still_%ss.png" % (("%05.2f" % float(t)).rstrip("0").rstrip("."))


def _pos(keys, t):
    t = max(keys[0][0], min(float(t), keys[-1][0]))
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            w = _ease(u)
            return tuple(a[i] + (b[i] - a[i]) * w for i in (1, 2, 3))
    return keys[-1][1:4]


def _eye(t):
    eye = _pos(EYE_KEYS, t)
    if t >= HILL_T0:
        eye = (eye[0], eye[1], max(0.0, townplan.hill_z(eye[0], eye[1])) + EYE_H)
    return eye


def _aim(t, target):
    eye = _eye(t)
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    return math.atan2(dx, dy), math.atan2(dz, math.hypot(dx, dy))


def eye_look(t):
    """(eye, look) tuples at global time t seconds."""
    t = max(0.0, min(float(t), DUR))
    eye = _eye(t)
    a, b = LOOK_KEYS[0], LOOK_KEYS[1]
    for k0, k1 in zip(LOOK_KEYS, LOOK_KEYS[1:]):
        if t <= k1[0]:
            a, b = k0, k1
            break
    else:
        a = b = LOOK_KEYS[-1]
    u = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
    w = _ease(max(0.0, min(1.0, u)))
    y0, p0 = _aim(a[0], a[1:4])
    y1, p1 = _aim(b[0], b[1:4])
    dyaw = (y1 - y0 + math.pi) % (2.0 * math.pi) - math.pi
    yaw, pitch = y0 + dyaw * w, p0 + (p1 - p0) * w
    c = math.cos(pitch)
    look = (eye[0] + 10.0 * math.sin(yaw) * c, eye[1] + 10.0 * math.cos(yaw) * c,
            eye[2] + 10.0 * math.sin(pitch))
    return eye, look
