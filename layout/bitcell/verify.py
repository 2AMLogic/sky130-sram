"""Rebuild both GDS files and run the pinned physical checks in a fresh directory."""

import argparse
import gzip
import json
import subprocess
from pathlib import Path

from layout.bitcell.generate import HERE, check_sources, generate
from layout.toolchain_pin import check, sha256


MACRO_BUDGET_UM2_PER_BIT = 21.97  # spec/target-spec.md, Area row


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
        args = ["--engine", "klayout", *flags]
        # Establish the expected categories on klt's independent empty stream.
        categories = out / f"{name}.categories"
        categories.write_bytes(subprocess.check_output(["klt", "drc", *args, "--list-rule-categories"]))
        yield name, [*args, "--expect-rule-categories-file", categories]


def compare(out, gds, side, *, broken=False):
    top = f"tapped_{side}x{side}"
    request = {
        "layout": {"file": str(gds), "top": top, "deck": "sky130", "label_scope": "top"},
        "reference": {"netlist": str(HERE / "reference.spice"), "top": top,
                      "form": "subckt-call", "deck": "sky130"},
        "options": {"flatten_reference": True, "anchor_top_level_pins": True,
                    "strict_top_level_pin_count": True, "compare_mos_flavour": True},
        "portable_paths": True,
    }
    name = f"{gds.stem}.lvs"
    path = out / f"{name}.request.json"
    path.write_text(json.dumps(request, indent=2) + "\n")
    lvs = report(out, name, ["lvs", path], expected_exit=3 if broken else 0)
    counts = lvs["counts"]
    bits = side * side
    if broken:
        rejected_pins = {(item["details"] or {}).get("anchored_top_level_pin")
                         for item in lvs["mismatches"] if item["category"] == "hints.rejected"}
        if (lvs["status"] != "mismatch" or "WL0" not in rejected_pins
                or not lvs["category_error_counts"].get("net.unmatched")
                or counts["nets"]["layout"] != counts["nets"]["reference"] + 1
                or counts["devices"]["layout"] != 6 * bits):
            raise ValueError("LVS did not detect the planted word-line open")
        return

    # Two private nodes per cell, two bitlines per column, one WL per row and two supplies.
    pins = 3 * side + 2
    totals = {"pins": pins, "devices": 6 * bits, "nets": 2 * bits + pins}
    if (lvs["status"] != "match" or lvs["error_count"] != 0
            or lvs["body_verification"]["status"] != "verified"
            or lvs["body_verification"]["inspected_count"] != 6 * bits
            or lvs["top_level_pin_anchoring"]["anchored_pin_count"] != pins
            or any(counts[k] != dict(layout=v, reference=v, matched=v) for k, v in totals.items())):
        raise ValueError(f"{top}: incomplete device, net, pin or body match. See {name}.json.gz")


def verify(out):
    pdk, pins = check()
    check_sources()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(f"Choose an empty output directory: {out}")

    narrow = out / "narrow_m1.gds"
    opened = out / "open_wl.gds"
    generate(narrow, 4, fault="narrow_m1")
    generate(opened, 4, fault="open_wl")
    decks = {"curated": ["--deck", "sky130", "--expect-deck-hash", "sha256:" + pins["curated_deck_sha256"]],
             **dict(native_decks(pdk, out))}
    area = {}
    native_rules = set()
    unmodeled = set()
    for side in (1, 4):
        top = f"tapped_{side}x{side}"
        gds = HERE / f"{top}.gds"
        fresh = out / gds.name
        generate(fresh, side)
        if fresh.read_bytes() != gds.read_bytes():
            raise ValueError(f"{gds.name} has drifted from the generator. Review {fresh}.")
        for deck, flags in decks.items():
            rule = "met1.width.1" if deck == "curated" else "m1.1"
            drc = report(out, f"{top}.{deck}", [
                "drc", gds.name, *flags, "--negative-control", narrow,
                "--negative-control-categories", rule, "--pdk", pdk.variant,
                "--pdk-root", pdk.path.parent, "--portable-paths",
            ])
            if (drc["status"] != "clean" or drc["violation_count"] != 0
                    or drc["negative_control"]["rules_found"] != [rule]):
                raise ValueError(f"{top}: expected clean {deck} DRC and a {rule} control finding")
            if deck == "curated":
                unmodeled.update(drc["coverage"]["unmodeled_rules"])
            else:
                native_rules.update(drc["coverage_assertion"]["observed_names"])

        compare(out, gds, side)
        stats = report(out, f"{top}.stats", ["stats", gds.name, "--top", top])
        bbox = stats["bbox_um"]
        bits = side * side
        footprint = round(bbox["width"] * bbox["height"], 9)
        per_bit = round(footprint / bits, 9)
        area[top] = {
            "bits": bits, "bbox_um": bbox, "bbox_area_um2": footprint, "um2_per_bit": per_bit,
            "macro_budget_um2_per_bit": MACRO_BUDGET_UM2_PER_BIT,
            "headroom_um2_per_bit": round(MACRO_BUDGET_UM2_PER_BIT - per_bit, 9),
            "layout_sha256": sha256(gds),
        }
        print(f"{top}: {per_bit:.6f} µm²/bit, macro budget {MACRO_BUDGET_UM2_PER_BIT} µm²/bit", flush=True)

    compare(out, opened, 4, broken=True)
    (out / "area.json").write_text(json.dumps(area, indent=2) + "\n")
    (out / "native-only.txt").write_text("\n".join(sorted(native_rules & unmodeled)) + "\n")
    print(f"Both layouts and both negative controls passed. Reports in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new or empty directory for generated inputs and reports")
    verify(parser.parse_args().output.resolve())
