# Grill: TypeTray's divider sections
Date: 2026-12-22

## Intent
Samuel: "change a model of superboxes: typetray. let me remove single sections of divider walls." boxes.py's TypeTray
runs every divider the tray's full length, half-lapped where two cross. TrayLayout can already drop single walls, but
it has no lid, finger scoops, grip hole or compartment labels, so the sections come out of TypeTray itself.

## Key decisions
- Decision: **a section is picked in the 3D.** A click on a divider takes the section under the pointer out; a section
  that's out stays as a dashed ghost, and a click on the ghost puts it back. The section a click would change shows
  amber under the pointer. Rejected: a top-view wall map in the side panel (recommended, cheaper, pose-independent);
  TrayLayout's text grid (delete a `-` or `|`).
- Decision: **where a shortened divider ends at a crossing wall, it puts its fingers into finger holes through that
  wall** (TrayLayout's T-joint). Rejected: keeping TypeTray's half-lap slot and running the piece through the crossing
  to the far face (no new holes, but the end is a stub one thickness wide and half the wall high).

## Defaults set without asking
- A section is the stretch of a divider beside one compartment: between two crossings, or a crossing and an outer
  wall. Only the inner dividers have sections; the outer walls stay whole.
- Every way a piece can end, joined the way TrayLayout joins its walls: through a crossing whose other divider also
  runs on, both keep the half-lap slots; at a divider that runs on, fingers into its holes (T); at a crossing the other
  divider also ends at, a corner joint (L: the x piece's fingers, the y piece's counterpart); where nothing crosses, a
  plain end. The floor, a closed top and the outer walls lose the holes of the sections that are out.
- The parameter is `removed`, a text of the sections out, e.g. `x2:3 y1:2`: inner x wall 2 (behind row 2, rows from the
  front) beside column 3 (from the left); inner y wall 1 (right of column 1) beside row 2. Old boxes have none: all in.
  The side panel shows it as **Dividers** under the rows: how many are out, **Put all back**, and where to click.
- Fewer columns or rows drop the sections that no longer exist (Python tidies the text, the panel follows), so they
  don't come back with the columns. Changing a size keeps them.
- A whole divider keeps boxes.py's part name (`inner x 2`); a cut one's pieces are numbered from the left or the front
  (`inner x 2.1`, `inner x 2.2`).
- A click needs the pointer to stay within 5 px; a drag still turns the camera. Whatever is nearest the camera takes
  the click, so a wall in front of a divider keeps it. The second click of a double-click is ignored, and a
  double-click on a divider doesn't make the 3D fill the view. A click keeps the viewing angle (the part count
  changes, which otherwise turns the view back to the 3/4 one).
- Compartments that join show their new clear size in the 3D; an L-shaped one shows none (as in TrayLayout).
- Compartment labels keep their numbers: label n * row + column, as boxes.py counts them, and a section that's out
  shows nothing. Each label sits on its own column (boxes.py spaced them all by the first column's width).
- The app's own generator, `python/superboxes/typetray.py`: boxes.py's TypeTray subclassed, its render() copied with
  the dividers and their holes replaced. With nothing out it cuts what boxes.py cuts (tested on 11 settings).

## Found on the way
- boxes.py's TypeTray turns the floor's and side walls' engraved side into the box when their holes aren't symmetric:
  the 3D could only place them mirrored, the face editor left out Left, Right and Bottom, and the maker's mark went on
  the inside of the floor. Already so with uneven rows; a section out at an outer wall made it common. Now the floor
  and the side walls are drawn mirrored (as boxes.py draws the back), so their engraved side faces out whatever their
  holes. The same parts, turned over.
- A tray with compartment labels lay flat in the 3D: a part's name holds its labels ("a b c front"), and the assembler
  matched names. It now matches the label boxes.py drew the wall with.
- Not touched: with a taller back (`back_height`) the side walls are trapezoids and the tray has no 3D at all, so
  its sections can't be clicked. A closed top lies beside the tray in the 3D, as before. Pieces of the inner x
  dividers whose holes aren't symmetric are placed mirrored in the 3D, as boxes.py's whole ones are with uneven
  columns; they're no faces, only their compartment labels would face the other way.
