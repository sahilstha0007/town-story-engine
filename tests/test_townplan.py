import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "render"))
import townplan as tp


class TestTownplan(unittest.TestCase):
    def test_lake_is_vast(self):
        x0, y0, x1, y1 = tp.LAKE
        assert (x1 - x0) * (y1 - y0) >= 40000000
        assert x0 <= -8000 and x1 >= 8000 and y0 <= -2400 and y1 == tp.SHORE_Y

    def test_house_plots_full_and_non_overlapping(self):
        plots = tp.house_plots()
        assert len(plots) >= 140
        assert {p["template"] for p in plots} == set(tp.TEMPLATES)
        rect = lambda p: (p["x"] - p["w"] / 2, p["y"] - p["d"] / 2,
                          p["x"] + p["w"] / 2, p["y"] + p["d"] / 2)
        def hit(a, b, pad=0.0):
            return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or
                        a[3] + pad <= b[1] or b[3] + pad <= a[1])
        walk = tp.walkable_rects()
        rs = [rect(p) for p in plots]
        for r in rs:
            assert -190 <= r[0] and r[2] <= 190 and tp.SHORE_Y < r[1] and r[3] <= 140
            assert not any(hit(r, w, 0.6) for w in walk)
        for i in range(len(rs)):
            for j in range(i + 1, len(rs)):
                assert not hit(rs[i], rs[j]), (plots[i], plots[j])

    def test_walk_route_is_clear_and_walkable(self):
        route = tp.walk_route()
        assert route[-1][0] >= 60 and route[-1][0] == 86
        walk = tp.walkable_rects()
        rects = [(p["x"] - p["w"] / 2, p["y"] - p["d"] / 2,
                  p["x"] + p["w"] / 2, p["y"] + p["d"] / 2) for p in tp.house_plots()]
        def at(t):
            for a, b in zip(route, route[1:]):
                if a[0] <= t <= b[0]:
                    u = (t - a[0]) / (b[0] - a[0])
                    return tuple(a[k] + (b[k] - a[k]) * u for k in range(1, 7))
            return route[-1][1:]
        prev = None
        t = 0.0
        while t <= route[-1][0] + 1e-9:
            ex, ey, ez, lx, ly, lz = at(t)
            assert abs(ez - 3.6) < 1e-6
            assert any(w[0] <= ex <= w[2] and w[1] <= ey <= w[3] for w in walk), (t, ex, ey)
            for r in rects:
                inside_x = r[0] - 0.8 < ex < r[2] + 0.8
                inside_y = r[1] - 0.8 < ey < r[3] + 0.8
                assert not (inside_x and inside_y), (t, ex, ey, r)
            if prev is not None:
                assert math.hypot(ex - prev[0], ey - prev[1]) / 0.25 <= 5.5 + 1e-6
            prev = (ex, ey)
            t += 0.25
        assert at(0)[4] < tp.SHORE_Y  # opens looking at the lake (look-y)

    def test_deterministic_and_hills(self):
        assert tp.house_plots() == tp.house_plots()
        assert tp.hill_plots() == tp.hill_plots()
        assert len(tp.hill_plots()) == 220

    def test_bazaar_orientation_lane_tags_and_hill_z(self):
        plots = tp.house_plots()
        south_bz = [p for p in plots if p["y"] == 54.0]
        north_bz = [p for p in plots if p["y"] == 76.0]
        assert south_bz and all(p["face"] == 1 and p["yaw"] == 180.0 for p in south_bz)
        assert north_bz and all(p["face"] == -1 and p["yaw"] == 0.0 for p in north_bz)
        assert any(p["side_open"] in ("w", "e", "ew") for p in plots)
        assert tp.hill_z(0.0, tp.HILL_Y0) == 0.0
        assert tp.hill_z(40.0, 50.0) == 0.0
        assert tp.hill_z(0.0, tp.HILL_Y1) > 20.0
        assert tp.hill_z(-35.0, 190.0) == tp.hill_z(-35.0, 190.0)

    def test_hill_path_points(self):
        pts = tp.hill_path_points()
        assert isinstance(pts, tuple) and len(pts) >= 6
        assert all(isinstance(p, tuple) and len(p) == 2 for p in pts)
        assert all(math.isfinite(x) and math.isfinite(y) for x, y in pts)
        assert pts == tp.hill_path_points()
        assert pts[0] == (55.0, tp.LANE_Y1)
        # strictly continues north of the lane mouth
        assert all(pts[i + 1][1] > pts[i][1] for i in range(len(pts) - 1))
        assert all(y > tp.LANE_Y1 for _, y in pts[1:])
        assert 200.0 < pts[-1][1] <= tp.HILL_Y1

        houses = [tp._plot_rect(p) for p in tp.house_plots()]
        houses += [(p["x"] - 3.0, p["y"] - 2.5, p["x"] + 3.0, p["y"] + 2.5)
                   for p in tp.hill_plots()]
        lanes = tp._lane_rects()
        start_lane = next(l for l in lanes if l[0] <= 55.0 <= l[2])
        assert abs((start_lane[0] + start_lane[2]) / 2.0 - 55.0) < 1e-9
        hw = tp.HILL_PATH_WIDTH / 2.0
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / 0.25)))
            for i in range(n + 1):
                u = i / n
                x, y = ax + (bx - ax) * u, ay + (by - ay) * u
                corridor = (x - hw, y - hw, x + hw, y + hw)
                assert not any(tp._hit(corridor, r, 0.5) for r in houses), (x, y)
                assert not any(tp._hit(corridor, l, 0.5)
                               for l in lanes if l != start_lane), (x, y)
                if y > tp.LANE_Y1 + hw + 0.5:
                    assert not any(tp._hit(corridor, l, 0.5) for l in lanes), (x, y)

    def test_chautari_spots(self):
        spots = tp.chautari_spots()
        assert isinstance(spots, tuple) and len(spots) == 3
        assert spots == ((-42.0, 47.4, 4.6, 101), (67.0, 82.6, 4.6, 102),
                         (42.0, 104.6, 4.6, 103))
        walk = tp.walkable_rects()
        houses = [tp._plot_rect(p) for p in tp.house_plots()]
        for cx, cy, sz, seed in spots:
            assert all(math.isfinite(v) for v in (cx, cy, sz))
            assert isinstance(seed, int) and sz > 0
            rect = (cx - sz / 2.0, cy - sz / 2.0, cx + sz / 2.0, cy + sz / 2.0)
            assert not tp._hit(rect, tp.LAKE)
            assert not any(tp._hit(rect, w, 0.5) for w in walk)
            assert not any(tp._hit(rect, h, 0.5) for h in houses)

    def test_bazaar_arch_xs(self):
        xs = tp.bazaar_arch_xs()
        assert isinstance(xs, tuple) and xs == (-55.0, 55.0)
        assert all(math.isfinite(x) for x in xs)
        assert tuple(lx for lx in tp.LANES if lx in xs) == xs
        for x in xs:
            lane = next(l for l in tp._lane_rects() if l[0] <= x <= l[2])
            assert abs((lane[0] + lane[2]) / 2.0 - x) < 1e-9
        arch_y = (tp.BAZAAR[1] + tp.BAZAAR[3]) / 2.0
        assert arch_y == 65.0 and tp.BAZAAR[1] < arch_y < tp.BAZAAR[3]

    def test_bazaar_arch_placements(self):
        places = tp.bazaar_arch_placements()
        assert isinstance(places, tuple) and len(places) == 2
        assert all(len(p) == 3 and all(math.isfinite(v) for v in p) for p in places)
        (wx, wy, wyaw), (ex, ey, eyaw) = places
        # west arch straddles cross-lane x=-55 (span across X, passage along the lane Y)
        assert wx == -55.0 and wyaw == 0.0 and tp.LANE_Y0 < wy < tp.BAZAAR[1]
        # east arch spans the bazaar street at x=55 as before
        assert (ex, ey, eyaw) == (55.0, 65.0, 90.0)

    def test_harley_spots(self):
        spots = tp.harley_spots()
        # only one Harley in Pokhara: Sahil's bike at the lakeside pullout bay
        assert spots == (("harley", -72.0, 4.7, -88.0),)
        for name, x, y, yaw in spots:
            assert isinstance(name, str) and name.startswith("harley")
            assert all(math.isfinite(v) for v in (x, y, yaw))
            assert -180.0 <= x <= 180.0 and tp.SHORE_Y < y < tp.HILL_Y0
            assert not tp._hit((x, y, x, y), tp.LAKE)
        assert len({(x, y) for _, x, y, _ in spots}) == len(spots)
        for i in range(len(spots)):
            for j in range(i + 1, len(spots)):
                assert math.hypot(spots[i][1] - spots[j][1],
                                  spots[i][2] - spots[j][2]) >= 4.5

        def seg_dist(px, py, ax, ay, bx, by):
            dx, dy = bx - ax, by - ay
            l2 = dx * dx + dy * dy
            if l2 <= 1e-18:
                return math.hypot(px - ax, py - ay)
            u = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
            return math.hypot(px - (ax + u * dx), py - (ay + u * dy))

        def footprint(x, y, yaw, hl=2.45, hw=0.8):
            r = math.radians(yaw)
            fx, fy = -math.sin(r), math.cos(r)
            wx, wy = math.cos(r), math.sin(r)
            return [(x + u * hl * fx + v * hw * wx, y + u * hl * fy + v * hw * wy)
                    for u in (-1.0, -0.5, 0.0, 0.5, 1.0)
                    for v in (-1.0, -0.5, 0.0, 0.5, 1.0)]

        houses = [tp._plot_rect(p) for p in tp.house_plots()]
        houses += [(p["x"] - 3.0, p["y"] - 2.5, p["x"] + 3.0, p["y"] + 2.5)
                   for p in tp.hill_plots()]
        lanes = tp._lane_rects()
        walk = [(a[1], a[2], b[1], b[2]) for a, b in zip(tp.WALK, tp.WALK[1:])]

        # Existing street furniture coordinates from pokhara_town.py.
        furniture = []
        for bx in (-125.0, -90.0, -60.0, -34.0, 34.0, 60.0, 90.0, 125.0):
            furniture.append(("bench", (bx - 1.9, -7.3, bx + 1.9, -6.5)))
        lamp_pos = [((x, -7.3), 1) for x in (-135, -100, -40, 40, 100, 135)]
        lamp_pos += [((x, 4.4), -1) for x in (-130, -60, 0, 30, 85, 130)]
        lamp_pos += [((x, 69.6), -1) for x in (-140, -100, -70, -35, 0, 35, 70, 100, 140)]
        lamp_pos += [((x, 60.4), 1) for x in (-118, -42, 18, 82, 128)]
        for (lx, ly), _ in lamp_pos:
            furniture.append(("lamp", (lx - 0.15, ly - 0.15, lx + 0.15, ly + 0.15)))
        for sx, sy in ((-150, 63.6), (-100, 66.4), (-70, 64.0),
                       (26, 63.1), (95, 66.4), (145, 63.6)):
            furniture.append(("stall", (sx - 2.05, sy - 1.125, sx + 2.05, sy + 1.125)))
        for px in (-155.0, -118.0, -76.0, -32.0, 14.0, 50.0, 92.0, 134.0, 168.0):
            furniture.append(("pole", (px - 0.1, 69.7, px + 0.1, 69.9)))
        for cx, cy, sz, _ in tp.chautari_spots():
            furniture.append(("chautari", (cx - sz / 2.0, cy - sz / 2.0,
                                           cx + sz / 2.0, cy + sz / 2.0)))
        shrubs = ((-45.2, 45.1), (-38.8, 49.7), (63.8, 80.3), (70.2, 84.9),
                  (38.8, 102.3), (45.2, 106.9), (-50.0, 39.2), (-60.2, 44.2),
                  (49.5, 89.2), (60.6, 95.8), (49.5, 111.4), (28.5, 124.8),
                  (-34.2, 6.2), (33.8, 6.2))
        flowers = ((-45.1, 49.6), (-38.9, 45.2), (63.9, 84.8), (70.1, 80.4),
                   (38.9, 106.8), (45.1, 102.4), (-50.1, 43.9), (49.6, 108.0),
                   (-31.5, 5.5), (28.5, 5.5), (-61.5, 48.2), (59.8, 81.2),
                   (-8.5, 5.6), (31.5, 5.6))

        for name, x, y, yaw in spots:
            fp = footprint(x, y, yaw)
            # clear of the WALK camera path (center corridor + footprint)
            wd = min(seg_dist(x, y, a, b, c, d) for a, b, c, d in walk)
            assert wd > 2.5, (name, wd)
            for px, py in fp:
                assert min(seg_dist(px, py, a, b, c, d)
                           for a, b, c, d in walk) > 0.25, name
            # footprint clear of houses with 0.5 m margin, and lanes/street furniture
            for px, py in fp:
                p = (px, py, px, py)
                assert not any(tp._hit(p, r, 0.5) for r in houses), name
                assert not any(tp._hit(p, l, 0.5) for l in lanes), name
                assert not any(r[0] <= px <= r[2] and r[1] <= py <= r[3]
                               for _, r in furniture), name
            for kind, r in furniture:
                cx, cy = (r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0
                assert math.hypot(x - cx, y - cy) >= 1.5, (name, kind)
            for sx, sy in shrubs + flowers:
                assert math.hypot(x - sx, y - sy) >= 1.5, (name, sx, sy)


if __name__ == "__main__":
    unittest.main()
