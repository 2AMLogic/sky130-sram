"""Run the nominal hold butterfly bench, or regrade its retained DC samples."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from sim.harness import corners, pdk, report, runner, toolchain
from sim.harness.sram_graders import butterfly_snm

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "sim"
CELL = ROOT / "design/bitcell/bitcell.spice"
DRIVER = ROOT / "design/row_decoder/row_decoder.spice"
INTERVALS = 900
COLUMNS = "v-sweep v(qb) v(q) v(short_qb) v(short_q) v(wl) v(short_wl)".split()


def deck(point, models):
    return f"""Candidate 6T cell hold SNM, nominal DC characterization
.lib "{models.variant}/{models.model_lib_rel}" {point.corner.name}
.include bitcell.spice
.include row_decoder.spice
.temp {point.temp_c:g}
.param rail={point.vdd:g}
.options scale=1u reltol=1e-6 vntol=1e-9 abstol=1e-14
Vdd vdd 0 {{rail}}
Vsweep sweep 0 0
* BL and BLB are held at VDD. The row inverter's high input disables WL.
* Cell ports: BL BLB WL Q QB VDD VSS. Force Q on one copy, QB on the other.
Xdriver vdd wl vdd 0 wl_drive
XforceQ  vdd vdd wl sweep qb vdd 0 bitcell
XforceQB vdd vdd wl q sweep  vdd 0 bitcell
* Repeat both directions with a 10-ohm Q-to-VSS fault on each control cell.
* Unity gain copies the imposed voltage while isolating the fault current.
Ecopy short_sweep 0 sweep 0 1
XshortDriver vdd short_wl vdd 0 wl_drive
XshortForceQ  vdd vdd short_wl short_sweep short_qb vdd 0 bitcell
XshortForceQB vdd vdd short_wl short_q short_sweep  vdd 0 bitcell
Rshort1 short_sweep 0 10
Rshort2 short_q 0 10
.dc Vsweep 0 {{rail}} {{rail/{INTERVALS}}}
.control
set wr_singlescale
set wr_vecnames
set numdgt=12
run
wrdata curves.dat v(qb) v(q) v(short_qb) v(short_q) v(wl) v(short_wl)
quit
.endc
.end
"""


def measure(rows, qb_col, q_col):
    grade = butterfly_snm([(r[0], r[qb_col]) for r in rows], [(r[0], r[q_col]) for r in rows])
    return {
        "passed": grade.value is not None and grade.value > 0,
        "margin_v": grade.value,
        "lobe_low_v": grade.detail.get("lobe_low_v"),
        "lobe_high_v": grade.detail.get("lobe_high_v"),
        "fixed_points_v": grade.detail["fixed_points_v"],
        "reason": grade.reason or ("zero hold SNM" if grade.value == 0 else ""),
    }


def grade_curves(path, supply_v):
    lines = path.read_text().splitlines()
    if not lines or lines[0].split() != COLUMNS or len(lines) != INTERVALS + 2:
        raise ValueError(f"{path}: expected the named columns and {INTERVALS + 1} DC samples")
    rows = [list(map(float, line.split())) for line in lines[1:]]
    step = supply_v / INTERVALS
    for i, row in enumerate(rows):
        if len(row) != len(COLUMNS) or not all(map(math.isfinite, row)):
            raise ValueError(f"{path}: incomplete or nonfinite sample {i}")
        if not math.isclose(row[0], i * step, rel_tol=0, abs_tol=1e-9):
            raise ValueError(f"{path}: DC sample {i} is off grid")
        if max(abs(row[5]), abs(row[6])) > step:
            raise ValueError(f"{path}: word line active during hold at sample {i}")
    return {"candidate": measure(rows, 1, 2), "short_q_control": measure(rows, 3, 4)}


def expected_outcomes(results):
    control = results["short_q_control"]
    return (results["candidate"]["passed"] and not control["passed"]
            and control["margin_v"] is None and len(control["fixed_points_v"]) == 1)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def simulate(output):
    models = pdk.find_pdk(SIM)
    ngspice = runner.ngspice_version()
    drift = toolchain.check(models.version, ngspice, platform.python_version())
    if drift:
        raise ValueError(toolchain.format_drifts(drift))
    if models.variant != "sky130A":
        raise ValueError("the candidate cell requires sky130A")
    axes = corners.pvt_axes(pdk.read_config(SIM / "pdk.json"))
    point = corners.PvtPoint(corners.CORNERS["tt"], 25.0, axes.nominal_supply_v)
    git = report.git_provenance(ROOT)
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp).resolve()
        (work / models.variant).symlink_to(models.path, target_is_directory=True)
        env = dict(os.environ, PDK_ROOT=str(work), PDK=models.variant, HOME=str(work))
        netlist = subprocess.check_output([
            "klt", "netlist", str(CELL.with_suffix(".sch").relative_to(ROOT)), "--pdk", models.variant,
            "--block", "--relative-paths", "--rcfile", "design/xschemrc",
            "-o", str(work / CELL.name), "--format", "json",
        ], cwd=ROOT, env=env, text=True)
        if (work / CELL.name).read_bytes() != CELL.read_bytes():
            raise ValueError("xschem export differs from the shared design/bitcell/bitcell.spice")
        shutil.copyfile(DRIVER, work / DRIVER.name)
        (work / "hold.spice").write_text(deck(point, models))
        (work / ".spiceinit").write_text("set ngbehavior=hsa\nset num_threads=1\noption klu\n")
        shutil.copyfile(work / "hold.spice", output / "hold.spice")
        sim = subprocess.run(["ngspice", "-b", "hold.spice"], cwd=work, env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                             timeout=runner.DEFAULT_TIMEOUT_S)
        log = output / "ngspice.txt"
        log.write_text(sim.stdout)
        if sim.returncode or runner._ERROR_RE.search(sim.stdout):
            raise ValueError(f"ngspice failed; see {log}")
        # Preserve every printed digit, normalizing only wrdata's column padding.
        lines = (work / "curves.dat").read_text().splitlines()
        (output / "curves.tsv").write_text("".join("\t".join(line.split()) + "\n" for line in lines))
    results = grade_curves(output / "curves.tsv", point.vdd)
    sources = (CELL.with_suffix(".sch"), CELL, DRIVER, ROOT / "design/xschemrc", Path(__file__),
               SIM / "pdk.json", SIM / "toolchain.json", SIM / "harness/sram_graders.py")
    klt = json.loads(subprocess.check_output(["klt", "version", "--format", "json"], text=True))
    record = {
        "scope": "Candidate-cell characterization, schematic-level deterministic nominal hold SNM",
        "git": git,
        "inputs_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in sources},
        "tools": {"pdk": models.version, "variant": models.variant, "ngspice": ngspice,
                  "xschem": json.loads(netlist)["xschem"]["version"],
                  "klt": klt["version"], "klt_install": klt["reinstall_spec"],
                  "python": platform.python_version()},
        "point": point.as_dict(),
        "sweep_step_v": point.vdd / INTERVALS,
        "curves_sha256": sha256(output / "curves.tsv"),
        "results": results,
    }
    (output / "record.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    return results


def regrade(directory):
    record = json.loads((directory / "record.json").read_text())
    curves = directory / "curves.tsv"
    if sha256(curves) != record["curves_sha256"]:
        raise ValueError(f"{curves}: SHA-256 differs from the retained record")
    results = grade_curves(curves, record["point"]["vdd"])
    tolerance = record["point"]["vdd"] / INTERVALS
    if record["sweep_step_v"] != tolerance:
        raise ValueError("recorded sweep step differs from the DC grid")
    for name, observed in results.items():
        saved = record["results"][name]
        for key, value in observed.items():
            if key in ("margin_v", "lobe_low_v", "lobe_high_v") and value is not None:
                matches = saved[key] is not None and math.isclose(
                    value, saved[key], rel_tol=0, abs_tol=tolerance)
            elif key == "fixed_points_v":
                matches = len(value) == len(saved[key]) and all(
                    math.isclose(a, b, rel_tol=0, abs_tol=tolerance) for a, b in zip(value, saved[key]))
            else:
                matches = value == saved[key]
            if not matches:
                raise ValueError(f"{name}.{key}: regraded {value}, recorded {saved[key]}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "regrade"))
    parser.add_argument("directory", type=Path, help="new run directory or an existing record")
    args = parser.parse_args()
    try:
        results = (simulate if args.action == "run" else regrade)(args.directory)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
    print(json.dumps(results, indent=2, allow_nan=False))
    return 0 if expected_outcomes(results) else 1


if __name__ == "__main__":
    sys.exit(main())
