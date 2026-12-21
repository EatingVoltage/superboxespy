"""TypeTray's divider sections (.grill/typetray-sections.md). Run: .venv/Scripts/python -m unittest tests.test_typetray -v
The checks every type gets (renders, packs, assembles without clashes or loose parts, dimensions) are in test_core."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))

import numpy as np                                   # noqa: E402
import shapely                                       # noqa: E402
import shapely.affinity                              # noqa: E402

from superboxes import api, assembly, capture, catalog, typetray  # noqa: E402

T = 3.7
MAT = {"key": "poplar3.6", "thickness": T, "burn": 0.1}


def params(**over):
    p = {q["name"]: q["default"] for g in catalog.schema("TypeTray") for q in g["params"]}
    p.update(over)
    return p


def render(module="superboxes.typetray", **over):
    """TypeTray's parts and info, from this app's generator or (module) boxes.py's own."""
    old = catalog.GENERATORS["TypeTray"]
    catalog.GENERATORS["TypeTray"] = module
    try:
        return capture.render("TypeTray", params(**over), T, 0.1)
    finally:
        catalog.GENERATORS["TypeTray"] = old


def empty_holes(parts, ms):
    """(part name, x, y) of every hole no other placed part's material fills halfway through the wood."""
    out = []
    for i, (p, m) in enumerate(zip(parts, ms)):
        if m is None:
            continue
        M = np.asarray(m, float).reshape(3, 4)
        for poly in (p.shape.geoms if hasattr(p.shape, "geoms") else [p.shape]):
            for ring in poly.interiors:
                c = shapely.Polygon(ring).representative_point()
                w = M @ [c.x, c.y, T / 2, 1]
                filled = False
                for j, (q, n) in enumerate(zip(parts, ms)):
                    if j == i or n is None:
                        continue
                    N = np.asarray(n, float).reshape(3, 4)
                    loc = np.linalg.solve(N[:, :3], w - N[:, 3])
                    if 0 < loc[2] < T and q.shape.contains(shapely.Point(loc[0], loc[1])):
                        filled = True
                        break
                if not filled:
                    out.append((p.name, round(c.x, 1), round(c.y, 1)))
    return out


class Sections(unittest.TestCase):
    def test_nothing_out_cuts_what_boxes_py_cuts(self):
        # the floor and the side walls are drawn mirrored (engraved side out): the same part turned over
        turned = {"bottom", "left side", "right side"}
        for over in ({}, {"sx": "30:50:40", "sy": "40*3", "hi": 60, "h": 40}, {"sy": "30:50:40"}, {"top_edge": "f"},
                     {"handle": True}, {"fingerholes": "front-and-back"}, {"back_height": 20, "radius": 5},
                     {"bottom_edge": "e"}, {"hi": 30, "h": 50}, {"outside": True},
                     {"label_text": "a\nb\nc\nd", "text_at_front": True}):
            with self.subTest(**over):
                up, _ = render("boxes.generators.typetray", **over)
                me, _ = render(**over)
                self.assertEqual([p.name for p in up], [p.name for p in me])
                for a, b in zip(up, me):
                    x0, y0, x1, y1 = a.shape.bounds
                    want = shapely.affinity.scale(a.shape, -1, 1, origin=((x0 + x1) / 2, (y0 + y1) / 2)) \
                        if a.name in turned else a.shape
                    # drawn the other way round, the handle's arcs flatten a hair differently (0.02 mm2 on a floor)
                    self.assertLess(want.symmetric_difference(b.shape).area, 0.05 if a.name in turned else 1e-3, a.name)

    def test_outer_faces_stay_with_sections_out(self):
        # a section out at an outer wall (or uneven rows) leaves that wall's and the floor's holes lopsided: they still
        # face out, so the face editor keeps them and the maker's mark goes under the floor
        for over in ({"removed": "x1:1"}, {"removed": "y1:1 y2:3"}, {"sy": "30:50:40"}, {"removed": "x2:3", "handle": True}):
            with self.subTest(**over):
                r = api.build({"generator": "TypeTray", "params": params(**over), "material": MAT, "options": {}})
                self.assertEqual(sorted(k for k in r["faces"] if "." not in k), ["back", "bottom", "front", "left", "right"])
                self.assertEqual(r["parts"][r["faces"]["bottom"]["part"]]["name"], "bottom")

    def test_every_joint_fits(self):
        # 3 x 3 compartments: x walls 1-2 and y walls 1-2, 3 sections each. Between them every way a piece can end:
        # a T (x1:2 out), an L (x1:1 + y1:1), dead ends, a divider gone, a piece alone, all out
        cases = ["x1:2", "x1:1", "x1:1 y1:1", "x1:1 y1:2", "x1:2 y1:1 y1:2", "x1:1 x1:2 y1:1", "y1:1 y1:2 y1:3",
                 "x1:2 x1:3 y2:1 y2:2", "x1:2 y1:2 x2:2 y2:2", "x1:1 x1:3 y1:1 y1:3 x2:1 x2:3 y2:1 y2:3",
                 "x1:1 x1:2 x1:3 x2:1 x2:2 x2:3 y1:1 y1:2 y1:3 y2:1 y2:2 y2:3"]
        overs = [{}, {"hi": 60, "h": 40}, {"hi": 30, "h": 50}, {"top_edge": "f"}, {"bottom_edge": "e"},
                 {"fingerholes": "inside-only"}]
        for removed in cases:
            for over in overs:
                with self.subTest(removed=removed, **over):
                    parts, info = render(removed=removed, **over)
                    asm = assembly.assemble("TypeTray", parts, T, attrs=info["attrs"])
                    # a closed top isn't placed in the 3D (as before); its holes are the floor's
                    loose = [parts[i].name for i, pl in enumerate(asm["parts"]) if pl["group"] == "loose"]
                    self.assertEqual(loose, ["top"] if over.get("top_edge") == "f" else [])
                    ms = [pl["m"] if pl["group"] != "loose" else None for pl in asm["parts"]]
                    self.assertEqual(assembly.clashes(parts, ms, T), [])
                    self.assertEqual(assembly.loose_parts(parts, ms, T), [])
                    self.assertEqual(empty_holes(parts, ms), [])

    def test_uneven_sizes_and_labels(self):
        parts, info = render(removed="x2:1 y1:3 y3:2", sx="30:50:40:20", sy="40:25:40:30",
                             label_text="a\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk", text_at_front=True)
        asm = assembly.assemble("TypeTray", parts, T, attrs=info["attrs"])
        self.assertEqual(asm["kind"], "assembled")       # a part's name holds its labels ("a b c d front")
        ms = [pl["m"] for pl in asm["parts"]]
        self.assertEqual(assembly.clashes(parts, ms, T), [])
        self.assertEqual(empty_holes(parts, ms), [])

    def test_pieces_are_named_after_their_divider(self):
        grid = typetray.Grid(3, 3, typetray.parse("x1:2 y2:1 y2:2 y2:3"))
        self.assertEqual([p[4] for p in grid.pieces()], ["inner x 1.1", "inner x 1.2", "inner x 2", "inner y 1"])
        parts, _ = render(removed="x1:2 y2:1 y2:2 y2:3")
        self.assertEqual(sorted(p.name for p in parts if p.name.startswith("inner")),
                         ["inner x 1.1", "inner x 1.2", "inner x 2", "inner y 1"])

    def test_text_round_trip_and_tidy(self):
        self.assertEqual(typetray.parse("y1:2 x2:3 junk x0:1"), {("y", 0, 1), ("x", 1, 2), ("x", -1, 0)})
        self.assertEqual(typetray.text({("y", 0, 1), ("x", 9, 0), ("x", 1, 2)}), "x2:3 x10:1 y1:2")
        # sections that don't exist (fewer columns or rows) are dropped, so they don't come back with them
        _, info = render(removed="x1:2 x5:1 y3:1 x0:1")
        self.assertEqual(info["params"], {"removed": "x1:2"})

    def test_the_3d_gets_every_section(self):
        r = api.build({"generator": "TypeTray", "params": params(removed="x1:2", outside=False), "material": MAT, "options": {}})
        secs = {s["key"]: s for s in r["assembly"]["sections"]}
        self.assertEqual(len(secs), 12)                   # 2 x walls and 2 y walls, 3 sections each
        self.assertTrue(secs["x1:2"]["removed"])
        self.assertIsNone(secs["x1:2"]["part"])
        names = {p["index"]: p["name"] for p in r["parts"]}
        self.assertEqual(names[secs["x1:1"]["part"]], "inner x 1.1")
        self.assertEqual(names[secs["x1:3"]["part"]], "inner x 1.2")
        t = MAT["thickness"]
        self.assertEqual(secs["x1:2"]["lo"], [50 + t, 50, 0])          # beside column 2, behind row 1
        self.assertEqual(secs["x1:2"]["hi"], [100 + t, 50 + t, r["info"]["attrs"]["hi"]])
        # the two compartments it parted are one now
        cells = sorted(tuple(c["size"]) for c in r["assembly"]["inside"]["cells"])
        self.assertEqual(len(cells), 8)
        self.assertIn((50, 100 + t), cells)

    def test_schema_puts_it_beside_the_rows(self):
        box = [g for g in catalog.schema("TypeTray") if g["title"] == "Box"][0]
        names = [p["name"] for p in box["params"]]
        self.assertEqual(names[names.index("sy") + 1], "removed")
        self.assertEqual(box["params"][names.index("removed")]["kind"], "dividers")


if __name__ == "__main__":
    unittest.main()
