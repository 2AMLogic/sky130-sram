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


FIXTURES = ("w", "wi", "m", "mi", "r", "k")
DEVICE_TYPES = ("n", "p")
SIGNED_BIASES = ("vbs", "vgs")


def devices(netlist):
    """Flatten the DUT transistors to (fixture, type, drain, gate, source, body) names."""
    subckts, body = {}, []
    stack = [body]
    for line in netlist.replace("\n+", "").splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == ".subckt":
            subckts[words[1]] = (words[2:], [])
            stack.append(subckts[words[1]][1])
        elif words[0] == ".ends":
            stack.pop()
        elif words[0].startswith("X"):
            stack[-1].append([word for word in words if "=" not in word])

    def walk(words, path, nodes):
        name, *pins, kind = words
        outer = [nodes.get(pin, pin if pin == "0" or not path else f"{path}.{pin}") for pin in pins]
        path = f"{path}.{name}" if path else name
        if kind.startswith("sky130_fd_pr__"):
            device = {"sky130_fd_pr__nfet_01v8": "n", "sky130_fd_pr__pfet_01v8": "p"}[kind]
            yield (device, *(node.lower() for node in outer[:4]))
            return
        ports, children = subckts[kind]
        for child in children:
            yield from walk(child, path.lower(), dict(zip(ports, outer), **{"0": "0"}))

    for words in body:
        fixture = words[0][1:].split("_")[0]
        for terminals in walk(words, "", {}):
            yield (fixture, *terminals)


def voltage_analyses(netlist, fixtures=FIXTURES):
    """Terminal-voltage extremes of the DUT transistors over the whole transient, per fixture.

    Measure peak |VDS| and gate-to-either-end |VGS|, plus signed VBS and VGS
    extrema by device type. Check both channel ends for VBS. For signed VGS,
    the effective source can change at each sample in a bidirectional switch.
    """
    def difference(a, b):
        if a == b:
            return "0"
        return f"-v({b})" if a == "0" else f"v({a})" if b == "0" else f"v({a})-v({b})"

    peaks = {(fixture, kind): set() for fixture in fixtures for kind in ("vds", "vgs")}
    signed = {(fixture, device + bias): set()
              for fixture in fixtures for device in DEVICE_TYPES for bias in SIGNED_BIASES}
    for fixture, device, drain, gate, source, body in devices(netlist):
        for kind, a, b in (("vds", drain, source), ("vgs", gate, source), ("vgs", gate, drain)):
            peaks[fixture, kind].add(difference(*sorted((a, b))))
        signed[fixture, device + "vbs"].update(difference(body, end) for end in (drain, source))
        # The lower channel voltage is the NMOS source and the higher is the
        # PMOS source. In gate-minus-channel terms those are max and min.
        reduce_gate = "max" if device == "n" else "min"
        gate_a, gate_b = (difference(gate, end) for end in sorted((drain, source)))
        signed[fixture, device + "vgs"].add(f"{reduce_gate}({gate_a},{gate_b})")

    lines = []
    for (fixture, kind), found in peaks.items():
        if not found:
            raise ValueError(f"no {kind} terminals found for fixture {fixture}")
        first, *rest = sorted(found)
        lines.append(f"let peak_v = vecmax(abs({first}))")
        for expr in rest:
            lines.append(f"let peak_v = max(peak_v, vecmax(abs({expr})))")
        lines.append(f"let const.{{$case}}_{fixture}_{kind}_v = peak_v")
    for (fixture, bias), found in signed.items():
        if not found:
            raise ValueError(f"no {bias} terminals found for fixture {fixture}")
        first, *rest = sorted(found)
        lines += [f"let bias_v = {first}", "let low_v = vecmin(bias_v)", "let high_v = vecmax(bias_v)"]
        for expr in rest:
            lines += [f"let bias_v = {expr}",
                      "let low_v = min(low_v, vecmin(bias_v))",
                      "let high_v = max(high_v, vecmax(bias_v))"]
        lines += [f"let const.{{$case}}_{fixture}_{bias}_min_v = low_v",
                  f"let const.{{$case}}_{fixture}_{bias}_max_v = high_v"]
    return lines


def manifest(cells, bench_netlist):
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
    for fixture in FIXTURES:
        limits[f"{fixture}_vds_v"] = {}
        limits[f"{fixture}_vgs_v"] = {}
        for device in DEVICE_TYPES:
            for bias in SIGNED_BIASES:
                for end in ("min", "max"):
                    limits[f"{fixture}_{device}{bias}_{end}_v"] = {}
    cases = {f"s{sel}d{din}_{metric}": bound
             for sel in (0, 1) for din in (0, 1) for metric, bound in limits.items()}
    hashes = {}
    for path, netlist in cells.items():
        source = path.with_suffix(".sch")
        hashes[f"{source.name} SHA-256"] = hashlib.sha256(source.read_bytes()).hexdigest()
        hashes[f"{path.name} SHA-256"] = hashlib.sha256(netlist.encode()).hexdigest()
    analyses = [line for line in (HERE / "measure.ctl").read_text().splitlines() if line.strip()]
    mark = next(i for i, line in enumerate(analyses) if line.strip() == "* TERMINAL_VOLTAGES")
    analyses[mark + 1:mark + 1] = voltage_analyses(bench_netlist)
    return {
        "name": "bitline",
        "netlist_provenance": "schematic",
        "netlist": "bitline.spice",
        "claim": "Per-bit write, mux isolation and precharge recovery on 65 fF lumped bitlines.",
        "options": ["scale=1u", "reltol=1e-4", "vntol=1u"],
        "analyses": analyses,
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
    netlist = "\n".join([*outputs.values(), (HERE / "stimulus.spice").read_text()])
    tb_manifest = manifest(outputs, netlist)
    outputs[tb / "bitline.spice"] = netlist
    outputs[tb / "tb.json"] = json.dumps(tb_manifest, indent=2) + "\n"
    for path, content in outputs.items():
        if args.write:
            path.write_bytes(content.encode())
        elif not path.is_file() or path.read_bytes() != content.encode():
            sys.exit(f"{path}: differs from regeneration (prepare.py --write to update)")
    print(f"{len(outputs)} generated files {'written' if args.write else 'reproduced'}")


if __name__ == "__main__":
    main()
