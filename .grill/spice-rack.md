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

### Third round (2026-12-18): the side curve
- Decision: the side walls' top is an **S**, not a straight slope: from the back's top it sweeps down and rolls over
  the front top (the nose, still 8 mm above the top cord), standing a little proud of the front face, then curls back
  into the straight front edge above the lip. Samuel: "an s going around front top, has little overhang to make the
  shape smooth". Rejected: a spline only from the back's top to the front top; one curve all the way down to the lip
  (the cord holes would lose their wood).
- Decision: the curve's settings are **angles and fullness**: front angle (how it leaves the nose's top toward the
  back, 0 level, 90 straight up), back angle (how it meets the back's top), fullness (how far the handles reach, as
  part of the way from nose to back). Plus overhang (mm the nose stands in front of the lip's outside) and nose (its
  size). Defaults 0°, 0°, 0.5, 3 mm, 10 mm: a level S. Rejected: curve depth + where its deepest point sits; depth
  only.
- Decision: the dividers follow the same curve, so the noses line up; above the lip they're now flush with the lip's
  outside like the side walls (they were flush with its inside).

Built as two cubics (the nose, then the S), drawn as short straight lines with boxes.py corners between them so the
burn follows the curve. The nose's handle into its top is solved for the overhang; when the front angle can't make an
overhang (leaving straight up), the nose is a plain quarter round. A curve within 3 mm of a cord hole, or a nose that
doesn't fit between the lip and the front top, is refused with what to change.

### Fourth round (2026-12-18): the cords over the lip
Samuel, relayed: "move the cords out almost over the lip below. the sidepieces grow in width. extend the spline down
until bottom. bottom corner is chamfered. overhang 0mm default."
- Decision: the cords lie **over the lip**: their holes' centres half a cord in front of the lip's inside, so the
  cord's back is on the plane the jars' fronts stand on. Was: 3 mm + half a hole behind it.
- Decision: the side walls **grow forward** past the lip: their front stands as far in front of the lip's inside as
  their bottom stands below the floor (2 x 3.7 mm), so the lip's joint keeps its wood, and further when a thick cord
  or the nose needs it (every cord hole keeps 3 mm of wood to the front and to the nose; with a 4 mm cord and the
  10 mm nose that's 7.7 mm). The lip now puts its fingers through holes in the side walls (TypeTray's way with a
  taller back) instead of a corner joint.
- Decision: the curve runs **down to the bottom**: below the nose the front is one straight line down to the bottom
  line, no step at the lip. The dividers follow the same outline above the lip, reach forward over its top and put
  their fingers into it.
- Decision: the bottom front corner is **chamfered**, a new setting, default 3.5 mm: it keeps the lip's end hidden
  behind the side walls. More than about 9 mm is refused (it would reach the lip's and the floor's finger holes).
- Decision: the nose's overhang defaults to **0 mm**: a plain round nose, flush with the front below it.

### Fifth round (2026-12-19): the dividers' front
Samuel: "the dividers have a hard edge where they meet the front lip. make it a smooth curve there too. s curve."
- Decision: under the lowest cord the dividers leave the front line in an **S** that ends flush with the lip's
  **front face**, straight down at both ends, so it runs smoothly out of the front and on into the lip. Behind it the
  divider sits on the lip's top and puts its fingers in. Was: a square corner onto a ledge over the lip's top. A
  first try ended the S on the lip's inside top corner; Samuel: "it should be flush to front surface of front piece".
- Set without asking: the S starts where the lowest cord hole's wood ends (cord height - half a hole - 3 mm), so its
  height follows the cords and the lip; both handles are half its height. No setting for it.

## Defaults set without asking (while building, 2026-12-18)
- Its own generator, `python/superboxes/spicerack.py`, not a wrapper around boxes.py's TypeTray: TypeTray's
  back_height mode overlaps the back with the side walls (they'd stand 3.7 mm off the wall) and has no cords. The
  joints are TypeTray's normal ones (floor on fingers, lip and back in corner joints with the sides), so the back's
  outside is one flat face against the wall.
- All sizes are inside: slot widths, depth from the lip to the back, heights from the floor the jars stand on. No
  "outside dimensions" switch.
- (Rounds 1-3: above the lip the side walls were flush with the lip's outside and the cords ran 3 mm + half a hole
  behind its inside. Round 4 replaced both.)
- The screw holes sit 12 mm below the back's top, their centres 8 mm from the side walls' inside (a Ø8 pan head
  then has 4 mm to the side wall; a screwdriver reaches it straight from the front, above the cords).
- A cord less than 2 mm (plus half a hole) above the floor is refused.
- In the gallery it comes right after TypeTray.
- In 3D the cords belong to the lip: when the rack comes apart they move away with it.

## Surfaced assumptions
- The jars go in from above, behind the cords. The cords only hold them, so the slot depth has to fit the jar.
- The cords lie on the jars' front plane, so a jar touching the lip touches the cord, with no squeeze: the cord
  stops a jar tipping forward but doesn't press it.
- upstream boxes.py already has a `SpicesRack` (cans standing in holes in shelves), a different rack. This one is
  its own type.
