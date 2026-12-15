"""Repo hygiene gate: one command that keeps the committed tree clean.

    python3 scripts/check_repo_hygiene.py [--repo-root DIR]

Every check reports every problem it finds; the exit status is 1 when any
check found one and 0 otherwise. The checks:

- ``python syntax``: every tracked ``.py`` under the source roots compiles.
  The roots are ``sim``, ``verification``, ``views``, ``scripts`` and
  ``tests``; an absent root is skipped, so block-specific suites are
  discovered as they land and vendored directories are never entered.
- ``unit tests``: ``unittest`` discovery of ``test_*.py`` modules under each
  source root that holds any; a root with no test modules yet is skipped.
- ``json``: ``layout/toolchain.json`` (required), ``signoff/*.json`` and
  ``flow/*.json`` (when present) parse.
- ``placeholders``: no tracked file still carries an unfilled fill marker.
- ``status fence``: the fenced block under ``## Status`` in ``README.md``
  carries the exact area key with an honest value and exactly one
  design-stage token from the five-rung ladder.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PYTHON_ROOTS = ("sim", "verification", "views", "scripts", "tests")
REQUIRED_JSON = ("layout/toolchain.json",)
OPTIONAL_JSON_GLOBS = ("signoff/*.json", "flow/*.json")
README = "README.md"
STATUS_HEADING = "## Status"
AREA_KEY = "Area (measured, post-layout):"
AREA_UNMEASURED = "not yet measured"
STAGE_KEY = "Design stage:"
DESIGN_STAGES = (
    "spec",
    "schematic-sim",
    "layout-DRC-LVS-clean",
    "extracted-verified",
    "silicon",
)
FILL_MARKER = ("<" + "!-- FILL:").encode("ascii")

_MEASURED_AREA = re.compile(r"\d+(?:\.\d+)?\s+(?:[mnkuµμ]?m)(?:²|2|\^2)")
_HEADING = re.compile(r"#{1,6}\s")
_FENCE = "```"
_TEST_PATTERN = "test_*.py"
_NO_TESTS_RAN = 5
_RAN_TESTS = re.compile(r"^Ran \d+ tests? in .*$", re.MULTILINE)


def tracked_files(root: Path) -> list[str]:
    proc = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=False)
    if proc.returncode != 0:
        lines = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise RuntimeError(f"git ls-files failed in {root}: {lines[-1] if lines else proc.returncode}")
    return sorted(os.fsdecode(entry) for entry in proc.stdout.split(b"\0") if entry)


def _under(rel: str, roots: tuple[str, ...]) -> bool:
    return rel.split("/", 1)[0] in roots


def check_python_syntax(root: Path, tracked: list[str]) -> list[str]:
    problems: list[str] = []
    for rel in tracked:
        if not rel.endswith(".py") or not _under(rel, PYTHON_ROOTS):
            continue
        try:
            compile((root / rel).read_bytes(), rel, "exec", dont_inherit=True)
        except OSError:
            continue
        except SyntaxError as exc:
            problems.append(f"{rel}:{exc.lineno}: python syntax error: {exc.msg}")
        except ValueError as exc:
            problems.append(f"{rel}: python syntax error: {exc}")
    return problems


def _discovery_starts(root: Path, name: str) -> list[str]:
    """Directories to run ``unittest`` discovery from, relative to ``root``.

    Discovery from the source root only descends into packages, so a test
    directory without ``__init__.py`` is discovered on its own, as its own
    top-level directory.
    """
    start = root / name
    starts = [name]
    for path in sorted(start.rglob(_TEST_PATTERN)):
        directory = path.parent
        reachable = True
        while directory != start:
            if not (directory / "__init__.py").is_file():
                reachable = False
                break
            directory = directory.parent
        rel = path.parent.relative_to(root).as_posix()
        if not reachable and rel not in starts:
            starts.append(rel)
    return starts


def check_unit_tests(root: Path) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    notes: list[str] = []
    for name in PYTHON_ROOTS:
        start = root / name
        if not start.is_dir() or not any(start.rglob(_TEST_PATTERN)):
            continue
        for directory in _discovery_starts(root, name):
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", directory, "-t", directory, "-p", _TEST_PATTERN],
                cwd=root,
                capture_output=True,
                text=True,
            )
            output = (proc.stdout + proc.stderr).strip()
            if proc.returncode not in (0, _NO_TESTS_RAN):
                problems.append(f"{directory}/: unit tests failed (exit {proc.returncode}):\n{output}")
            elif proc.returncode == _NO_TESTS_RAN:
                if directory == name or not any((root / directory).glob(_TEST_PATTERN)):
                    notes.append(f"{directory}: no tests ran")
                else:
                    problems.append(f"{directory}/: test modules present but no tests ran:\n{output}")
            else:
                ran = _RAN_TESTS.search(output)
                notes.append(f"{directory}: {ran.group(0) if ran else 'ok'}")
    return problems, notes


def _reject_constant(token: str) -> None:
    raise ValueError(f"non-standard JSON number {token}")


def check_json(root: Path, tracked: list[str]) -> list[str]:
    tracked_set = set(tracked)
    problems = [f"{rel}: required JSON document is not tracked" for rel in REQUIRED_JSON if rel not in tracked_set]
    targets = [rel for rel in REQUIRED_JSON if rel in tracked_set]
    targets += [
        rel
        for rel in tracked
        if any(fnmatch.fnmatchcase(rel, pattern) for pattern in OPTIONAL_JSON_GLOBS)
    ]
    for rel in targets:
        try:
            json.loads((root / rel).read_bytes(), parse_constant=_reject_constant)
        except (OSError, ValueError) as exc:
            problems.append(f"{rel}: invalid JSON: {exc}")
    return problems


def check_fill_markers(root: Path, tracked: list[str]) -> list[str]:
    problems: list[str] = []
    for rel in tracked:
        try:
            data = (root / rel).read_bytes()
        except OSError:
            continue
        index = data.find(FILL_MARKER)
        if index >= 0:
            line = data.count(b"\n", 0, index) + 1
            problems.append(f"{rel}:{line}: unfilled placeholder marker {FILL_MARKER.decode('ascii')!r}")
    return problems


def check_status_fence(text: str, where: str = README) -> list[str]:
    lines = text.splitlines()
    heading = next((i for i, line in enumerate(lines) if line.strip() == STATUS_HEADING), None)
    if heading is None:
        return [f"{where}: no '{STATUS_HEADING}' heading"]
    opening = None
    for i in range(heading + 1, len(lines)):
        stripped = lines[i].strip()
        if _HEADING.match(stripped):
            break
        if stripped.startswith(_FENCE):
            opening = i
            break
    if opening is None:
        return [f"{where}:{heading + 1}: no fenced block under '{STATUS_HEADING}'"]
    closing = next((i for i in range(opening + 1, len(lines)) if lines[i].strip().startswith(_FENCE)), None)
    if closing is None:
        return [f"{where}:{opening + 1}: status fence is never closed"]
    problems: list[str] = []
    body = [(i + 1, lines[i]) for i in range(opening + 1, closing)]
    area = [(n, line[len(AREA_KEY):].strip()) for n, line in body if line.startswith(AREA_KEY)]
    stage = [(n, line[len(STAGE_KEY):].strip()) for n, line in body if line.startswith(STAGE_KEY)]
    if len(area) != 1:
        problems.append(
            f"{where}:{opening + 1}: expected exactly one '{AREA_KEY}' line in the status fence, found {len(area)}"
        )
    if len(stage) != 1:
        problems.append(
            f"{where}:{opening + 1}: expected exactly one '{STAGE_KEY}' line in the status fence, found {len(stage)}"
        )
    for n, line in body:
        if line.strip() and not line.startswith(AREA_KEY) and not line.startswith(STAGE_KEY):
            problems.append(f"{where}:{n}: unexpected line in the status fence: {line.strip()!r}")
    if len(area) == 1 and len(stage) == 1:
        (area_line, area_value), (stage_line, stage_value) = area[0], stage[0]
        if area_line > stage_line:
            problems.append(f"{where}:{stage_line}: '{AREA_KEY}' must come before '{STAGE_KEY}'")
        if area_value != AREA_UNMEASURED and not _MEASURED_AREA.fullmatch(area_value):
            problems.append(
                f"{where}:{area_line}: area must be '{AREA_UNMEASURED}' or a number with units "
                f"(e.g. 1.059 mm²), got {area_value!r}"
            )
        if stage_value not in DESIGN_STAGES:
            problems.append(
                f"{where}:{stage_line}: design stage must be exactly one of "
                f"{' | '.join(DESIGN_STAGES)}, got {stage_value!r}"
            )
    return problems


def run_checks(root: Path) -> list[tuple[str, list[str], list[str]]]:
    tracked = tracked_files(root)
    try:
        fence_problems = check_status_fence((root / README).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        fence_problems = [f"{README}: cannot read: {exc}"]
    test_problems, test_notes = check_unit_tests(root)
    return [
        ("python syntax", check_python_syntax(root, tracked), []),
        ("json", check_json(root, tracked), []),
        ("placeholders", check_fill_markers(root, tracked), []),
        ("status fence", fence_problems, []),
        ("unit tests", test_problems, test_notes),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="repository to check (default: the repository this script lives in)",
    )
    args = parser.parse_args(argv)
    try:
        results = run_checks(args.repo_root.resolve())
    except RuntimeError as exc:
        print(f"FAIL {exc}")
        return 1
    failed = False
    for name, problems, notes in results:
        for note in notes:
            print(f"     {note}")
        if problems:
            failed = True
            print(f"FAIL {name}")
            for problem in problems:
                print(f"  {problem}")
        else:
            print(f"ok   {name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
