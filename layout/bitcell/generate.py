"""Compose the tapped 1-bit and 16-bit test layouts and the 128 x 64 array.

Coordinates are integer nanometres on the leaf's 1 nm database grid.
"""

from pathlib import Path

from klayout import db

from layout.toolchain_pin import sha256

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "upstream"
LEAF_WIDTH, LEAF_HEIGHT = 5180, 1665
X_PITCH, Y_PITCH = 5380, 2050
ROWS, COLS = 128, 64  # spec/target-spec.md, Organization row
ARRAY = f"array_{ROWS}x{COLS}"
LAYERS = {
    "nwell": (64, 20), "tap": (65, 44), "poly": (66, 20),
    "licon": (66, 44), "li": (67, 20), "mcon": (67, 44),
    "m1": (68, 20), "via": (68, 44), "m2": (69, 20),
    "via2": (69, 44), "m3": (70, 20), "nsdm": (93, 44),
    "psdm": (94, 20), "npc": (95, 20),
}
# M0 reflects about X; M90 reflects about Y.
ORIENT = ((db.Trans.R0, db.Trans.M90), (db.Trans.M0, db.Trans.R180))


def check_sources(source=SOURCE):
    for name, digest in [
        ("bitcell_6t.gds", "1890ea99a7c2e4cade2e00223dd6aa36ca0590492335093707c9f68ed3fea309"),
        ("bitcell_6t.spice", "a283a8edd5f9ed027c79a285e638f648e02bae7b9520777f62102992d7dfee80"),
    ]:
        if sha256(source / name) != digest:
            raise ValueError(f"pinned sibling input changed: {name}")


class Pen:
    """Draw rectangles, labels and contact stacks in one cell of the leaf's layout."""

    def __init__(self, ly, name):
        self.ly, self.cell = ly, ly.create_cell(name)

    def box(self, layer, box):
        self.cell.shapes(self.ly.layer(*LAYERS[layer])).insert(box)

    def rect(self, layer, left, bottom, right, upper):
        self.box(layer, db.Box(left, bottom, right, upper))

    def pad(self, layer, x, y, width):
        half = width // 2
        self.rect(layer, x - half, y - half, x + half, y + half)

    def label(self, layer, name, x, y):
        self.cell.shapes(self.ly.layer(LAYERS[layer][0], 5)).insert(db.Text(name, x, y))

    def contact_to_m2(self, x, y):
        for layer, width in (("licon", 170), ("li", 330), ("mcon", 170),
                             ("m1", 370), ("via", 150), ("m2", 370)):
            self.pad(layer, x, y, width)

    def leaf(self, leaf, row, col):
        """Place one leaf, reflecting odd rows about X and odd columns about Y."""
        flip_y, flip_x = row % 2, col % 2
        trans = db.Trans(ORIENT[flip_y][flip_x], col * X_PITCH + flip_x * LEAF_WIDTH,
                         row * Y_PITCH + flip_y * LEAF_HEIGHT)
        self.cell.insert(db.CellInstArray(leaf.cell_index(), trans))
        # The native licon.7 rule needs 120 nm of tap on two opposing
        # sides. Widen the well tap and its implant around the source cut.
        for layer, box in (("tap", db.Box(1600, 1280, 2020, 1665)),
                           ("nsdm", db.Box(1475, 1155, 2145, 1665))):
            self.box(layer, box.transformed(trans))


def wl_y(row):
    return row * Y_PITCH + (LEAF_HEIGHT - 1105 if row % 2 else 1105)


def open_leaf(source):
    ly = db.Layout()
    ly.read(str(source / "bitcell_6t.gds"))
    return ly, ly.top_cell()


def write(ly, path):
    opts = db.SaveLayoutOptions()
    opts.gds2_write_timestamps = False
    ly.write(str(path), opts)


def generate(path, side, *, fault=None, source=SOURCE):
    """Place a square of leaf instances, route its ports and close its edges."""
    ly, leaf = open_leaf(source)
    top = Pen(ly, f"tapped_{side}x{side}")
    xmax = (side - 1) * X_PITCH + LEAF_WIDTH
    ymax = (side - 1) * Y_PITCH + LEAF_HEIGHT

    for row in range(side):
        wl = wl_y(row)
        for col in range(side):
            top.leaf(leaf, row, col)
            if col and not (fault == "open_wl" and row == 0 and col == 2):
                edge = col * X_PITCH
                top.rect("poly", edge - (X_PITCH - LEAF_WIDTH) - 110, wl - 75,
                         edge + 110, wl + 75)

        # Break out the short poly row to a contacted M2 word-line pin.
        top.rect("poly", -700, wl - 75, 110, wl + 75)
        top.pad("poly", -700, wl, 370)
        top.pad("npc", -700, wl, 400)
        top.contact_to_m2(-700, wl)
        top.label("m2", f"WL{row}", -700, wl)

    vdd_y = ymax + 400
    for col in range(side):
        x = col * X_PITCH
        # One continuous well per column. Enclose the exposed edge tap and
        # bridge row channels with the same four M1 and two M2 tracks.
        top.rect("nwell", x + 1420, -180, x + 3760, ymax + 180)
        # The source implant also ends flush with the well tap. Cap an
        # exposed tap by 125 nm; between facing taps merge the same implant.
        tap_center = x + (3370 if col % 2 else 1810)
        for row in range(0, side, 2):
            edge = row * Y_PITCH + LEAF_HEIGHT
            extension = Y_PITCH - LEAF_HEIGHT if row + 1 < side else 125
            top.rect("nsdm", tap_center - 335, edge, tap_center + 335, edge + extension)
        for offset in (450, 870, 4310, 4730):
            top.rect("m1", x + offset - 70, 0, x + offset + 70, ymax)
        for offset in (1810, 3370):
            top.rect("m2", x + offset - 165, 0, x + offset + 165, vdd_y)
        bl, blb = (4730, 450) if col % 2 else (450, 4730)
        top.label("m1", f"BL{col}", x + bl, 100)
        top.label("m1", f"BLB{col}", x + blb, 100)

    top.rect("m2", 1810 - 165, vdd_y - 165, xmax - 1810 + 165, vdd_y + 165)
    top.label("m2", "VDD", 1810, vdd_y)
    # The M3 row rail picks up each column's VSS. A contacted p+ substrate
    # tap at its west end is shared by every NMOS in this test structure.
    tap_x, tap_y = -1600, 345
    top.rect("tap", tap_x - 210, tap_y - 150, tap_x + 210, tap_y + 150)
    top.rect("psdm", tap_x - 335, tap_y - 275, tap_x + 335, tap_y + 275)
    top.contact_to_m2(tap_x, tap_y)
    top.pad("via2", tap_x, tap_y, 200)
    top.rect("m3", tap_x - 200, tap_y - 200, xmax - 870, tap_y + 200)
    top.label("m3", "VSS", tap_x, tap_y)
    if fault == "narrow_m1":
        top.rect("m1", tap_x - 700, tap_y - 50, tap_x, tap_y + 50)
    write(ly, path)


def generate_array(path, *, fault=None, source=SOURCE):
    """Step one mirrored 2 x 2 unit 32 x 64 times and label the edge ports.

    The unit owns everything periodic, drawn across its west and south
    seams: word-line straps, supply rails, wells and substrate taps.
    """
    ly, leaf = open_leaf(source)
    unit = Pen(ly, "array_2x2")
    period_x, period_y = 2 * X_PITCH, 2 * Y_PITCH
    gap_x, gap_y = X_PITCH - LEAF_WIDTH, Y_PITCH - LEAF_HEIGHT
    south, north = -gap_y, period_y - gap_y
    # M3 rows start 885 nm west of a unit and stop on its east leaf strap.
    west, east = -gap_x - 685, period_x - gap_x - 685
    tap_y = -195  # 270 nm or more from the N diffusion on both sides of the seam

    for row in (0, 1):
        wl = wl_y(row)
        for col in (0, 1):
            unit.leaf(leaf, row, col)
        # Join the two columns' poly word line on a pad in their seam and
        # strap it to M3. Poly stops at the unit edge, so poly, li, M1 and
        # M2 together never connect more than one column pair.
        x = X_PITCH - gap_x // 2
        unit.rect("poly", LEAF_WIDTH - 110, wl - 185, X_PITCH + 110, wl + 185)
        unit.pad("npc", x, wl, 400)
        unit.contact_to_m2(x, wl)
        unit.pad("via2", x, wl, 200)
        unit.rect("m3", west, wl - 200, east, wl + 200)
        vss = row * Y_PITCH + (LEAF_HEIGHT - 345 if row else 345)
        unit.rect("m3", west, vss - 200, east, vss + 200)

    for col in (0, 1):
        x = col * X_PITCH
        unit.rect("nwell", x + 1420, south, x + 3760, north)
        tap_center = x + (3370 if col else 1810)
        unit.rect("nsdm", tap_center - 335, LEAF_HEIGHT, tap_center + 335, Y_PITCH)
        for offset in (450, 870, 4310, 4730):
            unit.rect("m1", x + offset - 70, south, x + offset + 70, north)
        for offset in (1810, 3370):
            unit.rect("m2", x + offset - 165, south, x + offset + 165, north)
        # One p+ substrate tap per VSS track in the south seam, offset
        # 120 nm from the track to keep its implant 390 nm from the PMOS implant.
        for track, tap in ((x + 870, x + 750), (x + 4310, x + 4430)):
            unit.rect("tap", tap - 210, tap_y - 120, tap + 210, tap_y + 120)
            unit.rect("psdm", tap - 335, tap_y - 245, tap + 335, tap_y + 245)
            unit.pad("licon", tap, tap_y, 170)
            unit.rect("li", min(tap, track) - 165, tap_y - 165, max(tap, track) + 165, tap_y + 165)
            unit.pad("mcon", track, tap_y, 170)
            unit.pad("m1", track, tap_y, 290)

    top = Pen(ly, ARRAY)
    top.cell.insert(db.CellInstArray(unit.cell.cell_index(), db.Trans(), db.Vector(period_x, 0),
                                     db.Vector(0, period_y), COLS // 2, ROWS // 2))
    xmax = (COLS - 1) * X_PITCH + LEAF_WIDTH
    ymax = (ROWS - 1) * Y_PITCH + LEAF_HEIGHT
    vdd_y = ymax + 400
    for col in range(COLS):
        x = col * X_PITCH
        for offset in (1810, 3370):
            top.rect("m2", x + offset - 165, ymax, x + offset + 165, vdd_y + 185)
            top.pad("via2", x + offset, vdd_y, 200)
        bl, blb = (4730, 450) if col % 2 else (450, 4730)
        top.label("m1", f"BL{col}", x + bl, -200)
        top.label("m1", f"BLB{col}", x + blb, -200)
    top.rect("m3", 1810 - 200, vdd_y - 200, xmax - 1810 + 200, vdd_y + 200)
    top.label("m3", "VDD", 1810, vdd_y)
    for row in range(ROWS):
        top.label("m3", f"WL{row}", -700, wl_y(row))
    top.label("m3", "VSS", -700, 345)
    if fault == "short_bl":
        # Bridge the middle column's BL to its neighbouring VSS track in a row seam.
        x, y = (COLS // 2) * X_PITCH, (ROWS // 4) * period_y + tap_y
        top.rect("m1", x + 450, y - 70, x + 870, y + 70)
    write(ly, path)


def write_reference(path):
    """One leaf per row and column: shared row and column ports, private Q/QB."""
    ports = [f"{name}{col}" for col in range(COLS) for name in ("BL", "BLB")]
    ports += [f"WL{row}" for row in range(ROWS)] + ["VDD", "VSS"]
    lines = [f"* Logical connectivity of the {ROWS} x {COLS} array. Written by generate.write_reference.",
             ".include upstream/bitcell_6t.spice", "", f".subckt {ARRAY}"]
    lines += ["+ " + " ".join(ports[i:i + 8]) for i in range(0, len(ports), 8)]
    lines += [f"X{row}_{col} BL{col} BLB{col} WL{row} VDD VSS bitcell_6t"
              for row in range(ROWS) for col in range(COLS)]
    path.write_text("\n".join([*lines, f".ends {ARRAY}"]) + "\n")
