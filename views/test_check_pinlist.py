"""Tests for views/check_pinlist.py, the pin-list validator across the
spec/README, the behavioural Verilog model, the macro SPICE netlist, the LEF
and the Liberty views.

Every fixture here is synthetic: each writer renders the same pin list in one
view's syntax, so a consistent set round-trips to zero errors, and a planted
defect (a dropped pin, a renamed pin, a bus-width or direction change) fails
naming the view and the pin. A source that is missing is an explicit skip, never
a silent pass; a source that is present but unreadable is an error, never a
skip. The ``iverilog`` smoke check is driven through injected tool lookup and
process runners so the skip (tool absent), the failure (compiler error, bench
verdict FAIL) and the pass are all exercised without a simulator; the committed
model and bench are compiled for real when ``iverilog`` is on PATH.

Run: python3 views/test_check_pinlist.py   (or unittest / pytest discovery)
"""

from __future__ import annotations

import contextlib
import importlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

cp = importlib.import_module("check_pinlist")  # views/ put on sys.path above

MODEL = os.path.join(HERE, "sram_256x32.v")
BENCH = os.path.join(HERE, "tb_sram_256x32.v")
# A path that exists for the scripted-runner smoke tests, which never read it.
ANY_FILE = os.path.abspath(__file__)

# The specified interface (CLK, CSB, WEB, WMASK[3:0],
# ADDR[7:0], DIN[31:0], DOUT[31:0]) plus the two supplies.
PINS = [
    cp.Pin("CLK", "input"),
    cp.Pin("CSB", "input"),
    cp.Pin("WEB", "input"),
    cp.Pin("WMASK", "input", 0, 3),
    cp.Pin("ADDR", "input", 0, 7),
    cp.Pin("DIN", "input", 0, 31),
    cp.Pin("DOUT", "output", 0, 31),
    cp.Pin("VDD", "inout"),
    cp.Pin("VSS", "inout"),
]


def _range(pin: cp.Pin) -> str:
    return "" if pin.lo is None else f"[{pin.hi}:{pin.lo}] "


def verilog(pins: list[cp.Pin]) -> str:
    rows = [f"    {p.direction} wire {_range(p)}{p.name}" for p in pins]
    return (
        "`timescale 1ns/1ps\n"
        "// the model header under test\n"
        "module sram_256x32 (\n" + ",\n".join(rows) + "\n);\nendmodule\n"
    )


def lef_pin(name: str, direction: str) -> str:
    """One LEF ``PIN`` block, as ``klt lef-abstract`` lays it out."""
    return (
        f"  PIN {name}\n"
        f"    DIRECTION {direction.upper()} ;\n"
        "    USE SIGNAL ;\n"
        "    PORT\n"
        "      LAYER li1 ;\n"
        "        RECT 0 0 100 100 ;\n"
        "    END\n"
        f"  END {name}\n"
    )


def lef(pins: list[cp.Pin]) -> str:
    out = 'VERSION 5.7 ;\nBUSBITCHARS "[]" ;\nMACRO sram_256x32\n  CLASS BLOCK ;\n'
    for p in pins:
        names = (
            [p.name]
            if p.lo is None
            else [f"{p.name}[{b}]" for b in range(p.lo, p.hi + 1)]
        )
        for name in names:
            out += lef_pin(name, p.direction)
    return out + "END sram_256x32\nEND LIBRARY\n"


def liberty(pins: list[cp.Pin], bits_as_pins: bool = False) -> str:
    out = [
        "/* a Liberty view */",
        "library (sram_256x32__tt_025C_1v80) {",
        "  delay_model : table_lookup ;",
    ]
    for p in pins:
        if p.lo is not None:
            out += [
                f"  type ({p.name}_BUS) {{",
                "    base_type : array ;",
                f"    bit_width : {p.width} ;",
                f"    bit_from : {p.hi} ;",
                f"    bit_to : {p.lo} ;",
                "    downto : true ;",
                "  }",
            ]
    out.append("  cell (sram_256x32) {")
    for p in pins:
        if p.direction == "inout":
            out += [
                f"    pg_pin ({p.name}) {{",
                f"      voltage_name : {p.name} ;",
                "      pg_type : primary_power ;",
                "    }",
            ]
        else:
            kind = "bus" if p.lo is not None and not bits_as_pins else "pin"
            names = (
                [f"{p.name}[{b}]" for b in range(p.lo, p.hi + 1)]
                if kind == "pin" and p.lo is not None
                else [p.name]
            )
            for name in names:
                out.append(f"    {kind} ({name}) {{")
                if kind == "bus":
                    out.append(f"      bus_type : {p.name}_BUS ;")
                out += [
                    f"      direction : {p.direction} ;",
                    "      timing () {",
                    '        related_pin : "CLK" ;',
                    "        timing_type : rising_edge ;",
                    "        cell_rise (scalar) {",
                    '          values ("1.234") ;',
                    "        }",
                    "      }",
                    "    }",
                ]
    return "\n".join(out + ["  }", "}", ""])


def spice(pins: list[cp.Pin], pininfo: bool = True) -> str:
    """The macro netlist's top, as design/macro/generate.py lays it out."""
    letters = {"input": "I", "output": "O", "inout": "B"}
    names, info = [], []
    for p in pins:
        bits = (
            [p.name]
            if p.lo is None
            else [f"{p.name}[{b}]" for b in range(p.hi, p.lo - 1, -1)]
        )
        names += bits
        info += [f"{bit}:{letters[p.direction]}" for bit in bits]
    half = len(names) // 2
    out = [
        "* a macro netlist",
        ".subckt sram_256x32 " + " ".join(names[:half]),
        "+ " + " ".join(names[half:]),
    ]
    if pininfo:
        out += ["*.PININFO " + " ".join(info[:half]), "*.PININFO " + " ".join(info[half:])]
    out += [
        "Xclkbuf CLK clki VDD VSS clock_buffer",
        "Xcol_0 bl_0 blb_0 wl_1",
        "+ wl_0 VDD VSS bitcell_column",
        ".ends",
        "",
        ".subckt clock_buffer CLK CLKI VPWR VGND",
        "*.PININFO CLK:I CLKI:O VPWR:B VGND:B",
        ".ends",
    ]
    return "\n".join(out) + "\n"


MARKDOWN_PREAMBLE = (
    "# Spec\n\n"
    "| Parameter | Target |\n|---|---|\n| Organization | 256 words x 32 bits |\n\n"
    "## Interface\n\n"
)


def markdown(pins: list[cp.Pin], width_column: bool = True) -> str:
    head = (
        "| Pin | Direction | Width | Description |\n|---|---|---|---|\n"
        if width_column
        else "| Pin | Direction | Description |\n|---|---|---|\n"
    )
    rows = []
    for p in pins:
        name = f"`{p.name}{_range(p).strip()}`" if p.lo is not None else f"`{p.name}`"
        if width_column:
            rows.append(f"| {name} | {p.direction} | {p.width} | a pin |")
        else:
            rows.append(f"| {name} | {p.direction} | a pin |")
    return MARKDOWN_PREAMBLE + head + "\n".join(rows) + "\n"


def without(pins: list[cp.Pin], name: str) -> list[cp.Pin]:
    return [p for p in pins if p.name != name]


def renamed(pins: list[cp.Pin], old: str, new: str) -> list[cp.Pin]:
    return [p._replace(name=new) if p.name == old else p for p in pins]


def resized(pins: list[cp.Pin], name: str, lo: int, hi: int) -> list[cp.Pin]:
    return [p._replace(lo=lo, hi=hi) if p.name == name else p for p in pins]


def redirected(pins: list[cp.Pin], name: str, direction: str) -> list[cp.Pin]:
    return [p._replace(direction=direction) if p.name == name else p for p in pins]


def consistent() -> list[cp.Source]:
    return [
        cp.Source("markdown", "spec:spec/target-spec.md", markdown(PINS)),
        cp.Source("markdown", "readme:views/README.md", markdown(PINS)),
        cp.Source("verilog", "verilog:views/sram_256x32.v", verilog(PINS)),
        cp.Source("lef", "lef:views/sram_256x32.lef", lef(PINS)),
        cp.Source(
            "liberty", "liberty:views/sram_256x32__tt_025C_1v80.lib", liberty(PINS)
        ),
    ]


def with_netlist(pins: list[cp.Pin]) -> list[cp.Source]:
    """The consistent views plus a macro netlist exposing ``pins``."""
    return consistent() + [
        cp.Source("spice", "spice:design/macro/sram_256x32.spice", spice(pins))
    ]


def swapped(sources: list[cp.Source], of_kind: str, **changes) -> list[cp.Source]:
    """Replace the first source of ``of_kind`` -- the reference when that is the spec."""
    out = list(sources)
    index = next(i for i, s in enumerate(out) if s.kind == of_kind)
    out[index] = out[index]._replace(**changes)
    return out


def at(sources: list[cp.Source], label: str, **changes) -> list[cp.Source]:
    """Replace the source labelled ``label``."""
    out = list(sources)
    index = next(i for i, s in enumerate(out) if s.label == label)
    out[index] = out[index]._replace(**changes)
    return out


def one_error(sources: list[cp.Source]) -> str:
    report = cp.validate(sources)
    assert len(report.errors) == 1, report.errors
    assert report.skips == [], report.skips
    return report.errors[0]


class PinTests(unittest.TestCase):
    def test_width(self):
        self.assertEqual(cp.Pin("CLK", "input").width, 1)
        self.assertEqual(cp.Pin("ADDR", "input", 0, 7).width, 8)
        self.assertEqual(str(cp.Pin("ADDR", "input", 0, 7)), "ADDR[7:0]")
        self.assertEqual(str(cp.Pin("CLK", "input")), "CLK")


class VerilogParserTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(cp.verilog_pins(verilog(PINS)), PINS)

    def test_output_reg_and_grouped_declaration(self):
        text = (
            verilog(PINS)
            .replace("    input wire [7:0] ADDR", "    input wire [7:0] ADDR, SPARE")
            .replace("output wire ", "output reg  ")
        )
        pins = {p.name: p for p in cp.verilog_pins(text)}
        self.assertEqual(pins["SPARE"], cp.Pin("SPARE", "input", 0, 7))
        self.assertEqual(pins["DOUT"], cp.Pin("DOUT", "output", 0, 31))

    def test_ascending_range_is_the_same_bits(self):
        pins = {
            p.name: p
            for p in cp.verilog_pins(verilog(PINS).replace("[7:0] ADDR", "[0:7] ADDR"))
        }
        self.assertEqual(pins["ADDR"], cp.Pin("ADDR", "input", 0, 7))

    def test_comments_in_the_header_are_ignored(self):
        text = (
            verilog(PINS)
            .replace("    input wire CSB,", "    input wire CSB, /* chip select */")
            .replace(
                "module sram_256x32 (",
                "// module sram_256x32_fake ();\nmodule sram_256x32 (",
            )
        )
        self.assertEqual(cp.verilog_pins(text), PINS)

    def test_duplicate_port_refused(self):
        with self.assertRaisesRegex(cp.PinError, "duplicate"):
            cp.verilog_pins(verilog(PINS + [cp.Pin("CLK", "input")]))

    def test_port_without_direction_refused(self):
        with self.assertRaisesRegex(cp.PinError, "direction"):
            cp.verilog_pins("module sram_256x32 (A, B);\nendmodule\n")

    def test_module_header_missing_refused(self):
        with self.assertRaisesRegex(cp.PinError, "no module sram_256x32"):
            cp.verilog_pins("module other ();\nendmodule\n")

    def test_unsupported_port_declaration_refused(self):
        with self.assertRaises(cp.PinError):
            cp.verilog_pins(
                "module sram_256x32 (#(parameter W = 8) (input wire A));\nendmodule\n"
            )


class LefParserTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(cp.lef_pins(lef(PINS)), PINS)

    def test_keywords_are_case_insensitive_names_are_not(self):
        text = (
            lef([cp.Pin("Clk", "input")])
            .replace("PIN Clk", "pin Clk")
            .replace("DIRECTION INPUT", "direction INPUT")
        )
        self.assertEqual(cp.lef_pins(text), [cp.Pin("Clk", "input")])

    def test_pin_without_direction_refused(self):
        block = lef_pin("CLK", "input")
        text = lef(PINS).replace(block, block.replace("    DIRECTION INPUT ;\n", ""))
        self.assertNotIn(block, text)
        with self.assertRaisesRegex(cp.PinError, "CLK.*DIRECTION"):
            cp.lef_pins(text)

    def test_non_contiguous_bus_refused(self):
        block = lef_pin("ADDR[3]", "input")
        text = lef(PINS)
        self.assertIn(block, text)
        with self.assertRaisesRegex(cp.PinError, "ADDR.*contiguous"):
            cp.lef_pins(text.replace(block, ""))

    def test_duplicate_pin_refused(self):
        block = lef_pin("CLK", "input")
        with self.assertRaisesRegex(cp.PinError, "duplicate"):
            cp.lef_pins(lef(PINS).replace(block, block + block))

    def test_macro_missing_refused(self):
        text = (
            lef(PINS)
            .replace("MACRO sram_256x32\n", "")
            .replace("END sram_256x32\n", "")
        )
        with self.assertRaisesRegex(cp.PinError, "no MACRO"):
            cp.lef_pins(text)

    def test_unclosed_pin_refused(self):
        with self.assertRaisesRegex(cp.PinError, "unclosed"):
            cp.lef_pins(lef(PINS).replace("  END VSS\n", ""))


class SpiceParserTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(cp.spice_pins(spice(PINS)), PINS)

    def test_the_interface_is_81_scalar_ports(self):
        self.assertEqual(sum(pin.width for pin in cp.spice_pins(spice(PINS))), 81)

    def test_only_the_macro_top_is_read(self):
        # the instance cards, their continuation lines and the other
        # subcircuit's ports and PININFO are not the macro's pins
        names = [pin.name for pin in cp.spice_pins(spice(PINS))]
        self.assertNotIn("CLKI", names)
        self.assertNotIn("wl_0", names)

    def test_a_dropped_bus_bit_refused(self):
        text = spice(PINS).replace(" DIN[5] ", " ").replace(" DIN[5]:I ", " ")
        with self.assertRaisesRegex(cp.PinError, "DIN.*contiguous"):
            cp.spice_pins(text)

    def test_a_port_without_a_direction_refused(self):
        text = spice(PINS).replace(" WEB:I ", " ")
        with self.assertRaisesRegex(cp.PinError, "no \\*.PININFO direction for WEB"):
            cp.spice_pins(text)

    def test_pininfo_naming_no_port_refused(self):
        text = spice(PINS).replace(".subckt sram_256x32 CLK CSB WEB ", ".subckt sram_256x32 CLK CSB ")
        with self.assertRaisesRegex(cp.PinError, "PININFO names WEB"):
            cp.spice_pins(text)

    def test_a_continued_pininfo_card_becomes_ports_as_a_simulator_reads_it(self):
        text = spice(PINS).replace("\n*.PININFO DIN", "\n+ DIN", 1)
        if text == spice(PINS):  # the second card starts elsewhere; continue it anyway
            first, second = [l for l in spice(PINS).splitlines() if l.startswith("*.PININFO")]
            text = spice(PINS).replace(second, "+" + second[len("*.PININFO"):])
        with self.assertRaises(cp.PinError):
            cp.spice_pins(text)

    def test_subckt_missing_refused(self):
        with self.assertRaisesRegex(cp.PinError, "no .subckt sram_256x32"):
            cp.spice_pins(spice(PINS).replace(".subckt sram_256x32 ", ".subckt other "))

    def test_subckt_defined_twice_refused(self):
        with self.assertRaisesRegex(cp.PinError, "defined twice"):
            cp.spice_pins(spice(PINS) + spice(PINS))

    def test_unknown_direction_letter_refused(self):
        with self.assertRaisesRegex(cp.PinError, "PININFO entry 'CLK:X'"):
            cp.spice_pins(spice(PINS).replace(" CLK:I ", " CLK:X "))


class LibertyParserTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(cp.liberty_pins(liberty(PINS)), PINS)

    def test_bus_bits_declared_as_pins_group_into_the_bus(self):
        pins = {p.name: p for p in cp.liberty_pins(liberty(PINS, bits_as_pins=True))}
        self.assertEqual(pins["WMASK"], cp.Pin("WMASK", "input", 0, 3))
        self.assertEqual(pins["ADDR"], cp.Pin("ADDR", "input", 0, 7))
        self.assertEqual(pins["CLK"], cp.Pin("CLK", "input"))

    def test_bus_without_a_type_refused(self):
        with self.assertRaisesRegex(cp.PinError, "WMASK.*bus_type"):
            cp.liberty_pins(
                liberty(PINS).replace("bus_type : WMASK_BUS ;", "bus_type : MISSING ;")
            )

    def test_type_width_disagreeing_with_its_range_refused(self):
        with self.assertRaisesRegex(cp.PinError, "ADDR_BUS.*bit_width"):
            cp.liberty_pins(liberty(PINS).replace("bit_width : 8 ;", "bit_width : 7 ;"))

    def test_cell_missing_refused(self):
        with self.assertRaisesRegex(cp.PinError, "no cell"):
            cp.liberty_pins(
                liberty(PINS).replace(
                    "  cell (sram_256x32) {", "  group (sram_256x32) {"
                )
            )

    def test_duplicate_pin_refused(self):
        pin = "    pin (CLK) {\n      direction : input ;\n"
        with self.assertRaisesRegex(cp.PinError, "duplicate"):
            cp.liberty_pins(
                liberty(PINS).replace(pin, pin.replace("CLK", "CSB") + "    }\n" + pin)
            )

    def test_backslash_continuation_and_line_comments(self):
        text = (
            liberty(PINS)
            .replace(
                "    pin (CLK) {",
                "    pin (CLK) { // clock\n      capacitance : 0.001 ;",
            )
            .replace(
                'direction : input ;\n      timing () {\n        related_pin : "CLK" ;',
                'direction : \\\n        input ;\n      timing () {\n        related_pin : "CLK" ;',
                1,
            )
        )
        self.assertIn("\\\n", text)
        self.assertEqual(cp.liberty_pins(text), PINS)


class MarkdownParserTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(cp.markdown_pins(markdown(PINS)), PINS)
        self.assertEqual(cp.markdown_pins(markdown(PINS, width_column=False)), PINS)

    def test_width_column_alone_declares_the_bus(self):
        rows = [
            "| Pin | Direction | Bits |",
            "|---|---|---|",
            "| `ADDR` | input | 8 |",
            "| `CLK` | input | 1 |",
        ]
        self.assertEqual(
            cp.markdown_pins("\n".join(rows)),
            [cp.Pin("ADDR", "input", 0, 7), cp.Pin("CLK", "input")],
        )

    def test_width_disagreeing_with_the_range_refused(self):
        text = markdown(PINS).replace(
            "| `ADDR[7:0]` | input | 8 |", "| `ADDR[7:0]` | input | 7 |"
        )
        with self.assertRaisesRegex(cp.PinError, "ADDR.*8.*7"):
            cp.markdown_pins(text)

    def test_pin_table_missing_refused(self):
        with self.assertRaisesRegex(cp.PinError, "no pin table"):
            cp.markdown_pins(MARKDOWN_PREAMBLE + "No table here.\n")

    def test_unknown_direction_refused(self):
        with self.assertRaisesRegex(cp.PinError, "DOUT.*direction"):
            cp.markdown_pins(
                markdown(PINS).replace(
                    "| `DOUT[31:0]` | output |", "| `DOUT[31:0]` | tristate |"
                )
            )

    def test_duplicate_pin_refused(self):
        row = "| `CLK` | input | 1 | a pin |\n"
        with self.assertRaisesRegex(cp.PinError, "duplicate"):
            cp.markdown_pins(markdown(PINS) + row)

    def test_upper_case_direction_normalised(self):
        self.assertEqual(
            cp.markdown_pins(markdown(PINS).replace("| input |", "| INPUT |")), PINS
        )


class ValidateTests(unittest.TestCase):
    def test_consistent_sources_agree(self):
        report = cp.validate(consistent())
        self.assertEqual((report.errors, report.skips), ([], []))
        self.assertEqual(len(report.compared), 4)
        self.assertTrue(
            all(
                pair.startswith("spec:spec/target-spec.md <-> ")
                for pair in report.compared
            )
        )

    def test_missing_pin_fails(self):
        sources = swapped(consistent(), "verilog", text=verilog(without(PINS, "WEB")))
        error = one_error(sources)
        for needle in (
            "verilog:views/sram_256x32.v",
            "WEB",
            "spec:spec/target-spec.md",
        ):
            self.assertIn(needle, error)

    def test_renamed_pin_fails(self):
        sources = swapped(consistent(), "lef", text=lef(renamed(PINS, "DOUT", "Q")))
        error = one_error(sources)
        for needle in (
            "lef:views/sram_256x32.lef",
            "missing DOUT",
            "extra Q",
            "renamed",
        ):
            self.assertIn(needle, error)

    def test_a_spice_top_with_other_pins_fails(self):
        wrong = [cp.Pin("WRONG_INPUT", "input"), cp.Pin("VDD", "inout"), cp.Pin("VSS", "inout")]
        self.assertEqual(cp.validate(with_netlist(PINS)).errors, [])
        error = one_error(with_netlist(wrong))
        self.assertIn("spice:design/macro/sram_256x32.spice: missing CLK, CSB, WEB", error)
        self.assertIn("extra WRONG_INPUT", error)

    def test_a_spice_top_missing_the_top_bus_bit_fails(self):
        error = one_error(with_netlist(resized(PINS, "DOUT", 0, 30)))
        self.assertIn("DOUT[30:0] (31 bits)", error)

    def test_a_spice_top_missing_a_supply_fails(self):
        error = one_error(with_netlist(without(PINS, "VSS")))
        self.assertIn("missing VSS", error)

    def test_bus_width_difference_fails(self):
        sources = swapped(
            consistent(), "liberty", text=liberty(resized(PINS, "WMASK", 0, 7))
        )
        error = one_error(sources)
        for needle in (
            "liberty:views/sram_256x32__tt_025C_1v80.lib",
            "WMASK",
            "[3:0]",
            "[7:0]",
        ):
            self.assertIn(needle, error)

    def test_direction_difference_fails(self):
        sources = at(
            consistent(),
            "readme:views/README.md",
            text=markdown(redirected(PINS, "DOUT", "input")),
        )
        error = one_error(sources)
        for needle in (
            "readme:views/README.md",
            "DOUT",
            "input",
            "output",
            "spec:spec/target-spec.md",
        ):
            self.assertIn(needle, error)

    def test_a_defect_in_the_reference_is_reported_against_every_other_source(self):
        sources = swapped(
            consistent(), "markdown", text=markdown(redirected(PINS, "DOUT", "input"))
        )
        report = cp.validate(sources)
        self.assertEqual(len(report.errors), 4, report.errors)
        self.assertTrue(
            all("spec:spec/target-spec.md says 'input'" in e for e in report.errors)
        )

    def test_every_defect_is_reported_not_only_the_first(self):
        text = verilog(redirected(without(PINS, "WEB"), "DOUT", "input"))
        report = cp.validate(swapped(consistent(), "verilog", text=text))
        self.assertEqual(len(report.errors), 2, report.errors)
        self.assertIn("missing WEB", report.errors[0])
        self.assertIn("DOUT direction", report.errors[1])

    def test_first_present_source_is_the_reference(self):
        sources = swapped(
            consistent(), "markdown", text=None, skip_reason="spec not ratified yet"
        )
        sources = swapped(sources, "verilog", text=verilog(without(PINS, "WEB")))
        report = cp.validate(sources)
        self.assertEqual(
            report.skips, ["spec:spec/target-spec.md: spec not ratified yet"]
        )
        self.assertEqual(len(report.compared), 3)
        self.assertTrue(
            all(
                pair.startswith("readme:views/README.md <-> ")
                for pair in report.compared
            )
        )
        self.assertIn("missing WEB", report.errors[0])
        self.assertIn("readme:views/README.md", report.errors[0])

    def test_each_missing_source_is_an_explicit_skip(self):
        for source in consistent():
            report = cp.validate(
                at(consistent(), source.label, text=None, skip_reason="file not found")
            )
            self.assertEqual(report.errors, [], (source.label, report.errors))
            self.assertEqual(
                report.skips, [f"{source.label}: file not found"], source.label
            )

    def test_all_sources_missing_skips_every_one(self):
        sources = [s._replace(text=None, skip_reason="absent") for s in consistent()]
        report = cp.validate(sources)
        self.assertEqual(report.errors, [])
        self.assertEqual(len(report.skips), len(sources))
        self.assertEqual(report.compared, [])

    def test_missing_source_without_a_reason_is_refused(self):
        with self.assertRaisesRegex(ValueError, "skip_reason"):
            cp.validate(swapped(consistent(), "lef", text=None))

    def test_present_but_unreadable_source_is_an_error_never_a_skip(self):
        sources = swapped(consistent(), "markdown", text="# Spec\n\nNo pin table.\n")
        report = cp.validate(sources)
        self.assertEqual(len(report.errors), 1, report.errors)
        self.assertIn("spec:spec/target-spec.md", report.errors[0])
        self.assertEqual(report.skips, [])

    def test_unknown_kind_is_refused(self):
        with self.assertRaisesRegex(ValueError, "kind"):
            # "spice" was the example here until the macro netlist became a source
            cp.validate(swapped(consistent(), "lef", kind="gds"))


class FakeRun:
    """A subprocess.run stand-in returning scripted results in call order."""

    def __init__(self, *results: tuple[int, str, str]):
        self.results, self.commands = list(results), []

    def __call__(self, command, **kwargs):
        self.commands.append(command)
        returncode, stdout, stderr = self.results.pop(0)
        return subprocess.CompletedProcess(command, returncode, stdout, stderr)


PRESENT = {tool: f"/usr/bin/{tool}" for tool in ("iverilog", "vvp")}


class SmokeTests(unittest.TestCase):
    def test_iverilog_absent_skips_with_an_explicit_reason(self):
        run = FakeRun()
        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=lambda tool: None, run=run)
        self.assertEqual(smoke.status, "skip")
        self.assertIn("iverilog", smoke.detail)
        self.assertEqual(run.commands, [])

    def test_vvp_absent_skips_naming_it(self):
        run = FakeRun()

        def which(tool):
            return None if tool == "vvp" else PRESENT[tool]

        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=which, run=run)
        self.assertEqual(smoke.status, "skip")
        self.assertIn("vvp", smoke.detail)
        self.assertEqual(run.commands, [])

    def test_compile_failure_fails_with_the_compiler_diagnostic(self):
        run = FakeRun((1, "", "syntax error near CLK"))
        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=PRESENT.get, run=run)
        self.assertEqual(smoke.status, "fail")
        self.assertIn("syntax error near CLK", smoke.detail)
        self.assertEqual(len(run.commands), 1)

    def test_bench_fail_verdict_fails(self):
        run = FakeRun(
            (0, "", ""),
            (0, "  FAIL masked write\nTB-RESULT: FAIL (1 check error(s))\n", ""),
        )
        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=PRESENT.get, run=run)
        self.assertEqual(smoke.status, "fail")
        self.assertIn("TB-RESULT: FAIL", smoke.detail)
        self.assertEqual([command[0] for command in run.commands], ["iverilog", "vvp"])

    def test_bench_without_a_pass_verdict_fails(self):
        run = FakeRun((0, "", ""), (0, "  ok something\n", ""))
        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=PRESENT.get, run=run)
        self.assertEqual(smoke.status, "fail")
        self.assertIn("ok something", smoke.detail)

    def test_bench_pass_verdict_passes(self):
        run = FakeRun((0, "", ""), (0, "  ok read\nTB-RESULT: PASS (all checks)\n", ""))
        smoke = cp.smoke_iverilog(ANY_FILE, ANY_FILE, which=PRESENT.get, run=run)
        self.assertEqual(smoke.status, "pass")
        self.assertEqual(smoke.detail, "TB-RESULT: PASS (all checks)")

    def test_compile_only_pass(self):
        run = FakeRun((0, "", ""))
        smoke = cp.smoke_iverilog(ANY_FILE, None, which=PRESENT.get, run=run)
        self.assertEqual(smoke.status, "pass")
        self.assertEqual(len(run.commands), 1)
        self.assertEqual(
            run.commands[0][1:], ["-g2012", "-Wall", "-o", run.commands[0][4], ANY_FILE]
        )

    def test_missing_bench_fails_rather_than_skips(self):
        run = FakeRun()
        smoke = cp.smoke_iverilog(
            ANY_FILE, os.path.join(HERE, "absent_tb.v"), which=PRESENT.get, run=run
        )
        self.assertEqual(smoke.status, "fail")
        self.assertIn("absent_tb.v", smoke.detail)
        self.assertEqual(run.commands, [])

    @unittest.skipUnless(
        shutil.which("iverilog") and shutil.which("vvp"), "iverilog not on PATH"
    )
    def test_committed_model_and_bench_pass_under_iverilog(self):
        smoke = cp.smoke_iverilog(MODEL, BENCH)
        self.assertEqual(smoke.status, "pass", smoke.detail)
        self.assertIn("TB-RESULT: PASS", smoke.detail)

    @unittest.skipUnless(shutil.which("iverilog"), "iverilog not on PATH")
    def test_committed_model_compiles_without_warnings(self):
        smoke = cp.smoke_iverilog(MODEL, None)
        self.assertEqual(smoke.status, "pass", smoke.detail)
        self.assertEqual(smoke.detail.strip(), "", smoke.detail)


class CliTests(unittest.TestCase):
    def test_this_tree_validates_cleanly_with_explicit_skips(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cp.main([])
        lines = out.getvalue().splitlines()
        self.assertEqual(code, 0, out.getvalue())
        skipped = [line for line in lines if line.startswith("SKIP ")]
        for line in skipped:
            self.assertRegex(line, r"^SKIP \S+: \S")
        self.assertTrue(
            any(
                "views/sram_256x32.v" in line
                for line in lines
                if line.startswith("PASS ")
            ),
            out.getvalue(),
        )

    def copy_views(self) -> tuple[tempfile.TemporaryDirectory, Path]:
        # no bench in the copy: the smoke then compiles the model only, so
        # the exit code is the pin defect's alone
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        shutil.copytree(
            Path(HERE).parent / "views",
            root / "views",
            ignore=shutil.ignore_patterns("tb_*", "__pycache__"),
        )
        self.addCleanup(tmp.cleanup)
        return tmp, root

    def run_cli(self, root: Path) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cp.main(["--root", str(root)])
        return code, out.getvalue()

    def test_the_committed_macro_netlist_is_compared(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cp.main([])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn(
            "<-> spice:design/macro/sram_256x32.spice: pins agree", out.getvalue()
        )

    def copy_netlist(self, root: Path, edit) -> None:
        source = Path(HERE).parent / cp.NETLIST
        (root / cp.NETLIST).parent.mkdir(parents=True)
        (root / cp.NETLIST).write_text(edit(source.read_text()))

    def test_a_renamed_netlist_port_fails_the_cli(self):
        _, root = self.copy_views()
        self.copy_netlist(
            root, lambda text: text.replace(" WEB ", " WEN ", 1).replace(" WEB:I ", " WEN:I ", 1)
        )
        code, out = self.run_cli(root)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL spice:design/macro/sram_256x32.spice: missing WEB", out)
        self.assertIn("extra WEN", out)

    def test_a_dropped_netlist_bus_bit_fails_the_cli(self):
        _, root = self.copy_views()
        self.copy_netlist(
            root, lambda text: text.replace(" ADDR[7] ", " ", 1).replace(" ADDR[7]:I ", " ", 1)
        )
        code, out = self.run_cli(root)
        self.assertEqual(code, 1, out)
        self.assertIn("ADDR[6:0] (7 bits)", out)

    def test_a_missing_netlist_is_an_explicit_skip(self):
        _, root = self.copy_views()
        code, out = self.run_cli(root)
        self.assertEqual(code, 0, out)
        self.assertIn("SKIP spice:design/macro/sram_256x32.spice:", out)

    def test_a_planted_model_defect_fails_the_cli(self):
        _, root = self.copy_views()
        model = root / "views" / "sram_256x32.v"
        model.write_text(model.read_text().replace("    input  wire        WEB,\n", ""))
        code, out = self.run_cli(root)
        self.assertEqual(code, 1, out)
        self.assertIn(
            "FAIL verilog:views/sram_256x32.v: missing WEB (in readme:views/README.md)",
            out,
        )

    def test_a_planted_readme_width_defect_fails_the_cli(self):
        _, root = self.copy_views()
        readme = root / "views" / "README.md"
        readme.write_text(
            readme.read_text().replace(
                "| `ADDR[7:0]` | input | 8 |", "| `ADDR[5:0]` | input | 6 |"
            )
        )
        code, out = self.run_cli(root)
        self.assertEqual(code, 1, out)
        self.assertIn(
            "FAIL verilog:views/sram_256x32.v: ADDR[7:0] (8 bits), readme:views/README.md says ADDR[5:0] (6 bits)",
            out,
        )

    def test_an_unreadable_present_source_fails_the_cli_and_says_why(self):
        _, root = self.copy_views()
        readme = root / "views" / "README.md"
        readme.write_text(
            readme.read_text().replace(
                "| `ADDR[7:0]` | input | 8 |", "| `ADDR[7:0]` | input | 6 |"
            )
        )
        code, out = self.run_cli(root)
        self.assertEqual(code, 1, out)
        self.assertIn(
            "FAIL readme:views/README.md: ADDR[7:0] is 8 bit(s), the width column says 6",
            out,
        )
        self.assertNotIn("SKIP readme", out)

    def test_a_missing_readme_is_an_explicit_skip(self):
        _, root = self.copy_views()
        (root / "views" / "README.md").unlink()
        code, out = self.run_cli(root)
        self.assertEqual(code, 0, out)
        self.assertIn("SKIP readme:views/README.md: views/README.md not found", out)
        self.assertIn("NOTE: fewer than two sources are present and readable", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
