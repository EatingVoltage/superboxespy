"""SpiceRack (.grill/spice-rack.md). Run: .venv/Scripts/python -m unittest tests.test_spicerack -v
The checks every type gets (renders, packs, assembles without clashes or loose parts, dimensions) are in test_core."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))

import numpy as np                                   # noqa: E402
from shapely.geometry import Point                   # noqa: E402

from superboxes import api, assembly, capture, catalog, spicerack  # noqa: E402

T = 3.7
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
        parts, asm = build(slots="50:60", y=45, lip=18, back=100)
        lo, hi = asm["outside"]["lo"], asm["outside"]["hi"]
        self.assertAlmostEqual(hi[0] - lo[0], 50 + 60 + 3 * T, places=2)
        self.assertAlmostEqual(lo[1], -T, places=2)                 # the lip's outside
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

    def test_the_front_stands_above_the_top_cord(self):
        parts, asm = build(cords="40:75", lip=20)
        hf = spicerack.front_height([40, 75], 3.0, 20)
        self.assertEqual(hf, 75 + spicerack.CORD_MARGIN)
        self.assertEqual(spicerack.front_height(spicerack.argparseSections(params()["cords"]), 3.0, 20), 68)
        right = next(p for p in parts if p.name == "right side")
        pl = asm["parts"][right.index]
        M = np.asarray(pl["m"], float).reshape(3, 4)
        pts = np.asarray(right.shape.exterior.coords)
        world = np.column_stack([pts, np.zeros(len(pts)), np.ones(len(pts))]) @ M.T
        front = world[world[:, 1] < 1.0]                            # the edge above the lip, at the front
        self.assertAlmostEqual(front[:, 2].max(), hf, delta=0.3)
        self.assertAlmostEqual(world[:, 2].max(), 120, delta=0.3)   # the back's full height at the back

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
