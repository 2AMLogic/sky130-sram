"""Grade a collected sense-amplifier campaign.

    python3 -m sim.sense_amp.analyze --results results.json.gz --out RECORD_DIR

For every (point, trial) it writes a ``klt yield`` sample set with two
measurements -- the same ``V_OS`` draws against the upper and the lower limit
-- runs the pinned ``klt yield`` on it, and writes ``summary.json`` /
``summary.md``. A draw with no resolved threshold is a ``null`` sample
(counted as errored) and fails its point; if that leaves ``klt yield`` too few
samples, the confidence result is reported unavailable and grading continues.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))

from harness.sram_graders import sa_offset  # noqa: E402

try:
    from . import bench, probe
    from .run import POINTS
except ImportError:  # pragma: no cover - run as a script
    from sense_amp import bench, probe
    from sense_amp.run import POINTS

#: D+ and D- are not measured here; the spec's required minimum is assumed.
D_MIN_V = 0.100
TAIL_LIMIT_V = round(min(0.100, D_MIN_V - 0.010), 6)
SIGMA_LIMIT_V = 0.015
K = 6.0
MIN_DRAWS = 200
CI_HALFWIDTH = 0.01
# The check times the DOUT crossing from 50% SAE and reads its final level at T_SAMPLE.
DECISION_WINDOW_S = bench.T_SAMPLE - (bench.T_SAE_TEST + bench.SAE_EDGE_S / 2)


def offset(draw: dict, vdd: float) -> float | None:
    """The draw's signed threshold in volts, or ``None`` if unresolved."""
    if not draw["ok"]:
        return None
    grade = sa_offset([tuple(s) for s in draw["sweep"]], resolve_v=0.9 * vdd)
    return grade.value


def finite_number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def measured_span(check: dict) -> tuple[float, float] | None:
    """The measured interval, including out-of-limit spans for the range report."""
    span = check.get("overdrive_v")
    if not isinstance(span, (list, tuple)) or len(span) != 2:
        return None
    lo, hi = span
    if not (finite_number(lo) and finite_number(hi) and lo <= hi):
        return None
    return lo, hi


def failure(draw: dict, value: float | None, check: dict,
            span: tuple[float, float] | None) -> str | None:
    """Why this polarity of the draw failed, or ``None`` if it passed."""
    if value is None:
        reason = draw.get("reason", "")
        if reason.startswith("threshold"):
            return "no_threshold"
        return "mismatch_changed" if reason.startswith("mismatch") else "missing_measurement"
    # The archived v6 "ok" flag describes a source-driven check.
    if check.get("overdrive_v") is None:
        return "missing_measurement"
    if span is None or not (0 < span[0] and span[1] <= bench.OVERDRIVE_V):
        return "invalid_span"
    time = check.get("decision_s")
    if not finite_number(time):
        return "missing_measurement"
    if check.get("ok") is not True or not 0 < time <= DECISION_WINDOW_S:
        return "transition"
    return None


def reduce_group(draws: list[dict], vdd: float) -> dict:
    """Statistics of one (point, trial); no confidence gate."""
    draws = sorted(draws, key=lambda d: d["index"])
    values = [offset(d, vdd) for d in draws]
    good = [v for v in values if v is not None]
    out = {"n": len(draws), "unresolved": len(draws) - len(good), "values": values}
    out.update(wrong_decisions={}, failed_draws={}, overdrive_range_v={}, worst_decision_s={})
    for pol in ("pos", "neg"):
        failures: dict[str, list[int]] = {}
        spans, times = [], []
        for draw, value in zip(draws, values):
            check = draw.get("checks", {}).get(pol) or {}
            span = measured_span(check)
            if value is not None and span is not None:
                spans.append(span)
            kind = failure(draw, value, check, span)
            if kind:
                failures.setdefault(kind, []).append(draw["index"])
            else:
                times.append(check["decision_s"])
        out["wrong_decisions"][pol] = len(draws) - len(times)
        out["failed_draws"][pol] = failures
        out["overdrive_range_v"][pol] = ([min(s[0] for s in spans), max(s[1] for s in spans)]
                                         if spans else None)
        out["worst_decision_s"][pol] = max(times, default=None)
    out["bracket_width_v"] = max((d["bracket"][1] - d["bracket"][0]
                                  for d in draws if d["ok"]), default=None)
    if len(good) > 1:
        mean, sigma = statistics.fmean(good), statistics.stdev(good)
        # Normal approximation to the standard error of mean +/- K sigma.
        se = sigma * math.sqrt(1 / len(good) + K * K / (2 * (len(good) - 1)))
        out |= {"mean_v": mean, "sigma_v": sigma,
                "upper_tail_v": mean + K * sigma, "lower_tail_v": mean - K * sigma,
                "upper_tail_bound95_v": mean + K * sigma + 1.96 * se,
                "lower_tail_bound95_v": mean - K * sigma - 1.96 * se}
    return out


def sample_set(values: list, corner_id: str) -> dict:
    measurements = []
    for name, limit in (("vos_upper", {"max": TAIL_LIMIT_V}),
                        ("vos_lower", {"min": -TAIL_LIMIT_V})):
        measurements.append({
            "name": name, "unit": "V", "samples": values,
            "sample_corners": [corner_id] * len(values), "source_corners": [corner_id],
            "limits": {**limit, "target_sigma": K, "target_sigma_scope": "per_corner"},
        })
    return {"measurements": measurements}


def klt_yield(path: Path, version: str) -> dict:
    proc = subprocess.run(
        ["uvx", "--from", f"klayout-tools[yield]=={version}", "klt", "yield", path.name,
         "--min-samples", str(MIN_DRAWS), "--target-ci-halfwidth", str(CI_HALFWIDTH),
         "--format", "json"],
        cwd=path.parent, capture_output=True, text=True)
    try:
        report = json.loads(proc.stdout)
        report["measurements"]
    except (json.JSONDecodeError, KeyError) as exc:
        raise RuntimeError(f"klt yield failed on {path}: {proc.stderr[-800:]}") from exc
    return report


def tail_verdict(measurement: dict) -> dict:
    target = measurement.get("sigma_target") or {}
    size = measurement.get("sample_size") or {}
    return {"sigma_to_spec": target.get("sigma_to_spec"),
            "lower_bound": target.get("lower_bound"),
            "sample_size": size.get("verdict"),
            "pass": target.get("met") is True and size.get("verdict") == "sufficient"}


def unavailable(reason: str) -> dict:
    return {"sigma_to_spec": None, "lower_bound": None, "sample_size": "unavailable",
            "pass": False, "error": reason}


def point_passes(g: dict) -> bool:
    return (g["n"] >= MIN_DRAWS and g["unresolved"] == 0
            and not any(g["wrong_decisions"].values())
            and g["sigma_v"] <= SIGMA_LIMIT_V
            and g["upper"]["pass"] and g["lower"]["pass"])


def required_differential(groups: list[dict]) -> list[dict]:
    """Per baseline point, the bitline difference each polarity needs at enable:
    the six-sigma tail plus the reserved overdrive. Worst point first.
    ``margin_v`` uses the point estimate, not the 95 % bound."""
    rows = []
    for g in groups:
        if g["trial"] != "base" or "upper_tail_v" not in g:
            continue
        section, temp_c, vdd = POINTS[g["point"]]
        row = {"point": g["point"], "section": section, "temp_c": temp_c, "vdd": vdd,
               "pos_v": g["upper_tail_v"] + bench.OVERDRIVE_V,
               "neg_v": bench.OVERDRIVE_V - g["lower_tail_v"],
               "pos_bound95_v": g["upper_tail_bound95_v"] + bench.OVERDRIVE_V,
               "neg_bound95_v": bench.OVERDRIVE_V - g["lower_tail_bound95_v"]}
        row["worst_v"] = max(row["pos_v"], row["neg_v"])
        row["worst_bound95_v"] = max(row["pos_bound95_v"], row["neg_bound95_v"])
        row["margin_v"] = D_MIN_V - row["worst_v"]
        rows.append(row)
    return sorted(rows, key=lambda r: -r["worst_v"])


def control_results(groups: list[dict]) -> list[dict]:
    """Whether each narrowed-input trial fails its matching tail gate
    (``minp`` the upper tail, ``minn`` the lower)."""
    rows = []
    for g in groups:
        if g["trial"] == "base" or "upper" not in g:
            continue
        side = "upper" if g["trial"].startswith("minp") else "lower"
        rows.append({"point": g["point"], "trial": g["trial"], "tail": side,
                     "tail_v": g.get(f"{side}_tail_v"), "lower_bound": g[side]["lower_bound"],
                     "sample_size": g[side]["sample_size"], "fails": not g[side]["pass"]})
    return rows


def differential_markdown(rows: list[dict]) -> str:
    out = ["", f"Bitline difference required at enable by the unmodified pair (6σ tail + "
           f"{bench.OVERDRIVE_V * 1e3:.0f} mV), against the assumed {D_MIN_V * 1e3:.0f} mV, "
           "worst point first:", "",
           "| Point | Section | °C | V | positive mV (95 % bound) | negative mV (95 % bound) | "
           "margin mV (from the estimate) |", "|---|---|---:|---:|---|---|---:|"]
    for r in rows:
        out.append(f"| {r['point']} | {r['section']} | {r['temp_c']:g} | {r['vdd']:.2f} | "
                   f"{r['pos_v'] * 1e3:.2f} ({r['pos_bound95_v'] * 1e3:.2f}) | "
                   f"{r['neg_v'] * 1e3:.2f} ({r['neg_bound95_v'] * 1e3:.2f}) | "
                   f"{r['margin_v'] * 1e3:+.2f} |")
    return "\n".join(out) + "\n"


def markdown(summary: dict) -> str:
    def mv(x):
        return "-" if x is None else f"{x * 1e3:+.2f}"

    def stn(t):
        lb = t["lower_bound"]
        lb = "-" if lb is None else f"{lb:.2f}"
        return f"{lb} ({t['sample_size']}) {'pass' if t['pass'] else 'FAIL'}"

    rows = ["| Point | Trial | N | unres. | mean mV | sigma mV | +6σ mV (95 % bound) | "
            "−6σ mV (95 % bound) | upper: σ-to-spec lower bound | lower: σ-to-spec lower bound | "
            "wrong +/− | worst decision +/− ps |",
            "|---|---|---:|---:|---:|---:|---|---|---|---|---|---|"]
    for g in summary["groups"]:
        if "upper" not in g:
            continue
        t = g["worst_decision_s"]
        ps = "/".join("-" if t[p] is None else f"{t[p] * 1e12:.0f}" for p in ("pos", "neg"))
        rows.append(
            f"| {g['point']} | {g['trial']} | {g['n']} | {g['unresolved']} | {mv(g.get('mean_v'))} | "
            f"{g.get('sigma_v', 0) * 1e3:.2f} | {mv(g.get('upper_tail_v'))} "
            f"({mv(g.get('upper_tail_bound95_v'))}) | "
            f"{mv(g.get('lower_tail_v'))} ({mv(g.get('lower_tail_bound95_v'))}) | {stn(g['upper'])} | "
            f"{stn(g['lower'])} | {g['wrong_decisions']['pos']}/{g['wrong_decisions']['neg']} | {ps} |")
    pilots = [g for g in summary["groups"] if "upper" not in g]
    if pilots:
        rows += ["", "Sizing pilots for the negative control (too few draws to grade):", "",
                 "| Point | Trial | N | unres. | mean mV | sigma mV |", "|---|---|---:|---:|---:|---:|"]
        rows += [f"| {g['point']} | {g['trial']} | {g['n']} | {g['unresolved']} | "
                 f"{mv(g.get('mean_v'))} | {g.get('sigma_v', 0) * 1e3:.2f} |" for g in pilots]
    rows += ["", "Decision checks by polarity (overdrive at `BL`/`BLB` against every threshold "
             "in the pin bracket; failures by cause):", "",
             "| Point | Trial | Polarity | overdrive mV | failed | causes |",
             "|---|---|---|---|---:|---|"]
    for g in summary["groups"]:
        for pol in ("pos", "neg"):
            span = g["overdrive_range_v"][pol]
            span = "-" if span is None else f"{span[0] * 1e3:.3f} to {span[1] * 1e3:.3f}"
            causes = ", ".join(f"{k} {len(v)}" for k, v in sorted(g["failed_draws"][pol].items()))
            rows.append(f"| {g['point']} | {g['trial']} | {pol} | {span} | "
                        f"{g['wrong_decisions'][pol]} | {causes or '-'} |")
    rows += ["", "Active mismatch terms (`showmod`, parameters that move off the mismatch-off "
             "section or between two seeds):", ""]
    for section, terms in summary["mismatch_terms"].items():
        for label, names in terms.items():
            rows.append(f"- `{section}` {label}: {', '.join(f'`{n}`' for n in names) or 'none'}")
    out = "\n".join(rows) + "\n"
    if summary.get("required_differential"):
        out += differential_markdown(summary["required_differential"])
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", type=Path, required=True, action="append")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    version = (REPO / "signoff" / "klt-version").read_text().strip()
    draws, probes = [], {}
    for path in args.results:
        data = json.loads(gzip.decompress(path.read_bytes()))
        draws += data["draws"]
        probes |= data["probes"]
    keys = sorted({(d["point"], d["trial"]) for d in draws})
    if len({(d["point"], d["trial"], d["index"]) for d in draws}) != len(draws):
        raise ValueError("a draw appears twice across the results files")
    groups = []
    for point, trial in keys:
        section, temp_c, vdd = POINTS[point]
        group = reduce_group([d for d in draws if (d["point"], d["trial"]) == (point, trial)], vdd)
        values = group.pop("values")
        group = {"point": point, "trial": trial, **group}
        if group["n"] >= MIN_DRAWS:
            path = args.out / f"samples-{point}-{trial}.json"
            path.write_text(json.dumps(sample_set(values, f"{section}_{temp_c:g}c_{vdd:.2f}v")) + "\n")
            try:
                report = klt_yield(path, version)
            except RuntimeError as exc:
                if not group["unresolved"]:
                    raise           # a tool failure, not a failed point
                reason = f"{group['unresolved']} unresolved draw(s): {exc}"
                group["upper"], group["lower"] = unavailable(reason), unavailable(reason)
            else:
                (args.out / f"yield-{point}-{trial}.json").write_text(
                    json.dumps(report, indent=1) + "\n")
                by_name = {m["name"]: m for m in report["measurements"]}
                group["upper"] = tail_verdict(by_name["vos_upper"])
                group["lower"] = tail_verdict(by_name["vos_lower"])
            group["pass"] = point_passes(group)
        groups.append(group)
    terms = {}
    for section, _, _ in POINTS.values():
        off = probes.get(f"probe-{section.removesuffix('_mm')}")
        on = [probes[k] for k in sorted(probes) if k.startswith(f"probe-{section}-")]
        if off and on:
            terms[section] = probe.active_terms(off, on)
    summary = {"tail_limit_v": TAIL_LIMIT_V, "sigma_limit_v": SIGMA_LIMIT_V, "k": K,
               "klt_yield_version": version, "mismatch_terms": terms, "groups": groups,
               "required_differential": required_differential(groups),
               "controls": control_results(groups)}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (args.out / "summary.md").write_text(markdown(summary))
    print(markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
