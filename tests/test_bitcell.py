"""The write reference, the realized WL pulse and all grid levels are required."""

from pathlib import Path
import tempfile
import unittest

from sim.bitcell.grade import grade_write


class WriteEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "write.dat"
        self.header = ("step t_rise_s t_fall_s initial_diff_v end_diff_v held_diff_v "
                       "low_min_v pre_bl_v pre_blb_v high_end_v")
        self.rows = []
        for step in range(-1, 73):
            end = 1.8 if step <= 12 else -1.8
            level = 0.02 if step == -1 else step * 0.025
            self.rows.append([step, 4.2e-9, 6.2e-9, -1.8, end, end, level, 1.8, 1.8, 1.8])

    def grade(self):
        data = [" ".join(map(str, row)) for row in self.rows]
        self.path.write_text("\n".join([self.header, *data]) + "\n")
        return grade_write(self.path, 1, 1.8)

    def test_reference_is_subtracted_and_real_driver_must_hold(self):
        self.assertAlmostEqual(self.grade()["margin_v"], 0.28)
        self.rows[0][5] = -1.8
        self.assertIsNone(self.grade()["margin_v"])
        self.assertFalse(self.grade()["write_pass"])

    def test_short_realized_pulse_is_invalid(self):
        self.rows[0][2] -= 0.2e-9
        with self.assertRaisesRegex(ValueError, "WL pulse"):
            self.grade()

    def test_missing_trial_cannot_move_trip(self):
        del self.rows[12]
        with self.assertRaisesRegex(ValueError, "every 25 mV step"):
            self.grade()

    def test_trip_floor_must_be_reached_by_loaded_line(self):
        self.rows[13][6] = 0.38
        with self.assertRaisesRegex(ValueError, "measured low differs"):
            self.grade()
