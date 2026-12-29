#!/usr/bin/env python3
"""Run the input-register characterization on the batch fleet (issue #34).

From the repository root:

    python3 sim/input-register/testbench/run.py run --record
    python3 sim/input-register/testbench/run.py run --points tt_25c_1.80v

The first form runs all 45 PVT points and appends an evidence record; the
second prints brackets and the negative-control verdict and writes nothing
under records/ or corners/. See ../README.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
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
from harness import corners, pdk, runner, toolchain  # noqa: E402

NETLIST = ROOT / "design" / "netlist" / "input_path.spice"
NGSPICE_INIT = ["set ngbehavior=hsa", "set ng_nomodcheck"]
UNIT_TIMEOUT_S = 1500


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grid(config: dict):
    axes = corners.pvt_axes(config)
    lo, hi = axes.supply_tolerance
    vdds = corners.supply_points(axes.nominal_supply_v, (lo, hi))
    names = [c.name for c in corners.SKY130_CORNERS]
    return corners.build_grid(corners.resolve_corners(names),
                              list(axes.temperatures_c), vdds)


def compose(points, pdk_info, build: Path, explicit: bool) -> list[dict]:
    lib_rel = Path(pdk_info.model_lib).relative_to(Path(pdk_info.path))
    lib_ref = f"$PDK_ROOT/{pdk_info.variant}/{lib_rel.as_posix()}"
    build.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(NETLIST, build / NETLIST.name)
    units = []
    for p in points:
        variants = [(p.corner_id, False)]
        if explicit:
            variants.append((p.corner_id + "_explicit", True))
        for unit_id, expl in variants:
            deck = build / f"{unit_id}.spice"
            deck.write_text(bench.compose_deck(
                unit_id, p.corner.sections, lib_ref, NETLIST.name,
                p.vdd, p.temp_c, replicas_explicit=expl))
            units.append({"id": unit_id, "deck": deck.name,
                          "timeout_s": UNIT_TIMEOUT_S, "point": p})
    return units


def submit(units, pdk_info, build: Path, out: Path, jobs_of: int) -> dict:
    request = {
        "backend": "batch",
        "models": {"pdk": pdk_info.variant},
        "decks": [{k: u[k] for k in ("id", "deck", "timeout_s")} for u in units],
        "options": {"ngspice_init": NGSPICE_INIT, "max_workers": 8},
        "batch": {"capacity_wait_s": 4200, "capacity_backoff_cap_s": 90, "max_units_per_job": jobs_of,
                  "job_timeout_s": 3600},
    }
    req = build / "request.json"
    req.write_text(json.dumps(request, indent=2) + "\n")
    cmd = ["klt", "sim", str(req), "--backend", "batch",
           "--wait-for-capacity", "4200", "--require-pdk-match",
           "-o", str(out), "--report-out", str(out / "report.json"),
           "--format", "json"]
    print("+", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL)
    report_path = out / "report.json"
    if not report_path.exists():
        raise SystemExit(f"klt sim exited {proc.returncode} without a report")
    return json.loads(report_path.read_text())


def collect(units, rep: dict, out: Path) -> dict:
    by_id = {u["id"]: u for u in rep.get("units", [])}
    points = {}
    for u in units:
        r = by_id.get(u["id"], {})
        log = out / u["id"] / "stdout.bin"
        text = log.read_text(errors="replace") if log.exists() else ""
        parsed = bench.parse_log(text)
        graded = bench.grade_point(parsed)
        if r.get("status") != "pass":
            graded["problems"].insert(
                0, f"simulator unit status {r.get('status', 'missing')}: "
                   f"{[d.get('message') for d in r.get('diagnostics', [])]}")
        points[u["id"]] = {
            "corner": u["point"].corner.name, "temp_c": u["point"].temp_c,
            "vdd": u["point"].vdd, "unit": r, "ref": parsed["ref"],
            "trials": parsed["trials"], **graded}
    return points


def show(points: dict) -> None:
    for pid, p in points.items():
        ref = " ".join(
            f"{d}:cq={r['clk_q_s'] * 1e9:.3f},clki={r['insertion_s'] * 1e9:.3f}"
            for d, r in p["ref"].items())
        cells = " ".join(
            f"{k.replace(' ', '_')}={v['fail_ns']:+.2f}/{v['pass_ns']:+.2f}"
            for k, v in p["values"].items())
        ctl = "ok" if p["control"] and all(p["control"].values()) else "NOT-OK"
        print(f"{pid}: {ref} | {cells} | negative-control={ctl} "
              f"| seconds={p['unit'].get('duration_s')}")
        for problem in p["problems"]:
            print(f"    OPEN: {problem}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["run"])
    ap.add_argument("--points", help="comma-separated point ids (default: all 45)")
    ap.add_argument("--explicit-load-check", action="store_true",
                    help="also run each point with 45 separate replica registers")
    ap.add_argument("--record", action="store_true", help="append evidence")
    ap.add_argument("--jobs-of", type=int, default=45, help="decks per batch job")
    args = ap.parse_args()

    config = pdk.load_config(SIM)
    pdk_info = pdk.find_pdk(SIM)
    drifts = toolchain.check(pdk_info.version, runner.ngspice_version(),
                             platform.python_version(), toolchain.load_pins(SIM))
    if drifts:
        print(toolchain.format_drifts(drifts), file=sys.stderr)
        return 3
    check = subprocess.run(
        ["klt", "netlist", "design/input_path.sch", "-o",
         str(NETLIST.relative_to(ROOT)), "--check", "--rcfile",
         "design/xschemrc", "--block", "--canonical-wrap", "--relative-paths"],
        cwd=ROOT)
    if check.returncode:
        print("committed netlist does not match the schematics", file=sys.stderr)
        return 3

    points = grid(config)
    full = len(points)
    if args.points:
        wanted = args.points.split(",")
        points = [p for p in points if p.corner_id in wanted]
        if len(points) != len(wanted):
            raise SystemExit(f"unknown point in {wanted}")
    if args.record and (len(points) != full or args.explicit_load_check):
        raise SystemExit("--record takes the full 45-point matrix only")

    (EXPERIMENT / "_build").mkdir(exist_ok=True)
    build = Path(tempfile.mkdtemp(prefix="run-", dir=EXPERIMENT / "_build"))
    units = compose(points, pdk_info, build, args.explicit_load_check)
    out = build / "out"
    print(f"scratch workspace: {build}", flush=True)
    rep = submit(units, pdk_info, build, out, args.jobs_of)
    results = collect(units, rep, out)
    show(results)
    open_points = [k for k, v in results.items() if v["problems"]]
    print(f"points: {len(results)}, with open results: {len(open_points)}")
    if args.record:
        import record
        record.write(results, rep, units, build, out, pdk_info)
    return 1 if open_points else 0


if __name__ == "__main__":
    raise SystemExit(main())
