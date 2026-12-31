"""The sky130 corner registry and the ``tt_mm`` mismatch Monte Carlo decks.

Hermetic: the decks are composed against a tiny fixture model library and a
fixture netlist fragment, so no PDK install and no simulator are needed for
most tests. The install check needs sky130A, and :class:`SmokeTest` also needs
``ngspice``. They skip with a reason when the prerequisites are absent.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "sim"))

from harness import cli, corners, montecarlo, report, runner, testbench, toolchain
from harness import pdk as pdk_mod
from harness.corners import Corner, PvtPoint, build_grid, resolve_corners
from harness.pdk import Pdk, PdkConfigError, PdkNotFound
from harness.testbench import Testbench, load

SIM_DIR = REPO_ROOT / "sim"
PDK_JSON = SIM_DIR / "pdk.json"
MOS_CORNERS = ("tt", "ff", "ss", "fs", "sf")

#: Stands in for ``libs.tech/ngspice/sky130.lib.spice``: the five MOS sections
#: and ``tt_mm`` at top level, plus the shapes a section scanner must NOT read
#: as a top-level definition (a nested section, an include-form ``.lib``).
FIXTURE_LIB = """\
* fixture model library -- do not edit
.lib tt
.param mc_mm_switch=0
.endl tt
.lib ff
.param mc_mm_switch=0
.endl ff
.lib ss
.param mc_mm_switch=0
.endl ss
.lib fs
.param mc_mm_switch=0
.endl fs
.lib sf $ a trailing comment is not part of the name
.param mc_mm_switch=0
.endl sf
.LIB Mixed
.ENDL mixed
.lib tt_mm
.param mc_mm_switch=1
.endl tt_mm
.lib outer
.lib nested
.endl nested
.endl outer
.lib "other.lib" remote
"""

#: A netlist fragment in the harness's discipline: the circuit only. The
#: harness supplies the models, ``.temp``, the seed and the control block, and
#: hands the fragment ``vdd_val``.
FRAGMENT = """\
* fixture fragment: three NFETs, one mismatch draw each under tt_mm
.param w_nfet=0.42
Vd d 0 DC {vdd_val}
Ve e 0 DC {vdd_val}
Vf f 0 DC {vdd_val}
Xd d d 0 0 sky130_fd_pr__nfet_01v8 W={w_nfet} L=0.15
Xe e e 0 0 sky130_fd_pr__nfet_01v8 W={w_nfet} L=0.15
Xf f f 0 0 sky130_fd_pr__nfet_01v8 W={w_nfet} L=0.15
"""

MEASURE = {"i_d": "i(vd)", "i_e": "i(ve)", "i_f": "i(vf)"}


def committed_config() -> dict:
    return json.loads(PDK_JSON.read_text())


#: The manifest keys that name the PVT axes.
PVT_KEYS = ("nominal_supply_v", "supply_tolerance", "temperatures_c")


def off_default_config() -> dict:
    """The committed config with every PVT axis moved off the generic
    ``corners.DEFAULT_*`` literal, so a fallback to the literal is tellable
    from a read of the config. The rails are exact to two decimals (1.14 /
    1.20 / 1.26 V) so the conformance report names them unambiguously."""
    config = {
        **committed_config(),
        "nominal_supply_v": 1.2,
        "supply_tolerance": 0.05,
        "temperatures_c": [0, 30, 90],
    }
    # These fixtures exercise the supply and temperature axes with a 3-process
    # grid; the pinned process axis is covered against the committed config.
    config.pop("process_corners", None)
    return config


def write_sim_config(root: Path, config: dict) -> Path:
    """A temporary ``sim/`` directory whose ``pdk.json`` is ``config``."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "pdk.json").write_text(json.dumps(config))
    return root


def write_experiment(
    root: Path, sim_dir: Path | None = None, omit: tuple[str, ...] = (), **manifest
) -> Testbench:
    """A loaded Testbench (real manifest loader) over :data:`FRAGMENT`.

    ``omit`` drops those keys from the manifest, so each falls back to the
    block config in ``sim_dir`` (the committed ``sim/`` when ``None``).
    """
    root.mkdir(parents=True, exist_ok=True)
    body = {
        "name": "fixture",
        "netlist": "frag.spice",
        "measure": MEASURE,
        "checks": {"i_d": {"min": 0}},
    }
    body.update(manifest)
    for key in omit:
        body.pop(key, None)
    (root / "tb.json").write_text(json.dumps(body))
    (root / "frag.spice").write_text(FRAGMENT)
    return load(root, sim_dir=sim_dir)


def write_pdk(root: Path) -> Pdk:
    """A Pdk whose model library is :data:`FIXTURE_LIB`."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "models.lib").write_text(FIXTURE_LIB)
    return Pdk(
        name="sky130",
        path=root,
        variant="sky130A",
        source="fixture",
        model_lib_rel="models.lib",
    )


class TestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.committed_sim = write_sim_config(self.tmp / "committed-sim", committed_config())
        self.tb = write_experiment(self.tmp / "experiment", sim_dir=self.committed_sim)
        self.pdk = write_pdk(self.tmp / "pdk")

    def assertRefused(self, exc, detail, callable_, *args, **kwargs):
        """``callable_`` raises ``exc`` whose message names ``detail``."""
        with self.assertRaises(exc) as caught:
            callable_(*args, **kwargs)
        self.assertIn(detail, str(caught.exception))


class Sky130RegistryTest(TestCase):
    def test_sky130_set_selects_the_library_sections(self):
        selected = resolve_corners(["sky130"])
        self.assertEqual(tuple(c.name for c in selected), MOS_CORNERS)
        for corner in selected:
            self.assertEqual(corner.sections, (corner.name,))

    def test_tt_mm_is_registered_with_its_own_set(self):
        self.assertEqual(corners.CORNERS["tt_mm"].sections, ("tt_mm",))
        self.assertEqual([c.name for c in resolve_corners(["sky130_mm"])], ["tt_mm"])

    def test_mixed_corners_describe_sky130_not_the_generic_default(self):
        # sky130 names its mixed corners PMOS first: measured drive current at
        # Vgs = Vds = 1.8 V on sky130A has sf = fast NFET / slow PFET.
        self.assertIn("fast NMOS", corners.CORNERS["sf"].description)
        self.assertIn("slow PMOS", corners.CORNERS["sf"].description)
        self.assertIn("slow NMOS", corners.CORNERS["fs"].description)
        self.assertIn("fast PMOS", corners.CORNERS["fs"].description)

    def test_register_sky130_is_idempotent(self):
        before = dict(corners.CORNER_SETS)
        corners.register_sky130()
        self.assertEqual(corners.CORNER_SETS, before)


class LibrarySectionsTest(TestCase):
    def test_top_level_definitions_only(self):
        self.assertEqual(
            corners.library_sections(self.pdk.model_lib),
            {"tt", "ff", "ss", "fs", "sf", "Mixed", "tt_mm", "outer"},
        )

    def test_check_sections_accepts_a_defined_corner(self):
        corners.check_sections(corners.CORNERS["tt_mm"], self.pdk.model_lib)

    def test_wrong_section_name_is_rejected(self):
        # Planted negative control: a corner naming a section the library
        # does not define must be refused before any simulator runs.
        bogus = Corner("bogus", ("typical",), "planted wrong section name")
        self.assertRefused(
            corners.UnknownSectionError,
            "'typical'",
            corners.check_sections,
            bogus,
            self.pdk.model_lib,
        )
        self.assertRefused(
            corners.UnknownSectionError,
            "'typical'",
            runner.compose_deck,
            self.tb,
            self.pdk,
            PvtPoint(corner=bogus, temp_c=27.0, vdd=1.8),
        )
        self.assertIsInstance(
            corners.UnknownSectionError("x"), corners.CornerSelectionError
        )


class ConfiguredAxesTest(TestCase):
    def test_axes_come_from_the_committed_config(self):
        config = committed_config()
        axes = corners.pvt_axes(config)
        self.assertEqual(axes.nominal_supply_v, config["nominal_supply_v"])
        self.assertEqual(axes.supply_tolerance, tuple(config["supply_tolerance"]))
        self.assertEqual(self.tb.supply_tolerance, axes.supply_tolerance)
        self.assertEqual(axes.temperatures_c, tuple(config["temperatures_c"]))
        self.assertEqual(self.tb.temperatures_c, axes.temperatures_c)

    def test_missing_axis_is_a_config_error(self):
        config = committed_config()
        del config["supply_tolerance"]
        self.assertRefused(
            corners.PvtConfigError, "supply_tolerance", corners.pvt_axes, config
        )

    def test_invalid_axis_is_a_config_error(self):
        for key, value in (
            ("nominal_supply_v", 0),
            ("nominal_supply_v", True),
            ("supply_tolerance", 1),
            ("supply_tolerance", float("nan")),
            ("supply_tolerance", [0.10]),
            ("supply_tolerance", [0.10, True]),
            ("supply_tolerance", [-0.10, 0.08]),
            ("temperatures_c", []),
            ("temperatures_c", [27, "125"]),
        ):
            with self.subTest(key=key, value=value):
                config = {**committed_config(), key: value}
                self.assertRaises(corners.PvtConfigError, corners.pvt_axes, config)

    def test_grid_follows_the_configured_thresholds(self):
        axes = corners.pvt_axes(committed_config())
        points = build_grid(
            resolve_corners(["sky130"]),
            axes.temperatures_c,
            corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance),
        )
        self.assertEqual(len(points), 5 * 3 * 3)
        self.assertEqual({p.vdd for p in points}, {1.62, 1.80, 1.95})
        self.assertEqual({p.temp_c for p in points}, set(axes.temperatures_c))
        self.assertTrue(report.matrix_conformance(self.tb, points)["full"])

    def test_old_high_rail_does_not_count_as_the_required_rail(self):
        tb = write_experiment(
            self.tmp / "symmetric", sim_dir=self.committed_sim, supply_tolerance=0.10
        )
        supplies = corners.supply_points(tb.nominal_supply_v, tb.supply_tolerance)
        self.assertEqual(supplies, [1.62, 1.80, 1.98])
        points = build_grid(resolve_corners(["sky130"]), tb.temperatures_c, supplies)
        matrix = report.matrix_conformance(tb, points)
        self.assertFalse(matrix["full"])
        self.assertIn("supply: missing 1.95 V", matrix["missing"])

    def test_27_corner_run_does_not_count_as_the_full_process_axis(self):
        axes = corners.pvt_axes(committed_config())
        self.assertEqual(axes.process_corners, ("tt", "ss", "ff", "sf", "fs"))
        supplies = corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance)
        points = build_grid(resolve_corners(["tt", "ss", "ff"]), axes.temperatures_c, supplies)
        self.assertEqual(len(points), 27)
        matrix = report.matrix_conformance(self.tb, points)
        self.assertFalse(matrix["full"])
        self.assertIn("process: missing fs, sf", matrix["missing"])

    def test_a_shortened_process_list_shortens_the_configured_grid(self):
        full = corners.configured_grid(committed_config())
        short = corners.configured_grid({**committed_config(), "process_corners": ["ss", "tt"]})
        self.assertEqual((len(full), len(short)), (45, 18))
        self.assertEqual(list(dict.fromkeys(p.corner.name for p in short)), ["ss", "tt"])

    def test_process_corners_must_be_names(self):
        for value in ("tt", [1], [""], ["tt", "tt"]):
            with self.subTest(value=value):
                config = {**committed_config(), "process_corners": value}
                self.assertRaises(corners.PvtConfigError, corners.pvt_axes, config)

    def test_a_different_tolerance_changes_the_rails(self):
        config = {
            **committed_config(),
            "supply_tolerance": 0.05,
            "nominal_supply_v": 1.2,
        }
        axes = corners.pvt_axes(config)
        self.assertEqual(
            corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance),
            [1.14, 1.2, 1.26],
        )


class ConfiguredManifestPvtTest(TestCase):
    """An omitted PVT key follows the block's ``sim/pdk.json``, never the
    generic literal, and the mandated matrix is judged against that config."""

    def setUp(self):
        super().setUp()
        self.axes = corners.pvt_axes(off_default_config())
        self.sim = write_sim_config(self.tmp / "sim", off_default_config())

    def configured_grid(self):
        return build_grid(
            resolve_corners(["tt", "ff", "ss"]),
            self.axes.temperatures_c,
            corners.supply_points(self.axes.nominal_supply_v, self.axes.supply_tolerance),
        )

    def test_omitted_keys_follow_the_block_config(self):
        explicit = {"nominal_supply_v": 1.5, "supply_tolerance": 0.1, "temperatures_c": [25]}
        for key in PVT_KEYS:
            with self.subTest(omitted=key):
                tb = write_experiment(
                    self.tmp / f"omit-{key}", sim_dir=self.sim, omit=(key,), **explicit
                )
                self.assertEqual(getattr(tb, key), getattr(self.axes, key))
        tb = write_experiment(self.tmp / "omit-all", sim_dir=self.sim, omit=PVT_KEYS)
        self.assertEqual(
            (tb.nominal_supply_v, tb.supply_tolerance, tb.temperatures_c),
            (1.2, 0.05, (0.0, 30.0, 90.0)),
        )
        self.assertEqual(tb.mandated_axes, self.axes)
        deck = runner.compose_deck(
            tb, self.pdk, PvtPoint(corner=corners.CORNERS["tt"], temp_c=30.0, vdd=1.26)
        )
        self.assertIn(".param vdd_val=1.26", deck)
        self.assertIn(".param vdd_nom=1.2", deck)
        self.assertIn(".temp 30.0", deck)

    def test_explicit_manifest_values_still_win(self):
        tb = write_experiment(
            self.tmp / "explicit",
            sim_dir=self.sim,
            nominal_supply_v=1.5,
            supply_tolerance=0.1,
            temperatures_c=[-40, 27],
        )
        self.assertEqual(
            (tb.nominal_supply_v, tb.supply_tolerance, tb.temperatures_c),
            (1.5, 0.1, (-40.0, 27.0)),
        )
        mixed = write_experiment(
            self.tmp / "mixed", sim_dir=self.sim, nominal_supply_v=1.5, temperatures_c=[-40, 27, 125]
        )
        self.assertEqual(
            (mixed.nominal_supply_v, mixed.supply_tolerance, mixed.temperatures_c),
            (1.5, 0.05, (-40.0, 27.0, 125.0)),
        )

    def test_manifest_tolerance_pair_overrides_only_the_requested_rails(self):
        tb = write_experiment(
            self.tmp / "asymmetric", sim_dir=self.sim, supply_tolerance=[0.05, 0.10]
        )
        rails = corners.supply_points(tb.nominal_supply_v, tb.supply_tolerance)
        self.assertEqual(rails, [1.14, 1.20, 1.32])
        points = build_grid(resolve_corners(["tt", "ff", "ss"]), tb.temperatures_c, rails)
        matrix = report.matrix_conformance(tb, points)
        self.assertFalse(matrix["full"])
        self.assertIn("supply: missing 1.26 V", matrix["missing"])

    def test_an_invalid_explicit_value_is_refused_not_replaced_by_the_config(self):
        for key, value in (
            ("nominal_supply_v", 0),
            ("nominal_supply_v", True),
            ("supply_tolerance", 1),
            ("supply_tolerance", [0.05, 1]),
            ("temperatures_c", []),
            ("temperatures_c", "27"),
        ):
            with self.subTest(key=key, value=value):
                self.assertRefused(
                    ValueError,
                    f"'{key}'",
                    write_experiment,
                    self.tmp / f"bad-{key}-{type(value).__name__}",
                    sim_dir=self.sim,
                    **{key: value},
                )

    def test_a_config_missing_an_axis_is_refused_at_load(self):
        config = off_default_config()
        del config["supply_tolerance"]
        sim = write_sim_config(self.tmp / "no-tolerance", config)
        self.assertRefused(
            ValueError,
            "supply_tolerance",
            write_experiment,
            self.tmp / "x",
            sim_dir=sim,
            omit=("supply_tolerance",),
        )

    def test_matrix_conformance_judges_against_the_block_config(self):
        tb = write_experiment(self.tmp / "omit-all", sim_dir=self.sim, omit=PVT_KEYS)
        full = self.configured_grid()
        self.assertEqual(len(full), 3 * 3 * 3)
        conformance = report.matrix_conformance(tb, full)
        self.assertTrue(conformance["full"])
        self.assertEqual(conformance["missing"], [])
        self.assertEqual(conformance["coverage"]["complete"], True)

        generic = build_grid(
            resolve_corners(["tt", "ff", "ss"]),
            corners.DEFAULT_TEMPERATURES_C,
            corners.supply_points(),
        )
        conformance = report.matrix_conformance(tb, generic)
        self.assertFalse(conformance["full"])
        self.assertIn("temperature: missing 0 C, 30 C, 90 C", conformance["missing"])
        self.assertIn("supply: missing 1.14 V, 1.20 V, 1.26 V", conformance["missing"])

    def test_a_grid_missing_a_configured_point_is_incomplete(self):
        tb = write_experiment(self.tmp / "omit-all", sim_dir=self.sim, omit=PVT_KEYS)
        hole = [
            p
            for p in self.configured_grid()
            if (p.corner.name, p.temp_c, p.vdd) != ("ff", 30.0, 1.2)
        ]
        conformance = report.matrix_conformance(tb, hole)
        self.assertFalse(conformance["full"])
        self.assertEqual(len(conformance["missing"]), 1)
        self.assertIn("tuples: 1 of 27", conformance["missing"][0])
        self.assertIn("ff/30 C/1.20 V", conformance["missing"][0])
        self.assertEqual(conformance["coverage"]["absent"], 1)

    def test_an_explicit_narrower_manifest_is_a_subset_of_the_configured_matrix(self):
        tb = write_experiment(self.tmp / "narrow", sim_dir=self.sim, temperatures_c=[30])
        self.assertEqual(tb.temperatures_c, (30.0,))
        self.assertEqual(tb.mandated_axes, self.axes)
        grid = build_grid(
            resolve_corners(["tt", "ff", "ss"]),
            tb.temperatures_c,
            corners.supply_points(tb.nominal_supply_v, tb.supply_tolerance),
        )
        conformance = report.matrix_conformance(tb, grid)
        self.assertFalse(conformance["full"])
        self.assertIn("temperature: missing 0 C, 90 C", conformance["missing"])
        self.assertNotIn(
            "supply: missing 1.14 V, 1.20 V, 1.26 V", conformance["missing"]
        )

    def test_the_committed_config_is_the_default(self):
        axes = corners.pvt_axes(committed_config())
        with patch.object(testbench, "SIM_DIR", self.committed_sim):
            tb = write_experiment(self.tmp / "committed", omit=PVT_KEYS)
        self.assertEqual(tb.mandated_axes, axes)
        self.assertEqual(
            (tb.nominal_supply_v, tb.supply_tolerance, tb.temperatures_c),
            (axes.nominal_supply_v, axes.supply_tolerance, axes.temperatures_c),
        )

    def test_local_overrides_can_narrow_the_requested_grid(self):
        (self.sim / "pdk.local.json").write_text(
            json.dumps({"supply_tolerance": 0, "temperatures_c": [30]})
        )
        tb = write_experiment(self.tmp / "local", sim_dir=self.sim, omit=PVT_KEYS)
        self.assertEqual(tb.temperatures_c, (30.0,))
        self.assertEqual(tb.supply_tolerance, 0)
        grid = build_grid(
            resolve_corners(["tt", "ff", "ss"]),
            tb.temperatures_c,
            corners.supply_points(tb.nominal_supply_v, tb.supply_tolerance),
        )
        error = StringIO()
        with redirect_stderr(error):
            self.assertFalse(cli._subset_reason_ok(tb, grid, ""))
        self.assertIn("tuples: 24 of 27", error.getvalue())
        self.assertTrue(cli._subset_reason_ok(tb, grid, "Nominal-point comparison"))
        self.assertTrue(cli._subset_reason_ok(tb, self.configured_grid(), ""))

    def test_a_hand_built_testbench_uses_the_default_block_mandate(self):
        with patch.object(testbench, "SIM_DIR", self.sim):
            tb = Testbench(
                directory=self.tb.directory,
                name="hand-built",
                netlist=self.tb.netlist,
                nominal_supply_v=1.2,
                supply_tolerance=0,
                temperatures_c=(30,),
            )
        grid = build_grid(resolve_corners(["tt", "ff", "ss"]), (30,), (1.2,))
        conformance = report.matrix_conformance(tb, grid)
        self.assertFalse(conformance["full"])
        self.assertEqual(conformance["coverage"]["absent"], 24)
        self.assertEqual(tb.mandated_axes, self.axes)
        self.assertTrue(report.matrix_conformance(tb, self.configured_grid())["full"])

    def test_cli_rejects_nonobject_pdk_configs(self):
        for filename in ("pdk.json", "pdk.local.json"):
            with self.subTest(filename=filename):
                sim = write_sim_config(self.tmp / filename, off_default_config())
                path = sim / filename
                path.write_text("null")
                error = StringIO()
                with patch.object(testbench, "SIM_DIR", sim), redirect_stderr(error):
                    self.assertEqual(cli.main(["run", str(self.tb.directory)]), 1)
                self.assertIn(f"error: {path}: expected a JSON object", error.getvalue())


class PvtDeckTest(TestCase):
    def points(self):
        axes = corners.pvt_axes(committed_config())
        return build_grid(
            resolve_corners(["sky130"]),
            axes.temperatures_c,
            corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance),
        )

    def test_every_pvt_point_composes_its_section_supply_and_temperature(self):
        lib = str(self.pdk.model_lib)
        for point in self.points():
            with self.subTest(corner_id=point.corner_id):
                deck = runner.compose_deck(self.tb, self.pdk, point)
                lib_lines = [l for l in deck.splitlines() if l.startswith(".lib ")]
                self.assertEqual(lib_lines, [f'.lib "{lib}" {point.corner.name}'])
                self.assertIn(f".param vdd_val={point.vdd}", deck)
                self.assertIn(".param vdd_nom=1.8", deck)
                self.assertIn(f".temp {point.temp_c}", deck)
                self.assertIn(f'.include "{self.tb.include_path}"', deck)
                self.assertIn(f"* {self.tb.name} @ {point.corner_id}", deck)
                self.assertNotIn("seed=", deck)

    def test_committed_pvt_corners_resolve_against_the_fixture_library(self):
        for point in self.points():
            corners.check_sections(point.corner, self.pdk.model_lib)

    def test_tt_can_be_selected_for_a_seeded_control(self):
        (point,) = build_grid(resolve_corners(["tt"]), [27], [1.8])
        lines = runner.compose_deck(self.tb, self.pdk, point, seed=7).splitlines()
        self.assertIn(f'.lib "{self.pdk.model_lib}" tt', lines)
        self.assertIn(".options seed=7", lines)


class MonteCarloPlanTest(TestCase):
    def test_plan_defaults_come_from_the_committed_config(self):
        config = committed_config()
        plan = montecarlo.make_plan(config)
        mc = config["monte_carlo"]
        self.assertEqual(plan.n, mc["min_samples"])
        self.assertEqual(plan.base_seed, mc["base_seed"])
        self.assertEqual(plan.temp_c, mc["temperature_c"])
        self.assertEqual(plan.vdd, config["nominal_supply_v"])
        self.assertEqual(plan.corner.name, mc["corner"])
        self.assertEqual(
            plan.point.corner_id, f"{mc['corner']}_{mc['temperature_c']:g}c_1.80v"
        )

    def test_n_is_a_parameter_and_the_seed_too(self):
        config = committed_config()
        plan = montecarlo.make_plan(config, n=500, base_seed=7)
        self.assertEqual((plan.n, plan.base_seed), (500, 7))

    def test_below_the_configured_floor_is_refused(self):
        # Planted negative control: a sample count under the ratified floor
        # is refused unless the run is declared a pilot.
        config = committed_config()
        floor = config["monte_carlo"]["min_samples"]
        self.assertRefused(
            montecarlo.SampleCountError,
            f"{floor}",
            montecarlo.make_plan,
            config,
            n=floor - 1,
        )
        pilot = montecarlo.make_plan(config, n=3, pilot=True)
        self.assertEqual(pilot.n, 3)

    def test_the_floor_follows_the_config(self):
        config = committed_config()
        config["monte_carlo"] = {**config["monte_carlo"], "min_samples": 5}
        self.assertEqual(montecarlo.make_plan(config, n=5).n, 5)
        self.assertRaises(
            montecarlo.SampleCountError, montecarlo.make_plan, config, n=4
        )

    def test_bad_sample_counts_are_refused(self):
        config = committed_config()
        for n in (0, -1, 2.5, True, "200"):
            with self.subTest(n=n):
                self.assertRaises(
                    ValueError, montecarlo.make_plan, config, n=n, pilot=True
                )

    def test_bad_monte_carlo_config_is_refused(self):
        good = committed_config()["monte_carlo"]
        for block in (
            {**good, "min_samples": 0},
            {**good, "min_samples": 200.0},
            {**good, "min_samples": True},
            {**good, "base_seed": -1},
            {**good, "base_seed": "1"},
            {**good, "temperature_c": float("nan")},
            {**good, "corner": "  "},
            {**good, "corner": "nope"},
            {**good, "typical_samples": 200},
            {k: v for k, v in good.items() if k != "corner"},
        ):
            with self.subTest(block=block):
                config = {**committed_config(), "monte_carlo": block}
                self.assertRaises(
                    montecarlo.McConfigError, montecarlo.make_plan, config
                )

    def test_selection_must_resolve_to_one_mismatch_corner(self):
        config = committed_config()
        with patch.dict(corners.CORNER_SETS, {"mixed": ("tt_mm", "tt")}):
            for selection in ("tt", "sky130", "mixed"):
                with self.subTest(selection=selection):
                    config["monte_carlo"]["corner"] = selection
                    self.assertRefused(
                        montecarlo.McConfigError, repr(selection), montecarlo.make_plan, config
                    )

    def test_seeds_are_reproducible_bounded_and_distinct(self):
        config = committed_config()
        plan = montecarlo.make_plan(config, n=64, pilot=True)
        seeds = plan.seeds()
        self.assertEqual(seeds, montecarlo.make_plan(config, n=64, pilot=True).seeds())
        self.assertEqual(len(set(seeds)), 64)
        self.assertTrue(all(1 <= s < 2**31 for s in seeds))
        self.assertEqual(
            seeds[3], montecarlo.derive_seed(plan.base_seed, plan.point.corner_id, 3)
        )
        self.assertNotEqual(
            seeds,
            montecarlo.make_plan(
                config, n=64, pilot=True, base_seed=plan.base_seed + 1
            ).seeds(),
        )

    def test_sample_ids_are_unique_and_ordered(self):
        plan = montecarlo.make_plan(committed_config(), n=3, pilot=True)
        self.assertEqual(
            [plan.sample_id(i) for i in range(plan.n)],
            [
                "tt_mm_25c_1.80v_mc0000",
                "tt_mm_25c_1.80v_mc0001",
                "tt_mm_25c_1.80v_mc0002",
            ],
        )


class MonteCarloDeckTest(TestCase):
    def plan(self, **kwargs):
        return montecarlo.make_plan(committed_config(), n=4, pilot=True, **kwargs)

    def test_each_deck_carries_its_seed_and_the_mismatch_section(self):
        plan = self.plan()
        decks = montecarlo.compose_decks(self.tb, self.pdk, plan)
        self.assertEqual(len(decks), plan.n)
        lib = str(self.pdk.model_lib)
        for index, (deck, seed) in enumerate(zip(decks, plan.seeds())):
            with self.subTest(index=index):
                self.assertIn(f".options seed={seed}", deck)
                self.assertIn(f"* monte-carlo seed={seed}", deck)
                self.assertIn(f'.lib "{lib}" tt_mm', deck)
                self.assertIn(".param vdd_val=1.8", deck)
                self.assertIn(".temp 25.0", deck)
                self.assertEqual(deck.count(".options seed="), 1)
                self.assertEqual(deck.count("\n.lib "), 1)

    def test_mismatch_alias_reproduces_the_direct_selection(self):
        config = committed_config()
        config["monte_carlo"]["corner"] = "tt_mm"
        direct = montecarlo.make_plan(config)
        config["monte_carlo"]["corner"] = "sky130_mm"
        alias = montecarlo.make_plan(config)
        self.assertEqual(alias.corner.sections, ("tt_mm",))
        self.assertEqual(alias.seeds(), direct.seeds())
        self.assertEqual(
            montecarlo.compose_decks(self.tb, self.pdk, alias),
            montecarlo.compose_decks(self.tb, self.pdk, direct),
        )

    def test_decks_differ_only_by_their_seed(self):
        plan = self.plan()
        stripped = set()
        for deck in montecarlo.compose_decks(self.tb, self.pdk, plan):
            stripped.add("\n".join(l for l in deck.splitlines() if "seed=" not in l))
        self.assertEqual(len(stripped), 1)

    def test_same_plan_composes_the_same_decks(self):
        plan = self.plan()
        self.assertEqual(
            montecarlo.compose_decks(self.tb, self.pdk, plan),
            montecarlo.compose_decks(self.tb, self.pdk, plan),
        )

    def test_a_manifest_seed_option_competes_with_the_sample_seed(self):
        # Planted negative control: a manifest that sets the simulator seed in
        # its own options must not silently override (or be overridden by) the
        # harness's per-sample seed.
        seeded_tb = write_experiment(
            self.tmp / "seeded", sim_dir=self.committed_sim, options=["seed=7"]
        )
        self.assertRefused(
            ValueError,
            "seed",
            runner.compose_deck,
            seeded_tb,
            self.pdk,
            self.plan().point,
            seed=1,
        )
        unseeded = runner.compose_deck(seeded_tb, self.pdk, self.plan().point)
        self.assertIn(".options seed=7", unseeded)
        self.assertNotIn("monte-carlo", unseeded)

    def test_invalid_seeds_are_refused(self):
        plan = self.plan()
        for seed in (0, -1, 2**31, 1.5, True, "5"):
            with self.subTest(seed=seed):
                self.assertRaises(
                    ValueError,
                    runner.compose_deck,
                    self.tb,
                    self.pdk,
                    plan.point,
                    seed=seed,
                )

    def test_a_pvt_point_composes_without_a_seed_unchanged(self):
        plan = self.plan()
        self.assertNotIn("seed", runner.compose_deck(self.tb, self.pdk, plan.point))

    def test_write_decks_names_each_sample(self):
        plan = self.plan()
        paths = montecarlo.write_decks(self.tb, self.pdk, plan, self.tmp / "mc")
        self.assertEqual(
            [p.name for p in paths],
            [f"tt_mm_25c_1.80v_mc{i:04d}.spice" for i in range(4)],
        )
        self.assertEqual(
            [p.read_text() for p in paths],
            montecarlo.compose_decks(self.tb, self.pdk, plan),
        )

    def test_mismatch_section_is_checked_like_any_other(self):
        plan = self.plan()
        (self.pdk.model_lib).write_text(
            FIXTURE_LIB.replace(".lib tt_mm", ".lib tt_mismatch")
        )
        self.assertRefused(
            corners.UnknownSectionError,
            "tt_mm",
            montecarlo.compose_decks,
            self.tb,
            self.pdk,
            plan,
        )


class PdkInstallTest(unittest.TestCase):
    def test_resolved_install_matches_committed_pin(self):
        try:
            pdk = pdk_mod.find_pdk(SIM_DIR)
        except PdkNotFound as exc:
            self.skipTest(f"sky130A not resolvable: {str(exc).splitlines()[0]}")
        pin = toolchain.load_pins(SIM_DIR)["pdk_version"]
        self.assertEqual(pdk.version, pin, f"PDK resolved via {pdk.source} does not match the pin")


class SmokeTest(unittest.TestCase):
    """Needs the real sky130A install and ngspice; skips, with the reason,
    when either is absent (as in PDK-free unit-test CI)."""

    def setUp(self):
        missing = []
        if not shutil.which(runner.NGSPICE):
            missing.append(f"{runner.NGSPICE} not on PATH")
        try:
            self.pdk = pdk_mod.find_pdk(SIM_DIR)
        except (PdkNotFound, PdkConfigError) as exc:
            missing.append(
                f"sky130A not resolvable from {PDK_JSON}: {str(exc).splitlines()[0]}"
            )
        if missing:
            self.skipTest("smoke run skipped: " + "; ".join(missing))
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.tb = write_experiment(self.tmp / "experiment")

    def test_registered_sections_exist_in_the_resolved_install(self):
        for name in (*MOS_CORNERS, "tt_mm"):
            with self.subTest(corner=name):
                self.assertIn(name, corners.library_sections(self.pdk.model_lib))
                corners.check_sections(corners.CORNERS[name], self.pdk.model_lib)

    def test_tt_mm_sample_is_reproducible_and_the_seed_takes_effect(self):
        config = committed_config()
        plan = montecarlo.make_plan(config, n=2, pilot=True)
        results = [
            montecarlo.run_sample(self.tb, self.pdk, plan, 0, self.tmp / "run-a"),
            montecarlo.run_sample(self.tb, self.pdk, plan, 0, self.tmp / "run-b"),
            montecarlo.run_sample(self.tb, self.pdk, plan, 1, self.tmp / "run-c"),
        ]
        for result in results:
            self.assertEqual(result.status, "ok", result.message)
        first, again, other = (r.measurements for r in results)
        self.assertEqual(first, again, "same seed did not reproduce the sample")
        self.assertTrue(
            any(first[k] != other[k] for k in MEASURE), "seed had no effect"
        )
        self.assertEqual(
            len({round(first[k], 12) for k in MEASURE}),
            3,
            "identical instances did not draw independent mismatch",
        )
        self.assertEqual(results[0].deck, "tt_mm_25c_1.80v_mc0000.spice")


if __name__ == "__main__":
    unittest.main()
