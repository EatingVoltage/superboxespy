"""SpiceRack (.grill/spice-rack.md). Run: .venv/Scripts/python -m unittest tests.test_spicerack -v
The checks every type gets (renders, packs, assembles without clashes or loose parts, dimensions) are in test_core."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))

import numpy as np                                   # noqa: E402
from shapely.geometry import Point, Polygon, box     # noqa: E402

from superboxes import api, assembly, capture, catalog, spicerack  # noqa: E402

T = 3.7
FRONT = -2 * T          # the side walls' and dividers' front: as far in front of the lip's inside as below the floor
MAT = {"key": "poplar3.6", "thickness": T, "burn": 0.1}


def params(**over):
    p = {q["name"]: q["default"] for g in catalog.schema("SpiceRack") for q in g["params"]}
    p.update(over)
    return p


def build(**over):
    parts, info = capture.render("SpiceRack", params(**over), T, 0.1)
    return parts, assembly.assemble("SpiceRack", parts, T, attrs=info["attrs"])


def local(pl, world):
    M = np.asarray(pl["m"], float).reshape(3, 4)
    return np.linalg.inv(M[:, :3]) @ (np.asarray(world, float) - M[:, 3])


class SpiceRack(unittest.TestCase):
    def test_every_cord_runs_through_a_hole_in_every_wall(self):
        for over, n_cords, n_walls in (({}, 2, 7), ({"slots": "40:60:80", "cords": "30:55:90", "cord": 2}, 3, 4),
                                       ({"slots": "57"}, 2, 2)):
            parts, asm = build(**over)
            cords = [e for e in asm["extras"] if abs(e["b"][0] - e["a"][0]) > 50]   # not the knots
            self.assertEqual(len(cords), n_cords)
            walls = [(p, pl) for p, pl in zip(parts, asm["parts"]) if "side" in p.name or "divider" in p.name]
            self.assertEqual(len(walls), n_walls)
            for e in cords:
                a, b = np.array(e["a"]), np.array(e["b"])
                for p, pl in walls:
                    with self.subTest(over=over, part=p.name, cord=e["a"][2]):
                        la, lb = local(pl, a), local(pl, b)
                        s = (T / 2 - la[2]) / (lb[2] - la[2])        # where the cord crosses the wall's middle
                        u, v = (la + s * (lb - la))[:2]
                        self.assertFalse(p.shape.contains(Point(u, v)))
                        self.assertGreaterEqual(p.shape.distance(Point(u, v)), e["r"])

    def test_sizes_and_a_flat_back(self):
        parts, asm = build(slots="50:60", y=45, lip=18, back=100, overhang=0)   # no nose in front of the front
        lo, hi = asm["outside"]["lo"], asm["outside"]["hi"]
        self.assertAlmostEqual(hi[0] - lo[0], 50 + 60 + 3 * T, places=2)
        self.assertAlmostEqual(lo[1], FRONT, places=2)              # the side walls, a wall's width in front of the lip
        self.assertAlmostEqual(lo[2], FRONT, places=2)              # ... and below the floor
        self.assertAlmostEqual(hi[1], 45 + T, places=2)             # the back's outside: nothing behind it
        self.assertAlmostEqual(hi[2], 100, places=2)
        back = next(pl for p, pl in zip(parts, asm["parts"]) if p.name == "back")
        n = np.asarray(back["m"], float).reshape(3, 4)[:, 2]
        self.assertTrue(np.allclose(n, [0, 1, 0]))                  # engraved side out, at the wall
        self.assertEqual(asm["inside"]["front"], 18)
        self.assertEqual(asm["inside"]["back"], 100)
        self.assertEqual(sorted(tuple(c["size"]) for c in asm["inside"]["cells"]), [(50, 45), (60, 45)])

    def test_nothing_is_mirrored(self):
        _parts, asm = build(slots="40:60:80")
        for pl in asm["parts"]:
            self.assertGreater(np.linalg.det(np.asarray(pl["m"], float).reshape(3, 4)[:, :3]), 0)
            self.assertFalse(pl.get("mirrored"))

    def world_outline(self, parts, asm, name):
        p = next(q for q in parts if q.name == name)
        M = np.asarray(asm["parts"][p.index]["m"], float).reshape(3, 4)
        pts = np.asarray(p.shape.exterior.coords)
        return np.column_stack([pts, np.full(len(pts), T / 2), np.ones(len(pts))]) @ M.T

    def test_the_nose_rolls_over_the_front_top(self):
        parts, asm = build(cords="40:75", lip=20, nose=10, overhang=3)
        hf = spicerack.front_height([40, 75], 3.0, 20)
        self.assertEqual(hf, 75 + spicerack.CORD_MARGIN)
        self.assertEqual(spicerack.front_height(spicerack.argparseSections(params()["cords"]), 3.0, 20), 68)
        world = self.world_outline(parts, asm, "right side")
        nose = world[world[:, 1] < 10 - T + 0.5]                    # in front of the nose's top
        self.assertAlmostEqual(nose[:, 2].max(), hf, delta=0.3)
        self.assertAlmostEqual(world[:, 2].max(), 120, delta=0.3)   # the back's full height at the back
        self.assertAlmostEqual(world[:, 1].min(), FRONT - 3, delta=0.1)  # 3 mm proud of the front below it
        self.assertAlmostEqual(asm["outside"]["lo"][1], FRONT - 3, delta=0.1)
        side = Polygon(world[:, 1:3])                               # under the nose: straight down to the chamfer
        for z in np.linspace(FRONT + 3.5 + 0.5, hf - 10 - 0.5, 12):
            self.assertTrue(side.contains(Point(FRONT + 0.1, z)), z)
            self.assertFalse(side.contains(Point(FRONT - 0.1, z)), z)
        self.assertAlmostEqual(world[:, 2].min(), FRONT, delta=0.1)  # down to the bottom line, with the lip

    def test_the_bottom_front_corner_is_chamfered(self):
        def side(**over):
            parts, asm = build(**over)
            return Polygon(self.world_outline(parts, asm, "left side")[:, 1:3])
        corner = Point(FRONT + 1, FRONT + 1)
        self.assertFalse(side().contains(corner))                  # 3.5 mm by default
        self.assertTrue(side(chamfer=0).contains(corner))
        # seen from the side, the lip's end (and its fingers) stay behind the side walls
        lip = box(-T, FRONT, 0, params()["lip"]).buffer(-0.05)
        self.assertTrue(side().contains(lip))
        with self.assertRaises(ValueError):                         # into the lip's and the floor's joints
            capture.render("SpiceRack", params(chamfer=10), T, 0.1)

    def test_the_cords_lie_over_the_lip(self):
        for cord in (3, 4, 6):
            parts, asm = build(cord=cord)
            cords = [e for e in asm["extras"] if abs(e["b"][0] - e["a"][0]) > 50]
            for e in cords:
                self.assertAlmostEqual(e["a"][1] + e["r"], 0, places=2)    # its back on the jars' front
                self.assertGreater(e["a"][2] - e["r"], params()["lip"])     # above the lip
            side = next(p for p in parts if p.name == "right side")
            pl = asm["parts"][side.index]
            u, v = local(pl, cords[0]["a"])[:2]
            hole = next(r for r in side.shape.interiors if Polygon(r).contains(Point(u, v)))
            self.assertGreaterEqual(Polygon(side.shape.exterior).exterior.distance(Polygon(hole)),
                                    spicerack.HOLE_WEB - 0.15)                 # its wood to the front, burn off
        with self.assertRaises(ValueError):                         # too close to the lip for its wood
            capture.render("SpiceRack", params(cords="22:60"), T, 0.1)

    def test_the_noses_line_up(self):
        # the side walls and every divider have one profile, seen from the side
        parts, asm = build(front_angle=20, back_angle=50, fullness=0.6, overhang=5, nose=12)
        clip = box(-30, 36, 57 - 1, 300)                           # above the dividers' S (the lowest cord's
                                                                    # wood: 40 - 4.75), in front of the back's joint
        side = lambda name: Polygon(self.world_outline(parts, asm, name)[:, 1:3]).intersection(clip)
        right = side("right side")
        for other in ("left side", "divider 1", "divider 3"):
            self.assertLess(right.symmetric_difference(side(other)).area, 1.0, other)

    def test_the_dividers_s_onto_the_lip(self):
        for over in ({}, {"lip": 26.5, "cord": 4}, {"cords": "30:55:90", "cord": 2}):
            parts, asm = build(**over)
            p = params(**over)
            lip, low = p["lip"], min(spicerack.argparseSections(p["cords"]))
            top = low - spicerack.cord_hole(p["cord"]) / 2 - spicerack.HOLE_WEB
            w = self.world_outline(parts, asm, "divider 1")[:, 1:3]
            front = w[:, 0].min()
            # the old square corner over the lip's top is gone: the S leaves the front at the lowest cord's wood
            div = Polygon(w)
            self.assertFalse(div.contains(Point(front + 0.5, lip + 0.5)), over)
            self.assertTrue(div.contains(Point(front + 0.3, top + 0.5)), over)
            mid = (top + lip) / 2                                   # halfway down, halfway to the lip's face
            self.assertTrue(div.contains(Point((front - T) / 2 + 0.5, mid)), over)
            self.assertFalse(div.contains(Point((front - T) / 2 - 0.5, mid)), over)
            # smooth: no turn sharper than a few degrees between the front line and the lip's inside
            ring = np.roll(w[:-1], -int(np.argmax(w[:-1, 1])), axis=0)   # from its top, so the S isn't cut in two
            seg = [(a, b) for a, b in ring if lip + 0.3 < b < top + 2 and a < -T - 0.05]
            heading = [np.degrees(np.arctan2(b1 - b0, a1 - a0)) for (a0, b0), (a1, b1) in zip(seg, seg[1:])
                       if np.hypot(a1 - a0, b1 - b0) > 1e-3]
            turns = [abs((h1 - h0 + 180) % 360 - 180) for h0, h1 in zip(heading, heading[1:])]
            self.assertLess(max(turns), 12, over)
            # it ends flush with the lip's front face, heading down, and the divider sits on the lip's top
            self.assertFalse(div.contains(Point(-T - 0.2, lip + 0.3)), over)
            self.assertTrue(div.contains(Point(-T + 0.2, lip + 0.3)), over)
            self.assertTrue(div.contains(Point(-0.3, lip + 0.3)), over)

    def test_a_curve_over_a_cord_is_refused(self):
        with self.assertRaises(ValueError):          # a big nose leaving straight up curls back over the top cord
            capture.render("SpiceRack", params(cords="40:60", nose=30, front_angle=90), T, 0.1)

    def test_a_big_nose_or_a_thick_cord_widens_the_side_walls(self):
        def front(**over):
            parts, asm = build(**over)
            return self.world_outline(parts, asm, "right side")[:, 1].min()
        self.assertAlmostEqual(front(), FRONT, delta=0.1)
        self.assertLess(front(cord=4), FRONT - 0.2)                 # the nose keeps its wood round the top hole
        self.assertLess(front(nose=20), front(cord=4) - 3)
        with self.assertRaises(ValueError):
            capture.render("SpiceRack", params(nose=60), T, 0.1)

    def test_two_screw_holes_or_none(self):
        def round_holes(parts):
            back = next(p for p in parts if p.name == "back")
            return [r for r in back.shape.interiors if len(r.coords) > 12]   # the finger holes have 5 points
        parts, asm = build(screw=4.5)
        holes = round_holes(parts)
        self.assertEqual(len(holes), 2)
        back = next(p for p in parts if p.name == "back")
        pl = asm["parts"][back.index]
        M = np.asarray(pl["m"], float).reshape(3, 4)
        xs = []
        for r in holes:
            x0, y0, x1, y1 = r.bounds
            self.assertAlmostEqual(x1 - x0, 4.5, delta=0.1)
            xs.append((M @ [(x0 + x1) / 2, (y0 + y1) / 2, 0, 1])[0])
        x = 6 * 57 + 5 * T
        for got, want in zip(sorted(xs), (spicerack.SCREW_FROM_SIDE, x - spicerack.SCREW_FROM_SIDE)):
            self.assertAlmostEqual(got, want, delta=0.05)          # in the outer slots' corners, by the side walls
        parts, _ = build(screw=0)
        self.assertEqual(round_holes(parts), [])

    def test_a_round_jar_clears_the_screw_heads(self):
        # a jar one slot wide minus its play, pushed against the back: how far its side stays off the back across a
        # pan head (Ø8, standing 3 mm out) at the screw's place in the outer slot
        head_r, head_h = 4.0, 3.0
        r = (57.0 - 2) / 2                                          # a Ø55 jar in a 57 mm slot
        centre = r                                                  # worst case: against the side wall and the back
        for u in np.linspace(spicerack.SCREW_FROM_SIDE - head_r, spicerack.SCREW_FROM_SIDE + head_r, 9):
            d = abs(u - centre)
            gap = r - np.sqrt(r * r - d * d)                        # the jar's side off the back, d from its middle
            self.assertGreater(gap, head_h + 1.0, u)

    def test_a_cord_on_the_floor_is_refused(self):
        with self.assertRaises(ValueError):
            capture.render("SpiceRack", params(cords="1:40"), T, 0.1)

    def test_it_builds_through_the_api(self):
        r = api.build({"generator": "SpiceRack", "params": params(), "material": MAT, "options": {}})
        self.assertTrue(r["ok"])
        self.assertEqual(r["assembly"]["kind"], "assembled")
        self.assertEqual(len(r["assembly"]["extras"]), 6)          # two cords, each with a knot at both ends
        self.assertEqual(sorted({e["a"][2] for e in r["assembly"]["extras"]}), [40, 60])
        self.assertFalse(r["warnings"])


if __name__ == "__main__":
    unittest.main()
