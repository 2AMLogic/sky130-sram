"""Exercise the campaign dispatch without a PDK, klt or a batch account."""

from contextlib import ExitStack, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run


class DispatchTest(unittest.TestCase):
    def setUp(self):
        contexts = ExitStack()
        self.addCleanup(contexts.close)
        experiment = Path(contexts.enter_context(TemporaryDirectory()))
        shutil.copytree(run.EXPERIMENT / "testbench", experiment / "testbench")
        models = SimpleNamespace(
            variant="sky130A", version="test", path=experiment / "sky130A",
            model_lib_rel="libs.tech/ngspice/sky130.lib.spice",
        )
        contexts.enter_context(patch.object(run, "EXPERIMENT", experiment))
        contexts.enter_context(patch.object(run, "derive_netlist"))
        contexts.enter_context(patch.object(run.pdk, "find_pdk", return_value=models))
        contexts.enter_context(patch.object(run.toolchain, "check", return_value=[]))
        contexts.enter_context(patch.object(run.runner, "ngspice_version", return_value="ngspice-47"))
        contexts.enter_context(patch.object(run.report, "git_provenance", return_value={}))
        contexts.enter_context(patch.dict(run.os.environ, {"KLT_SIM_BACKEND": "batch"}))
        contexts.enter_context(redirect_stdout(StringIO()))
        self.spawn = contexts.enter_context(patch.object(run.subprocess, "run"))

    def test_campaign_inherits_batch_and_propagates_transport_failure(self):
        self.spawn.return_value = subprocess.CompletedProcess(["klt", "sim"], 1)
        with patch.object(sys, "argv", ["run.py"]), self.assertRaises(subprocess.CalledProcessError):
            run.main()

        self.spawn.assert_called_once()
        cmd, = self.spawn.call_args.args
        kwargs = self.spawn.call_args.kwargs
        self.assertNotIn("--backend", cmd)
        self.assertEqual(cmd[cmd.index("--max-workers") + 1], "2")
        self.assertEqual(kwargs["env"]["KLT_SIM_BACKEND"], "batch")
        request = json.loads((kwargs["cwd"] / "request.json").read_text())
        self.assertNotIn("backend", request)
        self.assertEqual(len(request["decks"]), 50)
        self.assertEqual(request["batch"]["capacity_wait_s"], 600)
        cap = request["batch"]["max_units_per_job"]
        self.assertGreater(cap, 0)
        self.assertLessEqual(cap * max(deck["timeout_s"] for deck in request["decks"]) + 120, 3600)

    def test_explicit_local_probe_runs_one_timing_deck(self):
        self.spawn.return_value = subprocess.CompletedProcess(["klt", "sim"], 0)
        pulse = {"row": 0, "delay": 0.5, "rise": 0.2, "fall": 0.2, "width": 4.0, "width_pass": True}
        argv = ["run.py", "--backend", "local", "--corner", "tt_25c_1.80v"]
        with patch.object(sys, "argv", argv), patch.object(run, "grade_timing", return_value=[pulse]) as grade:
            self.assertEqual(run.main(), 0)

        self.spawn.assert_called_once()
        cmd, = self.spawn.call_args.args
        self.assertEqual(cmd[cmd.index("--backend") + 1], "local")
        work = self.spawn.call_args.kwargs["cwd"]
        request = json.loads((work / "request.json").read_text())
        self.assertEqual([deck["id"] for deck in request["decks"]], ["timing_tt_25c_1.80v"])
        self.assertEqual(grade.call_args.args[1], work / "out" / "timing_tt_25c_1.80v" / "waves.dat")
