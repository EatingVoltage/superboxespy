"""The pattern web test (.grill/surface-patterns.md) as a booklet: how much wood a cut lattice needs between its cells.
A cover with the eatingVoltage logo, then eight plates, hex and Voronoi at 10 mm cells, each with a web of 1.5, 2, 2.5
or 3 mm, cut as the face editor cuts a pattern (patterns.py, the cells' finished size, the kerf compensated per axis),
labelled in eV Sans, the maker's mark on each. Every page has the same two cord holes in a strip along its left edge,
each split down the middle so its dropout falls through the honeycomb as two halves.

    .venv/Scripts/python scripts/pattern_web_test.py OUT_DIR [BURN_X BURN_Y]

BURN_X / BURN_Y: the material's burn per axis (kerf / 2 + fit), 0.185 and 0.15 by default (the measured poplar profile).
Writes OUT_DIR/00_pattern-web-test-booklet.lbrn2 (LightBurn-saved layers in an existing one are kept), its SVG and two PNG
previews (layer colours, the wood). The logo comes from the logos folder (C:\\Projects\\eating voltage Fonts\\logos).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))

from shapely import affinity                                          # noqa: E402
from shapely.geometry import MultiLineString, box as rect             # noqa: E402
from shapely.ops import unary_union                                   # noqa: E402

from evlaser import machine as M, preview                              # noqa: E402  (numpy + Pillow: CPython only)
from superboxes import calibration as C, export as X, faces as F, lbrnart, patterns as P, sheets as S   # noqa: E402
from superboxes.stampcase import shapes as SS                          # noqa: E402

KINDS = [("hex", "HEX"), ("voronoi", "VORONOI")]
WEBS = [1.5, 2.0, 2.5, 3.0]
CELL = 10.0
W, H = 80.0, 56.0               # a page
SPINE = 12.0                    # the binding strip along the left edge, the cord holes in it
HOLE_R = 2.5                    # the cord holes: 5 mm across, for a cord up to about 4 mm
HOLE_X = 6.0                    # their centres from the left edge: 3.5 mm of wood each side
HOLES_Y = (14.0, 42.0)          # a quarter of the page from the bottom and the top
SPLIT = 0.05                    # a split line ends this far inside the hole's cut path (eVlaser: Ø4-6 dropouts stick)
FRAME = 5.0                     # solid wood round the lattice
BAND = 11.0                     # the label's band at the top
LABEL = 3.5                     # its cap height
LOGO = "eatingVoltage logo.lbrn2"
LOGO_W = 44.0                   # the logo's width on the cover
MAT = {"key": "poplar3.6", "thickness": 3.7}
NAME = "00_pattern-web-test-booklet"

NOTES = (
    "00 pattern web test - how much wood a cut lattice needs between its cells (the face editor's Cut pattern).\n"
    "A booklet: a cover and eight plates, HEX and VORONOI, 10 mm cells, each with a web of 1.5, 2, 2.5 or 3 mm (the\n"
    "number on the plate). Every page has two 5 mm holes along its left edge for a cord (up to about 4 mm); each hole\n"
    "is split in two so its dropout falls through the honeycomb. Stack the cover on top, then HEX 1.5 to 3, then\n"
    "VORONOI 1.5 to 3, and tie the cord through the holes loosely enough for the pages to turn.\n"
    "Cut it with your normal layers. Then report back, per plate:\n"
    "1. Did every cell drop out cleanly, or did some hang on (and need a push)?\n"
    "2. Is the web whole: no breaks, no charred-through spots, no webs burnt thinner than the others?\n"
    "3. Bend the plate gently: which web feels too weak for a box wall, which is fine?\n"
    "The thinnest web you'd put on a box becomes the app's minimum (2 mm until then).")


def _text(text, size, x, y, anchor="bl", bold=False):
    """eV Sans text as the face editor engraves it, its anchor spot at (x, y): outlines on LINE."""
    polys, _lines, _fill = F._block({"kind": "text", "text": text, "size": size, "anchor": anchor, "bold": bold})
    bx = F._spot(polys.bounds, anchor)
    return F._outline_lines(affinity.translate(polys, x - bx[0], y - bx[1]))


def _logo(width):
    """The eatingVoltage logo, `width` wide, its lower left at the origin, as (lines, fill) by the face editor's logo
    rule. The file holds the logo twice, plain and in a rounded frame: the plain one, the smaller, is taken."""
    path = SS.logo_path(LOGO)
    if not path:
        raise SystemExit("%s isn't in the logos folder" % LOGO)
    art = lbrnart.load(path)
    pieces = lambda g: [q for q in getattr(g, "geoms", [g]) if not q.is_empty]           # noqa: E731
    blobs = pieces(unary_union([q.buffer(3.0) for q in pieces(art.lines) + pieces(art.fill)]))
    blob = min(blobs, key=lambda b: b.area)
    lines = MultiLineString([q for q in pieces(art.lines) if blob.contains(q)])
    fill = unary_union([q for q in pieces(art.fill) if blob.contains(q)])
    x0, y0, x1, y1 = unary_union([lines, fill]).bounds
    k = width / (x1 - x0)
    fit = [k, 0, 0, k, -x0 * k, -y0 * k]
    lines, fill = affinity.affine_transform(lines, fit), affinity.affine_transform(fill, fit)
    polys, lines, fill = F._filled(lines, fill, (y1 - y0) * k)
    return unary_union([F._outline_lines(polys), lines]), fill


def page(index, name, burn_x):
    """A blank page: its outline, the two cord holes (part coordinates, finished size, for faces.with_holes) and
    their split lines on CUT, across X, each ending SPLIT inside the hole's cut path (its radius less the burn)."""
    p = C._part(index, name, W, H)
    p.subpaths[M.CUT] = [C._rect_sub(0, 0, W, H)]
    p.shape = rect(0, 0, W, H)
    half = HOLE_R - burn_x - SPLIT
    holes = [(("round", HOLE_R), (HOLE_X, y)) for y in HOLES_Y]
    split = MultiLineString([[(HOLE_X - half, y), (HOLE_X + half, y)] for y in HOLES_Y])
    return p, [(M.CUT, split)], holes


def cover(index, mark, burn_x):
    """The cover: the logo, the title and what's inside, the mark at the lower right."""
    p, deco, holes = page(index, "web test cover", burn_x)
    cx = (SPINE + W - FRAME) / 2
    lines, fill = _logo(LOGO_W)
    lw, lh = lines.bounds[2], lines.bounds[3]
    top = H - 4.5
    lines, fill = (affinity.translate(g, cx - lw / 2, top - lh) for g in (lines, fill))
    title_y = top - lh - 3.5 - 4.0
    deco += [(M.LINE, lines), (M.LINE, _text("PATTERN WEB TEST", 4.0, cx, title_y, "b", bold=True)),
             (M.LINE, _text("hex + Voronoi \u00b7 10 mm cells", 3.0, cx, title_y - 3.0 - 3.0, "b")),
             (M.LINE, X.mark_lines(mark, W - FRAME - X.mark_width(mark, X.MARK_H), 4.5, X.MARK_H))]
    if not fill.is_empty:
        deco.append((M.FILL, fill))
    return p, deco, holes


def plate(index, kind, label, web, mark, burn_x):
    """One plate: the lattice in its frame right of the binding strip, the label and the mark in the band over it."""
    p, deco, holes = page(index, "web test %s %.1f" % (kind, web), burn_x)
    o = P.options({"pattern": kind, "style": "cut", "cell": CELL, "seed": 7 + index, "whole": True})
    o["web"] = web                      # below the app's minimum too: that's what the sheet finds out
    _lines, _fill, cells = P.draw(o, rect(SPINE, FRAME, W - FRAME, H - BAND))
    y = H - BAND / 2
    deco += [(M.LINE, _text("%s %.1f" % (label, web), LABEL, SPINE, y, "l")),
             (M.LINE, X.mark_lines(mark, W - FRAME - X.mark_width(mark, X.MARK_H), y - X.MARK_H / 2, X.MARK_H))]
    return p, deco, holes + [(("poly", c), (0.0, 0.0)) for c in cells]


def main():
    out = sys.argv[1]
    bx, by = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0.185, 0.15)
    os.makedirs(out, exist_ok=True)
    mark = X.mark_text()
    built = [cover(0, mark, bx)]
    for kind, label in KINDS:
        for web in WEBS:
            built.append(plate(len(built), kind, label, web, mark, bx))
    parts = [b[0] for b in built]
    deco = {k: b[1] for k, b in enumerate(built)}
    holes = {k: b[2] for k, b in enumerate(built)}
    parts = F.with_holes(parts, holes, True, 0.0)        # at the finished size: the export compensates per axis
    m = max(bx, by)                     # the compensation grows each page: packed with room for it
    placements, too_big = S.pack([(p.w + 2 * m, p.h + 2 * m) for p in parts], S.A3, allow_rotate=False)
    assert not too_big, too_big
    for pl in placements:
        pl["x"] += m
        pl["y"] += m
    lb_path = os.path.join(out, NAME + ".lbrn2")
    previous = open(lb_path, encoding="utf-8").read() if os.path.exists(lb_path) else None
    proj = X.project_files("pattern-web-test", "00 pattern web test booklet", parts, placements, deco, MAT, S.A3,
                           notes_extra=NOTES + "\nBurn per axis: X %.3f / Y %.3f mm." % (bx, by),
                           previous=previous, comp=(bx, by))
    with open(lb_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(proj["lbrn2"][1])
    for _name, svg in proj["svgs"]:
        with open(os.path.join(out, NAME + ".svg"), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    evs = [X.placed_part(parts[pl["part"]], pl, deco.get(pl["part"], []), (bx, by)) for pl in placements]
    preview.render_sheet(os.path.join(out, NAME + ".png"), evs, S.sheet_tuple(S.A3))
    x1 = max(pl["x"] + parts[pl["part"]].w for pl in placements) + 3
    y1 = max(pl["y"] + parts[pl["part"]].h for pl in placements) + 3
    preview.render_wood(os.path.join(out, NAME + "_wood.png"), evs, x1, y1, bg=preview.WOOD)
    mins = proj["sheets"][0]["minutes"]
    per = ", ".join("%s %.1f" % (k, v) for k, v in mins.items())
    cells = sum(1 for h in holes.values() for d, _c in h if d[0] == "poly")
    print("wrote", lb_path, "| a cover and %d plates, %d cells, about %.1f min (%s), kept LightBurn layers: %s"
          % (len(parts) - 1, cells, sum(mins.values()), per, proj["kept"]))


if __name__ == "__main__":
    main()
