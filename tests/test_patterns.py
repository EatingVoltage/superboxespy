"""Patterns on a box's faces (.grill/surface-patterns.md, python/superboxes/patterns.py).
Run: .venv/Scripts/python -m unittest tests.test_patterns -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))

import numpy as np                                                  # noqa: E402
from shapely.geometry import LineString, MultiLineString, Polygon, box   # noqa: E402
from shapely.ops import unary_union                                 # noqa: E402

from evlaser import textures                                        # noqa: E402
from superboxes import api, catalog, faces as F, patterns as P     # noqa: E402

MAT = {"key": "poplar3.6", "thickness": 3.7, "burn": 0.1}
MAT_AXIS = {"key": "poplar3.6", "thickness": 3.7, "kerf_x": 0.33, "kerf_y": 0.26, "burn_x": 0.165, "burn_y": 0.13}
TITLE = {"id": "t1", "kind": "text", "text": "CANVAS", "size": 12, "bold": True, "style": "outline", "rot": 0,
         "anchor": "c", "dx": 0, "dy": 0}


def params(name, **over):
    p = {q["name"]: q["default"] for g in catalog.schema(name) for q in g["params"]}
    p.update(over)
    return p


def pattern(pid="p1", **over):
    return {"id": pid, "kind": "pattern", "pattern": "voronoi", "size": 0, "rot": 0, "anchor": "c", "dx": 0, "dy": 0,
            "seed": 7, **over}


def request(faces, gen="ABox", mat=MAT, **over):
    size = {"x": 200, "y": 140, "h": 80} if gen == "ABox" else {}
    return {"generator": gen, "params": params(gen, **{**size, **over}), "material": mat, "options": {}, "faces": faces}


def item(b, role, pid):
    return next(i for i in b["faces"][role]["items"] if i["id"] == pid)


def deco_of(b, role, pid, layer=None):
    """The decorations an item put on its part, as shapely geometry in part coordinates."""
    part = b["parts"][b["faces"][role]["part"]]
    out = []
    for d in part["deco"]:
        if d.get("item") != pid or (layer is not None and d["layer"] != layer):
            continue
        if d.get("polys"):
            out += [Polygon(p[0], p[1:]) for p in d["polys"]]
        else:
            out += [LineString(ln) for ln in d["lines"]]
    return unary_union(out) if out else None


def cut_cells(b, role):
    """The closed cut paths inside a face's part outline (its holes), as polygons, part coordinates."""
    part = b["parts"][b["faces"][role]["part"]]
    rings = []
    for s in part["paths"]["2"]:
        if not s.get("closed"):
            continue
        pts = [s["start"]] + [g[-2:] for g in s["segs"]]
        if len(pts) > 3:
            rings.append(Polygon(pts))
    rings.sort(key=lambda g: -g.area)
    return rings[1:]                                   # the biggest is the outline


class Cells(unittest.TestCase):
    REGION = box(0, 0, 160, 110)

    def test_the_same_seed_draws_the_same_pattern(self):
        for kind in P.KINDS:
            o = P.options({"pattern": kind, "seed": 11, "even": 0.3})
            a, _f, _h = P.draw(o, self.REGION)
            b, _f, _h = P.draw(P.options({"pattern": kind, "seed": 11, "even": 0.3}), self.REGION)
            self.assertTrue(a.equals(b), kind)
        a = P.draw(P.options({"seed": 11}), self.REGION)[0]
        b = P.draw(P.options({"seed": 12}), self.REGION)[0]
        self.assertFalse(a.equals(b))

    def test_the_random_numbers_are_splitmix64(self):
        """SplitMix64's published first output for seed state 0 ... the generator is ours, so a pattern never moves
        with a Python or numpy update."""
        r = P.Rand(0)
        r.s = 0
        first = int(r.uniform(1)[0] * (1 << 53)) << 11
        self.assertEqual(first >> 11, 0xE220A8397B1DCDAF >> 11)

    def test_every_style_stays_in_its_area(self):
        region = self.REGION.difference(box(50, 45, 110, 65))
        for kind in P.KINDS:
            for style in P.STYLES:
                o = P.options({"pattern": kind, "style": style, "web": 1.5, "seed": 3})
                lines, fill, holes = P.draw(o, region)
                for g in [lines, fill] + holes:
                    if not g.is_empty:
                        self.assertTrue(region.buffer(1e-6).contains(g), (kind, style))

    def test_cut_cells_keep_the_web_between_them(self):
        for kind in P.KINDS:
            o = P.options({"pattern": kind, "style": "cut", "web": 0.5, "seed": 3})   # raised to WEB_CUT
            self.assertEqual(o["web"], P.WEB_CUT)
            _l, _f, holes = P.draw(o, self.REGION)
            self.assertGreater(len(holes), 20, kind)
            union = unary_union(holes)
            self.assertEqual(len(union.geoms), len(holes), kind)          # no two touch
            arr = np.array(holes, dtype=object)
            for i, g in enumerate(holes[:40]):
                others = np.delete(arr, i)
                import shapely
                self.assertGreaterEqual(float(shapely.distance(g, others).min()), P.WEB_CUT - 0.01, kind)
            self.assertTrue(all(not g.buffer(-P.MIN_CUT / 2).is_empty for g in holes))

    def test_whole_cells_leave_no_cell_cut_at_the_edge(self):
        o = P.options({"pattern": "hex", "style": "fill", "web": 1, "whole": True})
        _l, fill, _h = P.draw(o, self.REGION)
        areas = sorted(round(g.area, 1) for g in fill.geoms)
        self.assertEqual(areas[0], areas[-1])                              # every hexagon the same

    def test_line_at_web_0_draws_one_line_between_two_cells(self):
        o = P.options({"pattern": "grid", "cell": 10})
        lines, _f, _h = P.draw(o, box(0, 0, 100, 50))
        merged = unary_union(lines)
        self.assertAlmostEqual(lines.length, merged.length, delta=0.5)     # nothing drawn twice
        # a grid of 10 centred on 100 x 50: 9 verticals of 50 inside it, 5 horizontals of 100 (y 5 .. 45); the
        # verticals on its left and right edges aren't drawn
        self.assertAlmostEqual(lines.length, 9 * 50 + 5 * 100, delta=1)

    def test_invert_darkens_the_web(self):
        o = P.options({"pattern": "hex", "style": "fill", "web": 1.2, "invert": True})
        _l, fill, _h = P.draw(o, self.REGION)
        cells = P.draw(P.options({"pattern": "hex", "style": "fill", "web": 1.2}), self.REGION)[1]
        self.assertAlmostEqual(fill.area + cells.area, self.REGION.area, delta=self.REGION.area * 0.01)

    def test_the_gradient_from_an_item_makes_small_stones_near_it(self):
        title = box(70, 50, 90, 60)
        region = self.REGION.difference(title.buffer(2))
        o = P.options({"style": "fill", "web": 1, "grad": "item", "grad_start": 30, "grad_end": 100, "seed": 2})
        _l, fill, _h = P.draw(o, region, title)
        near = [g.area for g in fill.geoms if g.distance(title) < 15]
        far = [g.area for g in fill.geoms if g.distance(title) > 45]
        self.assertLess(np.median(near) * 3, np.median(far))

    def test_the_gradient_across_shrinks_a_lattice_s_cells_in_place(self):
        o = P.options({"pattern": "hex", "style": "fill", "web": 0.5, "grad": "dir", "angle": 0, "grad_start": 30,
                       "grad_end": 100, "whole": True})
        _l, fill, _h = P.draw(o, self.REGION)
        left = [g.area for g in fill.geoms if g.centroid.x < 30]
        right = [g.area for g in fill.geoms if g.centroid.x > 130]
        self.assertLess(max(left), min(right))

    def test_hatch_is_line_hatch_without_its_loop(self):
        polys = P.draw(P.options({"style": "fill", "web": 1.5, "seed": 3}), self.REGION)[1]
        a = textures.line_hatch(polys, 0.8)
        b = P.hatch(polys, 0.8)
        self.assertAlmostEqual(a.difference(b.buffer(1e-6)).length, 0, delta=0.01)
        self.assertAlmostEqual(b.difference(a.buffer(1e-6)).length, 0, delta=0.01)

    def test_fill_is_slower_than_hatch_is_slower_than_line(self):
        sp = P.speeds("poplar3.6")
        mins = {s: P.minutes(*P.draw(P.options({"style": s, "web": 1.5}), self.REGION), sp) for s in ("line", "hatch", "fill")}
        self.assertLess(mins["line"], mins["hatch"])
        self.assertLess(mins["hatch"], mins["fill"])


class OnFaces(unittest.TestCase):
    def test_a_pattern_keeps_a_halo_round_the_items_on_it(self):
        for halo_box in (False, True):
            title = dict(TITLE, halo_box=halo_box or None)
            b = api.build(request({"front": [title, pattern(style="line", margin=3)]}))
            self.assertFalse(item(b, "front", "p1")["bad"])
            text = deco_of(b, "front", "t1")
            lines = deco_of(b, "front", "p1")
            keep = box(*text.bounds) if halo_box else text
            self.assertGreater(lines.distance(keep), 3 - 0.05)              # the halo's arcs: 8 segments a quarter
            if halo_box:                                   # a box: nothing inside the text's box
                self.assertTrue(lines.intersection(box(*text.bounds).buffer(2.9)).is_empty)

    def test_the_halo_hugs_the_word_not_every_stroke(self):
        """A letter's counter (the hole in an O) stays clear: the halo is round the word's silhouette."""
        word = dict(TITLE, text="OO", size=20)
        b = api.build(request({"front": [word, pattern(cell=4, margin=2)]}))
        text = deco_of(b, "front", "t1")
        lines = deco_of(b, "front", "p1")
        rings = [Polygon(g.coords) for g in getattr(text, "geoms", [text]) if g.is_ring]
        counters = [p for p in rings if any(q is not p and q.contains(p) for q in rings)]   # the O's insides
        self.assertEqual(len(counters), 2)
        self.assertTrue(lines.intersection(unary_union(counters)).is_empty)

    def test_a_pattern_fills_its_pane_and_every_pane(self):
        """TrayLayout's floor: its walls' slots leave gaps where two cross, but each wall divides the floor."""
        req = request({"bottom": [pattern("a", anchor="bl", dx=20, dy=20)]}, gen="TrayLayout")
        b = api.build(req)
        a = item(b, "bottom", "a")["bounds"]
        f = b["faces"]["bottom"]
        self.assertLess(a[2] - a[0], f["w"] / 2)          # one of the nine panes, at the lower left
        self.assertLess(a[0], 10)
        req["faces"]["bottom"][0]["area"] = "panes"
        every = item(api.build(req), "bottom", "a")["bounds"]
        self.assertGreater(every[2] - every[0], f["w"] * 0.8)

    def test_a_pane_pattern_follows_its_pane_when_the_box_grows(self):
        small = api.build(request({"bottom": [pattern()]}))
        big = api.build(request({"bottom": [pattern()]}, x=260))
        ws = [item(b, "bottom", "p1")["bounds"] for b in (small, big)]
        self.assertAlmostEqual((ws[1][2] - ws[1][0]) - (ws[0][2] - ws[0][0]), 60, delta=0.5)

    def test_a_rectangle_is_cut_to_the_free_area(self):
        b = api.build(request({"front": [pattern(area="rect", w=500, h=30, anchor="b", dx=0, dy=10)]}))
        lines = deco_of(b, "front", "p1")
        self.assertIsNotNone(lines)
        self.assertLess(lines.bounds[2] - lines.bounds[0], b["faces"]["front"]["w"])

    def test_a_cut_lattice_goes_through_the_part(self):
        for mat in (MAT, MAT_AXIS):
            req = request({"front": [pattern(pattern="hex", style="cut", cell=12)]}, mat=mat)
            b = api.build(req)
            it = item(b, "front", "p1")
            self.assertTrue(it["hole"] and it["count"] > 20)
            plain = cut_cells(api.build(request({}, mat=mat)), "front")        # the floor's slots
            self.assertEqual(len(cut_cells(b, "front")) - len(plain), it["count"])
            res = api.export(dict(req, layout=b["placements"]))
            self.assertTrue(res["ok"], res.get("error"))

    def test_the_mark_keeps_its_place_on_a_cut_bottom(self):
        """The maker's mark goes on the bottom: a lattice over the whole bottom leaves out its cells round it."""
        b = api.build(request({"bottom": [pattern(pattern="hex", style="cut", cell=10)]}))
        self.assertFalse([w for w in b["warnings"] if "maker's mark" in w])
        part = b["parts"][b["faces"]["bottom"]["part"]]
        mark = unary_union([LineString(ln) for d in part["deco"] if d["layer"] == 1 and "item" not in d
                            for ln in d["lines"]])
        self.assertFalse(mark.is_empty)
        for cell in cut_cells(b, "bottom"):
            self.assertGreater(cell.distance(box(*mark.bounds)), F.HOLE_WEB - 0.3)

    def test_an_engraved_pattern_clears_round_the_mark(self):
        b = api.build(request({"bottom": [pattern(style="fill", web=1)]}))
        part = b["parts"][b["faces"]["bottom"]["part"]]
        mark = unary_union([LineString(ln) for d in part["deco"] if d["layer"] == 1 and "item" not in d
                            for ln in d["lines"]])
        fill = deco_of(b, "bottom", "p1", layer=0)
        self.assertTrue(fill.intersection(box(*mark.bounds).buffer(1.5)).is_empty)

    def test_inside_a_pattern_is_engraved_never_cut(self):
        b = api.build(request({"front.in": [pattern(style="cut")]}))
        it = item(b, "front.in", "p1")
        self.assertFalse(it.get("hole"))
        part = b["parts"][b["faces"]["front"]["part"]]
        self.assertTrue(any(d.get("item") == "p1" and d.get("side") == "in" for d in part["deco"]))

    def test_its_time_and_a_slow_fill(self):
        b = api.build(request({"bottom": [pattern(style="fill", web=1)], "front": [pattern("q")]}))
        self.assertTrue(item(b, "bottom", "p1")["slow"])
        self.assertFalse(item(b, "front", "q")["slow"])
        self.assertGreater(item(b, "bottom", "p1")["minutes"], 10)

    def test_halos_that_take_it_all_turn_it_red(self):
        hole = {"id": "h", "kind": "hole", "shape": "round", "d": 40, "size": 0, "rot": 0, "anchor": "c", "dx": 0, "dy": 0}
        b = api.build(request({"front": [hole, pattern(area="rect", w=20, h=20)]}))
        it = item(b, "front", "p1")
        self.assertTrue(it["bad"] and it.get("error"))


if __name__ == "__main__":
    unittest.main()
