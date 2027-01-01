"""Rebuild the committed layouts and run the pinned physical checks in a fresh directory."""

import argparse
import gzip
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import klayout.db as db

from layout.bitcell.generate import (ARRAY, COLS, HERE, LAYERS, ROWS, SOURCE, Y_PITCH, check_sources,
                                     generate, generate_array, write_reference)
from layout.toolchain_pin import check, sha256


MACRO_BUDGET_UM2_PER_BIT = 21.97  # spec/target-spec.md, Area row
# Net, pin and error-category signature of each planted connectivity fault.
FAULTS = {"open_wl": (+1, 0, "net.unmatched"), "short_bl": (-1, -1, "net.merged")}
# LU.2 and LU.3 in the pinned sky130A Magic tech file: diffusion to a tap of
# the opposite type, as (subject, contacted taps, island, tap net).
LATCHUP_UM = 15
LATCHUP = {
    "lu2": ("65/20 & 93/44 - 64/20", "65/44 & 94/20 - 64/20 & 66/44", None, "VSS"),
    "lu3": ("65/20 & 94/20 & 64/20", "65/44 & 93/44 & 64/20 & 66/44", "64/20", "VDD"),
}


def report(out, name, args, expected_exit=0):
    dest = out / f"{name}.json.gz"
    result = subprocess.run(["klt", *args, "--format", "json"], cwd=HERE, stdout=subprocess.PIPE)
    dest.write_bytes(gzip.compress(result.stdout, mtime=0))
    if result.returncode != expected_exit:
        raise RuntimeError(f"{name}: klt returned {result.returncode}, expected {expected_exit}. See {dest}")
    return json.loads(result.stdout)


def native_decks(pdk, out):
    src = pdk.path / "libs.tech/klayout/drc"
    # The .lydrc ships with its FEOL switch hard-coded off. Enable
    # it in a private copy. The installed deck was hash-checked in check().
    deck = out / "sky130A_feol.lydrc"
    original = (src / "sky130A.lydrc").read_bytes()
    switch = b"FEOL    = false"
    if original.count(switch) != 1:
        raise ValueError("Cannot locate the sky130A.lydrc FEOL switch")
    deck.write_bytes(original.replace(switch, b"FEOL    = true"))

    mr = ["--deck-file", src / "sky130A_mr.drc", "--deck-var", "feol=true",
          "--deck-var", "beol=true", "--deck-var", "offgrid=true",
          "--deck-var", "floating_met=true", "--deck-var", "thr=1"]
    for name, flags in [("mr", mr), ("lydrc", ["--deck-file", deck])]:
        # klt stops a native run after 300 s unless told otherwise.
        args = ["--engine", "klayout", *flags, "--timeout-s", "3600"]
        # Establish the expected categories on klt's independent empty stream.
        categories = out / f"{name}.categories"
        categories.write_bytes(subprocess.check_output(["klt", "drc", *args, "--list-rule-categories"]))
        yield name, [*args, "--expect-rule-categories-file", categories]


def setup(out):
    """Check the pins, then build the three decks and the 4 x 4 width control."""
    pdk, pins = check()
    check_sources()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(f"Choose an empty output directory: {out}")
    narrow = out / "narrow_m1.gds"
    generate(narrow, 4, fault="narrow_m1")
    decks = {"curated": ["--deck", "sky130", "--expect-deck-hash", "sha256:" + pins["curated_deck_sha256"]],
             **dict(native_decks(pdk, out))}
    return pdk, decks, narrow


def drc(out, pdk, gds, deck, flags, narrow):
    rule = "met1.width.1" if deck == "curated" else "m1.1"
    result = report(out, f"{gds.stem}.{deck}", [
        "drc", gds.name, *flags, "--negative-control", narrow,
        "--negative-control-categories", rule, "--pdk", pdk.variant,
        "--pdk-root", pdk.path.parent, "--portable-paths",
    ])
    if (result["status"] != "clean" or result["violation_count"] != 0
            or result["negative_control"]["rules_found"] != [rule]):
        raise ValueError(f"{gds.stem}: expected clean {deck} DRC and a {rule} control finding")
    return result


def native_only(out, reports):
    """List the native rule IDs that the curated deck declares unmodeled."""
    unmodeled, native = set(), set()
    for deck, result in reports:
        if deck == "curated":
            unmodeled.update(result["coverage"]["unmodeled_rules"])
        else:
            native.update(result["coverage_assertion"]["observed_names"])
    (out / "native-only.txt").write_text("\n".join(sorted(native & unmodeled)) + "\n")


def compare(out, gds, top, reference, rows, cols, fault=None):
    request = {
        "layout": {"file": str(gds), "top": top, "deck": "sky130", "label_scope": "top"},
        "reference": {"netlist": str(reference), "top": top,
                      "form": "subckt-call", "deck": "sky130"},
        "options": {"flatten_reference": True, "anchor_top_level_pins": True,
                    "strict_top_level_pin_count": True, "compare_mos_flavour": True},
        "portable_paths": True,
    }
    name = f"{gds.stem}.lvs"
    path = out / f"{name}.request.json"
    path.write_text(json.dumps(request, indent=2) + "\n")
    # A full-array mismatch list is too large to retain. Its counts are kept.
    omit = ["--omit-mismatches"] if top == ARRAY else []
    lvs = report(out, name, ["lvs", path, *omit], expected_exit=3 if fault else 0)
    counts = lvs["counts"]
    bits = rows * cols
    if fault:
        nets, pins, category = FAULTS[fault]
        rejected_pins = {(item["details"] or {}).get("anchored_top_level_pin")
                         for item in lvs["mismatches"] if item["category"] == "hints.rejected"}
        if (lvs["status"] != "mismatch" or not lvs["category_error_counts"].get(category)
                or (fault == "open_wl" and "WL0" not in rejected_pins)
                or counts["nets"]["layout"] != counts["nets"]["reference"] + nets
                or counts["pins"]["layout"] != counts["pins"]["reference"] + pins
                or counts["devices"]["layout"] != 6 * bits):
            raise ValueError(f"LVS did not detect the planted {fault}")
        return lvs

    # Two private nodes per cell, two bitlines per column, one WL per row and two supplies.
    pins = 2 * cols + rows + 2
    totals = {"pins": pins, "devices": 6 * bits, "nets": 2 * bits + pins}
    if (lvs["status"] != "match" or lvs["error_count"] != 0
            or lvs["body_verification"]["status"] != "verified"
            or lvs["body_verification"]["inspected_count"] != 6 * bits
            or lvs["top_level_pin_anchoring"]["anchored_pin_count"] != pins
            or any(counts[k] != dict(layout=v, reference=v, matched=v) for k, v in totals.items())):
        raise ValueError(f"{top}: incomplete device, net, pin or body match. See {name}.json.gz")
    return lvs


def measure(out, gds, top, bits):
    stats = report(out, f"{top}.stats", ["stats", gds.name, "--top", top])
    bbox = stats["bbox_um"]
    footprint = round(bbox["width"] * bbox["height"], 9)
    per_bit = round(footprint / bits, 9)
    print(f"{top}: {per_bit:.6f} µm²/bit, macro budget {MACRO_BUDGET_UM2_PER_BIT} µm²/bit", flush=True)
    return {
        "bits": bits, "bbox_um": bbox, "bbox_area_um2": footprint, "um2_per_bit": per_bit,
        "macro_budget_um2_per_bit": MACRO_BUDGET_UM2_PER_BIT,
        "headroom_um2_per_bit": round(MACRO_BUDGET_UM2_PER_BIT - per_bit, 9),
        "layout_sha256": sha256(gds),
    }


def supply_erc(out, gds):
    """Grade supply continuity and well ties. Antenna ratios are left to the macro."""
    # The deck names the isolation layer, so a short through the substrate is decidable.
    erc = report(out, f"{gds.stem}.erc", ["erc", gds.name, "supply_erc.json", "--top", gds.stem,
                                          "--deck", "sky130", "--findings-only", "--compact"], expected_exit=4)
    cover = erc["erc_coverage"]
    required = {'erc.missing_tie:["nwell"]', 'erc.missing_tie:["substrate"]',
                'erc.net_connectivity:["VDD"]', 'erc.net_connectivity:["VSS"]',
                "erc.supply_short", "erc.supply_short.substrate"}
    islands = {net["name"]: (net["matched_islands"], net["expected_islands"]) for net in erc["nets"]}
    wells = [body for body in erc["provenance"]["substrate_bodies"] if body["kind"] == "well"]
    if (erc["erc_status"] != "clean" or erc["erc_finding_count"] != 0
            or cover["skipped"] or cover["inapplicable"]
            or not cover["missing_tie_checked"] or not required <= set(cover["checked"])
            or islands != {"VDD": (1, 1), "VSS": (1, 1)} or len(wells) != COLS):
        raise ValueError(f"{gds.stem}: supply ERC found a defect or skipped a check. See {gds.stem}.erc.json.gz")
    return erc


def tap_distance(out, gds, rule, islands, taps_per_island):
    subject, taps, island, net = LATCHUP[rule]
    args = ["tap-distance", gds.name, "--subject", subject, "--taps", taps, "--tap-net", net,
            "--net-spec", "tap_nets.json", "--max-distance-um", str(LATCHUP_UM), "--top", gds.stem]
    result = report(out, f"{gds.stem}.{rule}", args + (["--island", island] if island else []))
    if (result["status"] != "pass" or result["violation_count"] != 0
            or [item["tap_count"] for item in result["islands"]] != [taps_per_island] * islands):
        raise ValueError(f"{gds.stem}: {rule} tap coverage is incomplete. See {gds.stem}.{rule}.json.gz")
    return {"net": net, "islands": islands, "contacted_taps_per_island": taps_per_island,
            "worst_distance_um": result["measurement"]["measured_max_distance_um"]}


def bitline_ports(out, gds):
    """Check each named column track against the leaf's own BL and BLB port labels.

    The cell is symmetric, so LVS matches a column whose two names are swapped.
    """
    ly = db.Layout()
    ly.read(str(gds))
    top = ly.cell(ARRAY)
    layer, _ = LAYERS["m1"]
    labels = {}
    texts = top.begin_shapes_rec(ly.layer(layer, 5))
    while not texts.at_end():
        text = texts.shape().text
        x = (texts.trans() * db.Point(text.x, text.y)).x
        labels.setdefault(x, Counter())[text.string] += 1
        texts.next()
    # A column track is one merged M1 polygon as tall as the array.
    metal = db.Region(top.begin_shapes_rec(ly.layer(layer, 20))).merged()
    tracks = [shape.bbox() for shape in metal.each() if shape.bbox().height() > (ROWS - 1) * Y_PITCH]
    found = [sum((names for x, names in labels.items() if box.left <= x <= box.right), Counter())
             for box in tracks]
    wanted = [Counter({port: ROWS, f"{port}{col}": 1}) for col in range(COLS) for port in ("BL", "BLB")]
    wanted += [Counter(VSS=ROWS)] * (2 * COLS)
    if sorted(sorted(names.items()) for names in found) != sorted(sorted(names.items()) for names in wanted):
        raise ValueError(f"{gds.name}: a column track does not carry its own leaf ports on all {ROWS} rows")
    ports = {"column_tracks": len(tracks), "leaf_ports_per_track": ROWS,
             "named_tracks": sorted(name for names in found for name in names if name[-1].isdigit())}
    (out / f"{gds.stem}.ports.json").write_text(json.dumps(ports) + "\n")


def verify(out):
    pdk, decks, narrow = setup(out)
    opened = out / "open_wl.gds"
    generate(opened, 4, fault="open_wl")
    area = {}
    reports = []
    for side in (1, 4):
        top = f"tapped_{side}x{side}"
        gds = HERE / f"{top}.gds"
        fresh = out / gds.name
        generate(fresh, side)
        if fresh.read_bytes() != gds.read_bytes():
            raise ValueError(f"{gds.name} has drifted from the generator. Review {fresh}.")
        reports += [(deck, drc(out, pdk, gds, deck, flags, narrow)) for deck, flags in decks.items()]
        compare(out, gds, top, HERE / "reference.spice", side, side)
        area[top] = measure(out, gds, top, side * side)

    compare(out, opened, "tapped_4x4", HERE / "reference.spice", 4, 4, fault="open_wl")
    (out / "area.json").write_text(json.dumps(area, indent=2) + "\n")
    native_only(out, reports)
    print(f"Both layouts and both negative controls passed. Reports in {out}")


def verify_array(out, jobs):
    """Check the committed 128 x 64 array. Every klt run is independent of the others."""
    pdk, decks, narrow = setup(out)
    gds, reference = HERE / f"{ARRAY}.gds", HERE / f"{ARRAY}.spice"
    for committed, rebuild in ((gds, generate_array), (reference, write_reference)):
        fresh = out / committed.name
        rebuild(fresh)
        if fresh.read_bytes() != committed.read_bytes():
            raise ValueError(f"{committed.name} has drifted from the generator. Review {fresh}.")
    shorted = out / "short_bl.gds"
    generate_array(shorted, fault="short_bl")
    bitline_ports(out, gds)

    with ThreadPoolExecutor(jobs) as pool:
        checks = {deck: pool.submit(drc, out, pdk, gds, deck, flags, narrow) for deck, flags in decks.items()}
        checks["lvs"] = pool.submit(compare, out, gds, ARRAY, reference, ROWS, COLS)
        checks["fault"] = pool.submit(compare, out, shorted, ARRAY, reference, ROWS, COLS, fault="short_bl")
        checks["erc"] = pool.submit(supply_erc, out, gds)
        # One substrate tap per VSS track and row pair; one well tap per cell.
        checks["lu2"] = pool.submit(tap_distance, out, gds, "lu2", 1, ROWS * COLS)
        checks["lu3"] = pool.submit(tap_distance, out, gds, "lu3", COLS, ROWS)
        checks["area"] = pool.submit(measure, out, gds, ARRAY, ROWS * COLS)
        done = {name: check.result() for name, check in checks.items()}

    native_only(out, [(deck, done[deck]) for deck in decks])
    native = done["mr"]
    tracked = [gds, reference, HERE / "supply_erc.json", HERE / "tap_nets.json",
               SOURCE / "bitcell_6t.gds", SOURCE / "bitcell_6t.spice"]
    record = {
        "layout": gds.name,
        "scope": "array only: no periphery. The area budget applies to the finished macro.",
        "sha256": {str(path.relative_to(HERE)): sha256(path) for path in tracked},
        "tools": {
            "klt_git_commit": native["provenance"]["klt_git_commit"],
            "klayout_version": native["provenance"]["klayout_version"],
            "klayout_binary_sha256": native["environment"]["klayout_binary_sha256"],
            "pdk": f'{native["provenance"]["pdk"]["name"]} {native["provenance"]["pdk"]["version"]}',
        },
        "drc": {deck: {"deck": done[deck]["provenance"]["deck"], "status": done[deck]["status"],
                       "violation_count": done[deck]["violation_count"],
                       "width_control": done[deck]["negative_control"]["rules_found"]} for deck in decks},
        "lvs": {"status": done["lvs"]["status"], "counts": done["lvs"]["counts"],
                "bodies_verified": done["lvs"]["body_verification"]["inspected_count"],
                "anchored_pins": done["lvs"]["top_level_pin_anchoring"]["anchored_pin_count"]},
        "planted_short_bl": {"layout_sha256": sha256(shorted), "status": done["fault"]["status"],
                             "counts": done["fault"]["counts"],
                             "category_error_counts": done["fault"]["category_error_counts"]},
        "supply_erc": {"erc_status": done["erc"]["erc_status"],
                       "erc_finding_count": done["erc"]["erc_finding_count"],
                       "nets": done["erc"]["nets"], "checked": sorted(
                           item for item in done["erc"]["erc_coverage"]["checked"] if "gate" not in item),
                       "skipped": done["erc"]["erc_coverage"]["skipped"],
                       "inapplicable": done["erc"]["erc_coverage"]["inapplicable"],
                       "well_bodies": sum(body["kind"] == "well" for body in
                                          done["erc"]["provenance"]["substrate_bodies"])},
        "latchup": {"limit_um": LATCHUP_UM, "lu2": done["lu2"], "lu3": done["lu3"]},
        "area": done["area"],
    }
    (out / "record.json").write_text(json.dumps(record, indent=2) + "\n")
    print(f"The {ROWS} x {COLS} array and its planted short passed. Reports in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new or empty directory for generated inputs and reports")
    parser.add_argument("--array", action="store_true", help=f"check the {ROWS} x {COLS} array instead of the cell and tile")
    parser.add_argument("--jobs", type=int, default=1, help="klt runs to keep in flight for --array")
    options = parser.parse_args()
    if options.array:
        verify_array(options.output.resolve(), options.jobs)
    else:
        verify(options.output.resolve())
