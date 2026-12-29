"""Grade a collected sense-amplifier campaign.

    python3 -m sim.sense_amp.analyze --results results.json.gz --out RECORD_DIR

For every (point, trial) it writes a ``klt yield`` sample set with two
measurements -- the same ``V_OS`` draws against the upper and the lower limit
-- runs the pinned ``klt yield`` on it, and writes ``summary.json`` /
``summary.md``. A draw with no resolved threshold is a ``null`` sample
(counted as errored) and fails its point; if that leaves ``klt yield`` too few
samples, the confidence result is reported unavailable and grading continues.
The required differential uses the measured BL/BLB bracket replays. The
sample and yield files retain the source sweep used by the earlier records.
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


def pin_offset(draw: dict, vdd: float) -> float | None:
    """Interpolate the zero crossing between the two replays at the loaded pins."""
    if not draw["ok"]:
        return None
    pins = draw.get("bracket_pin_v")
    outputs = draw.get("repeat")
    if not isinstance(pins, dict) or not isinstance(outputs, dict):
        return None
    lo, hi = pins.get("lo"), pins.get("hi")
    low_out, high_out = outputs.get("lo"), outputs.get("hi")
    if not all(finite_number(x) for x in (lo, hi, low_out, high_out)):
        return None
    if not -vdd <= lo < hi <= vdd or bench.UNMEASURED in (low_out, high_out):
        return None
    return sa_offset([(lo, low_out), (hi, high_out)], resolve_v=0.9 * vdd).value


def offset_statistics(values: list[float]) -> dict:
    """Signed tails and their approximate 95 % bounds for resolved thresholds."""
    if len(values) < 2:
        return {}
    mean, sigma = statistics.fmean(values), statistics.stdev(values)
    # Normal approximation to the standard error of mean +/- K sigma.
    se = sigma * math.sqrt(1 / len(values) + K * K / (2 * (len(values) - 1)))
    return {"mean_v": mean, "sigma_v": sigma,
            "upper_tail_v": mean + K * sigma, "lower_tail_v": mean - K * sigma,
            "upper_tail_bound95_v": mean + K * sigma + 1.96 * se,
            "lower_tail_bound95_v": mean - K * sigma - 1.96 * se}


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
    out |= offset_statistics(good)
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


def required_differential(group: dict, draws: list[dict]) -> dict:
    """One baseline's signed pin tails plus the reserved overdrive at enable.
    ``margin_v`` uses the point estimate, not the 95 % bound."""
    section, temp_c, vdd = POINTS[group["point"]]
    # Match reduce_group's index order and exclude any unresolved source sweeps.
    ordered = sorted(draws, key=lambda d: d["index"])
    pins = []
    for draw, source in zip(ordered, group["values"], strict=True):
        if source is not None and (pin := pin_offset(draw, vdd)) is not None:
            pins.append(pin)
    grade = "pilot"
    if "pass" in group:
        grade = "pass" if group["pass"] else "fail"
    row = {"point": group["point"], "section": section, "temp_c": temp_c, "vdd": vdd,
           "n": group["n"], "usable": len(pins), "grade": grade,
           "provisional": len(pins) < MIN_DRAWS or len(pins) < group["n"],
           "pos_v": None, "neg_v": None, "pos_bound95_v": None, "neg_bound95_v": None,
           "worst_v": None, "worst_bound95_v": None, "margin_v": None}
    stats = offset_statistics(pins)
    if stats:
        row["pos_v"] = stats["upper_tail_v"] + bench.OVERDRIVE_V
        row["neg_v"] = bench.OVERDRIVE_V - stats["lower_tail_v"]
        row["pos_bound95_v"] = stats["upper_tail_bound95_v"] + bench.OVERDRIVE_V
        row["neg_bound95_v"] = bench.OVERDRIVE_V - stats["lower_tail_bound95_v"]
        row["worst_v"] = max(row["pos_v"], row["neg_v"])
        row["worst_bound95_v"] = max(row["pos_bound95_v"], row["neg_bound95_v"])
        row["margin_v"] = D_MIN_V - row["worst_v"]
    return row


def control_results(groups: list[dict]) -> list[dict]:
    """Compare the matching tail's measured lower bound with K independently
    of sample sufficiency. No bound means the control is indeterminate."""
    rows = []
    for g in groups:
        if g["trial"] == "base":
            continue
        side = "upper" if g["trial"].startswith("minp") else "lower"
        tail = g.get(side, {})
        bound = tail.get("lower_bound")
        rows.append({"point": g["point"], "trial": g["trial"], "tail": side,
                     "tail_v": g.get(f"{side}_tail_v"), "lower_bound": bound,
                     "sample_size": tail.get("sample_size", "pilot"),
                     "fails": bound < K if finite_number(bound) else None})
    return rows


def differential_markdown(rows: list[dict]) -> str:
    complete = sum(not r["provisional"] for r in rows)
    out = ["", f"Bitline difference required at enable by the unmodified pair "
           f"(BL/BLB 6σ tail + {bench.OVERDRIVE_V * 1e3:.0f} mV), "
           f"against the assumed {D_MIN_V * 1e3:.0f} mV.", "",
           f"Baseline coverage is {len(rows)} of {len(POINTS)} points, including {complete} "
           f"with at least {MIN_DRAWS} usable pin thresholds and no missing draws."]
    if complete < len(POINTS):
        out.append("Partial ranking by available estimates only. Pilots and estimates from "
                   "incomplete draws are provisional.")
    else:
        out.append("Worst estimate first.")
    out += ["", "| Point | Section | °C | V | Usable / N | Grade | positive mV (95 % bound) | "
            "negative mV (95 % bound) | margin mV (from the estimate) |",
            "|---|---|---:|---:|---:|---|---|---|---:|"]
    for r in rows:
        prefix = (f"| {r['point']} | {r['section']} | {r['temp_c']:g} | {r['vdd']:.2f} | "
                  f"{r['usable']} / {r['n']} | {r['grade']} |")
        if r["worst_v"] is None:
            out.append(prefix + " unavailable | unavailable | unavailable |")
        else:
            out.append(prefix + f" {r['pos_v'] * 1e3:.2f} ({r['pos_bound95_v'] * 1e3:.2f}) | "
                       f"{r['neg_v'] * 1e3:.2f} ({r['neg_bound95_v'] * 1e3:.2f}) | "
                       f"{r['margin_v'] * 1e3:+.2f} |")
    return "\n".join(out) + "\n"


def markdown(summary: dict) -> str:
    def mv(x, fmt="+.2f"):
        return "-" if x is None else f"{x * 1e3:{fmt}}"

    def stn(t):
        lb = t["lower_bound"]
        if not finite_number(lb):
            return f"- ({t['sample_size']}) indeterminate"
        if lb >= K and t["sample_size"] == "insufficient":
            return f"{lb:.2f} (insufficient) meets bound"
        return f"{lb:.2f} ({t['sample_size']}) {'pass' if t['pass'] else 'FAIL'}"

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
            f"{mv(g.get('sigma_v'), '.2f')} | {mv(g.get('upper_tail_v'))} "
            f"({mv(g.get('upper_tail_bound95_v'))}) | "
            f"{mv(g.get('lower_tail_v'))} ({mv(g.get('lower_tail_bound95_v'))}) | {stn(g['upper'])} | "
            f"{stn(g['lower'])} | {g['wrong_decisions']['pos']}/{g['wrong_decisions']['neg']} | {ps} |")
    pilots = [g for g in summary["groups"] if "upper" not in g]
    if pilots:
        rows += ["", "Pilot trials with too few draws to grade", "",
                 "| Point | Trial | N | unres. | mean mV | sigma mV |", "|---|---|---:|---:|---:|---:|"]
        rows += [f"| {g['point']} | {g['trial']} | {g['n']} | {g['unresolved']} | "
                 f"{mv(g.get('mean_v'))} | {mv(g.get('sigma_v'), '.2f')} |" for g in pilots]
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
    if len({(d["point"], d["trial"], d["index"]) for d in draws}) != len(draws):
        raise ValueError("a draw appears twice across the results files")
    by_group = {}
    for draw in draws:
        by_group.setdefault((draw["point"], draw["trial"]), []).append(draw)
    groups, differentials = [], []
    for (point, trial), samples in sorted(by_group.items()):
        section, temp_c, vdd = POINTS[point]
        group = {"point": point, "trial": trial, **reduce_group(samples, vdd)}
        if group["n"] >= MIN_DRAWS:
            path = args.out / f"samples-{point}-{trial}.json"
            sample_data = sample_set(group["values"], f"{section}_{temp_c:g}c_{vdd:.2f}v")
            path.write_text(json.dumps(sample_data) + "\n")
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
        if trial == "base":
            differentials.append(required_differential(group, samples))
        group.pop("values")
        groups.append(group)
    differentials.sort(key=lambda r: -r["worst_v"] if r["worst_v"] is not None else math.inf)
    terms = {}
    for section, _, _ in POINTS.values():
        off = probes.get(f"probe-{section.removesuffix('_mm')}")
        on = [probes[k] for k in sorted(probes) if k.startswith(f"probe-{section}-")]
        if off and on:
            terms[section] = probe.active_terms(off, on)
    summary = {"tail_limit_v": TAIL_LIMIT_V, "sigma_limit_v": SIGMA_LIMIT_V, "k": K,
               "klt_yield_version": version, "mismatch_terms": terms, "groups": groups,
               "required_differential": differentials,
               "controls": control_results(groups)}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (args.out / "summary.md").write_text(markdown(summary))
    print(markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
