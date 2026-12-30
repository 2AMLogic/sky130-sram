"""Build a fleet request or append a graded record from its collected artifacts."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import tarfile
import tempfile
from pathlib import Path

from sim.bitcell import bench, grade
from sim.harness import corners, pdk, report, runner, toolchain

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
ROOT = SIM.parent
NOMINAL = "tt_25c_1.80v"
SCOPE = "Candidate 6T cell, schematic-level deterministic PVT only"


def write_json(path, data):
    path.write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")


def cases(nominal=False):
    axes = corners.pvt_axes(pdk.read_config(SIM / "pdk.json"))
    grid = corners.build_grid(corners.resolve_corners(axes.process_corners), axes.temperatures_c,
                              corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance))
    for point in grid:
        if nominal and point.corner_id != NOMINAL:
            continue
        yield point, False, point.corner_id
        if point.corner_id == NOMINAL:
            yield point, True, point.corner_id+"-weak"


def prepare(work, nominal):
    models = pdk.find_pdk(SIM)
    drifts = toolchain.check(models.version, runner.ngspice_version(), platform.python_version(),
                             toolchain.load_pins(SIM))
    if drifts or models.variant != "sky130A":
        raise ValueError(f"needs the pinned sky130A installation: {drifts}")
    env = {**os.environ, "PDK_ROOT": str(models.path.parent)}
    with tempfile.TemporaryDirectory(dir=work) as profile:
        subprocess.run(["klt", "netlist", "design/bitcell/bitcell.sch", "--pdk", models.variant,
                        "--block", "--relative-paths", "--rcfile", "design/xschemrc",
                        "-o", "design/bitcell/bitcell.spice", "--check"], cwd=ROOT, check=True,
                       env={**env, "HOME": profile})
    decks = []
    for point, weak, prefix in cases(nominal):
        for kind in ("read", "write0", "write1"):
            name = f"{prefix}-{kind}"
            if kind == "read":
                deck = bench.read_deck(name, point, weak)
                artifact = "read.dat"
            else:
                deck = bench.write_deck(name, point, int(kind[-1]), weak)
                artifact = "write.dat"
            (work / (name+".spice")).write_text(deck)
            decks.append({"id": name, "deck": name+".spice", "outputs": [artifact, "ranges.dat"],
                          "timeout_s": 360})
    write_json(work / "request.json", {
        "models": {"pdk": models.variant}, "backend": "batch", "decks": decks,
        "options": {"ngspice_init": ["set ngbehavior=hsa", "set num_threads=1", "option klu"]},
        "batch": {"max_units_per_job": 9, "max_concurrent_jobs": 2},
    })
    inputs = [bench.CELL.with_suffix(".sch"), bench.CELL, bench.DECODER, Path(bench.__file__),
              Path(grade.__file__), Path(__file__), SIM / "pdk.json", SIM / "toolchain.json",
              SIM / "harness/sram_graders.py", SIM / "bitline/prepare.py", SIM / "bitline/results.py",
              *sorted(bench.BITLINE.glob("*.spice"))]
    write_json(work / "provenance.json", {
        "scope": SCOPE, "nominal_only": nominal, "pdk": models.version,
        "git": report.git_provenance(ROOT), "inputs_sha256": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
    })


def check_batch_pdk(remote, expected):
    jobs = remote.get("shards") or remote.get("fleet") or [remote]
    for job in jobs:
        worker = (job.get("remote") or job).get("worker_environment") or {}
        comparison = worker.get("pdk_stamp_comparison") or {}
        stamp = worker.get("pdk") or {}
        if comparison.get("status") != "match" or stamp.get("stamp_text") != expected:
            raise ValueError(f"{job.get('job_id', 'batch job')}: missing or mismatched worker PDK")


def collect(work):
    provenance = json.loads((work / "provenance.json").read_text())
    transport = json.loads((work / "transport.json").read_text())
    if "error" in transport:
        raise ValueError(transport["error"]["message"])
    if transport["backend"] == "batch":
        check_batch_pdk(transport["environment"]["remote"], provenance["pdk"])
    units = {u["id"]: u for u in transport["units"]}
    request = json.loads((work / "request.json").read_text())
    expected = {f"{prefix}-{kind}" for _, _, prefix in cases(provenance["nominal_only"])
                for kind in ("read", "write0", "write1")}
    if set(units) != expected or {d["id"] for d in request["decks"]} != expected:
        raise ValueError("incomplete or unexpected campaign")
    pins = toolchain.load_pins(SIM)
    for name, unit in units.items():
        major = toolchain.parse_ngspice_major(f"ngspice-{unit.get('engine_version')}")
        if major is None or major < pins["ngspice_min_major"]:
            raise ValueError(f"{name}: simulator version {unit['engine_version']} outside pin")
        if unit["status"] != "pass":
            raise ValueError(f"{name}: simulator status {unit['status']}")
        digest = hashlib.sha256((work / (name+".spice")).read_bytes()).hexdigest()
        if unit["deck_sha256"] != digest:
            raise ValueError(f"{name}: deck differs from the simulated source")
        for output in unit["outputs"]:
            data = (work / "out" / name / output).read_bytes()
            if hashlib.sha256(data).hexdigest() != unit["output_sha256"][output]:
                raise ValueError(f"{name}: measured samples differ from {output}")
    candidates = []
    for point, weak, prefix in cases(provenance["nominal_only"]):
        result = grade.grade_corner(work / "out", point, prefix)
        if weak:
            control = result
        else:
            candidates.append(result)
    return candidates, control, provenance, transport["backend"]


def render(candidates, control, backend):
    def mv(value):
        return "FAIL (null)" if value is None else f"{value*1000:.3f}"

    def current(value):
        return "unresolved" if value is None else f"{value*1e6:.3f}"

    def worst(key):
        return min(candidates, key=lambda r: float("-inf") if r[key] is None else r[key])

    def verdict(ok):
        return "pass" if ok else "FAIL"

    lines = [f"# {SCOPE}", "", f"{len(candidates)} candidate PVT point(s) on the {backend} backend. "
             "Read SNM > 0 V and write margin ≥ 50 mV are the deterministic checks. "
             "Read current is informational, with BL, BLB and WL at VDD. "
             "Mismatch yield, extracted loading and sizing ratification remain open.", ""]
    flagged = sum(any(r["model_range_violations_v"].values()) for r in candidates)
    lines += [f"Device voltages exceeded a published model range at {flagged} of "
              f"{len(candidates)} candidate points. See the per-fixture extrema in grades.json.", ""]
    for field, title, fmt, unit in [
            ("snm_v", "Limiting read SNM", mv, "mV"),
            ("write_margin_v", "Limiting write margin", mv, "mV"),
            ("read_current_a", "Minimum read current", current, "µA")]:
        row = worst(field)
        lines.append(f"- {title} at {row['corner_id']}, {fmt(row[field])} {unit}.")
    lines += ["", "| Corner | SNM (mV) | Read | Iread (µA) | Trip / driver / margin "
              "write 0 (mV) | Trip / driver / margin write 1 (mV) | Write |",
              "|---|---:|---|---:|---|---|---|"]
    for row in [*candidates, control]:
        name = row["corner_id"] + (" (weak control)" if row is control else "")
        cells = [" / ".join(mv(w[k]) for k in ("v_trip_v", "v_drv_v", "margin_v"))
                 for w in row["write"]]
        lines.append(f"| {name} | {mv(row['snm_v'])} | {verdict(row['read_pass'])} | "
                     f"{current(row['read_current_a'])} | {' | '.join(cells)} | "
                     f"{verdict(row['write_pass'])} |")
    return "\n".join(lines) + "\n"


def archive(work, provenance, summary):
    record_id, bundle = report.reserve_record_id(ROOT, HERE, git=provenance["git"])
    files = ["request.json", "provenance.json", "transport.json", "grades.json"]
    for unit in json.loads((work / "request.json").read_text())["decks"]:
        files.append(unit["deck"])
        unitdir = Path("out") / unit["id"]
        files.extend(unitdir / f for f in [*unit["outputs"], "stdout.bin", "stderr.bin"])
    with tarfile.open(bundle / "run.tar.xz", "x:xz") as tar:
        for name in files:
            tar.add(work / name, arcname=str(name), recursive=False)
    records = HERE / "records"
    records.mkdir(exist_ok=True)
    path = records / (record_id+".md")
    with path.open("x") as out:
        out.write(summary + f"\n[Decks, measured samples, tool report and grades]"
                  f"(../corners/{record_id}/run.tar.xz)\n")
    report.finalize_bundle(bundle)
    print(f"Recorded {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "build", "grade"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--nominal", action="store_true", help="build a nominal bring-up request")
    parser.add_argument("--record", action="store_true", help="append a nominal pilot or the complete fleet campaign")
    args = parser.parse_args()
    work = args.directory.resolve()
    if args.action in ("build", "run"):
        if args.action == "build" and args.record:
            parser.error("use --record with grade")
        work.mkdir(parents=True)
        prepare(work, args.nominal)
        if args.action == "build":
            return 0
        subprocess.run(["klt", "sim", "request.json", "--backend", "batch",
                        "--wait-for-capacity", "600", "--require-pdk-match", "-o", "out",
                        "--report-out", "transport.json"], cwd=work, check=True)
    elif args.nominal:
        parser.error("use --nominal with run or build")
    candidates, control, provenance, backend = collect(work)
    summary = render(candidates, control, backend)
    write_json(work / "grades.json", {"scope": SCOPE, "candidate": candidates, "weak": control})
    print(summary)
    if args.record:
        if not provenance["nominal_only"] and backend != "batch":
            raise ValueError("a full batch fleet run is required to record the matrix")
        archive(work, provenance, summary)
    passed = all(r["read_pass"] and r["write_pass"] and r["read_current_a"] is not None
                 for r in candidates)
    return 0 if passed and not control["write_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
