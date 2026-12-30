"""Hermetic checks of the control-block grader and planted fault (no SPICE)."""

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import unittest

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "control"))

import control_bench as bench  # noqa: E402

# Loaded under its own name: other experiments also have a run.py.
_spec = importlib.util.spec_from_file_location("control_run", SIM / "control" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

VDD = 1.8


def ideal_waves(sae_delay=1.5, width=3.0, precharge_lag=0.5, deselected_access=False,
                bitline_offset=0.0, near_skew=0.0):
    """Trapezoidal waveforms of a correct run, with knobs that break one property each."""
    step = 0.01
    times = [i * step for i in range(int(10 * len(bench.CYCLES) / step) + 1)]
    waves = {name: [0.0] * len(times) for name in bench.SIGNALS}
    for name in ("bl0", "blb0", "bl1", "blb1", "io", "iob"):
        waves[name] = [VDD + bitline_offset] * len(times)

    def ramp(t, rise, fall):
        return VDD * max(0.0, min(1.0, (t - rise) / 0.1 + 0.5, (fall - t) / 0.1 + 0.5))

    cell, out = 1, 0
    for i, t in enumerate(times):
        cycle = min(int((t - bench.CLK_RISE_NS) // 10), len(bench.CYCLES) - 1)
        kind, data = bench.CYCLES[cycle] if cycle >= 0 else ("idle", None)
        t0 = 10 * cycle + bench.CLK_RISE_NS
        local = t - t0
        if kind == "idle" and deselected_access and cycle == 2:
            waves["en"][i] = ramp(local, 1.0, 2.0)
        if kind != "idle":
            waves["en"][i] = ramp(local, 1.0, 1.0 + width)
            waves["far0"][i] = ramp(local, 1.5, 1.5 + width)
            waves["near0"][i] = ramp(local, 1.5 - near_skew, 1.5 + width + 1.5 * near_skew)
            waves["pre_b"][i] = ramp(local, 1.1, 1.5 + width + precharge_lag)
        if kind == "write":
            waves["wr"][i] = ramp(local, 1.2, 1.3 + width)
            if local > 2.0:
                cell = data
        if kind == "read":
            waves["sae"][i] = ramp(local, sae_delay + 0.5, 1.0 + width)
            line = "iob" if data else "io"
            drop = max(0.0, min(0.5, (local - 1.5) * 0.5)) if local < 1.5 + width else 0.0
            waves[line][i] = VDD + bitline_offset - drop
            if local > sae_delay + 0.9:
                out = data
        waves["cq"][i], waves["dout"][i], waves["dref"][i] = cell * VDD, out * VDD, out * VDD
    # Give DOUT finite edges between the two reads of opposite data.
    return [t * bench.NS for t in times], waves


def checks(**knobs):
    times, waves = ideal_waves(**knobs)
    return {f["check"] for f in bench.grade(times, waves, VDD)["failures"]}


class GraderTest(unittest.TestCase):
    def test_correct_run_passes(self):
        self.assertEqual(checks(), set())

    def test_early_sense_enable_fails(self):
        self.assertIn("sense_differential", checks(sae_delay=0.9))

    def test_short_pulse_fails(self):
        self.assertIn("wordline_width", checks(width=1.9))

    def test_precharge_overlapping_wordline_fails(self):
        self.assertIn("precharge_wordline_overlap", checks(precharge_lag=-0.3))

    def test_bitlines_outside_the_recovery_band_fail_either_side(self):
        self.assertEqual(checks(bitline_offset=0.019), set())
        for offset in (0.025, -0.025):
            self.assertIn("bitline_recovery", checks(bitline_offset=offset))

    def test_gaps_are_interpolated_at_the_earlier_and_later_wordline_end(self):
        # 100 ps ramps on a 10 ps grid; the near end leads by 4 ps and lags by 6 ps.
        summary = bench.grade(*ideal_waves(near_skew=0.004), VDD)["summary"]
        self.assertAlmostEqual(summary["min_gap_release_ns"], 0.326, places=4)
        self.assertAlmostEqual(summary["min_gap_assert_ns"], 0.424, places=4)

    def test_missing_wordline_crossing_is_a_graded_failure(self):
        # Keep the 50 % pulse in cycle 1 but hold both ends above 10 %
        # across one boundary of the 11–21 ns grading window.
        for start, end in ((10, 13), (15, 22)):
            with self.subTest(start=start):
                times, waves = ideal_waves()
                for node in ("near0", "far0"):
                    for i, t in enumerate(times):
                        if start <= t / bench.NS <= end:
                            waves[node][i] = 0.2 * VDD
                result = bench.grade(times, waves, VDD)
                self.assertIn(("wordline_edges", 1), [(f["check"], f["cycle"]) for f in result["failures"]])
                self.assertIsNone(result["cycles"][1].get("cycle_slack_ns"))

    def test_wordline_on_before_the_first_clock_is_graded(self):
        times, waves = ideal_waves()
        waves["near0"][0] = VDD
        failures = bench.grade(times, waves, VDD)["failures"]
        self.assertIn(("precharge_wordline_overlap", 0), [(f["check"], f["cycle"]) for f in failures])

    def test_late_precharge_fails_cycle_time(self):
        self.assertIn("cycle_time", checks(width=7.0, precharge_lag=1.7))

    def test_access_while_deselected_fails(self):
        self.assertIn("en_pulse", checks(deselected_access=True))


class PlantedFaultTest(unittest.TestCase):
    def test_fault_rewires_only_the_sense_gate(self):
        good = (SIM.parent / "design/control/control.spice").read_text()
        bad = run.plant_fault(good)
        changed = [(a, b) for a, b in zip(good.splitlines(), bad.splitlines()) if a != b]
        self.assertEqual(len(changed), 2)
        self.assertTrue(all(a.startswith(("XMNSA_1 ", "XMPSA_1 ")) for a, _ in changed))

    def test_fault_needs_its_target(self):
        with self.assertRaises(ValueError):
            run.plant_fault("* no sense gate\n")

    def test_undetected_fault_fails_the_campaign(self):
        results = [{"id": "early_sae_x", "kind": "early_sae", "point": "x", "pass": True, "failures": []}]
        self.assertTrue(run.verdict(results, require_matrix=False))

    def test_partial_matrix_is_not_recorded(self):
        results = [{"id": "graded_x", "kind": "graded", "point": "x", "pass": True, "failures": []}]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run.write_record(None, results)
        self.assertIn("not the full matrix", out.getvalue())


if __name__ == "__main__":
    unittest.main()
