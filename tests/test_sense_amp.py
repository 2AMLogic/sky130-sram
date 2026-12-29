"""The sense-amplifier bench: netlist gate, deck composition and log reduction.

Hermetic except :class:`NetlistTest`'s ``klt netlist --check``, which needs
``klt``, ``xschem`` and the sky130A install and skips with a reason without
them. Decks are composed, never simulated.
"""

from __future__ import annotations

import contextlib
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "sim"))

from harness import montecarlo  # noqa: E402
from harness.pdk import load_config  # noqa: E402
from sense_amp import analyze, bench, run  # noqa: E402

VDD = 1.8
SCHEMATIC = REPO_ROOT / "design" / "sense_amp.sch"


def log(threshold: float = 0.002, *, repeat_hi: float = VDD, vth_after: float = 0.6,
        neg_ok: bool = True,
        drive: float = bench.OVERDRIVE_DRIVE_V) -> str:
    lo, hi = -bench.D_SWEEP_V, bench.D_SWEEP_V
    lines = [f"SWEEP {lo} {-VDD}", f"SWEEP {hi} {VDD}"]
    for _ in range(bench.BISECTIONS):
        mid = (lo + hi) / 2
        lines.append(f"SWEEP {mid} {VDD if mid > threshold else -VDD}")
        lo, hi = (lo, mid) if mid > threshold else (mid, hi)
    lines += [f"BRACKET {lo} {hi}",
              f"CHECK pos {lo + drive} 0 {VDD} {VDD} 4e-10 {lo + drive}",
              f"CHECK neg {hi - drive} {VDD} {0 if neg_ok else VDD} {-VDD} 5e-10 {hi - drive}",
              f"REPEAT lo {-VDD} {lo}", f"REPEAT hi {repeat_hi} {hi}",
              "VTH minp 0.6 0.6", f"VTH minn 0.6 {vth_after}", "DONE"]
    return "\n".join(lines)


class NetlistTest(unittest.TestCase):
    def test_only_the_two_core_devices(self):
        models = set(re.findall(r"sky130_fd_pr__\w+", bench.NETLIST.read_text()))
        self.assertEqual(models, {"sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8"})

    def test_netlist_matches_schematic(self):
        root = Path(os.environ.get("PDK_ROOT") or Path.home() / ".ciel")
        for tool in ("klt", "xschem"):
            if shutil.which(tool) is None:
                self.skipTest(f"{tool} is not installed")
        if not (root / "sky130A" / "libs.tech" / "xschem" / "xschemrc").is_file():
            self.skipTest("sky130A is not installed")
        proc = subprocess.run(
            ["klt", "netlist", str(SCHEMATIC), "-o", str(bench.NETLIST), "--block",
             "--rcfile", str(SCHEMATIC.parent / "xschemrc"), "--relative-paths", "--check"],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=180,
            env={**os.environ, "PDK": "sky130A"})
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class DeckTest(unittest.TestCase):
    def test_narrowing_changes_one_device_only(self):
        text = bench.NETLIST.read_text()
        before = bench.dut(text).splitlines()
        after = bench.dut(text, {"minp": 7.2}).splitlines()
        changed = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertIn("W=7.2 ", changed[0][1])
        self.assertTrue(changed[0][1].startswith("XMINP "))
        with self.assertRaises(ValueError):
            bench.dut(text, {"nosuch": 1})

    def test_one_draw_one_parse_of_the_circuit(self):
        deck = bench.compose(bench.NETLIST.read_text(), model_lib="lib", section="ss_mm",
                             temp_c=125, vdd=1.62, seed=7)
        self.assertIn(".options seed=7\n", deck)
        control = deck[deck.index(".control"):]
        self.assertNotRegex(control, r"(?m)^\s*(reset|source|alterparam|mc_source)\b")

    def test_trials_share_seeds(self):
        self.assertEqual(run.plan("slow", 200).seeds(), run.plan("slow", 200).seeds())
        self.assertNotEqual(run.plan("slow", 5).seeds(), run.plan("nom", 5).seeds())
        self.assertEqual(run.parse_trial("minn@0.40:6"), ("minn-40", {"minn": 4.8}, 6))

    def test_points_are_the_specs_21(self):
        extremes = {(f"{p}_mm", t, v) for p in ("tt", "ss", "ff", "sf", "fs")
                    for t in (-40.0, 125.0) for v in (1.62, 1.95)}
        self.assertEqual(len(run.POINTS), 21)
        self.assertEqual(set(run.POINTS.values()), extremes | {("tt_mm", 25.0, 1.8)})
        self.assertEqual(run.sections(list(run.POINTS)),
                         ["tt_mm", "ss_mm", "ff_mm", "sf_mm", "fs_mm"])
        for label in run.POINTS:
            self.assertRegex(label, r"^\w+$")          # the unit-id pattern of collect()
            self.assertEqual(run.plan(label, 1).point.vdd, run.POINTS[label][2])

    def test_slow_point_selects_its_section_temperature_and_supply(self):
        point = run.plan("slow", 200).point
        self.assertEqual((point.corner.sections, point.temp_c, point.vdd), (("ss_mm",), 125.0, 1.62))
        nominal = montecarlo.make_plan(load_config(REPO_ROOT / "sim"))
        self.assertEqual((nominal.corner.name, nominal.temp_c, nominal.vdd), ("tt_mm", 25.0, 1.8))
        with self.assertRaises(montecarlo.McConfigError):
            montecarlo.make_plan(load_config(REPO_ROOT / "sim"), corner="ss")


class ReductionTest(unittest.TestCase):
    def draw(self, index: int = 0, **kwargs) -> dict:
        return {"index": index, **bench.parse(log(**kwargs), VDD)}

    def test_threshold_and_sign(self):
        for threshold in (0.0317, -0.0452):
            draw = self.draw(threshold=threshold)
            self.assertTrue(draw["ok"])
            self.assertAlmostEqual(analyze.offset(draw, VDD), threshold, delta=1e-4)

    def test_pin_threshold_uses_replayed_outputs(self):
        draw = self.draw()
        draw["bracket_pin_v"] = {"lo": -0.001, "hi": 0.0009}
        draw["repeat"] = {"lo": -VDD, "hi": 0.9 * VDD}
        self.assertAlmostEqual(analyze.pin_offset(draw, VDD), 0.0)
        for pins in (None, {}, {"lo": 0.0}, {"lo": 0.0, "hi": float("nan")},
                     {"lo": 0.001, "hi": 0.001}, {"lo": 0.001, "hi": 0.0}):
            with self.subTest(pins=pins):
                self.assertIsNone(analyze.pin_offset({**draw, "bracket_pin_v": pins}, VDD))
        self.assertIsNone(analyze.pin_offset({**draw, "repeat": {}}, VDD))
        self.assertIsNone(analyze.pin_offset({**draw, "repeat": {"lo": -VDD, "hi": bench.UNMEASURED}}, VDD))
        self.assertIsNone(analyze.pin_offset({**draw, "ok": False}, VDD))

    def test_v7_required_differential_uses_loaded_pins_and_ranks_worst_first(self):
        record = REPO_ROOT / "sim/sense_amp/records/20261229-v7-overdrive"
        results = record / "results-A.json.gz"
        draws = json.loads(gzip.decompress(results.read_bytes()))["draws"]
        draw = next(d for d in draws if d["point"] == "nom" and d["index"] == 29)
        self.assertAlmostEqual(analyze.offset(draw, VDD), -0.000634766)
        self.assertAlmostEqual(analyze.pin_offset(draw, VDD), -0.000543)

        def recorded_yield(path, version):
            return json.loads((record / path.name.replace("samples-", "yield-")).read_text())

        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(analyze, "klt_yield", recorded_yield):
                analyze.main(["--results", str(results), "--out", tmp])
            summary = json.loads((Path(tmp) / "summary.json").read_text())
        slow, nom = summary["required_differential"]
        self.assertEqual((slow["point"], nom["point"]), ("slow", "nom"))
        self.assertEqual((slow["usable"], slow["grade"]), (200, "pass"))
        self.assertAlmostEqual(slow["pos_v"], 0.060195776)
        self.assertAlmostEqual(slow["neg_v"], 0.061608051)
        self.assertAlmostEqual(slow["pos_bound95_v"], 0.065333041)
        self.assertAlmostEqual(slow["neg_bound95_v"], 0.066745316)
        self.assertEqual(slow["worst_v"], slow["neg_v"])
        self.assertAlmostEqual(slow["margin_v"], 0.038391949)

    def test_failed_draws_are_counted(self):
        draws = [self.draw(0), self.draw(1, repeat_hi=-VDD), self.draw(2, vth_after=0.61),
                 {"index": 3, **bench.parse("", VDD)}, self.draw(4, neg_ok=False)]
        group = analyze.reduce_group(draws, VDD)
        self.assertEqual((group["n"], group["unresolved"]), (5, 3))
        self.assertEqual(group["wrong_decisions"], {"pos": 3, "neg": 4})
        self.assertEqual(group["values"].count(None), 3)
        self.assertEqual(draws[1]["reason"], "mismatch changed within the draw")
        self.assertEqual(group["failed_draws"]["neg"],
                         {"mismatch_changed": [1, 2], "missing_measurement": [3],
                          "transition": [4]})

    def test_overdrive_is_limited_at_the_pins_over_the_whole_bracket(self):
        self.assertEqual(self.draw()["checks"]["pos"]["ok"], True)
        for drive in (0.01002, 0.00005):    # above 10 mV; not positive at the far end
            draw = self.draw(drive=drive)
            self.assertEqual((draw["checks"]["pos"]["ok"], draw["checks"]["neg"]["ok"]),
                             (False, False))
            self.assertEqual(analyze.reduce_group([draw], VDD)["failed_draws"]["pos"],
                             {"invalid_span": [0]})

    def test_v6_baseline_keeps_offsets_but_fails_decisions_without_pin_measurements(self):
        record = REPO_ROOT / "sim/sense_amp/records/20261229-v6"
        draws = json.loads(gzip.decompress((record / "results-A.json.gz").read_bytes()))["draws"]
        nominal = [d for d in draws if d["point"] == "nom"]
        group = analyze.reduce_group(nominal, VDD)
        samples = json.loads((record / "samples-nom-base.json").read_text())
        self.assertEqual(group["values"], samples["measurements"][0]["samples"])
        self.assertEqual(group["unresolved"], 0)
        for pol in ("pos", "neg"):
            self.assertEqual(group["failed_draws"][pol], {"missing_measurement": list(range(200))})
            self.assertEqual(group["wrong_decisions"][pol], 200)
            self.assertIsNone(group["overdrive_range_v"][pol])
            self.assertIsNone(group["worst_decision_s"][pol])
        group.update(upper={"pass": True}, lower={"pass": True})
        self.assertFalse(analyze.point_passes(group))
        row = analyze.required_differential({"point": "nom", **group}, nominal)
        self.assertEqual(row["usable"], 0)
        self.assertIsNone(row["worst_v"])
        self.assertIsNone(row["margin_v"])

    def test_stored_pass_requires_a_bounded_pin_interval(self):
        for span in ([0.009, 0.01003], [0.0, 0.009], [0.0099, 0.009], [0.009],
                     [0.009, float("nan")]):
            with self.subTest(span=span):
                draw = self.draw()
                draw["checks"]["pos"]["overdrive_v"] = span
                group = analyze.reduce_group([draw], VDD)
                self.assertEqual(group["failed_draws"], {"pos": {"invalid_span": [0]}, "neg": {}})
                self.assertEqual(group["worst_decision_s"], {"pos": None, "neg": 5e-10})

    def test_stored_pass_requires_a_decision_time_in_the_sampling_window(self):
        for time, cause in ((None, "missing_measurement"), (float("inf"), "missing_measurement"),
                            (0.0, "transition"), (-1.0, "transition"), (3e-9, "transition")):
            with self.subTest(time=time):
                draw = self.draw()
                check = draw["checks"]["neg"]
                if time is None:
                    del check["decision_s"]
                else:
                    check["decision_s"] = time
                group = analyze.reduce_group([draw], VDD)
                self.assertEqual(group["wrong_decisions"], {"pos": 0, "neg": 1})
                self.assertEqual(group["failed_draws"]["neg"], {cause: [0]})
                self.assertEqual(group["worst_decision_s"], {"pos": 4e-10, "neg": None})
                self.assertIsNotNone(group["values"][0])

    def test_decision_at_the_pin_and_sample_limits_passes(self):
        draw = self.draw()
        draw["checks"]["pos"].update(overdrive_v=[0.0099, 0.010], decision_s=2.85e-9)
        group = analyze.reduce_group([draw], VDD)
        self.assertEqual(group["wrong_decisions"], {"pos": 0, "neg": 0})
        self.assertEqual(group["worst_decision_s"]["pos"], 2.85e-9)

    def test_failed_measurement_fails_the_draw(self):
        text = log().replace(f"REPEAT lo {-VDD}", f"REPEAT lo {bench.UNMEASURED:g}")
        self.assertEqual(bench.parse(text, VDD)["reason"], "failed measurement")
        deck = bench.compose(bench.NETLIST.read_text(), model_lib="lib", section="tt_mm",
                             temp_c=25, vdd=VDD, seed=1)
        self.assertEqual(len(re.findall(r"destroy all\n\s*let const\.diff = 99\n", deck)),
                         deck.count("tran 5p"))

    def test_log_is_bound_to_its_deck(self):
        deck = bench.seal("* a\n.control\n.endc\n")
        log_line = deck.splitlines()[2].split('"')[1]
        self.assertTrue(bench.ran_this_deck(deck, log_line))
        self.assertFalse(bench.ran_this_deck(bench.seal("* b\n.control\n.endc\n"), log_line))
        self.assertFalse(bench.ran_this_deck(deck.replace("* a", "* b"), log_line))

    def test_build_orders_probe_first_and_never_reuses_a_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            for trials, with_probe in ((["base:200"], False), (["base:1"], True)):
                with self.assertRaises(ValueError):
                    run.build(Path(tmp) / "a", trials, with_probe, ["nom"])
            run.build(Path(tmp) / "b", ["base:1"], False, ["nom"])
            with self.assertRaises(ValueError):
                run.build(Path(tmp) / "b", ["base:1"], False, ["nom"])

    def test_build_has_no_default_point_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "a"
            argv = ["build", "--out", str(out), "--trial", "base:1"]
            for extra in ([], ["--point", "nom", "--all-points"]):
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    run.main(argv + extra)
            self.assertFalse(out.exists())
            for name, extra, count in (("one", ["--point", "slow"], 1),
                                       ("all", ["--all-points"], len(run.POINTS))):
                argv[2] = str(Path(tmp) / name)
                with contextlib.redirect_stdout(io.StringIO()):
                    run.main(argv + extra)
                self.assertEqual(len(list((Path(tmp) / name / "decks").iterdir())), count)

    def test_repeated_point_is_rejected_before_writing_decks(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()) as err:
            out = Path(tmp) / "build"
            with self.assertRaises(SystemExit):
                run.main(["build", "--out", str(out), "--trial", "base:1",
                          "--point", "nom", "--point", "nom"])
            self.assertIn("select each --point only once", err.getvalue())
            self.assertFalse(out.exists())

    def test_control_failure_uses_matching_bound_independently_of_sample_size(self):
        upper = {"lower_bound": 6.0, "sample_size": "insufficient", "pass": False}
        lower = {"lower_bound": 5.99, "sample_size": "insufficient", "pass": False}
        groups = [{"point": "slow", "trial": trial, "upper": upper, "lower": lower}
                  for trial in ("minp-45", "minn-45")]
        rows = analyze.control_results(groups)
        self.assertEqual([(r["tail"], r["fails"], r["sample_size"]) for r in rows],
                         [("upper", False, "insufficient"), ("lower", True, "insufficient")])

    def test_partial_ranking_keeps_empty_baseline_and_indeterminate_control(self):
        draws = [{"point": "nom", "trial": "base", **self.draw(i, threshold=i * 0.002)}
                 for i in range(2)]
        draws += [{"point": "fs_125_162", "trial": trial, "index": i, **bench.parse("", 1.62)}
                  for trial in ("base", "minp-45") for i in range(200)]
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            results = Path(tmp) / "r.gz"
            results.write_bytes(gzip.compress(json.dumps({"draws": draws, "probes": {}}).encode()))
            with mock.patch.object(analyze, "klt_yield", side_effect=RuntimeError("no samples")):
                analyze.main(["--results", str(results), "--out", tmp])
            summary = json.loads((Path(tmp) / "summary.json").read_text())
            report = (Path(tmp) / "summary.md").read_text()
        pilot, empty = summary["required_differential"]
        self.assertEqual((pilot["point"], pilot["usable"], pilot["grade"]), ("nom", 2, "pilot"))
        self.assertTrue(pilot["provisional"])
        self.assertEqual((empty["point"], empty["usable"], empty["grade"]), ("fs_125_162", 0, "fail"))
        self.assertIsNone(empty["neg_v"])
        self.assertIsNone(empty["worst_bound95_v"])
        self.assertIn("2 of 21 points", report)
        self.assertIn("Partial ranking", report)
        self.assertIn("0 / 200 | fail | unavailable", report)
        self.assertIn("200 | 200 | - | - |", report)
        self.assertIn("(unavailable) indeterminate", report)
        control, = summary["controls"]
        self.assertIsNone(control["lower_bound"])
        self.assertIsNone(control["fails"])
        self.assertEqual(control["sample_size"], "unavailable")

    def test_unresolved_draw_fails_its_point_and_grading_continues(self):
        def refuse(path, version):
            raise RuntimeError("199 usable samples")

        draws = [{"point": point, "trial": "base", **self.draw(i)}
                 for point in ("nom", "slow") for i in range(200)]
        draws[0] = {"point": "nom", "trial": "base", "index": 0, **bench.parse("", VDD)}
        draws[200] = {"point": "slow", "trial": "base", "index": 0, **bench.parse("", VDD)}
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "r.gz"
            results.write_bytes(gzip.compress(json.dumps({"draws": draws, "probes": {}}).encode()))
            with mock.patch.object(analyze, "klt_yield", refuse):
                analyze.main(["--results", str(results), "--out", tmp])
            summary = json.loads((Path(tmp) / "summary.json").read_text())
        self.assertEqual([(g["unresolved"], g["pass"], g["upper"]["sample_size"])
                          for g in summary["groups"]],
                         [(1, False, "unavailable")] * 2)
        self.assertEqual([(r["usable"], r["provisional"]) for r in summary["required_differential"]],
                         [(199, True)] * 2)

    def test_limits(self):
        self.assertAlmostEqual(analyze.TAIL_LIMIT_V, 0.090)
        upper, lower = analyze.sample_set([0.0, None], "c")["measurements"]
        self.assertEqual((upper["limits"]["max"], lower["limits"]["min"]), (0.090, -0.090))


if __name__ == "__main__":
    unittest.main()
