"""Sense-amplifier offset campaign: compose the deck list, collect the results.

    python3 -m sim.sense_amp.run build --out DIR --all-points --trial base:200 --trial minp@0.10:200
    python3 -m sim.sense_amp.run build --out DIR --point nom --probe
    klt sim DIR/request.json --wait-for-capacity 600 --require-pdk-match \\
        --max-units-per-job 200 -o DIR/out --report-out DIR/report.json
    python3 -m sim.sense_amp.run collect --dir DIR --out results.json.gz

A trial is ``base`` (the pair as drawn) or ``<device>@<fraction>`` (that input
device narrowed by the fraction of its width -- the negative control), followed
by ``:<draws>``. ``build`` has no default point set: name each with ``--point``,
or pass ``--all-points``. Draw ``i`` of a point uses the same seed in every trial.
The grid runs on the batch fleet (``klt sim`` deck list), never here.

The ``showmod`` probe is its own run (``build --probe``, no trials). A graded
build (200 draws or more) requires its collected result (``--probe-results``),
so no graded draw is dispatched before the mismatch terms are verified.
A build directory is used once, and each log must name the deck it came from.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM_DIR = HERE.parent
sys.path.insert(0, str(SIM_DIR))

from harness.montecarlo import make_plan  # noqa: E402
from harness.pdk import load_config  # noqa: E402

try:
    from . import bench, probe
except ImportError:  # pragma: no cover - run as a script
    from sense_amp import bench, probe

#: The fleet worker expands $PDK_ROOT; the deck is shipped byte for byte.
MODEL_LIB = "$PDK_ROOT/sky130A/libs.tech/ngspice/sky130.lib.spice"

#: label -> (library section, temperature C, supply V)
POINTS = {"nom": ("tt_mm", 25.0, 1.80), "slow": ("ss_mm", 125.0, 1.62)}
# The spec's 20 statistical extremes; ss / 125 C / 1.62 V is "slow" above. The
# two labels above stay, so their decks and recorded digests do not change.
POINTS |= {
    f"{process}_{t_label}_{v_label}": (f"{process}_mm", temp_c, vdd)
    for process in ("tt", "ss", "ff", "sf", "fs")
    for t_label, temp_c in (("m40", -40.0), ("125", 125.0))
    for v_label, vdd in (("162", 1.62), ("195", 1.95))
    if (process, temp_c, vdd) != ("ss", 125.0, 1.62)
}
NOMINAL_WIDTH_UM = 8.0
PROBE_SEEDS = (101, 102)
GRADED_DRAWS = 200


def parse_trial(text: str) -> tuple[str, dict[str, float] | None, int]:
    """``base:200`` or ``minp@0.10:200`` -> (name, width overrides, draws)."""
    m = re.fullmatch(r"(base|(minp|minn)@(0\.\d+)):(\d+)", text)
    if not m:
        raise ValueError(f"bad trial {text!r}")
    if m[1] == "base":
        return "base", None, int(m[4])
    fraction = float(m[3])
    name = f"{m[2]}-{round(fraction * 100):02d}"
    return name, {m[2]: round(NOMINAL_WIDTH_UM * (1 - fraction), 4)}, int(m[4])


def plan(point: str, n: int):
    section, temp_c, vdd = POINTS[point]
    return make_plan(load_config(SIM_DIR), n=n, pilot=True,
                     corner=section, temp_c=temp_c, vdd=vdd)


def sections(points: list[str]) -> list[str]:
    """The library sections of ``points``, once each, in order."""
    return list(dict.fromkeys(POINTS[p][0] for p in points))


def verify_probe(path: Path, points: list[str] | None = None) -> None:
    """Require a collected probe showing moving terms in every geometry."""
    probes = json.loads(gzip.decompress(path.read_bytes()))["probes"]
    for section in sections(points or list(POINTS)):
        off = probes.get(f"probe-{section.removesuffix('_mm')}")
        on = [probes.get(f"probe-{section}-{seed}") for seed in PROBE_SEEDS]
        labels = {label for label, _, _ in probe.GEOMETRIES}
        if not off or not all(on) or any(set(p) != labels for p in (off, *on)):
            raise ValueError(f"{path}: incomplete showmod probe for {section}")
        silent = [g for g, names in probe.active_terms(off, on).items() if "vth0" not in names]
        if silent:
            raise ValueError(f"{path}: {section}: no vth0 mismatch on {silent}")


def write_deck(out: Path, decks: list[dict], unit: str, text: str) -> None:
    """Write one deck and append its entry in batch order."""
    path = f"decks/{unit}.spice"
    (out / path).write_text(text)
    decks.append({"id": unit, "deck": path, "timeout_s": 600})


def write_request(out: Path, decks: list[dict]) -> None:
    request = {
        "backend": "batch",
        "models": {"pdk": "sky130A"},
        "decks": decks,
        "options": {"max_workers": 8},
        "batch": {"job_timeout_s": 3500, "poll_timeout_s": 4200},
    }
    (out / "request.json").write_text(json.dumps(request, indent=1) + "\n")


def build(out: Path, trials: list[str], with_probe: bool, points: list[str],
          probe_results: Path | None = None) -> int:
    if not points:
        raise ValueError("name the points to build")
    if len(set(points)) != len(points):
        raise ValueError("select each --point only once")
    if bool(trials) == with_probe:
        raise ValueError("build either the probe or trials, never both")
    if any(parse_trial(t)[2] >= GRADED_DRAWS for t in trials):
        if probe_results is None:
            raise ValueError("a graded build needs --probe-results")
        verify_probe(probe_results, points)
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty; each build uses a new directory")
    out.mkdir(parents=True, exist_ok=True)
    (out / "decks").mkdir()
    netlist = bench.NETLIST.read_text()
    decks = []

    for spec in trials:
        name, widths, n = parse_trial(spec)
        for point in points:
            section, temp_c, vdd = POINTS[point]
            p = plan(point, n)
            for i in range(n):
                text = bench.compose(netlist, model_lib=MODEL_LIB, section=section,
                                     temp_c=temp_c, vdd=vdd, seed=p.seed(i), widths=widths)
                write_deck(out, decks, f"{point}-{name}-{i:03d}", text)
    if with_probe:
        for section in sections(points):
            off = section.removesuffix("_mm")
            text = probe.compose(model_lib=MODEL_LIB, section=off, seed=PROBE_SEEDS[0])
            write_deck(out, decks, f"probe-{off}", bench.seal(text))
            for seed in PROBE_SEEDS:
                text = probe.compose(model_lib=MODEL_LIB, section=section, seed=seed)
                write_deck(out, decks, f"probe-{section}-{seed}", bench.seal(text))
    write_request(out, decks)
    print(f"{len(decks)} decks -> {out / 'request.json'}")
    return 0


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def public_environment(report: dict) -> dict:
    """The report's tool and worker identity, without fleet account details
    (bucket names, instance ids) or host paths."""
    env = report.get("environment", {})
    keep = {k: env.get(k) for k in ("engine", "engine_version", "engine_build",
                                    "klt_version", "max_workers")}
    remote = env.get("remote") or {}
    jobs = remote.get("fleet") or [remote]
    keep["jobs"] = [{k: j.get(k) for k in ("job_id", "state", "runner_klt_version")}
                    for j in jobs if j]
    worker = remote.get("worker_environment") or {}
    keep["worker_pdk"] = (worker.get("pdk") or {}).get("stamp_text")
    keep["pdk_stamp_comparison"] = worker.get("pdk_stamp_comparison")
    return keep


def collect(directory: Path, out: Path, skip_unrun: bool = False) -> int:
    """Reduce every unit's stdout under ``DIR/out`` to one compact record. A
    draw with no log or no resolved threshold is kept and marked failed.
    ``skip_unrun`` (for a run stopped part way, never for a graded one) leaves
    out the units that never ran."""
    request = json.loads((directory / "request.json").read_text())
    path = directory / "report.json"      # absent when the run was stopped part way
    report = json.loads(path.read_text()) if path.is_file() else {}
    draws, probes = [], {}
    for entry in request["decks"]:
        unit = entry["id"]
        deck = (directory / entry["deck"]).read_bytes()
        stdout = directory / "out" / unit / "stdout.bin"
        if skip_unrun and not stdout.is_file():
            continue                      # never ran: absent from a partial record
        log = stdout.read_text(errors="replace") if stdout.is_file() else ""
        bound = bench.ran_this_deck(deck.decode(), log)
        if unit.startswith("probe-"):
            probes[unit] = probe.parse(log) if bound else {}
            continue
        point, trial, index = re.fullmatch(r"(\w+?)-(base|min[pn]-\d+)-(\d+)", unit).groups()
        section, temp_c, vdd = POINTS[point]
        result = bench.parse(log, vdd)
        if log and not bound:
            result |= {"ok": False, "reason": "log is not from this deck"}
        seed = int(re.search(rb"^\.options seed=(\d+)", deck, re.M)[1])
        draws.append({"point": point, "trial": trial, "index": int(index), "seed": seed,
                      "deck_sha256": sha256(deck), **result})
    data = {"environment": public_environment(report), "request_decks": len(request["decks"]),
            "skipped_unrun": skip_unrun, "draws": draws, "probes": probes}
    out.write_bytes(gzip.compress((json.dumps(data, separators=(",", ":"), sort_keys=True)
                                   + "\n").encode(), mtime=0))
    bad = [d for d in draws if not d["ok"]]
    print(f"{len(draws)} draws, {len(bad)} failed, {len(probes)} probes -> {out}")
    for d in bad[:5]:
        print("  ", d["point"], d["trial"], d["index"], d.get("reason"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--trial", action="append", default=[])
    b.add_argument("--probe", action="store_true")
    b.add_argument("--probe-results", type=Path)
    which = b.add_mutually_exclusive_group(required=True)
    which.add_argument("--point", action="append", choices=list(POINTS), help="repeatable")
    which.add_argument("--all-points", dest="point", action="store_const", const=list(POINTS),
                       help=f"all {len(POINTS)} sense points")
    c = sub.add_parser("collect")
    c.add_argument("--dir", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--skip-unrun", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "build":
        try:
            return build(args.out, args.trial, args.probe, args.point, args.probe_results)
        except ValueError as exc:
            b.error(str(exc))
    return collect(args.dir, args.out, args.skip_unrun)


if __name__ == "__main__":
    raise SystemExit(main())
