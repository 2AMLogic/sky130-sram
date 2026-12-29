"""Simulate the schematic row path through klt sim and grade its ngspice traces."""

import argparse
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
DESIGN = ROOT / "design" / "row_decoder"
sys.path.insert(0, str(SIM))

from harness import pdk, report, runner, toolchain
from grade import ROWS, grade_campaign, grade_timing, render_record, timing_grid

TIMING = [0, 127]
# Complement both ways, then change low, middle, and high predecode inputs.
SWITCHING = [0, 127, 0, 1, 9, 41, 86, 0]
SLEW_NS = 0.47  # 0–100% linear ramp
PULSE_NS = 4.0  # 50% to 50%


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def derive_netlist(work, models):
    # Isolate xschem's preferences, including on workers with a read-only home.
    profile = work / "xschem-profile"
    profile.mkdir()
    cmd = [
        "klt", "netlist", str(DESIGN / "row_decoder.sch"), "--block", "--relative-paths",
        "--pdk", models.variant, "--pdk-root", str(models.path.parent),
        "--rcfile", str(models.path / "libs.tech/xschem/xschemrc"),
        "--symbol-path", str(ROOT / "design"), "-o", str(work / "row_decoder.spice"),
    ]
    subprocess.run(cmd, check=True, env={**os.environ, "HOME": str(profile)})
    generated = (work / "row_decoder.spice").read_bytes()
    if generated != (DESIGN / "row_decoder.spice").read_bytes():
        raise ValueError("the schematic export differs from design/row_decoder/row_decoder.spice")
    # One stuck-high bank input on one row in a scratch copy of the derived DUT.
    good = b"Xnrow00[0] L[0] M[0] H[0] "
    if generated.count(good) != 1:
        raise ValueError("cannot identify the row-0 bank input for the miswire control")
    (work / "miswired.spice").write_bytes(generated.replace(good, good.replace(b"H[0]", b"VDD")))


def transient(addresses, width, vdd):
    sources = [
        f"Ven en 0 PULSE(0 {vdd} 1n {SLEW_NS}n {SLEW_NS}n "
        f"{width - SLEW_NS:g}n 10n)"
    ]
    for bit in range(7):
        level = vdd if addresses[0] & (1 << bit) else 0
        points = [f"0 {level}"]
        for cycle, address in enumerate(addresses[1:]):
            next_level = vdd if address & (1 << bit) else 0
            if level != next_level:
                start = 10 * cycle + 7 + 0.05 * bit
                points.extend([f"{start:g}n {level}", f"{start + SLEW_NS:g}n {next_level}"])
                level = next_level
        source = "PWL(" + " ".join(points) + ")" if len(points) > 1 else str(level)
        sources.append(f"Va{bit} a{bit} 0 {source}")
    return sources, f"tran 20p {10 * len(addresses)}n 0 20p"


def dc_sweep(vdd):
    sources = ["Vcode code 0 0", "Ven en 0 0"]
    for bit in range(7):
        sources.append(f"Ba{bit} a{bit} 0 V={vdd}*(floor(v(code)/{2**bit})"
                       f"-2*floor(v(code)/{2**(bit+1)}))")
    return sources, f"dc Vcode 0 127 1 Ven 0 {vdd} {vdd}"


def make_deck(work, kind, point, models):
    dc = kind in ("logic", "miswire")
    row_order = SWITCHING if kind == "overlap" else TIMING
    width = 1.25 if kind == "short" else PULSE_NS
    sources, analysis = dc_sweep(point.vdd) if dc else transient(row_order, width, point.vdd)
    if dc:
        probes = ["code", "en"] + [f"far{i}" for i in range(ROWS)]
    elif kind == "overlap":
        probes = ["en"] + [f"{end}{i}" for end in ("near", "far") for i in range(ROWS)]
    else:
        probes = ["en"] + [f"far{i}" for i in row_order]
    vectors = " ".join(f"v({probe})" for probe in probes)
    ident = f"{kind}_{point.corner_id}"
    lines = [
        f"* {ident} | schematic row decoder, assumed word-line RC",
        f'.lib "$PDK_ROOT/{models.variant}/{models.model_lib_rel}" {point.corner.name}',
        f".temp {point.temp_c:g}",
        ".include miswired.spice" if kind == "miswire" else ".include row_decoder.spice",
        ".include wordline.spice", ".include array.spice", f"Vdd vdd 0 {point.vdd}",
        *sources, ".control", "set wr_singlescale", "set wr_vecnames", "set numdgt=12",
        f"save {vectors}", analysis, f"wrdata waves.dat {vectors}", "quit", ".endc", ".end",
    ]
    (work / f"{ident}.spice").write_text("\n".join(lines) + "\n")
    return {"id": ident, "kind": kind, **point.as_dict(),
            "addresses": [] if dc else row_order, "enable_width_ns": None if dc else width}


def prepare(work, models, corner=None):
    shutil.copyfile(SIM / "pdk.json", work / "pdk.json")
    grid = timing_grid(work / "pdk.json")
    if corner is not None:
        grid = [point for point in grid if point.corner_id == corner]
        if not grid:
            raise ValueError(f"unknown row-decoder PVT point {corner!r}")
    derive_netlist(work, models)
    shutil.copyfile(EXPERIMENT / "testbench/wordline.spice", work / "wordline.spice")
    pins = " ".join(f"near{i}" for i in reversed(range(ROWS)))
    array = ["* A[6:0], EN, WL[127:0], VDD, VSS", "Xd a6 a5 a4 a3 a2 a1 a0 en",
             f"+ {pins} vdd 0 row_decoder"]
    bitlines = " ".join(f"bl{i}" for i in range(1, 9))
    array.extend(f"Xw{i} near{i} far{i} {bitlines} wordline" for i in range(ROWS))
    array.extend(f"Xbl{i} bl{i} vdd bitline_group" for i in range(1, 9))
    (work / "array.spice").write_text("\n".join(array) + "\n")
    cases = []
    for point in grid:
        kinds = ["timing"]
        if corner is None:
            identity = (point.corner.name, point.temp_c, point.vdd)
            if identity in (("ss", 125, 1.62), ("ff", -40, 1.95)):
                kinds.append("overlap")
            if identity == ("tt", 25, 1.8):
                kinds.extend(["logic", "miswire", "short"])
        cases.extend(make_deck(work, kind, point, models) for kind in kinds)
    init = ["set ngbehavior=hsa", "set num_threads=1", "option klu", "option noinit"]
    request = {
        "models": {"pdk": models.variant},
        "options": {"ngspice_init": init},
        # Deck-list sharding uses an explicit cap. Five 600 s decks plus
        # 120 s of startup fit the fleet's 3600 s whole-job ceiling.
        "batch": {"max_units_per_job": 5, "capacity_wait_s": 600},
        "decks": [{"id": c["id"], "deck": c["id"] + ".spice", "outputs": ["waves.dat"],
                   "timeout_s": 600} for c in cases],
    }
    write_json(work / "request.json", request)
    write_json(work / "cases.json", cases)
    return cases


def archive(work, bundle):
    # Store the common circuit once. Relative includes also work after unpacking.
    with tarfile.open(bundle / "run.tar.xz", "x:xz") as tar:
        inputs = [*work.glob("*.spice"), *work.glob("*.json")]
        for path in sorted(inputs):
            tar.add(path, arcname=path.name)
        for name in ("waves.dat", "unit.json", "stdout.bin", "stderr.bin"):
            for path in sorted((work / "out").glob("*/" + name)):
                tar.add(path, arcname=str(path.relative_to(work)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true", help="publish an append-only local evidence bundle")
    mode.add_argument("--regrade", type=Path, help="grade an existing unpacked run directory")
    mode.add_argument("--corner", help="run one timing point, for example tt_25c_1.80v")
    parser.add_argument("--backend", help="override the klt sim backend")
    parser.add_argument("--workers", type=int, default=2, help="klt parallel worker count (default: 2)")
    args = parser.parse_args()
    if args.regrade:
        result = grade_campaign(args.regrade)
        print(render_record(result))
        return 0 if result["pass"] else 1

    models = pdk.find_pdk(SIM)
    engine = runner.ngspice_version()
    drifts = toolchain.check(models.version, engine, platform.python_version())
    if drifts or models.variant != "sky130A":
        raise ValueError(f"row decoder needs the pinned sky130A toolchain: {models.variant}, {drifts}")
    parent = EXPERIMENT / "_build"
    parent.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
    print(f"Run directory {work}", flush=True)
    cases = prepare(work, models, args.corner)
    write_json(work / "provenance.json", {"pdk": models.version, "variant": models.variant,
                                          "git": report.git_provenance(ROOT)})
    cmd = ["klt", "sim", "request.json", "--max-workers", str(args.workers),
           "-o", "out", "--report-out", "transport.json"]
    if args.backend is not None:
        cmd.extend(["--backend", args.backend])
    completed = subprocess.run(cmd, cwd=work, env={**os.environ, "PDK_ROOT": str(models.path.parent)})
    if args.corner is not None:
        completed.check_returncode()
        case, = cases
        pulses = grade_timing(case, work / "out" / case["id"] / "waves.dat")
        for pulse in pulses:
            print("WL{row}: delay {delay:.4f} ns, rise {rise:.4f} ns, "
                  "fall {fall:.4f} ns, width {width:.4f} ns".format(**pulse))
        return 0 if all(pulse["width_pass"] for pulse in pulses) else 1
    if not (work / "transport.json").is_file():
        completed.check_returncode()
    result = grade_campaign(work)
    summary = render_record(result)
    print(summary)
    if args.record:
        record_id, bundle = report.reserve_record_id(ROOT, EXPERIMENT, git=result["source"]["git"])
        archive(work, bundle)
        records = EXPERIMENT / "records"
        records.mkdir(exist_ok=True)
        record = records / f"{record_id}.md"
        with record.open("x") as dest:
            dest.write(summary + f"\n[Decks, raw samples, logs and run inputs](../corners/{record_id}/run.tar.xz)\n")
        report.finalize_bundle(bundle)
        print(f"Recorded {record}")
    return 0 if result["pass"] and completed.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
