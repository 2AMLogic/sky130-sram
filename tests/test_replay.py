"""Replaying a retained ngspice deck from a moved bundle (``harness.cli replay``).

Hermetic: the bundle, its frozen inputs and its record are built with the
harness's own ``freeze`` / ``compose_deck`` / ``build_record`` /
``write_record`` over a resistor-divider fragment and a two-file fixture PDK,
with the recorded result *stated* -- so the record parser, the deck rebinder
and every refusal (a missing or altered frozen input, no finished record, a
deck the record does not name, a PDK the record does not name) run with no
PDK install and no simulator.

:class:`ReplayEndToEnd` needs ``ngspice`` on PATH (still no PDK install) and
skips, with the reason, when it is absent: it records a real one-point run
through ``cli.main``, moves the bundle and the fixture PDK to new roots,
deletes the producer tree, replays from the new locations, checks the
measurement against the original and compares every retained file
byte-for-byte before and after.

Run: python3 -m unittest tests.test_replay   (or unittest / pytest discovery)
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "sim"))

from harness import cli, montecarlo, replay, report, runner, testbench
from harness.corners import PvtPoint, resolve_corners
from harness.pdk import Pdk
from harness.replay import RawEvidence, RecordProvenance, ReplayError
from harness.runner import PointResult
from harness.testbench import freeze, load

MEASURE = {"v_mid": "v(mid)"}
RECORD_ID = "20261221-000000-abc1234"
CORNER_ID = "tt_27c_1.80v"

#: Stands in for a variant's model library: three corner sections, nothing a
#: resistor needs.
FIXTURE_LIB = """\
* fixture model library -- do not edit
.lib tt
.param fixture_corner=1
.endl tt
.lib ff
.param fixture_corner=2
.endl ff
.lib tt_mm
.param fixture_corner=1
.endl tt_mm
"""

#: The PDK's design include, so the retained deck carries one to rebind.
FIXTURE_DESIGN = """\
* fixture design include
.param fixture_design=1
"""

#: The circuit only: v(mid) = vdd_val / 2, so the nominal point measures
#: exactly 0.9 V -- a value known from the fixture, not from the simulator.
FRAGMENT = """\
* fixture fragment: a resistor divider
Vdd vdd 0 DC {vdd_val}
R1 vdd mid 1k
R2 mid 0 1k
"""

PDK_CONFIG = {
    "name": "fixture",
    "default_variant": "fixtureA",
    "model_lib": "libs.tech/models.lib",
    "design_include": "libs.tech/design.ngspice",
    "nominal_supply_v": 1.8,
    "supply_tolerance": 0.10,
    "temperatures_c": [27.0],
}

NO_GIT = {"commit": "", "short": "unknown", "branch": "unknown", "dirty": False}


def write_pdk_root(root: Path) -> Path:
    """``root`` holding the variant ``fixtureA``: a two-file fixture install."""
    variant = root / "fixtureA"
    (variant / "libs.tech").mkdir(parents=True)
    (variant / "libs.tech" / "models.lib").write_text(FIXTURE_LIB)
    (variant / "libs.tech" / "design.ngspice").write_text(FIXTURE_DESIGN)
    (variant / "SOURCES").write_text("fixture-pdk-rev1\n")
    return root


def fixture_pdk(variant_dir: Path, design_include: bool = True) -> Pdk:
    return Pdk(
        name="fixture",
        path=variant_dir,
        variant=variant_dir.name,
        source="fixture",
        model_lib_rel="libs.tech/models.lib",
        design_include_rel="libs.tech/design.ngspice" if design_include else None,
    )


def pdk_config(search_root: Path) -> dict:
    return {**PDK_CONFIG, "search_roots": [str(search_root)]}


def write_sim_dir(sim: Path, config: dict) -> Path:
    """A ``sim/`` directory whose ``pdk.json`` is ``config``."""
    sim.mkdir(parents=True, exist_ok=True)
    (sim / "pdk.json").write_text(json.dumps(config))
    return sim


def write_experiment(root: Path, **manifest) -> testbench.Testbench:
    """A loaded Testbench (real manifest loader) over :data:`FRAGMENT`.

    One temperature and a zero supply tolerance make the grid a single
    point, unless the caller overrides them through ``manifest``.
    """
    root.mkdir(parents=True, exist_ok=True)
    body = {
        "name": "divider",
        "netlist": "frag.spice",
        "temperatures_c": [27],
        "supply_tolerance": 0,
        "measure": MEASURE,
        "checks": {"v_mid": {"min": 0.8, "max": 1.0}},
    }
    body.update(manifest)
    (root / "tb.json").write_text(json.dumps(body))
    (root / body["netlist"]).write_text(FRAGMENT)
    return load(root)


def nominal_point() -> PvtPoint:
    return PvtPoint(corner=resolve_corners(["tt"])[0], temp_c=27.0, vdd=1.8)


def stated_bundle(root: Path, pdk: Pdk, measurement: float = 0.9):
    """A finished one-point experiment under ``root/sim/divider``, built with
    the harness's own ``freeze`` / ``compose_deck`` / ``build_record`` /
    ``write_record`` over a :class:`PointResult` the caller states: frozen
    inputs, a seeded retained deck, a retained log, a snapshot and the
    record. No simulator is involved.

    Returns ``(experiment_dir, bundle)``.
    """
    exp = root / "sim" / "divider"
    tb = write_experiment(exp / "testbench")
    point = nominal_point()
    bundle = exp / "corners" / RECORD_ID
    freeze(tb, bundle / "frozen")
    deck = bundle / f"{CORNER_ID}.spice"
    log = bundle / f"{CORNER_ID}.log"
    deck.write_text(runner.compose_deck(tb, pdk, point, seed=7))
    log.write_text(f"m_v_mid = {measurement:.10e}\n")
    result = PointResult(
        point=point,
        status="ok",
        measurements={"v_mid": measurement},
        deck=deck.name,
        log=log.name,
        deck_path=deck,
        log_path=log,
    )
    record = report.build_record(
        tb, pdk, [point], [result], "ngspice-47", root, RECORD_ID,
        "2026-12-21T00:00:00+00:00", 1.0, git=NO_GIT, evidence_dir=bundle,
    )
    report.write_netlist_snapshot(tb, exp, RECORD_ID)
    report.write_record(record, exp)
    return exp, bundle


def tree(root: Path) -> dict[str, str]:
    """``relative path -> SHA-256`` of every file under ``root``."""
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def file_lines(deck_text: str) -> list[str]:
    """The deck's ``.include`` / ``.lib`` cards -- the harness-owned ones."""
    return [
        line for line in deck_text.splitlines()
        if line.lstrip().startswith((".include", ".lib"))
    ]


class MovedBundle(unittest.TestCase):
    """A recorded bundle produced under one root, then moved -- with its
    fixture PDK -- to another, the producer tree deleted. The harness's
    ``sim/pdk.json`` still names the deleted producer root, so a replay finds
    the PDK only through ``PDK_ROOT``.

    ``self.replay`` runs ``cli.main(["replay", <deck>])`` against the moved
    tree and returns ``(exit code, stdout, stderr)``.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        producer = self.tmp / "producer"
        pdk_root = write_pdk_root(producer / "pdk")
        exp, _ = stated_bundle(producer / "repo", fixture_pdk(pdk_root / "fixtureA"))
        consumer = self.tmp / "consumer"
        (consumer / "repo" / "sim").mkdir(parents=True)
        self.exp = consumer / "repo" / "sim" / "divider"
        shutil.move(str(exp), str(self.exp))
        self.pdk_root = consumer / "pdk"
        shutil.move(str(pdk_root), str(self.pdk_root))
        shutil.rmtree(producer)
        self.assertFalse(producer.exists())
        self.sim = write_sim_dir(consumer / "repo" / "sim", pdk_config(producer / "pdk"))
        self.bundle = self.exp / "corners" / RECORD_ID
        self.deck = self.bundle / f"{CORNER_ID}.spice"
        self.frozen = self.bundle / "frozen"
        self.record_path = self.exp / "records" / f"{RECORD_ID}.md"

    def replay(self, deck: Path | None = None, env: dict | None = None, workdir: Path | None = None):
        environment = {"PDK_ROOT": str(self.pdk_root), "PDK": "", "FIXTURE_PDK_PATH": ""}
        environment.update(env or {})
        out, err = StringIO(), StringIO()
        with patch.object(cli, "SIM_DIR", self.sim), patch.dict(os.environ, environment), \
                redirect_stdout(out), redirect_stderr(err):
            args = ["replay", str(deck or self.deck)]
            if workdir is not None:
                args.extend(["--workdir", str(workdir)])
            code = cli.main(args)
        return code, out.getvalue(), err.getvalue()


class RecordParseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.pdk = fixture_pdk(write_pdk_root(self.root / "pdk") / "fixtureA")
        self.exp, _ = stated_bundle(self.root / "repo", self.pdk)
        self.record_path = self.exp / "records" / f"{RECORD_ID}.md"

    def test_parse_record_inverts_render_markdown(self):
        provenance = replay.parse_record(self.record_path.read_text())
        self.assertEqual(provenance.record_id, RECORD_ID)
        self.assertEqual(provenance.experiment, "divider")
        self.assertEqual(
            provenance.manifest_sha256,
            hashlib.sha256((self.exp / "testbench" / "tb.json").read_bytes()).hexdigest(),
        )
        self.assertEqual(
            provenance.netlist_sha256, hashlib.sha256(FRAGMENT.encode()).hexdigest()
        )
        self.assertEqual(provenance.retained_manifest, f"corners/{RECORD_ID}/frozen/tb.json")
        self.assertEqual(
            provenance.retained_netlist, f"corners/{RECORD_ID}/frozen/frag.spice"
        )
        self.assertEqual(
            (provenance.pdk_name, provenance.pdk_variant, provenance.pdk_version),
            ("fixture", "fixtureA", "fixture-pdk-rev1"),
        )
        self.assertEqual(provenance.ngspice, "ngspice-47")
        self.assertEqual(
            provenance.points,
            [
                RawEvidence(
                    CORNER_ID, "ok",
                    f"corners/{RECORD_ID}/{CORNER_ID}.log",
                    f"corners/{RECORD_ID}/{CORNER_ID}.spice",
                )
            ],
        )

    def test_a_record_missing_a_field_is_refused_not_defaulted(self):
        text = self.record_path.read_text()
        for label, detail in (
            ("- **Manifest SHA-256**", "Manifest SHA-256"),
            ("- **Retained netlist fragment**", "Retained netlist fragment"),
            ("- PDK: ", "does not state its PDK"),
            ("- ngspice: ", "does not state its ngspice"),
            ("**Experiment**: ", "**Experiment**"),
        ):
            with self.subTest(label=label):
                stripped = "\n".join(l for l in text.splitlines() if not l.startswith(label))
                with self.assertRaises(ReplayError) as caught:
                    replay.parse_record(stripped)
                self.assertIn(detail, str(caught.exception))

    def test_a_malformed_hash_is_refused(self):
        text = self.record_path.read_text().replace(
            f"- **Netlist fragment SHA-256**: `{hashlib.sha256(FRAGMENT.encode()).hexdigest()}`",
            "- **Netlist fragment SHA-256**: `not-a-digest`",
        )
        self.assertNotEqual(text, self.record_path.read_text())
        with self.assertRaises(ReplayError) as caught:
            replay.parse_record(text)
        self.assertIn("not a SHA-256 digest", str(caught.exception))


class RebindTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.old = fixture_pdk(write_pdk_root(self.tmp / "old" / "pdk") / "fixtureA")
        self.new = fixture_pdk(write_pdk_root(self.tmp / "new" / "pdk") / "fixtureA")
        self.exp = self.tmp / "new" / "exp"
        self.frozen = self.exp / "corners" / RECORD_ID / "frozen" / "frag.spice"
        self.frozen.parent.mkdir(parents=True)
        tb = write_experiment(self.tmp / "old" / "exp" / "testbench")
        freeze(tb, tb.experiment_dir / "corners" / RECORD_ID / "frozen")
        self.deck = runner.compose_deck(tb, self.old, nominal_point(), seed=7)
        self.assertEqual(len(file_lines(self.deck)), 3)

    def test_only_the_harness_owned_lines_are_rewritten(self):
        rebound = replay.rebind_deck(self.deck, self.new, self.frozen, self.exp)
        before, after = self.deck.split("\n"), rebound.split("\n")
        self.assertEqual(len(before), len(after))
        changed = [(b, a) for b, a in zip(before, after) if b != a]
        self.assertEqual([b.split()[0] for b, _ in changed], [".include", ".lib", ".include"])
        self.assertEqual(changed[0][1], f'.include "{self.new.design_include}"')
        self.assertEqual(changed[1][1], f'.lib "{self.new.model_lib}" tt')
        self.assertEqual(changed[2][1], f'.include "{runner.absolute_path(self.frozen)}"')
        for old_line, new_line in zip(before, after):
            if not old_line.lstrip().startswith((".include", ".lib")):
                self.assertEqual(new_line, old_line)
        self.assertEqual(rebound.count("\n"), self.deck.count("\n"))
        self.assertTrue(rebound.endswith("\n"))

    def test_the_recorded_models_options_stimulus_and_seed_are_preserved(self):
        rebound = replay.rebind_deck(self.deck, self.new, self.frozen, self.exp)
        for line in (
            ".temp 27.0",
            ".options seed=7",
            "* monte-carlo seed=7",
            ".param vdd_val=1.8",
            "  let m_v_mid = v(mid)",
            ".end",
        ):
            self.assertIn(line, rebound.split("\n"))

    def test_no_producer_path_survives_in_a_file_card(self):
        rebound = replay.rebind_deck(self.deck, self.new, self.frozen, self.exp)
        self.assertNotIn(str(self.tmp / "old"), "\n".join(file_lines(rebound)))
        self.assertIn(str(self.tmp / "old"), "\n".join(file_lines(self.deck)))

    def test_a_file_card_the_harness_does_not_own_is_refused(self):
        stray = f'.include "{self.tmp / "elsewhere" / "wrapper.ngspice"}"\n'
        with self.assertRaises(ReplayError) as caught:
            replay.rebind_deck(stray, self.new, self.frozen, self.exp)
        self.assertIn("neither the frozen fragment nor the PDK design include",
                      str(caught.exception))

    def test_a_library_the_harness_does_not_own_is_refused(self):
        for path in (
            self.tmp / "block" / "mim.lib",
            self.tmp / "block" / self.old.model_lib.name,
            self.tmp / "other" / self.old.variant / self.old.model_lib_rel,
        ):
            for directive in (".lib", ".library"):
                stray = f'{directive} "{path}" tt\n'
                with self.subTest(path=path, directive=directive):
                    with self.assertRaises(ReplayError) as caught:
                        deck = self.deck.replace(".temp", stray + ".temp", 1)
                        replay.rebind_deck(deck, self.new, self.frozen, self.exp)
                    self.assertIn("recorded PDK model library", str(caught.exception))
                    self.assertIn(str(path), str(caught.exception))

    def test_generated_include_slots_still_require_the_recorded_paths(self):
        old_fragment = self.tmp / "old" / self.frozen.relative_to(self.tmp / "new")
        for old, foreign in (
            (old_fragment, self.tmp / "block" / old_fragment.name),
            (self.old.design_include, self.tmp / "block" / self.old.design_include.name),
            (self.old.design_include, self.new.design_include),
        ):
            with self.subTest(path=foreign):
                deck = self.deck.replace(f'"{old}"', f'"{foreign}"')
                self.assertNotEqual(deck, self.deck)
                with self.assertRaises(ReplayError):
                    replay.rebind_deck(deck, self.new, self.frozen, self.exp)

    def test_multiple_sections_of_the_same_model_library_are_rebound(self):
        deck = f'.lib "{self.old.model_lib}" tt\n.lib "{self.old.model_lib}" ff\n'
        self.assertEqual(
            replay.rebind_deck(deck, self.new, self.frozen, self.exp),
            f'.lib "{self.new.model_lib}" tt\n.lib "{self.new.model_lib}" ff\n',
        )

    def test_a_design_include_the_resolved_pdk_lacks_is_refused(self):
        bare = fixture_pdk(self.new.path, design_include=False)
        with self.assertRaises(ReplayError) as caught:
            replay.rebind_deck(self.deck, bare, self.frozen, self.exp)
        self.assertIn("names no design_include", str(caught.exception))
        self.assertIn(str(self.old.design_include), str(caught.exception))

    def test_a_file_card_the_patterns_do_not_cover_is_refused(self):
        commented = f'.lib "{self.new.model_lib}" tt $ a trailing comment\n'
        with self.assertRaises(ReplayError) as caught:
            replay.rebind_deck(commented, self.new, self.frozen, self.exp)
        self.assertIn("could not rebind", str(caught.exception))

    def test_the_abbreviated_spellings_are_rebound_too(self):
        header = runner.MODELS_HEADER.format(pdk=self.old.name)
        deck = f'{header}\n.inc "{self.old.design_include}"\n.library "{self.old.model_lib}" tt\n'
        rebound = replay.rebind_deck(deck, self.new, self.frozen, self.exp)
        self.assertEqual(
            rebound,
            f'{header}\n.inc "{self.new.design_include}"\n.library "{self.new.model_lib}" tt\n',
        )

    def test_a_comment_mentioning_a_card_is_left_alone(self):
        deck = "* .include \"/old/doc/example.spice\" is documentation only\n"
        self.assertEqual(replay.rebind_deck(deck, self.new, self.frozen, self.exp), deck)


class LocateTest(MovedBundle):
    def test_a_retained_deck_is_bound_to_its_bundle_and_record(self):
        retained = replay.locate(str(self.deck))
        self.assertEqual(retained.path, self.deck)
        self.assertEqual(retained.experiment_dir, self.exp)
        self.assertEqual(retained.bundle, self.bundle)
        self.assertEqual(retained.record_id, RECORD_ID)
        self.assertEqual(retained.record_path, self.record_path)

    def test_read_record_checks_the_record_describes_this_bundle(self):
        provenance = replay.read_record(replay.locate(self.deck))
        self.assertEqual([p.corner_id for p in provenance.points], [CORNER_ID])
        self.assertEqual(
            provenance.points[0].deck, f"corners/{RECORD_ID}/{CORNER_ID}.spice"
        )

    def test_a_log_or_a_missing_file_is_not_a_deck(self):
        for path in (self.bundle / f"{CORNER_ID}.log", self.bundle / "absent.spice"):
            with self.subTest(path=path.name), self.assertRaises(ReplayError):
                replay.locate(path)

    def test_a_scratch_deck_is_not_evidence(self):
        scratch = self.exp / "_build" / "run-x" / f"{CORNER_ID}.spice"
        scratch.parent.mkdir(parents=True)
        scratch.write_text(self.deck.read_text())
        with self.assertRaises(ReplayError) as caught:
            replay.locate(scratch)
        self.assertIn("not a retained deck", str(caught.exception))

    def test_a_record_whose_inputs_escape_the_bundle_is_refused(self):
        text = self.record_path.read_text()
        inside = f"corners/{RECORD_ID}/frozen/tb.json"
        self.assertIn(f"- **Retained manifest**: `{inside}`", text)
        for ref in ("corners/other/frozen/tb.json", f"corners/{RECORD_ID}/../frozen/tb.json"):
            with self.subTest(ref=ref):
                self.record_path.write_text(text.replace(f"`{inside}`", f"`{ref}`"))
                with self.assertRaises(ReplayError) as caught:
                    replay.read_record(replay.locate(self.deck))
                self.assertIn("retained manifest", str(caught.exception))
                self.assertIn("not inside this bundle", str(caught.exception))
        self.record_path.write_text(text)
        self.assertEqual(replay.read_record(replay.locate(self.deck)).retained_manifest, inside)

    def test_a_record_whose_raw_evidence_escapes_the_bundle_is_refused(self):
        text = self.record_path.read_text()
        inside = f"corners/{RECORD_ID}/{CORNER_ID}.log"
        self.assertIn(f"log `{inside}`", text)
        self.record_path.write_text(text.replace(f"log `{inside}`", "log `records/x.log`"))
        with self.assertRaises(ReplayError) as caught:
            replay.read_record(replay.locate(self.deck))
        self.assertIn(f"{CORNER_ID} log", str(caught.exception))
        self.assertIn("not inside this bundle", str(caught.exception))

    def test_a_record_of_another_experiment_is_refused(self):
        text = self.record_path.read_text()
        self.record_path.write_text(text.replace("**Experiment**: divider", "**Experiment**: other"))
        with self.assertRaises(ReplayError) as caught:
            replay.read_record(replay.locate(self.deck))
        self.assertIn("'other'", str(caught.exception))

    def test_an_incomplete_bundle_is_refused(self):
        self.record_path.unlink()
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("no finished record", err)
        self.assertIn(str(self.record_path), err)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_a_marked_incomplete_bundle_with_a_record_is_refused(self):
        (self.bundle / "INCOMPLETE").write_text("2026-01-01T00:00:00+00:00: record write failed\n")
        self.assertTrue(self.record_path.is_file())
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("INCOMPLETE", err)
        self.assertIn("record write failed", err)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_repeated_corner_ids_preserve_each_deck_and_its_log(self):
        text = self.record_path.read_text()
        row = next(line for line in text.splitlines() if line.startswith(f"- `{CORNER_ID}` ok:"))
        second = self.bundle / "second.spice"
        second.touch()
        extra_row = row.replace(self.deck.name, second.name).replace(f"{CORNER_ID}.log", "second.log")
        self.record_path.write_text(text.replace(row, row + "\n" + extra_row))
        for deck, log in ((self.deck, f"{CORNER_ID}.log"), (second, "second.log")):
            retained = replay.locate(deck)
            evidence = replay.evidence_for_deck(retained, replay.read_record(retained))
            self.assertEqual(evidence.corner_id, CORNER_ID)
            self.assertEqual(evidence.log, f"corners/{RECORD_ID}/{log}")

        self.record_path.write_text(text.replace(row, row + "\n" + row))
        code, _, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("2 raw-evidence rows", err)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())


class FrozenInputTest(MovedBundle):
    def test_matching_frozen_inputs_verify(self):
        provenance = replay.read_record(replay.locate(self.deck))
        manifest, fragment, required = replay.verify_frozen(self.exp, provenance)
        self.assertEqual(required, {"v_mid"})
        self.assertEqual(manifest, self.frozen / "tb.json")
        self.assertEqual(fragment, self.frozen / "frag.spice")

    def test_a_missing_frozen_fragment_is_a_diagnostic_and_a_nonzero_exit(self):
        fragment = self.frozen / "frag.spice"
        fragment.chmod(0o644)
        fragment.unlink()
        code, out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("frozen netlist fragment is missing", err)
        self.assertIn(str(fragment), err)
        self.assertNotIn("ok:", out)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_an_altered_frozen_fragment_is_a_diagnostic_and_a_nonzero_exit(self):
        fragment = self.frozen / "frag.spice"
        digest = replay.sha256_of(fragment)
        fragment.chmod(0o644)
        fragment.write_text(FRAGMENT + "* edited after the run\n")
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("frozen netlist fragment does not match the record", err)
        self.assertIn(digest, err)
        self.assertIn(replay.sha256_of(fragment), err)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_an_altered_frozen_manifest_is_a_diagnostic_and_a_nonzero_exit(self):
        manifest = self.frozen / "tb.json"
        manifest.chmod(0o644)
        manifest.write_text(manifest.read_text() + "\n")
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("frozen manifest does not match the record", err)

    def test_a_deck_the_record_does_not_name_is_refused(self):
        stray = self.bundle / "ff_27c_1.80v.spice"
        stray.write_text(self.deck.read_text())
        code, _out, err = self.replay(deck=stray)
        self.assertEqual(code, 1)
        self.assertIn("0 raw-evidence rows", err)
        self.assertIn(stray.name, err)


class PdkMatchTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = write_pdk_root(Path(self._tmp.name) / "pdk")
        self.recorded = fixture_pdk(root / "fixtureA")
        self.provenance = RecordProvenance(
            record_id=RECORD_ID, experiment="divider", manifest_sha256="0" * 64,
            netlist_sha256="0" * 64, retained_manifest="", retained_netlist="",
            pdk_name="fixture", pdk_variant="fixtureA", pdk_version="fixture-pdk-rev1",
            ngspice="ngspice-47",
        )

    def test_the_recorded_install_is_silent(self):
        self.assertIsNone(replay.check_pdk(self.recorded, self.provenance))

    def test_another_revision_of_the_variant_warns(self):
        (self.recorded.path / "SOURCES").write_text("fixture-pdk-rev2\n")
        warning = replay.check_pdk(self.recorded, self.provenance)
        self.assertIn("revision fixture-pdk-rev2", warning)
        self.assertIn("fixture-pdk-rev1", warning)

    def test_another_variant_or_pdk_is_refused(self):
        shutil.copytree(self.recorded.path, self.recorded.path.with_name("fixtureB"))
        other_variant = fixture_pdk(self.recorded.path.with_name("fixtureB"))
        with self.assertRaises(ReplayError) as caught:
            replay.check_pdk(other_variant, self.provenance)
        self.assertIn("fixture/fixtureB", str(caught.exception))
        self.assertIn("fixture/fixtureA", str(caught.exception))
        other_pdk = fixture_pdk(self.recorded.path)
        object.__setattr__(other_pdk, "name", "other")
        with self.assertRaises(ReplayError):
            replay.check_pdk(other_pdk, self.provenance)


class PdkMatchCliTest(MovedBundle):
    def test_the_cli_refuses_a_pdk_the_record_does_not_name(self):
        shutil.copytree(self.pdk_root / "fixtureA", self.pdk_root / "fixtureB")
        code, out, err = self.replay(env={"PDK": "fixtureB"})
        self.assertEqual(code, 1)
        self.assertIn("fixture/fixtureB", err)
        self.assertIn("fixture/fixtureA", err)
        self.assertIn("frozen inputs verified against the record", out)
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_an_unresolvable_pdk_is_a_diagnostic_and_a_nonzero_exit(self):
        code, _out, err = self.replay(env={"PDK_ROOT": str(self.tmp / "nowhere")})
        self.assertEqual(code, 1)
        self.assertIn("PDK not found", err)


class RunReplayTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.workdir = Path(self._tmp.name)
        self.retained = "m_v_mid = 9.0e-1\n"

    def run_with_output(self, stdout, stderr="", returncode=0):
        proc = subprocess.CompletedProcess([], returncode, stdout, stderr)
        with patch.object(runner.subprocess, "run", return_value=proc):
            return replay.run_replay("* scratch deck\n", self.retained, CORNER_ID,
                                     self.workdir, required_measurements={"v_mid"})

    def test_requires_the_same_measurement_names_and_values(self):
        matched = self.run_with_output("m_v_mid = 0.9\n")
        self.assertEqual(matched.status, "ok")
        self.assertEqual(matched.measurements, matched.retained)
        for output in ("m_v_mid = 0.5\n", "", "m_v_mid = 0.9\nm_extra = 1\n"):
            with self.subTest(output=output):
                result = self.run_with_output(output)
                self.assertEqual(result.status, "mismatch")
                self.assertNotEqual(result.measurements, result.retained)
                self.assertIn("differ", result.message)

    def test_a_simulator_failure_cannot_pass_with_matching_measurements(self):
        for code, stderr, diagnostic in (
            (1, "", "ngspice exit 1"),
            (0, "Error: bad netlist", "Error: bad netlist"),
        ):
            with self.subTest(code=code, stderr=stderr):
                result = self.run_with_output(self.retained, stderr, code)
                self.assertEqual(result.status, "failed")
                self.assertEqual(result.measurements, result.retained)
                self.assertIn(diagnostic, result.message)
                self.assertIn(self.retained, result.log.read_text())

    def test_nonfinite_measurements_fail(self):
        result = self.run_with_output("m_v_mid = 1e999\n")
        self.assertEqual(result.status, "failed")
        self.assertIn("nonfinite measurement(s)", result.message)

    def test_timeout_fails_and_retains_the_partial_log_in_scratch(self):
        timeout = subprocess.TimeoutExpired(
            [runner.NGSPICE], 2, output=self.retained.encode(), stderr=b"partial error"
        )
        with patch.object(runner.subprocess, "run", side_effect=timeout):
            result = replay.run_replay("* scratch deck\n", self.retained, CORNER_ID,
                                       self.workdir, timeout_s=2, required_measurements={"v_mid"})
        self.assertEqual(result.status, "failed")
        self.assertIn("timed out after 2s", result.message)
        self.assertEqual(result.retained, {"v_mid": 0.9})
        self.assertEqual(result.log.read_text(),
                         self.retained + "partial error\nTIMEOUT after 2s\n")


class SharedLauncherTest(unittest.TestCase):
    """A point run and a replay launch ngspice and write their logs alike."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tmp = Path(self._tmp.name)
        self.pdk = fixture_pdk(write_pdk_root(tmp / "pdk") / "fixtureA")
        self.tb = write_experiment(tmp / "divider" / "testbench", netlist="design.ngspice")
        self.workdir = tmp / "work"
        self.log_dir = tmp / "logs"
        self.replay_dir = tmp / "replay"

    def run_both(self, **mock):
        with patch.object(runner.subprocess, "run", **mock) as run:
            point = runner.run_point(self.tb, self.pdk, nominal_point(), self.workdir,
                                     timeout_s=2, log_dir=self.log_dir)
            replayed = replay.run_replay("* scratch deck\n", "m_v_mid = 0.9\n", CORNER_ID,
                                         self.replay_dir, timeout_s=2,
                                         required_measurements={"v_mid"})
        for call, cwd in zip(run.call_args_list, (self.workdir, self.replay_dir), strict=True):
            self.assertEqual(call.args[0], [runner.NGSPICE, "-b", str(cwd / f"{CORNER_ID}.spice")])
            self.assertEqual(call.kwargs, {"capture_output": True, "text": True,
                                           "timeout": 2, "cwd": cwd, "check": False})
        return point, replayed

    def test_a_completed_process_logs_stdout_then_stderr(self):
        proc = subprocess.CompletedProcess([], 0, "m_v_mid = 0.9\n", "note\n")
        point, replayed = self.run_both(return_value=proc)
        self.assertEqual((point.status, replayed.status), ("ok", "ok"))
        for log in (point.log_path, replayed.log):
            self.assertEqual(log.read_text(), "m_v_mid = 0.9\n\nnote\n")

    def test_a_timeout_logs_the_partial_streams_in_each_log_directory(self):
        timeout = subprocess.TimeoutExpired(
            [runner.NGSPICE], 2, output=b"m_v_mid = 0.9\n", stderr="partial error"
        )
        point, replayed = self.run_both(side_effect=timeout)
        self.assertEqual((point.status, replayed.status), ("error", "failed"))
        self.assertEqual(point.log_path, self.log_dir / f"{CORNER_ID}.log")
        self.assertFalse((self.workdir / f"{CORNER_ID}.log").exists())
        for result, log in ((point, point.log_path), (replayed, replayed.log)):
            self.assertEqual(result.message, "ngspice timed out after 2s")
            self.assertEqual(log.read_text(),
                             "m_v_mid = 0.9\npartial error\nTIMEOUT after 2s\n")

    def test_a_missing_executable_raises_from_both(self):
        with patch.object(runner.subprocess, "run", side_effect=FileNotFoundError("ngspice")):
            with self.assertRaises(runner.NgspiceMissing):
                runner.run_point(self.tb, self.pdk, nominal_point(), self.workdir)
            with self.assertRaises(runner.NgspiceMissing):
                replay.run_replay("* scratch deck\n", "", CORNER_ID, self.replay_dir,
                                  required_measurements=set())


class ReplayCliTest(MovedBundle):
    def setUp(self):
        super().setUp()
        version = patch.object(cli, "ngspice_version", return_value="ngspice-47")
        version.start()
        self.addCleanup(version.stop)

    def test_extra_subckts_cannot_claim_either_owned_include(self):
        pdk = fixture_pdk(self.pdk_root / "fixtureA")
        tb = load(self.exp / "testbench")
        tb.frozen_netlist = self.frozen / tb.netlist.name
        for foreign in (self.tmp / tb.netlist.name, self.tmp / pdk.design_include.name,
                        tb.frozen_netlist, pdk.design_include):
            with self.subTest(path=foreign):
                self.deck.write_text(runner.compose_deck(
                    tb, pdk, nominal_point(), extra_subckts=lambda _, foreign=foreign: [f'.include "{foreign}"']
                ))
                with patch.object(cli, "run_replay") as simulate:
                    code, _, err = self.replay()
                self.assertEqual(code, 1)
                self.assertIn(str(foreign), err)
                simulate.assert_not_called()
                self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_scratch_parent_inside_evidence_is_refused_before_allocation(self):
        alias = self.tmp / "alias"
        alias.symlink_to(self.frozen, target_is_directory=True)
        before = tree(self.exp)
        entries = sorted(self.exp.rglob("*"))
        for parent in (self.bundle, self.frozen / "new", alias / "nested",
                       self.exp / "records", self.exp / "netlist-snapshots"):
            with self.subTest(parent=parent), patch.object(cli, "_allocate_workspace") as allocate:
                code, _, err = self.replay(workdir=parent)
                self.assertEqual(code, 1)
                self.assertIn("inside retained evidence", err)
                allocate.assert_not_called()
                self.assertEqual(tree(self.exp), before)
                self.assertEqual(sorted(self.exp.rglob("*")), entries)

    def test_a_block_library_is_refused_before_creating_scratch_or_running(self):
        path = self.tmp / "producer" / "block" / "mim.lib"
        self.deck.write_text(self.deck.read_text().replace(
            ".temp", f'.lib "{path}" tt\n.temp', 1
        ))
        before = tree(self.exp)
        with patch.object(cli, "run_replay") as simulate:
            code, out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("recorded PDK model library", err)
        self.assertIn(str(path), err)
        self.assertNotIn("ok:", out)
        simulate.assert_not_called()
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())
        self.assertEqual(tree(self.exp), before)

    def test_cli_returns_nonzero_when_the_measurements_differ(self):
        proc = subprocess.CompletedProcess([], 0, "m_v_mid = 0.5\n", "")
        before = replay.snapshot(self.bundle, self.record_path)
        with patch.object(runner.subprocess, "run", return_value=proc):
            code, out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("v_mid: retained 0.9, replayed 0.5  [MISMATCH]", out)
        self.assertIn("FAIL: replay mismatch", err)
        self.assertNotIn("ok:", out)
        self.assertEqual(replay.snapshot(self.bundle, self.record_path), before)

    def test_two_empty_measurement_sets_do_not_match_the_frozen_manifest(self):
        self.deck.with_suffix(".log").write_text("")
        proc = subprocess.CompletedProcess([], 0, "", "")
        with patch.object(runner.subprocess, "run", return_value=proc):
            code, _, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("missing required measurement(s) in both logs: v_mid", err)

    def test_cli_does_not_report_success_if_the_retained_evidence_changes(self):
        original = self.record_path.read_text()

        def simulate(*args, **kwargs):
            self.record_path.write_text(original + "\n")
            return replay.ReplayResult("ok", {"v_mid": 0.9}, {"v_mid": 0.9})

        with patch.object(cli, "run_replay", side_effect=simulate):
            code, out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("the replay changed the retained evidence", err)
        self.assertNotIn("ok:", out)


class ReplayEndToEnd(unittest.TestCase):
    """Needs ngspice; skips, with the reason, when it is absent. Records a
    real one-point run through ``cli.main``, then moves the experiment and
    the fixture PDK to new roots and deletes the producer tree."""

    def setUp(self):
        if not shutil.which(runner.NGSPICE):
            self.skipTest(f"end-to-end replay skipped: {runner.NGSPICE} not on PATH")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        producer = self.tmp / "producer"
        pdk_root = write_pdk_root(producer / "pdk")
        sim = write_sim_dir(producer / "repo" / "sim", pdk_config(pdk_root))
        exp = write_experiment(sim / "divider" / "testbench", netlist="design.ngspice").experiment_dir
        out = StringIO()
        with patch.object(cli, "SIM_DIR", sim), redirect_stdout(out):
            code = cli.main(["run", str(exp), "--corners", "tt",
                             "--subset-reason", "replay fixture: one point"])
        self.assertEqual(code, 0, out.getvalue())
        (record_path,) = (exp / "records").glob("*.md")
        self.record_id = record_path.stem
        produced = exp / "corners" / self.record_id
        (deck_path,) = produced.glob("*.spice")
        self.corner_id = deck_path.stem
        self.assertEqual(self.corner_id, CORNER_ID)
        self.original = runner.parse_measurements(
            (produced / f"{self.corner_id}.log").read_text()
        )
        self.assertEqual(self.original, {"v_mid": 0.9})

        consumer = self.tmp / "consumer"
        (consumer / "repo" / "sim").mkdir(parents=True)
        self.exp = consumer / "repo" / "sim" / "divider"
        shutil.move(str(exp), str(self.exp))
        self.pdk_root = consumer / "pdk"
        shutil.move(str(pdk_root), str(self.pdk_root))
        shutil.rmtree(producer)
        self.assertFalse(producer.exists())
        self.sim = write_sim_dir(consumer / "repo" / "sim", pdk_config(producer / "pdk"))
        self.bundle = self.exp / "corners" / self.record_id
        self.deck = self.bundle / deck_path.name
        self.retained_deck_text = self.deck.read_text()
        self.producer_refs = [l for l in file_lines(self.retained_deck_text)
                              if str(producer) in l]
        self.assertEqual(len(self.producer_refs), 3)

    def replay(self, deck: Path | None = None, env: dict | None = None):
        environment = {"PDK_ROOT": str(self.pdk_root), "PDK": "", "FIXTURE_PDK_PATH": ""}
        environment.update(env or {})
        out, err = StringIO(), StringIO()
        with patch.object(cli, "SIM_DIR", self.sim), patch.dict(os.environ, environment), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["replay", str(deck or self.deck)])
        return code, out.getvalue(), err.getvalue()

    def workspaces(self) -> list[Path]:
        parent = self.exp / cli.REPLAY_SCRATCH_DIRNAME
        return sorted(p for p in parent.iterdir()) if parent.is_dir() else []

    def test_replay_from_the_new_roots_reproduces_the_measurement(self):
        code, out, err = self.replay()
        self.assertEqual(code, 0, err)
        self.assertIn(f"point {self.corner_id} was ok", out)
        self.assertIn("frozen inputs verified against the record: tb.json, design.ngspice", out)
        self.assertIn("pdk: fixture fixtureA (fixture-pdk-rev1) via PDK_ROOT", out)
        self.assertIn("v_mid: retained 0.9, replayed 0.9  [match]", out)
        self.assertIn("ok: replay reproduced the retained measurements", out)
        self.assertEqual(err, "")

    def test_the_retained_files_stay_byte_identical_and_the_products_stay_in_scratch(self):
        before = tree(self.exp)
        code, _out, err = self.replay()
        self.assertEqual(code, 0, err)
        after = tree(self.exp)
        for rel, digest in before.items():
            self.assertEqual(after.get(rel), digest, rel)
        added = sorted(set(after) - set(before))
        self.assertTrue(added)
        self.assertTrue(all(rel.startswith(f"{cli.REPLAY_SCRATCH_DIRNAME}/") for rel in added),
                        added)
        for rel in (
            f"corners/{self.record_id}/{self.corner_id}.spice",
            f"corners/{self.record_id}/{self.corner_id}.log",
            f"corners/{self.record_id}/frozen/design.ngspice",
            f"corners/{self.record_id}/frozen/tb.json",
            f"records/{self.record_id}.md",
        ):
            self.assertEqual(after[rel], before[rel])

    def test_the_scratch_deck_rebinds_only_the_harness_owned_references(self):
        code, out, err = self.replay()
        self.assertEqual(code, 0, err)
        (workspace,) = self.workspaces()
        scratch_deck = (workspace / self.deck.name).read_text()
        retained_lines = self.retained_deck_text.split("\n")
        scratch_lines = scratch_deck.split("\n")
        self.assertEqual(len(retained_lines), len(scratch_lines))
        changed = [(a, b) for a, b in zip(retained_lines, scratch_lines) if a != b]
        self.assertEqual([a for a, _ in changed], self.producer_refs)
        self.assertEqual(len(changed), 3)
        self.assertEqual(
            [b for _, b in changed],
            [
                f'.include "{self.pdk_root / "fixtureA" / "libs.tech" / "design.ngspice"}"',
                f'.lib "{self.pdk_root / "fixtureA" / "libs.tech" / "models.lib"}" tt',
                f'.include "{self.bundle / "frozen" / "design.ngspice"}"',
            ],
        )
        self.assertNotIn(str(self.tmp / "producer"), "\n".join(file_lines(scratch_deck)))
        self.assertEqual(self.deck.read_text(), self.retained_deck_text)
        self.assertEqual(
            runner.parse_measurements((workspace / f"{self.corner_id}.log").read_text()),
            self.original,
        )
        self.assertIn(f"scratch workspace: {workspace}", out)

    def test_crlf_line_endings_survive_into_the_scratch_deck(self):
        crlf = self.retained_deck_text.replace("\n", "\r\n").encode()
        self.deck.write_bytes(crlf)
        code, _out, err = self.replay()
        self.assertEqual(code, 0, err)
        (workspace,) = self.workspaces()
        scratch = (workspace / self.deck.name).read_bytes()
        retained_lines = crlf.split(b"\n")
        scratch_lines = scratch.split(b"\n")
        self.assertEqual(len(retained_lines), len(scratch_lines))
        changed = [a for a, b in zip(retained_lines, scratch_lines) if a != b]
        self.assertEqual(len(changed), 3)
        self.assertTrue(all(line.endswith(b"\r") for line in scratch_lines[:-1]))
        self.assertEqual(self.deck.read_bytes(), crlf)

    def test_each_replay_gets_its_own_workspace(self):
        self.assertEqual(self.replay()[0], 0)
        self.assertEqual(self.replay()[0], 0)
        self.assertEqual(len(self.workspaces()), 2)

    def test_equal_partial_or_empty_logs_cannot_reproduce_a_failed_point(self):
        for measure in ({"v_mid": "mean(v(mid))", "wave": "v(mid)"}, {"wave": "v(mid)"}):
            with self.subTest(measure=measure):
                exp = self.sim / f"transient-{len(measure)}"
                tb = write_experiment(exp / "testbench", analyses=["tran 1n 2n"], measure=measure,
                                      checks={"wave": {"min": 0}})
                with patch.object(cli, "SIM_DIR", self.sim), \
                        patch.dict(os.environ, {"PDK_ROOT": str(self.pdk_root)}), \
                        redirect_stdout(StringIO()):
                    code = cli.main(["run", str(exp), "--corners", "tt",
                                     "--subset-reason", "transient fixture"])
                self.assertEqual(code, 1)
                (deck,) = (exp / "corners").glob("*/*.spice")
                parsed = runner.parse_measurements(deck.with_suffix(".log").read_text())
                self.assertEqual(set(parsed), set(measure) - {"wave"})
                # Only the hashed manifest in the bundle describes this point.
                (tb.directory / "tb.json").unlink()
                code, out, err = self.replay(deck)
                self.assertEqual(code, 1)
                self.assertIn("missing required measurement(s) in both logs: wave", err)
                self.assertNotIn("ok: replay reproduced", out)

    def test_replay_uses_the_deck_and_log_recorded_by_run_sample(self):
        tb = load(self.exp / "testbench")
        pdk = fixture_pdk(self.pdk_root / "fixtureA")
        plan = montecarlo.MonteCarloPlan(resolve_corners(["tt_mm"])[0], 27.0, 1.8,
                                         n=1, base_seed=7, min_samples=1)
        bundle = self.exp / "corners" / RECORD_ID
        freeze(tb, bundle / "frozen")
        result = montecarlo.run_sample(tb, pdk, plan, 0, self.tmp / "mc", log_dir=bundle)
        self.assertEqual(result.status, "ok", result.message)
        record = report.build_record(
            tb, pdk, [plan.point], [result], "ngspice-47", self.sim.parent, RECORD_ID,
            "2026-12-21T00:00:00+00:00", 1.0, git=NO_GIT, evidence_dir=bundle,
        )
        report.write_record(record, self.exp)
        self.assertEqual(result.deck_path.name, f"{plan.point.corner_id}_mc0000.spice")
        code, out, err = self.replay(result.deck_path)
        self.assertEqual(code, 0, err)
        self.assertIn(f"point {plan.point.corner_id} was ok", out)
        self.assertIn("v_mid: retained 0.9, replayed 0.9  [match]", out)
        (workspace,) = self.workspaces()
        self.assertIn(f".options seed={plan.seed(0)}", (workspace / result.deck).read_text())

    def test_workdir_names_the_scratch_parent(self):
        parent = self.tmp / "scratch"
        out, err = StringIO(), StringIO()
        with patch.object(cli, "SIM_DIR", self.sim), \
                patch.dict(os.environ, {"PDK_ROOT": str(self.pdk_root)}), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["replay", str(self.deck), "--workdir", str(parent)])
        self.assertEqual(code, 0, err.getvalue())
        (workspace,) = sorted(parent.iterdir())
        self.assertTrue(workspace.name.startswith("replay-"))
        self.assertFalse((self.exp / cli.REPLAY_SCRATCH_DIRNAME).exists())

    def test_a_revision_drift_is_a_warning_not_a_refusal(self):
        (self.pdk_root / "fixtureA" / "SOURCES").write_text("fixture-pdk-rev2\n")
        code, out, err = self.replay()
        self.assertEqual(code, 0, err)
        self.assertIn("revision fixture-pdk-rev2", err)
        self.assertIn("fixture-pdk-rev1", err)
        self.assertIn("[match]", out)

    def test_a_scratch_deck_of_the_recorded_run_is_not_replayable(self):
        (executed,) = (self.exp / "_build").rglob(self.deck.name)
        self.assertEqual(
            [l for l in file_lines(executed.read_text()) if str(self.tmp / "producer") in l],
            self.producer_refs,
        )
        code, _out, err = self.replay(deck=executed)
        self.assertEqual(code, 1)
        self.assertIn("not a retained deck", err)
        self.assertEqual(self.workspaces(), [])

    def test_an_altered_frozen_fragment_is_refused_before_any_simulation(self):
        fragment = self.bundle / "frozen" / "design.ngspice"
        fragment.chmod(0o644)
        fragment.write_text(FRAGMENT + "* edited after the run\n")
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("frozen netlist fragment does not match the record", err)
        self.assertEqual(self.workspaces(), [])

    def test_a_missing_frozen_fragment_is_refused_before_any_simulation(self):
        fragment = self.bundle / "frozen" / "design.ngspice"
        fragment.chmod(0o644)
        fragment.unlink()
        code, _out, err = self.replay()
        self.assertEqual(code, 1)
        self.assertIn("frozen netlist fragment is missing", err)
        self.assertEqual(self.workspaces(), [])


class SnapshotTest(unittest.TestCase):
    def test_a_snapshot_covers_every_file_and_follows_a_change(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "a").mkdir()
            (root / "a" / "x").write_text("x")
            (root / "a" / "y").write_text("y")
            lone = root / "lone"
            lone.write_text("lone")
            before = replay.snapshot(root / "a", lone)
            self.assertEqual(sorted(before), [str(root / "a" / "x"), str(root / "a" / "y"), str(lone)])
            self.assertEqual(before[str(root / "a" / "x")], hashlib.sha256(b"x").hexdigest())
            self.assertEqual(replay.snapshot(root / "a", lone), before)
            (root / "a" / "y").write_text("changed")
            self.assertNotEqual(replay.snapshot(root / "a", lone), before)
            (root / "a" / "y").write_text("y")
            (root / "a" / "new").write_text("new")
            self.assertNotEqual(replay.snapshot(root / "a", lone), before)
            self.assertEqual(replay.snapshot(root / "a"), replay.snapshot(root / "a"))


if __name__ == "__main__":
    unittest.main()
