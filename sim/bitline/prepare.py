"""Regenerate the three xschem netlists and the harness's frozen-input pair."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[1] / "design" / "bitline"
CELLS = ("precharge", "column_mux", "write_driver")
sys.path.insert(0, str(HERE.parent))
from harness.pdk import find_pdk


def netlists(scratch):
    pdk = find_pdk()
    # A private xschem profile keeps local GUI preferences out of batch netlisting.
    env = dict(os.environ, PDK=pdk.variant, PDK_ROOT=str(pdk.path.parent), HOME=str(scratch))
    rcfile = pdk.path / "libs.tech/xschem/xschemrc"
    outputs = {}
    for cell in CELLS:
        sch = DESIGN / f"{cell}.sch"
        subprocess.run([
            "xschem", "-r", "-x", "-q", "-n", "-s", "--rcfile", str(rcfile),
            "--tcl", "set top_is_subckt 1; set bespice_listen_port {}",
            "-o", str(scratch), str(sch),
        ], env=env, check=True)
        header, body = (scratch / f"{cell}.spice").read_text().split("\n", 1)
        if not header.startswith("** sch_path: ") or not body.startswith(f".subckt {cell} "):
            raise ValueError(f"{sch}: expected an xschem SPICE subcircuit")
        # xschem puts the absolute checkout location in the first comment.
        outputs[sch.with_suffix(".spice")] = f"* From design/bitline/{sch.name}\n{body}"
    return outputs


def manifest(cells):
    # The named metrics are the harness's completeness contract for each transient.
    limits = {"vdrv_v": {}, "weak_v": {}, "size_delta_v": {}}
    for op, min_diff in (("w", 0.8), ("r", 0.05)):
        limits[f"{op}_array_diff_v"] = {"min": min_diff}
        limits[f"{op}_bus_diff_v"] = {"min": min_diff}
        limits[f"{op}_start_bl_v"] = {}
        limits[f"{op}_start_blb_v"] = {}
        limits[f"{op}_end_diff_v"] = {"max": 0.010}
        limits[f"{op}_recovery_ns"] = {"min": 0, "max": 4}
    for side in ("bl", "blb"):
        for pair in ("w_other", "m_other", "m_selected"):
            limits[f"{pair}_{side}_v"] = {"max": 0.010}
    limits["masked_gate_v"] = {"max": 0.10}
    cases = {f"s{sel}d{din}_{metric}": bound
             for sel in (0, 1) for din in (0, 1) for metric, bound in limits.items()}
    hashes = {}
    for path, netlist in cells.items():
        source = path.with_suffix(".sch")
        hashes[f"{source.name} SHA-256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        hashes[f"{path.name} SHA-256"] = hashlib.sha256(netlist.encode()).hexdigest()
    return {
        "name": "bitline",
        "netlist_provenance": "schematic",
        "netlist": "bitline.spice",
        "claim": "Per-bit write, mux isolation and precharge recovery on 65 fF lumped bitlines.",
        "options": ["scale=1u", "reltol=1e-4", "vntol=1u"],
        "analyses": [line for line in (HERE / "measure.ctl").read_text().splitlines() if line.strip()],
        "measure": {name: f"const.{name}" for name in cases},
        "checks": {name: bound for name, bound in cases.items() if bound},
        "evidence": {
            "extra": hashes,
            "record_kind": "characterization",
            "data_provenance": "ngspice transient analysis of the xschem-derived bitline periphery.",
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update generated files (default: compare)")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        outputs = netlists(Path(tmp))
    tb = HERE / "testbench"
    tb_manifest = manifest(outputs)
    outputs[tb / "bitline.spice"] = "\n".join([*outputs.values(), (HERE / "stimulus.spice").read_text()])
    outputs[tb / "tb.json"] = json.dumps(tb_manifest, indent=2) + "\n"
    for path, content in outputs.items():
        if args.write:
            path.write_bytes(content.encode())
        elif not path.is_file() or path.read_bytes() != content.encode():
            sys.exit(f"{path}: differs from regeneration (prepare.py --write to update)")
    print(f"{len(outputs)} generated files {'written' if args.write else 'reproduced'}")


if __name__ == "__main__":
    main()
