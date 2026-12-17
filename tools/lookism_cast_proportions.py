#!/usr/bin/env python3
"""Bake per-character body proportions into avatar.json (built-only edit, MUST run last).

The town-story renderer ignores the spec's `height` field (all R6 avatars come out the same size), so the
height / build / head-size differences are baked into the real mesh coordinates here:
  - taller/shorter: torso mesh shifts up by s, legs stretch from the floor to the new torso bottom, head moves up
  - wider/stockier: torso + legs scale in X, arms scale by a slightly smaller factor and stay flush
    (arm centres/pivots follow the torso edge so joints never gap)
  - deeper/chubbier: torso + arms + legs scale in Z
  - bigger head (shows the face better): head + hair/glasses accessories scale uniformly by k
Feet stay at local y = -3 (floor). Order: build -> paint -> detail -> proportions.
NOTE: not idempotent - always rebuild from specs before running.
"""
import json, os, sys
import numpy as np

ROOT = os.path.expanduser("~/town-story-engine")
BUILT = os.path.join(ROOT, "assets", "avatars_classic")
BASE_H = 5.1          # stock R6 total height in studs (floor 0 -> head top 5.1)

# h = actual height factor (0.88 shortest .. 1.09 tallest), w = torso width/build, d = depth,
# k = head scale; wa (arm width) is derived: slimmer than the torso on broad builds so arms read classy, not puffy.
CONF = {
    "daniel":     dict(h=0.93, w=1.06, d=1.10, k=1.08),
    "daniel_new": dict(h=1.06, w=1.04, d=1.00, k=1.08),
    "logan":      dict(h=1.05, w=1.14, d=1.12, k=1.07),
    "mrs_park":   dict(h=0.88, w=1.18, d=1.22, k=1.07),
    "zack":       dict(h=1.05, w=1.08, d=1.06, k=1.08),
    "mira":       dict(h=0.92, w=0.95, d=0.95, k=1.10),
    "vasco":      dict(h=1.09, w=1.24, d=1.18, k=1.07),
    "hyeji":      dict(h=0.93, w=0.95, d=0.95, k=1.10),
    "mae":        dict(h=0.94, w=0.95, d=0.95, k=1.10),
    "beom":       dict(h=0.97, w=0.99, d=0.99, k=1.09),
    "soojin":     dict(h=0.93, w=0.95, d=0.95, k=1.10),
    "gun":        dict(h=1.08, w=1.24, d=1.14, k=1.08),
    "james":      dict(h=1.05, w=1.02, d=0.99, k=1.08),
    "johan":      dict(h=1.00, w=0.97, d=0.97, k=1.09),
    "jake":       dict(h=1.04, w=1.14, d=1.10, k=1.08),
    "goo":        dict(h=1.02, w=1.00, d=1.00, k=1.08),
}


def apply(name):
    c = CONF[name]
    h, w, dep, k = c["h"], c["w"], c["d"], c["k"]
    wa = 0.55 + 0.45 * w                     # arm cross-section: slimmer than the torso on broad builds
    p = os.path.join(BUILT, name, "avatar.json")
    d = json.load(open(p))
    # target total height = BASE_H * h = 4 + s + 1.1k  (legs 3 studs fixed floor->hip line base)
    s = BASE_H * h - 4.0 - 1.1 * k
    L = (2.0 + s) / 2.0                      # leg stretch (keeps feet on the floor at local y = -3)
    for pname, part in d["parts"].items():
        V = np.array(part["verts"], dtype=np.float64)
        if pname == "Torso":
            V[:, 0] *= w; V[:, 1] += s; V[:, 2] *= dep
        elif pname == "Head":
            V *= k
            part["center"] = [0.0, 1.0 + s + 0.5 * k, 0.0]
            part["pivot"] = [0.0, 1.0 + s, 0.0]
        elif "Arm" in pname:
            cx = part["center"][0]
            px = part["pivot"][0]
            sgn = 1.0 if cx >= 0 else -1.0
            V[:, 0] *= wa; V[:, 2] *= dep
            part["center"] = [sgn * (w + 0.5 * wa), part["center"][1] + s, 0.0]
            part["pivot"] = [sgn * max(abs(px), 1.0) * w / 1.0 if abs(px) > 1.01 else px, part["pivot"][1] + s, 0.0]
            part["pivot"][0] = sgn * w
        elif "Leg" in pname:
            V[:, 0] *= w; V[:, 2] *= dep; V[:, 1] *= L
            part["center"] = [part["center"][0] * w, -3.0 + L * (part["center"][1] + 3.0), 0.0]
            part["pivot"] = [part["pivot"][0] * w, -3.0 + L * (part["pivot"][1] + 3.0), 0.0]
        part["verts"] = np.round(V, 5).tolist()
    for a in d.get("accessories", []):
        if a.get("part") == "Head":
            a["verts"] = np.round(np.array(a["verts"], dtype=np.float64) * k, 5).tolist()
    json.dump(d, open(p, "w"))
    print(f"{name:11s} h={h:.2f} w={w:.2f} arm={wa:.2f} d={dep:.2f} k={k:.2f}  torso_shift s={s:+.3f}  leg_stretch L={L:.3f}  -> total {3 + 1 + s + 1.1 * k:.2f} studs")


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(CONF)):
        apply(n)
    print("PROPORTIONS_DONE")
