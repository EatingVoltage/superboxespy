"""SpiceRack: a wall-hung rack for one row of jars, built like TypeTray (.grill/spice-rack.md).

A floor, a low lip at the front, a taller back with screw holes, and side walls and dividers whose outline is one curve:
from the back's top an S sweeps down and rolls over the front top (just above the top cord) as a nose, then runs down
the front, a little in front of the lip, to the bottom, where the corner is chamfered (the dividers leave the front
under the lowest cord in an S that ends flush with the lip's front face, and sit on the lip's top behind it). Rubber
cords run through a hole in every side wall and divider, right over the lip, and are knotted outside the side walls;
the jars go in from above, behind the cords.

The joints are TypeTray's: walls stand on the floor's fingers ("h" bottom edges), the back takes the side walls in
corner joints (F / f), so its outside is one flat face against the wall, the lip puts its fingers through holes in the
side walls (which reach in front of it, to hold the cords), and the dividers put theirs into the floor, the lip and
the back. All sizes are inside: the slots' clear widths, the depth from the lip to the back, heights from the floor
the jars stand on.

Every part is drawn as seen from outside the finished rack (the 3D places them turned, never mirrored): the left side
with the back on its left, the right side and the dividers with the front on their left, the back from behind. The
side walls and the dividers share one outline above the lowest cord, so their noses line up.

World coordinates here, as in the 3D: Y from the lip's inside (where the jars stand) to the back, negative in front;
Z up from the floor's top.
"""
import math

from shapely.geometry import LineString, Point, Polygon

from boxes import Boxes, argparseSections, edges

CORD_PLAY = 0.5        # hole = cord + this: the cord threads without a fight, a knot (about 3 x the cord) can't pass
HOLE_WEB = 3.0         # wood between a cord hole and any edge of its wall
CORD_MARGIN = 8.0      # the nose's top stands this far above the top cord
CHAMFER_WEB = 1.5      # wood the bottom chamfer leaves to the lip's and the floor's finger holes
SCREW_FROM_TOP = 12.0  # the screw holes' centres, below the back's top edge
SCREW_FROM_SIDE = 8.0  # ... and from the side walls' inside: a Ø8 pan head keeps 4 mm to the side wall, and a round
                       # jar, which only touches the back in its middle, clears the head (it stands ~3 mm out)


def cord_hole(cord):
    return cord + CORD_PLAY


def cord_y(cord):
    """Where the cords run (world Y of their holes' centres): over the lip, the cord's back on the lip's inside, so it
    lies against the jars' front."""
    return -cord / 2


def front_line(reach, cord):
    """World Y of the side walls' and dividers' front, under the nose: `reach` in front of the lip's inside (the
    finger-hole edge's width, so the lip's holes keep their wood), more if the cord holes need it."""
    return min(-reach, cord_y(cord) - cord_hole(cord) / 2 - HOLE_WEB)


def fit_front(front, cords, cord, curve):
    """The front line pushed forward until the nose, rolling over the top cord, keeps HOLE_WEB of wood round every
    cord hole: a bigger nose (or thicker cord) makes wider side walls. `curve` is profile()'s arguments after the
    front. Gives `front` back unchanged when it's clear already, or when no front would do (check_cords says why)."""
    yc, need = cord_y(cord), cord_hole(cord) / 2 + HOLE_WEB

    def clear(f):
        line = LineString(profile(f, *curve))
        return all(line.distance(Point(yc, c)) >= need for c in cords)
    far = front - 4 * curve[3] - 20
    if not cords or clear(front) or not clear(far):
        return front
    for _ in range(40):
        mid = (front + far) / 2
        front, far = (mid, far) if not clear(mid) else (front, mid)
    return far


def front_height(cords, cord, lip):
    """Height of the nose's top above the floor: the side walls' and dividers' front top."""
    return max(lip, max(cords) + CORD_MARGIN if cords else lip)


def _bezier(p0, p1, p2, p3, n):
    """n + 1 points along a cubic Bezier, both ends included."""
    out = []
    for k in range(n + 1):
        u = k / n
        a, b, c, d = (1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


KAPPA = 0.5523         # a cubic's handle for a quarter circle


def profile(front, y, hf, hb, nose, overhang, front_angle, back_angle, fullness):
    """The top of the side walls and dividers as world points (Y, Z), from the front line `nose` below the front top
    up to the back's top (y, hb); below its first point the front runs straight down.

    Two cubics. The nose: from the front line heading straight up, out in front of it by `overhang`, over to its top
    N, `nose` behind the front line at the front top, leaving N at `front_angle` (0 level, 90 straight up). The S: from
    N to the back's top, arriving at `back_angle` (0 level, 90 straight up), each handle `fullness` of the distance
    between them."""
    zj = hf - nose
    J, N, B = (front, zj), (front + nose, hf), (y, hb)
    af, ab = math.radians(front_angle), math.radians(back_angle)
    dfa = (math.cos(af), math.sin(af))
    p1 = (front, zj + KAPPA * nose)

    def nose_curve(k):
        return _bezier(J, p1, (N[0] - k * dfa[0], N[1] - k * dfa[1]), N, 24)

    # the handle into N that puts the nose's front `overhang` ahead of the front line (more handle, more nose); a
    # quarter round when there's no overhang, or when the front angle can't make one (leaving N straight up, say)
    ahead = lambda k: front - min(f for f, _z in nose_curve(k))
    k = KAPPA * nose
    lo, hi = k, 4 * nose + 20 * overhang + 10
    if overhang > 0 and ahead(hi) >= overhang:
        for _ in range(50):
            k = (lo + hi) / 2
            lo, hi = (k, hi) if ahead(k) < overhang else (lo, k)
    pts = nose_curve(k)
    L = math.hypot(B[0] - N[0], B[1] - N[1]) * fullness
    pts += _bezier(N, (N[0] + L * dfa[0], N[1] + L * dfa[1]),
                   (B[0] - L * math.cos(ab), B[1] - L * math.sin(ab)), B, 48)[1:]
    return pts


def divider_front(front, zj, lip, cords, cord, t):
    """The dividers' front under the nose, world (Y, Z) from the front line to the lip's inside top corner: an S,
    straight down at both ends, from the front line to the lip's front top edge, so it runs on into the lip's front
    face, then along the lip's top (the divider sits on it) to its inside, where the divider's joint with the lip
    goes down. The S starts (below a straight bit of the front line) where the lowest cord hole's wood ends, or at
    the nose; both handles are half its height."""
    z1 = max(lip + 0.5, min([zj] + [c - cord_hole(cord) / 2 - HOLE_WEB for c in cords]))
    k = (z1 - lip) / 2
    return _bezier((front, z1), (front, z1 - k), (-t, lip + k), (-t, lip), 48) + [(0.0, lip)]


class SpiceRack(Boxes):
    """Spice rack: one row of jars behind a lip, held by rubber cords"""

    description = ("Hangs on a wall by two screws through the taller back. The cords are threaded through the side "
                   "walls and dividers and knotted outside the side walls.")

    ui_group = "Shelf"

    def __init__(self) -> None:
        Boxes.__init__(self)
        self.addSettingsArgs(edges.FingerJointSettings, surroundingspaces=0.5)
        self.argparser.add_argument(
            "--slots", action="store", type=argparseSections, default="57*6",
            help="clear widths of the slots, left to right, in mm (a divider between each two)")
        self.argparser.add_argument(
            "--y", action="store", type=float, default=57.0,
            help="clear depth of the slots, from the lip to the back, in mm")
        self.argparser.add_argument(
            "--lip", action="store", type=float, default=20.0,
            help="height of the lip at the front, above the floor, in mm")
        self.argparser.add_argument(
            "--cords", action="store", type=argparseSections, default="40:60",
            help="heights of the rubber cords above the floor, in mm: one row of holes each")
        self.argparser.add_argument(
            "--cord", action="store", type=float, default=3.0,
            help="diameter of the rubber cord in mm; the holes are 0.5 mm wider")
        self.argparser.add_argument(
            "--back", action="store", type=float, default=120.0,
            help="height of the back above the floor, in mm")
        self.argparser.add_argument(
            "--screw", action="store", type=float, default=4.5,
            help="diameter of the two screw holes in the back, in mm (0 for none)")
        self.argparser.add_argument(
            "--front_angle", action="store", type=float, default=0.0,
            help="side curve: the direction it leaves the nose toward the back, in degrees (0 level, 90 straight up)")
        self.argparser.add_argument(
            "--back_angle", action="store", type=float, default=0.0,
            help="side curve: the direction it meets the back's top, in degrees (0 level, 90 straight up)")
        self.argparser.add_argument(
            "--fullness", action="store", type=float, default=0.5,
            help="side curve: how far its handles reach, as part of the way from the nose to the back (0.33 is soft)")
        self.argparser.add_argument(
            "--overhang", action="store", type=float, default=0.0,
            help="side curve: how far the nose stands out in front of the front below it, in mm")
        self.argparser.add_argument(
            "--nose", action="store", type=float, default=10.0,
            help="side curve: size of the nose rolling over the front top, in mm")
        self.argparser.add_argument(
            "--chamfer", action="store", type=float, default=3.5,
            help="the side walls' bottom front corner, cut off at 45 degrees: its legs in mm (0 for none)")

    # ------------------------------------------------------------------ geometry
    def dividers(self):
        """Centre of each divider, from the inside of the left wall (world X)."""
        t, out, pos = self.thickness, [], 0.0
        for s in self.slots[:-1]:
            pos += s
            out.append(pos + t / 2)
            pos += t
        return out

    def screw_xs(self, x):
        """The screw holes' centres (world X): in the corners of the outer slots, beside the side walls, where a round
        jar leaves room behind it (a centred screw head stopped any jar taller than the screws from sitting back)."""
        return [SCREW_FROM_SIDE, x - SCREW_FROM_SIDE]

    def _trace(self, pts, heading, end_heading):
        """Straight lines through pts (the turtle stands on pts[0], heading `heading`), turning at every point, then
        turned to `end_heading`. The turns are boxes.py corners, so the burn follows the line."""
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            d = math.hypot(u1 - u0, v1 - v0)
            if d < 1e-6:
                continue
            a = math.degrees(math.atan2(v1 - v0, u1 - u0))
            self.corner((a - heading + 180) % 360 - 180)
            self.edge(d)
            heading = a
        self.corner((end_heading - heading + 180) % 360 - 180)

    def profileWall(self, x, bottom, right, left, h_right, h_left, path, ignore_widths=(), callback=None, move=None,
                    label=""):
        """A wall whose outline is a drawn path but for its joints: the bottom edge (u 0..x), and a right and a left
        edge (h_right / h_left high), either of which may be None, the path then covering that side too. `path` runs
        counter-clockwise, points (u, v) in the frame, from the right edge's top (or the bottom edge's end) to the left
        edge's top (or the bottom edge's start). ignore_widths for the bottom corners (1, 6, 7) and callback 0 as in
        rectangularWall: it fires at the inner corner of the bottom edge, burn included."""
        get = lambda e: None if e is None else self.edges.get(e, e)
        bottom, right, left = get(bottom), get(right), get(left)
        sb = bottom.startWidth()
        us, vs = [u for u, _v in path], [v for _u, v in path]
        lsp, rsp = (left.spacing() if left else 0.0), (right.spacing() if right else 0.0)
        extra_l, extra_r = max(0.0, -min(us) - lsp), max(0.0, max(us) - x - rsp)
        overallwidth = x + lsp + rsp + extra_l + extra_r
        overallheight = max([h_right or 0.0, h_left or 0.0] + vs) + bottom.spacing()
        if self.move(overallwidth, overallheight, move, before=True):
            return
        if 7 not in ignore_widths:
            self.moveTo(lsp + extra_l)
        self.moveTo(0, bottom.margin())
        self.cc(callback, 0, y=sb + self.burn)
        bottom(x + (left.endWidth() if left and 7 in ignore_widths else 0.0))
        if right is not None:
            self.edgeCorner(self.edges["e"] if 1 in ignore_widths else bottom, right, 90)
            right(h_right + (bottom.endWidth() if 1 in ignore_widths else 0.0))
            start, heading = (x + right.endWidth(), h_right), 90
        else:
            start, heading = (x, -sb), 0
        if left is not None:
            end, end_heading = (-left.startWidth(), h_left), 270
        else:
            end, end_heading = (0.0, -sb), 0
        self._trace([start] + list(path) + [end], heading, end_heading)
        if left is not None:
            left(h_left + (bottom.startWidth() if 6 in ignore_widths else 0.0))
            self.edgeCorner(left, self.edges["e"] if 6 in ignore_widths else bottom, 90)
        self.move(overallwidth, overallheight, move, label=label)

    # ------------------------------------------------------------------ drawing
    def render(self):
        t = self.thickness
        slots, y, lip, hb = self.slots, self.y, self.lip, self.back
        cords = sorted(c for c in self.cords if c > 0)
        if not slots or y <= 0 or lip <= 0 or hb <= 0:
            raise ValueError("the slots, the depth, the lip and the back need a size")
        x = sum(slots) + t * (len(slots) - 1)
        b = "h"
        sw = self.edges[b].startWidth()          # the walls reach this far below the floor's top
        hf = front_height(cords, self.cord, lip)
        r = cord_hole(self.cord) / 2
        yc = cord_y(self.cord)
        if not 0 < self.nose < hf - lip:
            raise ValueError("the nose needs to fit between the lip (%g mm) and the front top (%g mm)" % (lip, hf))
        if not 0.01 <= self.fullness <= 2:
            raise ValueError("the side curve's fullness goes from 0.01 to 2")
        curve = (y, hf, hb, self.nose, max(0.0, self.overhang), self.front_angle, self.back_angle, self.fullness)
        # the side walls reach in front of the lip as far as below the floor, more for thick cords and big noses
        front = fit_front(front_line(sw, self.cord), cords, self.cord, curve)
        prof = profile(front, *curve)
        s_front = divider_front(front, prof[0][1], lip, cords, self.cord, t)
        self.check_cords([(0.0, 0.0)] + s_front[::-1] + prof + [(y, 0.0)], cords, yc, r)
        cham = max(0.0, self.chamfer)
        most = sw - t - front - CHAMFER_WEB * math.sqrt(2)      # where it would come too close to the joints
        if cham > most:
            raise ValueError("the bottom chamfer reaches the lip's and the floor's joints: %.1f mm at most" % most)
        divs = self.dividers()

        # the outlines, world (Y, Z), from the back's top round the front: the side walls' down to the bottom line
        # under the floor (chamfered at the front), the dividers' in an S down to the lip's front face
        over = list(reversed(prof))
        bottom_front = [(front, -sw + cham), (front + cham, -sw)] if cham > 0 else [(front, -sw)]
        side_path = over + bottom_front
        divider_path = over + s_front

        def wall_holes(u_of_y, lip_holes):
            def draw():
                for c in cords:
                    self.hole(u_of_y(yc), c, d=2 * r)
                if lip_holes:                    # the lip's fingers, through the side wall
                    self.fingerHolesAt(u_of_y(-t / 2), 0, lip, 90)
            return draw

        def holes(us, length):
            def draw():
                for u in us:
                    self.fingerHolesAt(u, 0, length, 90)
            return draw

        def screws():
            if self.screw > 0:
                for sx in self.screw_xs(x):
                    self.hole(x - sx, hb - SCREW_FROM_TOP, d=self.screw)

        # floor: seen from below, the back at the bottom of the drawing (v = 0)
        self.rectangularWall(x, y, "ffff", callback=[holes(divs, y)], move="right", label="bottom")
        # lip: seen from the front, its fingers through the side walls
        self.rectangularWall(x, lip, [b, "f", "e", "f"], callback=[holes(divs, lip)], move="right", label="front")
        # back: seen from behind, so the left of the drawing is the rack's right
        self.rectangularWall(x, hb, [b, "F", "e", "F"], ignore_widths=[1, 6],
                             callback=[lambda: (holes([x - d for d in divs], hb)(), screws())],
                             move="right", label="back")
        # side walls: the left one has the front on its right (u = y - Y), the right one on its left (u = Y)
        self.profileWall(y, b, None, "f", None, hb, [(y - Y, Z) for Y, Z in reversed(side_path)], ignore_widths=[6],
                         callback=[wall_holes(lambda Y: y - Y, True)], move="right", label="left side")
        self.profileWall(y, b, "f", None, hb, None, side_path, ignore_widths=[1],
                         callback=[wall_holes(lambda Y: Y, True)], move="right", label="right side")
        # dividers: fingers into the floor, the lip and the back; above the lip the side walls' outline
        for k in range(len(divs)):
            self.profileWall(y, "f", "f", "f", hb, lip, divider_path, callback=[wall_holes(lambda Y: Y, False)],
                             move="right", label="divider %d" % (k + 1))

    @staticmethod
    def check_cords(outline, cords, yc, r):
        """Every cord hole keeps HOLE_WEB of wood to the dividers' outline (the side walls have more): above their S
        onto the lip, behind the front, under the curve. Refused otherwise, with what to change."""
        outline = Polygon(outline)
        for c in cords:
            hole = Point(yc, c)
            if not outline.contains(hole) or outline.exterior.distance(hole) < r + HOLE_WEB - 1e-6:
                raise ValueError("the cord at %g mm needs %g mm of wood round its holes: keep it %g mm above the lip "
                                 "and clear of the side curve (a smaller nose, other angles)"
                                 % (c, HOLE_WEB, r + HOLE_WEB))
