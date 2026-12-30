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
        assert (x1 - x0) * (y1 - y0) >= 300000
        assert x0 <= -300 and x1 >= 300 and y0 <= -480 and y1 == tp.SHORE_Y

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


if __name__ == "__main__":
    unittest.main()
