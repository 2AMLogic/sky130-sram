"""Per-axis sensitivity slices report the coordinates they were grouped by."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))

from harness import report
from harness.corners import Corner, PvtPoint
from harness.runner import PointResult

TT = Corner("tt", ("tt",))
FF = Corner("ff", ("ff",))


class UndefinedSliceTest(unittest.TestCase):
    def test_zero_mean_slice_names_its_fixed_coordinates(self) -> None:
        base = (TT, -40.0, 1.62)
        cases = {
            "process": ((FF, -40.0, 1.62), [("temp_c", -40.0), ("vdd", 1.62)]),
            "temperature": ((TT, 125.0, 1.62), [("corner", "tt"), ("vdd", 1.62)]),
            "supply": ((TT, -40.0, 1.98), [("corner", "tt"), ("temp_c", -40.0)]),
        }
        for axis, (other, fixed) in cases.items():
            with self.subTest(axis=axis):
                results = [
                    PointResult(PvtPoint(*point), "ok", {"m": value})
                    for point, value in ((base, -1.0), (other, 1.0))
                ]
                sensitivity = report.axis_sensitivity(results, ["m"])
                (undefined,) = sensitivity["m"][axis]["undefined_slices"]
                self.assertEqual(list(undefined["fixed"].items()), fixed)

                failures = report.evaluate_checks(
                    {"m": {"min_spread_pct_by_axis": {axis: 1.0}}},
                    results,
                    {},
                    sensitivity,
                )
                (failure,) = failures
                self.assertEqual(failure["axis"], axis)
                self.assertEqual(list(failure["fixed"].items()), fixed)


if __name__ == "__main__":
    unittest.main()
