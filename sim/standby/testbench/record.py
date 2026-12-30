"""Append a standby-leakage record: decks, logs, klt report, JSON and summary."""

from __future__ import annotations

import gzip
import hashlib
import json
import platform
import shutil
from pathlib import Path

import bench
from harness import report

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
ROOT = EXPERIMENT.parents[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ua(amps: float) -> str:
    return f"{amps * 1e6:.4f}"


def write(graded: dict, rep: dict, units, logs, build: Path, pdk_info,
          stamps: set[str]):
    git = report.git_provenance(ROOT)
    if git["dirty"]:
        raise SystemExit("commit the bench and design before recording")
    record_id, bundle = report.reserve_record_id(ROOT, EXPERIMENT, git=git)
    hashes = {}
    for u in units:
        shutil.copyfile(build / u["deck"], bundle / u["deck"])
        log = bundle / f"{u['id']}.log"
        log.write_text(logs[u["id"]])
    for pid, p in graded["points"].items():
        # the log the point's numbers come from
        used = pid + ("_relaxed" if p.get("solver") == "relaxed" else "")
        log = bundle / f"{used}.log"
        hashes[pid] = {"log": log.name,"deck_sha256": sha(bundle / f"{used}.spice"),
                       "log_sha256": sha(log)}
    # the decks .include the netlists as siblings, so a replay needs them here
    for name in bench.NETLISTS:
        shutil.copyfile(build / name, bundle / name)
    with gzip.GzipFile(bundle / "klt-report.json.gz", "wb", mtime=0) as fh:
        fh.write(json.dumps(rep, sort_keys=True).encode())

    env = rep.get("environment", {})
    remote = env.get("remote", {})
    blocks = remote.get("shards") or remote.get("fleet") or [remote]
    jobs = [b.get("remote") or b for b in blocks]
    sources = [*bench.NETLISTS.values(),
               HERE / "bench.py", HERE / "run.py", HERE / "record.py"]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    engine_versions = sorted({str(u["engine_version"]) for u in rep["units"]})
    data = {
        "record_id": record_id, "git": git, "inputs_sha256": inputs,
        "level": "schematic, scaled from unit measurements",
        "pdk": {"variant": pdk_info.variant, "version": pdk_info.version},
        "ngspice": ", ".join(engine_versions),
        "klt_client": remote.get("client_klt_version") or sorted(
            {j["client_klt_version"] for j in jobs
             if j.get("client_klt_version")}) or None,
        "outputs": "DOUT and whole-decoder outputs open",
        "worker_pdk": sorted(stamps),
        "python": platform.python_version(),
        "batch": [{k: j.get(k) for k in
                   ("job_id", "instance_type", "runner_klt_version")}
                  for j in jobs],
        "conditions": {
            "gmin": bench.GMIN_GRID, "gmin_check": bench.GMIN_CHECK,
            "tolerances": bench.TOLERANCES,
            "relaxed_tolerances": bench.RELAXED_TOLERANCES,
            "whole_decoder_tolerances": bench.WHOLE_DECODER_TOLERANCES},
        "points": {pid: p | hashes[pid]
                   for pid, p in graded["points"].items()},
        "summary": graded["summary"],
    }
    records = EXPERIMENT / "records"
    records.mkdir(exist_ok=True)
    with (records / f"{record_id}.json").open("x") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")
    with (records / f"{record_id}.md").open("x") as fh:
        fh.write(markdown(data))
    report.finalize_bundle(bundle)
    print(f"record: {records / (record_id + '.md')}")


def markdown(data: dict) -> str:
    s, points = data["summary"], data["points"]
    typ = points[bench.TYPICAL_ID]
    low = points[f"{bench.TYPICAL_ID}_gmin_low"]
    default = points[f"{bench.TYPICAL_ID}_gmin_default"]
    check = s["decoder_check"]
    relaxed = s["relaxed_points"]
    diff = s["relaxed_max_difference"]
    grid = {pid: p for pid, p in points.items() if pid.count("_") == 2}
    hot = sum(1 for pid, p in grid.items()
              if pid != bench.TYPICAL_ID and p.get("total_a", 0) > s["limit_a"])
    lines = [
        f"# standby leakage {data['record_id']}", "",
        "**Schematic-level, scaled from unit measurements. Not a full-array "
        "simulation and not post-layout; the spec row is graded post-layout.** "
        "Gate tunnelling current is not modelled (the pinned `tt` 1.8 V models "
        "set `igcmod = 0` and `igbmod = 0`). No wiring parasitics or wire "
        "leakage. The bit-cell widths are candidates, not ratified.", "",
        "Method and idle levels: [`../README.md`](../README.md).", "",
        "## Verdict at tt / 25 C / 1.80 V", "",
        f"- **Partial total: {ua(s['typical_total_a'])} uA**, against a limit "
        f"of {ua(s['limit_a'])} uA (stretch {ua(s['stretch_a'])} uA).",
        f"- 5 uA row: **{s['verdict']}**. Stretch: {s['stretch_verdict']}.",
        "- Every block in its highest measured state at once: "
        f"{ua(s['typical_worst_state_a'])} uA.",
        f"- {hot} of the other points are above 5 uA (no bound applies "
        "there).",
        "- Missing from the total:",
        *[f"  - {item}" for item in s["missing_blocks"]], "",
        "| block | instances | recorded pattern (uA) | highest state (uA) |",
        "|---|---:|---:|---:|",
        *[f"| {name} | {b['instances']} | {ua(b['total_a'])} | "
          f"{ua(b['worst_a'])} |" for name, b in typ["blocks"].items()],
        f"| **total** | | **{ua(typ['total_a'])}** | "
        f"**{ua(typ['worst_state_a'])}** |", "",
        "## Per-unit currents at tt / 25 C / 1.80 V", "",
        "`supply` is the current from the unit's own VDD source; `held` is "
        "the rest, from bitlines, buses, inputs and state nodes held at VDD.",
        "", "| unit | total (pA) | supply (pA) | held (pA) |",
        "|---|---:|---:|---:|",
        *[f"| {name} | {u['total_a'] * 1e12:.4f} | {u['supply_a'] * 1e12:.4f} "
          f"| {u['held_a'] * 1e12:.4f} |" for name, u in typ["units"].items()
          if not name.startswith("fault_")], "",
        "## Checks", "",
        f"- gmin: grid {data['conditions']['gmin']:g}, repeat "
        f"{data['conditions']['gmin_check']:g}. Total {ua(typ['total_a'])} to "
        f"{ua(low['total_a'])} uA, a change of {s['gmin_change']:.3%} "
        f"(accepted below {bench.GMIN_SMALL:.0%}).",
        f"- For information, ngspice's default gmin 1e-12 gives "
        f"{ua(default['total_a'])} uA.",
        f"- Row decoder: whole netlist {check['whole_a'] * 1e9:.3f} nA, sum of "
        f"its gates {check['gate_sum_a'] * 1e9:.3f} nA, difference "
        f"{check['difference']:.3%} (both at gmin 1e-12).",
        *[f"- Planted fault, {name}: total {ua(total)} uA, grades "
          f"**{bench.verdict(total)}**."
          for name, total in typ["faults"].items()],
        f"- Void points: {', '.join(s['void']) or 'none'}.",
        f"- Solver: {len(relaxed)} points did not converge at "
        f"`{data['conditions']['tolerances']}` and use "
        f"`{data['conditions']['relaxed_tolerances']}`. Where both solved "
        f"({s['relaxed_compared']} points) the totals differ by at most "
        + ("n/a." if diff is None else f"{diff:.3%}."),
        f"- Run failures: {'; '.join(s['failures']) or 'none'}.", "",
        "## PVT grid (information only; no pass/fail away from typical)", "",
        "| point | recorded pattern (uA) | highest state (uA) | solver |",
        "|---|---:|---:|---|",
        *[f"| {pid} | {ua(p['total_a'])} | {ua(p['worst_state_a'])} | "
          f"{p.get('solver', 'tight')} |"
          if "total_a" in p else f"| {pid} | void | void | |"
          for pid, p in grid.items()], "",
        "## Provenance", "",
        f"- Commit: `{data['git']['commit']}`",
        f"- PDK: {data['pdk']['variant']}, {data['pdk']['version']}",
        f"- Simulator: ngspice {data['ngspice']} on the batch fleet",
        f"- klt client: {data['klt_client']}",
        *[f"- Batch job `{j.get('job_id')}`: {j.get('instance_type')}, runner "
          f"klt {j.get('runner_klt_version')}" for j in data["batch"]],
        *[f"- `{k}` sha256 `{v}`" for k, v in data["inputs_sha256"].items()],
        f"- Decks, netlists, logs and klt report: "
        f"`../corners/{data['record_id']}/`", ""]
    return "\n".join(lines)
