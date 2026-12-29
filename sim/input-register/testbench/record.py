"""Append one evidence record for a full 45-point run (used by run.py)."""

from __future__ import annotations

import gzip
import hashlib
import json
import platform
import re
import shutil
from pathlib import Path

import bench
from harness import report

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
ROOT = EXPERIMENT.parent.parent

#: ngspice's batch-mode progress meter; stripped from the retained logs.
PROGRESS = re.compile(r" ?Reference value :\s+[-+0-9.eE]+\r?")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cell(values: dict, key: str) -> str:
    v = values.get(key)
    return f"{v['fail_ns']:+.2f} / {v['pass_ns']:+.2f}" if v else "OPEN"


def _worst(points: dict, constraint: str):
    have = [(p["worst"][constraint]["pass_ns"],
             p["worst"][constraint]["direction"], pid)
            for pid, p in points.items() if constraint in p["worst"]]
    return max(have) if have else None


def write(points: dict, rep: dict, units, build: Path, out: Path, pdk_info):
    git = report.git_provenance(ROOT)
    if git["dirty"]:
        raise SystemExit("commit the bench and design before recording")
    record_id, bundle = report.reserve_record_id(ROOT, EXPERIMENT, git=git)
    snap_dir = EXPERIMENT / "netlist-snapshots"
    snap_dir.mkdir(exist_ok=True)
    snapshot = snap_dir / f"{record_id}.spice"
    shutil.copyfile(build / "input_path.spice", snapshot)

    hashes = {}
    for u in units:
        pid = u["id"]
        shutil.copyfile(build / u["deck"], bundle / u["deck"])
        log = out / pid / "stdout.bin"
        if log.exists():
            text = PROGRESS.sub("", log.read_text(errors="replace"))
            (bundle / f"{pid}.log").write_text(text)
        hashes[pid] = {
            "deck_sha256": sha(bundle / u["deck"]),
            "log_sha256": sha(bundle / f"{pid}.log") if log.exists() else None,
            "raw_stdout_sha256": sha(log) if log.exists() else None}
    # the decks .include the netlist as a sibling, so a replay needs it here
    shutil.copyfile(snapshot, bundle / "input_path.spice")
    with gzip.GzipFile(bundle / "klt-report.json.gz", "wb", mtime=0) as fh:
        fh.write(json.dumps(rep, sort_keys=True).encode())

    env = rep.get("environment", {})
    remote = env.get("remote", {})
    # a split run keeps one block per job under remote.shards[] (or fleet[])
    blocks = remote.get("shards") or remote.get("fleet") or [remote]
    jobs = [b.get("remote") or b for b in blocks]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in [
        ROOT / "design/input_register.sch", ROOT / "design/clock_buffer.sch",
        ROOT / "design/input_path.sch",
        ROOT / "design/netlist/input_path.spice",
        HERE / "bench.py", HERE / "run.py", HERE / "record.py"]}
    data = {
        "record_id": record_id, "git": git, "inputs_sha256": inputs,
        "pdk": {"variant": pdk_info.variant, "version": pdk_info.version},
        "ngspice": env.get("engine_version"),
        "klt_client": env.get("klt_version"),
        "python": platform.python_version(),
        "batch": [{k: j.get(k) for k in
                   ("job_id", "instance_type", "runner_klt_version",
                    "worker_environment")} for j in jobs],
        "conditions": {
            "ramp_ns": bench.RAMP, "grid_ns": bench.STEP,
            "tran_step_ps": bench.TRAN_STEP_PS, "q_load_fF": bench.Q_LOAD_FF,
            "clock_replicas": bench.CLOCK_REPLICAS,
            "rail_band": bench.RAIL_BAND, "clk_q_limit": bench.CLKQ_LIMIT},
        "points": {pid: {k: p[k] for k in
                         ("corner", "temp_c", "vdd", "ref", "values", "worst",
                          "control", "problems")} | hashes[pid]
                   for pid, p in points.items()},
    }

    targets = {"setup": bench.SETUP_TARGET, "hold": bench.HOLD_TARGET}
    misses, rows = [], []
    for pid, p in points.items():
        verdict = []
        for c, limit in targets.items():
            if c not in p["worst"]:
                verdict.append(f"{c} OPEN")
            elif p["worst"][c]["pass_ns"] > limit + 1e-9:
                verdict.append(f"{c} MISS")
                misses.append((pid, c, p["worst"][c]))
        if p["problems"]:
            verdict.append("open results")
        cols = [pid]
        for c in bench.CONSTRAINTS:
            cols += [_cell(p["values"], f"{c} rise"), _cell(p["values"], f"{c} fall")]
        cols.append(", ".join(verdict) or "pass")
        rows.append("| " + " | ".join(cols) + " |")

    open_points = {k: v["problems"] for k, v in points.items() if v["problems"]}
    controls = [ok for p in points.values() for ok in p["control"].values()]
    expected = len(points) * len(bench.CONSTRAINTS) * len(bench.DIRECTIONS)
    data["summary"] = {
        "points": len(points), "open_points": len(open_points),
        "target_misses": len(misses),
        "negative_controls_held": sum(controls),
        "negative_controls_expected": expected}

    lines = [
        f"# input-register characterization {record_id}", "",
        "Pre-layout input-path characterization: one observed register behind "
        "the internal clock buffer with 45 replica registers on the clock net. "
        "No wiring parasitics. This does not close a post-layout spec row.", "",
        "Definitions, loads and criteria: [`../README.md`](../README.md).", "",
        "## Summary", ""]
    for c in bench.CONSTRAINTS:
        w = _worst(points, c)
        label = {"setup": "setup", "hold": "hold",
                 "pw_high": "minimum high pulse width",
                 "pw_low": "minimum low pulse width"}[c]
        if not w:
            lines.append(f"- Worst {label}: OPEN")
            continue
        text = (f"- Worst {label}: **{w[0]:+.2f} ns** at `{w[2]}`, "
                f"D {w[1]}")
        if c in targets:
            margin = targets[c] - w[0]
            text += (f"; target ≤ {targets[c]:.2f} ns, "
                     f"{'met' if margin > -1e-9 else 'MISSED'} "
                     f"(margin {margin:+.2f} ns)")
        lines.append(text)
    lines += [
        f"- PVT points: {len(points)}; with open results: {len(open_points)}; "
        f"target misses: {len(misses)}",
        f"- Negative control: {sum(controls)} of {expected} boundaries rejected "
        "one grid step into the failing region and accepted the adjacent "
        "passing point, on a fresh re-run", ""]
    lines += ["## Misses", ""] + (
        [f"- `{p}` {c}: {w['pass_ns']:+.2f} ns (D {w['direction']})"
         for p, c, w in misses] or ["None."]) + [""]
    lines += ["## Open results", ""] + (
        [f"- `{k}`: {'; '.join(v)}" for k, v in open_points.items()]
        or ["None."]) + [""]
    lines += [
        "## Per-corner brackets (ns, last failing / first passing)", "",
        "| point | setup D↑ | setup D↓ | hold D↑ | hold D↓ | min high D↑ "
        "| min high D↓ | min low D↑ | min low D↓ | verdict |",
        "|" + "---|" * 10, *rows, "",
        "## Reference clock-to-Q and clock insertion delay (ns)", "",
        "| point | clk-Q D↑ | clk-Q D↓ | CLK→CLKI rise |", "|---|---|---|---|"]
    for pid, p in points.items():
        r = p["ref"]
        if len(r) == 2:
            lines.append(
                f"| {pid} | {r['rise']['clk_q_s'] * 1e9:.3f} | "
                f"{r['fall']['clk_q_s'] * 1e9:.3f} | "
                f"{r['rise']['insertion_s'] * 1e9:.3f} |")
    lines += [
        "", "## Provenance", "",
        f"- Commit: `{git['commit']}`",
        f"- PDK: {pdk_info.variant}, {pdk_info.version}",
        f"- Simulator: ngspice {data['ngspice']} on the batch fleet",
        f"- klt client: {data['klt_client']}",
        *[f"- Batch job `{j.get('job_id')}`: {j.get('instance_type')}, runner "
          f"klt {j.get('runner_klt_version')}" for j in jobs],
        *[f"- `{k}` sha256 `{v}`" for k, v in inputs.items()],
        f"- Netlist snapshot: `../netlist-snapshots/{record_id}.spice`",
        f"- Decks, logs (progress meter stripped) and klt report: "
        f"`../corners/{record_id}/`", ""]

    records = EXPERIMENT / "records"
    records.mkdir(exist_ok=True)
    with (records / f"{record_id}.json").open("x") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")
    with (records / f"{record_id}.md").open("x") as fh:
        fh.write("\n".join(lines))
    report.finalize_bundle(bundle)
    print(f"record: {records / (record_id + '.md')}")
