"""Format checks for the single-scale ngspice tables used by the benches."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from harness.wrdata import read_traces


class WrdataTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "waves.dat"

    def test_dc_scale_can_restart(self):
        self.path.write_text("v-sweep v(en) v(wl)\n0 0 0\n1 0 0\n0 1.8 0.2\n")
        axis, columns = read_traces(self.path, ["en", "wl"])
        self.assertEqual(axis, (0, 1, 0))
        self.assertEqual(columns, {"en": (0, 0, 1.8), "wl": (0, 0, 0.2)})

    def test_requires_requested_voltage_columns_in_order(self):
        self.path.write_text("time v(wl) v(en)\n0 0 0\n")
        with self.assertRaises(ValueError) as error:
            read_traces(self.path, ["en", "wl"])
        self.assertEqual(
            str(error.exception), f"{self.path}: unexpected waveform columns"
        )

    def test_requires_complete_finite_samples(self):
        for rows in ("", "0 1\n1\n", "0 1 2\n", "nan 1\n", "0 inf\n"):
            with self.subTest(rows=rows):
                self.path.write_text("time v(en)\n" + rows)
                with self.assertRaises(ValueError) as error:
                    read_traces(self.path, ["en"])
                self.assertEqual(
                    str(error.exception),
                    f"{self.path}: empty, ragged or nonfinite waveform",
                )
