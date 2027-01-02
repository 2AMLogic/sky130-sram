#!/usr/bin/env python3
"""Run the standby-leakage bench on the batch fleet (issue #49).

From the repository root:

    python3 sim/standby/testbench/run.py --record
    python3 sim/standby/testbench/run.py --backend local --points tt_25c_1.80v

The first form runs the 45-point grid plus the typical-point gmin checks and
appends an evidence record; the second solves one point here and writes
nothing under records/ or corners/. Exit status: 1 if a point is void, the
gmin check or a planted fault does not behave, or the typical total fails the
limit; 2 if a deck did not run (nothing is recorded); 3 on toolchain or netlist
drift. See ../README.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
SIM = EXPERIMENT.parent
ROOT = SIM.parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(HERE))

import bench  # noqa: E402
from bench import TYPICAL_ID  # noqa: E402
from harness import corners, pdk, runner, toolchain  # noqa: E402

NGSPICE_INIT = ["set ngbehavior=hsa", "set ng_nomodcheck"]
UNIT_TIMEOUT_S = 600
CHECKS = {f"{TYPICAL_ID}_gmin_low": bench.GMIN_CHECK,
          f"{TYPICAL_ID}_gmin_default": bench.GMIN_DEFAULT}
DECODER_CHECK_ID = f"{TYPICAL_ID}_decoder_whole"
RELAXED = "_relaxed"
NETLIST_CHECKS = [
    ("design/row_decoder/row_decoder.sch",
     "design/row_decoder/row_decoder.spice",
     ["--block", "--relative-paths", "--symbol-path", "design"]),
]


def grid(config: dict):
    axes = corners.pvt_axes(config)
    vdds = corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance)
    return corners.build_grid(
        corners.resolve_corners([c.name for c in corners.SKY130_CORNERS]),
        list(axes.temperatures_c), vdds)


def require_committed_grid(points) -> None:
    """A record covers the committed PVT axes: a machine-local override in
    ``sim/pdk.local.json`` must not shrink or move what is recorded."""
    required = {p.corner_id
                for p in grid(pdk.read_config(SIM / pdk.CONFIG_FILENAME))}
    ran = {p.corner_id for p in points}
    if ran != required:
        raise SystemExit(
            f"--record needs the {len(required)} points of sim/pdk.json; "
            f"{len(required - ran)} are missing and {len(ran - required)} are "
            "not in it (check sim/pdk.local.json)")


def check_netlists(pdk_info) -> bool:
    with tempfile.TemporaryDirectory(prefix="standby-xschem-") as profile:
        env = {**os.environ, "HOME": profile, "PDK_ROOT": str(pdk_info.path.parent)}
        for schematic, netlist, extra in NETLIST_CHECKS:
            cmd = ["klt", "netlist", schematic, "-o", netlist, "--check",
                   "--pdk", pdk_info.variant, "--rcfile", "design/xschemrc", *extra]
            if subprocess.run(cmd, cwd=ROOT, env=env,
                              stdout=subprocess.DEVNULL).returncode:
                print(f"{netlist} does not match its schematic", file=sys.stderr)
                return False
    return True


def compose(points, pdk_info, build: Path, checks: bool) -> list[dict]:
    lib_rel = Path(pdk_info.model_lib).relative_to(Path(pdk_info.path))
    lib_ref = f"$PDK_ROOT/{pdk_info.variant}/{lib_rel.as_posix()}"
    build.mkdir(parents=True, exist_ok=True)
    for name, source in bench.NETLISTS.items():
        bad = bench.junction_problems(source.read_text())
        if bad:
            raise SystemExit(f"{source}: no junction area/perimeter on {bad[:5]}")
        shutil.copyfile(source, build / name)
    units = []
    for p in points:
        variants = [(p.corner_id, bench.GMIN_GRID, p.corner_id == TYPICAL_ID)]
        if checks and p.corner_id == TYPICAL_ID:
            variants += [(name, gmin, False) for name, gmin in CHECKS.items()]
        if checks and p.corner_id == TYPICAL_ID:
            variants.append((DECODER_CHECK_ID, bench.GMIN_DEFAULT, False))
        if p.corner_id != TYPICAL_ID:
            variants.append((p.corner_id + RELAXED, bench.GMIN_GRID, False))
        for deck_id, gmin, faults in variants:
            whole = deck_id == DECODER_CHECK_ID
            members = bench.decoder_check_units() if whole else None
            deck = build / f"{deck_id}.spice"
            deck.write_text(bench.compose_deck(
                deck_id, p.corner.sections, lib_ref, p.vdd, p.temp_c, gmin,
                faults, members, bench.WHOLE_DECODER_TOLERANCES if whole
                else bench.RELAXED_TOLERANCES if deck_id.endswith(RELAXED)
                else bench.TOLERANCES))
            units.append({"id": deck_id, "deck": deck.name, "point": p,
                          "gmin": gmin, "faults": faults, "whole": whole})
    return units


def submit(units, pdk_info, build: Path, out: Path, backend: str) -> dict:
    request = {
        "backend": backend,
        "models": {"pdk": pdk_info.variant},
        "decks": [{"id": u["id"], "deck": u["deck"],
                   "inputs": list(bench.NETLISTS),
                   "timeout_s": UNIT_TIMEOUT_S} for u in units],
        "options": {"ngspice_init": NGSPICE_INIT, "max_workers": 8},
    }
    if backend == "batch":
        request["batch"] = {"capacity_wait_s": 600, "max_units_per_job": 96,
                            "job_timeout_s": 3000}
    req = build / "request.json"
    req.write_text(json.dumps(request, indent=2) + "\n")
    cmd = ["klt", "sim", str(req), "--backend", backend,
           "-o", str(out), "--report-out", str(out / "report.json"),
           "--format", "json"]
    if backend == "batch":
        cmd += ["--wait-for-capacity", "600"]
    print("+", " ".join(cmd), flush=True)
    env = {**os.environ, "PDK_ROOT": str(pdk_info.path.parent)}
    proc = subprocess.run(cmd, env=env, stdout=subprocess.DEVNULL)
    report_path = out / "report.json"
    if not report_path.exists():
        raise SystemExit(f"klt sim exited {proc.returncode} without a report")
    return json.loads(report_path.read_text())


def worker_blocks(report: dict) -> list[dict]:
    remote = report.get("environment", {}).get("remote", {})
    return remote.get("shards") or remote.get("fleet") or [remote]


def worker_stamps(report: dict) -> set[str]:
    """PDK stamps are image-scoped on the fleet. Split jobs copy the stamp
    onto the shard, single jobs report it in the worker environment."""
    return {(b.get("worker_pdk")
             or (b.get("worker_environment") or {}).get("pdk")
             or {}).get("stamp_text") for b in worker_blocks(report)}


def worker_ngspice_problem(report: dict, minimum: int | None) -> str | None:
    """Check every deck. The top-level engine_version can describe just the
    first unit in a merged report, and the client can run a different build."""
    env = report.get("environment", {})
    if report.get("backend") != "batch" or env.get("engine_host") != "worker":
        return "missing batch worker provenance for ngspice"

    versions = [(unit["id"], f"ngspice-{unit.get('engine_version', '')}")
                for unit in report["units"]]
    if env.get("engine_version") is not None:
        versions.append(("batch report", f"ngspice-{env['engine_version']}"))
    for block in worker_blocks(report):
        job = block.get("remote") or block
        worker = job.get("worker_environment") or {}
        simulator = worker.get("simulator") or {}
        if banner := simulator.get("version_banner"):
            versions.append((job.get("job_id", "batch worker"), banner))

    for source, version in versions:
        major = toolchain.parse_ngspice_major(str(version))
        if major is None:
            return f"{source}: worker ngspice version is missing or unrecognizable"
        if minimum is not None and major < minimum:
            return (f"{source}: worker ngspice {major} is below the minimum "
                    f"{minimum} in sim/toolchain.json")
    return None


def unit_status(unit: dict) -> str:
    """The unit's simulator status. An error that is only the image-scoped PDK
    stamp refusing comparison is not a simulator error: the stamp itself is
    checked against the pin by :func:`worker_stamps`."""
    if unit.get("timed_out"):
        return "error (timed out)"
    codes = {d.get("code") for d in unit.get("diagnostics", [])
             if d.get("severity") == "error"}
    if codes == {"pdk_stamp_not_comparable"} and unit.get("exit_code") == 0:
        return "pass"
    return unit.get("status", "missing")


def collected(units: list[dict], fresh: Path, build: Path):
    """The units a finished run submitted, provided its decks and netlists are
    byte for byte what this tree composes. Only the relaxed fallback solves may
    be absent from it."""
    report = json.loads((build / "out" / "report.json").read_text())
    ran = {r["id"] for r in report.get("units", [])}
    require_complete(units, ran)
    units = [u for u in units if u["id"] in ran]
    if {u["id"] for u in units} != ran:
        raise SystemExit("the run holds decks this tree does not compose")
    for name in [u["deck"] for u in units] + list(bench.NETLISTS):
        if (fresh / name).read_bytes() != (build / name).read_bytes():
            raise SystemExit(f"{name}: the run used different bytes")
    return units, report


def require_complete(units: list[dict], ran: set[str]) -> None:
    """Every primary corner and check needs a job result. One that ran and did
    not converge is void; one that is absent is not evidence of anything."""
    absent = [u["id"] for u in units
              if u["id"] not in ran and not u["id"].endswith(RELAXED)]
    if absent:
        raise SystemExit(f"the run has no result for {len(absent)} required "
                         f"decks: {', '.join(absent)}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def include_hashes(result: dict, out: Path, uid: str) -> dict | None:
    """The netlist hashes the job reported. Some klt versions (seen with
    0.9.2.dev111) leave them out of a local report and keep them only in the
    unit's own ``unit.json`` under ``key.includes``."""
    if result.get("include_sha256") is not None:
        return result["include_sha256"]
    record = out / uid / "unit.json"
    if not record.is_file():
        return None
    return json.loads(record.read_text()).get("key", {}).get("includes")


def binding_problems(units, report: dict, build: Path, out: Path) -> list[str]:
    """Ways a result is not tied to the deck it is about to be graded as: the
    report's input hashes against the local files, and each log's circuit
    title (and hash, where the report has one) against its deck id."""
    reported: dict[str, list[dict]] = {}
    for r in report.get("units", []):
        reported.setdefault(r["id"], []).append(r)
    netlists = {name: sha256(build / name) for name in bench.NETLISTS}
    problems = []
    for u in units:
        uid = u["id"]
        entries = reported.get(uid, [])
        if len(entries) != 1:
            problems.append(f"{uid}: {len(entries)} results in the report")
            continue
        r = entries[0]
        if r.get("deck_sha256") != sha256(build / u["deck"]):
            problems.append(f"{uid}: reported deck hash differs")
        if include_hashes(r, out, uid) != netlists:
            problems.append(f"{uid}: reported include hashes differ")
        for stream in ("stdout", "stderr"):
            want = r.get(f"{stream}_sha256")
            path = out / uid / f"{stream}.bin"
            if want and (not path.exists()
                         or sha256(path) != want.removeprefix("sha256:")):
                problems.append(f"{uid}: {stream} hash differs")
        titles = [line.strip() for line in log_text(out, uid).splitlines()
                  if line.startswith("Circuit:")]
        want = f"Circuit: * standby leakage bench {uid} -- generated by bench.py"
        if titles != [want]:
            problems.append(f"{uid}: log is not this deck's ({titles[:2]})")
    return problems


def log_text(out: Path, deck_id: str) -> str:
    return "".join(
        (out / deck_id / name).read_text(errors="replace")
        for name in ("stdout.bin", "stderr.bin")
        if (out / deck_id / name).exists())


def grade(units, logs: dict[str, str], results: dict[str, dict]) -> dict:
    """Grade each bound deck using its log and simulator result."""
    points = {}
    unconverged = set()
    for u in units:
        uid = u["id"]
        p = u["point"]
        members = bench.decoder_check_units() if u.get("whole") else None
        log = logs.get(uid, "")
        status = unit_status(results.get(uid, {}))
        result, problems = bench.measure(
            bench.parse_log(log), p.vdd, u["faults"], members)
        if status != "pass":
            problems.insert(0, f"simulator unit status {status}")
        elif bench.op_finished(log) and "Note: Transient op started" in log:
            # ngspice resorted to source ramping. An incomplete log alone
            # cannot establish why the DC result is missing.
            problems = ["DC operating point did not converge (transient op)"]
            unconverged.add(uid)
        entry = {"corner": p.corner.name, "temp_c": p.temp_c, "vdd": p.vdd,
                 "gmin": u["gmin"], "units": result, "problems": problems}
        if not problems and members:
            entry["decoder_check"] = bench.compare_decoder(result)
        elif not problems:
            entry |= bench.totals(result)
            if u["faults"]:
                entry["faults"] = bench.fault_totals(result)
        points[uid] = entry

    # fold each relaxed solve into its point
    differences = []
    for pid in [k for k in points if k.endswith(RELAXED)]:
        relaxed = points.pop(pid)
        primary_id = pid.removesuffix(RELAXED)
        first = points[primary_id]
        if "total_a" in first and "total_a" in relaxed:
            differences.append(
                abs(relaxed["total_a"] - first["total_a"]) / first["total_a"])
        if "total_a" in first:
            first["solver"] = "tight"
        elif "total_a" in relaxed and primary_id in unconverged:
            points[primary_id] = relaxed | {"solver": "relaxed"}

    summary = {"void": sorted(k for k, v in points.items() if v["problems"]),
               "missing_blocks": bench.MISSING, "limit_a": bench.LIMIT_A,
               "stretch_a": bench.STRETCH_A,
               "relaxed_points": sorted(k for k, v in points.items()
                                        if v.get("solver") == "relaxed"),
               "relaxed_compared": len(differences),
               "relaxed_max_difference": max(differences, default=None)}
    failures = [f"void: {k}" for k in summary["void"]]
    typical = points.get(TYPICAL_ID, {})
    if "total_a" in typical:
        summary["typical_total_a"] = typical["total_a"]
        summary["typical_worst_state_a"] = typical["worst_state_a"]
        summary["verdict"] = bench.verdict(typical["total_a"])
        summary["stretch_verdict"] = bench.verdict(typical["total_a"],
                                                   bench.STRETCH_A)
        if summary["verdict"] == "FAIL":
            failures.append("typical total is above the limit")
        low = points.get(f"{TYPICAL_ID}_gmin_low", {})
        if "total_a" in low:
            change = abs(low["total_a"] - typical["total_a"]) / typical["total_a"]
            summary["gmin_change"] = change
            if change > bench.GMIN_SMALL:
                failures.append(f"gmin changes the total by {change:.2%}")
        for name, total in typical.get("faults", {}).items():
            # a planted fault must take a passing total over the limit
            if bench.verdict(total) != "FAIL":
                failures.append(f"planted fault '{name}' does not fail")
    check = points.get(DECODER_CHECK_ID, {}).get("decoder_check")
    if check:
        summary["decoder_check"] = check
        if check["difference"] > bench.DECODER_AGREE:
            failures.append("row-decoder gate sum disagrees with the whole")
    summary["failures"] = failures
    return {"points": points, "summary": summary}


def show(graded: dict) -> None:
    for pid, p in graded["points"].items():
        if p["problems"]:
            print(f"{pid}: VOID {p['problems'][:4]}")
        elif "total_a" in p:
            print(f"{pid}: total {p['total_a'] * 1e6:.4f} uA, worst state "
                  f"{p['worst_state_a'] * 1e6:.4f} uA")
    print(json.dumps(graded["summary"], indent=1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backend", default="batch", choices=["batch", "local"])
    ap.add_argument("--points", help="comma-separated point ids (default: all 45)")
    ap.add_argument("--record", action="store_true", help="append evidence")
    ap.add_argument("--collect", type=Path, metavar="BUILD_DIR",
                    help="grade and record a finished batch run's scratch "
                         "directory instead of submitting a new one")
    args = ap.parse_args(argv)

    pdk_info = pdk.find_pdk(SIM)
    pins = toolchain.load_pins(SIM)
    drifts = toolchain.check(pdk_info.version, runner.ngspice_version(),
                             platform.python_version(), pins)
    if drifts:
        print(toolchain.format_drifts(drifts), file=sys.stderr)
        return 3
    if not check_netlists(pdk_info):
        return 3

    points = grid(pdk.load_config(SIM))
    if args.points:
        wanted = args.points.split(",")
        points = [p for p in points if p.corner_id in wanted]
        if len(points) != len(wanted):
            raise SystemExit(f"unknown point in {wanted}")
    if args.record:
        if args.backend != "batch":
            raise SystemExit("--record runs on batch only")
        require_committed_grid(points)
    if args.backend == "local" and len(points) != 1:
        raise SystemExit("--backend local takes one point (--points)")

    (EXPERIMENT / "_build").mkdir(exist_ok=True)
    build = Path(tempfile.mkdtemp(prefix="run-", dir=EXPERIMENT / "_build"))
    units = compose(points, pdk_info, build, checks=args.backend == "batch")
    print(f"scratch workspace: {build}", flush=True)
    if args.collect:
        units, report = collected(units, build, args.collect.resolve())
        build = args.collect.resolve()
        out = build / "out"
    else:
        out = build / "out"
        report = submit(units, pdk_info, build, out, args.backend)
    logs = {u["id"]: log_text(out, u["id"]) for u in units}
    unrun = [k for k, v in logs.items() if not v]
    if unrun:
        # a refused or lost batch job is not a simulation result
        print(f"{len(unrun)} of {len(units)} decks did not run: "
              f"{json.dumps(report.get('error'))}; see {out / 'report.json'}",
              file=sys.stderr)
        return 2
    unbound = binding_problems(units, report, build, out)
    if unbound:
        print(f"results do not match their decks: {unbound[:5]}",
              file=sys.stderr)
        return 2
    if args.backend == "batch":
        stamps = worker_stamps(report)
        if stamps != {f"open_pdks {pdk_info.version.split()[-1]}"}:
            print(f"worker PDK {stamps} is not {pdk_info.version}",
                  file=sys.stderr)
            return 3
        problem = worker_ngspice_problem(report, pins.get("ngspice_min_major"))
        if problem:
            print(problem, file=sys.stderr)
            return 3
    results = {r["id"]: r for r in report.get("units", [])}
    graded = grade(units, logs, results)
    show(graded)
    # void points away from the graded one are recorded as void
    graded_voids = [k for k in graded["summary"]["void"]
                    if k.startswith(TYPICAL_ID)]
    if args.record and graded_voids:
        print("not recording: the graded point or its checks are void",
              file=sys.stderr)
    elif args.record:
        import record
        record.write(graded, report, units, logs, build, pdk_info, stamps)
    return 1 if graded["summary"]["failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
