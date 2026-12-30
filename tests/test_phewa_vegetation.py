"""Pure-python tests for phewa.vegetation (Voronoi fracture, 2-bone IK / rowing, placement)."""
import math
import os
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETLIB = os.path.join(ROOT, "bounce", "render", "setlib")
if SETLIB not in sys.path:
    sys.path.insert(0, SETLIB)

from phewa import lake, vegetation as veg  # noqa: E402


def _edges(cell):
    e = Counter()
    for idx, _outer in cell["faces"]:
        for k in range(len(idx)):
            a, b = idx[k], idx[(k + 1) % len(idx)]
            e[tuple(sorted((a, b)))] += 1
    return e


class TestFracture(unittest.TestCase):
    def test_deterministic_and_cell_count(self):
        a = veg.fracture_block(7, (2.2, 1.6, 1.3), 14)
        b = veg.fracture_block(7, (2.2, 1.6, 1.3), 14)
        self.assertEqual(a, b)
        self.assertEqual(len(a["cells"]), 14)
        for n in (8, 12, 30):
            blk = veg.fracture_block(3, (2.4, 1.8, 1.4), n)
            self.assertEqual(len(blk["cells"]), n)

    def test_cells_closed_manifold_and_convex(self):
        blk = veg.fracture_block(7, (2.2, 1.6, 1.3), 14)
        for cell in blk["cells"]:
            e = _edges(cell)
            self.assertTrue(e)
            self.assertEqual(set(e.values()), {2})          # every edge shared by exactly 2 faces
            v, f = len(cell["verts"]), len(cell["faces"])
            self.assertEqual(v - sum(e.values()) // 2 + f, 2)   # sphere topology
            for n, d in cell["planes"]:
                for p in cell["verts"]:
                    self.assertLessEqual(veg._vdot(n, p), d + 1e-5)
            # outward face orientation: positive signed volume
            self.assertGreater(cell["volume"], 0.0)

    def test_volume_fill_and_non_overlap(self):
        blk = veg.fracture_block(7, (2.2, 1.6, 1.3), 14)
        total = sum(c["volume"] for c in blk["cells"])
        self.assertAlmostEqual(total, blk["base_volume"], delta=1e-4 * blk["base_volume"])
        cells = blk["cells"]
        # every bisector of cell i separates cell i from cell j
        for i, ci in enumerate(cells):
            bis = ci["planes"][14:]
            self.assertEqual(len(bis), len(cells) - 1)
            for (n, d), cj in zip(bis, [c for k, c in enumerate(cells) if k != i]):
                for p in cj["verts"]:
                    self.assertGreaterEqual(veg._vdot(n, p), d - 1e-5)

    def test_outer_and_fresh_faces(self):
        blk = veg.fracture_block(7, (2.2, 1.6, 1.3), 12)
        for cell in blk["cells"]:
            self.assertTrue(any(outer for _i, outer in cell["faces"]))
            self.assertTrue(any(not outer for _i, outer in cell["faces"]))
        # base polytope has 14 outer faces (6 box + 8 corner cuts)
        # boundary faces counted across cells equal fragments of those 14 faces
        outer_total = sum(sum(1 for _i, o in c["faces"] if o) for c in blk["cells"])
        self.assertGreaterEqual(outer_total, 14)

    def test_boulder_specs_and_budget(self):
        specs = veg.boulder_specs()
        self.assertTrue(8 <= len(specs) <= 14)
        tris = 0
        big = []
        for sp in specs:
            sx, sy, sz = sp["size"]
            bottom = sp["z"] - sz * 0.5
            self.assertGreaterEqual(bottom, -0.5)
            if sx > 5.0:
                big.append((sp["x"], sp["y"]))
            blk = veg.fracture_block(sp["seed"], sp["size"], sp["n_sites"])
            self.assertTrue(8 <= len(blk["cells"]) <= 30)
            tris += sum(len(idx) - 2 for c in blk["cells"] for idx, _o in c["faces"])
            if abs(sp["y"] + 95.0) < 30.0 and abs(sp["x"] + 40.0) < 30.0:
                self.assertGreater(math.hypot(sp["x"] + 40.0, sp["y"] + 95.0), 16.0)
        self.assertLess(tris, 30000)
        self.assertTrue(any(x < -300.0 and y < -45.0 for x, y in big))
        self.assertTrue(any(x > 300.0 and y < -40.0 for x, y in big))


class TestRowingIK(unittest.TestCase):
    def test_reachable_exact_and_lengths(self):
        root = (0.0, 0.0, 0.5)
        for target in ((0.3, 0.2, 0.4), (-0.2, 0.35, 0.55), (0.05, -0.3, 0.3), (0.4, 0.0, 0.5)):
            l1, l2 = 0.36, 0.38
            el, hand = veg.solve_two_bone(root, target, l1, l2, (1.0, -0.4, 0.3))
            for k in range(3):
                self.assertAlmostEqual(hand[k], target[k], delta=1e-6)
            self.assertAlmostEqual(veg._vlen(veg._vsub(el, root)), l1, delta=1e-9)
            self.assertAlmostEqual(veg._vlen(veg._vsub(hand, el)), l2, delta=1e-9)

    def test_unreachable_extends_toward_target(self):
        root = (0.0, 0.0, 0.0)
        target = (5.0, 0.0, 0.0)
        l1, l2 = 0.36, 0.38
        el, hand = veg.solve_two_bone(root, target, l1, l2, (0.0, 1.0, 0.0))
        self.assertAlmostEqual(hand[0], l1 + l2, delta=1e-9)
        self.assertAlmostEqual(hand[1], 0.0, delta=1e-9)
        self.assertAlmostEqual(veg._vlen(veg._vsub(el, root)), l1, delta=1e-9)
        self.assertAlmostEqual(veg._vlen(veg._vsub(hand, el)), l2, delta=1e-9)
        # too close: clamped to |l1-l2|, lengths still constant
        el2, hand2 = veg.solve_two_bone(root, (0.01, 0.0, 0.0), l1, l2, (0.0, 1.0, 0.0))
        self.assertAlmostEqual(veg._vlen(veg._vsub(el2, root)), l1, delta=1e-9)
        self.assertAlmostEqual(veg._vlen(veg._vsub(hand2, el2)), l2, delta=1e-9)

    def test_pole_side(self):
        root, target, l1, l2 = (0.0, 0.0, 0.0), (0.6, 0.0, 0.0), 0.36, 0.38
        ax = (1.0, 0.0, 0.0)
        for pole, sign in (((0.0, 1.0, 0.0), 1.0), ((0.0, -1.0, 0.0), -1.0)):
            el, _hand = veg.solve_two_bone(root, target, l1, l2, pole)
            # pole perpendicular is +-y; elbow must sit on that side of the root->target line
            self.assertGreater(sign * el[1], 0.05)
            self.assertAlmostEqual(el[0], (l1 * l1 - l2 * l2 + 0.36) / (2 * 0.6), delta=1e-9)
        # pole along the bone line: deterministic non-collinear fallback
        e1, _h1 = veg.solve_two_bone(root, target, l1, l2, (1.0, 0.0, 0.0))
        e2, _h2 = veg.solve_two_bone(root, target, l1, l2, (1.0, 0.0, 0.0))
        self.assertEqual(e1, e2)
        self.assertGreater(veg._vlen(veg._vsub(e1, (e1[0], 0.0, 0.0))), 0.05)

    def test_rowing_cycle_continuity_and_reach(self):
        self.assertAlmostEqual(veg.row_phase(2.0), 0.25, delta=1e-3)
        prev = None
        for k in range(0, 721):
            t = k * 0.01
            pose = veg.rowing_pose(t)
            for side in ("L", "R"):
                s = pose["sides"][side]
                sh, el, hd = s["shoulder"], s["elbow"], s["hand"]
                self.assertAlmostEqual(veg._vlen(veg._vsub(el, sh)), veg.ARM_L1, delta=1e-6)
                self.assertAlmostEqual(veg._vlen(veg._vsub(hd, el)), veg.ARM_L2, delta=1e-6)
                for i in range(3):
                    self.assertAlmostEqual(hd[i], s["handle"][i], delta=1e-6)
                    self.assertAlmostEqual(veg._vlen(veg._vsub(s["blade_tip"], s["oarlock"])),
                                           veg.OAR_OUT, delta=1e-6)
            if prev is not None:
                # continuity: hands/oars move smoothly across the seam and cycle
                for side in ("L", "R"):
                    d = veg._vlen(veg._vsub(pose["sides"][side]["hand"],
                                            prev["sides"][side]["hand"]))
                    self.assertLess(d, 0.035)
                    dz = abs(pose["sides"][side]["blade_tip"][2] -
                             prev["sides"][side]["blade_tip"][2])
                    self.assertLess(dz, 0.04)
            prev = pose
        # periodic: t and t + ROW_PERIOD match
        a = veg.rowing_pose(1.3)
        b = veg.rowing_pose(1.3 + veg.ROW_PERIOD)
        for side in ("L", "R"):
            for key in ("hand", "elbow", "blade_tip"):
                for i in range(3):
                    self.assertAlmostEqual(a["sides"][side][key][i],
                                           b["sides"][side][key][i], delta=1e-9)

    def test_blades_dip_in_drive_and_lift_in_recovery(self):
        mid_drive = veg.rowing_pose((0.25 - veg.ROW_PHASE) * veg.ROW_PERIOD)
        mid_rec = veg.rowing_pose((0.75 - veg.ROW_PHASE) * veg.ROW_PERIOD)
        for side in ("L", "R"):
            tip_drive = mid_drive["sides"][side]["blade_tip"]
            tip_rec = mid_rec["sides"][side]["blade_tip"]
            self.assertLess(tip_drive[2], 0.0)          # below the boat waterline
            self.assertLess(tip_drive[2], -0.10)
            self.assertGreater(tip_rec[2], 0.6)         # lifted clear of the water
            self.assertGreater(tip_rec[2], tip_drive[2] + 0.6)
        # sweep is symmetric: L/R mirror in x, same y/z
        for t in (0.0, 0.6, 1.2, 1.8):
            p = veg.rowing_pose(t)
            l, r = p["sides"]["L"], p["sides"]["R"]
            self.assertAlmostEqual(l["blade_tip"][0], -r["blade_tip"][0], delta=1e-9)
            self.assertAlmostEqual(l["blade_tip"][1], r["blade_tip"][1], delta=1e-9)

    def test_boat_pose_and_determinism(self):
        for t in (0.0, 2.0, 8.0, 20.0, 44.0, 86.0):
            b = veg.boat_pose(t)
            for k in ("x", "y", "z", "yaw", "pitch", "roll"):
                self.assertTrue(math.isfinite(b[k]))
            self.assertLess(math.hypot(b["x"] + 40.0, b["y"] + 95.0), 40.0)
            self.assertGreater(math.hypot(b["x"] + 40.0, b["y"] + 95.0), 16.5)
            self.assertGreater(b["z"], -0.4)
        self.assertEqual(veg.boat_pose(3.7), veg.boat_pose(3.7))
        self.assertEqual(veg.rowing_pose(2.0), veg.rowing_pose(2.0))


class TestPlacements(unittest.TestCase):
    def _check_keepout(self, x, y, r, skip_ghat=False):
        self.assertFalse(veg._hit_rect(x, y, r, veg.JETTY_KEEPOUT))
        if not skip_ghat:
            self.assertFalse(veg._hit_rect(x, y, r, veg.GHAT_KEEPOUT))
        for mx, my, mr in veg.MOORED:
            self.assertGreater(math.hypot(x - mx, y - my), mr)
        for rx, ry, rr in veg._rock_disks():
            self.assertGreater(math.hypot(x - rx, y - ry), rr)

    def test_lotus(self):
        lot = veg.lotus_placements()
        self.assertEqual(lot, veg.lotus_placements())
        pads, flowers = lot["pads"], lot["flowers"]
        self.assertTrue(200 <= len(pads) <= 600)
        self.assertTrue(60 <= len(flowers) <= 130)
        for p in pads + flowers:
            sn = float(lake.shore_y(p["x"])) - p["y"]
            self.assertTrue(1.6 <= sn <= 30.0)
            self.assertTrue(abs(p["x"]) <= 630.0)
            self.assertGreater(p["z"], 0.0)
            self.assertFalse(veg._hit_rect(p["x"], p["y"], 0.0, veg.JETTY_KEEPOUT))
            self.assertGreater(math.hypot(p["x"] + 40.0, p["y"] + 95.0), 16.0)
            for mx, my, mr in veg.MOORED:
                self.assertGreater(math.hypot(p["x"] - mx, p["y"] - my), mr)
            if abs(p["x"]) < 23.5:
                self.assertLessEqual(p["y"], -20.0)
        # hero foreground patch is populated in front of the opening camera
        hero = [p for p in pads if -20.0 <= p["x"] <= 18.0 and -34.0 <= p["y"] <= -24.0]
        self.assertGreater(len(hero), 20)

    def test_reeds(self):
        reeds = veg.reed_placements()
        self.assertEqual(reeds, veg.reed_placements())
        self.assertTrue(150 <= len(reeds) <= 300)
        for r in reeds:
            sn = float(lake.shore_y(r["x"])) - r["y"]
            self.assertTrue(0.55 <= sn <= 2.15)
            self.assertTrue(abs(r["x"]) <= 640.0)
            self.assertGreaterEqual(r["z"], -0.5)
            self.assertGreaterEqual(abs(r["x"]), 23.5)
            self._check_keepout(r["x"], r["y"], 0.0, skip_ghat=True)
        # side banks carry reeds too, not just the straight town beach
        self.assertTrue(any(abs(r["x"]) > 300.0 for r in reeds))
        # camera corridor along the promenade stays open
        self.assertFalse(any(r["y"] > -12.5 and abs(r["x"]) <= 180.0 for r in reeds))

    def test_ferns_shrubs(self):
        ferns = veg.fern_placements()
        self.assertEqual(ferns, veg.fern_placements())
        self.assertTrue(40 <= len(ferns) <= 80)
        for f in ferns:
            self.assertTrue(-11.45 <= f["y"] <= -10.9)
            self.assertTrue(abs(f["x"]) <= 150.0)
            self.assertGreaterEqual(f["z"], 0.0)
            self.assertGreaterEqual(abs(f["x"]), 22.0)
            self.assertGreaterEqual(abs(f["x"] - veg.JETTY_X), 3.6)
            for wx in veg.WILLOW_X:
                self.assertGreater(math.hypot(f["x"] - wx, f["y"] - veg.WILLOW_Y), 1.3)

    def test_trees(self):
        trees = veg.tree_placements()
        self.assertEqual(trees, veg.tree_placements())
        self.assertTrue(30 <= len(trees) <= 60)
        head = [t for t in trees if t["zone"] == "headland"]
        back = [t for t in trees if t["zone"] == "back"]
        self.assertGreaterEqual(len(head), 20)
        self.assertGreaterEqual(len(back), 12)
        for t in head:
            self.assertTrue(abs(t["x"]) >= 196.0 and abs(t["x"]) <= 640.0)
            sn = t["y"] - float(lake.shore_y(t["x"]))
            self.assertTrue(4.0 <= sn <= 42.0)          # inland of the shaped bank
        for t in back:
            self.assertTrue(-142.0 <= t["x"] <= 142.0)
            self.assertTrue(5.3 <= t["y"] <= 6.8)
            for lx in veg.LANES_X:
                self.assertGreaterEqual(abs(t["x"] - lx), 4.9)
            self.assertLess(t["y"], 7.0)       # clear of the first house row (front edge >= 7.7)
        for t in trees:
            self.assertGreater(t["scale"], 0.5)
            self.assertEqual(t["variant"] in (0, 1), True)
        # no two trees closer than 2.5 m
        for i in range(len(trees)):
            for j in range(i + 1, len(trees)):
                self.assertGreater(math.hypot(trees[i]["x"] - trees[j]["x"],
                                              trees[i]["y"] - trees[j]["y"]), 2.5)


if __name__ == "__main__":
    unittest.main()
