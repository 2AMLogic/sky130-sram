"""Shared candidate topology and PDK-free regrading of the nominal hold record."""

import json
from pathlib import Path
import tempfile
import unittest

from sim.hold_snm import run


ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "sim/hold_snm/records/20261231-4a4ef08"


def devices(netlist):
    """Compare D/G/S/B, model and all instance parameters, ignoring instance names."""
    found = []
    for line in netlist.replace("\n+", " ").splitlines():
        if line.startswith("X"):
            _, d, g, s, b, model, *fields = line.split()
            params = dict(field.split("=") for field in fields)
            # The compiler's layout reference prints diffusion squares to four decimals.
            for name in ("nrd", "nrs"):
                params[name] = f"{float(params[name]):.4f}"
            found.append((d, g, s, b, model, sorted(params.items())))
    return sorted(found)


class CandidateCellTest(unittest.TestCase):
    def test_shared_cell_matches_layout_reference(self):
        layout = (ROOT / "layout/bitcell/upstream/bitcell_6t.spice").read_text()
        cell = (ROOT / "design/bitcell/bitcell.spice").read_text()
        self.assertIn(".subckt bitcell BL BLB WL Q QB VDD VSS", cell.splitlines())
        self.assertEqual(len(devices(cell)), 6)
        self.assertEqual(devices(cell), devices(layout))


class HoldRecordTest(unittest.TestCase):
    def test_retained_lobes_and_nonbistable_control(self):
        results = run.regrade(RECORD)
        candidate = results["candidate"]
        self.assertEqual(candidate["margin_v"], min(candidate["lobe_low_v"], candidate["lobe_high_v"]))
        self.assertGreater(candidate["margin_v"], 0)
        self.assertEqual(len(candidate["fixed_points_v"]), 3)
        control = results["short_q_control"]
        self.assertFalse(control["passed"])
        self.assertIsNone(control["margin_v"])
        self.assertEqual(len(control["fixed_points_v"]), 1)

    def test_regrade_detects_drift_in_either_reported_lobe(self):
        record = json.loads((RECORD / "record.json").read_text())
        record["results"]["candidate"]["lobe_high_v"] += 2 * record["sweep_step_v"]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "curves.tsv").write_bytes((RECORD / "curves.tsv").read_bytes())
            (work / "record.json").write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "candidate.lobe_high_v"):
                run.regrade(work)
