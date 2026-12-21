"""The user's laser setup: machine, sheets, materials and their LightBurn layers.

Source of truth for layer values. SKILL.md mirrors them; if the two disagree, this file wins (then fix SKILL.md).
All coordinates in the toolchain are mm, Y up, origin = lower-left corner of the sheet = LightBurn workspace 0,0.
"""
MACHINE = "Creality Falcon2 40 W diode"
LIGHTBURN = "2.2.02"

# LightBurn palette indices. The colours are the user's fixed rule:
# black = fill engrave, blue = line engrave, red = cut, green = hatch. T1 (30) is a tool layer, never output.
FILL, LINE, CUT, HATCH, REF = 0, 1, 2, 3, 30

# sheet = (width, height, usable height). LightBurn's device profile is a generic "GRBL" one set to 355 x 390
# and the user keeps it, so nothing goes above Y 390 even though an A3 sheet is 420 tall (the rest is offcut).
A3 = (297.0, 420.0, 390.0)
A4 = (210.0, 297.0, 297.0)
EDGE = 3.0               # min distance between a part and the sheet edge
GAP = 1.5                # min gap between two cut parts

# "Cut" = LightBurn Line mode, "Scan" = Fill mode. Speeds in mm/s (that is how LightBurn 2.1 stores them).
# FILL's scan: 35 % (min 10) at 133 since 2026-11-29 (the user, the ELEMENTS promo ring v3's power test; 10 % at 100
# before, too weak for its bold letters)
_FILL_SUB = ("Scan", [("minPower", 10), ("maxPower", 35), ("maxPower2", 10), ("speed", 133), ("interval", 0.22)])

MATERIALS = {
    "poplar3.6": {   # key kept from the first batch; the sheets now measure 3.7 (user, 2026-10-11)
        "label": "poplar ply 3.7 mm (sold as 4 mm), A3",
        "thickness": 3.7,
        "sheet": A3,
        # the user's own values, as in the eVlaser skill's machine.py (2026-12-21). This copy has no LETTERS layer
        # (the skill's: 15 %, constant power)
        "layers": [
            # FILL's line pass 60 % since 2026-11-29 (35 before; the promo ring v3's power test, as its scan)
            (FILL, "FILL black", {"type": "Cut", "values": [("maxPower", 60), ("maxPower2", 20), ("speed", 133)],
                                  "sub": [_FILL_SUB]}),
            # 60 % since 2026-11-27 ("a bit darker", the user; 42 before)
            (LINE, "LINE blue", {"type": "Cut", "values": [("maxPower", 60), ("maxPower2", 20), ("speed", 133)]}),
            # two passes since 2026-12-12, against smoke marks on the underside: 25, which must not go through yet,
            # then a Line sub-layer at 30 (the user's pick off the last-pass test, 2026-12-14, one step slower than
            # 35, the edge). 0.073 s a mm, 8 % under the old one pass at 12.5 (confirmed 2026-10-11, stained the
            # underside). The kerf and fits (src/materials.ts) were read at 12.5 one pass, not re-checked at 25 + 30
            (CUT, "CUT red", {"type": "Cut", "values": [("maxPower", 100), ("maxPower2", 20), ("speed", 25)],
                              "sub": [("Cut", [("maxPower", 100), ("maxPower2", 20), ("speed", 30)])]}),
        ],
        "placeholder": set(),
    },
    "oak5": {
        "label": "oak ply 5 mm (measures 4.2), A3",
        "thickness": 4.2,                   # called 5 mm (the user); calipered 4.2 at the kerf strips, 2026-12-18
        "sheet": A3,
        # the user's picks off the eVlaser skill's oak tests (C:\Projects\Laser lightburn\oak 5 00a cut test [2] /
        # 00b engrave test, 2026-12-18), as in its machine.py: FILL 60 + scan 35, LINE 60 (poplar's own), CUT 19 + 19.
        # This copy has no LETTERS layer (the skill's oak LETTERS: 12 %, constant power)
        "layers": [
            (FILL, "FILL black", {"type": "Cut", "values": [("maxPower", 60), ("maxPower2", 20), ("speed", 133)],
                                  "sub": [("Scan", [("minPower", 10), ("maxPower", 35), ("maxPower2", 10),
                                                    ("speed", 133), ("interval", 0.22)])]}),
            (LINE, "LINE blue", {"type": "Cut", "values": [("maxPower", 60), ("maxPower2", 20), ("speed", 133)]}),
            # 19 + 19 (2026-12-18): the oak cut test found 20 + 20 the cleanest and 25 + 25 not through; fibres held
            # some fit-comb plates at 20 + 20, so the user went one notch slower ("go to 19+19"). The kerf and fits
            # below (src/materials.ts) were read at 20 + 20
            (CUT, "CUT red", {"type": "Cut", "values": [("maxPower", 100), ("maxPower2", 20), ("speed", 19),
                                                        ("overcut", 0.2)],
                              "sub": [("Cut", [("maxPower", 100), ("maxPower2", 20), ("speed", 19),
                                               ("overcut", 0.2)])]}),
        ],
        "placeholder": set(),
    },
    "card": {
        "label": "card 250-300 g/m2, A4",
        "thickness": 0.4,
        "sheet": A4,
        # PLACEHOLDER: never tested. The ply cut (100 % at 12.5 mm/s) would set card on fire.
        "layers": [
            (LINE, "LINE blue", {"type": "Cut", "values": [("maxPower", 10), ("maxPower2", 10), ("speed", 100)]}),
            (CUT, "CUT red", {"type": "Cut", "values": [("maxPower", 10), ("maxPower2", 10), ("speed", 100)]}),
        ],
        "placeholder": {LINE, CUT},
    },
}

DEFAULT_USE = {FILL: "small fills", LINE: "line engraving", CUT: "through, runs last", HATCH: "hatch"}


def layers(material, use=None):
    """[(index, name, settings)] in run order, ready for lbrn.write. `use` = {index: what is on it}, which goes
    into the layer name so the user can tell layers apart at a glance. Placeholder layers say so in their name."""
    m = MATERIALS[material]
    use = {**DEFAULT_USE, **(use or {})}
    out = []
    for n, (index, short, settings) in enumerate(m["layers"], 1):
        name = "%d %s - %s" % (n, short, use[index])
        if index in m["placeholder"]:
            name += " - PLACEHOLDER, set your own values"
        out.append((index, name, settings))
    return out
