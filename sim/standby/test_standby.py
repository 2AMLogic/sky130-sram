"""PDK-free tests of the standby-leakage bench and its retained records."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE / "testbench"))

import bench  # noqa: E402


def synthetic(vdd=1.8, amps=1e-12, members=None, faults=False):
    """Solver output in which every unit draws ``amps`` through its first
    VDD-level source and returns it through its first 0 V source."""
    values = {}
    for u in members or bench.units(faults):
        terms = [(u.source(p), lvl) for p, lvl in u.ports if p not in u.free]
        terms += [(name, lvl) for name, _, lvl in u.forced()]
        high = next(n for n, lvl in terms if lvl)
        low = next(n for n, lvl in terms if not lvl)
        for name, _ in terms:
            values[f"i({name})"] = 0.0
        values[f"i({high})"], values[f"i({low})"] = -amps, amps
        for node, level in u.nodes.items():
            if node in u.solved:
                values[f"v(x{u.name}.{node})"] = level * vdd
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
                log = (bundle / f"{pid}.log").read_text()
                result, problems = bench.measure(
                    bench.parse_log(log), p["vdd"], "faults" in p)
                self.assertEqual(problems, [], pid)
                self.assertAlmostEqual(bench.totals(result)["total_a"],
                                       p["total_a"], delta=1e-15, msg=pid)


if __name__ == "__main__":
    unittest.main()
