"""Hermetic checks of the control-block grader and planted fault (no SPICE)."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

SIM = Path(__file__).resolve().parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "control"))

import control_bench as bench  # noqa: E402

# Loaded under its own name: other experiments also have a run.py.
_spec = importlib.util.spec_from_file_location("control_run", SIM / "control" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

VDD = 1.8
SIMULATION_SOURCE = {"git": {"commit": "1" * 40, "short": "1111111", "dirty": False},
                     "pdk": "fixture PDK"}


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


def complete_campaign():
    results = [
        {"id": f"graded_{p.corner_id}", "point": p.corner_id, "kind": "graded",
         "pass": True, "summary": {"max_recovery_error_v": 0.010, "min_gap_release_ns": 0.330}}
        for p in run.grid()
    ]
    results.extend({"id": f"early_sae_{point}", "point": point, "kind": "early_sae",
                    "pass": False, "failures": [{"check": "sense_differential"}]}
                   for point in run.FAULT_POINTS)
    return results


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

    def test_pair_split_is_measured_on_both_pairs_even_inside_the_supply_band(self):
        for high in ("blb0", "bl1"):
            with self.subTest(high=high):
                times, waves = ideal_waves()
                waves[high] = [VDD + 0.015] * len(times)
                result = bench.grade(times, waves, VDD)
                self.assertEqual({f["check"] for f in result["failures"]}, {"bitline_recovery"})
                self.assertAlmostEqual(result["summary"]["max_pair_split_v"], 0.015)
                self.assertAlmostEqual(result["cycles"][1]["bitlines_at_release_v"][high], VDD + 0.015)

    def test_gaps_are_interpolated_at_the_earlier_and_later_wordline_end(self):
        # 100 ps ramps on a 10 ps grid; the near end leads by 4 ps and lags by 6 ps.
        summary = bench.grade(*ideal_waves(near_skew=0.004), VDD)["summary"]
        self.assertAlmostEqual(summary["min_gap_release_ns"], 0.326, places=4)
        self.assertAlmostEqual(summary["min_gap_assert_ns"], 0.424, places=4)

    def test_reversed_gap_crossings_between_samples_are_reported(self):
        times, waves = ideal_waves()
        # In the first read, PRE_B crosses 80 % at 12.457 and 15.544 ns.
        for i, t in enumerate(times):
            ns = t / bench.NS
            if 11 <= ns < 21:
                waves["pre_b"][i] = VDD * max(0, min(1, (ns - 12.377) / 0.1, (15.624 - ns) / 0.1))
        # The near word line crosses 10 % at 12.454 and 15.547 ns, in the
        # same sample intervals. No sampled values violate non-overlap.
        for i, fraction in ((1245, 0.06), (1246, 0.16), (1554, 0.17), (1555, 0.07)):
            waves["near0"][i] = VDD * fraction

        result = bench.grade(times, waves, VDD)
        self.assertTrue(result["pass"], result["failures"])
        for direction in ("release", "assert"):
            key = f"gap_{direction}_ns"
            with self.subTest(direction=direction):
                self.assertAlmostEqual(result["cycles"][1][key], -0.003)
                self.assertAlmostEqual(result["summary"][f"min_{key}"], -0.003)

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


class RecordTest(unittest.TestCase):
    def test_partial_timings_do_not_exclude_a_corner_from_limits(self):
        good = {"id": "good", "point": "good", "kind": "graded",
                **bench.grade(*ideal_waves(bitline_offset=0.010), VDD)}
        times, waves = ideal_waves(bitline_offset=0.035)
        waves["sae"] = [0.0] * len(times)
        bad = {"id": "bad", "point": "bad", "kind": "graded", **bench.grade(times, waves, VDD)}
        self.assertNotIn("terms", bad["summary"])

        for results in ([bad], [good, bad]):
            with self.subTest(points=len(results)):
                markdown = run.render(results, SIMULATION_SOURCE, {})
                self.assertIn("| Largest bitline deviation from VDD at release (<= 20) | 35.000 mV | `bad` |",
                              markdown)

    def test_stuck_column_output_renders_measured_reserve_timing_and_fail(self):
        times, waves = ideal_waves()
        waves["dout"] = [0.0] * len(times)
        result = {"id": "stuck", "point": "stuck", "kind": "graded", **bench.grade(times, waves, VDD)}

        markdown = run.render([result], SIMULATION_SOURCE, {})
        self.assertRegex(markdown, r"\| `stuck` \| (?:\d+\.\d{3} \| ){7}unavailable \|")
        self.assertIn("FAIL: dout_transition, read_data", markdown)

    def test_regrade_record_uses_fresh_results_and_preserves_simulation_inputs(self):
        results = complete_campaign()
        gap_limit, recovery_limit = results[1:3]
        gap_limit["summary"]["min_gap_release_ns"] = -0.003
        recovery_limit["pass"] = False
        recovery_limit["summary"]["max_recovery_error_v"] = 0.035
        recovery_limit["failures"] = [{"check": "bitline_recovery"}]
        results.reverse()  # Recording must accept either order within each group.
        grader = {"commit": "2" * 40, "short": "2222222", "dirty": True}

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "original"
            experiment = Path(tmp) / "experiment"
            work.mkdir()
            original = {"results.json": b'[{"pass": true}]\n',
                        "provenance.json": json.dumps(SIMULATION_SOURCE).encode(),
                        "transport.json": b'{"environment": {"engine_version": "47"}}\n'}
            for name, content in original.items():
                (work / name).write_bytes(content)
            wave_paths = [f"out/{r['id']}/waves.dat" for r in (gap_limit, recovery_limit)]
            for path in wave_paths:
                (work / path).parent.mkdir(parents=True)
                (work / path).write_bytes(b"limiting waveform fixture\n")
            args = ["run.py", "--regrade", str(work), "--record", "--supersedes", "the old record."]
            with (mock.patch.object(sys, "argv", args), mock.patch.object(run, "EXPERIMENT", experiment),
                  mock.patch.object(run, "grade_run", return_value=results) as grade_run,
                  mock.patch.object(run.report, "git_provenance", return_value=grader),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertEqual(run.main(), 1)  # The full matrix was recorded with a failing corner.
            grade_run.assert_called_once_with(work)

            record, = (experiment / "records").glob("*.md")
            record_json = record.with_suffix(".json").read_bytes()
            self.assertEqual(json.loads(record_json), results)
            with tarfile.open(experiment / "corners" / record.stem / "run.tar.xz") as archive:
                self.assertEqual(archive.extractfile("results.json").read(), record_json)
                self.assertEqual(json.load(archive.extractfile("provenance.json")),
                                 {**SIMULATION_SOURCE, "grader_git": grader})
                for path in wave_paths:
                    self.assertEqual(archive.extractfile(path).read(), (work / path).read_bytes())
            markdown = record.read_text()
            self.assertIn("Supersedes the old record.", markdown)
            self.assertIn(f"Simulation commit `{SIMULATION_SOURCE['git']['commit']}`", markdown)
            self.assertIn(f"Grader commit `{grader['commit']}` (modified checkout)", markdown)
            self.assertIn(f"| -0.003 ns | `{gap_limit['point']}` |", markdown)
            self.assertIn(f"| 35.000 mV | `{recovery_limit['point']}` |", markdown)
            for name, content in original.items():
                self.assertEqual((work / name).read_bytes(), content)

    def test_matrix_membership_in_verdict_and_record(self):
        results = complete_campaign()
        self.assertEqual(run.verdict(results[::-1]), [])
        for kind, message in (("graded", "the graded points are not the 45-point matrix"),
                              ("early_sae", "the planted-fault points are missing")):
            case = next(r for r in results if r["kind"] == kind)
            remaining = results.copy()
            remaining.remove(case)
            unexpected = {**case, "id": f"{kind}_unexpected", "point": "unexpected"}
            for change, rows in (("missing", remaining), ("duplicate", results + [case]),
                                 ("unexpected", remaining + [unexpected])):
                with self.subTest(kind=kind, change=change):
                    self.assertEqual(run.verdict(rows), [message])
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        run.write_record(None, rows)
                    self.assertEqual(out.getvalue().strip(),
                                     "Not recorded: the run is not the full matrix with its planted faults")

    def test_partial_matrix_is_not_recorded(self):
        results = [{"id": "graded_x", "kind": "graded", "point": "x", "pass": True, "failures": []}]
        self.assertEqual(run.verdict(results, require_matrix=False), [])
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run.write_record(None, results)
        self.assertIn("not the full matrix", out.getvalue())


if __name__ == "__main__":
    unittest.main()
