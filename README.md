# superboxes

boxes.py as a local web app for the Falcon2: sliders, live 2D sheets, 3D preview with an overlap check,
A3 packing, saved boxes, and LightBurn files straight in your layers (or SVG).

boxes.py itself runs unchanged inside the browser (Pyodide, Python 3.14), pinned to upstream commit `b82a6c9`
(2026-10-11). Nothing leaves your machine: the app is served from `localhost` and works offline.

> **Very early state of development.** Built around one laser (a Creality Falcon2), and it changes daily.
> Expect bugs, missing pieces and changes that break saved boxes. Check every part before you cut it.

## Start

Double-click **`start.bat`**. It serves the app on `http://localhost:5198` and opens it in its own Chrome window
(Edge if there's no Chrome). The first start builds the app, which needs Node.js and Python.

**Start menu:** after the first build, run `powershell -ExecutionPolicy Bypass -File scripts\add-to-start-menu.ps1`
once. The **superboxes** entry starts the app without a console window. The server keeps running in the background,
and starting the entry again opens another window on it.

**File ▾ › Pick folder…** once, e.g. `C:\Projects\Laser lightburn`. From then on every export goes to
`<folder>/<box name>/`: the LightBurn project (one page per sheet), the `.svg` sheets and the box's `.sbox`. The measured material
values go to `<folder>/materials.json`. The chip beside the box name says where files go ("in Laser lightburn").
Chrome and Edge can do this out of the box. **Brave can't until you enable `brave://flags/#file-system-access-api`.**
Without a folder, files are downloaded instead (several as a zip).

## Before the first real box: calibrate

The burn (kerf correction) for 3.6 poplar has never been measured. The app says **unconfirmed** in red until it has.

1. **Calibrate…** (side panel, under the material) **→ Get 00a kerf test.** Two strips of ten 10 mm bars, one along
   X and one along Y. About a minute of cutting. The calibration fills the work area; **← Back to the box** or Esc
   returns.
2. Push each strip's 10 bars tightly together, end to end, and measure the total length with calipers. Measure the
   sheet thickness in three spots. Enter all three and press **Save measurements**. kerf = (100 − length) / 10.
3. **Get 00b fit comb.** Six values, one step more on the tight side. Each value has three plates: **A** fingers,
   **B** corner counterpart, **C** finger holes. Try A in B and A in C.
4. Enter the **press fit** winner (holds without glue, nothing cracks) and the **glue fit** winner (slides
   together, a little play), as engraved on the plates. If a winner sits at the end of the comb, cut another comb.

Every box then uses burn = kerf / 2 + the fit chosen in the side panel (Press fit / Glue fit).

**Per-axis kerf.** The Falcon2's spot isn't round, so kerf X and kerf Y differ. When they do, every cut is
compensated per machine axis: burn X = kerf X / 2 + fit, burn Y = kerf Y / 2 + fit. A slanted edge gets a value in
between, because technically each part is offset by an ellipse, not a circle. This happens after the part is placed
on the sheet, so a wall rotated 90° still gets the right value per edge. boxes.py only knows one burn value, so in
this mode it draws the parts without burn and `python/superboxes/kerf.py` applies the offset at export. The side
panel shows **Burn X … · Y …**.
The per-axis 00b comb varies only the fit (−0.04 … +0.06, engraved as `+0.02` etc.). Its last row, **A90 B90 C90**,
is the +0.00 plates turned 90°. With correct compensation they fit exactly like the +0.00 row.

## Making a box

- **Box type** button at the top left opens the **gallery**: one tile per type, rendered in your material. At rest
  each box shows exploded. When you hover a tile (or tab to it), the parts assemble quickly, then the box turns and
  opens its lid, drawer or cover. Leaving the tile explodes it again. Arrow keys move between tiles, Enter picks,
  Esc closes. Tiles show each type with its default sizes and are rebuilt when the material thickness changes.
- **Sliders** come with a number field. Typing a value beyond the slider's range is fine, and the slider stretches.
  Compartment lists (TypeTray `sx`/`sy`, HobbyCase) are edited as chips: `+` adds one, `×` removes one, or type
  `50*3:30`. TrayLayout's wall grid is the text box: delete a `-` or `|` to remove a wall, put an `X` in a cell to
  drop its floor. Changing sizes keeps your wall edits; changing the number of columns or rows starts a new grid.
- **The side panel**, top to bottom: the material (one line once it's measured: click it for the material, the fit
  and **Calibrate…**; it stays open while unconfirmed or when a box file brought other values), the box's own
  settings, **Mark & notes**, and **Advanced** (closed until opened): Cutting (holding tabs, inner corners) and
  boxes.py's finger-joint, hinge and lid settings.
- **Controls:** a switch is an on/off saved with the box (side panel); a segmented control picks one of a few
  (Press fit | Glue fit, Outside | Inside, Outline | Hatched); in toolbars and bars an on/off for how something looks
  (Dimensions, Bold) is a button, lit amber while on.
- **The work area:** the 2D on the left, the 3D on the right, both following a slider while you drag it.
  Drag the divider (or focus it and use the arrow keys) to share the space; it's remembered. Double-click empty
  space on the sheets, or the 3D, to let that side fill the view; double-click again, or click the arrow strip on
  the edge where the other half was (**‹ 3D**, **2D ›**), to split. The 2D has one row of
  tabs (**Sheets**, then a tab per face, or per board for the stamp case), and under it a toolbar with the tools
  for what's shown.
- **Sheets:** parts are packed from the lower left, so what's left is mostly one clean piece across the top. Drag
  parts to rearrange them, including onto another sheet.
  **R** rotates, the arrow keys nudge (Shift = 10 mm), PgUp/PgDn moves a part to another sheet. Anything closer than
  1.5 mm to another part or 3 mm to the edge, or above the 390 mm reach line, turns red and blocks the export.
  **Re-pack** (the sheets' toolbar, beside **− / +** zoom) forgets your arrangement. Hand-placed parts stay put when
  you change sliders, as long as they still fit.
  The part under the pointer turns amber in the 3D, its edges showing through whatever stands in front of it (a
  divider inside the closed box); a face's or a board's page does the same for its part. An overlapping part keeps
  its red, only its edges turn amber. **Double-click a part** to
  open its page: the face it is on the closed box (a stamp case: its board). Parts that are no face (dividers, a
  lid's rim) have none.
- **Rest pieces:** the rest wood is cut free as rectangles once the parts are done (on by default; **Cut the rest
  pieces free** under Mark & notes). The sheets show each piece with its size and the dashed magenta cuts that
  free it, and follow while you drag. The cuts carry the parts' own edges out to the sheet's edges: the full width
  above the highest part (the **top rest piece**), then right of the parts, a piece per step in their right edge.
  A piece needs 10 mm both ways, and a cut never runs above the reach line. The pieces come off square, so where a
  part's top or right edge has finger notches, the cut across them frees the small bits of wood in the notches too.
- **3D:** orbit with the mouse. Its toolbar holds **▶ Assembly**, **Dimensions** and **Fit view**; the sliders sit
  under it. **Explode** pulls the box apart, **Open lid** / **Pull drawer** / **Lift cover**
  moves what moves. **▶** next to a slider plays it back and forth; **▶ Assembly** loops: the parts come
  together, the lid opens and closes, the box comes apart again. Grabbing a slider or **⏸** stops where it is.
- **TypeTray's dividers** come out a section at a time (`.grill/typetray-sections.md`): click a divider in the 3D and
  the section under the pointer (the stretch beside one compartment) comes out. The section a click would change
  turns amber under the pointer; a section that's out stays as a dashed ghost, and a click on the ghost puts it back.
  A drag still turns the camera, and a wall in front of a divider takes the click. The side panel says how many are
  out (**Dividers**, under the rows) and **Put all back** brings them all back. What stays of a divider is cut in
  pieces (`inner x 2.1`, `inner x 2.2`): a piece that ends at a divider puts its fingers into finger holes in it,
  two that end at the same crossing make a corner joint, and the floor and outer walls lose the holes of the
  sections that are out. Compartments that join show their new size. Fewer columns or rows drop the sections that
  no longer exist. Not with a taller back (**Back height**): that tray has no 3D yet.
- **Dimensions** on the 3D: the finished outside (what calipers read on the closed box) and the inside, e.g.
  `50.0 in 42.6`. Sloped consoles give the inside height at the front and the back; a SlidingDrawer's inside is the
  drawer's. Boxes with compartments show each one's clear size on its floor (HobbyCase: each slot's opening), when
  it fits on screen. The lines fade out while the box is open or exploded. **Dimensions** in the 3D's toolbar (lit while on) hides them.
- **The camera follows the box:** after every change it keeps your viewing angle and glides so the whole box fits,
  with room for every pose the sliders reach, so exploding or opening never moves it. **Fit view** also turns back
  to the 3/4 view.
- **Overlap check:** once the 3D is still (slider released, animation stopped), Python checks the pose: parts that
  overlap by more than touching turn red, with red dots where they do. "✓ no parts overlap" means every finger sits
  in its slot. While you drag, the maker's mark stays where it was and the check waits until you let go.
- **Maker's mark** `SG` + month + year of the cut (`SG1026`) goes on the bottom face of the closed box (or a bottom
  part when the box has no assembly), in eV Sans Bold at 3 mm capitals, its outlines on the LINE layer (as on the
  stamp case), never on a lid, and out of the way of what you put there.
  **Mark here** in the part bar under the sheets moves it to the selected part.
  **Engrave part labels** is off by default: labels then only sit on T1 (shown in LightBurn, never cut).
- **Text, logos and SVG on the faces** (the face editor: `.grill/face-editor.md`). Beside **Sheets** there's a tab
  per face of the closed box (Top, Front, Back, Left, Right, Bottom), each seen from outside: a wall with the box's
  up on top, the top with the front toward you, the bottom tipped toward you. The toolbar over the face adds things:
  **Text** (eV Sans, Regular or Bold, outline or hatched, several lines), **Library** (logos and symbols, below),
  **SVG…** (line art: its paths and shapes; convert text to paths first; its own size if the file says it in mm; the
  file is kept in the box) and **Hole ▾** (below). At its right end: **Outside | Inside** and **?**, the card with the
  keys and what the lines mean (the **?** key opens it too, on every view). The bar under the face shows only the
  selected item's settings. Drag an item; drag a selected item's corner to size it (proportions kept, 0.5 mm steps). Where you drop an item it pins to the nearest corner, edge middle or the centre and keeps its distance
  from it, so a centred title stays centred and a corner logo stays in its corner when the box changes size; text
  lines align to that side. The dashed line keeps the thickness + 1.5 mm off the edges and finger joints, and off
  what covers a face on the closed box (grey: an over-the-top lid's rim over the walls): an item across it turns red
  and blocks the export. **R** rotates, the arrow keys nudge (Shift 10 mm), **Ctrl+D** duplicates, **Del** deletes.
  The items engrave on LINE on the side that faces out, and show on the 3D and the sheets. A face the box only has
  as a part that would need cutting mirrored (Console's and Console2's right sides, Console2's back wall) isn't
  offered.
- **The library** (`.grill/logo-library.md`, `.grill/symbol-library.md`): **Library** opens a search box, **Recent**
  (the last 16 you placed, logos and symbols, kept in this browser), your logos, and once you type, the symbols the
  words find (by name and tags: `usb`, `midi`, `screw`; the first 120). Enter places the first one, Esc closes. Drag
  one onto the face (it lands where you drop it) or click it; **Change…** puts another logo or symbol in place of the
  selected one, keeping its place and height.
- **Symbols**: about 6,900 open-source line icons, [Lucide](https://lucide.dev) (ISC) and
  [Tabler Icons](https://tabler.io/icons) (MIT, without its brand logos), for panel labels (USB, MIDI, power,
  headphones) and contents labels (screws, cables, tools). A new one is 10 mm (its 24-unit grid) and engraves as
  **Line** (one pass along each line's centre, LINE: fast, thinner than drawn) or **Solid** (the lines at their drawn
  width: FILL up to 20 mm, outlines with a drawn hatch on LINE above). A box keeps the drawing it placed, so a newer
  version of a set never changes a box you've cut.
- **Logos**: every logo in `C:\Projects\eating voltage Fonts\logos`, through `serve.py` (private: they never ship with
  the app), 20 mm high when placed.
  A logo is an `.svg` (its strokes) or a LightBurn `.lbrn2`, one logo per file, its first page as LightBurn draws it:
  Cut and Line layers engrave as outlines (never cut through), Scan layers stay filled, on FILL while the logo is
  20 mm high or less and as outlines with a drawn hatch on LINE above that (or **Outline only**). Text needs no font:
  LightBurn keeps its outline in the file. Bitmaps are left out. A box links its logo by name: change the file and
  every box using it follows (the library reads the folder again each time it opens); a file that's gone turns the
  item red.
- **Holes for device panels**: **Hole ▾** on a face gives a round or rounded-rectangle hole of any size, or the
  panel hole of a part from your parts library (`%USERPROFILE%\eatingVoltageLibrary`, DeviceWizard's: every part with
  a confirmed front-plate hole or window, read by `serve.py`, never in this repo): RK09 pots, toggles, buttons, rotary
  switches, slide pots, the OLED window... The size is the finished hole: the kerf is taken care of as for boxes.py's
  own holes (true circles and rounded corners in LightBurn). A hole cuts through the part on the sheets and in the 3D,
  keeps 2 mm of wood to the next hole, and an engraving across it turns red. **Duplicate** puts the copy beside it.
  **Edge connectors** (the jack, USB-C, USB-A, the RP2350 module, the XH header) go in a wall at the board: pick the
  part under **Edge connectors, at the board** in Hole ▾. The first one on a wall asks for **board at … mm above the
  floor** (standoff + board, its top surface) in its bar, and every connector's bar on that wall shows the same value.
  Its opening is the library's measured notch width at the board's edge (the
  jack 6.0, USB-C 10.2) and reaches from 0.5 below the board's top to 0.5 above the part, ends rounded; it stays at
  the board (a dashed line) and only moves sideways.
  A **Thumb notch** (also under **Hole ▾**) cuts a half-round notch into a plain edge, to lift a lid: drop it on a
  wall's top or bottom edge. On a shoebox (the over-the-top lid) put it in a wall's top edge, deeper than the lid's
  rim (the grey strip), so a finger reaches the rim's edge. An edge with finger joints refuses it (red).
- **Inside faces**: **Outside | Inside** in a face's toolbar shows the face from inside the box (its other side; a
  message under the lid). Text, logos and SVG go there too (holes go through anyway: outside); what meets the face
  inside (the floor, the side walls, the walls under a lid) is kept clear, grey. A sheet with inside engraving gets a
  page of its own before its normal page, mirrored: lay the sheet into a corner stop at the lower left and run
  "Sheet N: inside first", turn it over left to right back into the stop, run "Sheet N". LightBurn's Notes say so. A
  sheet that isn't 297 mm wide shifts the inside engraving by the difference; make a registration test cut first.
  The 3D shows the inside engraving on the inner face, the sheets show it faint (it's underneath as cut).
- **Patterns** (`.grill/surface-patterns.md`): **Pattern** in a face's toolbar fills an area with cells: **Voronoi**
  stones (**even** from scattered to even sizes, **Shuffle** for another scatter), **Hex** or **Grid** (row **shift**
  50 % lays bricks, **ratio** for rectangles), **turn** for the last two. **cell** is a stone's spacing, a hexagon's
  width, a square's side. The cells are engraved as **Line** (each outline once; at **web** 0 one line between two
  cells, a couple of minutes a lid), **Hatch** (outlined and crosshatched on LINE, dark, a few minutes), **Fill** (FILL,
  solid dark: its minutes turn amber above 10, a whole lid is 30-40) or cut out, **Cut** (a lattice, at least 2 mm of
  wood between the cells until the web test sheet says otherwise; outside faces only). **web** is the wood between the
  cells; **Invert** (Hatch, Fill) darkens the web instead; **Whole cells** keeps only cells wholly inside the area (on
  for Cut). The **gradient** makes the cells grow or shrink **Across** the area (a direction, 90° from the bottom up)
  or **From item** (out from one item on the face, the title): from the start % to the end % of the cell, **Eased**
  at both ends. Stones change their spacing; hexagons and squares keep their places and shrink in them.
  It fills **its pane**: a divider's slots split a face into panes (TypeTray's front, TrayLayout's floor), and the
  pattern stops at every divider, also where the slots leave gaps. It follows the pane when the box changes size.
  Drag it into another pane; **All panes** lays one field across the face; drag a corner (or pick **Rectangle** /
  **Circle**) for a shape of its own, anchored like any item. It keeps a **halo** round the other items on the face,
  hugging the word (a letter's counter stays clear); **Box around it** on an item clears a box instead. Holes and the
  maker's mark always get a clearing: a cut pattern leaves out its cells where the mark goes. The bar shows the time
  (a first guess, as the sheets'). A pattern draws the same from its stored seed on every PC.
  `scripts/pattern_web_test.py` writes the web test as a booklet: a cover with the eatingVoltage logo, then hex and
  Voronoi plates at webs of 1.5, 2, 2.5 and 3 mm, each page with two cord holes along its left edge.

## The stamp case

**StampCase** in the gallery is a magnet-closed case for rubber stamps: a base, pocket boards with a pocket per stamp,
a lid. It came from stampcaser (`C:\Projects\stampcaser`, 1.0.0), merged in on 2026-11-07
(`.grill/stamp-case-merge.md`); its rules (pocket and finger notch, 5 mm of wood between pockets, names engraved
three times, magnets, the eV cut corner, the hatched lid title) are stampcaser's, unchanged
(`C:\Projects\stampcaser\.grill\stamp-case-designer.md`).

- **Side panel:** the project name (the lid's title), how many pocket boards (2 make pockets 7.4 mm deep), the logo,
  and the stamps. Type a stamp's name, width and height **as measured** and press Enter: 1 mm of air goes on every
  side and the pocket lands in free space. Each stamp's row edits its name and size; the **t** field takes its
  thickness if you want it checked (empty is fine).
- **Check** lists what blocks the cut (red) and what's only a warning; click one to see it. Under it: the board
  size, how many boards a sheet takes, and when a board a few mm smaller would save a sheet.
- **The 2D half** has **Sheets** and a tab per board (Base, pocket boards, Lid). A board's toolbar has **Magnet**
  (top pocket board and lid: one in the free wood nearest the middle), **Re-pack stamps** (Ctrl+P: every pocket laid
  out from scratch, fewest sheets, then the smallest board) and **Auto magnets** (Ctrl+M: the magnets back to the
  app), and **?** with the keys. Drag pockets, magnets and the text
  blocks; anything too close to something else turns red while you drag. **R** rotates (a pocket or a block),
  **F** moves the finger notch to the other side, **E** to the other end, **N** says where the stamp's name prefers to
  go (beside the notch, the opposite side, the far end), **Ctrl+D** duplicates, **Del** deletes, arrow keys nudge.
  Double-click free wood on the top pocket board or the lid for a magnet. Wheel zooms, the middle button pans,
  Ctrl+0 fits.
- **3D:** the boards stacked, **Explode** spreads them, **Lift cover** takes the lid off. Magnets show in their
  holes; a stamp with a thickness sits in its pocket, red when it's too thick for the lid to close.
- **Material:** a stamp case takes the profile's kerf, half of it per axis on outlines and pockets, and **no fit**:
  the 1 mm of air is the fit. Magnet holes are drawn at Ø2.6 without any offset (3 × 4 mm magnets, pressed in).
- **Logos** come from `C:\Projects\eating voltage Fonts\logos`, through `serve.py`; they never ship with the app.
  Under `npm run dev` or without that folder a case has no logo.
- The boards go on the sheets like any box's parts, so you can drag them there too.
- `scripts/convert_stampcase.py` turned stampcaser's `.stampcase` files into box files (done once, 2026-11-07).

## Saving and sharing

- **A box is a `.sbox` file** (JSON). **Double-click one** to open it here: `scripts/add-to-start-menu.ps1`
  registers `.sbox` for you, and the box opens in an app window (on the server that's already running, if there is
  one; `serve.py <file>` does the same). Boxes saved before 2026-11-07 are `.box.json`: they still open and save as
  `.sbox` (a `.box.json` is a `.json` file to Windows, so a double-click could never reach it).
- **Save** (Ctrl+S) writes `<box name>.sbox`. It holds every parameter, not just the changed ones, plus the
  material, burn, fit, your sheet arrangement, the mark and your notes, and the boxes.py commit it was made with.
  Opening a box made with another boxes.py version shows a warning: check the parts before cutting.
- **The top bar** holds the box type, its name, **File ▾**, **Save** and **Open in LightBurn** (the one amber button).
  **File ▾** has the rest: New, Open… (Ctrl+O), Save as…, Copy share link, the two exports (LightBurn file only, SVGs),
  the recent boxes and the folder.
- **Open…** reads a box. The **Recent** part of File ▾ lists the last 12 saved boxes in this browser.
- **A box keeps its files beside it.** Opened with **Open…** (Windows' own dialog) or saved with **Save as…**
  (Ctrl+Shift+S), or double-clicked, a box lives where its `.sbox` is: the chip next to its name shows the folder,
  and **Save**, the exports and **Open in LightBurn** write into that folder (`<name>.sbox`, `<name>.lbrn2`,
  `NN_<name>.svg`). So `C:\Projects\ELEMENTS SYNTH\hw\packaging\ELEMENTS REV.C PACKAGING.sbox` exports right there.
  A recent box is read from its file again. `serve.py` does the reading and writing (a browser never learns
  full paths): it writes only `.sbox`, `.lbrn2` and `.svg` files beside a box, for this PC's own page. New boxes and boxes
  from a share link go to the picked folder, `<folder>/<box name>/`, as before. Under `npm run dev` there's no
  `serve.py`, so Open is the browser's and everything goes to the picked folder.
- **Copy share link** copies a link that holds the whole box (compressed into the URL).
- A box opened with other material values than your current profile keeps its own values and says so, with a
  button to switch to the profile.

## What LightBurn gets

**One LightBurn project per box, `<name>.lbrn2`, with one page per A3 sheet** ("Sheet 1", "Sheet 2", …: the tabs over
the workspace or the Pages panel). Pages need **LightBurn 2.2** or newer; older versions show every sheet's parts on
top of each other. Open a page, then Start: **only the page shown is cut** (checked 2026-11-07 in LightBurn 2.2.01
by saving G-code from page 1 and page 2: each held only its own page). With **Cut Selected Graphics** on, select
first; Select All takes only the page shown. Layers and the Notes belong to the project, so they're the same on every
page. Calibration sheets are `00a_kerf-test` and `00b_fit-comb` in
`00_calibration/`.

- **Open in LightBurn** writes the project (beside the box's own file, or with a folder: into
  `<folder>/<box name>/`, plus the `.sbox`), then opens it in LightBurn. **File ▾ › LightBurn file only** writes it
  without opening LightBurn, **SVGs, one per sheet** the SVG sheets. Open in LightBurn needs a picked folder (it asks for
  one if there isn't one yet) and the app started from `start.bat` or the Start menu entry, because `serve.py` starts
  LightBurn: a browser can't. The browser also never learns the folder's full path, only its name, so `serve.py`
  looks for a folder by that name in your home folder and near the top of each fixed drive (e.g.
  `C:\Projects\Laser lightburn`). It opens the file only if it's byte for byte the one just written. If it can't
  find the folder, the app asks for its path once and remembers it. LightBurn comes to the front once its window is
  up, but only if the superboxes window still has focus by then. With LightBurn already open, the project opens in
  that LightBurn, which first asks whether to save the project it has open, as a double-click on the file would.

| Colour | Layer | Mode | poplar 3.7 values | Used for |
|---|---|---|---|---|
| black C00 | 1 FILL | Line + Scan sub-layer | line 60 % · 133 mm/s, scan 35 % · 133 mm/s at 0.22 | small solid logos and symbols, a pattern's Fill |
| blue C01 | 2 LINE | Line | 60 % · 133 mm/s | maker's mark, engraved labels, etching from boxes.py |
| red C02 | 3 CUT | Line + Line sub-layer | 100 % · 25 mm/s, then 100 % · 30 mm/s, no kerf offset | every cut (boxes.py's outer and inner cuts) |
| C07 | 4 CUT frame | Line | CUT's values | the rest-piece cuts, run last; switch its Output off to keep a sheet whole |
| T1 | tool | never output | | sheet outline up to the 390 mm reach (its top edge is the reach line), part labels |

Values come from the eVlaser toolchain (`python/evlaser/machine.py`). Holes are cut before outlines
(Inner-to-Outer), the origin is the sheet's lower-left corner, **Start From: Absolute Coords**. The project opens
with a Notes popup giving the box, each sheet's parts, estimated time and rest pieces, the fit and where the mark is.

**Your LightBurn changes survive a re-export.** If LightBurn saved the project (`x.lbrn2`, or its `_backup`), the
next export into the folder keeps its layer settings and only replaces the geometry. Boxes exported before pages
have one `01_x.lbrn2` per sheet: their saved layers carry over to the first project, and the export reminds you to
delete the old files. **Reopen the project in LightBurn after exporting, or you'll cut the old geometry.**

The SVG export stays one file per sheet (`01_<name>.svg`, `02_…`): red cut lines, blue engrave lines and the
rest-piece cuts in magenta on a 297 × 420 mm page, Y flipped so it matches LightBurn. T1 is left out, because other programs would cut it.

## Status and what's next

Done:
- the 10 box types with sliders, 2D sheets, packing, LightBurn and SVG export, saving and share links (2026-10-11)
- calibration: kerf X/Y with per-axis compensation, fit comb, press-fit and glue-fit winners per material
  (2026-10-11; measured: kerf X 0.33 / Y 0.26, press fit +0.02)
- 3D assembly for all 10 types, with explode, the open slider (lids on their hinges, drawer, covers, Console2's
  panel and back wall) and the live overlap check. Each type is tested at its default and other sizes: no clashes,
  nothing floating, motion clean (2026-10-12)
- the box type gallery (2026-10-12, see `.grill/box-type-gallery.md`)
- sheets and 3D side by side, live while dragging, dimensions in the 3D, auto-fit, ▶ animations (2026-10-12, see
  `.grill/live-3d-dimensions-autofit.md`). Updates per second while dragging, in Chrome on the RTX 3080 Ti: ABox 30,
  HingeBox 10, TypeTray 7, HobbyCase 2 (`node scripts/drag-bench.mjs draft` measures the Python + 3D part)

- the stamp case, stampcaser merged in: an 11th type with its board editor, 3D, the shared packer (which now also
  tries every part turned / upright, so it never needs more sheets than stampcaser did), undo / redo for every type,
  logos through `serve.py` (2026-11-07, see `.grill/stamp-case-merge.md`). `tests/test_stampcase.py` checks every
  existing case against stampcaser itself, board by board, kerf included.
- rest-piece cuts for every type, stampcaser's C07 frame layer made general (2026-11-07): on stampcaser's own sheets
  they are stampcaser's pieces and cuts; the sheet view's copy of the rule is checked against the export's.
- a box keeps its files beside its own file, a `.sbox` that opens with a double-click: Open and Save as… are
  Windows' dialogs through `serve.py`, which reads and writes there (2026-11-07). `tests/test_serve.py` runs the real
  dialogs on a desktop that's never shown.
- the spice rack, a 12th type and the app's own generator (`python/superboxes/spicerack.py`, 2026-12-18, see
  `.grill/spice-rack.md`): one row of jars on a wall, built like TypeTray. A low lip at the front, a taller back with
  two screw holes, side walls whose outline is one curve (an S from the back's top, a nose rolling over the front
  top, straight down the front, a chamfered bottom corner), dividers that follow it down to the lowest cord and then
  curve in an S down to the lip's front face, and rubber
  cords through every side wall and divider right over the lip, knotted outside. The side walls reach in front of the
  lip, which puts its fingers through them, and further for a thick cord or a big nose, so every cord hole keeps 3 mm
  of wood. Slots, depth, lip, cord heights (a list, like the slots), cord Ø (holes 0.5 mm wider), back height, screw
  holes, the curve (front and back angle, fullness, overhang, nose) and the chamfer are the box's settings, all inside
  sizes. A curve that still comes within 3 mm of a cord hole is refused. The 3D draws the cords and their knots. Not
  cut yet.

- TypeTray's dividers come out a section at a time, clicked in the 3D (2026-12-22, see
  `.grill/typetray-sections.md`): the app's own TypeTray (`python/superboxes/typetray.py`), boxes.py's with the
  dividers in pieces joined like TrayLayout's walls (T: fingers into holes, L: a corner joint), ghosts to put a
  section back. With nothing out it cuts what boxes.py cuts, the floor and side walls turned over: they're drawn
  mirrored now, so their engraved side faces out even when their holes aren't symmetric (uneven rows, a section out
  at an outer wall), which kept the face editor's Left, Right and Bottom and the maker's mark under the floor. A tray
  with compartment labels now assembles in the 3D (its labelled walls lay flat before: a part's name holds its
  labels). Every way a piece can end is checked in the tests: no overlaps,
  nothing floating, no finger hole left empty. Not cut yet.

- patterns on the faces, slice 1 (2026-12-21, see `.grill/surface-patterns.md`): Voronoi, hex and grid cells in
  a pane, every pane or a shape; Line, Hatch, Fill and Cut; invert, whole cells, the gradient across or from an item;
  halos round the items and the mark; the time per pattern; the web test sheet. Not cut yet. Next: stamps (a symbol
  in every cell), jitter and the line patterns (slice 2), then a pattern that wraps the whole box (slice 3).

Not placed in 3D yet: Console2's panel springs, back-wall latches and latch clamps (8 small parts). They lie in front
of the box. ABox's over-the-top lid sits on the box (Lift cover takes it off); its other lid styles' parts lie
beside the box.

Next, in this order (agreed 2026-11-07, see `.grill/stamp-case-merge.md`):
1. Test cuts: the CANVAS starter-kit box's lid (`.grill/face-editor.md`), then a flip registration cut for inside
   faces. The stamp case keeps its own board editor for now.
2. Sheet jobs (several boxes on shared sheets), a grid editor for TrayLayout.

A stamp-case build after an edit met its 300 ms: 0.19 s for 9 stamps, 0.25-0.27 s for 16; Re-pack of 16 took 1.7 s
(Pyodide under Node, `node scripts/pyodide-smoke.mjs`, 2026-11-07). On 2026-11-08 the same PC read about twice that
for the old and the new code alike (native Python unchanged), so check it in Chrome on a quiet PC before relying on it.

## For development

```
npm install && npm run setup      # Pyodide + packages into public/pyodide (offline from then on), symbols index
npm run symbols                   # public/symbols.json from the pinned Lucide and Tabler packages (build does it too)
npm run dev                       # http://localhost:5199, re-packs python/ on every .py save
npm run build                     # dist/ - what start.bat serves
.venv/Scripts/python -m unittest discover -s tests -v     # Python tests (python -m venv .venv;
                                                          #   pip install shapely affine qrcode pillow)
node scripts/pyodide-smoke.mjs    # the Python side inside Pyodide, like the browser runs it
node scripts/drag-bench.mjs draft # cost of one slider tick per box type (Pyodide build + 3D solids)
.venv/Scripts/python scripts/preview_sheets.py OUT_DIR    # PNG previews of sheets + calibration
python scripts/update_boxes.py [commit]                   # newer boxes.py, then tests
```

| Path | What |
|---|---|
| `python/boxes/` | boxes.py, vendored unchanged (`UPSTREAM_COMMIT`) |
| `python/superboxes/` | `catalog` (types, slider schema), `capture` (runs a generator and keeps each part, its walls' frames and their outlines), `sheets` (packing, rest pieces), `export` (LightBurn/SVG, mark, labels, sheet checks), `assembly` (3D placement, overlap check), `kerf` (per-axis compensation), `calibration`, `traylayout`, `spicerack` (the spice rack generator), `api` (JSON for the worker); `stampcase/` (the stamp case: `model`, `layout`, `pack`, `magnets`, `labels`, `parts` = its boards as parts, `api`) |
| `python/evlaser/` | copy of the eVlaser toolchain (`lbrn` writer, `machine` values, `geom`); see its `__init__` for the two changes |
| `src/` | the page: `main` (state, wiring), `worker` + `py` (Pyodide in a web worker), `params` (sliders), `sheetview` (2D, with a copy of the rest-piece rule), `view3d` (three.js), `calibration`, `config`, `files`, `materials`, `stampcase` (the stamp case's side panel and board editor) |

How the 3D knows where parts go: `capture` hooks boxes.py while it draws and records a frame per part:
- **`rectangularWall`:** the wall's callback 0, which fires at its inner corner.
- **The spice rack's `profileWall`:** the same, for its side walls and dividers.
- **`polygonWall`:** its first corner and the border list.
- **`polygonWalls`:** the start of each strip's bottom edge.
- **Chest-hinge lid sides (`p`/`P` edges):** the start of the edge.
- **Every other part:** the origin `move()` gives it.

`assembly` has one assembler per type. It maps those frames into the box from the generator's own values: sections,
hinge axes taken from where the knuckle holes land, and the lid profile. Seen from outside, a wall's u points right,
v up, and the material grows outward.

`assembly.clashes` samples each part's material (shrunk by 0.25 mm, so touching doesn't count) and tests it against
every other part. `assembly.loose_parts` finds parts that touch nothing. `tests/test_core.py` requires every type
in the catalog to pass both.

Cut paths separate material, they don't remove it. A region cut out of a part's hole stays with that part on the
sheet: IntegratedHingeBox's rectangle sits inside the round hinge hole. The ring between them is a loose piece
(the hinge disc), which the 3D draws as a child of the wall.

## Licence

superboxes © 2026 eatingVoltage. Free software under the GNU GPL, version 3 or later (see [LICENSE](LICENSE)),
because boxes.py (© Florian Festi and contributors) is GPLv3. No warranty. Bundled: Pyodide (MPL-2.0), numpy,
shapely (BSD), affine (BSD), qrcode (BSD, `python/_vendor/qrcode/LICENSE`), three.js (MIT), JSZip (MIT).
The symbol library ships Lucide's icons (ISC, © Lucide Icons and Contributors) and Tabler Icons' outline icons
(MIT, © Paweł Kuna), their license files beside the index in the build (`symbols/`).

The interface and every engraved text are set in eV Sans, the eatingVoltage font (SIL Open Font License 1.1,
`python/superboxes/stampcase/fonts/`, with its `OFL.txt` and `FONTLOG.txt`); the web build bundles the same files.
