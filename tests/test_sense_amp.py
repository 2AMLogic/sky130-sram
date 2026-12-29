"""The sense-amplifier bench: netlist gate, deck composition and log reduction.

Hermetic except :class:`NetlistTest`'s ``klt netlist --check``, which needs
``klt``, ``xschem`` and the sky130A install and skips with a reason without
them. Decks are composed, never simulated.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "sim"))

from harness import montecarlo  # noqa: E402
from harness.pdk import load_config  # noqa: E402
from sense_amp import analyze, bench, run  # noqa: E402

VDD = 1.8
SCHEMATIC = REPO_ROOT / "design" / "sense_amp.sch"


def log(threshold: float = 0.002, *, repeat_hi: float = VDD, vth_after: float = 0.6,
        neg_ok: bool = True) -> str:
    lo, hi = -bench.D_SWEEP_V, bench.D_SWEEP_V
    lines = [f"SWEEP {lo} {-VDD}", f"SWEEP {hi} {VDD}"]
    for _ in range(bench.BISECTIONS):
        mid = (lo + hi) / 2
        lines.append(f"SWEEP {mid} {VDD if mid > threshold else -VDD}")
        lo, hi = (lo, mid) if mid > threshold else (mid, hi)
    lines += [f"BRACKET {lo} {hi}",
              f"CHECK pos {lo + 0.01} 0 {VDD} {VDD} 4e-10",
              f"CHECK neg {hi - 0.01} {VDD} {0 if neg_ok else VDD} {-VDD} 5e-10",
              f"REPEAT lo {-VDD}", f"REPEAT hi {repeat_hi}",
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
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=180)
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

    def test_failed_draws_are_counted(self):
        draws = [self.draw(0), self.draw(1, repeat_hi=-VDD), self.draw(2, vth_after=0.61),
                 {"index": 3, **bench.parse("", VDD)}, self.draw(4, neg_ok=False)]
        group = analyze.reduce_group(draws, VDD)
        self.assertEqual((group["n"], group["unresolved"]), (5, 3))
        self.assertEqual(group["wrong_decisions"], {"pos": 3, "neg": 4})
        self.assertEqual(group["values"].count(None), 3)
        self.assertEqual(draws[1]["reason"], "mismatch changed within the draw")

    def test_limits(self):
        self.assertAlmostEqual(analyze.TAIL_LIMIT_V, 0.090)
        upper, lower = analyze.sample_set([0.0, None], "c")["measurements"]
        self.assertEqual((upper["limits"]["max"], lower["limits"]["min"]), (0.090, -0.090))


if __name__ == "__main__":
    unittest.main()
