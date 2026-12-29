"""Compose the tapped 1-bit and mirrored 16-bit layouts from the pinned leaf.

Coordinates are integer nanometres on the leaf's 1 nm database grid.
"""

from pathlib import Path

import klayout.db as db

from layout.toolchain_pin import sha256

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "upstream"
LEAF_WIDTH, LEAF_HEIGHT = 5180, 1665
X_PITCH, Y_PITCH = 5380, 2050
LAYERS = {
    "nwell": (64, 20), "tap": (65, 44), "poly": (66, 20),
    "licon": (66, 44), "li": (67, 20), "mcon": (67, 44),
    "m1": (68, 20), "via": (68, 44), "m2": (69, 20),
    "via2": (69, 44), "m3": (70, 20), "nsdm": (93, 44),
    "psdm": (94, 20), "npc": (95, 20),
}


def check_sources():
    for name, digest in [
        ("bitcell_6t.gds", "1890ea99a7c2e4cade2e00223dd6aa36ca0590492335093707c9f68ed3fea309"),
        ("bitcell_6t.spice", "a283a8edd5f9ed027c79a285e638f648e02bae7b9520777f62102992d7dfee80"),
    ]:
        if sha256(SOURCE / name) != digest:
            raise ValueError(f"pinned sibling input changed: {name}")


def generate(path, side, *, fault=None):
    """Place a square of leaf instances, route its ports and close its edges."""
    ly = db.Layout()
    ly.read(str(SOURCE / "bitcell_6t.gds"))
    leaf = ly.top_cell()
    top = ly.create_cell(f"tapped_{side}x{side}")
    xmax = (side - 1) * X_PITCH + LEAF_WIDTH
    ymax = (side - 1) * Y_PITCH + LEAF_HEIGHT

    def rect(layer, left, bottom, right, upper):
        top.shapes(ly.layer(*LAYERS[layer])).insert(db.Box(left, bottom, right, upper))

    def pad(layer, x, y, width):
        half = width // 2
        rect(layer, x - half, y - half, x + half, y + half)

    def label(layer, name, x, y):
        top.shapes(ly.layer(LAYERS[layer][0], 5)).insert(db.Text(name, x, y))

    def contact_to_m2(x, y):
        for layer, width in (("licon", 170), ("li", 330), ("mcon", 170),
                             ("m1", 370), ("via", 150), ("m2", 370)):
            pad(layer, x, y, width)

    # M0 reflects about X; M90 reflects about Y.
    orient = ((db.Trans.R0, db.Trans.M90), (db.Trans.M0, db.Trans.R180))
    for row in range(side):
        flip_y = row % 2
        y = row * Y_PITCH + flip_y * LEAF_HEIGHT
        wl = y - 1105 if flip_y else y + 1105
        for col in range(side):
            flip_x = col % 2
            x = col * X_PITCH + flip_x * LEAF_WIDTH
            trans = db.Trans(orient[flip_y][flip_x], x, y)
            top.insert(db.CellInstArray(leaf.cell_index(), trans))
            # The native licon.7 rule needs 120 nm of tap on two opposing
            # sides. Widen the well tap and its implant around the source cut.
            for layer, box in (("tap", db.Box(1600, 1280, 2020, 1665)),
                               ("nsdm", db.Box(1475, 1155, 2145, 1665))):
                top.shapes(ly.layer(*LAYERS[layer])).insert(box.transformed(trans))
            if col and not (fault == "open_wl" and row == 0 and col == 2):
                edge = col * X_PITCH
                rect("poly", edge - (X_PITCH - LEAF_WIDTH) - 110, wl - 75,
                     edge + 110, wl + 75)

        # Break out the short poly row to a contacted M2 word-line pin.
        rect("poly", -700, wl - 75, 110, wl + 75)
        pad("poly", -700, wl, 370)
        pad("npc", -700, wl, 400)
        contact_to_m2(-700, wl)
        label("m2", f"WL{row}", -700, wl)

    vdd_y = ymax + 400
    for col in range(side):
        x = col * X_PITCH
        # One continuous well per column. Enclose the exposed edge tap and
        # bridge row channels with the same four M1 and two M2 tracks.
        rect("nwell", x + 1420, -180, x + 3760, ymax + 180)
        # The source implant also ends flush with the well tap. Cap an
        # exposed tap by 125 nm; between facing taps merge the same implant.
        tap_center = x + (3370 if col % 2 else 1810)
        for row in range(0, side, 2):
            edge = row * Y_PITCH + LEAF_HEIGHT
            extension = Y_PITCH - LEAF_HEIGHT if row + 1 < side else 125
            rect("nsdm", tap_center - 335, edge, tap_center + 335, edge + extension)
        for offset in (450, 870, 4310, 4730):
            rect("m1", x + offset - 70, 0, x + offset + 70, ymax)
        for offset in (1810, 3370):
            rect("m2", x + offset - 165, 0, x + offset + 165, vdd_y)
        bl, blb = (4730, 450) if col % 2 else (450, 4730)
        label("m1", f"BL{col}", x + bl, 100)
        label("m1", f"BLB{col}", x + blb, 100)

    rect("m2", 1810 - 165, vdd_y - 165, xmax - 1810 + 165, vdd_y + 165)
    label("m2", "VDD", 1810, vdd_y)
    # The M3 row rail picks up each column's VSS. A contacted p+ substrate
    # tap at its west end is shared by every NMOS in this test structure.
    tap_x, tap_y = -1600, 345
    rect("tap", tap_x - 210, tap_y - 150, tap_x + 210, tap_y + 150)
    rect("psdm", tap_x - 335, tap_y - 275, tap_x + 335, tap_y + 275)
    contact_to_m2(tap_x, tap_y)
    pad("via2", tap_x, tap_y, 200)
    rect("m3", tap_x - 200, tap_y - 200, xmax - 870, tap_y + 200)
    label("m3", "VSS", tap_x, tap_y)
    if fault == "narrow_m1":
        rect("m1", tap_x - 700, tap_y - 50, tap_x, tap_y + 50)

    opts = db.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    ly.write(str(path), opts)
