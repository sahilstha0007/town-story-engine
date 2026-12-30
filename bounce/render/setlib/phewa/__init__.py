"""phewa: the 12 "core 3D" scene elements (Gerstner waves, buoyancy, Jacobian foam, PBR, cloth,
instancing, depth absorption, raymarched clouds, particles, fractal lightning, Voronoi fracture,
IK) adapted to the Phewa Lake town set (pokhara_town) instead of ships.

Every module is deterministic in t (seconds), EEVEE-friendly, and wired from pokhara_town.build().
Animation hooks go through lifelib.register_tick(fn) (fn(t) called from lifelib.update(t)).
Shared constants live here; waves/weather are pure Python (no bpy) so tests run without Blender.

Integration contract (modules are optional: import/build failures are caught by the caller):
    lake.build(rng, lk)                 # water mesh + depth absorption + foam + lakebed/caustics
    sky.build(rng, lk)                  # clouds + storm mood + lightning flash coupling
    buoyancy.build(rng, lk, boats, diyas, glider)  # boats/diyas on the shared wave field
    cloth.build(rng, lk, flag_objs)     # wind-driven flags/festoons (shape-key cloth)
    vegetation.build(rng, lk)           # instanced lotus/reeds/bushes + Voronoi boulders + IK boatman
    particles.build(rng, lk)            # rain/mist/spray/fireflies/smoke
    lightning.build(rng, lk)            # fractal bolts + strike lights
    pbr.upgrade_materials(lk)           # wet oak/iron/rope/bronze/window PBR polish
"""
import os
import sys

SHORE_Y = -12.0
WATER_Z = 0.02
TEMPLE = (-40.0, -95.0)
LAKE = (-9000.0, -2800.0, 9000.0, -12.0)       # x0, y0, x1, y1 (same as townplan.LAKE)
NEAR_BOX = (-340.0, -150.0, 340.0, 12.0)       # dense Gerstner mesh region (visible from promenade + side bays)

_HERE = os.path.dirname(os.path.abspath(__file__))
_RENDER = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _RENDER not in sys.path:
    sys.path.insert(0, _RENDER)

__all__ = ["SHORE_Y", "WATER_Z", "TEMPLE", "LAKE", "NEAR_BOX"]
