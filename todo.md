# To do

Things that need Samuel at the laser or his answer. The plans and their reasons are in `.grill/face-editor.md`.

- [ ] **Cut the CANVAS lid** (the face editor's first test cut). The files are in
      `C:\Projects\Laser lightburn\CANVAS STARTER KIT\` (`.sbox` and `.lbrn2`). The lid is on sheet 1: about 6.1 min,
      0.7 of it engraving, with burn X 0.185 / Y 0.15 (the measured profile). Its layers carry poplar's current
      values since 2026-12-21 (patched in place, the geometry as exported in November).
- [ ] **Say what makes that cut right.** The proposal, still unanswered: the title reads cleanly from arm's length;
      the 0.8 mm crosshatch is even, with no scorching and no cutting into the wood; the logo's double lines stay
      apart; nothing reaches the finger joints. Whatever is off gets fixed in the editor (hatch spacing, outline instead
      of hatch, sizes).
- [ ] **Cut a flip registration test** before any real two-sided job (inside faces). Fit a corner stop at the bed's
      lower left. Run the page "Sheet N: inside first", turn the sheet over left to right into the same stop, then run
      "Sheet N". Check how far the inside engraving lands from where it should; a sheet that isn't 297 mm wide shifts
      it by the difference.
- [ ] **Trim `eatingVoltage logo.lbrn2`** in `C:\Projects\eating voltage Fonts\logos` to one logo: the copy holds it
      twice (one framed), and one file is one logo in the library (`.grill/logo-library.md`).
- [ ] **An ELEMENTS mark as a file of its own** in the logos folder, when you want it on a box: `elements Promo.lbrn2`
      is a poster.
- [ ] **A logo's fill next to hatch** (logo library): a logo 20 mm high or less fills its Scan shapes on FILL, a taller
      one is hatched. Check on a cut that both read right and the fill's time is fine.
- [ ] **Cut the symbol test sheet** (`.grill/symbol-library.md`): `C:\Projects\Laser lightburn\SYMBOL TEST\00_symbol-test.lbrn2`,
      about 8 min (5.2 of it FILL), preview `00_symbol-test.png`; its layers carry poplar's current values since
      2026-12-21 (patched in place: SOLID now fills at 35 %, was 10). Six plates (usb, midi-port, power, headphones,
      screw, circuit-resistor), each at 5, 8, 12 and 20 mm, LINE over SOLID. Report: the smallest size that still
      reads in each (MIDI's five pins, the screw's thread, the resistor's zigzag), whether LINE or SOLID should be the
      default, and anything that chars into a blob or comes out too faint. That sets the smallest size the app allows
      and the default style. Rebuild: `.venv/Scripts/python scripts/symbol_test_sheet.py "C:\Projects\Laser lightburn\SYMBOL TEST"`.
- [ ] **Cut the pattern web test booklet** (`.grill/surface-patterns.md`): `C:\Projects\Laser lightburn\PATTERN WEB TEST\00_pattern-web-test-booklet.lbrn2`,
      about 8.3 min (7.9 of it CUT), preview `00_pattern-web-test-booklet_wood.png`. A cover (the eatingVoltage logo) and
      eight plates, HEX and VORONOI at 10 mm cells, webs of 1.5, 2, 2.5 and 3 mm, cut with burn X 0.185 / Y 0.15; two
      Ø5 cord holes along every page's left edge, split so the dropouts fall through. Also say whether the split halves
      fell through and the cord binding works. Report per plate: did every cell drop out, is the web
      whole (no breaks, no charred-through spots), which web is too weak for a box wall when you bend it gently. The
      thinnest one you'd put on a box becomes the app's minimum (2 mm until then). Rebuild:
      `.venv/Scripts/python scripts/pattern_web_test.py "C:\Projects\Laser lightburn\PATTERN WEB TEST"`.
- [ ] **Cut the CANVAS box with patterns** (slice 1's test): `C:\Projects\Laser lightburn\CANVAS STARTER KIT patterns\`
      (`.sbox` and `.lbrn2`, a new box beside the original). The lid: a hatched Voronoi, stones shrinking toward the
      CANVAS logo, halos round the items (sheet 1's LINE ~7.6 min, the box's other engraving included). The front: a hex lattice band, 49 cells cut below
      the lid's rim. Right when: the halo reads cleanly round the title, the hatched cells are even with no scorching
      where hatch meets a cell edge, the cut webs hold, and the app's times are within ~20 % of LightBurn's preview.
      Also say whether the stones in the letters' open bowls (the C, inside the V, the S's top) look right, or the logo
      wants **Box around it** (closed-in spaces, the Λs on their rule, are kept clear).
- [ ] **Poplar's fit at the new CUT** (since 2026-12-21 superboxes writes your current poplar layers: LINE 60 %, FILL
      60 + scan 35 %, CUT 25 then 30 mm/s). The kerf (X 0.33 / Y 0.26) and the press fit (+0.02) were measured at the
      old one pass at 12.5, and 25 + 30 puts 8 % less energy into each mm. On the first poplar box cut at 25 + 30: do
      the joints still press together as before? Looser means a narrower kerf: cut 00a / 00b again from the
      calibration tab.
