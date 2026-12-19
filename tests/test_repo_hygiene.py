"""Unit tests for scripts/check_repo_hygiene.py.

Each planted defect is exercised on its own fixture so a failure names the
one rule it broke. Never call ``main`` or ``check_unit_tests`` on the real
repository root from here: the checker discovers these tests there.
"""

import contextlib
import importlib.util
import io
import pathlib
import re
import subprocess
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("check_repo_hygiene", REPO_ROOT / "scripts" / "check_repo_hygiene.py")
hygiene = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(hygiene)

MARKER = "<" + "!-- FILL:"
AREA = hygiene.AREA_KEY
STAGE = hygiene.STAGE_KEY
UNMEASURED = hygiene.AREA_UNMEASURED
CLEAN_BODY = [AREA + " " + UNMEASURED, STAGE + " spec"]
LADDER_LINE = re.compile(r"^\s*(spec \| .+?)\s*$", re.MULTILINE)


def fence(body=None, heading="## Status", before=(), closed=True):
    lines = [heading, ""]
    lines.extend(before)
    lines.append("```")
    lines.extend(CLEAN_BODY if body is None else body)
    if closed:
        lines.append("```")
    lines.extend(["", "## Next section", ""])
    return "\n".join(lines)


FENCE_DEFECTS = {
    "no status heading": (fence(heading="## State"), "no '## Status' heading"),
    "no fence under the heading": ("## Status\n\nNothing designed yet.\n\n## Next\n", "no fenced block under '## Status'"),
    "fence never closed": (fence(closed=False), "status fence is never closed"),
    "heading between status and fence": (fence(before=["", "### Detail"]), "no fenced block under '## Status'"),
    "area line missing": (fence(body=[STAGE + " spec"]), f"exactly one '{AREA}' line"),
    "stage line missing": (fence(body=[AREA + " " + UNMEASURED]), f"exactly one '{STAGE}' line"),
    "area key misspelled": (
        fence(body=["Area (measured post-layout): " + UNMEASURED, STAGE + " spec"]),
        f"exactly one '{AREA}' line",
    ),
    "stage key misspelled": (
        fence(body=[AREA + " " + UNMEASURED, "Design Stage: spec"]),
        f"exactly one '{STAGE}' line",
    ),
    "stage key indented": (
        fence(body=[AREA + " " + UNMEASURED, "  " + STAGE + " spec"]),
        f"exactly one '{STAGE}' line",
    ),
    "two area lines": (fence(body=CLEAN_BODY + [AREA + " 1.059 mm²"]), "found 2"),
    "two stage lines": (fence(body=CLEAN_BODY + [STAGE + " silicon"]), "found 2"),
    "stage before area": (fence(body=[STAGE + " spec", AREA + " " + UNMEASURED]), "must come before"),
    "prose inside the fence": (fence(body=CLEAN_BODY + ["Nothing designed yet."]), "unexpected line in the status fence"),
    "area value is a placeholder": (fence(body=[AREA + " TBD", STAGE + " spec"]), "'not yet measured' or a number with units"),
    "area value has no units": (fence(body=[AREA + " 1.059", STAGE + " spec"]), "'not yet measured' or a number with units"),
    "area value is a bound, not a measurement": (
        fence(body=[AREA + " <= 0.18 mm²", STAGE + " spec"]),
        "'not yet measured' or a number with units",
    ),
    "area value is a TBD with a number": (fence(body=[AREA + " 1 TBD", STAGE + " spec"]), "'not yet measured' or a number with units"),
    "area value is two numbers": (fence(body=[AREA + " 123 456", STAGE + " spec"]), "'not yet measured' or a number with units"),
    "area value has time units": (fence(body=[AREA + " 12 ns", STAGE + " spec"]), "'not yet measured' or a number with units"),
    "stage token off the ladder": (fence(body=[AREA + " " + UNMEASURED, STAGE + " layout-clean"]), "design stage must be exactly one of"),
    "stage is two tokens": (
        fence(body=[AREA + " " + UNMEASURED, STAGE + " spec schematic-sim"]),
        "design stage must be exactly one of",
    ),
    "stage token capitalized": (fence(body=[AREA + " " + UNMEASURED, STAGE + " Spec"]), "design stage must be exactly one of"),
    "stage value empty": (fence(body=[AREA + " " + UNMEASURED, STAGE]), "design stage must be exactly one of"),
}


class StatusFenceTests(unittest.TestCase):
    def test_committed_readme_passes(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(hygiene.check_status_fence(readme), [])

    def test_clean_fixture_passes(self):
        self.assertEqual(hygiene.check_status_fence(fence()), [])

    def test_ladder_matches_the_readme(self):
        match = LADDER_LINE.search((REPO_ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIsNotNone(match)
        self.assertEqual(tuple(match.group(1).split(" | ")), hygiene.DESIGN_STAGES)

    def test_every_rung_and_a_measured_area_pass(self):
        for stage in hygiene.DESIGN_STAGES:
            with self.subTest(stage):
                self.assertEqual(hygiene.check_status_fence(fence(body=[AREA + " 1.059 mm²", STAGE + " " + stage])), [])
        for area in ("1.059 mm²", "0.18 mm²", "12 µm²", "12 μm²", "3 um2", "1.5 mm^2"):
            with self.subTest(area):
                self.assertEqual(hygiene.check_status_fence(fence(body=[AREA + " " + area, STAGE + " spec"])), [])

    def test_invalid_design_stage_token_is_reported_with_its_line(self):
        problems = hygiene.check_status_fence(fence(body=[AREA + " " + UNMEASURED, STAGE + " layout-clean"]))
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("README.md:5: design stage must be exactly one of"), problems)
        self.assertIn("'layout-clean'", problems[0])

    def test_each_planted_fence_defect_fails_independently(self):
        for name, (text, expected) in FENCE_DEFECTS.items():
            with self.subTest(name):
                problems = hygiene.check_status_fence(text)
                self.assertTrue(problems, "a planted defect passed")
                self.assertIn(expected, "\n".join(problems))


class RepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = pathlib.Path(self._tmp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)

    def track(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        subprocess.run(["git", "add", "-A"], cwd=self.root, check=True, capture_output=True)
        return rel

    def tracked(self):
        return hygiene.tracked_files(self.root)

    def clean_repo(self):
        self.track("README.md", fence())
        self.track("LICENSE", "Apache License 2.0\n")
        self.track("layout/toolchain.json", "{}\n")

    def run_main(self, *args):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = hygiene.main(list(args))
        return code, stdout.getvalue()


class PlaceholderTests(RepoCase):
    def test_planted_fill_marker_is_reported(self):
        rel = self.track("design/plan.md", "# Plan\n\n" + MARKER + " bitcell sizing\n")
        problems = hygiene.check_fill_markers(self.root, self.tracked())
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith(f"{rel}:3: unfilled placeholder marker"), problems)

    def test_marker_in_a_tracked_binary_file_is_reported(self):
        self.track("layout/blob.bin", b"\x00\x01" + MARKER.encode("ascii") + b"\xff")
        problems = hygiene.check_fill_markers(self.root, self.tracked())
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("layout/blob.bin:1:"), problems)

    def test_untracked_file_with_marker_is_not_reported(self):
        (self.root / "notes.md").write_text(MARKER + " todo\n")
        self.assertEqual(hygiene.check_fill_markers(self.root, self.tracked()), [])

    def test_clean_tree_passes(self):
        self.track("README.md", fence())
        self.assertEqual(hygiene.check_fill_markers(self.root, self.tracked()), [])

    def test_committed_tree_has_no_markers(self):
        self.assertEqual(hygiene.check_fill_markers(REPO_ROOT, hygiene.tracked_files(REPO_ROOT)), [])


class JsonTests(RepoCase):
    def test_valid_documents_pass(self):
        self.track("layout/toolchain.json", '{"klt_required_commands": ["drc"]}')
        self.track("signoff/block-manifest.json", '{"kind": "analog"}')
        self.track("flow/pex.json", "{}")
        self.assertEqual(hygiene.check_json(self.root, self.tracked()), [])

    def test_invalid_json_is_reported(self):
        self.track("layout/toolchain.json", "{}")
        self.track("signoff/broken.json", '{"evidence": }')
        problems = hygiene.check_json(self.root, self.tracked())
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("signoff/broken.json: invalid JSON"), problems)

    def test_non_standard_number_constants_are_rejected(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            for rel in ("layout/toolchain.json", "signoff/a.json", "flow/b.json"):
                with self.subTest(constant=constant, rel=rel):
                    self.track("layout/toolchain.json", "{}")
                    self.track(rel, '{"value": %s}' % constant)
                    problems = hygiene.check_json(self.root, self.tracked())
                    self.assertEqual(len(problems), 1, problems)
                    self.assertIn(f"{rel}: invalid JSON", problems[0])
                    self.assertIn(constant, problems[0])
                    self.track(rel, "{}")

    def test_missing_toolchain_pin_is_reported(self):
        self.assertEqual(hygiene.check_json(self.root, self.tracked()), ["layout/toolchain.json: required JSON document is not tracked"])

    def test_absent_optional_documents_pass(self):
        self.track("layout/toolchain.json", "{}")
        self.assertEqual(hygiene.check_json(self.root, self.tracked()), [])

    def test_committed_documents_parse(self):
        self.assertEqual(hygiene.check_json(REPO_ROOT, hygiene.tracked_files(REPO_ROOT)), [])


class PythonSyntaxTests(RepoCase):
    def test_broken_module_is_reported_with_its_line(self):
        self.track("sim/broken.py", "def f(:\n")
        problems = hygiene.check_python_syntax(self.root, self.tracked())
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("sim/broken.py:1: python syntax error:"), problems)

    def test_vendored_python_is_excluded(self):
        self.track(".claude/skills/broken.py", "def f(:\n")
        self.track(".loom/broken.py", "def g(:\n")
        self.assertEqual(hygiene.check_python_syntax(self.root, self.tracked()), [])

    def test_optional_roots_may_be_absent(self):
        self.assertEqual(hygiene.check_python_syntax(self.root, self.tracked()), [])


class UnitTestDiscoveryTests(RepoCase):
    def test_failing_test_is_reported(self):
        self.track("tests/test_bad.py", "import unittest\n\nclass T(unittest.TestCase):\n    def test_fails(self):\n        self.fail('planted')\n")
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("tests/: unit tests failed"), problems)
        self.assertIn("test_fails", problems[0])
        self.assertEqual(notes, [])

    def test_passing_test_passes(self):
        self.track("tests/test_ok.py", "import unittest\n\nclass T(unittest.TestCase):\n    def test_passes(self):\n        self.assertTrue(True)\n")
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith("tests: Ran 1 test"), notes)

    def test_absent_roots_pass(self):
        self.assertEqual(hygiene.check_unit_tests(self.root), ([], []))

    def test_present_root_without_test_modules_passes(self):
        self.track("views/README.md", "# views\n")
        self.track("sim/harness/testbench.py", "def load():\n    return {}\n")
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual((problems, notes), ([], []))

    def test_test_module_with_no_tests_is_not_a_failure(self):
        self.track("tests/test_empty.py", "HELPER = 1\n")
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(notes, ["tests: no tests ran"])

    def test_test_in_a_nested_package_is_found(self):
        self.track("sim/harness/__init__.py", "")
        self.track("sim/harness/test_nested.py", "import unittest\n\nclass T(unittest.TestCase):\n    def test_passes(self):\n        self.assertTrue(True)\n")
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertTrue(notes[0].startswith("sim: Ran 1 test"), notes)

    def test_package_below_an_ordinary_directory_runs_once(self):
        self.track(
            "verification/checks/test_smoke.py",
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_smoke(self):\n        self.assertTrue(True)\n",
        )
        self.track("verification/checks/cells/__init__.py", "VALUE = 3\n")
        self.track(
            "verification/checks/cells/test_cell.py",
            "import unittest\nfrom . import VALUE\n\nclass T(unittest.TestCase):\n"
            "    def test_cell(self):\n        self.assertEqual(VALUE, 3)\n",
        )
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith("verification/checks: Ran 2 tests"), notes)

    def test_package_at_a_source_root_keeps_its_import_name(self):
        self.track("views/__init__.py", "VALUE = 3\n")
        self.track(
            "views/test_cell.py",
            "import unittest\nfrom . import VALUE\n\nclass T(unittest.TestCase):\n"
            "    def test_cell(self):\n        self.assertEqual(VALUE, 3)\n",
        )
        self.track("views/cells/__init__.py", "")
        self.track(
            "views/cells/test_cell.py",
            "import unittest\nfrom .. import VALUE\n\nclass T(unittest.TestCase):\n"
            "    def test_cell(self):\n        self.assertEqual(VALUE, 3)\n",
        )
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith("views: Ran 2 tests"), notes)

    def test_failing_test_in_a_directory_without_package_marker_is_reported(self):
        passing = "import unittest\n\nclass T(unittest.TestCase):\n    def test_passes(self):\n        self.assertTrue(True)\n"
        self.track("verification/test_ok.py", passing)
        self.track(
            "verification/tests/test_bad.py",
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_fails(self):\n        self.fail('planted')\n",
        )
        problems, _ = hygiene.check_unit_tests(self.root)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("verification/tests/: unit tests failed"), problems)

    def test_passing_test_in_a_directory_without_package_marker_runs(self):
        self.track(
            "verification/tests/test_ok.py",
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_passes(self):\n        self.assertTrue(True)\n",
        )
        problems, notes = hygiene.check_unit_tests(self.root)
        self.assertEqual(problems, [])
        self.assertIn("verification/tests: Ran 1 test", "\n".join(notes))


class MainTests(RepoCase):
    def test_clean_fixture_passes(self):
        self.clean_repo()
        code, out = self.run_main("--repo-root", str(self.root))
        self.assertEqual(code, 0, out)
        self.assertNotIn("FAIL", out)
        self.assertEqual(out.count("ok   "), 5)

    def test_planted_marker_fails_the_gate(self):
        self.clean_repo()
        rel = self.track("design/plan.md", MARKER + " bitcell sizing\n")
        code, out = self.run_main("--repo-root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("FAIL placeholders", out)
        self.assertIn(f"{rel}:1:", out)

    def test_invalid_design_stage_token_fails_the_gate(self):
        self.clean_repo()
        self.track("README.md", fence(body=[AREA + " " + UNMEASURED, STAGE + " layout-clean"]))
        code, out = self.run_main("--repo-root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("FAIL status fence", out)
        self.assertIn("design stage must be exactly one of", out)

    def test_broken_json_fails_the_gate(self):
        self.clean_repo()
        self.track("signoff/broken.json", "{")
        code, out = self.run_main("--repo-root", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("signoff/broken.json: invalid JSON", out)

    def test_directory_without_git_fails_the_gate(self):
        with tempfile.TemporaryDirectory() as plain:
            code, out = self.run_main("--repo-root", plain)
        self.assertEqual(code, 1)
        self.assertIn("FAIL git ls-files failed", out)


if __name__ == "__main__":
    unittest.main()
