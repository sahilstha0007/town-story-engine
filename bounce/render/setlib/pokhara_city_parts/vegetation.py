"""Vegetation: planters, facade planter boxes, grass fields, trees, shrubs and wildflowers."""
from sets import Batch, mat
import pokhara_props


def build(k):
    PM, stone, slate = k["PM"], k["stone"], k["slate"]
    soil = mat("pct_soil", "#33261b", 0.95, spec=0.1)
    planter_wood = mat("pct_planter_wood", "#5b3d26", 0.78, spec=0.2)
    planter_terra = mat("pct_planter_terra", "#9a5433", 0.82, spec=0.2)
    # brighter foliage for close-up planters/boxes so they read in dusk light
    PMv = dict(
        PM,
        leaf_dark=mat("pct_leaf_deep", "#245c38", 0.82, spec=0.2),
        leaf_mid=mat("pct_leaf_lush", "#2f7a42", 0.80, spec=0.2),
        leaf_sun=mat("pct_leaf_lime", "#4f9a4a", 0.76, spec=0.22),
    )

    # low planters on the camera side (front-lane dressing, never blocks centre)
    Bq = Batch("pct_planters")
    for px in (-16, 17):
        Bq.box((px, 10, 0.4), (4.5, 1.2, 0.8), stone)
        Bq.box((px, 10, 1.05), (4.3, 1.0, 0.5), slate)
        Bq.box((px, 10, 1.34), (4.1, 0.86, 0.08), soil)
    # facade planter boxes on the plinth under shop-side windows / shop pier
    for fx in (-11.55, -14.35, -5.2):
        Bq.box((fx, -11.02, 0.43), (1.36, 0.42, 0.46), planter_wood)
        Bq.box((fx, -11.02, 0.665), (1.44, 0.50, 0.06), planter_terra)
        Bq.box((fx, -11.02, 0.672), (1.24, 0.34, 0.05), soil)
    Bq.build()

    # vegetation: pokhara_props grass fields / trees / shrubs / wildflowers replace cone tufts
    Bv = Batch("pct_veg")
    pokhara_props.grass_field(
        Bv, PM, (-34.0, -22.5, 34.0, -15.4), density=0.10, min_dist=0.85, seed=41,
        keep_clear_fn=lambda x, y: any(abs(x - gx) < 3.7 for gx in (-31, -16, -1, 15, 30)))
    pokhara_props.grass_field(
        Bv, PM, (-34.0, 15.2, 34.0, 17.2), density=0.16, min_dist=0.75, seed=42,
        keep_clear_fn=lambda x, y: any(abs(x - hx) < 3.4 and y > 17.5 for hx in (-39, -24.5, -16, 16.5, 25, 39)))
    for kk, (tx, ty, sc, br) in enumerate([(-34.0, -20.0, 1.05, True), (-18.0, -20.5, 0.95, True),
                                           (5.0, -20.8, 1.0, False), (23.0, -20.0, 1.05, True),
                                           (35.0, -19.5, 0.95, True), (-30.0, 17.8, 0.85, True),
                                           (33.0, 18.0, 0.9, True)]):
        if br:
            pokhara_props.broadleaf_tree(Bv, PM, tx, ty, 0.0, scale=sc, seed=500 + kk)
        else:
            pokhara_props.pine_tree(Bv, PM, tx, ty, 0.0, scale=sc, seed=520 + kk)
    # small street trees tucked into bay seams, canopies leaning outward off the signs
    for tx, ty, tz, sc, seed in [(-19.3, -9.5, 0.0, 0.64, 11437), (5.6, -9.1, 0.0, 0.64, 17065),
                                 (-15.25, 10.0, 1.34, 0.70, 526)]:
        pokhara_props.broadleaf_tree(Bv, PM, tx, ty, tz, scale=sc, seed=seed)
    # planter shrubs rooted on the soil top (4-clump seeds keep tris lean)
    for kk, (sx_, sy_, sz_, sc, seed) in enumerate([(-17.0, 10.0, 1.34, 0.72, 8), (-14.9, 10.05, 1.34, 0.68, 14),
                                                    (16.0, 10.0, 1.34, 0.72, 15), (18.1, 10.05, 1.34, 0.68, 18),
                                                    (-29.0, 13.8, 0.0, 0.9, 544), (30.5, 14.2, 0.0, 0.85, 545),
                                                    (-11.55, -11.02, 0.68, 0.52, 21), (-14.35, -11.02, 0.68, 0.56, 22),
                                                    (-5.2, -11.02, 0.68, 0.5, 28)]):
        pokhara_props.shrub(Bv, PMv, sx_, sy_, sz_, scale=sc, seed=seed)
    for kk, (wx_, wy_, wz_, wr, wc) in enumerate([(-12.5, 15.8, 0.0, 1.0, 8), (-4.5, 16.0, 0.0, 1.0, 8),
                                                  (6.5, 15.9, 0.0, 1.0, 8), (13.0, 16.2, 0.0, 1.0, 8),
                                                  (24.5, 15.8, 0.0, 1.0, 8), (-24.0, 16.0, 0.0, 1.0, 8),
                                                  (-16.0, 10.0, 1.36, 1.25, 4), (17.0, 10.0, 1.36, 1.25, 4),
                                                  (-11.55, -11.02, 0.7, 0.42, 3), (-14.35, -11.02, 0.7, 0.42, 3),
                                                  (-5.2, -11.02, 0.7, 0.42, 3)]):
        pokhara_props.wildflower_patch(Bv, PMv, wx_, wy_, wz_, radius=wr, count=wc,
                                       seed=(560 + kk) if kk < 6 else (630 + kk - 6))
    Bv.build()
