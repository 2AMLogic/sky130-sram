"""Simulate the self-timed control block over the PVT matrix through klt sim."""

import argparse
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile

EXPERIMENT = Path(__file__).resolve().parent
SIM = EXPERIMENT.parent
ROOT = SIM.parent
DESIGN = ROOT / "design"
sys.path.insert(0, str(SIM))

from harness import corners, pdk, report, runner, toolchain
import control_bench as bench

NETLISTS = ["netlist/input_path.spice", "netlist/sense_amp.spice", "row_decoder/row_decoder.spice",
            "bitline/precharge.spice", "bitline/column_mux.spice", "bitline/write_driver.spice",
            "control/control.spice"]
# Sense enable taken from the latch itself instead of the delay-line tap.
GOOD_SA, EARLY_SA = "XMNSA_1 SA_s0 t2 SA_s1 ", "XMNSA_1 SA_s0 q SA_s1 "
GOOD_SAP, EARLY_SAP = "XMPSA_1 sae_n t2 VDD ", "XMPSA_1 sae_n q VDD "
FAULT_POINTS = ("tt_25c_1.80v", "ss_125c_1.62v", "ff_-40c_1.95v")


def grid():
    config = pdk.read_config(SIM / "pdk.json")
    axes = corners.pvt_axes(config)
    return corners.build_grid(corners.resolve_corners(axes.process_corners), axes.temperatures_c,
                              corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance))


def plant_fault(netlist):
    for good, bad in ((GOOD_SA, EARLY_SA), (GOOD_SAP, EARLY_SAP)):
        if netlist.count(good) != 1:
            raise ValueError(f"cannot find the sense-enable tap {good!r} to plant the fault")
        netlist = netlist.replace(good, bad)
    return netlist


def check_netlist(work, models):
    profile = work / "xschem-profile"
    profile.mkdir()
    subprocess.run(
        ["klt", "netlist", "design/control/control.sch", "-o", "design/control/control.spice",
         "--block", "--relative-paths", "--canonical-wrap", "--rcfile", "design/xschemrc",
         "--pdk", models.variant, "--check"],
        check=True, cwd=ROOT, env={**os.environ, "HOME": str(profile), "PDK_ROOT": str(models.path.parent)})
    shutil.rmtree(profile)


def prepare(work, models, points, fault_points):
    for name in NETLISTS:
        shutil.copyfile(DESIGN / name, work / Path(name).name)
    shutil.copyfile(SIM / "row-decoder/testbench/wordline.spice", work / "wordline.spice")
    (work / "early_sae.spice").write_text(plant_fault((work / "control.spice").read_text()))
    cases = []
    for point in points:
        kinds = ["graded"] + (["early_sae"] if point.corner_id in fault_points else [])
        for kind in kinds:
            ident = f"{kind}_{point.corner_id}"
            control = "early_sae.spice" if kind == "early_sae" else "control.spice"
            (work / f"{ident}.spice").write_text(bench.deck(point, models, control, kind))
            cases.append({"id": ident, "kind": kind, "point": point.corner_id, "vdd": point.vdd})
    request = {
        "models": {"pdk": models.variant},
        "options": {"ngspice_init": ["set ngbehavior=hsa", "set num_threads=1", "option klu",
                                     "option noinit"],
                    # Single-threaded decks, one per physical core of a 16-vCPU worker.
                    "max_workers": 8},
        # One job, so one capacity slot. Its units run concurrently, which the
        # stated whole-job bound reflects rather than the serial sum.
        "batch": {"job_timeout_s": 3000, "capacity_wait_s": 600},
        "decks": [{"id": c["id"], "deck": c["id"] + ".spice", "outputs": ["waves.dat"],
                   "timeout_s": 600} for c in cases],
    }
    (work / "request.json").write_text(json.dumps(request, indent=2) + "\n")
    (work / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    return cases


def grade_run(work):
    results = []
    for case in json.loads((work / "cases.json").read_text()):
        try:
            times, waves = bench.read_waves(work / "out" / case["id"] / "waves.dat")
            results.append({**case, **bench.grade(times, waves, case["vdd"])})
        except (ValueError, OSError) as exc:
            results.append({**case, "error": str(exc), "pass": False})
    return results


def verdict(results, require_matrix=True):
    """Every graded corner passes, and every planted fault is caught for its cause."""
    problems = []
    graded = [r for r in results if r["kind"] == "graded"]
    faults = [r for r in results if r["kind"] == "early_sae"]
    if require_matrix and sorted(r["point"] for r in graded) != sorted(p.corner_id for p in grid()):
        problems.append("the graded points are not the 45-point matrix")
    if require_matrix and sorted(r["point"] for r in faults) != sorted(FAULT_POINTS):
        problems.append("the planted-fault points are missing")
    problems += [f"{r['id']}: {r['error']}" for r in results if "error" in r]
    problems += [f"{r['id']}: failed" for r in graded if not r["pass"] and "error" not in r]
    for r in faults:
        if "error" not in r and not any(f["check"] == "sense_differential" for f in r["failures"]):
            problems.append(f"{r['id']}: the planted early sense enable was not detected")
    return problems


def job_ids(node):
    """Batch job ids anywhere in klt's environment block, and nothing else from it."""
    found = set()
    if isinstance(node, dict):
        found.update(v for k, v in node.items() if k == "job_id" and isinstance(v, str))
        node = list(node.values())
    if isinstance(node, list):
        for item in node:
            found.update(job_ids(item))
    return sorted(found)


def limits(graded):
    """The corner that sets each measured limit, for the report and the replay bundle."""
    for label, key, pick, unit in (
            ("Shortest far-end word-line pulse (>= 2.0)", "min_wl_width_ns", min, "ns"),
            ("Longest clock-to-data sum (<= 5.0)", "clk_to_data_ns", max, "ns"),
            ("Largest bitline deviation from VDD at release (<= 0.020)", "max_recovery_error_v", max, "V"),
            ("Largest bitline pair split at release (<= 10)", "max_pair_split_v", max, "mV"),
            ("Smallest sense differential at enable (>= 0.100)", "min_diff_v", min, "V"),
            ("Smallest precharge-off to word-line-on gap", "min_gap_release_ns", min, "ns"),
            ("Smallest word-line-off to precharge-on gap", "min_gap_assert_ns", min, "ns"),
            ("Smallest slack to the next clock edge", "min_cycle_slack_ns", min, "ns"),
            ("Highest unselected word line", "wlother_peak_v", max, "V")):
        rows = [r for r in graded if r.get("summary", {}).get(key) is not None]
        if rows:
            yield label, key, unit, pick(rows, key=lambda r: r["summary"][key])


def outcome(result):
    if result["pass"]:
        return "pass"
    return "FAIL: " + ", ".join(sorted({f["check"] for f in result.get("failures", [])}))


def render(results, source, environment, supersedes=None):
    graded = [r for r in results if r["kind"] == "graded"]
    faults = [r for r in results if r["kind"] == "early_sae"]
    problems = verdict(results)
    lines = ["# Self-timed control characterization (pre-layout)", "",
             f"**{'FAIL' if problems else 'PASS'}** on the [control bench](../README.md). "
             "Schematic netlists with assumed lumped wire loads and one column. "
             "This closes no spec row.", ""]
    if supersedes:
        lines += [f"Supersedes {supersedes}", ""]
    lines += [f"- {p}" for p in problems]
    measured_limits = list(limits(graded))
    if measured_limits:
        lines += ["", "## Limits over the graded points", "", "| Quantity | Worst | Point |",
                  "|---|---:|---|"]
        for label, key, unit, worst in measured_limits:
            value = worst["summary"][key] * (1000 if unit == "mV" else 1)
            lines.append(f"| {label} | {value:.3f} {unit} | `{worst['point']}` |")
    lines += ["", "## Clock-to-data estimate per corner", "",
              "Each row is the slowest read at that corner, in ns. The first four terms add to "
              "CLK-to-sense-enable. The last is the slowest sense-amplifier decision seen at the "
              "corner, including the 10 mV reserve-overdrive amplifier. Margin is 5.0 ns minus the sum.", "",
              "| Point | CLK to EN | EN to far WL | WL to 100 mV | 100 mV to SAE | SAE to DOUT | Sum | Margin "
              "| Column CLK to DOUT |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in graded:
        s = r.get("summary", {})
        if "terms" not in s:
            continue
        t = s["terms"]
        values = [t[k] for k in ("clk_to_en_ns", "en_to_wl_ns", "wl_to_diff_ns", "diff_to_sae_ns",
                                 "sae_to_dout_ns")]
        values += [s["clk_to_data_ns"], s["margin_ns"], s.get("column_clk_to_dout_ns")]
        cells = [f"{x:.3f}" if x is not None else "unavailable" for x in values]
        lines.append(f"| `{r['point']}` | " + " | ".join(cells) + " |")
    lines += ["", "## Pulse, overlap and sensing per corner", "",
              "Minima over every access at the corner. Times in ns.", "",
              "| Point | WL pulse | PRE off to WL on | WL off to PRE on | Slack to next edge "
              "| Differential at SAE (mV) | Result |", "|---|---:|---:|---:|---:|---:|---|"]
    for r in graded:
        s = r.get("summary", {})
        cells = [f"{s[k]:.3f}" if s.get(k) is not None else "-" for k in
                 ("min_wl_width_ns", "min_gap_release_ns", "min_gap_assert_ns", "min_cycle_slack_ns")]
        diff = f"{s['min_diff_v'] * 1000:.0f}" if s.get("min_diff_v") is not None else "-"
        lines.append(f"| `{r['point']}` | " + " | ".join(cells) +
                     f" | {diff} | {outcome(r)} |")
    lines += ["", "## Planted fault: sense enable moved early", "",
              "The sense-amplifier gate's delay-line input is rewired to the access latch. "
              "The same grader must reject the result.", "",
              "| Point | Smallest differential at SAE (mV) | Failed checks |", "|---|---:|---|"]
    for r in faults:
        diff = r.get("summary", {}).get("min_diff_v")
        checks = ", ".join(sorted({f["check"] for f in r.get("failures", [])})) or r.get("error", "none")
        lines.append(f"| `{r['point']}` | {'-' if diff is None else f'{diff * 1000:.1f}'} | {checks} |")
    lines += ["", "## Provenance", "",
              f"- Simulation commit `{source['git']['commit']}`"
              + (" (modified checkout)" if source["git"]["dirty"] else "")]
    if grader := source.get("grader_git"):
        lines.append(f"- Grader commit `{grader['commit']}`"
                     + (" (modified checkout)" if grader["dirty"] else ""))
    lines += [f"- PDK: sky130A, {source['pdk']}",
              f"- ngspice {environment.get('engine_version')}; klt {environment.get('klt_version')}",
              "- Batch jobs: " + (", ".join(f"`{j}`" for j in job_ids(environment)) or "none (local run)")]
    return "\n".join(lines) + "\n"


def write_record(work, results, supersedes=None):
    missing = [r["id"] for r in results if "error" in r]
    if missing:
        print(f"Not recorded: {len(missing)} of {len(results)} decks have no usable result")
        return
    points = {kind: sorted(r["point"] for r in results if r["kind"] == kind) for kind in ("graded", "early_sae")}
    if points != {"graded": sorted(p.corner_id for p in grid()), "early_sae": sorted(FAULT_POINTS)}:
        print("Not recorded: the run is not the full matrix with its planted faults")
        return
    source = json.loads((work / "provenance.json").read_text())
    source["grader_git"] = report.git_provenance(ROOT)
    environment = json.loads((work / "transport.json").read_text()).get("environment", {})
    results_json = (json.dumps(results, indent=1) + "\n").encode("utf-8")
    provenance_json = (json.dumps(source, indent=2) + "\n").encode("utf-8")
    markdown = render(results, source, environment, supersedes)
    record_id, bundle = report.reserve_record_id(ROOT, EXPERIMENT, git=source["git"])
    # Decks, netlists and measurements for every point. Waveforms only for the
    # limiting points and planted faults, to keep the bundle small; the rest regenerate from the decks.
    binding = {w["id"] for *_, w in limits([r for r in results if r["kind"] == "graded"])}
    binding.update(r["id"] for r in results if r["kind"] == "early_sae")
    with tarfile.open(bundle / "run.tar.xz", "x:xz") as tar:
        for path in sorted([*work.glob("*.spice"), *work.glob("*.json")]):
            if path.name not in {"transport.json", "results.json", "provenance.json"}:
                tar.add(path, arcname=path.name)
        # Record this grading while leaving the original run files intact.
        for name, content in (("results.json", results_json), ("provenance.json", provenance_json)):
            member = tarfile.TarInfo(name)
            member.size = len(content)
            tar.addfile(member, io.BytesIO(content))
        for path in sorted((work / "out").glob("*/*")):
            if path.name == "unit.json" or (path.name == "waves.dat" and path.parent.name in binding):
                tar.add(path, arcname=str(path.relative_to(work)))
    records = EXPERIMENT / "records"
    records.mkdir(exist_ok=True)
    record = records / f"{record_id}.md"
    with record.with_suffix(".json").open("xb") as dest:
        dest.write(results_json)
    with record.open("x") as dest:
        dest.write(markdown
                   + f"\n[Decks, netlists, measurements and binding-corner waveforms](../corners/{record_id}/run.tar.xz)\n")
    report.finalize_bundle(bundle)
    print(f"Recorded {record}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corner", action="append", help="run only this point (repeatable), e.g. tt_25c_1.80v")
    parser.add_argument("--fault", action="store_true", help="with --corner, also run the planted fault")
    parser.add_argument("--regrade", type=Path, help="grade an existing run directory")
    parser.add_argument("--backend", help="override the klt sim backend")
    parser.add_argument("--record", action="store_true", help="append an evidence record (full matrix only)")
    parser.add_argument("--supersedes", help="with --record, the earlier record this replaces and why")
    args = parser.parse_args()
    if args.record and args.corner:
        parser.error("--record needs the full matrix")
    if args.regrade:
        results = grade_run(args.regrade)
        print(json.dumps(results, indent=2))
        if args.record:
            write_record(args.regrade, results, args.supersedes)
        return 1 if verdict(results) else 0

    models = pdk.find_pdk(SIM)
    drifts = toolchain.check(models.version, runner.ngspice_version(), platform.python_version())
    if drifts or models.variant != "sky130A":
        raise ValueError(f"needs the pinned sky130A toolchain: {models.variant}, {drifts}")
    parent = EXPERIMENT / "_build"
    parent.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
    print(f"Run directory {work}", flush=True)
    check_netlist(work, models)
    points = grid()
    if args.corner:
        unknown = set(args.corner) - {p.corner_id for p in points}
        if unknown:
            raise ValueError(f"unknown PVT points {sorted(unknown)}")
        points = [p for p in points if p.corner_id in args.corner]
    fault_points = (args.corner if args.fault else []) if args.corner else FAULT_POINTS
    prepare(work, models, points, fault_points)
    (work / "provenance.json").write_text(json.dumps(
        {"pdk": models.version, "git": report.git_provenance(ROOT)}, indent=2) + "\n")
    cmd = ["klt", "sim", "request.json", "-o", "out", "--report-out", "transport.json"]
    if args.backend:
        cmd += ["--backend", args.backend]
    if args.backend != "local":
        cmd += ["--wait-for-capacity", "600"]
    subprocess.run(cmd, cwd=work, env={**os.environ, "PDK_ROOT": str(models.path.parent)})
    results = grade_run(work)
    (work / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    for r in results:
        s = r.get("summary", {})
        print(r["id"], "PASS" if r["pass"] else "FAIL", r.get("error", ""),
              {k: round(v, 3) for k, v in s.items() if isinstance(v, float)},
              sorted({f"{f['check']}@{f['cycle']}" for f in r.get("failures", [])}))
    problems = verdict(results, require_matrix=not args.corner)
    print("\n".join(problems))
    if args.record:
        write_record(work, results, args.supersedes)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
