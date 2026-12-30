"""pokhara_ambience: 12 s dusk ambience of the whole Phewa Tal postcard.

No voice and no captions: a hand-written story.py with three 4 s segments
(7 camera shots) on the pokhara_ambience set, plus moving Bullet bikes on the
shore road, rowboats gliding across the lake and a few promenade walkers.
make.py renders the segments, joins + grades the frames and adds the ambience
audio.

    python bounce/clips/pokhara_ambience/make.py preview
    python bounce/clips/pokhara_ambience/make.py final
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402

FPS = 24
DUR = 12.0
SET = "pokhara_ambience"
SEGMENTS = [("ambA", 0.0, 4.0, SET, None), ("ambB", 4.0, 8.0, SET, None), ("ambC", 8.0, 12.0, SET, None)]

# camera shots in GLOBAL time: (start, end, channel -> (start value, end value))
SHOTS = [
    # 1 wide vista of the whole ghat: peak, big lake, temple, jetty, stall + bikes
    (0.0, 2.1, dict(tx=(-1.08, -1.08), ty=(-23.56, -23.56), tz=(5.25, 5.25), dist=(48.0, 45.5), az=(-2.5, -2.5),
                    el=(7.5, 7.2), fov=(56.0, 56.0))),
    # 2 ghat from the road edge: jetty leading into open water, gliding boat, temple, hazy far shore
    (2.1, 4.0, dict(tx=(-11.0, -11.6), ty=(-46.0, -46.0), tz=(2.0, 2.0), dist=(41.6, 39.0),
                    az=(11.8, 12.5), el=(1.0, 1.0), fov=(48.0, 48.0))),
    # 3 house row west: teal shop, ochre ghar, garlands, lit windows
    (4.0, 5.7, dict(tx=(-12.5, -12.8), ty=(9.5, 9.4), tz=(3.6, 3.6), dist=(19.5, 17.6),
                    az=(-50.0, -46.0), el=(7.0, 6.8), fov=(52.0, 52.0))),
    # 4 from the promenade: a Bullet crosses the road past the tea stall and the house row
    (5.7, 7.0, dict(tx=(4.0, 4.8), ty=(8.0, 7.6), tz=(3.0, 3.0), dist=(17.65, 16.2),
                    az=(145.5, 143.0), el=(-1.95, -1.6), fov=(52.0, 52.0))),
    # 5 parked Bullet hero with the lake, temple and peak behind
    (7.0, 8.0, dict(tx=(-3.9, -4.0), ty=(4.75, 4.75), tz=(1.35, 1.35), dist=(10.6, 9.6),
                    az=(-15.0, -11.0), el=(8.2, 7.6), fov=(42.0, 42.0))),
    # 6 low ghat shot from the road edge: jetty, gliding boat, temple, big water
    (8.0, 10.0, dict(tx=(-14.5, -15.0), ty=(-31.0, -31.0), tz=(2.2, 2.2), dist=(27.0, 25.0),
                     az=(4.0, 2.0), el=(1.6, 1.5), fov=(46.0, 46.0))),
    # 7 final wide pull-out with a passing bike and gliding boats
    (10.0, 12.0, dict(tx=(0.2, 0.1), ty=(-31.0, -31.0), tz=(1.7, 1.8), dist=(43.0, 47.0),
                      az=(2.5, 1.0), el=(8.4, 9.3), fov=(54.0, 55.0))),
]

# moving riders: (prop, lane y, direction +1 east / -1 west, time at x=0, speed studs/s)
# Only one Harley-Davidson exists in Pokhara (Sahil's bike in pokhara_town), so no riders here.
RIDERS = []

# rowboats gliding across the lake: (prop, [[t0, x0, y, yaw], [t1, x1, y, yaw]])
# lanes y -36 (in front of the temple island) and -44; 1.4 m/s so each boat crosses shots 2 & 6 / 1 & 7
BOATS = [
    ("rowboat_man", [[0.0, -13.0, -36.0, -90.0], [24.0, 35.0, -36.0, -90.0]]),
    ("rowboat_man_red", [[0.0, 7.5, -44.0, 90.0], [24.0, -52.5, -44.0, 90.0]]),
]

def frames_of(t0, t1):
    return int(round(t0 * FPS)), int(round(t1 * FPS))


def _clip_path(keys, T0, T1):
    """Linear 2-key path [(t, x, y, yaw), ...] clipped to the segment window -> (local path, vis)."""
    (ta, xa, ya, yaw), (tb, xb, yb, _yaw) = keys
    a, b = max(ta, T0), min(tb, T1)
    if b - a < 1e-3:
        return None, None

    def at(t):
        u = (t - ta) / (tb - ta)
        return xa + (xb - xa) * u, ya + (yb - ya) * u

    x0, y0 = at(a)
    x1, y1 = at(b)
    path = [(a - T0, x0, y0, yaw), (b - T0, x1, y1, yaw)]
    if a > T0 + 1e-3:
        vis = [[0.0, False], [a - T0, True]]
    else:
        vis = [[0.0, True]]
    if b < T1 - 1e-3:
        vis += [[b - T0, True], [b - T0 + 0.03, False]]
    return path, vis


def _vehicle_prop(kind, y, direction, t_mid, speed, T0, T1):
    yaw = -90.0 if direction > 0 else 90.0
    half = 21.0
    t0, t1 = t_mid - half / speed, t_mid + half / speed
    path, vis = _clip_path([[t0, -direction * half, y, yaw], [t1, direction * half, y, yaw]], T0, T1)
    if path is None:
        return None
    return dict(kind="lib", prop=kind, pos=(path[0][1], path[0][2], 0.05), yaw=yaw, scale=1.0,
                path=path, vis=vis)


def _camera(S, T0, T1):
    for g0, g1, ch in SHOTS:
        if g1 <= T0 + 1e-6 or g0 >= T1 - 1e-6:
            continue
        t0, t1 = g0 - T0, g1 - T0
        cam = S.cut(t0, **{k: v[0] for k, v in ch.items()})
        cam.key(t0, "linear", **{k: v[0] for k, v in ch.items()})
        cam.key(t1, "linear", **{k: v[1] for k, v in ch.items()})


def build(seg=None):
    i = int(seg if seg is not None else os.environ.get("SEG", "0"))
    name, T0, T1, set_name, _ = SEGMENTS[i]
    S = anim.Scene("pokhara_ambience_" + name, duration=T1 - T0, set_name=set_name)
    _camera(S, T0, T1)
    for kind, y, direction, t_mid, speed in RIDERS:
        pr = _vehicle_prop(kind, y, direction, t_mid, speed, T0, T1)
        if pr:
            S.props.append(pr)
    for kind, keys in BOATS:
        path, vis = _clip_path(keys, T0, T1)
        if path:
            S.props.append(dict(kind="lib", prop=kind, pos=(path[0][1], path[0][2], -0.02),
                                yaw=keys[0][3], scale=1.0, path=path, vis=vis))
    return S
