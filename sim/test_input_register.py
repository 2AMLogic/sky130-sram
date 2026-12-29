"""Grader tests for the input-register bench (no PDK or simulator needed)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "input-register" / "testbench"))

import bench  # noqa: E402


def log(control_fail_ok=0, mono_pass_ok=1, skip=()):
    lines = ["REF rise 4.0E-10 2.0E-10", "REF fall 4.1E-10 2.0E-10"]
    for c in bench.CONSTRAINTS:
        for d, hi in (("rise", 20), ("fall", 25)):
            key = f"{c} {d}"
            if key in skip:
                lines.append(f"OPEN {key} unbracketed oklo 1 okhi 1")
                continue
            lines += [
                f"TRIAL {c} {d} control_fail {hi - 1} {control_fail_ok} -1",
                f"TRIAL {c} {d} control_pass {hi} 1 4.2E-10",
                f"TRIAL {c} {d} mono_pass {hi + 3} {mono_pass_ok} 4.2E-10",
                f"BRACKET {key} {hi - 1} {hi}"]
    lines.append("DONE")
    return "\n".join(lines)


def grade(**kwargs):
    return bench.grade_point(bench.parse_log(log(**kwargs)))


class GradePoint(unittest.TestCase):
    def test_clean_log_reports_worse_direction(self):
        g = grade()
        self.assertEqual(g["problems"], [])
        self.assertEqual(g["worst"]["setup"], {"pass_ns": 0.25, "direction": "fall"})
        self.assertEqual(g["values"]["hold rise"], {"fail_ns": 0.19, "pass_ns": 0.2})

    def test_progress_meter_prefix_is_ignored(self):
        text = log().replace("\n", "\n Reference value :  1.5e-09")
        self.assertEqual(bench.grade_point(bench.parse_log(text))["problems"], [])

    def test_accepted_failing_step_is_open(self):
        g = grade(control_fail_ok=1)
        self.assertFalse(any(g["control"].values()))
        self.assertIn("setup rise: negative control did not hold", g["problems"])

    def test_non_monotonic_search_is_open(self):
        self.assertTrue(any("non-monotonic" in p for p in grade(mono_pass_ok=0)["problems"]))

    def test_unbracketed_stays_visible(self):
        g = grade(skip=("hold fall",))
        self.assertIn("hold fall: no bracket", g["problems"])
        self.assertNotIn("hold", g["worst"])

    def test_missing_output_is_open(self):
        g = bench.grade_point(bench.parse_log(""))
        self.assertIn("deck did not reach DONE", g["problems"])


if __name__ == "__main__":
    unittest.main()
