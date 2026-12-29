"""Grade ngspice samples from the row decoder and render the evidence record."""

from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import groupby, pairwise
import json
import math

from harness import corners, pdk
from harness.sram_graders import crossings

NS = 1e-9
ROWS = 128
MIN_WIDTH_NS = 2.0


def timing_grid(config):
    axes = corners.pvt_axes(pdk.read_config(config))
    return corners.build_grid(corners.resolve_corners(axes.process_corners), axes.temperatures_c,
                              corners.supply_points(axes.nominal_supply_v, axes.supply_tolerance))


def read_traces(path, signals):
    with path.open() as src:
        header = src.readline().split()[1:]  # independent variable, then saved vectors
        if header != [f"v({s})" for s in signals]:
            raise ValueError(f"{path}: unexpected waveform columns")
        rows = [tuple(map(float, line.split())) for line in src]
    if not rows or any(len(row) != len(signals) + 1 or not all(map(math.isfinite, row)) for row in rows):
        raise ValueError(f"{path}: empty, ragged or nonfinite waveform")
    axis, *columns = zip(*rows, strict=True)
    return axis, dict(zip(signals, columns, strict=True))


def grade_logic(case, path):
    rail = case["vdd"]
    _, cols = read_traces(path, ["code", "en"] + [f"far{i}" for i in range(ROWS)])
    states = list(zip(cols["code"], cols["en"], strict=True))
    expected = {(address, en) for address in range(ROWS) for en in (0, rail)}
    if len(states) != len(expected) or set(states) != expected:
        raise ValueError(f"{path}: incomplete address/enable sweep")
    bad = {"enabled": [], "disabled": []}
    for sample, (address, en) in enumerate(states):
        levels = [cols[f"far{i}"][sample] for i in range(ROWS)]
        on = [i for i, v in enumerate(levels) if v >= 0.8 * rail]
        off = [i for i, v in enumerate(levels) if v <= 0.2 * rail]
        wanted = [int(address)] if en else []
        if on != wanted or len(off) + len(on) != ROWS:
            bad["enabled" if en else "disabled"].append({"address": int(address), "high": on})
    return bad


def tran(case, path, outputs):
    times, cols = read_traces(path, ["en", *outputs])
    end = len(case["addresses"]) * 10 * NS
    if (times[0] != 0 or not math.isclose(times[-1], end, rel_tol=1e-10)
            or any(b <= a for a, b in pairwise(times))):
        raise ValueError(f"{path}: incomplete or unordered transient")
    return times, cols


def grade_timing(case, path):
    addresses = case["addresses"]
    times, cols = tran(case, path, [f"far{i}" for i in addresses])
    pulses = []
    for cycle, address in enumerate(addresses):
        def edge(node, fraction, direction):
            hits = crossings(zip(times, cols[node]), fraction * case["vdd"], direction,
                             cycle * 10 * NS, (cycle + 1) * 10 * NS)
            if len(hits) != 1:
                raise ValueError(f"{path}: expected one {node} {fraction:g} {direction} edge, found {hits}")
            return hits[0] / NS

        launch = edge("en", 0.5, "rising")
        width = edge("en", 0.5, "falling") - launch
        if not math.isclose(width, case["enable_width_ns"], abs_tol=1e-6):
            raise ValueError(f"{path}: wrong enable width {width:g} ns")
        node = f"far{address}"
        r20, r50, r80 = [edge(node, f, "rising") for f in (0.2, 0.5, 0.8)]
        f80, f50, f20 = [edge(node, f, "falling") for f in (0.8, 0.5, 0.2)]
        if not launch < r50 or not r20 < r50 < r80 < f80 < f50 < f20:
            raise ValueError(f"{path}: response edge order on {node}")
        pulse_ns = f50 - r50
        pulses.append(dict(row=address, delay=r50 - launch, rise=r80 - r20, fall=f20 - f80,
                           width=pulse_ns, width_pass=pulse_ns >= MIN_WIDTH_NS))
    return pulses


def peak_between(times, volts, start, end):
    """Maximum of the piecewise-linear trace over the closed interval."""
    def at(t):
        hi = bisect_left(times, t)
        if hi == len(times) or times[hi] == t or hi == 0:
            return volts[min(hi, len(times) - 1)]
        frac = (t - times[hi-1]) / (times[hi] - times[hi-1])
        return volts[hi-1] + frac * (volts[hi] - volts[hi-1])

    inside = volts[bisect_right(times, start):bisect_left(times, end)]
    return max(at(start), at(end), max(inside, default=-math.inf))


def grade_overlap(case, path):
    addresses = case["addresses"]
    outputs = [f"{end}{row}" for end in ("near", "far") for row in range(ROWS)]
    times, cols = tran(case, path, outputs)
    rail = case["vdd"]
    earliest = [math.inf] * len(addresses)
    latest = [-math.inf] * len(addresses)
    peak = (-math.inf, "")
    for row in range(ROWS):
        slots = [i for i, a in enumerate(addresses) if a == row]
        for end in ("near", "far"):
            node = f"{end}{row}"
            v = cols[node]
            curve = list(zip(times, v))
            rises = crossings(curve, rail / 2, "rising")
            falls = crossings(curve, rail / 2, "falling")
            if len(rises) != len(slots) or len(falls) != len(slots) or max(v[0], v[-1]) >= rail / 2:
                raise ValueError(f"{path}: unexpected pulse count or endpoint on {node}")
            last = times[0]
            for cycle, up, down in zip(slots, rises, falls, strict=True):
                if not cycle * 10 * NS < up < down < (cycle + 1) * 10 * NS:
                    raise ValueError(f"{path}: unexpected {node} pulse time in cycle {cycle}")
                earliest[cycle] = min(earliest[cycle], up)
                latest[cycle] = max(latest[cycle], down)
                # Only the addressed WL can be asserted from the start of EN's
                # ramp until the next address starts changing.
                peak = max(peak, (peak_between(times, v, last, (10*cycle + 1)*NS), node))
                last = (10*cycle + 7) * NS
            peak = max(peak, (peak_between(times, v, last, times[-1]), node))
    gaps = [(up - down) / NS for down, up in zip(latest[:-1], earliest[1:], strict=True)]
    old = max((peak_between(times, cols[f"far{old_row}"], earliest[i], latest[i]), old_row)
              for i, old_row in enumerate(addresses[:-1], 1))
    return {"min_gap_ns": min(gaps), "deselected_peak_v": peak[0], "peak_node": peak[1],
            "previous_far_peak_v": old[0], "previous_row": old[1],
            "pass": min(gaps) > 0 and peak[0] < rail / 2}


def grade_campaign(work):
    cases = json.loads((work / "cases.json").read_text())
    transport = json.loads((work / "transport.json").read_text())
    units = transport["units"]
    errors = []
    if (transport["status"] != "pass" or any(u["status"] != "pass" for u in units)
            or Counter(u["id"] for u in units) != Counter(c["id"] for c in cases)):
        errors.append("klt returned failed, missing or unexpected simulations")
    # Check actual PVT identities as well as the number of jobs.
    matrix = {(p.corner.name, p.temp_c, p.vdd) for p in timing_grid(work / "pdk.json")}
    if len(matrix) != 45:
        raise ValueError("the row-path experiment requires the full 45-point PVT matrix")
    expected = {"timing": matrix, "overlap": {("ss", 125, 1.62), ("ff", -40, 1.95)},
                **{kind: {("tt", 25, 1.8)} for kind in ("logic", "miswire", "short")}}
    required = [(kind, *point) for kind, points in expected.items() for point in points]
    if Counter((c["kind"], c["corner"], c["temp_c"], c["vdd"]) for c in cases) != Counter(required):
        errors.append("incomplete or unexpected experiment matrix")
    result = {"timing": [], "overlap": {}, "env": transport["environment"],
              "source": json.loads((work / "provenance.json").read_text())}
    for case in cases:
        path = work / "out" / case["id"] / "waves.dat"
        kind = case["kind"]
        try:
            if kind in ("logic", "miswire"):
                result[kind] = grade_logic(case, path)
            elif kind == "overlap":
                result[kind][case["corner_id"]] = grade_overlap(case, path)
            else:
                pulses = grade_timing(case, path)
                if kind == "short":
                    result["short"] = pulses
                else:
                    result["timing"].extend(dict(corner=case["corner_id"], **p) for p in pulses)
        except (ValueError, OSError) as exc:
            errors.append(f"{case['id']}: {exc}")
    result["errors"] = errors
    result["pass"] = (not errors and all(p["width_pass"] for p in result["timing"])
                      and all(not p["width_pass"] for p in result["short"])
                      and not any(result["logic"].values()) and all(result["miswire"].values())
                      and all(check["pass"] for check in result["overlap"].values()))
    return result


def render_record(result):
    if result["errors"]:
        lines = ["# Row decoder pre-layout characterization", "", "**FAIL**", ""]
        lines.extend(f"- {error}" for error in result["errors"])
        return "\n".join(lines) + "\n"
    worst = max(result["timing"], key=lambda p: p["delay"])
    shortest = min(result["timing"], key=lambda p: p["width"])
    env, source = result["env"], result["source"]
    revision = source["git"]["commit"] + (" (modified checkout)" if source["git"]["dirty"] else "")
    lines = [
        "# Row decoder pre-layout characterization", "",
        f"**{'PASS' if result['pass'] else 'FAIL'}** on the [word-line bench](../README.md). "
        f"The longest measured EN-to-far-gate delay was {worst['delay']:.4f} ns "
        f"at `{worst['corner']}` on WL{worst['row']}, or **{worst['delay']/5*100:.2f}% "
        "of the 5.0 ns access budget**. CLK-to-EN and the downstream read path are outside this measurement.",
        f"The shortest far-end pulse was **{shortest['width']:.4f} ns** at "
        f"`{shortest['corner']}` on WL{shortest['row']}.", "",
        "Each row has 128 access gates and an estimated 256 µm met2 strap. The bench includes "
        "65 fF per bitline and models capacitive loading only. Full-macro spec rows remain open.", "",
        f"Source `{revision}` · {source['variant']} `{source['pdk']}` · "
        f"ngspice {env['engine_version']} · klt {env['klt_version']}.", "",
        "## Timing", "",
        "Two 10 ns cycles select WL0 then WL127. EN is 4.0 ns wide at half rail. "
        "All EN and switching address ramps are 0.282 ns (20–80%). Delay and pulse width use "
        "50% VDD. Rise and fall use 20–80% and 80–20% at the last cell's gate. "
        "Each row gives the larger delay and slews and the smaller pulse width of the two cycles.", "",
        "| Process / °C / V | Delay (ns) | Rise (ns) | Fall (ns) | Pulse (ns) |",
        "|---|---:|---:|---:|---:|",
    ]
    for corner, it in groupby(result["timing"], key=lambda p: p["corner"]):
        pulses = list(it)
        values = [max(p[k] for p in pulses) for k in ("delay", "rise", "fall")]
        values.append(min(p["width"] for p in pulses))
        lines.append(f"| `{corner}` | " + " | ".join(f"{v:.4f}" for v in values) + " |")
    lines.extend(["", "## Address changes", "",
                  "All 128 driver pins and far-end taps were checked at 50% VDD. "
                  "The gap runs from the later falling crossing on the old row to the earlier rising "
                  "crossing on the next. The last column measures the previous far gate while the next "
                  "word line is asserted.", "",
                  "| Corner | Min gap (ns) | Peak on any deselected line (V) | Previous far gate peak (V) |",
                  "|---|---:|---:|---:|"])
    for corner, v in result["overlap"].items():
        lines.append(f"| `{corner}` | {v['min_gap_ns']:.4f} | {v['deselected_peak_v']:.6g} "
                     f"({v['peak_node']}) | {v['previous_far_peak_v']:.6g} (WL{v['previous_row']}) |")
    lines.extend(["", "## Functional checks and negative controls", "",
                  "At tt / 25 °C / 1.80 V the DC sweep checks all 128 outputs for every address, "
                  "both enabled and disabled. High is ≥80% VDD and low is ≤20% VDD.", ""])
    for key, title in (("logic", "Derived netlist"), ("miswire", "Bank input stuck high on WL0")):
        checks = result[key]
        lines.append(f"- {title} had {len(checks['enabled'])} enabled and {len(checks['disabled'])} "
                     "disabled address failures.")
        for label, bad in checks.items():
            if bad:
                ex = bad[0]
                lines.append(f"  - With address {ex['address']} {label}, the high rows were {ex['high']}.")
    widths = ", ".join(f"WL{p['row']} {p['width']:.4f} ns" for p in result["short"])
    verdict = "FAIL" if all(not p["width_pass"] for p in result["short"]) else "control missed"
    lines.append(f"- With a 1.25 ns EN pulse, the 2.0 ns width check returned **{verdict}** ({widths}).")
    return "\n".join(lines) + "\n"
