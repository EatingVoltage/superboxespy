"""SpiceRack: a wall-hung rack for one row of jars, built like TypeTray (.grill/spice-rack.md).

A floor, a low lip at the front, a taller back with screw holes, and side walls and dividers that slope from just
above the top cord at the front up to the back's full height. Rubber cords run through a hole in every side wall and
divider, just behind the lip, and are knotted outside the side walls; the jars go in from above, behind the cords.

The joints are TypeTray's: walls stand on the floor's fingers ("h" bottom edges), the lip and the back take the side
walls in corner joints (F / f), so the back's outside is one flat face against the wall, and the dividers put their
fingers into the floor, the lip and the back. All sizes are inside: the slots' clear widths, the depth from the lip
to the back, heights from the floor the jars stand on.

Every part is drawn as seen from outside the finished rack (the 3D places them turned, never mirrored): the left side
with the back on its left, the right side and the dividers with the front on their left, the back from behind.
"""
import math

from boxes import Boxes, argparseSections, edges

CORD_PLAY = 0.5        # hole = cord + this: the cord threads without a fight, a knot (about 3 x the cord) can't pass
HOLE_WEB = 3.0         # wood between a cord hole and the divider's front edge (the side walls have t more)
CORD_MARGIN = 8.0      # the side walls' and dividers' front edge stands this far above the top cord
SCREW_FROM_TOP = 12.0  # the screw holes' centres, below the back's top edge
SCREW_FROM_SIDE = 8.0  # ... and from the side walls' inside: a Ø8 pan head keeps 4 mm to the side wall, and a round
                       # jar, which only touches the back in its middle, clears the head (it stands ~3 mm out)


def cord_hole(cord):
    return cord + CORD_PLAY


def cord_y(cord):
    """Where the cords run: the centre of their holes behind the lip's inner face (world Y)."""
    return HOLE_WEB + cord_hole(cord) / 2


def front_height(cords, cord, lip):
    """Height of the side walls' and dividers' front edge above the floor."""
    return max(lip, max(cords) + CORD_MARGIN if cords else lip)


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

    def slopedWall(self, x, h0, h1, edges="eeee", ignore_widths=(), callback=None, move=None, label=""):
        """rectangularWall with a sloped top: h0 high at the left (u = 0), h1 at the right. Edges (bottom, right, top,
        left), ignore_widths and the callbacks as in rectangularWall; the top edge is drawn along the slope. Callback
        0 fires at the inner corner of the bottom edge, burn included, as rectangularWall's does."""
        edges = [self.edges.get(e, e) for e in edges]
        edges += edges
        overallwidth = x + edges[-1].spacing() + edges[1].spacing()
        overallheight = max(h0, h1) + edges[0].spacing() + edges[2].spacing()
        if self.move(overallwidth, overallheight, move, before=True):
            return
        if 7 not in ignore_widths:
            self.moveTo(edges[-1].spacing())
        self.moveTo(0, edges[0].margin())
        a = math.degrees(math.atan2(h1 - h0, x))
        for i, length in enumerate((x, h1, math.hypot(x, h1 - h0), h0)):
            self.cc(callback, i, y=edges[i].startWidth() + self.burn)
            e1, e2 = edges[i], edges[i + 1]
            if 2 * i - 1 in ignore_widths or 2 * i - 1 + 8 in ignore_widths:
                length += edges[i - 1].endWidth()
            if 2 * i in ignore_widths:
                length += edges[i + 1].startWidth()
                e2 = self.edges["e"]
            if 2 * i + 1 in ignore_widths:
                e1 = self.edges["e"]
            if i == 2:
                self.corner(a)
            edges[i](length)
            if i == 2:
                self.corner(-a)
            self.edgeCorner(e1, e2, 90)
        self.move(overallwidth, overallheight, move, label=label)

    # ------------------------------------------------------------------ drawing
    def render(self):
        t = self.thickness
        slots, y, lip, hb = self.slots, self.y, self.lip, self.back
        cords = sorted(c for c in self.cords if c > 0)
        if not slots or y <= 0 or lip <= 0 or hb <= 0:
            raise ValueError("the slots, the depth, the lip and the back need a size")
        x = sum(slots) + t * (len(slots) - 1)
        hf = front_height(cords, self.cord, lip)
        r = cord_hole(self.cord) / 2
        if cords and cords[0] - r < 2.0:
            raise ValueError("a cord at %g mm is too close to the floor" % cords[0])
        cy = cord_y(self.cord)
        divs = self.dividers()
        b = "h"
        sw = self.edges[b].startWidth()          # the walls reach this far below the floor's top

        def cord_holes(u_of_y):
            def draw():
                for c in cords:
                    self.hole(u_of_y(cy), c, d=2 * r)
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
        # lip: seen from the front
        self.rectangularWall(x, lip, [b, "F", "e", "F"], ignore_widths=[1, 6], callback=[holes(divs, lip)],
                             move="right", label="front")
        # back: seen from behind, so the left of the drawing is the rack's right
        self.rectangularWall(x, hb, [b, "F", "e", "F"], ignore_widths=[1, 6],
                             callback=[lambda: (holes([x - d for d in divs], hb)(), screws())],
                             move="right", label="back")
        # side walls: below the lip a corner joint with it, above it flush with the lip's outside
        up = edges.CompoundEdge(self, "fE", [lip + sw, hf - lip])
        down = edges.CompoundEdge(self, "Ef", [hf - lip, lip + sw])
        self.slopedWall(y, hb, hf, [b, up, "e", "f"], ignore_widths=[1, 6],
                        callback=[cord_holes(lambda v: y - v)], move="right", label="left side")
        self.slopedWall(y, hf, hb, [b, "f", "e", down], ignore_widths=[1, 6],
                        callback=[cord_holes(lambda v: v)], move="right", label="right side")
        # dividers: fingers into the floor, the lip and the back; above the lip flush with its inside
        front = edges.CompoundEdge(self, "ef", [hf - lip, lip])
        for k in range(len(divs)):
            self.slopedWall(y, hf, hb, ["f", "f", "e", front], callback=[cord_holes(lambda v: v)],
                            move="right", label="divider %d" % (k + 1))
