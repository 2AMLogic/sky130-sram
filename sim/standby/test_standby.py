"""PDK-free tests of the standby-leakage bench and its retained records."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE / "testbench"))

import bench  # noqa: E402
import run  # noqa: E402


def synthetic(vdd=1.8, amps=1e-12, members=None, faults=False):
    """Solver output in which every unit draws ``amps`` through its first
    VDD-level source and returns it through its first 0 V source."""
    values = {}
    for u in members or bench.units(faults):
        terms = [(u.source(p), lvl) for p, lvl in u.ports
                 if p not in u.free and p not in u.open]
        terms += [(name, lvl) for name, _, lvl in u.forced()]
        high = next(n for n, lvl in terms if lvl)
        low = next(n for n, lvl in terms if not lvl)
        for name, _ in terms:
            values[f"i({name})"] = 0.0
        values[f"i({high})"], values[f"i({low})"] = -amps, amps
        for node, level in u.probes():
            values[f"v({bench.probe_node(node).lower()})"] = level * vdd
    return values


class Netlists(unittest.TestCase):
    def test_every_device_has_junction_geometry(self):
        for path in bench.NETLISTS.values():
            self.assertEqual(bench.junction_problems(path.read_text()), [], path)

    def test_missing_geometry_is_reported(self):
        line = "XM1 a b c d sky130_fd_pr__nfet_01v8 W=1 ad=0 as=1 pd=1"
        self.assertEqual(bench.junction_problems(line), ["XM1: ad", "XM1: ps"])

    def test_units_match_the_subcircuit_ports(self):
        text = "".join(p.read_text() for p in bench.NETLISTS.values())
        for u in bench.units(True) + bench.decoder_check_units():
            self.assertEqual([p for p, _ in u.ports],
                             bench.subckt_ports(text, u.subckt), u.name)

    def test_decoder_gates_cover_the_netlist_and_keep_word_lines_low(self):
        text = bench.NETLISTS["row_decoder.spice"].read_text()
        gates = bench.decoder_gates(text)
        self.assertEqual(len(gates), 295)
        for address in bench.ADDRESSES:
            levels, mix = bench.decoder_state(gates, address)
            self.assertEqual(sum(mix.values()), len(gates))
            self.assertEqual([levels[f"WL[{i}]"] for i in range(128)], [0] * 128)


class Grading(unittest.TestCase):
    def test_instance_counts(self):
        result, problems = bench.measure(synthetic(), 1.8)
        self.assertEqual(problems, [])
        t = bench.totals(result)
        self.assertEqual({k: b["instances"] for k, b in t["blocks"].items()},
                         {"bit cell": 8192, "precharge": 64, "column mux": 32,
                          "write driver": 32, "sense amplifier": 32,
                          "input register": 46, "clock buffer": 1,
                          "row decoder": 1})
        count = 8192 + 64 + 32 + 32 + 32 + 46 + 1 + 295
        self.assertAlmostEqual(t["total_a"], count * 1e-12, delta=1e-18)

    def test_partial_total_never_passes(self):
        self.assertEqual(bench.verdict(1e-9), "NOT ESTABLISHED (partial total)")
        self.assertEqual(bench.verdict(5.1e-6), "FAIL")
        self.assertEqual(bench.verdict(1e-9, missing=[]), "PASS")

    def test_leaky_cells_fail(self):
        result, _ = bench.measure(synthetic(faults=True), 1.8, True)
        result["fault_leaky"]["total_a"] = 1e-8
        total = bench.fault_totals(result)["leaky device"]
        self.assertEqual(bench.verdict(total), "FAIL")

    def test_wrong_forced_level_voids_the_point(self):
        values = synthetic()
        values["i(v_cell0_n_q)"] = -1e-4
        values["i(v_cell0_vss)"] += 1e-4
        _, problems = bench.measure(values, 1.8)
        self.assertTrue(any("wrong forced level" in p for p in problems))

    def test_unbalanced_currents_void_the_point(self):
        values = synthetic()
        values["i(v_pre_vdd)"] -= 1e-9
        _, problems = bench.measure(values, 1.8)
        self.assertTrue(any("do not balance" in p for p in problems))

    def test_dout_is_open_and_its_level_is_checked(self):
        deck = bench.compose_deck("x", ["tt"], "lib", 1.8, 25.0, 1e-15)
        self.assertNotIn("v_sa_q0_dout", deck)
        self.assertIn("print v(sa_q0_dout)", deck)
        values = synthetic()
        values["v(sa_q0_dout)"] = 1.8
        _, problems = bench.measure(values, 1.8)
        self.assertTrue(any("sa_q0_dout" in p for p in problems))

    def test_whole_decoder_clamps_no_gate_output(self):
        whole = bench.decoder_check_units()[-1]
        self.assertEqual(whole.forced(), [])
        self.assertEqual(len(whole.probes()), 295)

    def test_source_ramp_fallback_and_unfinished_runs_are_rejected(self):
        self.assertEqual(bench.parse_log("i(v) = 1e-12\n"), {})
        self.assertEqual(bench.parse_log("Note: Transient op started\nDONE\n"), {})
        self.assertEqual(bench.parse_log("i(v) = 1e-12\nDONE\n"), {"i(v)": 1e-12})


class Records(unittest.TestCase):
    def test_retained_logs_reproduce_each_record(self):
        for path in sorted((HERE / "records").glob("*.json")):
            data = json.loads(path.read_text())
            bundle = HERE / "corners" / data["record_id"]
            for pid, p in data["points"].items():
                if "total_a" not in p:
                    continue
                log = (bundle / p["log"]).read_text()
                members = bench.units("faults" in p,
                                      clamped_dout="outputs" not in data)
                result, problems = bench.measure(
                    bench.parse_log(log), p["vdd"], members=members)
                self.assertEqual(problems, [], pid)
                self.assertEqual(set(result), {u.name for u in members})
                self.assertAlmostEqual(bench.totals(result)["total_a"],
                                       p["total_a"], delta=1e-15, msg=pid)


class CommittedGrid(unittest.TestCase):
    def points(self, **override):
        config = run.pdk.read_config(run.SIM / run.pdk.CONFIG_FILENAME)
        return run.grid(config | override)

    def test_the_committed_grid_is_accepted(self):
        points = self.points()
        self.assertEqual(len(points), 45)
        run.require_committed_grid(points)

    def test_a_reduced_or_moved_grid_is_rejected(self):
        for temperatures in ([25.0], [-40.0, 25.0, 85.0]):
            with self.assertRaises(SystemExit):
                run.require_committed_grid(
                    self.points(temperatures_c=temperatures))


class RelaxedFallback(unittest.TestCase):
    ID = "tt_125c_1.80v"

    def grade(self, first_log, **primary_status):
        point = next(p for p in CommittedGrid().points()
                     if p.corner_id == self.ID)
        units = [{"id": i, "point": point, "gmin": bench.GMIN_GRID,
                  "faults": False, "whole": False}
                 for i in (self.ID, self.ID + run.RELAXED)]
        logs = {self.ID: first_log, self.ID + run.RELAXED: self.log()}
        results = {self.ID: {"status": "pass", **primary_status},
                   self.ID + run.RELAXED: {"status": "pass"}}
        return run.grade(units, logs, results)

    def log(self, **wrong):
        values = synthetic()
        values.update(wrong)
        return "".join(f"{k} = {v}\n" for k, v in values.items()) + "DONE\n"

    def test_replaces_a_solve_that_did_not_converge(self):
        graded = self.grade("Note: Transient op started\nDONE\n")
        self.assertEqual(graded["summary"]["void"], [])
        self.assertEqual(graded["summary"]["relaxed_points"], [self.ID])

    def test_does_not_replace_a_failed_level_check(self):
        graded = self.grade(self.log(**{"v(sa_q0_dout)": 1.8}))
        self.assertEqual(graded["summary"]["void"], [self.ID])
        self.assertTrue(any("sa_q0_dout" in p
                            for p in graded["points"][self.ID]["problems"]))

    def test_does_not_replace_a_timeout_even_during_transient_op(self):
        graded = self.grade("Note: Transient op started\nDONE\n",
                            status="error", timed_out=True)
        self.assertEqual(graded["summary"]["failures"], [f"void: {self.ID}"])
        self.assertIn("simulator unit status error (timed out)",
                      graded["points"][self.ID]["problems"])

    def test_does_not_replace_incomplete_logs_or_generic_simulator_errors(self):
        for log, status in (("Note: Transient op started\n", "pass"),
                            ("DONE\n", "pass"),
                            ("DONE\n", "error")):
            with self.subTest(log=log, status=status):
                graded = self.grade(log, status=status)
                self.assertEqual(graded["summary"]["void"], [self.ID])
                self.assertEqual(graded["summary"]["relaxed_points"], [])


class Binding(unittest.TestCase):
    """A job result is accepted only as the deck it was simulated from."""

    IDS = ("tt_125c_1.80v", "ff_125c_1.80v")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.build = Path(tmp.name)
        self.out = self.build / "out"
        digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
        for name in bench.NETLISTS:
            (self.build / name).write_text(name)
        self.units, results = [], []
        for uid in self.IDS:
            deck = f"{uid}.spice"
            (self.build / deck).write_text(uid)
            (self.out / uid).mkdir(parents=True)
            (self.out / uid / "stdout.bin").write_text(
                f"Circuit: * standby leakage bench {uid} "
                "-- generated by bench.py\n")
            self.units.append({"id": uid, "deck": deck})
            results.append({"id": uid, "deck_sha256": digest(uid),
                            "include_sha256": {n: digest(n)
                                               for n in bench.NETLISTS}})
        self.report = {"units": results}

    def problems(self):
        return run.binding_problems(self.units, self.report, self.build,
                                    self.out)

    def test_matching_results_are_accepted(self):
        self.assertEqual(self.problems(), [])

    def test_conflicting_deck_hash_is_rejected(self):
        self.report["units"][0]["deck_sha256"] = "0" * 64
        self.assertEqual(len(self.problems()), 1)

    def test_swapped_log_is_rejected(self):
        first, second = (self.out / uid / "stdout.bin" for uid in self.IDS)
        first.write_text(second.read_text())
        self.assertEqual(len(self.problems()), 1)

    def test_include_hashes_are_read_from_the_unit_record(self):
        includes = self.report["units"][0].pop("include_sha256")
        self.assertEqual(len(self.problems()), 1)  # recorded nowhere
        unit = self.out / self.IDS[0] / "unit.json"
        unit.write_text(json.dumps({"key": {"includes": includes}}))
        self.assertEqual(self.problems(), [])
        first = next(iter(includes))
        unit.write_text(json.dumps(
            {"key": {"includes": includes | {first: "0" * 64}}}))
        self.assertEqual(len(self.problems()), 1)

    def test_missing_primary_result_is_rejected(self):
        units = self.units + [{"id": "ss_25c_1.80v_relaxed"}]
        run.require_complete(units, set(self.IDS))
        with self.assertRaises(SystemExit):
            run.require_complete(units, {self.IDS[0]})


if __name__ == "__main__":
    unittest.main()
