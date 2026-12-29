"""Model-range classification of the bitline bench: `python3 -m unittest test_bitline_results`."""

from contextlib import redirect_stdout
import csv
from io import StringIO
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "bitline"))
import prepare
import results

BODY_BIAS_RECORD = "20261229-053612-2f527df"


def initial_operating_points(log):
    for transient in log.read_text().split("Initial Transient Solution\n")[1:]:
        table = transient.split("----                                   -------\n", 1)[1]
        table = table.split("\n\n", 1)[0]
        yield {node: float(voltage) for node, voltage in (line.split() for line in table.splitlines())}


class ModelRange(unittest.TestCase):
    def test_pmos_forward_body_bias_is_outside(self):
        # Seen on the write driver's series PMOS at sf, -40 C, 1.62 V: VDS and VGS are in range.
        row = {"w_vds_v": 1.7, "w_vgs_v": 1.7, "w_pvbs_min_v": -0.237235}
        self.assertEqual(results.outside_model_range(row), ["w_pvbs_min_v"])

    def test_body_limits_are_signed_and_depend_on_device_type(self):
        inside = {"w_pvbs_min_v": -0.1, "w_pvbs_max_v": 1.95,
                  "w_nvbs_min_v": -1.95, "w_nvbs_max_v": 0.3}
        self.assertEqual(results.outside_model_range(inside), [])
        outside = {"w_pvbs_min_v": -0.101, "w_pvbs_max_v": 1.951,
                   "w_nvbs_min_v": -1.951, "w_nvbs_max_v": 0.301}
        self.assertEqual(results.outside_model_range(outside), list(outside))

    def test_gate_limits_are_signed_and_depend_on_device_type(self):
        inside = {"r_nvgs_min_v": 0.0, "r_nvgs_max_v": 1.95,
                  "r_pvgs_min_v": -1.95, "r_pvgs_max_v": 0.0}
        self.assertEqual(results.outside_model_range(inside), [])
        outside = {"r_nvgs_min_v": -1.8, "r_nvgs_max_v": 1.951,
                   "r_pvgs_min_v": -1.951, "r_pvgs_max_v": 0.001}
        self.assertEqual(results.outside_model_range(outside), list(outside))

    def test_probes_keep_device_type_and_body(self):
        netlist = (prepare.HERE / "testbench/bitline.spice").read_text()
        self.assertIn(("w", "p", "xw_drv.low1", "xw_drv.dinb", "xw_drv.net3", "vdd"),
                      set(prepare.devices(netlist)))
        lines = prepare.voltage_analyses(netlist)
        self.assertIn("let bias_v = v(vdd)-v(xw_drv.net3)", lines)

    def test_nominal_deselected_read_mux_exceeds_signed_gate_limit(self):
        netlist = (prepare.HERE / "testbench/bitline.spice").read_text()
        self.assertIn(("r", "n", "r_bl1", "sel", "r_io", "0"), set(prepare.devices(netlist)))
        lines = prepare.voltage_analyses(netlist)
        start = lines.index("let const.{$case}_r_nvbs_max_v = high_v")
        stop = lines.index("let const.{$case}_r_nvgs_min_v = low_v")
        self.assertIn("let bias_v = max(v(sel)-v(r_bl1),v(sel)-v(r_io))", lines[start:stop])

        log = prepare.HERE / "corners" / BODY_BIAS_RECORD / "tt_25c_1.80v.log"
        op = next(initial_operating_points(log))
        self.assertEqual((op["sel"], op["din"]), (0.0, 0.0))
        vgs = op["sel"] - min(op["r_bl1"], op["r_io"])
        self.assertEqual(vgs, -1.8)
        self.assertEqual(results.outside_model_range({"r_vgs_v": abs(vgs), "r_nvgs_min_v": vgs}),
                         ["r_nvgs_min_v"])

    def test_all_retained_cases_have_a_gate_bias_violation_in_each_fixture(self):
        # The precharged initial solution is enough to flag a negative VGS.
        logs = sorted((prepare.HERE / "corners" / BODY_BIAS_RECORD).glob("*.log"))
        self.assertEqual(len(logs), 45)
        for log in logs:
            states = list(initial_operating_points(log))
            self.assertEqual(len(states), 4, log.name)
            for (sel, din), op in zip(((0, 0), (0, 1), (1, 0), (1, 1)), states, strict=True):
                self.assertEqual((op["sel"], op["din"]), (sel * op["vdd"], din * op["vdd"]))
                for fixture in prepare.FIXTURES:
                    with self.subTest(pvt=log.stem, sel=sel, din=din, fixture=fixture):
                        gate = op[f"x{fixture}_cols.xsel.selb"] if sel else op["sel"]
                        source = min(op[f"{fixture}_bl{1 - sel}"], op[f"{fixture}_io"])
                        self.assertLess(gate - source, 0.0)

    def test_peak_only_record_labels_coverage(self):
        record = prepare.HERE / "records/20261229-034510-cb4ad94.md"
        report = StringIO()
        with redirect_stdout(report):
            results.summarize(list(results.read_cases(record)))
        self.assertIn("cases within the measured limits (peak |VDS| and |VGS|): 64",
                      report.getvalue())

    def test_recorded_body_bias_cases_are_flagged(self):
        # Both were counted as within range when only VDS and VGS were checked.
        with (prepare.HERE / "records" / f"{BODY_BIAS_RECORD}.csv").open(newline="") as table:
            rows = {(r["corner_id"], r["sel"], r["din"]): r for r in csv.DictReader(table)}
        for din in ("0", "1"):
            row = rows["sf_-40c_1.62v", "1", din]
            self.assertEqual(row["over_model_range"], "1")
            values = {k: float(v) for k, v in row.items() if k.endswith("_v")}
            self.assertEqual(results.outside_model_range(values), ["w_pvbs_min_v", "k_pvbs_min_v"])
            self.assertEqual(float(row["w_recovery_ns"]), 1.5125)


if __name__ == "__main__":
    unittest.main()
