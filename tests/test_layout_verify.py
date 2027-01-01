"""Exercise the physical verifier's input handling without KLayout or a PDK."""

import gzip
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

# The generator imports KLayout's transform constants at module load.
with patch.dict(sys.modules, {"klayout": Mock(), "klayout.db": Mock()}):
    from layout.bitcell import verify


BITCELL = verify.HERE
RECORDS = BITCELL / "records/2027-01-01"


class ArrayInputsTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.out = root / "run"
        self.checkout = shutil.copytree(BITCELL, root / "checkout", ignore=shutil.ignore_patterns("records"))
        self.gds = self.out / f"{verify.ARRAY}.gds"
        self.spec = self.checkout / "supply_erc.json"
        self.record = self.out / "record.json"
        self.inputs = []
        self.edit_erc = Mock()
        pdk = SimpleNamespace(variant="sky130A", path=root / "pdk")
        self.enterContext(patch.multiple(
            verify, HERE=self.checkout, SOURCE=self.checkout / "upstream",
            check=lambda: (pdk, {"curated_deck_sha256": "unused"}),
            native_decks=lambda pdk, out: [("mr", ["--deck-file", "mr"]), ("lydrc", ["--deck-file", "lydrc"])],
            generate=lambda path, side, **kwargs: path.touch(),
            generate_array=self.generate_array, bitline_ports=Mock(),
        ))
        self.enterContext(patch.object(subprocess, "run", self.replay))

    def generate_array(self, path, *, fault=None, **kwargs):
        if fault:
            path.write_bytes(b"short")
        else:
            shutil.copyfile(BITCELL / path.name, path)

    def replay(self, cmd, *, cwd, **kwargs):
        """Replay pinned reports at the process boundary, keeping real paths and request files."""
        _, action, path, *flags = cmd
        kind = action
        status = 0
        if action == "lvs":
            request = json.loads(Path(path).read_text())
            layout = Path(request["layout"]["file"])
            self.inputs.append(Path(request["reference"]["netlist"]))
        else:
            layout = cwd / path
        self.inputs.append(layout)
        if action == "drc":
            kind = flags[1] if flags[0] == "--deck-file" else "curated"
        elif action == "erc":
            self.inputs.append(cwd / flags[0])
            status = 4
        elif action == "tap-distance":
            self.inputs.append(cwd / flags[flags.index("--net-spec") + 1])
            kind = "lu3" if "--island" in flags else "lu2"

        with gzip.open(RECORDS / f"{layout.stem}.{kind}.json.gz") as stream:
            data = json.load(stream)
        data.pop("net_correspondence", None)  # Large and unused by the verifier.
        if action == "erc":
            self.edit_erc(data["provenance"])
        if layout.stem == "short_bl":
            # The stand-in control above has a different layout digest.
            status = 3
            data["environment"]["layout_sha256"] = verify.sha256(layout)
            data["provenance"]["input"]["content_hash"] = "sha256:" + verify.sha256(layout)
        return subprocess.CompletedProcess(cmd, status, json.dumps(data).encode())

    def test_source_edit_after_erc_keeps_checked_hashes(self):
        checked = verify.sha256(self.spec)
        erc = verify.supply_erc

        def edit_after_erc(*args):
            result = erc(*args)
            self.spec.write_text(self.spec.read_text().replace('"net": "VSS"', '"net": "VDD"'))
            (self.checkout / "tap_nets.json").write_text("{}")
            return result

        with patch.object(verify, "supply_erc", edit_after_erc):
            verify.verify_array(self.out, jobs=1)

        self.assertNotEqual(verify.sha256(self.spec), checked)
        hashes = json.loads(self.record.read_text())["sha256"]
        self.assertEqual(hashes[self.spec.name], checked)
        self.assertEqual(set(self.inputs), {
            self.gds, self.gds.with_suffix(".spice"), self.out / "short_bl.gds",
            self.out / "supply_erc.json", self.out / "tap_nets.json",
        })
        for name, digest in hashes.items():
            self.assertEqual(verify.sha256(self.out / name), digest, name)
            self.assertEqual(verify.sha256(BITCELL / name), digest, name)

    def test_clean_erc_for_a_different_spec_cannot_publish(self):
        self.spec.write_text(self.spec.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "ERC report does not match"):
            verify.verify_array(self.out, jobs=2)
        self.assertFalse(self.record.exists())

    def test_well_tie_named_substrate_cannot_publish(self):
        spec = json.loads(self.spec.read_text())
        spec["ties"][1] = {**spec["ties"][0], "name": "substrate"}
        self.spec.write_text(json.dumps(spec))

        def check_wells_twice(provenance):
            """klt runs both named checks on this spec and reports only wells."""
            provenance["spec"]["content_hash"] = "sha256:" + verify.sha256(self.spec)
            provenance["substrate_bodies"] = [
                {**body, "ties": ["nwell", "substrate"]}
                for body in provenance["substrate_bodies"] if body["kind"] == "well"]

        self.edit_erc = check_wells_twice
        with self.assertRaisesRegex(ValueError, "supply ERC found a defect or skipped a check"):
            verify.verify_array(self.out, jobs=1)
        self.assertFalse(self.record.exists())

    def test_every_body_needs_its_own_supply_tie(self):
        self.out.mkdir()
        staged = self.out / self.spec.name
        shutil.copyfile(self.spec, staged)
        hashes = {self.gds: verify.sha256(BITCELL / self.gds.name), staged: verify.sha256(staged)}
        verify.supply_erc(hashes, self.gds)

        faults = {
            "untied substrate": lambda bodies: bodies[0].update(ties=[]),
            "substrate on the well tie": lambda bodies: bodies[0].update(ties=["nwell"]),
            "untied well": lambda bodies: bodies[1].update(ties=[]),
            "well on the substrate tie": lambda bodies: bodies[1].update(ties=["substrate"]),
            "one well listed twice": lambda bodies: bodies[1].update(id=bodies[2]["id"]),
            "missing well": lambda bodies: bodies.pop(),
        }
        for name, fault in faults.items():
            self.edit_erc = lambda provenance, fault=fault: fault(provenance["substrate_bodies"])
            with self.subTest(name), self.assertRaisesRegex(ValueError, "supply ERC found a defect"):
                verify.supply_erc(hashes, self.gds)

    def test_lvs_must_match_the_spice_include(self):
        self.out.mkdir()
        reference = self.gds.with_suffix(".spice")
        hashes = {path: verify.sha256(BITCELL / path.name) for path in (self.gds, reference)}
        hashes[self.out / "upstream/bitcell_6t.spice"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "report does not match.*include"):
            verify.compare(hashes, self.gds, verify.ARRAY, reference, verify.ROWS, verify.COLS)

    def test_stats_must_match_the_staged_layout(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError, "report does not match.*gds"):
            verify.measure({self.gds: "0" * 64}, self.gds, verify.ARRAY, verify.ROWS * verify.COLS)

    def test_changed_staged_tap_spec_cannot_publish(self):
        tap_distance = verify.tap_distance

        def edit_after_tap(*args):
            result = tap_distance(*args)
            (self.out / "tap_nets.json").write_text("{}")
            return result

        with (patch.object(verify, "tap_distance", edit_after_tap),
              self.assertRaisesRegex(ValueError, "input changed.*tap_nets.json")):
            verify.verify_array(self.out, jobs=1)
        self.assertFalse(self.record.exists())
