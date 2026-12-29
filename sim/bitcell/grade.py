"""Regrade measured DC curves and independently initialized write trials."""

import math
from pathlib import Path

from sim.bitline.results import VOLTAGE_RANGES_V
from sim.harness.sram_graders import butterfly_snm, write_trip_margin


def read_table(path: Path, names):
    columns = names.split()
    with path.open() as source:
        if source.readline().lower().split() != columns:
            raise ValueError(f"{path}: unexpected measurement columns")
        rows = [list(map(float, line.split())) for line in source if line.strip()]
    if not rows or any(len(row) != len(columns) or not all(map(math.isfinite, row))
                       for row in rows):
        raise ValueError(f"{path}: incomplete or non-finite measurements")
    return rows


def grade_read(path, vdd):
    rows = read_table(path, "v-sweep v(out_a) v(out_b) i(vsense) v(q) v(qb) v(wl)")
    if len(rows) != 401 or any(abs(row[0] - i*vdd/400) > 1e-7 for i, row in enumerate(rows)):
        raise ValueError(f"{path}: incomplete rail-to-rail DC sweep")
    if any(abs(wl-vdd) > 1e-5 for *_, wl in rows):
        raise ValueError(f"{path}: word line did not reach VDD")
    snm = butterfly_snm([(x, a) for x, a, *_ in rows], [(x, b) for x, _, b, *_ in rows])
    _, _, _, current, q, qb, _ = rows[-1]
    retained = all(row[4] < vdd / 2 < row[5] for row in rows)
    return {"snm_v": snm.value, "read_pass": snm.value is not None and snm.value > 0,
            "lobes_v": [snm.detail.get(k) for k in ("lobe_low_v", "lobe_high_v")],
            "reason": snm.reason, "read_current_a": current if retained else None,
            "current_cell_q_v": q, "current_cell_qb_v": qb}


def grade_write(path, state, vdd):
    names = ("step t_rise_s t_fall_s initial_diff_v end_diff_v held_diff_v "
             "low_min_v pre_bl_v pre_blb_v high_end_v")
    rows = read_table(path, names)
    if [r[0] for r in rows] != list(range(-1, round(vdd*1000)//25 + 1)):
        raise ValueError(f"{path}: expected the driver reference and every 25 mV step")
    widths_ps = [(row[2]-row[1])*1e12 for row in rows]
    if any(abs(w-2000) > 1.01 for w in widths_ps):
        raise ValueError(f"{path}: measured WL pulse outside 2.0 ns ±1 ps")
    if any(abs(v-vdd) > 0.001 for row in rows for v in row[7:9]):
        raise ValueError(f"{path}: bitlines did not precharge")
    reference = rows[0]
    vdrv = reference[6]
    resolved = 0.1*vdd
    sign = 1 if state else -1
    if any(-sign * row[3] < resolved for row in rows):
        raise ValueError(f"{path}: write attempt started in the wrong state")
    driver_writes = min(sign * reference[4], sign * reference[5]) >= resolved
    grade = write_trip_margin([(row[0]*0.025, *row[3:6]) for row in rows[1:]],
                              written_state=state, reference_v=vdrv, resolved_v=resolved,
                              min_v=0.050)
    trip = grade.detail.get("trip_stimulus_v")
    # The test floor may be below the unforced driver on unsuccessful trials.
    # Verify both sides of a measured trip actually attained their grid voltage.
    for level in grade.detail.get("bracket_v", []):
        if level is not None and abs(rows[1+round(level/0.025)][6] - level) > 0.001:
            raise ValueError(f"{path}: measured low differs from bracket {level:g} V")
    return {"v_trip_v": trip, "v_drv_v": vdrv, "margin_v": grade.value if driver_writes else None,
            "write_pass": driver_writes and grade.passed, "driver_writes": driver_writes,
            "reason": grade.reason if driver_writes else "unperturbed driver failed to write and hold",
            "width_range_ps": [min(widths_ps), max(widths_ps)]}


def range_violations(path, steps):
    rows = read_table(path, "step " + " ".join(VOLTAGE_RANGES_V))
    if [row[0] for row in rows] != list(steps):
        raise ValueError(f"{path}: missing model-range checks")
    violations = {}
    for i, (key, (low, high)) in enumerate(VOLTAGE_RANGES_V.items(), start=1):
        extrema = [min(row[i] for row in rows), max(row[i] for row in rows)]
        if extrema[0] < low or extrema[1] > high:
            violations[key] = extrema
    return violations


def grade_corner(directory, point, prefix):
    read = grade_read(directory / (prefix+"-read") / "read.dat", point.vdd)
    writes = [grade_write(directory / (prefix+f"-write{s}") / "write.dat", s, point.vdd)
              for s in (0, 1)]
    margins = [w["margin_v"] for w in writes]
    modes = {"read": [0], "write0": range(-1, round(point.vdd*1000)//25+1),
             "write1": range(-1, round(point.vdd*1000)//25+1)}
    violations = {mode: range_violations(directory / f"{prefix}-{mode}" / "ranges.dat", steps)
                  for mode, steps in modes.items()}
    return {"model_range_violations_v": violations, **point.as_dict(), **read, "write": writes,
            "write_margin_v": min(margins) if None not in margins else None,
            "write_pass": all(w["write_pass"] for w in writes)}
