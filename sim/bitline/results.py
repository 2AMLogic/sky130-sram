"""Read the per-case measurements from a finished bitline harness record."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from harness.corners import build_grid, pvt_axes, resolve_corners, supply_points
from harness.pdk import read_config
from harness.replay import ReplayError, locate, read_record, verify_frozen
from harness.runner import parse_measurements

CONTROL = "ss_125c_1.62v"
RESOLUTION_V = 0.001
# SkyWater device-details limits for nfet_01v8 and pfet_01v8.
PEAK_RANGES_V = {"vds_v": (0.0, 1.95), "vgs_v": (0.0, 1.95)}
SIGNED_RANGES_V = {
    "nvbs": (-1.95, 0.3), "pvbs": (-0.1, 1.95),
    "nvgs": (0.0, 1.95), "pvgs": (-1.95, 0.0),
}
VOLTAGE_RANGES_V = PEAK_RANGES_V | {
    f"{bias}_{end}_v": limits for bias, limits in SIGNED_RANGES_V.items() for end in ("min", "max")
}


def outside_model_range(row):
    """Names of the row's terminal-voltage fields that exceed their model limits."""
    found = []
    for field, value in row.items():
        limits = VOLTAGE_RANGES_V.get(field.partition("_")[2])
        if limits is None:
            continue
        low, high = limits
        if not low <= value <= high:
            found.append(field)
    return found


def read_cases(record_path):
    experiment = record_path.parent.parent
    retained = locate(experiment / "corners" / record_path.stem / f"{CONTROL}.spice")
    if retained.record_path != record_path.resolve():
        raise ValueError(f"expected the finished record at {retained.record_path}")
    if "**Status**: characterized" not in record_path.read_text().splitlines():
        raise ValueError(f"{record_path}: incomplete or failed characterization, see the recorded diagnostics")
    record = read_record(retained)
    manifest, _, _ = verify_frozen(experiment, record)
    bench = json.loads(manifest.read_bytes())
    fields = [name.removeprefix("s0d0_") for name in bench["measure"] if name.startswith("s0d0_")]

    axes = pvt_axes(read_config(HERE.parent / "pdk.json"))
    grid = build_grid(resolve_corners(axes.process_corners), axes.temperatures_c,
                      supply_points(axes.nominal_supply_v, axes.supply_tolerance))
    by_id = {point.corner_id: point for point in record.points}
    if len(by_id) != len(record.points) or by_id.keys() != {p.corner_id for p in grid}:
        raise ValueError("missing, duplicate or unexpected PVT points in the record")

    for pvt in grid:
        point = by_id[pvt.corner_id]
        if point.status != "ok":
            raise ValueError(f"{point.corner_id}: {point.status}, see {point.log}")
        observed = parse_measurements((experiment / point.log).read_text())
        for sel, din in itertools.product((0, 1), repeat=2):
            row = dict(corner_id=pvt.corner_id, sel=sel, din=din)
            for field in fields:
                key = f"s{sel}d{din}_{field}"
                value = observed.get(key)
                if value is None or not math.isfinite(value):
                    raise ValueError(f"{point.log}: missing or invalid {key}")
                if field.endswith("_recovery_ns") and value < 0:
                    raise ValueError(f"{point.corner_id}, SEL={sel}, DIN={din}: {field} did not recover")
                row[field] = value
            # Records made before terminal voltages were measured carry no flag.
            if any(field.endswith("_vds_v") for field in fields):
                row["over_model_range"] = int(bool(outside_model_range(row)))
            yield row


def at(row):
    return f"{row['corner_id']} SEL={row['sel']} DIN={row['din']}"


def summarize(rows):
    measured = "over_model_range" in rows[0]
    groups = [("all cases", rows)]
    if measured:
        over = [row for row in rows if row["over_model_range"]]
        fields = {field.partition("_")[2] for field in rows[0]}
        coverage = ["peak |VDS| and |VGS|"]
        if {"nvbs_min_v", "nvbs_max_v", "pvbs_min_v", "pvbs_max_v"} <= fields:
            coverage.append("signed body bias")
        if {"nvgs_min_v", "nvgs_max_v", "pvgs_min_v", "pvgs_max_v"} <= fields:
            coverage.append("signed gate bias")
        scope = ", ".join(coverage)
        print(f"{len(over)} cases exceed at least one measured model limit ({scope})")
        for field in VOLTAGE_RANGES_V:
            if field not in fields:
                continue
            pick = min if field.endswith("_min_v") else max
            label = "Minimum" if pick is min else "Maximum"
            key, row = pick(((key, row) for row in rows for key in row if key.endswith(f"_{field}")),
                            key=lambda pair: pair[1][pair[0]])
            print(f"{label} {key:<18} {row[key]:.8g}  ({at(row)})")
        groups = [(f"cases within the measured limits ({scope})", [r for r in rows if not r["over_model_range"]]),
                  ("cases beyond a measured limit (model extrapolation)", over)]
    for title, group in groups:
        if not group:
            continue
        print(f"\n{title}: {len(group)}")
        for field in ("vdrv_v", "w_recovery_ns", "r_recovery_ns", "w_end_diff_v", "r_end_diff_v",
                      "w_other_bl_v", "w_other_blb_v", "m_other_bl_v", "m_other_blb_v",
                      "m_selected_bl_v", "m_selected_blb_v", "masked_gate_v"):
            worst = max(group, key=lambda row: row[field])
            print(f"Maximum {field:<18} {worst[field]:.8g}  ({at(worst)})")
        # The preceding operation may be either a read or a write.
        recovery = max(row[field] for row in group for field in ("w_recovery_ns", "r_recovery_ns"))
        period, guard = 10.0, 0.4
        budget = period - 2 * guard - recovery
        print(f"Minimum read budget = {period:g} - {guard:g} - {recovery:g} - {guard:g} = {budget:g} ns")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--csv", action="store_true", help="write one row per PVT, SEL and DIN")
    args = parser.parse_args()
    try:
        rows = list(read_cases(args.record.resolve()))
    except (OSError, ValueError, ReplayError) as exc:
        sys.exit(str(exc))
    weak = next(row for row in rows if row["corner_id"] == CONTROL and row["sel"] == row["din"] == 0)
    delta = weak["weak_v"] - weak["vdrv_v"]
    if delta <= RESOLUTION_V:
        sys.exit(f"{at(weak)}: undersizing increased V_DRV by {delta:g} V, resolution {RESOLUTION_V:g} V")
    if args.csv:
        writer = csv.DictWriter(sys.stdout, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    else:
        print(f"{len(rows)} cases")
        summarize(rows)
        print(f"{at(weak)} sizing control: {weak['vdrv_v']:.8g} V baseline, "
              f"{weak['weak_v']:.8g} V undersized, increase {delta:.8g} V")


if __name__ == "__main__":
    main()
