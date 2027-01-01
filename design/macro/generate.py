#!/usr/bin/env python3
"""Derive the 256 x 32 macro netlist from the committed block exports.

    python3 design/macro/generate.py            # rewrite design/macro/sram_256x32.spice
    python3 design/macro/generate.py --check    # exit 1 if the committed export is stale

The export is one self-contained SPICE file: the `sram_256x32` top, a
128-cell `bitcell_column`, and a verbatim copy of every block export it
instantiates. Instances are connected by port name against each block's own
`.subckt` line, so a block whose interface changes stops the generator
instead of shifting a connection. No tool or PDK is needed.

Organization (spec/target-spec.md): 128 rows x 64 columns. Data bit `b` owns
columns `2b` (`ADDR[7] = 0`) and `2b + 1` (`ADDR[7] = 1`) and shares one
column mux, write driver and sense amplifier between them.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parent.parent
EXPORT = DESIGN / "macro" / "sram_256x32.spice"
TOP = "sram_256x32"
ROWS, BITS, WAYS = 128, 32, 2  # word lines, data bits, bitline pairs per data bit
COLUMNS = BITS * WAYS
BLOCKS = (
    "bitcell/bitcell.spice",
    "row_decoder/row_decoder.spice",
    "netlist/input_path.spice",
    "control/control.spice",
    "bitline/precharge.spice",
    "bitline/column_mux.spice",
    "bitline/write_driver.spice",
    "netlist/sense_amp.spice",
)
WIDTH = 100


def bus(name, width):
    return [f"{name}[{i}]" for i in reversed(range(width))]


# The external interface, most significant bit first: 81 scalar pins.
PINS = (
    [("CLK", "I"), ("CSB", "I"), ("WEB", "I")]
    + [(pin, "I") for pin in bus("WMASK", 4) + bus("ADDR", 8) + bus("DIN", BITS)]
    + [(pin, "O") for pin in bus("DOUT", BITS)]
    + [("VDD", "B"), ("VSS", "B")]
)


def subckt_ports(text):
    """Every `.subckt` of a SPICE text as name -> port list."""
    joined = re.sub(r"\n\+", " ", text)
    return {m[1]: m[2].split() for m in re.finditer(r"(?im)^\.subckt[ \t]+(\S+)[ \t]+(.*)$", joined)}


def wrap(words):
    """One SPICE card, continued with `+` so no line passes WIDTH columns."""
    lines, current = [], ""
    for word in words:
        if current and len(current) + 1 + len(word) > WIDTH:
            lines.append(current)
            current = "+ " + word
        else:
            current = f"{current} {word}" if current else word
    return lines + [current]


def pininfo():
    """Pin directions as comment cards. A `+` line would continue the `.subckt` card above."""
    lines, current = [], "*.PININFO"
    for pin, direction in PINS:
        word = f"{pin}:{direction}"
        if len(current) + 1 + len(word) > WIDTH:
            lines.append(current)
            current = "*.PININFO"
        current += " " + word
    return lines + [current]


def build(design=DESIGN):
    """The export text, from the block exports under `design`."""
    sources = {name: (design / name).read_text(encoding="utf-8") for name in BLOCKS}
    ports = {}
    for name, text in sources.items():
        for cell, cell_ports in subckt_ports(text).items():
            if cell in ports:
                raise ValueError(f"{name}: subcircuit {cell} is defined by two block exports")
            ports[cell] = cell_ports

    def instance(name, cell, nets):
        wanted = ports[cell] if cell in ports else None
        if wanted is None:
            raise ValueError(f"no block export defines subcircuit {cell}")
        if sorted(wanted) != sorted(nets):
            raise ValueError(f"{cell}: ports {wanted} do not match the connections {sorted(nets)}")
        return wrap([name, *[nets[port] for port in wanted], cell])

    rails = {"VDD": "VDD", "VSS": "VSS"}
    register_rails = {"VPWR": "VDD", "VGND": "VSS"}
    out = [
        f"* {TOP}: 256 x 32 single-port SRAM macro, {ROWS} rows x {COLUMNS} columns, 2:1 column mux.",
        "* Derived by design/macro/generate.py from the block exports copied below. Do not edit.",
        *[f"* {hashlib.sha256(text.encode('utf-8')).hexdigest()}  design/{name}"
          for name, text in sources.items()],
        "",
        *wrap([".subckt", TOP, *[pin for pin, _ in PINS]]),
        *pininfo(),
        "* One clock buffer and 46 input registers.",
        *instance("Xclkbuf", "clock_buffer", {"CLK": "CLK", "CLKI": "clki", **register_rails}),
    ]
    registered = (
        [("CSB", "csb_q"), ("WEB", "web_q")]
        + [(f"ADDR[{i}]", f"addr_q_{i}") for i in reversed(range(8))]
        + [(f"WMASK[{k}]", f"wmask_q_{k}") for k in reversed(range(4))]
        + [(f"DIN[{b}]", f"din_q_{b}") for b in reversed(range(BITS))]
    )
    for pin, q in registered:
        out += instance(f"Xreg_{q}", "input_register", {"D": pin, "CLKI": "clki", "Q": q, **register_rails})
    out += [
        "* Self-timed control and the row decoder with its word-line drivers.",
        *instance("Xcontrol", "control", {
            "CLKI": "clki", "CSB_Q": "csb_q", "WEB_Q": "web_q", "ADDR7_Q": "addr_q_7",
            "EN": "en", "PRE_B": "pre_b", "SAE": "sae", "WR": "wr", "SEL": "sel", **rails}),
        *instance("Xdecoder", "row_decoder", {
            **{f"A[{i}]": f"addr_q_{i}" for i in range(7)}, "EN": "en",
            **{f"WL[{r}]": f"wl_{r}" for r in range(ROWS)}, **rails}),
        f"* {COLUMNS} bitline pairs, each with a precharger and {ROWS} cells.",
    ]
    for c in reversed(range(COLUMNS)):
        pair = {"BL": f"bl_{c}", "BLB": f"blb_{c}"}
        out += instance(f"Xpre_{c}", "precharge", {"PRE_B": "pre_b", **pair, "VDD": "VDD"})
        out += wrap([f"Xcol_{c}", pair["BL"], pair["BLB"], *[f"wl_{r}" for r in reversed(range(ROWS))],
                     "VDD", "VSS", "bitcell_column"])
    out.append("* Per data bit: a 2:1 column mux, a byte-masked write driver and a sense amplifier.")
    for b in reversed(range(BITS)):
        common = {"IO": f"io_{b}", "IOB": f"iob_{b}"}
        out += instance(f"Xmux_{b}", "column_mux", {
            "SEL": "sel", "BL0": f"bl_{2 * b}", "BLB0": f"blb_{2 * b}",
            "BL1": f"bl_{2 * b + 1}", "BLB1": f"blb_{2 * b + 1}", **common, **rails})
        out += instance(f"Xwrite_{b}", "write_driver", {
            "WR": "wr", "MASK": f"wmask_q_{b // 8}", "DIN": f"din_q_{b}", **common, **rails})
        out += instance(f"Xsense_{b}", "sense_amp", {
            "BL": common["IO"], "BLB": common["IOB"], "SAE": "sae", **rails,
            "outp": f"sa_outp_{b}", "outn": f"sa_outn_{b}", "DOUT": f"DOUT[{b}]"})
    out += [".ends", "", f"* One column: {ROWS} cells on a bitline pair, storage nodes private to each cell.",
            *wrap([".subckt", "bitcell_column", "BL", "BLB", *[f"wl_{r}" for r in reversed(range(ROWS))],
                   "VDD", "VSS"])]
    for r in reversed(range(ROWS)):
        out += instance(f"Xcell_{r}", "bitcell", {
            "BL": "BL", "BLB": "BLB", "WL": f"wl_{r}", "Q": f"q_{r}", "QB": f"qb_{r}", **rails})
    out += [".ends", ""]
    for name, text in sources.items():
        out += [f"* ---- design/{name}", text.rstrip("\n"), ""]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with the committed export, write nothing")
    args = parser.parse_args(argv)
    text = build()
    if not args.check:
        EXPORT.write_text(text, encoding="utf-8")
        print(f"wrote {EXPORT.relative_to(DESIGN.parent)}")
        return 0
    if not EXPORT.is_file() or EXPORT.read_text(encoding="utf-8") != text:
        print(f"FAIL {EXPORT.relative_to(DESIGN.parent)} is missing or stale: "
              "run python3 design/macro/generate.py and commit the result")
        return 1
    print(f"PASS {EXPORT.relative_to(DESIGN.parent)} matches its block exports")
    return 0


if __name__ == "__main__":
    sys.exit(main())
