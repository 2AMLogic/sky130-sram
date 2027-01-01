"""Smoke the full transistor-level macro through its pins at the nominal point.

One transient at tt / 25 C / 1.80 V writes two words, partly overwrites one
under WMASK and reads both back; a second runs the same stimulus on a netlist
with a planted mask fault, which the same grader must reject.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

EXPERIMENT = Path(__file__).resolve().parent
SIM = EXPERIMENT.parent
ROOT = SIM.parent
MACRO = ROOT / "design/macro"
sys.path[:0] = [str(SIM), str(MACRO), str(EXPERIMENT)]

from harness import corners, pdk, report, runner, toolchain
import generate
import macro_bench as bench
import trace

NETLISTS = {"smoke": "sram_256x32.spice", bench.MASK_SWAP: "sram_256x32_mask_swap.spice"}


def point():
    grid = corners.configured_grid(pdk.read_config(SIM / "pdk.json"))
    return next(p for p in grid if p.corner_id == bench.POINT)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(work, models, kinds):
    """Write the netlists, decks and request of one run. The export must be current and trace clean."""
    netlist = generate.EXPORT.read_text(encoding="utf-8")
    if netlist != generate.build():
        raise ValueError("design/macro/sram_256x32.spice is stale: run design/macro/generate.py")
    problems, _ = trace.trace(netlist)
    if problems:
        raise ValueError(f"the macro netlist fails its structural trace: {problems[0]}")
    (work / NETLISTS["smoke"]).write_text(netlist)
    (work / NETLISTS[bench.MASK_SWAP]).write_text(bench.plant_mask_swap(netlist))
    ports, at, cases = bench.top_ports(netlist), point(), []
    for kind in kinds:
        ident = f"{kind}_{at.corner_id}"
        (work / f"{ident}.spice").write_text(bench.deck(at, models, ports, NETLISTS[kind], kind))
        cases.append({"id": ident, "kind": kind, "point": at.corner_id, "vdd": at.vdd,
                      "deck_sha256": sha256(work / f"{ident}.spice"),
                      "netlist": NETLISTS[kind], "netlist_sha256": sha256(work / NETLISTS[kind])})
    request = {
        "models": {"pdk": models.variant},
        "options": {"ngspice_init": ["set ngbehavior=hsa", "set num_threads=1", "option klu",
                                     "option noinit"],
                    "max_workers": 2},
        "batch": {"job_timeout_s": 3300, "capacity_wait_s": 600},
        "decks": [{"id": c["id"], "deck": c["id"] + ".spice", "outputs": ["waves.dat"],
                   "timeout_s": 3000} for c in cases],
    }
    (work / "request.json").write_text(json.dumps(request, indent=2) + "\n")
    (work / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")


def grade_run(work):
    results = []
    for case in json.loads((work / "cases.json").read_text()):
        out = work / "out" / case["id"]
        try:
            times, waves = bench.read_waves(out / "waves.dat")
            case = {**case, "waves_sha256": sha256(out / "waves.dat"), "duration_s": duration(out)}
            results.append({**case, **bench.grade(times, waves, case["vdd"])})
        except (ValueError, OSError) as exc:
            results.append({**case, "error": str(exc), "pass": False})
    return results


def duration(out):
    """Seconds the deck ran, from klt's unit record when there is one."""
    try:
        return json.loads((out / "unit.json").read_text())["result"]["duration_s"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def verdict(results, require_both=True):
    """The smoke passes, and the planted fault fails exactly the bits it must."""
    problems = []
    kinds = sorted(r["kind"] for r in results)
    if require_both and kinds != sorted(NETLISTS):
        problems.append(f"the run holds {kinds}, not the smoke and its planted fault")
    problems += [f"{r['id']}: {r['error']}" for r in results if "error" in r]
    for r in results:
        if "error" in r:
            continue
        if r["kind"] == "smoke" and not r["pass"]:
            problems.append(f"{r['id']}: {len(r['failures'])} bits differ from the expected words")
        if r["kind"] == bench.MASK_SWAP and not bench.fault_detected(r):
            problems.append(f"{r['id']}: the planted mask swap was not detected as the bits it must change")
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


def init_lines(init):
    """The ngspice init lines klt reports, as a list or under `lines`."""
    lines = init.get("lines") if isinstance(init, dict) else init
    return [str(line) for line in lines] if isinstance(lines, list) else []


def render(results, source, environment):
    problems = verdict(results)
    ops = ["| Cycle | Operation | `ADDR` | `DIN` | `WMASK` |", "|---:|---|---|---|---|"]
    for cycle, (kind, address, din, wmask) in enumerate(bench.OPS):
        ops.append(f"| {cycle} | {kind} | `{address:02X}` | `{din:08X}` | `{wmask:04b}` |")
    lines = [
        "# Full-macro write and read smoke (nominal, schematic level)", "",
        f"**{'FAIL' if problems else 'PASS'}** on the [macro smoke bench](../README.md) at "
        f"`{bench.POINT}`. The deck holds every transistor of `sram_256x32` and drives it only "
        "through its 81 pins. It is a nominal schematic-level functional smoke with no wire "
        "parasitics. It closes no spec row and ratifies no sizing.", "",
        *[f"- {p}" for p in problems], "",
        "## Stimulus", "",
        f"`CLK` has a {bench.PERIOD_NS:g} ns period and rises from {bench.CLK_RISE_NS:g} ns in each "
        f"cycle. Every input is an ideal source with {bench.RAMP_NS} ns rail-to-rail ramps that "
        f"moves {bench.INPUT_MOVE_NS:g} ns into the cycle before the one that samples it. Each "
        f"`DOUT` pin carries {bench.DOUT_LOAD_FF} fF. On a read, `DIN` holds the complement of the "
        "expected word with every mask bit set.", "", *ops, "",
        "Before the first cycle each bit of the two written words holds the complement of its "
        "first write. Every other cell holds a checkerboard, (row + column) mod 2. The deck sets "
        f"this through one ideal switch per storage node ({bench.INIT_RON} ohm to its rail during the "
        f"operating point, {bench.INIT_ROFF} ohm from {bench.INIT_RELEASE_NS:g} ns on), the only "
        "elements that touch a net inside the macro. The 64 storage nodes of the two words are "
        f"graded at {bench.INIT_CHECK_NS:g} ns, before the first clock edge, with the thresholds below.", "",
        "| Run | `ADDR` | Expected start | Observed start |", "|---|---|---|---|",
        *[f"| {r['kind']} | `{w['address']}` | `{w['expected']}` | `{w['observed']}` |"
          for r in results for w in r.get("initial", [])], "",
        "## Reads", "",
        f"`DOUT` is sampled {bench.SAMPLE_NS:g} ns after the 50 % point of the rising `CLK` edge "
        f"that samples the read. A bit is 1 at or above {bench.HIGH:g} VDD and 0 at or below "
        f"{bench.LOW:g} VDD. Anything between is invalid and fails, shown as `x`.", "",
        "| Run | Cycle | `ADDR` | Sampled at (ns) | Expected | Observed | Lowest 1 (V) | Highest 0 (V) | Bits wrong |",
        "|---|---:|---|---:|---|---|---:|---:|---:|",
    ]
    for r in results:
        for read in r.get("reads", []):
            wrong = sum(f["check"] == "read_data" and f["cycle"] == read["cycle"] for f in r["failures"])
            volts = [f"{x:.3f}" if x is not None else "-" for x in (read["min_high_v"], read["max_low_v"])]
            lines.append(f"| {r['kind']} | {read['cycle']} | `{read['address']}` | {read['sample_ns']:.3f} "
                         f"| `{read['expected']}` | `{read['observed']}` | {volts[0]} | {volts[1]} | {wrong} |")
    swapped = {cycle: word for cycle, _, word in bench.expected_reads((0, 1))}
    lines += [
        "", "## Planted fault", "",
        f"In `{bench.MASK_SWAP}` the write drivers of bytes 0 and 1 take each other's registered "
        "mask bit. Full writes are unaffected. The masked write then leaves byte 0 unchanged, "
        "though it should change, and overwrites byte 1, though it should be kept. The same "
        "grader, against the same expected words, must fail exactly those bits. "
        f"By the behavioural rule the faulty macro reads `{swapped[5]:08X}` in cycle 5.", "",
        "| Run | Result | Bits wrong |", "|---|---|---|",
    ]
    for r in results:
        if "error" in r:
            lines.append(f"| {r['kind']} | no usable result: {r['error']} | - |")
            continue
        bits = ", ".join(f"{f['check']} cycle {f['cycle']} bit {f['bit']}" for f in r["failures"]) or "none"
        if r["kind"] == "smoke":
            outcome = "pass" if r["pass"] else "FAIL"
        else:
            outcome = "fault detected" if bench.fault_detected(r) else "FAULT NOT DETECTED AS PLANTED"
        lines.append(f"| {r['kind']} | {outcome} | {bits} |")
    lines += ["", "## Identities", "", "| Run | File | SHA-256 |", "|---|---|---|"]
    for r in results:
        lines += [f"| {r['kind']} | deck `{r['id']}.spice` | `{r['deck_sha256']}` |",
                  f"| {r['kind']} | netlist `{r['netlist']}` | `{r['netlist_sha256']}` |"]
        if r.get("waves_sha256"):
            lines.append(f"| {r['kind']} | waveforms `out/{r['id']}/waves.dat` | `{r['waves_sha256']}` |")
    remote = environment.get("remote") or {}
    worker_pdk = ((remote.get("worker_environment") or {}).get("pdk") or {}).get("stamp_text")
    took = ", ".join(f"{r['kind']} {r['duration_s']:.0f} s" for r in results if r.get("duration_s"))
    lines += [
        "", "The smoke netlist is `design/macro/sram_256x32.spice` byte for byte. Its header "
        "lists the SHA-256 of each block export it was derived from.", "",
        f"- Simulation commit `{source['git']['commit']}`"
        + (" (modified checkout)" if source["git"]["dirty"] else ""),
    ]
    if grader := source.get("grader_git"):
        lines.append(f"- Grader commit `{grader['commit']}`" + (" (modified checkout)" if grader["dirty"] else ""))
    lines += [
        f"- PDK: sky130A, {source['pdk']}" + (f"; on the worker, {worker_pdk}" if worker_pdk else ""),
        f"- ngspice {environment.get('engine_version')}, {environment.get('threads_per_worker') or 'default'} "
        f"thread(s) per deck, init `{'; '.join(init_lines(environment.get('ngspice_init')))}`",
        f"- klt {environment.get('klt_version')} ran the decks"
        + (f"; klt {remote['client_klt_version']} submitted them" if remote.get("client_klt_version") else "")
        + f"; Python {source['python']} built and graded them",
        "- Batch jobs: " + (", ".join(f"`{j}`" for j in job_ids(environment)) or "none (local run)")
        + (f" on {remote['instance_type']}" if remote.get("instance_type") else ""),
    ]
    if took:
        lines.append(f"- Deck run time: {took}")
    return "\n".join(lines) + "\n"


def write_record(work, results):
    if verdict(results):
        print("Not recorded: the run is not a passing smoke with its detected fault")
        return
    source = json.loads((work / "provenance.json").read_text())
    source["grader_git"] = report.git_provenance(ROOT)
    environment = json.loads((work / "transport.json").read_text()).get("environment", {})
    provenance_json = (json.dumps(source, indent=2) + "\n").encode("utf-8")
    results_json = (json.dumps(results, indent=1) + "\n").encode("utf-8")
    record_id, bundle = report.reserve_record_id(ROOT, EXPERIMENT, git=source["git"])
    with tarfile.open(bundle / "run.tar.xz", "x:xz") as tar:
        for path in sorted([*work.glob("*.spice"), work / "request.json", work / "cases.json"]):
            tar.add(path, arcname=path.name)
        # This grading, leaving the run directory's own files as they were.
        for name, content in (("results.json", results_json), ("provenance.json", provenance_json)):
            member = tarfile.TarInfo(name)
            member.size = len(content)
            tar.addfile(member, io.BytesIO(content))
        for path in sorted((work / "out").glob("*/*")):
            if path.name in ("unit.json", "waves.dat"):
                tar.add(path, arcname=str(path.relative_to(work)))
    records = EXPERIMENT / "records"
    records.mkdir(exist_ok=True)
    record = records / f"{record_id}.md"
    with record.with_suffix(".json").open("xb") as dest:
        dest.write(results_json)
    with record.open("x") as dest:
        dest.write(render(results, source, environment)
                   + f"\n[Decks, netlists, grades and waveforms](../corners/{record_id}/run.tar.xz)\n")
    report.finalize_bundle(bundle)
    print(f"Recorded {record}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=sorted(NETLISTS), help="run one deck, for a local probe")
    parser.add_argument("--regrade", type=Path, help="grade an existing run directory")
    parser.add_argument("--backend", help="override the klt sim backend")
    parser.add_argument("--record", action="store_true", help="append an evidence record (both decks only)")
    args = parser.parse_args()
    if args.record and args.only:
        parser.error("--record needs the smoke and its planted fault")
    if args.regrade:
        work = args.regrade
    else:
        models = pdk.find_pdk(SIM)
        drifts = toolchain.check(models.version, runner.ngspice_version(), platform.python_version())
        if drifts or models.variant != "sky130A":
            raise ValueError(f"needs the pinned sky130A toolchain: {models.variant}, {drifts}")
        parent = EXPERIMENT / "_build"
        parent.mkdir(exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
        print(f"Run directory {work}", flush=True)
        prepare(work, models, [args.only] if args.only else list(NETLISTS))
        (work / "provenance.json").write_text(json.dumps(
            {"pdk": models.version, "python": platform.python_version(),
             "git": report.git_provenance(ROOT)}, indent=2) + "\n")
        cmd = ["klt", "sim", "request.json", "-o", "out", "--report-out", "transport.json",
               "--wait-for-capacity", "600"]
        if args.backend:
            cmd += ["--backend", args.backend]
        subprocess.run(cmd, cwd=work, env={**os.environ, "PDK_ROOT": str(models.path.parent)})
    results = grade_run(work)
    if not args.regrade:
        (work / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    for r in results:
        print(r["id"], r.get("error", ""), [(x["address"], x["expected"], x["observed"]) for x in r.get("reads", [])],
              f"{len(r.get('failures', []))} bits wrong")
    problems = verdict(results, require_both=not args.only)
    print("\n".join(problems) or "PASS")
    if args.record:
        write_record(work, results)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
