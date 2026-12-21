"""TypeTray whose dividers come out a section at a time (.grill/typetray-sections.md).

boxes.py's TypeTray runs every divider the tray's full length, half-lapped where two cross. Here single sections of a
divider can be taken out (in the app: click it in the 3D). A section is the stretch of a divider beside one
compartment, between two crossings or a crossing and an outer wall. What stays of a divider falls into pieces, and
each piece joins what it meets the way TrayLayout joins its walls:
  - where it runs on through a crossing whose other divider also runs on, both keep TypeTray's half-lap slots;
  - where the other divider ends at it, it has finger holes for that one's fingers (a T);
  - where it ends at a divider that runs on, it ends in fingers, into that one's holes;
  - where it ends at a crossing the other divider also ends at, the two make a corner joint (an L: the x piece's
    fingers, the y piece's counterpart);
  - where nothing crosses its end, the end is plain.
The floor, a closed top and the outer walls have finger holes only where a section stands.

The floor and the side walls are drawn mirrored (boxes.py draws only the back so), so each one, engraved side out,
has its holes where the dividers are. boxes.py's turn those parts' engraved side into the box when their holes aren't
symmetric (a section out at an outer wall, or uneven rows or columns): the 3D could only place them mirrored, the face
editor left their faces out and the maker's mark went on the inside of the floor (assembly._turn_not_mirror).

A section is named by its divider and the compartment beside it, both counted from 1: "x2:3" is inner x wall 2 (the
one behind row 2, rows counted from the front) beside column 3 (from the left); "y1:2" is inner y wall 1 (right of
column 1) beside row 2. The parameter `removed` lists the sections taken out, separated by spaces.

Everything else is boxes.py's TypeTray: render() below is its own with the dividers' parts and holes replaced.
"""
import re

from boxes import edges
from boxes.generators import typetray as upstream
from boxes.generators.typetray import FingerHoleEdge, FingerHoleEdgeSettings

_TOKEN = re.compile(r"\b([xy])(\d+):(\d+)\b")


def parse(text):
    """{(kind, wall, section)}, 0-based, from "x2:3 y1:2"."""
    return {(k, int(w) - 1, int(s) - 1) for k, w, s in _TOKEN.findall(text or "")}


def text(removed):
    """The parameter's text for a set of sections, in a fixed order."""
    return " ".join("%s%d:%d" % (k, w + 1, s + 1) for k, w, s in sorted(removed))


def removed_arg(value):
    """argparse type of --removed: the text as given (parsed in render)."""
    return str(value or "").strip()


removed_arg.ui_kind = "dividers"      # the side panel's own row for it (catalog._kind, src/params.ts)


class Grid:
    """Which divider sections stand, for n columns and m rows. x walls 0 .. m-2 (wall i behind row i) have a section
    per column, y walls 0 .. n-2 (wall k right of column k) one per row. Shared with the 3D (assembly.typetray)."""

    def __init__(self, n, m, removed=()):
        self.n, self.m = n, m
        self.removed = {r for r in removed if self._valid(*r)}

    def _valid(self, kind, w, s):
        if kind == "x":
            return 0 <= w < self.m - 1 and 0 <= s < self.n
        return kind == "y" and 0 <= w < self.n - 1 and 0 <= s < self.m

    def x(self, i, c):
        """Does x wall i stand beside column c?"""
        return self._valid("x", i, c) and ("x", i, c) not in self.removed

    def y(self, k, r):
        """Does y wall k stand beside row r?"""
        return self._valid("y", k, r) and ("y", k, r) not in self.removed

    def ys_at(self, i, k):
        """How many arms of y wall k meet x wall i at their crossing (0, 1 or 2)."""
        return self.y(k, i) + self.y(k, i + 1)

    def xs_at(self, i, k):
        """How many arms of x wall i meet y wall k at their crossing (0, 1 or 2)."""
        return self.x(i, k) + self.x(i, k + 1)

    def runs(self, kind, w):
        """[(a, b)]: the pieces of a divider, sections a .. b-1 each."""
        n = self.n if kind == "x" else self.m
        stands = self.x if kind == "x" else self.y
        out, a = [], None
        for s in range(n + 1):
            if s < n and stands(w, s):
                a = s if a is None else a
            elif a is not None:
                out.append((a, s))
                a = None
        return out

    def pieces(self):
        """[(kind, wall, a, b, name)] in drawing order: the x walls front to back, each piece left to right, then the
        y walls left to right, each front to back. A whole divider keeps boxes.py's name ("inner x 2"); the pieces of
        a cut one are numbered ("inner x 2.1", "inner x 2.2")."""
        out = []
        for kind, count in (("x", self.m - 1), ("y", self.n - 1)):
            for w in range(count):
                runs = self.runs(kind, w)
                whole = len(runs) == 1 and runs[0] == (0, self.n if kind == "x" else self.m)
                for p, (a, b) in enumerate(runs):
                    name = "inner %s %d" % (kind, w + 1) + ("" if whole else ".%d" % (p + 1))
                    out.append((kind, w, a, b, name))
        return out


class TypeTray(upstream.TypeTray):
    """Type tray - take single divider sections out"""

    def __init__(self) -> None:
        super().__init__()
        action = self.argparser.add_argument(
            "--removed", action="store", type=removed_arg, default="",
            help="divider sections taken out, e.g. x2:3 (inner x wall 2 beside column 3): click a divider in the 3D")
        own = self.argparser._action_groups[1]._group_actions      # beside the compartment sizes in the side panel
        own.remove(action)
        own.insert(next(i for i, a in enumerate(own) if a.dest == "sy") + 1, action)

    # ---- holes for the dividers, where a section stands
    def xSlots(self):
        """The floor's (and a closed top's) holes for the y walls."""
        t = self.thickness
        posx = -0.5 * t
        for k, x in enumerate(self.sx[:-1]):
            posx += x + t
            posy = 0
            for r, y in enumerate(self.sy):
                if self.grid.y(k, r):
                    self.fingerHolesAt(posx, posy, y)
                posy += y + t

    def ySlots(self):
        """The floor's (and a closed top's) holes for the x walls; drawn from the right."""
        t = self.thickness
        posy = -0.5 * t
        for i, y in enumerate(self.sy[:-1]):
            posy += y + t
            posx = 0
            for c in reversed(range(len(self.sx))):
                if self.grid.x(i, c):
                    self.fingerHolesAt(posy, posx, self.sx[c])
                posx += self.sx[c] + self.thickness

    def _outerHoles(self, sections, stands):
        pos = -0.5 * self.thickness
        for w, s in enumerate(sections[:-1]):
            pos += s + self.thickness
            if stands(w):
                self.fingerHolesAt(pos, 0, min(self.h, self.hi))

    def frontHoles(self):
        self._outerHoles(self.sx, lambda k: self.grid.y(k, 0))

    def backHoles(self):
        self._outerHoles(self.sx, lambda k: self.grid.y(k, len(self.sy) - 1))

    def leftHoles(self):
        self._outerHoles(self.sy, lambda i: self.grid.x(i, 0))

    def rightHoles(self):
        self._outerHoles(self.sy, lambda i: self.grid.x(i, len(self.sx) - 1))

    # ---- compartment labels
    def labelsAt(self, row, a, b):
        """Labels for columns a .. b-1 of labelled wall `row` (the front is row 0 with text_at_front, then the x walls),
        on a wall or piece that starts at column a. Label n * row + c is column c's, as boxes.py counts them; a
        section that's out keeps its number and shows nothing. boxes.py spaces every label by the first column's
        width: here each sits on its own column."""
        size = self.text_size
        texty = self.hi - size - self.text_distance_y
        if self.text_alignment == "center":
            texty -= self.fingerholedepth or 0
        pos = 0.0
        for c in range(a, b):
            k = len(self.sx) * row + c
            w = self.sx[c]
            if k < len(self.textcontent):
                x = pos + {"left": self.text_distance_x, "center": w / 2,
                           "right": w - self.text_distance_x}[self.text_alignment]
                self.text("%s" % self.textcontent[k], x, texty, 0, align=self.text_alignment, fontsize=size,
                          color=upstream.Color.ETCHING)
            pos += w + self.thickness

    # ---- the dividers
    def _piece(self, kind, w, a, b, name):
        """One piece of a divider: sections a .. b-1 of x wall w (columns) or y wall w (rows)."""
        t, hi, g = self.thickness, self.hi, self.grid
        x = kind == "x"
        sections = self.sx if x else self.sy
        count = len(sections)
        lengths, bottom, top = [], [], []
        for s in range(a, b):
            if s > a:                                     # the crossing between section s-1 and s
                arms = g.ys_at(w, s - 1) if x else g.xs_at(s - 1, w)
                lengths.append(t)
                if x:      # x walls take the half-lap from the top
                    bottom.append(edges.CrossingFingerHoleEdge(self, hi) if arms == 1 else "e")
                    top.append(edges.Slot(self, 0.5 * hi) if arms == 2 else "e")
                else:      # y walls from the bottom
                    bottom.append(edges.Slot(self, 0.5 * hi) if arms == 2 else
                                  edges.CrossingFingerHoleEdge(self, hi) if arms == 1 else "e")
                    top.append("e")
            lengths.append(sections[s])
            bottom.append(self._be)
            top.append(self._top_x if x else self._top_y)

        def end(s, outer):
            """The edge at an end of the piece: into an outer wall, or at the crossing beside section s."""
            if outer:
                return self._re if outer == "right" else self._le
            arms = g.ys_at(w, s) if x else g.xs_at(s, w)
            return ("eff" if x else "eFf")[arms]

        right = end(b - 1, "right" if b == count else None)
        left = end(a - 1, "left" if a == 0 else None)
        cb = [lambda: self.labelsAt(w + (1 if self.text_at_front else 0), a, b)] if x else None
        self.rectangularWall(sum(lengths), hi, [edges.CompoundEdge(self, bottom, lengths), right,
                                                edges.CompoundEdge(self, top[::-1], lengths[::-1]), left],
                             callback=cb, move="up", label=name)

    def render(self):
        if self.outside:
            self.sx = self.adjustSize(self.sx)
            self.sy = self.adjustSize(self.sy)
            self.h = self.adjustSize(self.h, e2=False)
            if self.hi:
                self.hi = self.adjustSize(self.hi, e2=False)

        x = sum(self.sx) + self.thickness * (len(self.sx) - 1)
        y = sum(self.sy) + self.thickness * (len(self.sy) - 1)
        h = self.h
        sameh = not self.hi
        hi = self.hi = self.hi or h
        self.grid = Grid(len(self.sx), len(self.sy), parse(self.removed))

        s = FingerHoleEdgeSettings(self.thickness, True,
                                   **self.edgesettings.get("FingerHoleEdge", {}))
        s.wallheight = 0 if self.fingerholes == "none" else self.hi
        p = FingerHoleEdge(self, s)
        self.addPart(p)

        # outer walls
        b = self.bottom_edge
        tl, tb, tr, tf = self.topEdges(self.top_edge)
        self.closedtop = self.top_edge in "fFhŠ"

        ignore_widths = [1, 6]
        if self.top_edge in "ik":
            self.edges[self.top_edge].settings.style = "flush_inset"
            ignore_widths = [1, 3, 4, 6]

        bh = self.back_height if self.top_edge == "e" else 0.0

        self.textcontent = []
        if hasattr(self, "label_text"):
            self.textcontent = self.label_text.splitlines()
        elif self.label_file:
            with open(self.label_file) as f:
                self.textcontent = f.readlines()

        # the dividers' edges
        self._be = "f" if b != "e" else "e"
        self._le = "f" if hi <= h else edges.CompoundEdge(self, "ef", [hi - h, h])
        self._re = "f" if hi <= h else edges.CompoundEdge(self, "fe", [h, hi - h])
        self._top_x = "f" if self.closedtop and sameh else "A"
        self._top_y = "f" if self.closedtop and sameh else "e"

        # x sides

        self.ctx.save()

        # floor (mirrored: see the module's notes)
        if b != "e":
            self.rectangularWall(x, y, "ffYf" if self.handle else "ffff", callback=[self.xSlots, self.ySlots],
                                 move="mirror up", label="bottom")

        # front
        if self.text_at_front:
            frontCBs = [lambda: (self.labelsAt(0, 0, len(self.sx)), self.frontHoles()), None, self.gripHole]
        else:
            frontCBs = [self.frontHoles, None, self.gripHole]

        # finger holes at front wall
        if not self.closedtop and self.fingerholes in ("front", "front-and-back"):
            tf = edges.SlottedEdge(self, self.sx[::-1], "A")

        if bh:
            self.rectangularWall(
                x, h, ["f" if self.handle else b, "f", tf, "f"],
                callback=frontCBs, move="up", label="front")
        else:
            self.rectangularWall(
                x, h, ["f" if self.handle else b, "F", tf, "F"],
                callback=frontCBs, ignore_widths=[] if self.handle else ignore_widths,
                move="up", label="front")

        # inner x walls
        for piece in self.grid.pieces():
            if piece[0] == "x":
                self._piece(*piece)

        # back

        # finger holes at back wall
        if not self.closedtop and self.fingerholes in ("back", "front-and-back"):
            tb = edges.SlottedEdge(self, self.sx[::-1], "A")

        if bh:
            self.rectangularWall(x, h + bh, [b, "f", tb, "f"],
                                 callback=[self.backHoles],
                                 ignore_widths=[],
                                 move="mirror up", label="back")
        else:
            self.rectangularWall(x, h, [b, "F", tb, "F"],
                                 callback=[self.backHoles],
                                 ignore_widths=ignore_widths,
                                 move="mirror up", label="back")

        # top / lid
        if self.closedtop and sameh:
            e = "FFFF" if self.top_edge == "f" else "ffff"
            self.rectangularWall(x, y, e, callback=[
                self.xSlots, self.ySlots], move="up", label="top")
        else:
            self.drawLid(x, y, self.top_edge)
        self.lid(x, y, self.top_edge)

        self.ctx.restore()
        self.rectangularWall(x, hi, "ffff", move="right only")

        # y walls

        # outer walls - left/right (mirrored: see the module's notes)

        if bh:
            self.trapezoidSideWall(
                y, h, h + bh, [b, "h", "e", "h"],
                radius=self.radius, callback=[self.leftHoles, ],
                move="mirror up", label="left side")
            self.trapezoidSideWall(
                y, h + bh, h, [b, "h", "e", "h"], radius=self.radius,
                callback=[self.mirrorX(self.rightHoles, y), ],
                move="mirror up", label="right side")
        else:
            self.rectangularWall(
                y, h, [b, "f", tl, "f"], callback=[self.leftHoles, ],
                ignore_widths=[6] if self.handle else [1, 6],
                move="mirror up", label="left side")
            self.rectangularWall(
                y, h, [b, "f", tr, "f"],
                callback=[self.mirrorX(self.rightHoles, y), ],
                ignore_widths=[1] if self.handle else [1, 6],
                move="mirror up", label="right side")

        # inner y walls
        for piece in self.grid.pieces():
            if piece[0] == "y":
                self._piece(*piece)

    def app_attrs(self):
        """For the 3D (capture._attrs): the sections that are out, as [kind, wall, section] (0-based)."""
        return {"removed": [list(r) for r in sorted(self.grid.removed)]}

    def app_params(self):
        """Parameters as this render used them (capture.render -> info["params"]): sections that no longer exist
        (fewer columns or rows) are dropped, so they don't come back with the columns."""
        return {"removed": text(self.grid.removed)}
