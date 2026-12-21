# Grill: patterns on a box's surface
Date: 2026-12-21

## Intent
Fill a surface of a box with a pattern (grid tiling, hex, Voronoi, and DeviceWizard's line patterns), engraved as
lines, hatched or filled, or cut out. Decorative first; speaker grilles later. A face-editor item like text and holes,
and in the end a pattern that wraps the closed box as one surface. Worked through on the CANVAS STARTER KIT shoebox.

## Constraints
- superboxespy is public GPLv3, DeviceWizard is private with no licence: DW's pattern code is never copied in.
- eVlaser: FILL is for small accents, so a filled pattern shows its time; the test sheet comes first for anything
  cut that hasn't been measured (the web between cut cells).
- The face editor's rules hold: anchors, the free area (thickness + 1.5 mm off joints and slots), red when it can't go.
- Nothing raises a window (global CLAUDE.md).

## Key decisions
- Decision: **decorative first**, cutouts for speaker grilles later. Reason: Samuel's first use is a decorated box.
- Decision: a pattern is **a shape placed on a face, the whole pane by default**. A pane is a part of the face's free
  area: a divider's slots through a face split it (TypeTray's front 3 panes, HobbyCase's back 18), and the pattern stops
  at the division. Alternatives: the whole face only; filling text or logo outlines with a pattern.
- Decision: a pattern **fills the pane it's dropped in**, with a switch **Every pane** that lays one field over all of
  them, continuous under the divider bands. Alternatives: one pane only, every pane only.
- Decision: a pattern **follows its pane** when the box changes size, until its corner is dragged; then it's a fixed
  shape anchored like any item. Alternatives: fixed from the drop, insets from the pane's edges.
- Decision: styles **Line, Hatch, Fill, Cut** per item. Fill shows its minutes (amber above a limit) and never refuses.
  Reason: a whole lid at FILL is 20-40 min, at hatch ~6, at line ~2; hatch and fill look different, so it's per box.
  Alternatives: real FILL always; FILL only up to an accent's size (the logo rule).
- Decision: cells and the **web** between them. Fill and Hatch darken the cells, **Invert** the web; one **web width**
  for all styles (Line at 0: one shared line per edge; above 0 each cell outlined). Alternatives: cells only, web only.
- Decision: kinds **Grid** (row shift makes bricks), **Hex**, **Voronoi** (evenness from random to near-honeycomb), with
  DW's **size gradient**, **stamps in the cells** (a library symbol or logo per cell, the tiler's mirror and turn),
  **jitter** from a stored seed, and DW's **line patterns** (hatch and waves, flow lines, vortex). Alternatives: the
  Escher tessellation (left out).
- Decision: DW's ideas are **rewritten from the ideas**, not copied. Alternatives: copy and adapt (publishes DW code
  under GPL); a shared package.
- Decision: line patterns take **Line, Hatch, Fill** (lines thickened to a line width, start to end); **Cut as slots
  waits for the grille** step. Alternative: slots now.
- Decision: **cell Cut now**, at least 2 mm web (HOLE_WEB), **Whole cells only** on by default for Cut, and a **web test
  sheet first** (hex and Voronoi at webs 1.5 / 2 / 2.5 / 3 mm). Alternative: every cut waits for the grille.
- Decision: a pattern keeps a **halo round every item** on it (the item's drawing grown by the pattern's margin); an
  item's switch **Box around it** clears a rectangle instead. Holes, notches and the maker's mark always get a clearing,
  a cut pattern at least the web. Alternative: running under the items.
- Decision: **no presets**. Alternatives: house looks plus saved ones in the folder beside materials.json.
- Decision: a pattern can be **linked across the whole box** (a net), not copied face to face. Voronoi and Grid wrap
  every edge (Voronoi's seeds on the box's surface, distances along it; the grid lined up with the edges, 270 degrees
  being three right angles); Hex and the line patterns **seam at the back** (the back's vertical corners and the back
  edges of top and bottom), continuous everywhere seen from the front. Alternatives: the four walls as a band; faces
  picked by hand; copy and paste between faces.
- Decision: the wrap lies on **the closed box's visible surface**: the over-the-top lid's rims are engraved, so it runs
  wall, rim, lid top; what a rim covers stays bare. Alternatives: rims bare (a plain band); walls engraved under the rims
  too.
- Decision: the **gradient** runs **along a direction** (DW's: an angle, start and end size) **or toward an item** (by
  distance from it: stones crowding round the title's halo), one switch, one start and end size and a curve.
- Decision: **three slices**, each cut before the next. Alternatives: everything then one cut; the wrap first.
  1. Grid, Hex, Voronoi on one face; Line, Hatch, Fill, Cut; Invert, web width; panes and Every pane; the halos; the
     gradient (both modes); the time per item. The web test sheet, then the CANVAS lid (Voronoi, hatched, the title in
     a halo, stones shrinking toward it) and one wall with a hex lattice cut out.
  2. Stamps, jitter and seed, the line patterns.
  3. The wrap over the closed box's visible surface.
- Decision: **done (slice 1)** when on the CANVAS shoebox the halo reads cleanly round the title, the hatched cells are
  even with no scorching where hatch meets a cell edge, the cut webs hold, and the app's time is within ~20 % of
  LightBurn's preview.

## Defaults set without asking
- A **Pattern** button in the face toolbar beside Text, Library, SVG and Hole; its settings in the item bar.
- A new pattern: Voronoi, 10 mm cells, Line, web 0 (the cobbles look, ~2 min a lid). Switching to Cut raises the web
  to at least 2 mm.
- A row of slots is a division even where its clearings don't join (TrayLayout's floor): the gaps along the row close.
- Cut cells become part of the part (with_holes), kerf as for holes, so the 3D, the sheets and the mark see them;
  cells too small for the web are left out, never healed. Cut goes on outside faces only (it goes through), engraving
  on inside faces too.
- Hatch is the face editor's (0.8 mm, +-45 degrees). Jitter and Voronoi seeds come from the item's stored seed through
  a small hash PRNG of our own, so a pattern never moves between exports or Python versions; **Shuffle** draws a new
  seed.
- While a slider is dragged the pattern draws as lines only; hatch and fill follow on release.

## Progress
- 2026-12-21, slice 1 built (not cut yet): `python/superboxes/patterns.py` (cells, styles, gradient, a vectorised
  hatch, a small cache keyed by the options and the area), `faces.py` (panes from the divisions, halos, cut cells
  as holes), the editor's Pattern bar, `tests/test_patterns.py`, `scripts/pattern_web_test.py`. Test cuts written:
  `C:\Projects\Laser lightburn\PATTERN WEB TEST\` and `C:\Projects\Laser lightburn\CANVAS STARTER KIT patterns\`.
- Defaults set while building:
  - The halo is the item's silhouette (its counters and closed line loops filled), grown by the margin, gaps up to
    about twice the margin bridged, and what that closes in (a Λ on a rule) filled. Open bowls keep the pattern.
  - A division is where a part reaches into the face's material from inside (a divider's tabs); the pane boundary
    runs a keep-out round it, so a pattern also stops where the slots leave gaps.
  - The maker's mark is placed before the cut cells, on the plain face; then the cells it would sit on are left out.
    An engraved pattern is cut back round the mark the same way.
  - A pattern's time is the sheets' own estimate: LINE at the line speed, FILL by scanlines with 1.4 overscan.
  - In Pyodide a CANVAS-lid hatch with a gradient builds in about 0.5 s; an unchanged pattern comes from the cache.
- 2026-12-21, the web test made a booklet (the user): a cover with the eatingVoltage logo (the plain one of the two
  in `eatingVoltage logo.lbrn2`), every page 80 x 56 with a 12 mm binding strip at the left, two Ø5 cord holes in it
  (a quarter of the page from the top and the bottom), each split across X so its dropout falls in halves.
- Known, not ours: TrayLayout's export trips an edge assertion (a part at x 2.2 < 3) on HEAD already.

## Surfaced assumptions
- The free area already splits at divider slots (checked on every type, 2026-12-21): panes come almost free.
- A flat pattern can't close round a box's corners (270 degrees): some kinds must seam somewhere.
- The lid's rims aren't faces today (each role takes the biggest part), so the wrap needs the visible surface.
- DW's gradient (D-217) is along a direction only; "toward an item" is new here (DW rejected it for its plates).

## Open questions
- The web a cut lattice needs in 3.7 poplar (and 4.2 oak): the web test sheet decides.
- What a stamp means in Hatch, Fill and Cut (slice 2).
- How a wrapped pattern is edited in the editor (which tab holds it, how its seams show) (slice 3).
- Whether "toward an item" carries across the wrap's edges (slice 3).

## Out of scope
- Presets; copy and paste between faces.
- Slots, open area, a round field centred on a speaker: the grille step.
- The Escher tessellation; DW's code.
