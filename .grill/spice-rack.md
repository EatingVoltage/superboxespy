# Grill: spice rack box type
Date: 2026-12-18

## Intent
A 12th box type: a wall-hung spice rack, one row of jars, built like TypeTray (finger joints, a floor, slots made
of dividers). A low lip at the front holds the jars' feet; rubber cords above it hold the jars in. The back is taller
than the jars and carries the screws.

## Key decisions
- Decision: it hangs on a wall, screwed through the taller back. Alternatives rejected: inside a cupboard door,
  standing on a counter, both.
- Decision: mixed jars, plain sizes: TypeTray's sliders and `sx` chips (slot widths), one depth, no jar-based sizing.
  Rejected: one jar size with everything derived from it; a jar list like the stamp list.
- Decision: dividers between the slots, as tall as the cords. The cords run through a hole in every divider.
  Rejected: optional low dividers under the cord; no dividers.
- Decision: several cords, a chip list of heights (measured from the floor the jars stand on), each one a row of
  holes. Rejected: one cord; one cord with its ends hidden behind the back; two crossed cords.
- Decision: 3 mm shock cord, holes Ø3.5 (cord Ø + 0.5), a knot outside each side wall. The cord's Ø is a field and
  the holes follow it.
- Decision: side walls and dividers slope: the front edge stops 8 mm above the top cord, the top slopes up to the
  back's full height (TypeTray's back_height look). Rejected: the back standing up alone over flat-topped sides; a
  full-height box.
- Decision: plain screw holes, Ø4.5, for pan-head screws (a laser can't countersink), one near the top of each outer
  slot. Rejected: keyholes, one per 150 mm, upstream wall mounts (French cleat, slatwall, Skådis).
- Decision: no automatic slot names. The lip is the Front face; text goes on with the face editor like on any box.
- Decision: defaults sized for a Ø55 jar: 6 slots of 57 mm, 57 mm deep (about 368 mm wide, within the 390 reach),
  a 20 mm lip, back 120 mm tall. In 3D the cords show as thin black lines with a knot outside each side wall.

### Second round (2026-12-18, after the first build)
- Decision: it hangs on an open wall with nothing close above, so a jar comes out by lifting it straight up past the
  top cord (about 75 mm). Rejected as cases to design for: under a cabinet or shelf, racks stacked.
- Decision: default cords at **40 and 60 mm** (were 40 and 70). Reason: the shortest jar is 75-90 mm, and a cord only
  holds a jar it crosses below the jar's top; 60 stays 15 mm under the shortest. Two cords hold better if the rack is
  knocked. Rejected: one cord at 55 (one line fewer across the labels), 35 and 65 (the top one too close to a short
  jar's top). The sides now start at 68 mm at the front.
- Decision: the screws move to the **corners of the outer slots**, next to the side walls. Reason: a pan-head screw
  stands about 3 mm out of the back, and a Ø55 jar in a 57 mm deep slot has 2 mm to spare, so a centred screw blocked
  any jar taller than about 104 mm. Near the corner a round jar curves away from the back and leaves 6 mm or more, at
  any jar height, and the back stays 120. Rejected: the back growing with the tallest jar, screws on a strip under the
  floor. Accepted: a square tin in an outer slot would still hit them.
- Decision: one rack, six jars or fewer, is the whole job. Rejected: racks side by side or stacked, a wall of racks
  with a drilling template.

## Defaults set without asking (while building, 2026-12-18)
- Its own generator, `python/superboxes/spicerack.py`, not a wrapper around boxes.py's TypeTray: TypeTray's
  back_height mode overlaps the back with the side walls (they'd stand 3.7 mm off the wall) and has no cords. The
  joints are TypeTray's normal ones (floor on fingers, lip and back in corner joints with the sides), so the back's
  outside is one flat face against the wall.
- All sizes are inside: slot widths, depth from the lip to the back, heights from the floor the jars stand on. No
  "outside dimensions" switch.
- Above the lip the side walls are flush with the lip's outside; the dividers are flush with its inside.
- The cord holes' centres sit 3 mm + half a hole behind the lip's inside (4.75 mm for a 3 mm cord), so the cord
  presses lightly on a jar touching the lip.
- The screw holes sit 12 mm below the back's top, their centres 8 mm from the side walls' inside (a Ø8 pan head
  then has 4 mm to the side wall; a screwdriver reaches it straight from the front, above the cords).
- A cord less than 2 mm (plus half a hole) above the floor is refused.
- In the gallery it comes right after TypeTray.
- In 3D the cords belong to the lip: when the rack comes apart they move away with it.

## Surfaced assumptions
- The jars go in from above, behind the cords. The cords only hold them, so the slot depth has to fit the jar.
- The cord's holes sit just behind the lip, so the cord lies against the jars' front.
- upstream boxes.py already has a `SpicesRack` (cans standing in holes in shelves), a different rack. This one is
  its own type.
