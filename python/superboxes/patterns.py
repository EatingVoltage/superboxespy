"""Patterns: an area of a face filled with cells, engraved or cut (.grill/surface-patterns.md, slice 1).

A pattern is a face item ("kind": "pattern"). faces.py works out the area it fills - its pane of the face, every pane,
or a rectangle or circle placed like any item, less a halo round the other items on the face - and this module fills
it. Everything is mm in the face's view (x right, y up).

The cells:
    "voronoi"   stones round seeded points; "even" (0..1) relaxes them from random towards even sizes (Lloyd steps)
    "hex"       a honeycomb, "cell" across the flats (centre to centre)
    "grid"      squares or rectangles ("ratio" = height / width), each row moved on by "shift" of a cell (0.5: bricks)
Hex and grid turn by "turn" degrees. "cell" is a Voronoi stone's mean spacing, a hexagon's width, a square's side.

Between the cells runs the web, "web" mm of wood. The styles:
    "line"      every cell's outline on LINE. At web 0 neighbours share one line (the cobbles look); above it each cell
                has its own outline, the web between two lines
    "hatch"     the cells outlined and crosshatched on LINE (faces.HATCH, +-45 degrees): they read dark
    "fill"      the cells filled on FILL: solid dark, slow on a big area (the time is shown)
    "cut"       the cells cut out (CUT): a lattice. The web is at least WEB_CUT; a cell narrower than MIN_CUT is left
                out; "whole" (on by default) keeps only cells wholly inside the area, no slivers at its edge
"invert" (hatch and fill) darkens the web instead of the cells.

The size gradient ("grad"): "dir" runs along a direction, "angle" degrees (0: from left to right, 90: from the bottom
up), from "grad_start" to "grad_end" percent of the cell size; "item" runs from the item "grad_to" (its drawing) out to
the area's far edge. "grad_curve" "ease" eases both ends. A Voronoi stone's spacing follows the gradient (smaller
stones where it's smaller); a hexagon or square keeps its place in the lattice and shrinks in it (the web grows).

Every random draw comes from the item's "seed" through SplitMix64 (our own, not Python's random), so a box exports the
same pattern on every PC and every Python.
"""
import math

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import MultiLineString, MultiPoint, MultiPolygon, Polygon, box
from shapely.ops import unary_union, voronoi_diagram

from evlaser import textures

KINDS = ("voronoi", "hex", "grid")
STYLES = ("line", "hatch", "fill", "cut")
AREAS = ("pane", "panes", "rect", "round")
CELL = 10.0               # mm: a new pattern's cell
MARGIN = 2.0              # mm: a new pattern's halo round the items on it
WEB_CUT = 2.0             # mm of wood at least between two cut cells (faces.HOLE_WEB, until the web test sheet says)
MIN_CUT = 1.5             # mm: a cut cell narrower than this is left out (a sliver the laser would only scorch)
MIN_AREA = 0.3            # mm2: an engraved crumb smaller than this is left out
MIN_CELL = 2.0            # mm: the smallest cell (after the gradient)
MAX_CELLS = 12000         # a pattern makes this many cells at most (a 2 mm cell on a big lid): the cell grows instead
SCAN_OVERSCAN = 1.4       # evlaser.geom.job_time's
FILL_SLOW = 10.0          # minutes: a pattern's time shows in amber above this


# ---------------------------------------------------------------- the item
def options(item, inside=False):
    """The item's settings, every one present and in range. Cut can't go on an inside face (it goes through)."""
    g = lambda k, d: item.get(k) if item.get(k) is not None else d
    num = lambda k, d, lo, hi: min(hi, max(lo, float(g(k, d))))
    style = g("style", "line")
    style = style if style in STYLES else "line"
    if inside and style == "cut":
        style = "line"
    o = {
        "pattern": g("pattern", "voronoi") if g("pattern", "voronoi") in KINDS else "voronoi",
        "cell": num("cell", CELL, MIN_CELL, 500.0),
        "web": num("web", 0.0, 0.0, 100.0),
        "style": style,
        "invert": bool(g("invert", False)) and style in ("hatch", "fill"),
        "even": num("even", 0.6, 0.0, 1.0),
        "shift": num("shift", 0.0, 0.0, 1.0),
        "ratio": num("ratio", 1.0, 0.1, 10.0),
        "turn": float(g("turn", 0.0)) % 360,
        "grad": g("grad", "off") if g("grad", "off") in ("off", "dir", "item") else "off",
        "angle": float(g("angle", 90.0)) % 360,
        "grad_to": g("grad_to", None),
        "grad_start": num("grad_start", 100.0, 5.0, 1000.0),
        "grad_end": num("grad_end", 100.0, 5.0, 1000.0),
        "grad_curve": "ease" if g("grad_curve", "linear") == "ease" else "linear",
        "margin": num("margin", MARGIN, 0.0, 100.0),
        "whole": bool(g("whole", style == "cut")),
        "area": g("area", "pane") if g("area", "pane") in AREAS else "pane",
        "seed": int(g("seed", 1)) & 0xFFFFFFFF,
    }
    if style == "cut":
        o["web"] = max(o["web"], WEB_CUT)
    return o


def shape(o, item):
    """A rectangle's or circle's own shape, centred on the origin (None for a pane)."""
    if o["area"] == "rect":
        w, h = max(1.0, float(item.get("w") or 40)), max(1.0, float(item.get("h") or 30))
        r = min(max(0.0, float(item.get("r") or 0)), w / 2, h / 2)
        core = box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r)
        return core.buffer(r, quad_segs=16) if r > 1e-9 else core
    if o["area"] == "round":
        return Polygon(_circle(0.0, 0.0, max(1.0, float(item.get("d") or 40)) / 2))
    return None


def _circle(cx, cy, r, n=96):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])


# ---------------------------------------------------------------- randomness
class Rand:
    """SplitMix64: the same numbers from the same seed on every machine and every Python."""
    MASK = (1 << 64) - 1

    def __init__(self, seed):
        self.s = (int(seed) * 0x9E3779B97F4A7C15 + 0x632BE59BD9B4E019) & self.MASK

    GOLDEN = 0x9E3779B97F4A7C15

    def uniform(self, n):
        """n floats in [0, 1): the next n outputs, worked out together (uint64 arithmetic wraps as the C does)."""
        k = np.arange(1, n + 1, dtype=np.uint64)
        with np.errstate(over="ignore"):
            z = np.uint64(self.s) + k * np.uint64(self.GOLDEN)
            z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
            z = z ^ (z >> np.uint64(31))
        self.s = (self.s + n * self.GOLDEN) & self.MASK
        return (z >> np.uint64(11)).astype(np.float64) * (1.0 / (1 << 53))


# ---------------------------------------------------------------- the gradient
def factor(o, region, focus=None):
    """f(xs, ys) -> the gradient's size factor at each point (1 where there's no gradient)."""
    a, b = o["grad_start"] / 100.0, o["grad_end"] / 100.0
    mode = o["grad"]
    if mode == "item" and (focus is None or focus.is_empty):
        mode = "off"
    if mode == "off":
        return lambda xs, ys: np.ones(np.shape(xs))
    ease = (lambda t: t * t * (3 - 2 * t)) if o["grad_curve"] == "ease" else (lambda t: t)
    x0, y0, x1, y1 = region.bounds
    corners = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
    if mode == "dir":
        t = math.radians(o["angle"])
        ux, uy = math.cos(t), math.sin(t)
        proj = corners @ np.array([ux, uy])
        lo, span = proj.min(), max(proj.max() - proj.min(), 1e-9)
        return lambda xs, ys: a + (b - a) * ease(np.clip((np.asarray(xs) * ux + np.asarray(ys) * uy - lo) / span, 0, 1))
    far = max(float(shapely.distance(focus, shapely.points(c))) for c in corners) or 1.0
    return lambda xs, ys: a + (b - a) * ease(np.clip(
        shapely.distance(focus, shapely.points(np.asarray(xs, float), np.asarray(ys, float))) / far, 0, 1))


# ---------------------------------------------------------------- the cells
def cells(o, region, f):
    """The cells round the area (whole, unclipped), as a list of Polygons, and whether they're a lattice (hex, grid:
    they keep their places and shrink by the gradient) or stones (Voronoi: their spacing follows it)."""
    if o["pattern"] == "voronoi":
        return _voronoi(o, region, f), False
    return _lattice(o, region), True


def _voronoi(o, region, f):
    """Stones: points with a density of 1 / spacing^2 (the gradient's spacing), relaxed round(3 * even) Lloyd steps."""
    x0, y0, x1, y1 = region.bounds
    s = o["cell"]
    probe_x, probe_y = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 9))
    fs = np.asarray(f(probe_x.ravel(), probe_y.ravel()), float)
    s_min = max(MIN_CELL, s * float(fs.min()))
    pad = 1.5 * s * float(fs.max())
    ex0, ey0, ex1, ey1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    area = (ex1 - ex0) * (ey1 - ey0)
    if area / (s_min * s_min) > MAX_CELLS:              # too many: the smallest stone grows
        s_min = math.sqrt(area / MAX_CELLS)
    rng = Rand(o["seed"])
    n = int(area / (s_min * s_min)) + 1
    u = rng.uniform(3 * n).reshape(3, n)
    xs, ys = ex0 + u[0] * (ex1 - ex0), ey0 + u[1] * (ey1 - ey0)
    # thin the dense scatter to the local spacing: keep a point with probability (s_min / spacing)^2
    local = np.maximum(MIN_CELL, s * np.asarray(f(xs, ys), float))
    keep = u[2] < (s_min / np.maximum(local, s_min)) ** 2
    pts = np.column_stack([xs[keep], ys[keep]])
    if len(pts) < 2:
        pts = np.array([[x0, y0], [x1, y1]])
    env = box(ex0, ey0, ex1, ey1)
    polys = _voronoi_cells(pts, env)
    for _ in range(int(round(3 * o["even"]))):
        cx = shapely.get_x(shapely.centroid(polys))
        cy = shapely.get_y(shapely.centroid(polys))
        polys = _voronoi_cells(np.column_stack([cx, cy]), env)
    return list(polys)


def _voronoi_cells(pts, env):
    cells = voronoi_diagram(MultiPoint(pts), envelope=env)
    return shapely.intersection(np.array(list(cells.geoms), dtype=object), env)


def _lattice(o, region):
    """Hexagons or rectangles over the area, turned by "turn" about its middle."""
    c = region.centroid
    turn = o["turn"]
    x0, y0, x1, y1 = affinity.rotate(region.envelope, -turn, origin=c).bounds
    s = o["cell"]
    out = []
    if o["pattern"] == "hex":
        rx = s / math.sqrt(3)                              # a hexagon's corner radius (pointy top)
        dy = s * math.sqrt(3) / 2
        if (x1 - x0 + 2 * s) * (y1 - y0 + 2 * s) / (s * dy) > MAX_CELLS:
            return []
        unit = np.array([[rx * math.cos(math.radians(30 + 60 * k)), rx * math.sin(math.radians(30 + 60 * k))]
                         for k in range(6)])
        j0 = math.floor((y0 - c.y) / dy) - 1
        for j in range(j0, math.ceil((y1 - c.y) / dy) + 2):
            off = (s / 2) * (j % 2)
            for i in range(math.floor((x0 - c.x - off) / s) - 1, math.ceil((x1 - c.x - off) / s) + 2):
                out.append(unit + (c.x + i * s + off, c.y + j * dy))
    else:
        w, h = s, s * o["ratio"]
        if (x1 - x0 + 2 * w) * (y1 - y0 + 2 * h) / (w * h) > MAX_CELLS:
            return []
        for j in range(math.floor((y0 - c.y) / h) - 1, math.ceil((y1 - c.y) / h) + 2):
            off = (o["shift"] * j * w) % w
            for i in range(math.floor((x0 - c.x - off) / w) - 1, math.ceil((x1 - c.x - off) / w) + 2):
                ax, ay = c.x + i * w + off, c.y + j * h
                out.append(np.array([[ax, ay], [ax + w, ay], [ax + w, ay + h], [ax, ay + h]]))
    polys = shapely.polygons(np.array(out)) if out else np.array([], dtype=object)
    if turn and len(polys):
        polys = np.array([affinity.rotate(p, turn, origin=c) for p in polys], dtype=object)
    return list(polys)


# ---------------------------------------------------------------- the drawing
def draw(o, region, focus=None, draft=False):
    """(lines, fill, holes): what the pattern engraves on LINE, fills on FILL, and the cells it cuts (a list of
    Polygons), all in the face's view. draft (a slider being dragged): hatch and fill come as outlines only."""
    if region is None or region.is_empty:
        return MultiLineString(), MultiPolygon(), []
    f = factor(o, region, focus)
    raw, lattice = cells(o, region, f)
    raw = [g for g in raw if g is not None and not g.is_empty]
    if not raw:
        return MultiLineString(), MultiPolygon(), []
    arr = np.array(raw, dtype=object)
    near = shapely.intersects(arr, region)
    arr = arr[near]
    if not len(arr):
        return MultiLineString(), MultiPolygon(), []
    web = o["web"]
    ks = np.ones(len(arr))
    if lattice and o["grad"] != "off":
        cen = shapely.centroid(arr)
        ks = np.asarray(f(shapely.get_x(cen), shapely.get_y(cen)), float)
    shared = o["style"] == "line" and web <= 1e-9 and np.allclose(ks, 1.0)
    if shared:                                         # one line between two neighbours: the cells' edges
        if o["whole"]:
            arr = arr[shapely.contains(region, arr)]
        edges = unary_union(shapely.boundary(arr)) if len(arr) else MultiLineString()
        # a hair inside the area: an edge lying on its border (a lattice line on the pane's edge) isn't drawn
        return textures.multiline([edges.intersection(region.buffer(-0.02))]), MultiPolygon(), []
    dark = shapely.buffer(arr, -web / 2, join_style="mitre") if web > 1e-9 else arr
    if not np.allclose(ks, 1.0):
        dark = np.array([affinity.scale(g, k, k, origin=g.centroid) if not g.is_empty else g
                         for g, k in zip(dark, ks)], dtype=object)
    dark = dark[~shapely.is_empty(dark)]
    if o["whole"]:
        dark = dark[shapely.contains(region, dark)]
    else:
        dark = shapely.intersection(dark, region)
    pieces = _pieces(dark)
    if o["invert"]:
        pieces = _pieces([region.difference(unary_union(pieces))]) if pieces else _pieces([region])
    if o["style"] == "cut":
        return MultiLineString(), MultiPolygon(), [p for p in pieces if not p.buffer(-MIN_CUT / 2).is_empty]
    pieces = [p for p in pieces if p.area >= MIN_AREA]
    if not pieces:
        return MultiLineString(), MultiPolygon(), []
    polys = MultiPolygon(pieces)
    outlines = MultiLineString([r for p in pieces for r in [p.exterior] + list(p.interiors)])
    if web <= 1e-9:                                    # neighbours touching (a lattice's full-size end): once
        outlines = textures.multiline([unary_union(outlines)])
    if o["style"] == "line" or draft:
        return outlines, MultiPolygon(), []
    if o["style"] == "hatch":
        from . import faces                          # its hatch spacing (faces imports this module)
        lines = np.concatenate([shapely.get_parts(outlines), shapely.get_parts(hatch(polys, faces.HATCH))])
        return shapely.multilinestrings(lines), MultiPolygon(), []      # side by side: no noding needed
    return MultiLineString(), polys, []


def hatch(region, spacing, angles=(45, -45)):
    """evlaser.textures.line_hatch's lines (the same scanline, the same offsets), with no loop per line: a pattern's
    hatch over a whole lid is tens of thousands of short pieces, which line_hatch takes seconds for in the browser.
    Each line's crossings, sorted along it, pair up in order (a closed ring is crossed an even number of times); a
    line where rounding leaves an odd count is left out."""
    if region is None or region.is_empty:
        return MultiLineString()
    cx, cy = region.centroid.x, region.centroid.y
    r = max(region.bounds[2] - region.bounds[0], region.bounds[3] - region.bounds[1])
    p0, p1 = textures._ring_edges(region)
    segs = []
    for a in angles:
        t = math.radians(a)
        dx, dy = math.cos(t), math.sin(t)
        nx, ny = -dy, dx
        ks = np.arange(-r, r + 1e-9, spacing)
        u0 = (p0[:, 0] - cx) * dx + (p0[:, 1] - cy) * dy
        u1 = (p1[:, 0] - cx) * dx + (p1[:, 1] - cy) * dy
        v0 = (p0[:, 0] - cx) * nx + (p0[:, 1] - cy) * ny
        v1 = (p1[:, 0] - cx) * nx + (p1[:, 1] - cy) * ny
        # per edge, the lines it crosses: k from the first line above its lower end to the last at or below its upper
        lo, hi = np.minimum(v0, v1), np.maximum(v0, v1)
        first = np.searchsorted(ks, lo, side="left")          # half-open as line_hatch: v0 <= k < v1 either way
        last = np.searchsorted(ks, hi, side="left")
        n = np.maximum(last - first, 0)
        if not n.sum():
            continue
        ei = np.repeat(np.arange(len(n)), n)
        li = np.repeat(first, n) + (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n))
        dv = v1[ei] - v0[ei]
        u = u0[ei] + (ks[li] - v0[ei]) * (u1[ei] - u0[ei]) / dv
        order = np.lexsort((u, li))
        li, u = li[order], u[order]
        lines, counts = np.unique(li, return_counts=True)
        odd = lines[counts % 2 == 1]
        if len(odd):
            keep = ~np.isin(li, odd)
            li, u = li[keep], u[keep]
        s, e, line = np.clip(u[0::2], -r, r), np.clip(u[1::2], -r, r), li[0::2]
        ok = e - s >= 0.15                                      # as line_hatch: no specks
        s, e, line = s[ok], e[ok], line[ok]
        ox, oy = cx + nx * ks[line], cy + ny * ks[line]
        segs.append(np.stack([np.column_stack([ox + dx * s, oy + dy * s]),
                              np.column_stack([ox + dx * e, oy + dy * e])], axis=1))
    if not segs:
        return MultiLineString()
    return shapely.multilinestrings(shapely.linestrings(np.concatenate(segs)))


_drawn = {}          # drawn()'s results by their inputs: a build for an edit elsewhere finds its patterns here


def drawn(o, region, focus, draft, sp):
    """(lines, fill, holes, minutes): draw() and its time, kept for the next build with the same settings, area and
    gradient item (every edit builds the whole box again; most leave a pattern as it was). Nothing changes what's
    kept: the geometries are only read."""
    key = (repr(sorted(o.items())), region.wkb if region is not None else None,
           None if focus is None else focus.wkb, bool(draft), repr(sp))
    hit = _drawn.get(key)
    if hit is None:
        lines, fill, holes = draw(o, region, focus, draft)
        hit = (lines, fill, holes, minutes(lines, fill, holes, sp))
        if len(_drawn) > 16:
            _drawn.clear()
        _drawn[key] = hit
    return hit


def _pieces(gs):
    """Polygons out of whatever geometry: the non-empty polygon parts."""
    out = []
    for g in gs:
        if g is None or g.is_empty:
            continue
        if g.geom_type == "Polygon":
            out.append(g)
        elif hasattr(g, "geoms"):
            out.extend(_pieces(list(g.geoms)))
    return out


# ---------------------------------------------------------------- time
def speeds(material_key):
    """{"line": mm/s, "fill": (outline mm/s, scan mm/s, interval mm), "cut": [mm/s per pass]} for a material's layers
    (evlaser.machine), poplar's when the key isn't known."""
    from evlaser import machine as M
    m = M.MATERIALS.get(material_key) or M.MATERIALS["poplar3.6"]
    out = {"line": 133.0, "fill": (133.0, 100.0, 0.22), "cut": [12.5]}
    for index, _name, s in m["layers"]:
        v = dict(s["values"])
        if index == M.LINE:
            out["line"] = v.get("speed", out["line"])
        elif index == M.FILL:
            scan = [dict(x) for mode, x in s.get("sub", []) if mode == "Scan"]
            out["fill"] = (v.get("speed", 133.0), scan[0]["speed"] if scan else 100.0,
                           scan[0]["interval"] if scan else 0.22)
        elif index == M.CUT:
            out["cut"] = [v.get("speed", 12.5)] + [dict(x)["speed"] for mode, x in s.get("sub", []) if mode == "Cut"]
    return out


def minutes(lines, fill, holes, sp):
    """Rough minutes for what a pattern engraves and cuts, as evlaser.geom.job_time counts them (travel left out)."""
    s = lines.length / sp["line"] if not lines.is_empty else 0.0
    if not fill.is_empty:
        line_v, scan_v, interval = sp["fill"]
        s += fill.boundary.length / line_v
        s += _scan_seconds(fill, interval, scan_v)
    if holes:
        length = sum(p.exterior.length for p in holes)
        s += sum(length / v for v in sp["cut"])
    return s / 60.0


def _scan_seconds(g, interval, speed, dy=0.5):
    """evlaser.geom._scan_seconds, one row every dy mm through shapely's vectorised intersection."""
    x0, y0, x1, y1 = g.bounds
    ys = np.arange(y0 + dy / 2, y1, dy)
    if not len(ys):
        return 0.0
    rows = shapely.linestrings([[(x0 - 1, y), (x1 + 1, y)] for y in ys])
    hits = shapely.intersection(rows, g)
    b = shapely.bounds(hits)
    span = np.nansum(b[:, 2] - b[:, 0])
    return float(span) * (dy / interval) / speed * SCAN_OVERSCAN
