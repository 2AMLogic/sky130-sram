"""The hold bench and layout must use the same six devices."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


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
