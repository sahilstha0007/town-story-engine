"""pokhara_city set, split into one module per review section (see plan 2026-12-31)."""
import lifelib
from . import materials, ground, sky, facades, silhouette, signage, props, vehicles, vegetation, people, lighting, motion


def build(rng, lk):
    lifelib.clear()
    lit = lk.get("name") in ("dusk", "night")
    k = materials.make_kit(lit)
    k["lit"] = lit
    k["rng"] = rng
    k["lk"] = lk
    k["houses"] = []
    k["sign_slots"] = []
    ground.build(k)
    sky.build(k)
    facades.build(k)
    silhouette.build(k)
    signage.build(k)
    props.build(k)
    vehicles.build(k)
    vegetation.build(k)
    people.build(k)
    lighting.build(k)
    motion.build(k)
