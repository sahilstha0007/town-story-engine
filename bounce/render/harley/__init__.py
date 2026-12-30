"""Hero Harley-Davidson (full black): assembled from six independently built parts.

    harley.wheels    front/rear tyres, rims, laced spokes, hubs, brake rotors + calipers, rear pulley/belt
    harley.engine    45-deg V-twin, air cleaner, primary cover, exhaust, footboards, controls
    harley.frame     frame tubes, swingarm, rear shocks, kickstand, brackets
    harley.body      tank, fenders, seat, tail lamp, plate, saddlebags/sissy bar/windshield (touring)
    harley.frontend  forks, triple trees, handlebars, grips, levers, cables, mirrors, headlamp, gauges, signals
    harley.rider     Roblox-style blocky character in black riding gear, seated on the bike

Every part module exposes:
    build(k, P, S, paint=..., accent=..., stripe=..., rider=..., touring=..., detail=2, **kw)
with P = harley.palette, S = harley.spec, k = proplib.Kit.
Called from proplib._harley; geometry is merged per (material, role) at the end.
"""
import importlib

PARTS = ("frame", "wheels", "engine", "body", "frontend", "rider")


def build(k, paint=None, accent=None, stripe=None, rider=False, touring=False, detail=2, parts=None):
    P = importlib.import_module("harley.palette")
    S = importlib.import_module("harley.spec")
    opts = dict(
        paint=paint or P.BODY,
        accent=accent or P.ACCENT,
        stripe=stripe or P.STRIPE,
        rider=rider,
        touring=touring,
        detail=detail,
    )
    for name in (PARTS if parts is None else parts):
        if name == "rider" and not rider:
            continue
        mod = importlib.import_module("harley." + name)
        mod.build(k, P, S, **opts)
    k.merge_by_material()


def stats(k):
    """(objects, triangles) under k.root, for QA self-checks."""
    obs = [o for o in k.root.children if o.type == "MESH" and o.data]
    tris = 0
    for o in obs:
        o.data.calc_loop_triangles()
        tris += len(o.data.loop_triangles)
    return len(obs), tris
