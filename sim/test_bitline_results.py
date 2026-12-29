"""Model-range classification of the bitline bench: `python3 -m unittest test_bitline_results`."""

import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "bitline"))
import prepare
import results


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

    def test_probes_keep_device_type_and_body(self):
        netlist = (prepare.HERE / "testbench/bitline.spice").read_text()
        self.assertIn(("w", "p", "xw_drv.low1", "xw_drv.dinb", "xw_drv.net3", "vdd"),
                      set(prepare.devices(netlist)))
        lines = prepare.voltage_analyses(netlist)
        self.assertIn("let one_v = vecmin(v(vdd)-v(xw_drv.net3))", lines)


    def test_recorded_body_bias_cases_are_flagged(self):
        # Both were counted as within range when only VDS and VGS were checked.
        with (prepare.HERE / "records/20261229-053612-2f527df.csv").open(newline="") as table:
            rows = {(r["corner_id"], r["sel"], r["din"]): r for r in csv.DictReader(table)}
        for din in ("0", "1"):
            row = rows["sf_-40c_1.62v", "1", din]
            self.assertEqual(row["over_model_range"], "1")
            values = {k: float(v) for k, v in row.items() if k.endswith("_v")}
            self.assertEqual(results.outside_model_range(values), ["w_pvbs_min_v", "k_pvbs_min_v"])
            self.assertEqual(float(row["w_recovery_ns"]), 1.5125)


if __name__ == "__main__":
    unittest.main()
