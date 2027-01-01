"""The macro netlist generator and its structural trace.

The committed export must regenerate byte for byte and trace clean. Each
planted defect keeps every instance count and must still fail the trace.
"""

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "design/macro"), str(ROOT / "sim"), str(ROOT / "sim/macro")]

import generate
import macro_bench
import trace


def run(main, argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(argv)
    return code, out.getvalue()


class GenerateTests(unittest.TestCase):
    def copy_design(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        design = Path(tmp.name) / "design"
        for name in generate.BLOCKS:
            (design / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(generate.DESIGN / name, design / name)
        return design

    def test_committed_export_is_current(self):
        self.assertEqual(generate.EXPORT.read_text(encoding="utf-8"), generate.build())
        self.assertEqual(run(generate.main, ["--check"])[0], 0)

    def test_a_copied_tree_regenerates_the_same_export(self):
        self.assertEqual(generate.build(self.copy_design()), generate.build())

    def test_a_changed_block_makes_the_committed_export_stale(self):
        design = self.copy_design()
        block = design / "bitline/precharge.spice"
        text = block.read_text()
        self.assertIn("W=0.42", text)
        block.write_text(text.replace("W=0.42", "W=0.50"))
        self.assertNotEqual(generate.build(design), generate.EXPORT.read_text(encoding="utf-8"))

    def test_check_fails_on_a_stale_or_missing_export(self):
        export = generate.EXPORT
        self.addCleanup(setattr, generate, "EXPORT", export)
        with tempfile.TemporaryDirectory() as tmp:
            generate.EXPORT = Path(tmp) / "sram_256x32.spice"
            code, out = run(generate.main, ["--check"])
            self.assertEqual(code, 1)
            self.assertIn("missing or stale", out)
            generate.EXPORT.write_text(export.read_text().replace("Xpre_5 ", "Xpre_five "))
            self.assertEqual(run(generate.main, ["--check"])[0], 1)
            generate.EXPORT.write_text(export.read_text())
            self.assertEqual(run(generate.main, ["--check"])[0], 0)

    def test_a_block_port_change_stops_the_generator(self):
        design = self.copy_design()
        block = design / "bitline/column_mux.spice"
        text = block.read_text()
        self.assertIn(".subckt column_mux SEL BL0", text)
        block.write_text(text.replace(".subckt column_mux SEL BL0", ".subckt column_mux SEL BLX"))
        with self.assertRaisesRegex(ValueError, "column_mux"):
            generate.build(design)

    def test_the_interface_has_81_scalar_pins(self):
        self.assertEqual(len(generate.PINS), 81)
        self.assertEqual(macro_bench.top_ports(generate.build()), [pin for pin, _ in generate.PINS])


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = generate.EXPORT.read_text(encoding="utf-8")

    def planted(self, old, new):
        self.assertEqual(self.text.count(old), 1, old)
        problems, _ = trace.trace(self.text.replace(old, new))
        self.assertTrue(problems, f"{old!r} -> {new!r} was not detected")
        return "\n".join(problems)

    def test_the_committed_export_traces_clean(self):
        problems, reached = trace.trace(self.text)
        self.assertEqual(problems, [])
        self.assertEqual(len(reached), 256 * 32)
        self.assertEqual(len(set(reached.values())), 8192)
        self.assertEqual(run(trace.main, [])[0], 0)

    def test_the_map_is_the_documented_organization(self):
        _, reached = trace.trace(self.text)
        # Bit b owns columns 2b and 2b + 1; ADDR[7] picks between them, ADDR[6:0] the row.
        self.assertEqual(reached[0xA7, 5], "xcol_11.xcell_39")
        self.assertEqual(reached[0x11, 5], "xcol_10.xcell_17")
        self.assertEqual(reached[0x00, 0], "xcol_0.xcell_0")
        self.assertEqual(reached[0xFF, 31], "xcol_63.xcell_127")

    def test_aliasing_two_mux_choices_fails(self):
        out = self.planted("Xmux_5 sel bl_10 blb_10 bl_11 blb_11 ", "Xmux_5 sel bl_10 blb_10 bl_10 blb_10 ")
        self.assertIn("ADDR[7] = 1, bit 5", out)

    def test_two_bits_sharing_a_pair_fails(self):
        out = self.planted("Xmux_5 sel bl_10 blb_10 bl_11 blb_11 ", "Xmux_5 sel bl_10 blb_10 bl_13 blb_13 ")
        self.assertIn("ADDR[7] = 1, bit 5", out)
        self.assertIn("ADDR[7] = 1, bit 6", out)

    def test_swapped_polarity_on_one_choice_fails(self):
        out = self.planted("Xmux_5 sel bl_10 blb_10 bl_11 blb_11 ", "Xmux_5 sel bl_10 blb_10 blb_11 bl_11 ")
        self.assertIn("not the BL and BLB of one column", out)

    def test_a_column_on_another_columns_bitlines_fails(self):
        self.planted("Xcol_11 bl_11 blb_11 ", "Xcol_11 bl_10 blb_10 ")

    def test_two_codes_on_one_word_line_fails(self):
        out = self.planted("Xdecoder addr_q_6 addr_q_5 addr_q_4 addr_q_3 addr_q_2 addr_q_1 addr_q_0 ",
                           "Xdecoder addr_q_6 addr_q_5 addr_q_4 addr_q_3 addr_q_2 addr_q_1 addr_q_1 ")
        self.assertIn("select the same word line", out)

    def test_two_decoder_outputs_on_one_net_fails(self):
        self.planted(" wl_5 wl_4 wl_3 wl_2 wl_1 wl_0 VDD\n+ VSS row_decoder",
                     " wl_5 wl_5 wl_3 wl_2 wl_1 wl_0 VDD\n+ VSS row_decoder")

    def test_a_shared_storage_node_fails(self):
        out = self.planted("Xcell_7 BL BLB wl_7 q_7 qb_7 ", "Xcell_7 BL BLB wl_7 q_8 qb_7 ")
        self.assertIn("storage node", out)

    def test_an_input_pin_on_the_wrong_register_fails(self):
        out = self.planted("Xreg_addr_q_3 ADDR[3] ", "Xreg_addr_q_3 ADDR[2] ")
        self.assertIn("ADDR[3]", out)

    def test_the_column_address_on_a_row_input_fails(self):
        out = self.planted("Xcontrol clki csb_q web_q addr_q_7 ", "Xcontrol clki csb_q web_q addr_q_6 ")
        self.assertIn("ADDR7_Q", out)

    def test_the_simulated_mask_fault_also_fails_the_trace(self):
        problems, _ = trace.trace(macro_bench.plant_mask_swap(self.text))
        self.assertTrue(any("write driver" in p for p in problems), problems)

    def test_a_pair_without_its_precharger_fails(self):
        out = self.planted("Xpre_11 pre_b bl_11 blb_11 VDD precharge", "Xpre_11 pre_b bl_10 blb_10 VDD precharge")
        self.assertIn("not driven high by precharge", out)

    def test_a_dropped_cell_fails(self):
        self.planted("Xcell_7 BL BLB wl_7 q_7 qb_7 VDD VSS bitcell\n", "")

    def test_the_cli_reports_a_planted_defect(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.spice"
            bad.write_text(self.text.replace("Xcol_11 bl_11 blb_11 ", "Xcol_11 bl_10 blb_10 "))
            code, out = run(trace.main, [str(bad)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL ", out)


if __name__ == "__main__":
    unittest.main()
